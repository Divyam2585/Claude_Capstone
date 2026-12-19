# 05 Implementation: US-108

Jira KAN-4, run 20261218-202517-us-108. Tasks T1 to T18 are done, and each one has real command output as evidence. T19 to T23 and T24 were not started. The Playwright suite was not run. `workflow-runs/`, `.claude/` and `CLAUDE.md` were not touched, and no `git commit`, `git push` or PR command was run. Maven commands were run from `todo-app/` in Git Bash as `./mvnw --batch-mode ...`, the same as the plan's `.\mvnw.cmd -B ...`.

## Tasks done

| Task | Status | Evidence |
|------|--------|----------|
| T1 Baseline | Done | `./mvnw --batch-mode verify` gave BUILD SUCCESS with `Tests run: 13, Failures: 0, Errors: 0, Skipped: 0` (TaskApiTest 5, TaskServiceTest 7, TodoAppApplicationTests 1). `git status --short` showed no change under `todo-app/` or to `README.md`. The only changes were the two `workflow-runs/20261218-202517-us-108/` files (`01-requirements.md`, `state.json`), which were already modified before this phase. |
| T2 `InvalidLimitException` and its 400 handler | Done | New unchecked exception with a no-argument constructor and the exact message `limit must be a whole number from 1 to 50.`. One new handler method `invalidLimit` returns `build(HttpStatus.BAD_REQUEST, ex.getMessage(), List.of())`. `./mvnw --batch-mode compile` gave BUILD SUCCESS. The `GlobalExceptionHandler.java` diff is `5 insertions(+)` and no deletions, so the four existing handlers and `build` are untouched. |
| T3 `findAllBy(Pageable)` | Done | One method `List<Task> findAllBy(Pageable pageable);` with no `@Query`. `./mvnw --batch-mode test` gave `Tests run: 13, Failures: 0, Errors: 0, Skipped: 0` and BUILD SUCCESS, so Spring Data accepted the derived method. |
| T4 `TaskService.recent(String)` | Done | Added the constants 5 and 50, `RECENT_SORT = Sort.by(Sort.Order.desc("updatedAt").nullsLast(), Sort.Order.desc("id"))`, and `@Transactional(readOnly = true) recent(String limit)`. The private helper `parseRecentLimit` follows the architecture's four steps. `null` means 5. The text must fully match `String.matches("[0-9]+")`. Leading zeros are dropped, and an empty remainder, more than 2 digits or a value above 50 throws `InvalidLimitException` before any repository call. The conversion is digit arithmetic, so there is no `Integer.parseInt` and no `Character.isDigit`. It calls `repository.findAllBy(PageRequest.of(0, n, RECENT_SORT))` and `TaskResponse.from(task, today)` with one `today()` per call. Diff for the file is `45 insertions(+), 0 deletions`. `./mvnw --batch-mode test` gave 13 tests, 0 failures, BUILD SUCCESS. |
| T5 `GET /recent` in `TaskController` | Done | `@GetMapping("/recent") public List<TaskResponse> recent(@RequestParam(required = false) String limit)` returns `service.recent(limit)`. `limit` stays a `String`. Diff is `5 insertions(+), 0 deletions`. `./mvnw --batch-mode test` gave 13 tests, 0 failures. HTTP behavior is proved by T10 to T15. |
| T6 Service test class, seam, empty table | Done | `RecentTasksServiceTest` uses exactly `@SpringBootTest`, with `@BeforeEach` and `@AfterEach` clears. Both required tests pass: `emptyTableReturnsEmptyList` and `sqlSeamControlsTheOrder`. `-Dtest=RecentTasksServiceTest` gave `Tests run: 2, Failures: 0, Errors: 0`. The full `./mvnw --batch-mode test` then gave `Tests run: 15, Failures: 0, Errors: 0`, with exactly two "Started ... in" context lines and no "table TASKS not found". AS-4 did not fire: H2 accepts the typed `Instant`. |
| T7 Ordering tests (service) | Done | Added `ordersNewestUpdatedAtFirst`, `equalUpdatedAtHigherIdFirst`, `tasksWithoutUpdatedAtComeLast` (three NULL rows, one with an id higher than every dated row), `includesCompletedTasks` and `repeatedCallsAreReadOnly`. `-Dtest=RecentTasksServiceTest` gave `Tests run: 7, Failures: 0`. |
| T8 Limit tests (service) | Done | Added `defaultLimitReturnsFirstFive` (7 tasks), `customLimitReturnsFirstN` (`"1"`, `"3"`), `leadingZeroLimitEqualsPlainLimit`, `maximumLimitWith51Tasks` and `fewerTasksThanLimitReturnsAll`. The 51-task test uses a loop of creates and one `batchUpdate`. `recent("50")` returns exactly 50, equal to the first 50 of the order built from the setup data, and `recent("51")` throws with the exact message. `-Dtest=RecentTasksServiceTest` gave `Tests run: 12, Failures: 0`. |
| T9 Invalid limits (service) | Done | Two `@ParameterizedTest` methods: `requiredInvalidLimitsAreRejected` (`0`, `51`, `abc`, `2.5`) and `extraInvalidLimitFormsAreRejected` (14 forms: `""`, `-1`, `+5`, `5.0`, `" 5"`, `"5 "`, `0x5`, `00`, `100`, `99999999999`, `"1,2"`, Arabic-Indic five and full-width five, and `"5\n"`). Each asserts `InvalidLimitException` and the literal message. `-Dtest=RecentTasksServiceTest` gave `Tests run: 30, Failures: 0`. |
| T10 API test class, empty array, route | Done | `RecentTasksApiTest` uses exactly `@SpringBootTest(webEnvironment = RANDOM_PORT)` and `@LocalServerPort`. JSON is read with Jackson 3 (`tools.jackson.databind.json.JsonMapper`, `JsonNode`). `emptyTableReturnsEmptyArray` gets 200 and body exactly `[]`. `recentRouteIsNotHandledAsId` gets 200 and a JSON array, and the body has no `Invalid value for parameter 'id'`, so R-4 did not fire. `-Dtest=RecentTasksApiTest` gave `Tests run: 2, Failures: 0`. The full suite then gave `Tests run: 45, Failures: 0`, with two context starts. |
| T11 Ordering tests (API) | Done | Same four data setups as T7, asserting the `id` list read from the JSON array. `-Dtest=RecentTasksApiTest` gave `Tests run: 6, Failures: 0`. |
| T12 Fields and overdue | Done | `itemEqualsGetById` checks that each item has exactly the nine keys and equals the body of `GET /api/tasks/{id}`. It covers a task with all fields and a task with `updatedAt` NULL, which serializes as `null` in both. `overdueFollowsTheRule` checks pending with a due date two days ago is `true` and completed with the same due date is `false`. `-Dtest=RecentTasksApiTest` gave `Tests run: 8, Failures: 0`. |
| T13 Limit tests (API) | Done | Added `defaultLimitReturnsFirstFive`, `customLimitReturnsFirstN`, `leadingZeroLimitEqualsPlainLimit`, `maximumLimitWith51Tasks` (`limit=50` returns 50, `limit=51` returns 400 with the exact message), `fewerTasksThanLimitReturnsAll` and the approved optional `otherParametersAreIgnored` (`limit=3&completed=true` returns 3 items including pending tasks). `-Dtest=RecentTasksApiTest` gave `Tests run: 14, Failures: 0`. |
| T14 Invalid limits (API) | Done | `requiredInvalidLimitsReturn400` has 4 cases and `extraInvalidLimitFormsReturn400` has 15 query strings: `limit=`, bare `limit`, `limit=-1`, `limit=%2B5`, `limit=5.0`, `limit=%205`, `limit=5%20`, `limit=0x5`, `limit=00`, `limit=100`, `limit=99999999999`, `limit=1&limit=2`, `limit=%D9%A5`, `limit=%EF%BC%95`, `limit=5%0A`. Each checks HTTP 400, JSON `status` 400, `error` `Bad Request`, the literal message, and `fieldErrors` an empty array. R-2 did not fire: the repeated `limit` already gave 400. `-Dtest=RecentTasksApiTest` gave `Tests run: 33, Failures: 0`. |
| T15 Regression guards | Done | Added `statsStillResolves`, `getByIdStillResolves` (existing id gives 200, `987654` gives 404 with `status` 404) and `otherParameterMessagesUnchanged` (`?priority=NOPE` gives `Invalid value for parameter 'priority'`, `/api/tasks/abc` gives `Invalid value for parameter 'id'`). `-Dtest=RecentTasksApiTest` gave `Tests run: 36, Failures: 0`. |
| T16 Full-suite gate | Done | See "T16 detail" below. N = 79. The reverse-order run also gave 79 tests and no "table TASKS not found". The `git status` scope matches the plan's list exactly. |
| T17 Real example from the running app | Done | See "T17 capture" below. |
| T18 README | Done | See "T18 detail" below. |

