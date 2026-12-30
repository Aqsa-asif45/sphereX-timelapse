"""SPHEREx TimeLens API.

Run from the backend/ folder:
    .venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
Interactive API docs: http://localhost:8000/api/docs

In production (`python -m app`) it also serves the built website from frontend/dist: see docs/DEPLOY.md.
"""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager, suppress

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .config import USER_AGENT, settings
from .routers import catalogs, cutouts, health, observations, pixels, previews, resolve, status, targets
from .services.diskcache import prune_cache
from .services.prebuilt import seed_cache
from .services.ratelimit import RateLimit
from .services.website import add_website

PRUNE_EVERY_S = 600
# Threads for the heavy work (reading headers, making cutouts). Mostly Python, so more threads do not make it
# faster; with the default (up to 32) they kept other visitors' requests waiting for up to 4 s.
WORK_THREADS = 4


async def _keep_cache_small():
    while True:
        try:
            await asyncio.to_thread(prune_cache)
        except Exception:  # noqa: BLE001 (tidying up must never stop, or stop the server)
            logging.getLogger("uvicorn.error").exception("Could not tidy the cache")
        await asyncio.sleep(PRUNE_EVERY_S)


@asynccontextmanager
async def lifespan(app: FastAPI):
    asyncio.get_running_loop().set_default_executor(ThreadPoolExecutor(WORK_THREADS, "work"))
    # the five targets' pre-built 4' data (kept in git) into the cache, so a fresh clone is fast at once
    await asyncio.to_thread(seed_cache)
    # one shared HTTP client for every call to NASA, IRSA and MAST
    app.state.http = httpx.AsyncClient(
        headers={"User-Agent": USER_AGENT},
        timeout=httpx.Timeout(30, connect=10),
        limits=httpx.Limits(max_connections=settings.http_concurrency),
        follow_redirects=True,
    )
    # limits how many byte-range reads go to AWS at once, across all cutout requests
    app.state.s3 = asyncio.Semaphore(settings.http_concurrency)
    tidy = asyncio.create_task(_keep_cache_small()) if settings.cache_max_mb > 0 else None
    yield
    if tidy:
        tidy.cancel()
        with suppress(asyncio.CancelledError):
            await tidy
    await app.state.http.aclose()


app = FastAPI(
    title="SPHEREx TimeLens API",
    version=__version__,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
    lifespan=lifespan,
)

app.add_middleware(RateLimit, per_minute=settings.rate_limit_per_min)

# lets the Vite dev server (port 5173) call the API directly if needed
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

for r in (health, status, targets, resolve, observations, cutouts, pixels, catalogs, previews):
    app.include_router(r.router, prefix="/api")

add_website(app, settings.frontend_dist)  # answers every address the API does not
