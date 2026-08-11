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

- Python 3.10+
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

### Docker for later deployments

Docker is not required for local development, but it is useful later when you
want to package the API consistently for deployment. A future step could be
to run the FastAPI app in a container and mount the SQLite file into a
persistent volume so the database survives container restarts.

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
- Docker / containerization
- Cloud deployment
- Notifications / real-time updates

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
