# Release Evidence

## Baseline

- Branch: `final-project` (`git branch --show-current`)
- Date: 2026-08-22
- Local app run command: `./venv/Scripts/python.exe -m uvicorn app.main:app --port 8001` — note: ran on port **8001**, not 8000, because port 8000 was already occupied by a running `task-tracker-test` Docker container (see Docker evidence below) at the time this check was run.
- /health result: `curl http://localhost:8001/health` → `200 OK`, body `{"status":"ok","timestamp":"2026-08-22T11:48:00.122536+00:00"}`
- Frontend check: served `frontend/index.html` via `python -m http.server 5500` from the `frontend/` directory, opened `http://localhost:5500/index.html`, backend reachable via the `task-tracker:dev` Docker container on port 8000.
  - **First attempt failed**: board showed the error state ("Unable to load tasks right now."). Root cause: `app/main.py`'s CORS `allow_origins` had a typo, `"http://localhostt:5500"` (extra `t`) instead of `"http://localhost:5500"`, so the browser's `Origin: http://localhost:5500` header didn't match any allowlist entry and the request was blocked client-side. Confirmed via `curl -i -H "Origin: http://localhost:5500" http://localhost:8000/tasks` returning `200 OK` with no `access-control-allow-origin` header.
  - **Fix applied**: corrected the typo on `app/main.py:37` (`localhostt` → `localhost`), rebuilt the Docker image (`docker build -t task-tracker:dev .`), replaced the running container, verified the fix with the same curl check (now returns `access-control-allow-origin: http://localhost:5500`).
  - **Retest passed**: board loaded correctly. Verified in the live UI: create task, edit task (title and description), change priority, change status (drag/move between columns), search, add comments, delete a task — and confirmed deleting/editing one task did not affect or mix data with other tasks. No console errors reported.
- Test command: `./venv/Scripts/python.exe -m pytest -v`
- Test result: `51 passed, 4 warnings in 4.68s` (re-run 2026-08-22 after the PATCH-null-field fix below; committed baseline before that fix, checked via `git stash`, was `43 passed`)

## CI evidence

- Workflow file: `.github/workflows/ci.yml`
- Latest run link or note: https://github.com/FarahEl-Banna/Task-Tracker-API/actions/runs/31474480848 — "final project documents and notes commit." (CI #6), commit `8b42d8e`, branch `final-project`, triggered via push (Aug 11 2026, 11:43 GMT+3). **Passed** — total duration 22s, `test` job 18s.
- Test command used by CI: `pytest -v --tb=short` (`.github/workflows/ci.yml:32`)
- Shortcut check: read the full workflow file. It's a single linear job — checkout → setup-python (3.11) → cache pip → `pip install --upgrade pip` → `pip install -r requirements.lock.txt` → `pytest -v --tb=short` — with no `continue-on-error`, no `|| true`, and no `if:` condition anywhere in the file. CI cannot pass while tests are broken.

## Docker evidence

- Build command: `docker build -t task-tracker:dev .` — succeeded (exit code 0). Final output: `naming to docker.io/library/task-tracker:dev done`, all dependencies installed cleanly (FastAPI 0.139.0, SQLModel 0.0.39, uvicorn 0.50.2, etc., matching `requirements.txt`).
- Run command: container `task-tracker-test` was already running from an earlier session (`docker ps` showed it up 2 weeks, healthy, `0.0.0.0:8000->8000/tcp`). Verified with `docker inspect task-tracker-test --format '{{.Config.Image}}'` → `task-tracker:dev`, confirming it's this image published on port 8000.
- /health check: `curl -i http://localhost:8000/health` →
  ```
  HTTP/1.1 200 OK
  content-type: application/json

  {"status":"ok","timestamp":"2026-08-22T11:43:26.369139+00:00"}
  ```
- Non-root check: `docker exec task-tracker-test id` → `uid=1000(app) gid=1000(app) groups=1000(app)`. Confirmed non-root.
- No-baked-secrets check: `docker exec task-tracker-test ls -a /app` → `. .. app tasks.db`. No `.env` present. (`tasks.db` is created at runtime by the app on startup, not copied in by the Dockerfile — it only `COPY`s the `app` directory.)

## Bug fix evidence: PATCH /tasks/{id} explicit null on non-nullable fields

Bug: `TaskUpdate`'s field validators (`app/models.py`) were written as if every field were genuinely optional, but the underlying `Task` table columns (`app/models.py` `Task` model) are non-nullable strings. Sending an explicit JSON `null` for `title`, `status`, or `priority` in `PATCH /tasks/{id}` passed validation as `None` and then crashed with a 500 when SQLModel tried to write `None` into a `str` column. `description` had the same gap but with a less severe symptom: an explicit `null` silently wrote `None` into the description column instead of a normal `""`.

This is one bug class (validators not accounting for explicit `null` vs. "field omitted"), found on `title` first and then checked against every other `TaskUpdate` field for the same gap, not four unrelated changes.

