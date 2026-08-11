# Release Evidence

> **How to use this file.** Every line below must record something you *actually ran and
> observed* — paste the real command and its real output. Do not describe what the code
> "should" do. If a check fails, write down that it failed; a failed check that is honestly
> recorded is worth more than a blank or an optimistic guess.
> Delete these instruction blocks (the `>` quoted parts) once the file is filled in.

## Baseline

> Run each of these on your machine, then paste the result next to the field.
> - **Branch:** output of `git branch --show-current` (currently `final-project`).
> - **Date:** the date you ran these checks, not the date the file was created.
> - **Local app run command:** the exact command you used — `uvicorn app.main:app --reload --port 8000`.
> - **/health result:** with the app running, `curl http://localhost:8000/health`. Paste the
>   status code and the JSON body verbatim (it returns a `status` flag and a UTC `timestamp`).
> - **Frontend check:** serve `frontend/index.html` from an origin in the CORS allowlist in
>   `app/main.py` (e.g. Live Server on port 5500). Record what you saw: did the board load,
>   how many tasks rendered, did create/edit/delete work, any console errors.
> - **Test command:** the exact command — `pytest -v`.
> - **Test result:** the final pytest summary line, copied verbatim (e.g. `43 passed in 7.70s`).
>   If any test failed, say which one.

- Branch:
- Date:
- Local app run command:
- /health result:
- Frontend check:
- Test command:
- Test result:

## CI evidence

> Source of truth is `.github/workflows/ci.yml`.
> - **Workflow file:** the path — `.github/workflows/ci.yml`.
> - **Latest run link or note:** open the Actions tab on the GitHub remote
>   (`https://github.com/FarahEl-Banna/Task-Tracker-API/actions`), find the newest run for
>   your branch, and paste its URL plus whether it passed or failed.
> - **Test command used by CI:** copy the actual `run:` line that invokes pytest from the
>   workflow file — not the local command, the one CI uses.
> - **Shortcut check:** confirm CI cannot pass while tests are broken. Search the workflow for
>   `continue-on-error`, `|| true`, and any `if:` condition that would skip the pytest step.
>   State the search you ran and what it found. If any shortcut exists, that is a finding —
>   record it rather than omitting it.

- Workflow file:
- Latest run link or note:
- Test command used by CI:
- Shortcut check: no continue-on-error / no || true / pytest is not skipped.

## Docker evidence

> Source of truth is `Dockerfile` and `.dockerignore`. Every check here should be run against
> the running *container*, not your local venv.
> - **Build command:** the exact command you ran, e.g. `docker build -t task-tracker .`.
>   Note whether the build succeeded.
> - **Run command:** the exact command, e.g. `docker run --rm -p 8000:8000 task-tracker`.
> - **/health check:** `curl http://localhost:8000/health` while the container is running.
>   Paste the status code and body. This proves the image actually serves the app.
> - **Non-root check:** the Dockerfile creates a user `app` and sets `USER app`. Verify it at
>   runtime rather than trusting the file: `docker run --rm task-tracker id` and paste the
>   output (expect uid 1000, not 0/root).
> - **No-baked-secrets check:** confirm `.env` is not inside the image. `.dockerignore`
>   excludes `.env` and `.env.*`, but verify: `docker run --rm task-tracker ls -a /app` and
>   paste the listing showing no `.env` file.

- Build command:
- Run command:
- /health check:
- Non-root check, if implemented:
- No-baked-secrets check:

## Documentation claim-vs-reality log

> This is the audit table. Pick each claim your documentation makes (README, CLAUDE.md, ADRs),
> check it against the code, and record the outcome — one row per claim.
> - **Claim checked:** the specific statement, and where it appears.
> - **Evidence used:** the file and line, command, or test output you used to check it.
> - **Result:** true / false / partly true — be specific about what was wrong.
> - **Change made, if any:** what you edited to fix it, or "none" if you left it as-is.
>
> Include the claims that turned out to be **false** — those are the point of this log.
> Candidates worth checking in this repo: the README's description of project scope versus
> what `app/main.py` actually implements; the Python version stated in the README versus the
> version pinned in CI and in the Dockerfile; and the CORS origin allowlist in `app/main.py`.

| Claim checked | Evidence used | Result | Change made, if any |
|---|---|---|---|
| | | | |
| | | | |
| | | | |
