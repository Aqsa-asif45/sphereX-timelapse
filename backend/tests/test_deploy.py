"""What a public server needs: the website and API on one address, a safe disk cache, a limit per visitor."""

import asyncio
import os
import struct

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.routers import cutouts as cutouts_router
from app.services import cutouts, diskcache
from app.services.fitsio import FileReadError
from app.services.ratelimit import RateLimit
from app.services.website import add_website

KEY = "dr1/level2/x"


@pytest.fixture
def site(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<title>TimeLens</title>")
    (dist / "favicon.svg").write_text("<svg/>")
    (dist / "assets" / "app-1.js").write_text("let a = 1;" * 500)
    (tmp_path / "secret.txt").write_text("secret")
    app = FastAPI()

    @app.get("/api/health")
    def health():
        return {"ok": True}

    assert add_website(app, dist)
    return TestClient(app)


def test_every_page_address_opens_the_website(site):
    for path in ("/", "/explore?q=Barnard%27s%20Star", "/no/such/page"):
        r = site.get(path)
        assert r.status_code == 200 and "TimeLens" in r.text
        assert r.headers["cache-control"] == "no-cache"
    assert site.head("/").status_code == 200
    assert "svg" in site.get("/favicon.svg").text


def test_api_and_missing_files_are_not_swallowed_by_the_website(site):
    assert site.get("/api/health").json() == {"ok": True}
    assert site.get("/api/nope").status_code == 404
    assert site.post("/api/health").status_code == 405  # the API's own answer
    assert site.post("/explore").status_code == 404
    assert site.get("/assets/old-9.js").status_code == 404


def test_assets_are_compressed_and_kept(site):
    r = site.get("/assets/app-1.js")
    assert r.headers["content-encoding"] == "gzip" and "immutable" in r.headers["cache-control"]


@pytest.mark.parametrize("path", ["/%2e%2e/secret.txt", "/..%2fsecret.txt", "/..%5csecret.txt"])
def test_files_outside_the_build_are_never_served(site, path):
    assert "secret" not in site.get(path).text


def test_no_build_no_website(tmp_path):
    assert add_website(FastAPI(), tmp_path / "none") is False


def test_cache_write_and_damaged_file(tmp_path):
    f = tmp_path / "a" / "b.json"
    assert diskcache.read_json(f) is None
    assert diskcache.write_json(f, {"a": 1}) and diskcache.read_json(f) == {"a": 1}
    assert [p.name for p in f.parent.iterdir()] == ["b.json"]  # no temporary file left
    f.write_text('{"a": ')
    assert diskcache.read_json(f) is None


def test_a_full_disk_is_not_an_error(tmp_path, monkeypatch):
    def full(*_):
        raise OSError("No space left on device")

    monkeypatch.setattr(os, "replace", full)
    assert diskcache.write_bytes(tmp_path / "x.bin", b"1") is False
    assert list(tmp_path.iterdir()) == []


def test_prune_deletes_the_oldest_but_never_prebuilt(tmp_path):
    for i in range(10):
        p = tmp_path / "cutouts" / f"{i}.bin"
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(b"x" * 100)
        os.utime(p, (1000 + i, 1000 + i))
    assert diskcache.prune(tmp_path, 0) == 0  # no limit
    assert diskcache.prune(tmp_path, 1000) == 0  # under the limit
    assert diskcache.prune(tmp_path, 500, frozenset({"cutouts/0.bin"})) == 6
    assert sorted(p.name for p in tmp_path.rglob("*.bin")) == ["0.bin", "7.bin", "8.bin", "9.bin"]


def limited(per_minute, clock):
    app = FastAPI()

    @app.get("/api/resolve")
    @app.get("/api/health")
    def ok():
        return {}

    app.add_middleware(RateLimit, per_minute=per_minute, clock=clock)
    return TestClient(app)


def test_rate_limit_per_visitor():
    now = [0.0]
    c = limited(3, lambda: now[0])
    one, two = {"x-forwarded-for": "1.1.1.1, 10.0.0.1"}, {"x-forwarded-for": "2.2.2.2, 10.0.0.1"}
    assert [c.get("/api/resolve", headers=one).status_code for _ in range(4)] == [200, 200, 200, 429]
    r = c.get("/api/resolve", headers=one)
    assert int(r.headers["retry-after"]) == 21 and "Too many requests" in r.json()["detail"]
    assert c.get("/api/resolve", headers=two).status_code == 200  # someone else is not affected
    assert c.get("/api/health", headers=one).status_code == 200  # free
    now[0] = 21
    assert c.get("/api/resolve", headers=one).status_code == 200


def test_rate_limit_is_off_by_default():
    c = limited(0, lambda: 0.0)
    assert all(c.get("/api/resolve").status_code == 200 for _ in range(50))


def test_one_odd_file_does_not_end_the_batch(monkeypatch):
    async def fake(client, s3, key, *_):
        if key == "bad":
            raise KeyError("IMAGE")
        return b"data"

    monkeypatch.setattr(cutouts_router, "get_cutout", fake)
    from app.main import app

    with TestClient(app) as client:
        body = {"ids": ["bad", "good1", "good2"], "ra": 1, "dec": 1, "n": 8}
        raw = client.post("/api/cutouts/batch", json=body).content
    got, at = {}, 0
    while at < len(raw):
        n, status, size = struct.unpack_from("<HBI", raw, at)
        got[raw[at + 7 : at + 7 + n].decode()] = status
        at += 7 + n + size
    assert got == {"bad": 1, "good1": 0, "good2": 0}


async def test_a_damaged_cutout_is_made_again(tmp_path, monkeypatch):
    monkeypatch.setattr(cutouts.settings, "cache_dir", tmp_path)
    monkeypatch.setattr(cutouts, "KEY_RE", type("Any", (), {"match": staticmethod(lambda _: True)}))
    made = []

    async def fake(*_):
        made.append(1)
        return b"\0" * (8 * 8 * 4)

    monkeypatch.setattr(cutouts, "_from_aws", fake)
    args = (None, None, KEY, 1.0, 1.0, 8, 6.15)
    await cutouts.get_cutout(*args)
    await cutouts.get_cutout(*args)
    assert len(made) == 1  # the second one came from the cache
    next(tmp_path.rglob("*.bin")).write_bytes(b"half")
    assert len(await cutouts.get_cutout(*args)) == 256 and len(made) == 2


async def test_search_progress_moves_from_the_start(tmp_path, monkeypatch):
    """Files are finished one after another: with 100 files and 24 at once, none may wait for all the others."""
    from app.services import archive, frames

    started, seen = [], []

    async def fake_header(client, sem, key):
        started.append(key)
        for _ in range(2):  # two reads per file, like the real one
            async with sem:
                await asyncio.sleep(0)
        seen.append(len(started))
        raise FileReadError("only the order matters here")

    async def fake_candidates(*_):
        c = [{"id": str(i), "week": "w", "obs": i, "exp": 1, "mjd_start": i} for i in range(100)]
        return {"candidates": c, "sources": ["sia2"], "complete": True, "errors": {}, "notes": []}

    monkeypatch.setattr(frames.settings, "cache_dir", tmp_path)
    monkeypatch.setattr(frames.settings, "http_concurrency", 24)
    monkeypatch.setattr(frames, "file_header", fake_header)
    monkeypatch.setattr(archive, "find_candidates", fake_candidates)
    out = await frames.search(None, 1.0, 1.0, 51544.5)
    assert out["files_failed"] == 100 and out["count"] == 0
    assert seen[0] <= 24  # the first file was finished before the 25th was started
