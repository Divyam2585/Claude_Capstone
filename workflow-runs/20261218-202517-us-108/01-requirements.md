# 01 Requirements: US-108

> Migrated on 2026-12-18 from the `## US-108` section of the former root `requirements.md`; the text below is unchanged. In it, `requirements.md`, `architecture.md`, `design-review.md` and `impl-plan.md` mean the files `01-requirements.md` to `04-plan.md` in this folder, and "Baseline" means `.claude/skills/sdlc/baseline/`. Acceptance criteria keep their original ids (AC-18 to AC-24), numbered after the baseline.

## US-108: List recently updated tasks with GET /api/tasks/recent

**Status:** Approved (approved by the user at the Phase 1 gate). **Date:** 2026-12-16. The user answered the four open questions and approved the section as a whole, including the additions proposed by the Requirements Agent. See "Resolved questions".

**Source:** Jira issue KAN-4 (project KAN), "US-108: List recently updated tasks with GET /api/tasks/recent". The story was first written as the repository file `stories/US-108.txt`; on 2026-12-18 it was copied to Jira with the same text and the file was removed, and stories are now read from Jira only. The requirements below were checked against the current code in `todo-app/` (`TaskController`, `TaskService`, `TaskRepository`, `GlobalExceptionHandler`, `ApiError`, `TaskResponse`, `Task`), `db/schema.sql`, and the existing tests (`TaskServiceTest`, `TaskApiTest`).

**Basis tags used below:** `[Story]` is written in the story file. `[Baseline]` is already true today (Baseline section or code). `[Derived]` follows from the story but is not written in it. `[Approved]` was proposed by the Requirements Agent (including the proposed defaults for the four open questions) and approved by the user at the Phase 1 gate on 2026-12-16.

**Numbering:** The story labels its own criteria AC-01 to AC-07, which collide with Baseline AC-01 to AC-17. Following the instruction at the top of this file, the criteria here continue the numbering as **AC-18 to AC-24**. The story's own label is kept in the traceability table so each criterion can be traced back. Functional requirements continue from FR-9. The Baseline has no IDs for non-functional requirements, so they start at NFR-1. The next story continues from **AC-25**.

### Business problem

A task owner who returns to the app has to scan the whole task list to find the tasks they were working on last. They want one call that returns the most recently updated tasks, so they can pick up where they left off.

### User story

As a task owner, I want to see my most recently updated tasks in one call, so that I can pick up where I left off without scanning the whole list.

### Decisions confirmed in the story text

These are written in the story file as already confirmed. Everything else in this section was approved by the user at the Phase 1 gate on 2026-12-16 (tagged `[Approved]`, and recorded under "Resolved questions").

- **D-1** `GET /api/tasks/recent` returns 200 with a JSON array of tasks, most recently updated first (by `updatedAt`, then by higher `id` first when equal). Each item has the same fields as `GET /api/tasks/{id}`. Completed tasks are included.
- **D-2** The response holds at most 5 tasks by default. An optional query parameter `limit` accepts whole numbers from 1 to 50.
- **D-3** A `limit` that is not a whole number from 1 to 50 returns 400 in the existing error shape, with message exactly `limit must be a whole number from 1 to 50.` and an empty `fieldErrors` list.
- **D-4** With no tasks, the response is 200 with `[]`.
- **D-5** Existing `/api/tasks` endpoints keep their current behavior, including `GET /api/tasks/stats` and `GET /api/tasks/{id}`.
- **D-6** Out of scope: filters on `/recent`, pagination beyond `limit`, database changes, and any UI change.

### Current behavior (checked against the code)

