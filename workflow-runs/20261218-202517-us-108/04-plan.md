# 04 Implementation plan: US-108

> Migrated on 2026-12-18 from the `## US-108` section of the former root `impl-plan.md`; the text below is unchanged. In it, `requirements.md`, `architecture.md`, `design-review.md` and `impl-plan.md` mean the files `01-requirements.md` to `04-plan.md` in this folder, and "Baseline" means `.claude/skills/sdlc/baseline/`. Acceptance criteria keep their original ids (AC-18 to AC-24), numbered after the baseline. Files under `docs/`, the CI workflow and `.github/` that this text cites were removed from the working tree on 2026-12-18 and remain in commit `ea4c2ed`; the project rules that were in `.github/copilot-instructions.md` are now in `CLAUDE.md`, and the repository has no CI workflow. The task template that used to head `impl-plan.md` is now in `.claude/skills/sdlc/artifact-templates.md`.

## US-108: List recently updated tasks with GET /api/tasks/recent

**Status:** Draft. Waiting for the user's approval at the Phase 4 gate. No task is started, no code or test is written, and nothing is committed. **Date:** 2026-12-17. **Planner:** Planning Agent (Phase 4).

**Inputs read:** the approved `## US-108` sections of `requirements.md` (Phase 1 gate, 2026-12-16), `architecture.md` (Phase 2 gate, 2026-12-16, updated after design review) and `design-review.md` (decisions D-1 to D-5 approved at the Phase 3 gate, 2026-12-17); the code in `todo-app/` (`TaskController`, `TaskService`, `TaskRepository`, `GlobalExceptionHandler`, `TaskNotFoundException`, `Task`, `TaskResponse`, `pom.xml`, both `application.properties`, `TaskServiceTest`, `TaskApiTest`, `TodoAppApplicationTests`); `README.md`; `scripts/build.ps1`, `scripts/run.ps1`, `scripts/test-e2e.ps1`; `tests/playwright.config.js`; `.github/copilot-instructions.md`; `.gitignore`. Nothing was run in this phase.

**Facts found in the repository that shape the plan**

- `junit-jupiter-params` 6.1.3 is in the local Maven repository, so parameterized tests need no new dependency.
- `tests/node_modules` and `todo-app/target/*.jar` do not exist in this working tree. The first Playwright run therefore does `npm install` and downloads Chromium (needs network access), and the jar must be built with `scripts/build.ps1` first.
- `target/`, `data/`, `node_modules/`, `test-results/` and `playwright-report/` are git-ignored, so building, running and the Playwright run leave no tracked changes (apart from a possible `tests/package-lock.json` change by `npm install`, see T21).
- `README.md` line 34 says "runs 13 JUnit tests" and line 35 says "runs 13 Playwright tests". Only the first becomes wrong (no Playwright tests are added).
- `tests/playwright.config.js` starts the jar on port 8081 with the in-memory database `jdbc:h2:mem:e2e`. The manual runs in T17 and T22 use the same recipe on port 8082, so `todo-app/data/` is never touched and port 8081 stays free.

### Conventions for every task

- Task IDs are `US-108-T<n>`. Inside this section they are written `T<n>`.
- The Implementation Agent starts a task only after this plan is approved and the task's dependencies are Done. It updates the task's Status with the exact command and the real result. It never marks a task Done without evidence, and it stops before any commit, push or PR.
- Run the smallest relevant command after each task, and the full suite in T16. PowerShell commands, run from `todo-app/` unless stated: `.\mvnw.cmd -B compile`, `.\mvnw.cmd -B test`, `.\mvnw.cmd -B test "-Dtest=<ClassName>"`, `.\mvnw.cmd -B verify`.
- Production code follows the approved `architecture.md` exactly (AD-1 to AD-9). A task that needs a different design stops and asks, because that is an architecture change.
- Test class names are a planning decision (the architecture left them open): `RecentTasksServiceTest` in `com.capstone.todo.service` and `RecentTasksApiTest` in `com.capstone.todo.controller`. Test method names below are the planned names, so that each AC-23 case maps to a named test.
- Test rules (D-3, D-5): service class uses exactly `@SpringBootTest`, API class exactly `@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)`. No `@DirtiesContext`, `@MockitoBean`, `@TestPropertySource`, `@ActiveProfiles`, `@Transactional` or other attribute. Each class clears `tasks` before and after every test. Timestamps are fixed whole-second `java.time.Instant` values bound through a `?` placeholder, never `Instant.now()`, never a string literal or `java.sql.Timestamp`, never `Thread.sleep`. Assert on ids and order, taking ids from the tasks the test created (never a literal id) and expected order from the setup data. Assert the error message with the literal text `limit must be a whole number from 1 to 50.` typed in the test, not the production constant. JSON is read with Jackson 3 (`tools.jackson.databind`) or the existing regular-expression style, never `com.fasterxml.jackson.databind`. Existing test classes and methods are not edited.
- The README edit (T18) is the last implementation task. If any later fix adds or removes a test, T18 is reopened and its count re-checked.

### Plan at a glance

