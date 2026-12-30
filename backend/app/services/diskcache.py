"""Small helpers for the disk cache (settings.cache_dir). The cache only saves time: a file that cannot be
read or written must never make a request fail.

  - Writes go to a temporary file that is then renamed, so a stopped server never leaves half a file behind.
  - prune() keeps the cache under settings.cache_max_mb (0 = no limit) by deleting the oldest files. Files that
    came pre-built with the app are never deleted.

Request code uses the async load_*/save_* versions. They run in their own threads: on a slow disk, reading a few
hundred saved files in the server's main loop kept every other visitor waiting for seconds.
"""

import asyncio
import json
import logging
import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..config import settings

log = logging.getLogger("uvicorn.error")

_disk = ThreadPoolExecutor(8, "disk")

PRUNE_TO = 0.8  # prune down to this share of the limit, so it does not run again at once


def read_bytes(path: Path) -> bytes | None:
    """The file's content, or None when it is missing or unreadable."""
    try:
        return path.read_bytes()
    except OSError:
        return None


def read_json(path: Path):
    """The parsed file, or None when it is missing, unreadable or damaged (it is then made again)."""
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def write_bytes(path: Path, data: bytes) -> bool:
    """Save in one step (temporary file, then rename). Returns False when the disk refused it."""
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_bytes(data)
        os.replace(tmp, path)
        return True
    except OSError as e:
        log.warning("Cache file not saved (%s): %s", type(e).__name__, path.name)
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def write_json(path: Path, value) -> bool:
    return write_bytes(path, json.dumps(value).encode())


async def load_bytes(path: Path) -> bytes | None:
    return await asyncio.get_running_loop().run_in_executor(_disk, read_bytes, path)


async def load_json(path: Path):
    return await asyncio.get_running_loop().run_in_executor(_disk, read_json, path)


async def save_bytes(path: Path, data: bytes) -> bool:
    return await asyncio.get_running_loop().run_in_executor(_disk, write_bytes, path, data)


async def save_json(path: Path, value) -> bool:
    return await asyncio.get_running_loop().run_in_executor(_disk, write_json, path, value)


def prune(root: Path, max_bytes: int, keep: frozenset[str] = frozenset()) -> int:
    """Delete the oldest files until `root` is under PRUNE_TO of max_bytes. `keep` holds paths relative to
    root (with forward slashes) that must stay. Returns how many files were deleted."""
    if max_bytes <= 0 or not root.is_dir():
        return 0
    files, total = [], 0
    for folder, _, names in os.walk(root):
        for name in names:
            p = Path(folder, name)
            try:
                st = p.stat()
            except OSError:
                continue
            total += st.st_size
            if p.relative_to(root).as_posix() not in keep:
                files.append((st.st_mtime, st.st_size, p))
    if total <= max_bytes:
        return 0
    deleted = 0
    for _, size, p in sorted(files, key=lambda f: f[0]):
        if total <= max_bytes * PRUNE_TO:
            break
        try:
            p.unlink()
        except OSError:
            continue
        total -= size
        deleted += 1
    return deleted


def prune_cache() -> int:
    """Apply settings.cache_max_mb to the app's cache."""
    from .prebuilt import prebuilt_names  # imported here: prebuilt uses this module's folder settings too

    return prune(settings.cache_dir, settings.cache_max_mb * 1_000_000, prebuilt_names())
