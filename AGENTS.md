# AGENTS.md - Task Tracker

## Project summary

Task Tracker is a learning-project task-management application with:

- A Python/FastAPI REST API for task and comment operations.
- SQLite persistence through SQLModel and SQLAlchemy, using a local `tasks.db` file.
- A single-file vanilla JavaScript kanban frontend at `frontend/index.html`.
- Automated pytest coverage for health, task, comment, and storage behavior.

The application code and tests are the current source of truth. `README.md` describes an earlier Module 1 scope and is inconsistent with the implemented task/comment API and frontend.

## Tech stack

- Python version: **not confirmed**. `README.md` says Python 3.10+; the Dockerfile and CI use Python 3.11.
- FastAPI 0.139.0
- Pydantic 2.13.4
- Uvicorn 0.50.2
- SQLModel 0.0.39 and SQLAlchemy 2.0.51
- SQLite local-file database
- pytest 9.1.1
- python-dotenv 1.2.2
- Vanilla HTML/CSS/JavaScript frontend with no confirmed build step

Sources: `requirements.txt`, `requirements.lock.txt`, `app/main.py`, `app/storage.py`, `frontend/index.html`, `Dockerfile`, and `.github/workflows/ci.yml`.

## Supported commands

From the repository root:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
pytest -v
```

Also supported by repository documentation and CI:

```bash
pytest -q
pytest -v --tb=short
pip install -r requirements.lock.txt
```

The Dockerfile supports building an image:

```bash
docker build -t task-tracker:dev .
```

A Docker run command is **not confirmed** by an exact repository command. Do not invent one; inspect the Dockerfile and project documentation before using Docker.

## Architecture and business rules

### API and persistence

- `app/main.py` exposes `/health`, task CRUD endpoints under `/tasks`, task-comment endpoints, and `/tasks/assignees`.
- `app/storage.py` initializes SQLite tables and persists tasks/comments in the local `tasks.db` file.
- The API returns `404` when a requested task or comment does not exist.
- Task lists can be filtered by status, priority, assignee, and case-insensitive title/description search.
- Comment lists are ordered oldest first.
- Task responses include a per-task `comment_count`.

### Task fields and validation

- Status values: `ToDo`, `InProgress`, `Done`.
- Priority values: `Low`, `Medium`, `High`.
- New tasks default to status `ToDo`, priority `Medium`, description `""`, and no assignee.
- Titles are trimmed, required, non-blank, and no more than 200 characters.
- Task create/update request schemas reject unknown fields.
- Updates are partial: only supplied fields change.
- Comment text must be a string, non-blank after trimming, and no more than 1000 characters.
- Comment-create request schemas reject unknown fields.

### Status transitions

Allowed status changes are:

- `ToDo -> InProgress`
- `InProgress -> Done`
- `Done -> InProgress`
- A transition to the current status is allowed.

Other status changes, including `ToDo -> Done` and `Done -> ToDo`, return HTTP 422.

Sources: `app/models.py`, `app/business_rules.py`, `app/main.py`, `app/storage.py`, and `tests/`.

## Module 5 guardrails

- Module 5 work is governance and grading work, not feature development.
- Be docs-first: prefer documentation review or documentation changes before proposing code changes.
- Default to read-only analysis.
- Use one bounded task per Codex thread.
- Do not modify `app/` unless the user explicitly authorizes one specific minimal fix.
- By default, edit only `docs/`. Changes outside `docs/` need explicit user approval.
- Before taking action, state the task, the files to inspect, and whether edit permission is needed.
- If a command, behavior, or rule is not supported by visible repository evidence, label it **not confirmed**.

## Security and governance

- Never paste, expose, log, or commit secrets, tokens, passwords, API keys, or `.env` contents.
- Do not run destructive or irreversible commands, including resets, broad deletes, or database deletion, without explicit authorization.
- Preserve existing user work and do not overwrite unrelated changes.
- Cite the actual repository files inspected for every repository claim.
- Do not invent findings, commands, test results, business rules, architecture details, or security conclusions.
- Keep every approved change narrow and verify it with supported, non-destructive commands.