- `TaskController` is mapped at `/api/tasks` with `GET` (list), `GET /stats`, `GET /{id}` (`Long id`), `POST`, `PUT /{id}`, `PATCH /{id}/complete` and `DELETE /{id}`. There is no `/recent` mapping. By reading the code, `GET /api/tasks/recent` today is handled by `GET /{id}`, and the failed conversion of `recent` to a number produces HTTP 400 `Invalid value for parameter 'id'`. After this story the same URL returns the new response. No valid task id is affected.
- `TaskResponse` carries `id, title, description, completed, priority, dueDate, overdue, createdAt, updatedAt`. `overdue` is true when the task is not completed and `dueDate` is before today (today comes from the injected `Clock`).
- `ApiError` is `{status, error, message, fieldErrors[]}`. `GlobalExceptionHandler` returns an empty `fieldErrors` list for 404, malformed body and parameter type mismatch. For a parameter type mismatch the message is `Invalid value for parameter '<name>'`. This differs from the exact message D-3 requires for `limit`, so `limit` errors need that exact message while the messages for other parameters stay as they are (see AC-22).
- `Task.updatedAt` is an `Instant`. It is set to the current time in `@PrePersist` and `@PreUpdate`, using `Instant.now()` and not the injected `Clock`. The column is nullable in the entity and in `db/schema.sql`. `Task` has no setter for `updatedAt`.
- `TaskRepository` extends `JpaRepository` and `JpaSpecificationExecutor`. Today `GET /api/tasks` sorts by due date (nulls last), then id. There is no recency query.
- The system has no authentication or per-user data (Baseline out of scope).
- Existing tests: `TaskServiceTest` (clears all tasks before each test) and `TaskApiTest` (real HTTP on a random port, does not clear tasks). Both use the in-memory H2 database from `src/test/resources/application.properties`.

No story statement contradicts the code. The points where the story was silent were raised as questions and are resolved under "Resolved questions".

### Functional requirements

- **FR-9 Recent tasks endpoint `[Story]`.** `GET /api/tasks/recent` returns HTTP 200 with a JSON array of tasks. Each item has the same fields and formats as `GET /api/tasks/{id}` (`id, title, description, completed, priority, dueDate, overdue, createdAt, updatedAt`), with `overdue` computed as in FR-3. Completed tasks are included.
- **FR-10 Ordering `[Story]` `[Approved]`.** Items are ordered by `updatedAt`, newest first. Where two tasks have equal `updatedAt`, the task with the higher `id` comes first. A task with no `updatedAt` (the column is nullable) comes after all tasks that have an `updatedAt`; tasks without `updatedAt` are ordered among themselves by higher `id` first. The rule for tasks with no `updatedAt` is the `[Approved]` part (question 2).
- **FR-11 Limit `[Story]`.** The optional query parameter `limit` accepts whole numbers from 1 to 50. Without `limit` the response holds at most 5 tasks. With `limit=N` it holds at most N tasks. A `limit` written with leading zeros that still has a value of 1 to 50 (for example `05`, which is 5) is accepted `[Approved]` (question 1). The tasks returned are the first ones in the FR-10 order `[Derived]`, and if fewer tasks exist than the limit, all of them are returned `[Derived]`.
- **FR-12 Invalid limit `[Story]` `[Approved]`.** A `limit` that is not a whole number from 1 to 50 (at least `0`, `51`, `abc` and `2.5` `[Story]`) returns HTTP 400 with the existing error shape: `status` 400, `error` `Bad Request`, `message` exactly `limit must be a whole number from 1 to 50.`, and `fieldErrors` `[]`. The `error` value follows the existing handler, which uses the HTTP reason phrase `[Baseline]`. Strict digits rule `[Approved]` (question 1): only a plain decimal number made of the digits 0 to 9 whose value is 1 to 50 is accepted (leading zeros allowed, so `05` is 5). Every other value returns the same 400 response, including an empty value (`limit=`), a negative number (`-1`), a signed value (`+5`), `5.0`, a value with spaces, a number too large for a 32-bit integer (for example `99999999999`), and a repeated `limit` (`limit=1&limit=2`). An empty `limit=` is not treated as "no limit".
- **FR-13 Empty result `[Story]`.** With no tasks, the response is HTTP 200 with `[]`.
- **FR-14 No regression `[Story]`.** The existing `/api/tasks` endpoints keep their current behavior, including `GET /api/tasks/stats` and `GET /api/tasks/{id}`. The new path must not stop `/stats` or numeric `/{id}` from resolving, and the 400 message for other parameters (for example `priority`) must not change.
- **FR-15 Documentation `[Story]`.** `README.md` documents `GET /api/tasks/recent` in the API table, with an example response.

### Non-functional requirements