| ID | Task | Priority | Depends on | Serves | Blocked |
|----|------|----------|------------|--------|---------|
| T1 | Confirm the baseline build is green | Medium | none | AC-22 | No |
| T2 | `InvalidLimitException` and its 400 handler | High | none | AC-21 | No |
| T3 | Repository method `findAllBy(Pageable)` | High | none | AC-18, AC-20 | No |
| T4 | `TaskService.recent(String limit)` with strict parse and `RECENT_SORT` | High | T2, T3 | AC-18 to AC-21 | No |
| T5 | `GET /recent` in `TaskController` | High | T4 | AC-18 to AC-22 | No |
| T6 | Service test class: setup, SQL seam proof, empty table | High | T4 | AC-19, AC-23 | No |
| T7 | Service tests: ordering, tie-break, null last, completed, read only | High | T6 | AC-18, AC-23 | No |
| T8 | Service tests: default, custom, leading zero, maximum, fewer than limit | High | T6 | AC-20, AC-23 | No |
| T9 | Service tests: every invalid limit | High | T2, T6 | AC-21, AC-23 | No |
| T10 | API test class: setup, empty array, route is not `/{id}` | High | T5 | AC-19, AC-22, AC-23 | No |
| T11 | API tests: ordering, tie-break, null last, completed | High | T10 | AC-18, AC-23 | No |
| T12 | API tests: item fields equal `GET /{id}`, overdue | Medium | T10 | AC-18, AC-23 | No |
| T13 | API tests: default, custom, leading zero, maximum, fewer than limit | High | T10 | AC-20, AC-23 | No |
| T14 | API tests: every invalid limit (status, error, message, fieldErrors) | High | T2, T10 | AC-21, AC-23 | No |
| T15 | API regression guards: `/stats`, `/{id}`, other parameter messages | High | T2, T10 | AC-22, AC-23 | No |
| T16 | Full-suite gate: `verify`, test count, run-order check, scope check | High | T7, T8, T9, T11, T12, T13, T14, T15 | AC-22, AC-23 | No |
| T17 | Capture a real example response from the running app | High | T16 | AC-24 | No |
| T18 | README: API row, example, JUnit count (last implementation task) | High | T16, T17 | AC-24 | No |
| T19 | Code review (Phase 6) | High | T18 | AC-18 to AC-24 | No |
| T20 | Verification: `./mvnw verify` and README count check (Phase 7) | High | T19 | AC-22 to AC-24 | No |
| T21 | Verification: existing 13 Playwright tests (Phase 7, D-4) | High | T19 | AC-22 | No (needs network on first run, see Blockers) |
| T22 | Verification: one manual `limit=%ZZ` check (Phase 7, D-1) | Medium | T19 | AC-21 | No |
| T23 | Verification: AC evidence and document checks (Phase 7) | High | T20, T21, T22 | AC-18 to AC-24 | No |
| T24 | Conditional: FR-12 and AC-21 clarification sentence | Low | T22 | AC-21 | **Yes (conditional)** |

### Dependency graph

```mermaid
flowchart LR
    T1["T1 baseline (no dependents)"]
    T2 --> T4
    T3 --> T4
    T4 --> T5
    T4 --> T6
    T2 --> T9
    T6 --> T7
    T6 --> T8
    T6 --> T9
    T5 --> T10
    T2 --> T14
    T2 --> T15
    T10 --> T11
    T10 --> T12
    T10 --> T13
    T10 --> T14
    T10 --> T15
    T7 --> T16
    T8 --> T16
    T9 --> T16
    T11 --> T16
    T12 --> T16
    T13 --> T16
    T14 --> T16
    T15 --> T16
    T16 --> T17
    T16 --> T18
    T17 --> T18
    T18 --> T19
    T19 --> T20
    T19 --> T21
    T19 --> T22
    T20 --> T23
    T21 --> T23
    T22 --> T23
    T22 --> T24
```

- **Critical path:** T2 or T3, then T4, T5, T10, T14, T16, T17, T18, T19, then T20 to T22, then T23.
- **Can run in parallel:** T1, T2 and T3 at the start; T5 and T6 after T4; the service tests (T7 to T9) and the API tests (T10 to T15) once their bases exist.
- **Why T19 gates T20 to T22:** Phase 7 must run on the code as it stands after review, because review fixes may change it. This is the pipeline's phase order, and the review's output (any fixes) is what the verification tasks need.
- **Why T17 depends on T16:** `scripts/build.ps1` runs the test suite as part of `mvnw package`, so the jar exists only once the suite passes. Tests are never skipped to get a jar.

### Tasks

Status is "Not started" for every task unless the table says otherwise. All "Test approach" lines say how the task is shown to be done.

#### Phase A. Baseline

**US-108-T1. Confirm the baseline build is green**

| Field | Content |
|-------|---------|
| ID | US-108-T1 |
| Priority | Medium |
| Depends on | none (no task depends on it; it protects every later comparison) |
| Files touched | none (read-only) |
| Serves | AC-22 (baseline for "existing tests pass"); lets AC-23 and AC-24 counts be compared |
| Done when | `.\mvnw.cmd -B verify` in `todo-app/` ends BUILD SUCCESS with `Tests run: 13, Failures: 0, Errors: 0, Skipped: 0` (TaskServiceTest 7, TaskApiTest 5, TodoAppApplicationTests 1), and `git status --short` shows no change under `todo-app/` or to `README.md`. The numbers are recorded in the Status. If the baseline is red, stop and report before T2 starts, because every later result would be ambiguous. |
| Test approach | The command itself (existing JUnit suite). Also shows early whether JDK 17, the Maven wrapper and the local Maven repository work on this machine. |
| Status | Not started |
| Blocked by | none |

#### Phase B. Production code (additive, nothing existing is edited except by adding)

**US-108-T2. `InvalidLimitException` and its 400 handler**