### T16 detail

- (a) `./mvnw --batch-mode verify` gave BUILD SUCCESS and `Tests run: 79, Failures: 0, Errors: 0, Skipped: 0`. **N = 79.** Per class: RecentTasksApiTest 36, TaskApiTest 5, RecentTasksServiceTest 30, TaskServiceTest 7, TodoAppApplicationTests 1 (36 + 5 + 30 + 7 + 1 = 79). The existing classes still report 5, 7 and 1. Only two "Started ... in" context lines appeared.
- (b) `./mvnw --batch-mode test "-Dsurefire.runOrder=reversealphabetical"` gave BUILD SUCCESS and `Tests run: 79, Failures: 0, Errors: 0, Skipped: 0`. The order was TaskServiceTest 7, RecentTasksServiceTest 30, TaskApiTest 5, RecentTasksApiTest 36, TodoAppApplicationTests 1. No "table TASKS not found" appeared. No `pom.xml` change was needed.
- (c) `git status --short` shows these changes:
  - Modified: `TaskController.java`, `GlobalExceptionHandler.java`, `TaskRepository.java`, `TaskService.java` and `README.md`.
  - New: `InvalidLimitException.java`, `RecentTasksServiceTest.java` and `RecentTasksApiTest.java`.
  - The two `workflow-runs/` files are also modified, but those were modified before this phase.
  - `TaskServiceTest.java`, `TaskApiTest.java`, `TodoAppApplicationTests.java`, `pom.xml`, both `application.properties`, `static/` and `db/` are unchanged. `git diff --numstat` shows 0 deletions in every production file.