- **NFR-1 Read only `[Derived]`.** `GET /api/tasks/recent` does not create, change or delete data, and calling it does not change any task's `updatedAt`. Two calls with no change in between return the same body.
- **NFR-2 Consistency `[Derived]`.** JSON field names, date and time formats and the error shape match the existing endpoints. No new fields are added to a task item.
- **NFR-3 Bounded response `[Story]`.** A response never holds more than 50 tasks, and holds 5 by default.
- **NFR-4 No storage change `[Story]`.** No database or schema change. The existing `updatedAt` column and the H2 file database are used as they are.
- **NFR-5 No UI change `[Story]`.** The web UI at `/` is not changed.
- **NFR-6 Platform `[Baseline]`.** Java 17, Spring Boot, Maven; no authentication (single-user demo).
- **NFR-7 Tests `[Baseline]`.** Automated tests are JUnit tests run by `./mvnw verify` (see AC-17). The existing tests continue to pass.
- **NFR-8 Performance `[Approved]`.** The story sets no response-time target, so none is set here. Add one only if the stakeholders ask for it.

### Assumptions (approved at the Phase 1 gate)

These assumptions were proposed by the Requirements Agent and approved by the user at the Phase 1 gate on 2026-12-16 (item 5 of "Resolved questions", approval of the section as a whole). All are tagged `[Approved]`.

- **A-1 `[Approved]`** "My tasks" means all tasks, because the system has no user or ownership data (Baseline).
- **A-2 `[Approved]`** "Updated" means the stored `updatedAt` as it is maintained today: set on create, refreshed by `@PreUpdate` on update. This story does not change when `updatedAt` changes (D-5). With JPA, a save that changes no field may not run `@PreUpdate`, so such a call may leave `updatedAt` unchanged. `/recent` reflects whatever `updatedAt` holds. Design should confirm this behavior.
- **A-3 `[Approved]`** "Equal `updatedAt`" means identical stored timestamp values.
- **A-4 `[Approved]`** Query parameters other than `limit` (for example `completed`, `priority`, `q`) are not supported on `/recent`. They are ignored and do not cause an error. Filters are out of scope (D-6). This applies only to other parameters; a bad or repeated `limit` is always a 400 (FR-12).
- **A-5 `[Approved]`** Only `GET` is defined for `/api/tasks/recent`. Other HTTP methods on this path are not specified by this story.
- **A-6 `[Approved]`** The exact `message` text is copied from the story with its final period, and is compared exactly.

### Acceptance criteria

