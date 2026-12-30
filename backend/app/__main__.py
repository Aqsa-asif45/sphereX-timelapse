"""Start the server with the HOST and PORT settings: python -m app (from the backend/ folder)."""

import uvicorn

from .config import settings

if __name__ == "__main__":
    uvicorn.run("app.main:app", host=settings.host, port=settings.port)
