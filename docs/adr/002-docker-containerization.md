# Containerizing the Task Tracker API with a Multi-Stage Docker Build

## Context

Before this change, the repository had no container artifacts. The only automated verification was `.github/workflows/ci.yml`, which runs on `ubuntu-latest`, installs Python 3.11 via `actions/setup-python@v5`, installs dependencies from `requirements.lock.txt`, and runs `pytest -v --tb=short` directly on the runner — there was no packaged, runnable image of the service.

The application itself (`app/main.py`) is a FastAPI app exposing task and comment CRUD routes (`create_task`, `list_tasks`, `get_task`, `update_task`, `delete_task`, `add_comment_to_task`, `list_comments_for_task`, `delete_comment`) plus a `health_check` route at `GET /health` that returns `{"status": "ok", "timestamp": ...}`. Request validation is enforced by Pydantic models in `app/models.py` (`TaskCreate.validate_title`, `TaskUpdate.validate_title`, `CommentCreate.validate_text`), and persistence goes through SQLite via SQLModel (per ADR-001). Running the service required a developer to have a local Python environment with `requirements.txt` installed and to invoke `uvicorn app.main:app --reload` manually — there was no environment-independent way to run it.

## Decision

Add a single multi-stage `Dockerfile` at the repo root: a `builder` stage (`python:3.11-slim`) that installs dependencies into `/opt/venv`, and a `runtime` stage (`python:3.11-slim`) that copies only the venv and the `app/` source, runs as a non-root `app` user (UID 1000), and starts the service with `uvicorn app.main:app --host 0.0.0.0 --port 8000` (no `--reload`).

## Alternatives Considered

- **Single-stage build (`FROM python:3.11-slim`, `pip install` directly, run as root).** Rejected because it leaves pip's build artifacts and caches in the final image and runs the process as root by default, which was explicitly disallowed (the task required a fixed-UID non-root `app` user and `USER app` before `CMD`).
- **`python:3.11-alpine` as the base for smaller image size.** Rejected because the dependency set includes `SQLAlchemy`/`greenlet`, which ship musl-incompatible wheels on Alpine and would require a C toolchain in the build stage to compile from source, adding build time and attack surface for a marginal size win over `slim`.
- **`curl`-based `HEALTHCHECK`.** Rejected in favor of a Python stdlib `urllib.request` call against `http://127.0.0.1:8000/health`, avoiding an extra installed package (`curl`) in the runtime image purely to hit one endpoint the interpreter can already reach.
- **`docker-compose.yml` alongside the Dockerfile** (for local `db` volume + app orchestration). Not pursued — `CLAUDE.md`'s do-not rules explicitly exclude adding deployment tooling (Docker Compose, Kubernetes, CI/CD changes) without asking first, and the request was scoped to the Dockerfile itself.

## Trade-offs

- The two-stage layout means the `builder` and `runtime` stages must independently declare `ENV PATH="/opt/venv/bin:$PATH"` — Docker does not carry `ENV` across a new `FROM`, so the two stages are coupled by convention (same base image tag, same venv path) rather than enforced by the build.
- Copying only `/opt/venv` and `app/` keeps the runtime image lean but means anything the app might need at runtime outside those two paths (e.g., a `frontend/` static mount, if one were ever added to `main.py`) would silently be missing — the Dockerfile encodes an assumption that `app/main.py` never serves files outside `app/`.
- Running as a fixed non-root UID (1000) means the process cannot write outside directories explicitly `chown`'d to `app` — this is safe for `/app`, but `app/storage.py`'s `get_engine()` resolves the SQLite path as `Path(__file__).resolve().parent.parent / "tasks.db"`, i.e. inside `/app`. That works today, but any future change to write the DB elsewhere would need an explicit `chown` or volume permission fix.
- No volume is declared for `tasks.db`, so the image is optimized for a clean, reproducible container rather than data durability — every `docker run` without an explicit bind mount starts from an empty database.
- Removing `--reload` from `CMD` (required by the task) means the image is not useful for iterative development; a developer still needs the bare-metal `uvicorn --reload` workflow described in `CLAUDE.md` for day-to-day work, so the Dockerfile and the local dev workflow are now two distinct paths that must be kept in sync manually.

## Consequences

- `docker build -t task-tracker:dev .` and `docker run` were manually verified this session (image built, container reported `Health.Status: healthy`, `GET /health` returned `200`), but `.github/workflows/ci.yml` still only runs `pytest -v --tb=short` against a bare pip install — it does not build the image or exercise the `HEALTHCHECK`. Docker-specific regressions (e.g., a future change to `app/main.py`'s import path) would not be caught by CI.
- The `.dockerignore` added alongside the Dockerfile excludes `tests/`, `docs/`, `.github`, and `CLAUDE.md` from the build context, so the runtime image contains no test code or project documentation — anyone debugging inside a running container only has `app/` and the installed dependencies to work with.
- Because `CORSMiddleware` in `app/main.py` still allowlists `http://localhostt:5500`, `http://127.0.0.1:5500`, and `http://localhost:5173`, a browser-based frontend talking to the containerized API on a different host/port (e.g., a non-localhost deployment target) would be blocked by CORS; containerizing the backend does not by itself change this.

## Open Questions

- Should `.github/workflows/ci.yml` be extended to run `docker build` and a container smoke test (hitting `/health`) so Docker-specific breakage is caught in CI rather than relying on manual verification?
- Is the SQLite database inside the container meant to be ephemeral (consistent with this being a "Module 1" learning project per ADR-001), or is a bind-mounted `tasks.db` expected for any persistence across container restarts — this hasn't been decided either way.
- `CLAUDE.md` flags that the local `venv/pyvenv.cfg` reports Python 3.13.14 while `README.md` says "3.10+" and is itself unverified against the course's actual target; the Dockerfile pins `python:3.11-slim` independent of that unresolved question — should the container's Python version be reconciled with whichever version turns out to be authoritative?
- Should the CORS allowlist in `app/main.py` be revisited for containerized/non-localhost deployments, or is the container only ever intended to be run against a frontend also served from one of the existing allowlisted origins?