| Field | Content |
|-------|---------|
| ID | US-108-T2 |
| Priority | High |
| Depends on | none |
| Files touched | new `todo-app/src/main/java/com/capstone/todo/exception/InvalidLimitException.java`; edit `todo-app/src/main/java/com/capstone/todo/exception/GlobalExceptionHandler.java` (one method added) |
| Serves | AC-21 (FR-12, AD-2) |
| Done when | `InvalidLimitException` is an unchecked exception with a no-argument constructor whose message is exactly `limit must be a whole number from 1 to 50.` `GlobalExceptionHandler` has one new `@ExceptionHandler(InvalidLimitException.class)` method returning `build(HttpStatus.BAD_REQUEST, ex.getMessage(), List.of())`. `git diff` of `GlobalExceptionHandler.java` shows added lines only: the four existing handlers (`typeMismatch` included) and `build` are unchanged. `.\mvnw.cmd -B compile` succeeds. |
| Test approach | Compile and `git diff` check here. Behavior is proved by T9 (service throws, exact message) and T14 (HTTP 400 body). T15 guards that the existing `typeMismatch` message did not change. |
| Status | Not started |
| Blocked by | none |

**US-108-T3. Repository method `findAllBy(Pageable)`**

| Field | Content |
|-------|---------|
| ID | US-108-T3 |
| Priority | High |
| Depends on | none |
| Files touched | edit `todo-app/src/main/java/com/capstone/todo/repository/TaskRepository.java` |
| Serves | AC-18, AC-20 (FR-10, FR-11, AD-3) |
| Done when | The interface has one new method `List<Task> findAllBy(Pageable pageable);` (derived query, no `@Query`, returns a `List`, so no count query). Nothing else changed. `.\mvnw.cmd -B test` still passes all 13 existing tests, which proves Spring Data accepted the derived method when the context started. |
| Test approach | Existing suite (a bad derivation fails every context-loading test). Order and cut behavior is proved by T7, T8, T11 and T13. Fallback if a test shows `nullsLast()` is not honored: R-3 (`@Query` with `nulls last`, or inherited `findAll(Pageable)`), which reopens this task. |
| Status | Not started |
| Blocked by | none |

**US-108-T4. `TaskService.recent(String limit)` with the strict parse and `RECENT_SORT`**

| Field | Content |
|-------|---------|
| ID | US-108-T4 |
| Priority | High |
| Depends on | T2 (throws `InvalidLimitException`), T3 (calls `findAllBy`) |
| Files touched | edit `todo-app/src/main/java/com/capstone/todo/service/TaskService.java` (additions only) |
| Serves | AC-18, AC-19, AC-20, AC-21 (FR-9 to FR-13, NFR-1, NFR-3, AD-1, AD-4 to AD-6) |
| Done when | New constants: default 5, maximum 50 and `RECENT_SORT = Sort.by(Sort.Order.desc("updatedAt").nullsLast(), Sort.Order.desc("id"))`. New `@Transactional(readOnly = true) public List<TaskResponse> recent(String limit)`. A private parse helper follows the four steps of "Strict `limit` rule" in `architecture.md`: `null` means 5; otherwise the text must be non-empty and a full match of ASCII digits `[0-9]+` (no search, no `Integer.parseInt`, no `Character.isDigit` on the raw text); drop leading zeros; nothing left, more than 2 digits, or a value above 50 throws `new InvalidLimitException()` before any repository call. Then `repository.findAllBy(PageRequest.of(0, n, RECENT_SORT))` and `TaskResponse.from(task, today)` with one `today()` per call. `git diff` shows additions only. `.\mvnw.cmd -B compile` succeeds and `.\mvnw.cmd -B test` still passes the 13 existing tests. |
| Test approach | Existing suite for no regression. Behavior is proved by T6 to T9 (service level) and by T10 to T15 through T5. |
| Status | Not started |
| Blocked by | none |

**US-108-T5. `GET /recent` in `TaskController`**

| Field | Content |
|-------|---------|
| ID | US-108-T5 |
| Priority | High |
| Depends on | T4 |
| Files touched | edit `todo-app/src/main/java/com/capstone/todo/controller/TaskController.java` (one method added) |
| Serves | AC-18 to AC-22 (FR-9, FR-14, AD-7) |
| Done when | New `@GetMapping("/recent") public List<TaskResponse> recent(@RequestParam(required = false) String limit)` that returns `service.recent(limit)`. `limit` stays a `String` (not `Integer`, not `List<String>`), with no parsing in the controller. All existing mappings, `/{id}` included, are unchanged (`git diff` shows additions only). Compile succeeds and the 13 existing tests still pass. |
| Test approach | Compile and existing suite here. HTTP behavior is proved by T10 to T15. Fallback for a repeated `limit` (R-2): if T14 shows `limit=1&limit=2` is not a 400, read `getParameterValues("limit")` in this method and reject more than one value; only this signature changes, then re-run T14 and T16. |
| Status | Not started |
| Blocked by | none |

#### Phase C. Service-level tests (class `RecentTasksServiceTest`)

**US-108-T6. Service test class: setup, SQL seam proof, empty table**

| Field | Content |
|-------|---------|
| ID | US-108-T6 |
| Priority | High |
| Depends on | T4 |
| Files touched | new `todo-app/src/test/java/com/capstone/todo/service/RecentTasksServiceTest.java` |
| Serves | AC-19 (empty table), AC-23; provides the seam that AC-18 tests need |
| Done when | The class follows the test rules above (exactly `@SpringBootTest`, clear `tasks` in a `@BeforeEach` and an `@AfterEach`). It autowires `TaskService` and `JdbcTemplate` (and `TaskRepository` if used for clearing). Helpers: create a task through `TaskService.create`; write `updated_at` for an id with `UPDATE tasks SET updated_at = ? WHERE id = ?` bound as a typed `Instant`; write `NULL` for an id. Two tests pass: `emptyTableReturnsEmptyList` (`recent(null)` is an empty list) and `sqlSeamControlsTheOrder` (two tasks, instants written so the lower id is the newer one, `recent(null)` returns the lower id first; this proves the `Instant` binding works on H2 and the write is visible). `.\mvnw.cmd -B test "-Dtest=RecentTasksServiceTest"` passes, and the full `.\mvnw.cmd -B test` is still green (no third context, no "table TASKS not found"). |
| Test approach | The two tests themselves, then the whole suite. Fallback if H2 rejects an `Instant` in `setObject` (AS-4): bind a UTC `OffsetDateTime`, or run the native `UPDATE` through `EntityManager.createNativeQuery` inside a transaction. No production change, no new dependency. |
| Status | Not started |
| Blocked by | none |