Fixed in `app/models.py`:
- `TaskUpdate.validate_title` — now raises `ValueError("title cannot be null")` on `None` instead of returning `None` (previously it silently passed `None` through).
- `TaskUpdate.validate_status` / `TaskUpdate.validate_priority` — new validators added; both raise on explicit `None` (status/priority are meaningful state, so a `null` update is rejected the same way `title` is, rather than silently accepted).
- `TaskUpdate.validate_description` — new validator added; treats explicit `null` as "clear the description," normalizing it to `""` rather than rejecting it or writing `None`. `description` is treated differently from the other three fields because it's optional/free-text by design (`Task.description: str = ""` default) — "clear it" is a meaningful, safe request for this field in a way it isn't for `title`, `status`, or `priority`.
- `TaskCreate.validate_description` — same `None` → `""` normalization added on create, for consistency with the update path (previously `POST /tasks` with `"description": null` would also have written `None` into the column).

- Test command: `python -m pytest tests/test_tasks.py -k "title_null or title_omitted or status_null or priority_null or status_invalid_value or priority_invalid_value or description_null" -v`
- Test result:
  ```
  test_create_task_description_null_defaults_to_empty_string PASSED
  test_patch_task_title_null_returns_422 PASSED
  test_patch_task_title_omitted_leaves_title_unchanged PASSED
  test_patch_task_description_null_clears_description PASSED
  test_patch_task_status_null_returns_422 PASSED
  test_patch_task_priority_null_returns_422 PASSED
  test_patch_task_status_invalid_value_returns_422 PASSED
  test_patch_task_priority_invalid_value_returns_422 PASSED

  ======================== 8 passed, 4 warnings ========================
  ```
- Full suite (regression check): `python -m pytest -v` → `51 passed, 4 warnings in 4.68s`. Committed baseline before this fix (checked via `git stash`) was `43 passed` — the 8-test delta is exactly this bug-fix's new coverage, no other tests changed.

## Documentation claim-vs-reality log

| Claim checked | Evidence used | Result | Change made, if any |
|---|---|---|---|
| `CLAUDE.md` ("Project" section): "The README still describes an earlier 'Module 1' milestone (health check only, no CRUD, no frontend); the code has since grown well past that." | Read `README.md` in full — it has a "Midproject Additions" section documenting full task CRUD, status transitions, search/filters, comments, and the frontend, plus a "Final Project Notes" section documenting CI, Docker, governance, and the AI-collaboration process. | **False** (now stale) — README already documents current functionality; this `CLAUDE.md` characterization no longer matched the README's actual state. | Fixed — reworded `CLAUDE.md`'s "Project" section to describe the README's "Midproject Additions" / "Final Project Notes" sections instead of claiming it's stuck at Module 1, while still directing to the code/tests as source of truth for exact behavior. |
| `README.md` "What's Intentionally Not Here Yet": listed "Docker / containerization" as excluded from scope. | `Dockerfile` and `.dockerignore` exist at repo root; git log commit `a45a8b7` "docker files"; this file's own Docker evidence section confirms `docker build -t task-tracker:dev .` succeeds and the container serves `/health` successfully. | **False** at the time it was checked — Docker containerization had already been added to the project; the exclusion list was stale. | Already fixed (by the project owner, directly in the editor, concurrently with this audit): the Docker line now reads "added as a later, optional step; see Final Project Notes", and a new "Final Project Notes → Docker" section documents the build/run commands, non-root user, and healthcheck. Verified via `git diff README.md`. |
| `README.md` "Prerequisites": "Python 3.10+". | Local `venv/pyvenv.cfg` / `python --version` → `3.13.14`. CI (`.github/workflows/ci.yml:19`) pins `3.11`. `Dockerfile` (both build stages) uses `python:3.11-slim`. | **Partly true** — not contradicted (3.11 and 3.13 both satisfy "3.10+"), but imprecise: the only two environments actually verified to run this app (CI, Docker) are pinned to 3.11 specifically, and local dev is on a third version (3.13.14) not mentioned anywhere. | Fixed — `README.md` "Prerequisites" now states Python 3.11 specifically, noting it's the version pinned in CI/Dockerfile and the only one actually verified. |
| `CLAUDE.md` section 6 (CORS note): `allow_origins` contains `"http://localhostt:5500"`, "looks like a typo... [VERIFY] with whoever owns this file before 'fixing' it." | Reproduced live: frontend served at `http://localhost:5500` failed to load tasks (board showed the error state). `curl -i -H "Origin: http://localhost:5500" http://localhost:8000/tasks` returned `200` with **no** `access-control-allow-origin` header, confirming the browser-side block. Owner confirmed it was unintentional. | **Confirmed true** — it was a real, reproducible typo/bug, not a deliberate choice. | Fixed on `app/main.py:37` (`localhostt` → `localhost`). Docker image rebuilt (`docker build -t task-tracker:dev .`) and container redeployed. Retested: frontend fully functional — create, edit (title/description), status/priority changes, search, comments, delete, no cross-task data mixing, no console errors. |