### T17 capture

`powershell -NoProfile -File scripts/build.ps1` gave BUILD SUCCESS, `Tests run: 79, Failures: 0`, and the jar `todo-app-0.0.1-SNAPSHOT.jar` (56751075 bytes). Port 8082 was free before the start (checked with `netstat`). The app was started with `java -jar todo-app/target/todo-app-0.0.1-SNAPSHOT.jar --server.port=8082 "--spring.datasource.url=jdbc:h2:mem:readme;DB_CLOSE_DELAY=-1"`. `/actuator/health` returned 200. With `curl.exe` three tasks were created with `POST /api/tasks` (all returned HTTP 201) and then task 2 was changed with `PUT /api/tasks/2` (HTTP 200, title and `completed` changed) so that it became the newest. The raw response of `curl.exe -s -i "http://localhost:8082/api/tasks/recent?limit=3"`:

```
HTTP/1.1 200 
Content-Type: application/json
Content-Length: 688
Date: Sat, 19 Dec 2026 11:03:10 GMT

[{"id":2,"title":"Review pull requests (urgent)","description":null,"completed":true,"priority":"HIGH","dueDate":null,"overdue":false,"createdAt":"2026-12-19T11:03:06.798657Z","updatedAt":"2026-12-19T11:03:09.133128Z"},{"id":3,"title":"Plan the sprint","description":"Pick stories for next week","completed":false,"priority":"LOW","dueDate":null,"overdue":false,"createdAt":"2026-12-19T11:03:07.934616Z","updatedAt":"2026-12-19T11:03:07.934616Z"},{"id":1,"title":"Write status report","description":"Weekly report for the team","completed":false,"priority":"HIGH","dueDate":"2026-12-30","overdue":false,"createdAt":"2026-12-19T11:03:05.530934Z","updatedAt":"2026-12-19T11:03:05.530934Z"}]
```

`/api/tasks/stats` on the same run (HTTP 200): `{"total":3,"completed":1,"pending":2,"overdue":0,"byPriority":{"LOW":1,"MEDIUM":0,"HIGH":2}}`.

Stop and check: the listener was a Windows process started by the agent. It was stopped. Afterwards `netstat -ano | grep -E ":8082\s.*LISTENING"` printed `none`, and no java process remained. Only client-side TIME_WAIT sockets remained. `todo-app/data/` does not exist, so the file database was never touched. The app log is in `/tmp/us108-app.log`, outside the repository.

### T18 detail

`git diff -- README.md` shows exactly three hunks (`42 insertions(+), 1 deletion(-)`):

1. The line `runs 13 JUnit tests` became `runs 79 JUnit tests` (N from T16). The line `runs 13 Playwright tests` is unchanged.
2. A new API-table row `GET /api/tasks/recent?limit=` sits directly after the `/stats` row. It says most recently updated first (equal `updatedAt`: higher id first), completed tasks included, default 5, `limit` 1 to 50, and 400 for any other `limit`.
3. An example response block for `GET /api/tasks/recent?limit=3`, copied from the T17 capture. It is pretty-printed, and the field names and values are as captured. The three items were compared field by field with the capture, and they match.

One extra sentence first added to the `Errors:` line was removed, because T18's "Done when" allows only these hunks.

## Files changed