**US-108-T7. Service tests: ordering, tie-break, null last, completed included, read only**

| Field | Content |
|-------|---------|
| ID | US-108-T7 |
| Priority | High |
| Depends on | T6 |
| Files touched | `RecentTasksServiceTest.java` (tests added) |
| Serves | AC-18, AC-23 (also NFR-1) |
| Done when | These tests pass. `ordersNewestUpdatedAtFirst`: at least 3 tasks with fixed distinct instants written so the result order differs from the id order. `equalUpdatedAtHigherIdFirst`: three tasks with one identical instant, ids come out descending. `tasksWithoutUpdatedAtComeLast`: dated and NULL rows mixed, at least two NULL rows, one NULL row with a higher id than every dated row; NULL rows come last, higher id first among them. `includesCompletedTasks`: a completed task is in the result. `repeatedCallsAreReadOnly`: two `recent(null)` calls with no change in between return equal lists, and `updated_at` values read with SQL are identical before and after. |
| Test approach | The tests themselves, `-Dtest=RecentTasksServiceTest`. The null-last test proves the outcome only (R-3: H2 already puts NULL last on a descending sort). |
| Status | Not started |
| Blocked by | none |

**US-108-T8. Service tests: default, custom, leading zero, maximum, fewer than limit**

| Field | Content |
|-------|---------|
| ID | US-108-T8 |
| Priority | High |
| Depends on | T6 |
| Files touched | `RecentTasksServiceTest.java` (tests added) |
| Serves | AC-20, AC-23 (also NFR-3) |
| Done when | These tests pass. `defaultLimitReturnsFirstFive`: at least 7 tasks, `recent(null)` returns exactly the first 5 of the order. `customLimitReturnsFirstN`: `"1"` and `"3"`. `leadingZeroLimitEqualsPlainLimit`: `"05"` returns the same ids as `"5"`. `maximumLimitWith51Tasks`: 51 tasks created with a bulk setup (for example `saveAll` or a loop, then one `JdbcTemplate.batchUpdate` of distinct instants assigned in an order that differs from the id order); `recent("50")` returns exactly 50, equal to the first 50 of the order computed from the setup data; `recent("51")` throws `InvalidLimitException`. `fewerTasksThanLimitReturnsAll`: 3 tasks, `recent("50")` returns 3. The class's clear rule removes the 51 rows afterwards. |
| Test approach | The tests themselves, then T16 checks nothing leaks into other classes. |
| Status | Not started |
| Blocked by | none |

**US-108-T9. Service tests: every invalid limit**

| Field | Content |
|-------|---------|
| ID | US-108-T9 |
| Priority | High |
| Depends on | T2 (uses the exception type), T6 |
| Files touched | `RecentTasksServiceTest.java` (tests added) |
| Serves | AC-21, AC-23 |
| Done when | Two `@ParameterizedTest` methods pass. `requiredInvalidLimitsAreRejected`: `"0"`, `"51"`, `"abc"`, `"2.5"`. `extraInvalidLimitFormsAreRejected`: `""` (this is how `limit=` and a bare `?limit` arrive), `"-1"`, `"+5"`, `"5.0"`, `" 5"`, `"5 "`, `"0x5"`, `"00"`, `"100"`, `"99999999999"`, `"1,2"` (what Spring is expected to hand over for a repeated `limit`), `"٥"` (Arabic-Indic five), `"５"` (full-width five), `"5\n"`. Each invocation asserts `assertThrows(InvalidLimitException.class, ...)` and that `getMessage()` equals the literal `limit must be a whole number from 1 to 50.`. At service level there is no HTTP status or `fieldErrors`, so those are asserted in T14. |
| Test approach | The tests themselves; each invocation is a separate surefire test and is counted in T16. |
| Status | Not started |
| Blocked by | none |

#### Phase D. API-level tests (class `RecentTasksApiTest`)

**US-108-T10. API test class: setup, empty array, route is not `/{id}`**

| Field | Content |
|-------|---------|
| ID | US-108-T10 |
| Priority | High |
| Depends on | T5 |
| Files touched | new `todo-app/src/test/java/com/capstone/todo/controller/RecentTasksApiTest.java` |
| Serves | AC-19, AC-22 (route), AC-23 |
| Done when | The class follows the test rules above (exactly `@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)`, `@LocalServerPort`, clear `tasks` before and after every test). It has a GET helper in the style of `TaskApiTest.send` (`java.net.http.HttpClient`, `URI.create` with an already percent-encoded path) and autowires `TaskService` (or `TaskRepository`) and `JdbcTemplate` for setup and the timestamp seam. JSON is read with Jackson 3 (`tools.jackson.databind`) or the regex style. Two tests pass: `emptyTableReturnsEmptyArray` (200 and body exactly `[]`) and `recentRouteIsNotHandledAsId` (one task present: 200 and a JSON array, not 400 `Invalid value for parameter 'id'`; this is R-4). `-Dtest=RecentTasksApiTest` passes and the full `.\mvnw.cmd -B test` is still green. |
| Test approach | The two tests themselves, then the whole suite. |
| Status | Not started |
| Blocked by | none |

