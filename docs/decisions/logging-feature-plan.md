# Task-Activity Logging Feature Plan

## Generic Plan

### Data Model

- Add an activity/comment record associated with exactly one task.
- Fields: `id` (server-generated UUID string), `task_id` (required task reference), `author` (required 1–100-character string), `body` (required 1–2,000-character string), and `created_at` (server-generated UTC datetime).
- Decide whether activities are immutable. A simple first version commonly supports creation and listing only.

### API Routes

- `POST /tasks/{task_id}/activities`: accept `author` and `body`; confirm the task exists; validate input; return the created activity.
- `GET /tasks/{task_id}/activities`: confirm the task exists and return its activities in a documented order, typically oldest first.
- Optional future routes: edit or delete an activity, if product requirements permit them.

### Tests

- Test generated UUIDs and UTC timestamps, required and boundary validation, unknown/malformed input behavior, nonexistent tasks, task scoping, and ordering.
- Add coverage for edit or delete behavior only if those routes are included.

### Frontend Changes

- Add an activity section to a task detail view, drawer, or modal.
- Display author, body, and a readable timestamp; provide author/body inputs and loading, empty, validation, and error states.
- Safely render user-entered activity text.

### Migration or data-shape notes

- Store activities separately and associate them with `task_id`.
- Consider indexing `task_id`, or `(task_id, created_at)` for growing histories.
- Decide whether task responses embed activities, include an activity count, or retrieve activities separately.

### Open Questions

- Does activity mean user comments only, or also automated task events?
- How are authors identified, and are activities editable or deletable?
- What text format, pagination, deletion-retention, and audit behavior are required?

## Repo-Grounded Plan

### Data Model

The repository already has a comment feature rather than a separate activity-log model:

- `app/models.py` defines a SQLModel table `Comment` with an integer database primary key, integer `task_id` foreign key, `text`, and UTC `created_at`.
- `CommentCreate` accepts only `text`; `CommentResponse` serializes IDs as strings.
- `app/storage.py` converts the internal integer IDs to string values in API responses.

For the requested feature, evolve the existing `Comment` concept into the task activity entry rather than adding a parallel table. This avoids two competing mechanisms for comments/activity entries and preserves the established routes and frontend modal.

Planned model changes:

- Keep the model in `app/models.py`, alongside `Task`, `CommentCreate`, and `CommentResponse`.
- Change the persisted comment identifier from the current auto-increment integer to a server-generated UUID string primary key, matching the requested `id: string UUID`.
- Keep the task relationship explicit. The existing database task primary key is integer-based, so the implementation should retain an integer database foreign key while returning it as a string at the API boundary, following the current task/comment response convention.
- Rename `text` to `body` and add `author`.
- Generate `created_at` on the server using the existing UTC-aware pattern in `app/models.py` and `app/storage.py`.
- Add validation schemas: `author` must be a trimmed, non-blank string from 1 to 100 characters, and `body` must be a trimmed, non-blank string from 1 to 2,000 characters. Reject unknown fields with the existing `ConfigDict(extra="forbid")` convention.

The existing comment validation lives in `app/business_rules.py` and is limited to `text` with a 1,000-character maximum. It should be revised or replaced with author/body-specific validation in the same location to preserve the project’s validation pattern.

### API Routes

`app/main.py` already exposes comment routes. Preserve their URL structure and redefine their request/response contracts for activity entries.

| Method | Path | Request body | Success response | Error cases |
| --- | --- | --- | --- | --- |
| `POST` | `/tasks/{task_id}/comments` | `author`, `body` | `201 Created` with `id`, `task_id`, `author`, `body`, `created_at` | `404` if task does not exist; `422` for missing, non-string, blank, too-long, or unknown request fields |
| `GET` | `/tasks/{task_id}/comments` | None | `200 OK` list of activity entries, oldest first | `404` if task does not exist |
| `DELETE` | `/comments/{comment_id}` | None | `204 No Content` | `404` if the activity entry does not exist or its UUID is malformed/unresolvable under the chosen storage behavior |

Keep the existing `comment_count` in `TaskResponse`. `app/storage.py` already calculates this count from the `Comment` table, so counts should continue to work after the identifier and field changes.

Each response entry contains:

- `id`: UUID string
- `task_id`: task reference exposed as a string, consistent with current API responses
- `author`: normalized author string
- `body`: normalized body string
- `created_at`: server-generated UTC datetime

No update route is planned because the current feature only supports create, list, and delete. Whether activity records should be immutable is an open product decision.

### Tests

Follow the existing `pytest` and `fastapi.testclient.TestClient` style in `tests/test_comments.py`; fixtures in `tests/conftest.py` reset storage before and after each test.

#### Happy path

- `test_add_comment_valid_returns_201_with_full_activity_body`
- `test_add_comment_generates_uuid_string_id`
- `test_add_comment_generates_utc_created_at`
- `test_list_comments_returns_author_and_body`
- `test_list_comments_returns_ordered_oldest_first`
- `test_list_comments_empty_returns_200_and_empty_list`
- `test_delete_comment_returns_204`
- `test_comment_count_increases_after_activity_is_created`
- `test_delete_comment_decreases_task_comment_count`

#### Validation

