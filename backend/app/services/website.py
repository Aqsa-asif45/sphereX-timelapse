"""Serve the built website (frontend/dist) from the same server as the API, so one address does everything.

Only used when the build exists; in development Vite serves the pages instead. Page addresses such as
/explore?q=... all get index.html (the browser picks the page); a missing file under /assets is a real 404.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from starlette.middleware.gzip import GZipMiddleware
from starlette.staticfiles import StaticFiles


class HashedFiles(StaticFiles):
    """Vite puts a hash in every file name under /assets, so browsers may keep them for good."""

    def file_response(self, *args, **kwargs):
        r = super().file_response(*args, **kwargs)
        r.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return r


def add_website(app: FastAPI, dist: Path) -> bool:
    """Add the website. Returns False when there is no build."""
    dist = dist.resolve()
    index = dist / "index.html"
    if not index.is_file():
        return False
    if (dist / "assets").is_dir():
        app.mount("/assets", GZipMiddleware(HashedFiles(directory=dist / "assets"), minimum_size=1000))

    # The router's default runs only when no route matched, so the API keeps its own 404 and 405 answers
    # (a catch-all route would take over "wrong method" requests).
    not_found = app.router.default

    async def page(scope, receive, send):
        path = scope.get("path", "").lstrip("/")
        is_page = scope["type"] == "http" and scope["method"] in ("GET", "HEAD")
        if not is_page or path == "api" or path.startswith("api/") or "\0" in path:
            return await not_found(scope, receive, send)
        file = (dist / path).resolve()
        if path and file.is_relative_to(dist) and file.is_file():  # favicon, backdrop; never outside dist
            r = FileResponse(file, headers={"Cache-Control": "public, max-age=3600"})
        else:
            r = FileResponse(index, headers={"Cache-Control": "no-cache"})  # a new version shows at once
        await r(scope, receive, send)

    app.router.default = page
    return True
