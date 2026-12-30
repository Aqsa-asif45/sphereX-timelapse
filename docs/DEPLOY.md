# Putting TimeLens online

The website and the API run as **one Docker container** on one address. No API keys, passwords or database are
needed. The five challenge targets come pre-built, so they open quickly on a new server.

## Deploy on Render (free plan)

1. Push the project to GitHub.
2. Sign in at https://render.com with GitHub.
3. Choose **New > Blueprint** and pick this repository. Render reads `render.yaml` and the `Dockerfile`.
4. Choose **Apply** and wait for the build to finish.
5. Open the address Render shows (`https://….onrender.com`) and go through the check list below.

What the free plan means, from Render's documentation (read on 2026-12-30: https://render.com/docs/free):

- 512 MB of memory (the app peaked at 241 MB in our tests on Windows) and a tenth of a processor. A new place
  needs about 0.1 s of processor time for each of its 250 to 450 files, so expect a first search of **several
  minutes** there. The five pre-built targets do not need this. A paid plan with a full processor removes the wait.
- The server sleeps after 15 minutes without visitors; the next visit takes about a minute to wake it.
  Open the site a few minutes before showing it to someone.
- Downloaded data is lost when it restarts or sleeps. The five targets are part of the image, so they stay fast.

Any other host that runs a Dockerfile works too. It must send traffic to the port in the `PORT` variable
(8000 unless the host sets it) and can use `/api/health` as its health check.

## Check list after deploying

- `/api/health` says `"ok": true`.
- The home page shows the five targets with their moving previews.
- Each of the five targets opens and reaches "All … images ready".
- Refreshing an `/explore?q=…` page opens the same view again.
- A star that is not one of the five can be searched (the first time takes a while).

## Try the production version on your computer

```bash
cd frontend
npm run build
cd ../backend
.venv/Scripts/python -m app
```

Open http://localhost:8000. When `frontend/dist` exists, the backend serves it; build again after changing the
website. For daily work keep using the two development servers in the README.

With Docker installed: `docker build -t timelens .` and then `docker run -p 8000:8000 timelens`.

## Settings for a public server

The Docker image sets these; change them in the host's environment settings.

| Setting | In Docker | Meaning |
| --- | --- | --- |
| `CACHE_MAX_MB` | `2000` | The oldest cached files are deleted above this size (checked every 10 minutes); pre-built files stay |
| `RATE_LIMIT_PER_MIN` | `120` | Searches, image batches and lookups per visitor per minute |
| `HTTP_CONCURRENCY`, `CUTOUT_CONCURRENCY` | `24` | Lower them if the server runs out of memory |

Run one server process only: the request limit and the shared download limits are kept in memory.

## Updating versions

`backend/constraints.txt` pins the exact Python packages the app was tested with. After upgrading packages and
running the tests, update the versions there too.