**US-108-T11. API tests: ordering, tie-break, null last, completed included**

| Field | Content |
|-------|---------|
| ID | US-108-T11 |
| Priority | High |
| Depends on | T10 |
| Files touched | `RecentTasksApiTest.java` (tests added) |
| Serves | AC-18, AC-23 |
| Done when | These tests pass, with the same data rules as T7, asserting the list of `id` values read from the JSON array: `ordersNewestUpdatedAtFirst`, `equalUpdatedAtHigherIdFirst`, `tasksWithoutUpdatedAtComeLast` (NULL rows last, higher id first, including a NULL row with a higher id than every dated row), `includesCompletedTasks`. |
| Test approach | The tests themselves, `-Dtest=RecentTasksApiTest`. |
| Status | Not started |
| Blocked by | none |

**US-108-T12. API tests: item fields equal `GET /{id}`, overdue**

| Field | Content |
|-------|---------|
| ID | US-108-T12 |
| Priority | Medium |
| Depends on | T10 |
| Files touched | `RecentTasksApiTest.java` (tests added) |
| Serves | AC-18 (the nine fields), AC-23 ("Fields" row), FR-9, NFR-2 |
| Done when | These tests pass. `itemEqualsGetById`: the `/recent` item for a task has exactly the keys `id, title, description, completed, priority, dueDate, overdue, createdAt, updatedAt` and equals the body of `GET /api/tasks/{id}` for the same task. `overdueFollowsTheRule`: a pending task with a due date two days in the past has `overdue` true; a completed task with the same due date has `overdue` false. |
| Test approach | The tests themselves. |
| Status | Not started |
| Blocked by | none |

**US-108-T13. API tests: default, custom, leading zero, maximum, fewer than limit**

| Field | Content |
|-------|---------|
| ID | US-108-T13 |
| Priority | High |
| Depends on | T10 |
| Files touched | `RecentTasksApiTest.java` (tests added) |
| Serves | AC-20, AC-23 (also NFR-3) |
| Done when | These tests pass: `defaultLimitReturnsFirstFive` (at least 7 tasks, request without `limit`, exactly the first 5 ids of the order), `customLimitReturnsFirstN` (`limit=1`, `limit=3`), `leadingZeroLimitEqualsPlainLimit` (`limit=05` equals `limit=5`), `maximumLimitWith51Tasks` (51 tasks present, bulk setup as in T8: `limit=50` returns exactly 50 ids equal to the first 50 of the order, and `limit=51` returns 400 with the exact message), `fewerTasksThanLimitReturnsAll`. Optional, not needed for done (A-4): `otherParametersAreIgnored`, `limit=3&completed=true` with pending and completed tasks present returns exactly 3 items including a pending one. |
| Test approach | The tests themselves. |
| Status | Not started |
| Blocked by | none |

**US-108-T14. API tests: every invalid limit (status, error, message, fieldErrors)**

| Field | Content |
|-------|---------|
| ID | US-108-T14 |
| Priority | High |
| Depends on | T2 (the handler builds the 400 body), T10 |
| Files touched | `RecentTasksApiTest.java` (tests added) |
| Serves | AC-21, AC-23 |
| Done when | Two `@ParameterizedTest` methods pass. `requiredInvalidLimitsReturn400`: `limit=0`, `limit=51`, `limit=abc`, `limit=2.5`. `extraInvalidLimitFormsReturn400` (query strings as sent): `limit=`, `limit` (bare, no `=`), `limit=-1`, `limit=%2B5`, `limit=5.0`, `limit=%205`, `limit=5%20`, `limit=0x5`, `limit=00`, `limit=100`, `limit=99999999999`, `limit=1&limit=2`, `limit=%D9%A5`, `limit=%EF%BC%95`, `limit=5%0A`. Every invocation asserts HTTP 400, JSON `status` 400, `error` `Bad Request`, `message` equal to the literal text, and `fieldErrors` an empty array. `limit=%ZZ` is not here because `java.net.URI` rejects it; it is checked by hand in T22. |
| Test approach | The tests themselves. If `limit=1&limit=2` returns 200, apply the R-2 fallback in T5, then re-run this task and T16. |
| Status | Not started |
| Blocked by | none |

**US-108-T15. API regression guards: `/stats`, `/{id}`, other parameter messages**

| Field | Content |
|-------|---------|
| ID | US-108-T15 |
| Priority | High |
| Depends on | T2 (guards the edit to `GlobalExceptionHandler`), T10 |
| Files touched | `RecentTasksApiTest.java` (tests added) |
| Serves | AC-22, AC-23 (FR-14) |
| Done when | These tests pass. `statsStillResolves`: `GET /api/tasks/stats` is 200 and has `total, completed, pending, overdue, byPriority`. `getByIdStillResolves`: an existing id gives 200 and an unknown numeric id (for example 987654) gives 404 with `"status":404`. `otherParameterMessagesUnchanged`: `GET /api/tasks?priority=NOPE` is 400 with message `Invalid value for parameter 'priority'`, and `GET /api/tasks/abc` is 400 with message `Invalid value for parameter 'id'`. |
| Test approach | The tests themselves. They are the JUnit proof of AC-22; T21 adds the runtime proof through the existing Playwright suite. |
| Status | Not started |
| Blocked by | none |

#### Phase E. Gate before documentation

**US-108-T16. Full-suite gate: `verify`, test count, run-order check, scope check**

