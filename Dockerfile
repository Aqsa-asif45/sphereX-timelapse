# One image with the website and the API (see docs/DEPLOY.md).

# 1. Build the website
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2. The API, which also serves the website
FROM python:3.11-slim
WORKDIR /app/backend
COPY backend/requirements.txt backend/constraints.txt ./
RUN pip install --no-cache-dir -r requirements.txt -c constraints.txt
COPY backend/app ./app
COPY backend/data ./data
COPY --from=web /web/dist /app/frontend/dist

# Not root: only the cache folder can be written
RUN useradd --create-home --uid 1000 app && mkdir -p data/cache && chown app data/cache
USER app

# PORT is replaced by hosts that set their own. MALLOC_ARENA_MAX keeps memory low on small servers.
ENV PYTHONUNBUFFERED=1 MALLOC_ARENA_MAX=2 \
    HOST=0.0.0.0 PORT=8000 \
    CACHE_MAX_MB=2000 RATE_LIMIT_PER_MIN=120
EXPOSE 8000
CMD ["python", "-m", "app"]
