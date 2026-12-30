"""A simple limit per visitor on the endpoints that make NASA's archive work (search, cutouts, names,
catalogues). Off by default; the Docker image turns it on (RATE_LIMIT_PER_MIN). Kept in memory: it is meant
for one server process, which is how this app runs.

Each visitor has a bucket of `per_minute` points that refills steadily; every request costs points.
"""

import time

from starlette.datastructures import Headers
from starlette.responses import JSONResponse

# path prefix -> cost in points; anything else is free. One image alone is cheap: the page may ask for
# hundreds of them when batches are not available.
COSTS = {
    "/api/cutouts/one": 0.1,
    "/api/cutouts/batch": 1.0,
    "/api/observations": 1.0,
    "/api/resolve": 1.0,
    "/api/catalogs": 1.0,
    "/api/pixels": 1.0,
    "/api/flags": 1.0,
}
MAX_VISITORS = 10_000  # buckets kept in memory


class RateLimit:
    def __init__(self, app, per_minute: int, clock=time.monotonic):
        self.app, self.per_minute, self.clock = app, per_minute, clock
        self.buckets: dict[str, tuple[float, float]] = {}  # visitor -> (points left, when)

    def _take(self, who: str, cost: float) -> float:
        """Take points; returns 0 when allowed, else the seconds to wait."""
        now, rate = self.clock(), self.per_minute / 60
        left, at = self.buckets.pop(who, (float(self.per_minute), now))
        left = min(self.per_minute, left + (now - at) * rate)
        wait = 0.0 if left >= cost else (cost - left) / rate
        self.buckets[who] = (left if wait else left - cost, now)  # re-inserted last: the first is the longest idle
        if len(self.buckets) > MAX_VISITORS:
            self.buckets.pop(next(iter(self.buckets)))
        return wait

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and self.per_minute > 0:
            cost = next((c for p, c in COSTS.items() if scope["path"].startswith(p)), 0)
            if cost:
                wait = self._take(visitor(scope), cost)
                if wait:
                    seconds = int(wait) + 1
                    r = JSONResponse(
                        {"detail": f"Too many requests. Please try again in {seconds} s."},
                        429,
                        {"Retry-After": str(seconds)},
                    )
                    return await r(scope, receive, send)
        await self.app(scope, receive, send)


def visitor(scope) -> str:
    """The visitor's address, as told by the host's proxy (Cloudflare's own header, else X-Forwarded-For, whose
    first entry is the visitor and the rest are proxies). Someone could fake it to dodge the limit: this limit is
    for fair sharing; CUTOUT_CONCURRENCY and HTTP_CONCURRENCY are what cap the load."""
    h = Headers(scope=scope)
    told = h.get("cf-connecting-ip") or h.get("x-forwarded-for", "").split(",", 1)[0]
    return told.strip()[:64] or (scope.get("client") or ("unknown",))[0]