| Field | Content |
|-------|---------|
| ID | US-108-T16 |
| Priority | High |
| Depends on | T7, T8, T9, T11, T12, T13, T14, T15 (the two test classes must be complete; T6 and T10 come with them) |
| Files touched | none |
| Serves | AC-22, AC-23; produces the number that AC-24 needs |
| Done when | (a) `.\mvnw.cmd -B verify` ends BUILD SUCCESS with 0 failures, 0 errors, 0 skipped. `TaskServiceTest` still reports 7, `TaskApiTest` 5 and `TodoAppApplicationTests` 1; both new classes ran. The total from the final "Tests run: N" line (surefire counts each parameterized invocation) is recorded as **N** in the Status; this is the README number for T18. (b) `.\mvnw.cmd -B test "-Dsurefire.runOrder=reversealphabetical"` also passes with the same total, which shows no rows leak between classes and no "table TASKS not found" appears (F-2, R-6). No `pom.xml` change is needed for this. (c) `git status --short` under `todo-app/` shows only: modified `TaskController.java`, `TaskService.java`, `TaskRepository.java`, `GlobalExceptionHandler.java`; new `InvalidLimitException.java`, `RecentTasksServiceTest.java`, `RecentTasksApiTest.java`. `TaskServiceTest.java`, `TaskApiTest.java`, `TodoAppApplicationTests.java`, `pom.xml`, both `application.properties`, `static/` and `db/` are not changed. |
| Test approach | The commands above (JUnit through Maven) and `git status`/`git diff`. |
| Status | Not started |
| Blocked by | none |

#### Phase F. Documentation (README is last)

**US-108-T17. Capture a real example response from the running app**

