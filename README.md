# Task Tracker API

A Task Tracker REST API, built with Python and FastAPI, with a SQLite +
SQLModel storage layer and a vanilla-JS kanban frontend.

This started as **Module 1**: a minimal FastAPI skeleton with just a health
check endpoint. It has since grown to include full task CRUD, a status
state machine, search/filtering, task comments, and a frontend — see the
[Midproject Additions](#midproject-additions) section below for what was
added and why. `app/main.py`, `app/models.py`, `app/business_rules.py`, and
the tests are the source of truth for current behavior.

The storage layer (SQLite + SQLModel) is documented ahead of time in
[`docs/adr/001-storage-layer.md`](docs/adr/001-storage-layer.md) so the
reasoning is recorded alongside the database code.

## Final Project

Branch reviewed: `final-project`

### What this submission demonstrates

- Existing Task Tracker app still runs inside the intended course scope —
  no new product features; the only `app/` changes are the two documented
  bug fixes in `docs/release-evidence.md` / `docs/final-ai-review.md`.
- CI (`.github/workflows/ci.yml`) runs the pytest suite on push and pull
  request, with no shortcuts (`continue-on-error`, `|| true`, skipped
  tests).
- Docker image builds and runs with `/health` returning 200, as a non-root
  user, with no `.env`/secrets baked in.
- AI review, security, and ownership evidence is in `docs/`.

### How to run locally

```bash
python -m venv venv
source venv/bin/activate      # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
curl http://localhost:8000/health
```

### How to run tests

```bash
pytest -v
```

### How to run with Docker

```bash
docker build -t task-tracker:dev .
docker run --rm -p 8000:8000 task-tracker:dev
curl http://localhost:8000/health
```

### Evidence files

- [`docs/release-evidence.md`](docs/release-evidence.md)
- [`docs/final-ai-review.md`](docs/final-ai-review.md)
- [`docs/ai-playbook.md`](docs/ai-playbook.md)

### AI assistance summary

AI helped draft or review: CI, Docker, docs, security, debugging.

I verified the work by: running the full pytest suite (51 passed), curling
`/health` locally and in Docker, reviewing every AI-cited file/line by hand,
and manually exercising the frontend against a live backend.

One AI suggestion I rejected or corrected: an AI security finding graded
missing authentication as a "High severity" defect; I downgraded it to
*Partially correct* in `docs/security-review.md` because it's a documented,
intentional scope exclusion (see ADR-001), not an oversight — see
`docs/final-ai-review.md` for the full reasoning.

## Project Structure

```
task-tracker/
├── app/
│   ├── __init__.py
│   ├── main.py            # FastAPI app instance, CORS, /health + /tasks + /comments routes
│   ├── models.py          # TaskStatus/TaskPriority enums, Task/Comment tables, request/response schemas
│   ├── business_rules.py  # Status-transition state machine + comment text validation
│   ├── storage.py         # All DB access (SQLite via SQLModel engine)
│   ├── config.py          # Loads PORT / APP_ENV from .env
│   └── routers/
│       └── __init__.py    # Empty placeholder for future route modules
├── frontend/
│   └── index.html          # Single-file kanban UI (HTML/CSS/JS, no build step)
├── tests/
│   ├── __init__.py
│   ├── conftest.py         # Shared pytest fixtures
│   ├── test_health.py      # Test for the /health endpoint
│   ├── test_tasks.py       # API-level CRUD + status transition + filter tests
│   ├── test_comments.py    # Task comments tests
│   ├── test_storage.py     # Storage-layer tests (own tmp-path engine)
│   └── verify_a.py         # Standalone verification script (not a pytest module)
├── docs/
│   └── adr/
│       └── 001-storage-layer.md
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Prerequisites

- Python 3.11 (the version pinned in CI and in the Dockerfile — the only
  versions this app is actually verified against; other 3.x versions may
  work but aren't confirmed)
- pip

## Why SQLite?

SQLite is the lightest practical database for this project because it needs
no separate server process, no installation of a database engine, and no
network configuration. It stores data in a single local file, which makes it
ideal for a learning project, local development, and small demos.

### Install SQLite

SQLite is often already available on macOS and Linux. On Windows, the
simplest approach is to install the official SQLite tools from the SQLite
website or use Python's built-in sqlite3 support, which is already available
through the standard library.

If you want the standalone CLI tools, download them from:

https://www.sqlite.org/download.html

### Make it work with FastAPI

The project uses SQLModel with a SQLite engine created from a local file,
so FastAPI can work with it without a separate database server. The app
creates the schema automatically on startup and uses a simple engine object
for database operations.

## Setup

1. Clone or copy this project locally, then move into it:

   ```bash
   cd task-tracker
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv venv
   source venv/bin/activate      # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

   If you want to pin the exact versions you actually installed, verify them
   with `pip freeze` and then overwrite the requirements file when you are
   happy with the result:

   ```bash
   pip freeze > requirements.txt
   ```

4. Copy the example environment file and adjust if needed:

   ```bash
   cp .env.example .env
   ```

## Running the App

Start the development server with auto-reload:

```bash
uvicorn app.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`.

### Running the Frontend

The frontend is a single static file with no build step:
`frontend/index.html`. Open it directly in a browser, or serve it with any
static file server (e.g. VS Code's Live Server on port 5500). It talks to
the API via the hardcoded `API_BASE` constant near the top of the file
(`http://localhost:8000` by default) — make sure the backend is running
first, and that `API_BASE` matches wherever the API is actually served.

## Testing the Health Endpoint

With the server running, in another terminal:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "ok",
  "timestamp": "2026-07-07T12:34:56.789012+00:00"
}
```

## Running Automated Tests

```bash
pytest -v
```

This runs the full test suite:

- `test_health.py` — `/health` returns HTTP 200 with the expected JSON shape.
- `test_tasks.py` — task CRUD, status-transition validation, and the
  search/filter query params, via `TestClient`.
- `test_comments.py` — adding, listing, and deleting task comments.
- `test_storage.py` — storage-layer behavior against its own tmp-path
  SQLite engine, independent of the API layer.

## API Docs (Swagger UI)

FastAPI automatically generates interactive API documentation. With the
server running, open:

```
http://localhost:8000/docs
```

You'll see all `/health`, `/tasks`, and `/comments` endpoints listed, with
the ability to try them directly from the browser. An alternative ReDoc
view is also available at `http://localhost:8000/redoc`.

## What's Intentionally Not Here Yet

The following are deliberately excluded from the current scope:

- Authentication / user accounts
- Multi-tenancy
- Cloud deployment
- Notifications / real-time updates
- Docker / containerization for local development — added as a later,
  optional step; see [Final Project Notes](#final-project-notes) below.

## Midproject Additions

The following features were added on the `mid-course-project` branch, on
top of the original Module 1 skeleton:

### Task CRUD

Full create/read/update/delete for tasks, backed by the SQLite + SQLModel
storage layer:

- `POST /tasks` — create a task (`title`, `description`, `status`,
  `priority`, `assignee`).
- `GET /tasks` — list tasks.
- `GET /tasks/{task_id}` — get a single task.
- `PATCH /tasks/{task_id}` — partial update; only fields present in the
  request body are changed.
- `DELETE /tasks/{task_id}` — delete a task.

Status transitions are enforced by a state machine in
`app/business_rules.py`, applied only when `status` is present in a PATCH
body: `ToDo -> InProgress`, `InProgress -> Done`, `Done -> InProgress`, and
same-status no-ops. Any other transition (e.g. `ToDo -> Done` directly)
returns `422` with the list of allowed transitions.

### Search + Combined Filters

`GET /tasks` accepts optional query params that can be combined:

- `status` — exact match against `TaskStatus`.
- `priority` — exact match against `TaskPriority`.
- `assignee` — exact match against assignee name.
- `search` — case-insensitive substring match against title or description.

`GET /tasks/assignees` returns the distinct, non-empty assignee names
across all tasks, used to populate the frontend's assignee filter dropdown.

The frontend toolbar (`frontend/index.html`) exposes this as a search box
plus assignee/priority dropdowns and a "Clear filters" button; filtering
happens client-side against the already-fetched task list.

### Task Comments

Each task can have comments, stored in their own `comments` table
(`app/models.py`), linked by `task_id`:

- `POST /tasks/{task_id}/comments` — add a comment (`text`, non-blank,
  max 1000 characters — validated in `app/business_rules.py`).
- `GET /tasks/{task_id}/comments` — list a task's comments, oldest first.
- `DELETE /comments/{comment_id}` — delete a comment.

Each task response includes a `comment_count`. The frontend surfaces
comments through a per-task "Comments" modal for viewing, adding, and
deleting.

### Frontend

`frontend/index.html` is a single-file vanilla-JS kanban board (no
framework, no build step) covering:

- A three-column board (`ToDo` / `InProgress` / `Done`) with per-column
  empty states.
- Create/edit task modal (`modalMode` is `'create'` or `'edit'`, driving
  whether it `POST`s or `PATCH`es).
- The search/filter toolbar and comments modal described above.
- Loading/ready/error UI states (`boardState`) while talking to the API.

## Final Project Notes

Beyond the midproject features above, the final project pass added CI,
containerization, and a documented AI-collaboration process.

### CI

A GitHub Actions workflow (`.github/workflows/ci.yml`) runs on every push
and on pull requests into `main`: it installs Python 3.11, installs the
pinned `requirements.lock.txt`, and runs `pytest -v --tb=short`. There are
no shortcuts — no `continue-on-error`, no `|| true`, no conditional skips —
so CI cannot pass while tests are failing.

### Docker

Local development doesn't need Docker — the `uvicorn` workflow described
above is the primary path. Docker was added as a later, optional step for
running the API as a packaged container (e.g. for deployment). A
multi-stage `Dockerfile` (plus `.dockerignore`) builds a `builder` stage
that installs dependencies into a virtualenv, and a `runtime` stage that
copies only the venv and `app/`, runs as a non-root user (`app`, UID 1000),
and starts Uvicorn without `--reload`.

Build the image:

```bash
docker build -t task-tracker:dev .
```

Run the container:

```bash
docker run --rm -p 8000:8000 task-tracker:dev
```

The image includes a container `HEALTHCHECK` against `GET /health`. The
SQLite database is not persisted across container restarts unless you add
a bind mount. See
[`docs/adr/002-docker-containerization.md`](docs/adr/002-docker-containerization.md)
for the full design rationale, alternatives considered, and known open
questions (e.g. CI doesn't currently build or smoke-test the image).

### Governance

[`AGENTS.md`](AGENTS.md) defines guardrails for AI agents working in this
repository: default to read-only, docs-first analysis; edit only `docs/`
unless a user explicitly authorizes a specific minimal code fix; never
paste or commit secrets; and label anything not backed by repository
evidence as "not confirmed" rather than inventing it.

### Agents / AI Collaboration Process

The final project pass documents how AI tools were used and verified,
rather than treating AI output as authoritative by default:

- [`docs/ai-playbook.md`](docs/ai-playbook.md) — personal rules for when AI
  is/isn't used, and how its output gets reviewed.
- [`docs/security-review.md`](docs/security-review.md) and
  [`docs/final-ai-review.md`](docs/final-ai-review.md) — an AI-assisted
  security review (six findings) cross-checked line-by-line against the
  code, including cases where an AI-assigned severity was downgraded (e.g.
  missing auth is a documented scope exclusion, not an oversight) and
  findings the AI missed entirely (unescaped `LIKE` wildcards,
  unconditionally exposed `/docs`, sequential IDs).
- [`docs/release-evidence.md`](docs/release-evidence.md) — a log of
  commands actually run and their real output (local run, CI run, Docker
  build/run, a bug-fix regression check), plus a claim-vs-reality audit of
  this README and `CLAUDE.md` against the code.