- `test_add_comment_missing_author_returns_422`
- `test_add_comment_missing_body_returns_422`
- `test_add_comment_non_string_author_returns_422`
- `test_add_comment_non_string_body_returns_422`
- `test_add_comment_blank_author_returns_422`
- `test_add_comment_blank_body_returns_422`
- `test_add_comment_author_at_100_chars_returns_201`
- `test_add_comment_author_at_101_chars_returns_422`
- `test_add_comment_body_at_2000_chars_returns_201`
- `test_add_comment_body_at_2001_chars_returns_422`
- `test_add_comment_unknown_field_returns_422`

#### Edge cases

- `test_add_comment_task_not_found_returns_404`
- `test_list_comments_task_not_found_returns_404`
- `test_delete_comment_not_found_returns_404`
- `test_delete_comment_invalid_uuid_returns_404`
- `test_delete_comment_does_not_affect_other_task_activities`
- `test_list_comments_with_equal_timestamps_has_deterministic_order` if ordering needs a tie-breaker beyond `created_at`
- `test_existing_task_operations_continue_to_return_comment_count`
- Storage-layer tests in `tests/test_storage.py` for UUID persistence, task association, and migrated/backfilled records if a migration is added.

Existing tests using `{ "text": ... }` in `tests/test_comments.py` and the `created_comment` fixture in `tests/conftest.py` must be updated to use `author` and `body`.

### Frontend Changes

Only `frontend/index.html` is expected to change because it contains the complete HTML, CSS, and JavaScript frontend.

The existing UI already has a per-task Comments modal, a list with timestamps, a single text input, an Add comment button, per-comment delete controls, and client-side validation using `MAX_COMMENT_LENGTH = 1000`.

Planned user-visible changes:

- Rename the modal and card action to **Activity** or **Activity log** if the team wants the terminology to reflect the new feature. Keeping **Comments** is also viable if entries remain exclusively user-authored.
- Replace the one-line comment input with an **Author** input and a **Body** textarea or larger input appropriate for up to 2,000 characters.
- Show each entry’s author, body, and formatted creation timestamp.
- Update frontend validation to enforce the 100-character author limit and 2,000-character body limit before submitting.
- Send `{ author, body }` to the existing `POST /tasks/{task_id}/comments` route.
- Render `author` and `body` from list responses instead of the current `text`.
- Keep the existing loading, API-error, modal-close, and delete handling patterns.

The current frontend inserts comment text via template HTML. Any implementation should also review safe rendering of author/body because activity content is user-supplied.

### Migration Notes

`app/storage.py` initializes schemas with `SQLModel.metadata.create_all(engine)`. This creates missing tables but does not alter an existing SQLite `comments` table. Therefore, the feature requires an explicit migration strategy for existing `tasks.db` data.

Current persisted comment shape:

- integer `id`
- integer `task_id`
- `text`
- `created_at`

Target shape requires UUID IDs, `author`, and `body`. A safe migration must:

1. Preserve existing comment rows where possible.
2. Create UUIDs for legacy integer comment IDs.
3. Copy `text` into `body`.
4. Supply a deliberate legacy author value, such as `Unknown` or `Legacy import`, unless the team decides to discard existing comments.
5. Preserve `task_id` and `created_at`.
6. Replace or retire the old table only after successful copy and verification.

The current task deletion path in `app/storage.py` deletes a `Task` directly and does not explicitly delete associated comments. The migration/design must define what happens to activity entries when tasks are deleted: cascade deletion, retained audit rows, or prevention of task deletion while entries exist. Existing behavior should be tested before changing it.

### Open Questions

1. Should this remain a user-authored comment feature, or should it become a true activity log that also records automated events such as task creation, status changes, and edits?
2. What should happen to activity entries when a task is deleted: delete them with the task, retain them for audit/history, or block task deletion?
3. Should activity entries be immutable? The current API permits deletion; an audit-style log may instead require no editing or deletion, or administrator-only deletion once authentication exists.
4. What author identity should be used before the application has authentication? Free-form names are simplest, but they permit inconsistent spelling and impersonation.
5. How should existing rows in `tasks.db` be handled: backfill them with a legacy author label, export them, or reset them in development only? The appropriate choice depends on whether current local data is valuable.
6. Should `task_id` be a UUID string throughout the database, or should only comment IDs become UUIDs while task IDs remain the existing integer storage keys exposed as strings? The latter is the smallest compatible change.

### Files read

- `AGENTS.md`
- `app/models.py`
- `app/main.py`
- `app/storage.py`
- `app/business_rules.py`
- `tests/conftest.py`
- `tests/test_comments.py`
- `tests/test_tasks.py`
- `tests/test_storage.py`
- `frontend/index.html`
- `README.md`
- `docs/run.md`
- `requirements.txt`

### Assumptions to verify

- The requested logging of task activities is intended to evolve the existing comment feature, rather than create an additional general event/audit-log system.
- Existing comment records in `tasks.db` should be preserved. Repository files do not state the desired migration/data-retention policy.
- A free-form required author field is acceptable until authentication exists; `README.md` identifies user accounts as currently out of scope.
- The API should continue exposing task references as strings, matching current `TaskResponse` and `CommentResponse`, even though the database task key is currently an integer.
- The intended delete/retention behavior for activity entries is **not confirmed** by the current repository files.

## Generic vs Repo-Grounded Codex Comparison
** Biggest difference :** TODO
** Plan I would hand to a teammate :** TODO
** Where the generic plan was still useful :** TODO
** Where repo grounding mattered most :** TODO