| ID | Criterion (observable and testable) | Story label | How it is observed |
|----|-------------------------------------|-------------|--------------------|
| **AC-18** | `GET /api/tasks/recent` returns HTTP 200 and a JSON array ordered by `updatedAt`, newest first. Where two tasks have equal `updatedAt`, the one with the higher `id` is first. A task with no `updatedAt` comes after every task that has an `updatedAt`, and tasks without `updatedAt` are ordered by higher `id` first `[Approved]`. Completed tasks appear in the array. Each item has the fields `id, title, description, completed, priority, dueDate, overdue, createdAt, updatedAt`. | US-108 AC-01 (plus D-1) | Create several tasks, update one so it becomes newest, call the endpoint and assert the order of ids. For the tie-break, use tasks whose `updatedAt` is identical (for example rows inserted directly with the same timestamp, as `db/seed.sql` does). For the no-`updatedAt` rule, insert rows directly with a null `updatedAt` next to tasks that have one, and assert that the null ones come last, higher `id` first. Mark one task completed and assert it is present. |
| **AC-19** | With no tasks stored, `GET /api/tasks/recent` returns HTTP 200 and the body `[]`. | US-108 AC-02 | Empty the task table, call the endpoint, assert status and body. |
| **AC-20** | Without `limit`, at most 5 tasks are returned (exactly the 5 first in the AC-18 order when 6 or more tasks exist). With `limit=N` (1 to 50), at most N tasks are returned (exactly N when N or more tasks exist, all tasks otherwise). `limit=1` and `limit=50` are accepted. A `limit` with leading zeros and a value of 1 to 50 is accepted: `limit=05` returns the same tasks as `limit=5` `[Approved]`. | US-108 AC-03 (plus D-2) | Create 6 or more tasks, call with no `limit` and count; call with `limit=1`, `limit=3` and `limit=50` and count; compare ids against the AC-18 order. Call with `limit=05` and compare with `limit=5`. |
| **AC-21** | Each of `limit=0`, `limit=51`, `limit=abc` and `limit=2.5` (the minimum required test cases) returns HTTP 400 with a JSON body where `status` is 400, `error` is `Bad Request`, `message` is exactly `limit must be a whole number from 1 to 50.`, and `fieldErrors` is `[]`. The same 400 response is returned for every other value that is not a plain decimal number of digits whose value is 1 to 50 `[Approved]` (strict digits rule, FR-12). Additional observable cases: an empty value (`limit=`), a negative number (`limit=-1`), a signed value (`limit=%2B5`, which is `+5`), `limit=5.0`, a value with spaces (`limit=%205`, `limit=5%20`), a number too large for a 32-bit integer (`limit=99999999999`), and a repeated `limit` (`limit=1&limit=2`). | US-108 AC-04 (plus D-3) | Call the endpoint once per value and assert status and each body field. The four named values must each be tested. The additional values are checked the same way, as extra observable cases of the same rule. |
| **AC-22** | The existing `/api/tasks` endpoints behave as before. `GET /api/tasks/stats` returns 200 with the statistics shape. `GET /api/tasks/{id}` returns 200 for an existing id and 404 in the error shape for an unknown numeric id. List, create, update, complete and delete are unchanged. The 400 message for other parameters (for example `GET /api/tasks?priority=NOPE`) is unchanged. The existing tests pass without changes to their expectations. | US-108 AC-05 | Run the existing test suite, then call `/stats`, `/{id}` (existing and unknown) and `/api/tasks?priority=NOPE` and compare with current behavior. |
| **AC-23** | Automated JUnit tests in the repository, at service level and API level (in the style of `TaskServiceTest` and `TaskApiTest`) and run by `./mvnw verify`, cover: ordering (including the tie-break and tasks with no `updatedAt`), the default limit, a custom limit, each invalid limit (the minimum required cases `0`, `51`, `abc`, `2.5`, each checking status, exact message and empty `fieldErrors`), the empty list, that `/stats` still resolves, and that `/{id}` still resolves. They also cover that completed tasks are included `[Derived]`. Additional limit forms from AC-21 and `limit=05` may be added to these tests; they are not needed for AC-23 to pass. Gherkin and Playwright additions (`tests/`) are not required `[Approved]`. | US-108 AC-06 | Inspect the test sources and the test report: each listed case maps to a named passing test, and the tests are JUnit tests that `./mvnw verify` runs. |
| **AC-24** | `README.md` lists `GET /api/tasks/recent` in the API table (including the optional `limit` parameter) and shows an example JSON response whose fields match the real response. The same README change updates the test counts only where they have become wrong `[Approved]`: the "runs 13 JUnit tests" count must equal the number of JUnit tests that `./mvnw verify` runs after this story's tests are added, and a count that is still correct (for example "13 Playwright tests", because no Playwright tests are added) is left unchanged. | US-108 AC-07 | Open `README.md`, check the table row and the example, and compare the example fields with a real response. Compare each test count in the README with the number reported by the test run, and check that no correct count was changed. |

### Traceability

| Story item | Requirements | Acceptance criteria |
|------------|--------------|---------------------|
| D-1, US-108 AC-01 | FR-9, FR-10 | AC-18 |
| D-4, US-108 AC-02 | FR-13 | AC-19 |
| D-2, US-108 AC-03 | FR-11, NFR-3 | AC-20 |
| D-3, US-108 AC-04 | FR-12 | AC-21 |
| D-5, US-108 AC-05 | FR-14 | AC-22 |
| US-108 AC-06 | NFR-7 | AC-23 |
| US-108 AC-07 | FR-15 | AC-24 |
| D-6 | NFR-4, NFR-5 | none (constraints; observed by absence of schema and UI changes) |

### Testability notes (for architecture and planning, not a design)