| Field | Content |
|-------|---------|
| ID | US-108-T17 |
| Priority | High |
| Depends on | T16 (the jar is built by `scripts/build.ps1`, which runs the suite) |
| Files touched | none in the repository (the capture is recorded in this task's Status) |
| Serves | AC-24 |
| Done when | `.\scripts\build.ps1` succeeded. The jar is started on a spare port with an in-memory database, for example `java -jar todo-app\target\todo-app-0.0.1-SNAPSHOT.jar --server.port=8082 "--spring.datasource.url=jdbc:h2:mem:readme;DB_CLOSE_DELAY=-1"`, so `todo-app/data/` is untouched and port 8081 stays free. Three tasks are created with `POST /api/tasks` (not `db/seed.sql`, whose rows share one timestamp and tie, F-9) and one of them is changed with `PUT` so it becomes the newest. `curl.exe -s "http://localhost:8082/api/tasks/recent?limit=3"` returns 200, and the raw response is recorded verbatim in the Status. The app is then stopped (nothing listens on 8082). |
| Test approach | Manual run with `curl.exe`; the recorded response is compared with the README in T18 and T23. |
| Status | Not started |
| Blocked by | none |

**US-108-T18. README: API row, example response, JUnit count (the last implementation task)**

| Field | Content |
|-------|---------|
| ID | US-108-T18 |
| Priority | High |
| Depends on | T16 (the final count N), T17 (the real example) |
| Files touched | `README.md` only |
| Serves | AC-24 (FR-15) |
| Done when | (1) The API table has a new row directly after the `/stats` row for `GET /api/tasks/recent?limit=`: most recently updated first, default 5, `limit` 1 to 50, 400 for any other `limit`. (2) An example response block copied from the T17 capture (pretty-printing and trimming to the captured items is fine; field names and values stay as captured). (3) Line 34 changes from "runs 13 JUnit tests" to "runs N JUnit tests", with N from T16. Line 35, "runs 13 Playwright tests", is unchanged because no Playwright tests are added. (4) `git diff README.md` shows only these hunks. |
| Test approach | Manual comparison: the row and example against the T17 capture field by field, N against the T16 total, and `git diff README.md`. T20 repeats the count comparison on the final code. Rule: any later change in the number of tests reopens this task. |
| Status | Not started |
| Blocked by | none |

#### Phase G. Review and verification (Phases 6 and 7 of the pipeline)

**US-108-T19. Code review (Phase 6)**

| Field | Content |
|-------|---------|
| ID | US-108-T19 |
| Priority | High |
| Depends on | T18 (the diff must be complete) |
| Files touched | none (read-only phase) |
| Serves | AC-18 to AC-24 |
| Done when | The review lists findings with file, line and severity, or says what was checked and found nothing. It covers: (a) each of AC-18 to AC-24 traced to code and a named test (use the coverage tables below); (b) each row of the architecture's Test design table has a named test; (c) the strict parse: no `Integer.parseInt` or `Character.isDigit` on the raw text, full match, `limit` never placed in query text or echoed in the message; (d) scope: the diff touches only the files in T16(c) plus `README.md`, with no new dependency, no schema, UI or configuration change; (e) the test rules in "Conventions" (exact annotations, clear before and after, fixed instants, no sleeps, literal message text, Jackson 3 imports, existing tests untouched). Findings of Medium severity or higher become new fix tasks added to this section, and T18 is re-checked if the test count changes. |
| Test approach | Manual review against the checklist; the reviewer says which commands it ran and does not claim tests passed that it did not run. |
| Status | Not started |
| Blocked by | none |

**US-108-T20. Verification: `./mvnw verify` and README count check**

| Field | Content |
|-------|---------|
| ID | US-108-T20 |
| Priority | High |
| Depends on | T19 (runs on the post-review code) |
| Files touched | none |
| Serves | AC-22, AC-23, AC-24 |
| Done when | `.\mvnw.cmd -B verify` in `todo-app/` is run again: BUILD SUCCESS, 0 failures, 0 errors, and the total equals the number written in README line 34. The exact command, the counts per class and the result are reported. |
| Test approach | The command (JUnit through Maven) and a comparison of the README number with the surefire total. |
| Status | Not started |
| Blocked by | none |

**US-108-T21. Verification: the existing 13 Playwright tests (D-4)**

| Field | Content |
|-------|---------|
| ID | US-108-T21 |
| Priority | High |
| Depends on | T19 (runs on the post-review code) |
| Files touched | none (no new Playwright or Gherkin file) |
| Serves | AC-22 (FR-14: runtime proof that `/stats` still resolves) |
| Done when | `.\scripts\build.ps1` and then `.\scripts\test-e2e.ps1` run, and the output shows all 13 existing Playwright tests passed, including "Statistics summarise tasks". The HTML report is written to `tests\playwright-report`. The count is reported as seen, not assumed. `git status` shows no change to `tests/package.json` or `tests/package-lock.json` caused by `npm install`; if there is one, report it and do not commit it. |
| Test approach | The two scripts (Playwright API and UI tests). Preconditions: Node.js 18+, port 8081 free, and, because `tests/node_modules` is absent, network access for `npm install` and `npx playwright install chromium` on the first run. If these are not available, mark the task Blocked with that reason and report the suite as not run; do not claim a pass. |
| Status | Not started |
| Blocked by | none now (see Blockers for the environment precondition) |

**US-108-T22. Verification: one manual `limit=%ZZ` check (D-1, R-12)**

| Field | Content |
|-------|---------|
| ID | US-108-T22 |
| Priority | Medium |
| Depends on | T19 (runs on the post-review code) |
| Files touched | none |
| Serves | AC-21 (the container-level exception to FR-12) |
| Done when | The app is started as in T17 (spare port, in-memory database). With `curl.exe -i` (not PowerShell's `curl`, which is an alias for `Invoke-WebRequest`) the requests `http://localhost:8082/api/tasks/recent?limit=%ZZ`, `...?limit=%` and `...?limit=%1` are sent. For each, the status line, the body and the application log line about decoding (if any) are recorded. The app is stopped. The result is classified: (a) 200 with up to 5 items, meaning the container dropped the value: record it, and T24 applies. (b) any 400: per D-1 nothing changes; record the body. (c) anything else, for example 500: report to the user, because D-1 does not cover it. |
| Test approach | Manual check with `curl.exe`; results go in the verification report. This is the one hand check named in D-1 and architecture R-12. |
| Status | Not started |
| Blocked by | none |

**US-108-T23. Verification: AC evidence and document checks**

| Field | Content |
|-------|---------|
| ID | US-108-T23 |
| Priority | High |
| Depends on | T20, T21, T22 |
| Files touched | none |
| Serves | AC-18 to AC-24 |
| Done when | The verification report gives each of AC-18 to AC-24 a command or an observation (use the AC table below), lists every real failure, and states what stays untested or stale: the R-3 mechanism (the null-last test proves the outcome only), R-12 (checked by hand, once), and `docs/05-testing/test-plan-and-results.md` and `docs/03-design/low-level-design.md`, which are stale by decision Q-1. It also checks that every task in this section carries evidence in its Status, that `README.md` is the only document changed by implementation, and that `requirements.md`, `architecture.md` and `design-review.md` were not changed by Phases 4 to 7 except where T24 applies. |
| Test approach | Manual comparison of the report against the AC table. The result is shown to the user at the final gate; no new file is required by this plan. |
| Status | Not started |
| Blocked by | none |

#### Phase H. Conditional follow-up

**US-108-T24. Conditional: FR-12 and AC-21 clarification sentence (AU-5 part 2)**

| Field | Content |
|-------|---------|
| ID | US-108-T24 |
| Priority | Low |
| Depends on | T22 (its result) |
| Files touched | `requirements.md` (FR-12 and AC-21), only after the user approves the exact wording |
| Serves | AC-21 |
| Done when | Either T22 gave outcome (b) or (c) and "not needed" is recorded here, or T22 gave outcome (a) and the user approved the exact one-line wording, which is then added to FR-12 and AC-21 with no other change to `requirements.md`. |
| Test approach | Manual: `git diff requirements.md` shows only the approved sentence in FR-12 and AC-21. |
| Status | **Blocked (conditional)** |
| Blocked by | Missing input: the result of T22, and, if the container dropped the value, the user's approval of the exact wording. Per design-review AU-5 this edit must not be made without that approval. |

### Coverage: acceptance criteria to tasks

| AC | Built by | Tested by | Verified by |
|----|----------|-----------|-------------|
| AC-18 ordering, tie-break, null last, completed, fields | T3, T4, T5 | T6 (seam), T7, T10 (route), T11, T12 | T16, T19, T20, T23 |
| AC-19 empty table gives `[]` | T4, T5 | T6 (service), T10 (API) | T16, T20 |
| AC-20 default 5, `limit=N`, `05`, 1 and 50 | T4, T5 | T8 (service), T13 (API) | T16, T20 |
| AC-21 invalid limits give the exact 400 | T2, T4, T5 | T9 (service), T14 (API) | T16, T20, T22 (container exception), T24 (conditional) |
| AC-22 existing endpoints unchanged | additive only (T2 to T5 add, never edit) | T15, existing 13 tests unchanged (T1, T16) | T16, T20, T21 |
| AC-23 JUnit tests cover the listed cases | none (test work) | T6 to T15 | T16 (run and count), T19 (mapping), T20 |
| AC-24 README row, example, count | T17 (example), T18 (README) | manual comparison in T18 | T20 (count), T23 |

Every one of AC-18 to AC-24 has at least one task that builds it, one that tests it and one that verifies it. AC-23 is itself the test criterion, so it has no production task.

### Coverage: architecture "Test design" rows to tests

| Test design row | Service test | API test |
|-----------------|--------------|----------|
| Order newest first | T7 `ordersNewestUpdatedAtFirst` | T11 `ordersNewestUpdatedAtFirst` |
| Tie-break | T7 `equalUpdatedAtHigherIdFirst` | T11 `equalUpdatedAtHigherIdFirst` |
| No `updatedAt` last | T7 `tasksWithoutUpdatedAtComeLast` | T11 `tasksWithoutUpdatedAtComeLast` |
| Completed included | T7 `includesCompletedTasks` | T11 `includesCompletedTasks` |
| Default limit | T8 `defaultLimitReturnsFirstFive` | T13 `defaultLimitReturnsFirstFive` |
| Custom limit (`1`, `3`, `05` equals `5`) | T8 `customLimitReturnsFirstN`, `leadingZeroLimitEqualsPlainLimit` | T13 same names |
| Maximum (51 tasks: `limit=51` is 400, `limit=50` returns 50; fewer than limit returns all) | T8 `maximumLimitWith51Tasks`, `fewerTasksThanLimitReturnsAll` | T13 same names |
| Each invalid limit (required four and extras) | T9 | T14 |
| Malformed percent-escape | not a JUnit case (D-1) | T22 (manual) |
| Empty table | T6 `emptyTableReturnsEmptyList` | T10 `emptyTableReturnsEmptyArray` |
| `/stats` still resolves | not applicable (HTTP routing) | T15 `statsStillResolves` |
| `/{id}` still resolves | not applicable (HTTP routing) | T15 `getByIdStillResolves` |
| Other parameter messages unchanged | not applicable | T15 `otherParameterMessagesUnchanged` |
| Read only | T7 `repeatedCallsAreReadOnly` | not applicable (service-level only) |
| Fields | not applicable | T12 `itemEqualsGetById`, `overdueFollowsTheRule` |

### Coverage: requirements to tasks

| Requirement | Tasks |
|-------------|-------|
| FR-9 endpoint, fields, completed included | T4, T5, T11, T12 |
| FR-10 ordering and null rule | T3, T4, T7, T11 |
| FR-11 limit and default | T4, T8, T13 |
| FR-12 invalid limit and exact 400 | T2, T4, T9, T14, T22 (container exception), T24 (conditional) |
| FR-13 empty result | T6, T10 |
| FR-14 no regression | T15, T16, T21 |
| FR-15 README | T17, T18 |
| NFR-1 read only | T4 (read-only transaction), T7 |
| NFR-2 consistency | T12 (`TaskResponse` and `ApiError` reused) |
| NFR-3 bounded response | T4, T8, T13 |
| NFR-4, NFR-5, NFR-6 no storage, UI or platform change | T16(c), T19(d) |
| NFR-7 tests run by `./mvnw verify`, existing tests pass | T1, T16, T20 |
| NFR-8 no performance target | no task (none set) |

### Blockers

- **Blocked now: T24 only, and only conditionally.** Missing input: the result of the hand check in T22 and, if the container dropped the value, the user's approval of the exact clarification wording. No other task waits on it.
- **Nothing blocks the start of implementation.** T1, T2 and T3 can start as soon as this plan is approved.
- **Environment preconditions to confirm early (not blockers until shown to fail):** T1 shows whether JDK 17, the Maven wrapper and the local Maven repository work. T21 needs Node.js 18+, port 8081 free and, because `tests/node_modules` is absent, network access on the first run. If T21 cannot run, it is marked Blocked with that reason and reported as not run.

**Contingencies already designed (they need no new decision):**

| Where it shows | Condition | Fallback | Reopens |
|----------------|-----------|----------|---------|
| T6 | H2 rejects a typed `Instant` in `setObject` (AS-4) | Bind a UTC `OffsetDateTime`, or `EntityManager.createNativeQuery` in a transaction | T6 only |
| T14 | `limit=1&limit=2` is not a 400 (R-2) | Read `getParameterValues("limit")` in the controller and reject more than one value; never bind `List<String>` | T5, then T14, T16 |
| T7, T11 | A null-last test fails (R-3) | `@Query` with `nulls last`, or inherited `findAll(Pageable)` | T3, then T7, T11, T16 |
| T14 | A route test shows `/recent` still returns 400 `Invalid value for parameter 'id'` (R-4) | Stop and report: the literal-route design did not hold, which is an architecture question | T5 |

### Not in this plan (by decision)

- CHANGELOG entry, PR description and raising the PR: Phase 8, after the final gate.
- Updating `docs/05-testing/test-plan-and-results.md` (says 13 and 13 passed) and `docs/03-design/low-level-design.md`: not updated, by decision Q-1 (README only).
- New Playwright or Gherkin tests (Phase 1 decision 3, D-4). The existing 13 Playwright tests are only run (T21).
- UI, schema, index, `pom.xml` and configuration changes (NFR-4, NFR-5, NFR-6). Behavior of other HTTP methods on `/api/tasks/recent` (A-5).

### Open questions for the user

None block the plan. At approval, please also confirm the small additions the plan makes beyond the architecture text, or say to drop them:

1. Test class names `RecentTasksServiceTest` and `RecentTasksApiTest` (the architecture left names to planning).
2. T1 (baseline run) and the reverse-order surefire run in T16(b), which add checks but change no files.
3. The optional test `otherParametersAreIgnored` in T13 (assumption A-4; not required by AC-23).
4. The replacement of the placeholder line "No story-specific tasks have been planned yet." at the top of this file by a pointer line, because it was no longer true once this section existed. No earlier task or section was changed (there were none).

### Approval request

Please approve this US-108 plan, or tell me what to change. No implementation starts before you approve. After approval, the Implementation Agent starts with T1, T2 and T3 and works in dependency order.
