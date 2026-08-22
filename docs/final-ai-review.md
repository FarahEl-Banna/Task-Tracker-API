# Final AI Review and Ownership Evidence

## AGENTS.md guardrails

- Repo-specific stack and commands included: yes — `AGENTS.md` lines 14-52 list the pinned versions with their sources (`requirements.txt`, `requirements.lock.txt`, `Dockerfile`, `.github/workflows/ci.yml`) and label the Python version and the Docker run command **not confirmed** rather than guessing them.
- Docs-first/read-first guardrail included: yes — `AGENTS.md:92-93` ("Be docs-first: prefer documentation review or documentation changes before proposing code changes" and "Default to read-only analysis").
- Unexpected app/frontend edits rule included: yes — `AGENTS.md:95-96` ("Do not modify `app/` unless the user explicitly authorizes one specific minimal fix" and "By default, edit only `docs/`").

## app/ change made this pass (protected-path exception)

Per the ground rule that `app/` may only change for a small bug fix, security fix, or documentation-supported correction, one change was made to `app/models.py` this pass: `TaskUpdate`'s (and, for the description case, `TaskCreate`'s) field validators did not account for an explicit JSON `null` on `title`, `status`, `priority`, or `description`, letting `None` reach non-nullable `str` columns on the `Task` table and crash `PATCH /tasks/{id}` with a 500 (found first on `title`, then checked against the other three fields for the same gap). `title`/`status`/`priority` now reject an explicit `null` with 422; `description` normalizes an explicit `null` to `""` instead, since it's an optional free-text field where "clear it" is a legitimate request. Also touched: the CORS `allow_origins` typo fix (`localhostt` → `localhost`) in `app/main.py`. Full evidence, the exact diff rationale, and regression test results (8 new tests, 51/51 passing) are in `docs/release-evidence.md` under "Bug fix evidence."

## AI code review mini-log

| AI comment | Grade: Useful / Noise / Wrong | Reason | Verification or decision |
|---|---|---|---|
| AI suggested user stories for the new feature. | Useful | It helped define the feature from the user's perspective and identify expected behavior. | I reviewed the stories, revised some, and removed others that did not match the project requirements. |
| AI proposed containerization and a CI workflow (Dockerfile, `.github/workflows/ci.yml`). | Noise | Deployment steps (Docker, CI/CD) were on the project's explicit out-of-scope list, so the suggestion arrived unprompted and cost me a scope decision I had not asked for. | I did not accept it as scope-neutral. I checked the out-of-scope list first, decided deployment was in scope for this module, and recorded that decision in `docs/adr/002-docker-containerization.md` before keeping the files. |
| AI identified which packages were missing from the dependency file after CI failed. | Useful | The failure output alone did not name every absent package; the AI mapped the failing imports back to the specific requirements that needed adding. | I confirmed each named package was genuinely imported by the application before adding it, rather than adding the list as given (commit `3316d3f`). |

## AI security mini-review

| Finding | File evidence | Grade: Valid / False Positive / Noise | Reason | Next action |
|---|---|---|---|---|
| SEC-001 — Stored XSS: API-sourced assignee, comment, title, and description values are interpolated into `innerHTML` without escaping. | `frontend/index.html:689`, `:752`, `:926` | Valid | I read all three cited lines and confirmed the interpolation, then searched the whole file and found no escaping helper anywhere in it. The values originate from user-submitted task and comment data, so the path from input to unescaped render is real. | Render untrusted values through `textContent`/DOM APIs instead of raw `innerHTML`, and add regression tests using HTML and script payloads. |
| SEC-002 — All task and comment data is readable and writable with no authentication or authorization. | `app/main.py:61`, `app/main.py:209`, `Dockerfile:38` | Valid, but an intentional documented exclusion | Confirmed: no route in `main.py` carries an identity or permission dependency. The technical claim is accurate, but ADR-001 excludes authentication and multi-tenancy from course scope on purpose, so the AI's "High severity" framing treated a documented boundary as an oversight. Graded *Partially correct* in `docs/security-review.md` for that reason. | Keep the service local and private for course use. Add authentication and per-resource authorization before any shared or Internet-facing deployment — backlog rank 2. |
| SEC-003 — CORS permits the opaque `null` origin along with wildcard methods and headers. | `app/main.py:34`, confirmed at `app/main.py:36-44` | Valid, but deprioritized | Confirmed in the allowlist. The risk is genuine — a `file://`-opened page sends `Origin: null` and would be allowed to make unauthenticated writes — but it only becomes exploitable in combination with SEC-002, and stays low-risk while the service runs local-only. | Remove `null` and allow only exact development frontend origins; sequence this after the authentication work rather than treating CORS as authorization. |