- The AC-18 tie-break needs two tasks with identical `updatedAt`, and the AC-18 no-`updatedAt` rule needs tasks with a null `updatedAt`. `Task` sets `updatedAt` itself (on create and update) and has no setter, so neither can be produced reliably through the public API. The test approach (for example inserting rows directly) is a later-phase decision.
- The AC-19 empty-list check needs an empty task table. `TaskServiceTest` clears tasks before each test, but `TaskApiTest` does not, and both use the same in-memory H2 database name. A test that relies on an empty table must clear it first.
- Some AC-21 values need care when the request is built. A raw `+` in a query string is read as a space, so `+5` must be sent as `%2B5`, and a value with spaces must be URL-encoded. An empty `limit=`, a missing `limit` and a repeated `limit` are three different requests: only the missing one means "default 5".
- The AC-24 README count check can be done by comparing the README text with the test count that `./mvnw verify` reports, once the tests for this story exist.

### Open questions

None open. The four questions raised in the draft were answered by the user at the Phase 1 gate on 2026-12-16 (see "Resolved questions"). If a new ambiguity is found in a later phase, add it here and mark the section as needing re-approval.

### Resolved questions

Recorded at the Phase 1 gate on 2026-12-16. Each question keeps its original wording in short form, the decision, and where the decision is folded in. In every case the user accepted the proposed default.

1. **Other `limit` forms (changes behavior).** D-3 names `0`, `51`, `abc` and `2.5` as invalid but is silent on an empty value (`limit=`), a negative number, a signed value (`+5`), leading zeros (`05`), `5.0`, a value with spaces, a number too large for a 32-bit integer, and a repeated `limit`. The framework default would treat an empty `limit=` as no limit. **Decision: accepted.** Strict digits only: only a plain decimal number made of digits whose value is 1 to 50 is accepted (leading zeros allowed, so `05` is 5). Every other value (empty `limit=`, negative, signed such as `+5`, `5.0`, values with spaces, numbers too large for a 32-bit integer, and a repeated `limit`) returns the exact D-3 400 response. Folded into FR-11, FR-12, AC-20, AC-21 (the four named values stay the minimum required test cases; the other forms are additional observable cases), AC-23 and the testability notes.
2. **Tasks with no `updatedAt` (changes behavior).** The `updatedAt` column is nullable in `db/schema.sql` and in `Task`; rows inserted by hand or by older versions could have none, and D-1 does not say where they go. **Decision: accepted.** Tasks with no `updatedAt` come after all tasks that have an `updatedAt`, ordered by higher `id` first. Folded into FR-10, AC-18, AC-23 and the testability notes.
3. **Test level for AC-23 (affects how success is measured).** The story says "automated tests" without naming a level. **Decision: accepted.** JUnit tests at service and API level, like `TaskServiceTest` and `TaskApiTest`, are enough. Gherkin and Playwright additions are not required. Folded into AC-23.
4. **README counts (non-blocking).** `README.md` says the build "runs 13 JUnit tests" and the E2E script "runs 13 Playwright tests"; adding tests makes the JUnit count stale, and AC-24 originally required only the API table row and example. **Decision: accepted.** Update the README test counts only where they become wrong, as part of AC-24's README change. Folded into AC-24 and the testability notes. This decision covers `README.md` only; the project-guide sentence "the baseline is AC-01 to AC-17" is not part of it and this section does not change it.
5. **Approval of the section as a whole.** **Decision: approved,** including the additions the Requirements Agent proposed beyond the story text: NFR-1 (read only), A-4 (query parameters other than `limit` are ignored), AC-20 (exactly the newest 5 or N tasks), and "completed tasks included" in AC-18 and AC-23. The other proposed items (NFR-8, A-1 to A-6 and the proposed out-of-scope items) are now tagged `[Approved]`. NFR-1 and the wording in AC-18, AC-20 and AC-23 keep their existing tags (`[Derived]` or none) and are approved as part of the section.

### Out of scope

From the story `[Story]`:

- Filters on `/recent`.
- Pagination beyond `limit`.
- Database changes.
- Any UI change.

Added by the Requirements Agent and approved at the Phase 1 gate `[Approved]`:

- Per-user or per-owner filtering, and authentication (the system has none).
- Changing when or how `updatedAt` is maintained.
- Sorting options or other parameters on `/recent`, and caching.
- Changes to the behavior or error messages of any existing endpoint.