Production:
- `todo-app/src/main/java/com/capstone/todo/exception/InvalidLimitException.java` (new): unchecked exception carrying the exact message.
- `todo-app/src/main/java/com/capstone/todo/exception/GlobalExceptionHandler.java`: one new handler method for it (+5 lines).
- `todo-app/src/main/java/com/capstone/todo/repository/TaskRepository.java`: `findAllBy(Pageable)` (+4 lines).
- `todo-app/src/main/java/com/capstone/todo/service/TaskService.java`: constants, `recent(String)` and the strict parse helper (+45 lines).
- `todo-app/src/main/java/com/capstone/todo/controller/TaskController.java`: `GET /recent` (+5 lines).

Tests (new):
- `todo-app/src/test/java/com/capstone/todo/service/RecentTasksServiceTest.java`: 30 tests.
- `todo-app/src/test/java/com/capstone/todo/controller/RecentTasksApiTest.java`: 36 tests.

Docs:
- `README.md`: API row, example response, JUnit count.

## Tests

Every command was run from `todo-app/` (Git Bash), except `scripts/build.ps1`, which was run from the repository root.

- `./mvnw --batch-mode verify` gave `Tests run: 13, Failures: 0, Errors: 0, Skipped: 0` before any change (T1), and `Tests run: 79, Failures: 0, Errors: 0, Skipped: 0` after (T16a).
- `./mvnw --batch-mode test "-Dsurefire.runOrder=reversealphabetical"` gave 79 tests, 0 failures.
- `powershell -NoProfile -File scripts/build.ps1` gave 79 tests, 0 failures, BUILD SUCCESS.
- The class counts after each task are in the table above.
- Not run: the Playwright suite, which is Phase 7 (T21). The Gherkin and Playwright additions were not made, per the Phase 1 decision.

The orchestrator cross-checked the report against disk after it arrived: `git diff --numstat` matches the line counts above, no commit was made (HEAD is still `0a090f3`), nothing listens on port 8082, no java process remains, and `todo-app/data/` does not exist. The orchestrator did not re-run the tests; the verification phase does that.

## Deviations from the plan

- No contingency fired. AS-4 (typed `Instant` on H2), R-2 (repeated `limit`), R-3 (null-last) and R-4 (`/recent` against `/{id}`) all passed with the designed code, so no fallback was applied. The null-last test proves the outcome only, as the plan says.
- The strict parse converts the 1 or 2 validated digits by arithmetic instead of calling `Integer.parseInt` on the substring. This follows the architecture's rule and is only a style choice.
- Additions inside the approved scope:
  - `maximumLimitWith51Tasks` (service) also asserts that `"0050"` equals `"50"`, a form listed in the architecture's strict-rule table.
  - `itemEqualsGetById` covers a task with `updatedAt` NULL as well.
  - `otherParametersAreIgnored` was done, as approved.
- Per-class test counts are: service 30 (2 + 5 + 5 + 4 + 14) and API 36 (2 + 4 + 2 + 6 + 19 + 3).
- The PostToolUse hook reported failed Maven runs three times (`TaskService.java`, and two edits to `RecentTasksServiceTest.java`). Each was an intermediate compile error caused by the order of multi-step edits (a symbol or import added in the next edit). Each was fixed by completing the edit, and the explicit runs above are the results of record.

## Open issues

- T19 to T23 (review, `verify` again, Playwright, the manual `limit=%ZZ` check, evidence checks) are not done. T24 stays blocked on the T22 result.
- Phase 7 needs to run the existing 13 Playwright tests (D-4) and the one-time `limit=%ZZ`, `%`, `%1` check (D-1, R-12). Neither was run here.
- The README example comes from a throwaway in-memory database, so ids and timestamps are illustrative only. It is a real response from the built jar.
- A baseline behavior showed up during the T17 capture and is out of scope for this story: the `PUT /api/tasks/{id}` response returns the old `updatedAt`. In the capture, PUT task 2 returned `updatedAt` equal to `createdAt` (`11:03:06.798657Z`), while `/recent` shows the real stored value (`11:03:09.133128Z`). The response is built before the entity is flushed and `@PreUpdate` runs. `/recent` is correct because it reads the stored value.
- Line endings: `core.autocrlf` is true. `TaskRepository.java` and the three new files are LF in the working tree, and Git prints an "LF will be replaced by CRLF" warning for them. Diffs are unaffected.
- The artifacts' stale `docs/` and `.github/` references were not treated as a problem. By decision Q-1, `docs/05-testing/test-plan-and-results.md` and `docs/03-design/low-level-design.md` are not updated.
- All changes are uncommitted, as required.