## Manual security check

Reading the code myself, rather than reviewing what the AI returned, surfaced three issues none of the AI findings covered.

First, the list-filter search wraps user input in SQL `LIKE` wildcards without escaping it: `search_term = f"%{search.strip()}%"` at `app/storage.py:222-226`. A `%` or `_` typed by the user is treated as a wildcard instead of literal text. This is not SQL injection — the query is still parameterized through `.ilike()` — but it lets user input silently change the meaning of the query, and it needs validation on both the frontend before the request is sent and the backend before the term reaches the database.

Second, `/docs`, `/redoc`, and `/openapi.json` are exposed unconditionally at `app/main.py:28-32`, with no `docs_url=None` and no environment gate. This matters because of what it combines with: anyone who can reach the API gets a complete interactive map of every unauthenticated CRUD endpoint, which turns SEC-002 from "endpoints exist" into "endpoints are documented and ready to call."

Third, task and comment IDs are sequential autoincrement integers (`app/models.py:26`, `:131`) with no ownership check. This is not exploitable beyond what SEC-002 already permits, but it is worth recording now: if authentication is added later without a matching per-object authorization check, sequential IDs make insecure direct object reference trivial rather than requiring any guessing effort.

All three are the kind of finding that only comes from tracing how the pieces interact, which is why reading the code independently mattered even after an AI pass had already run.

## One AI output I rejected or corrected

The AI reported SEC-002 — no authentication or authorization on any route — as a High-severity security defect. I verified the technical claim and it was accurate: no route in `app/main.py` carries an identity or permission dependency. I did not accept the finding as written, because the severity framing was wrong for this repository. ADR-001 documents authentication and multi-tenancy as deliberate scope exclusions for the course project, so the AI was reporting a decision that had already been made and recorded as though it were an oversight nobody had noticed.

Instead of accepting or dismissing it, I regraded it as *Partially correct* in `docs/security-review.md`, kept the technical evidence, and rewrote the next step to match the real situation: keep the service local and private for course use, and treat authentication as a hard prerequisite before any shared or Internet-facing deployment. I also carried it into the unfixed backlog at rank 2 rather than closing it. The finding stays visible as a deployment blocker without being miscounted as a bug in work that was scoped this way on purpose.

## Three AI usage rules

1. Never paste: secrets, tokens, passwords, API keys, or `.env` contents into any AI tool — the same rule already stated in `AGENTS.md:102`, applied to prompts and pasted context, not just committed files.
2. Always verify: open every file and line an AI output cites and confirm the claim holds before accepting it. This is how all six SEC findings were checked, and it is what separated the accurate claims from the ones whose severity or framing needed correcting.
3. Record AI contributions by: logging each AI finding in `docs/` with an explicit grade and a reason, so that accepted and rejected output are both traceable — the pattern used in `docs/security-review.md` and in this file.

## Ownership statement

I am comfortable submitting this repository as my own work because every AI claim in it was independently verified before it was accepted. For each of the six security findings I opened the cited file and line, confirmed or disputed the claim against the actual code, and recorded a grade with the reasoning behind it — which is how SEC-002 and SEC-003 ended up regraded as *Partially correct* rather than accepted at the severity the AI assigned. I also read the code independently rather than only reviewing AI output, which is where the unescaped `LIKE` wildcards, the ungated `/docs` endpoints, and the sequential-ID enumeration risk came from; none of those appeared in any AI finding. Where AI suggestions fell outside the project's documented scope, such as the unprompted containerization and CI work, I made the scope decision myself and recorded it in an ADR instead of letting the tool expand the project by default. The judgment about what was true, what mattered, and what belonged in this project is mine, and the record in `docs/` shows how each of those calls was reached.
