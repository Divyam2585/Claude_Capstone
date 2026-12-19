# 07 Verification: US-108

Jira KAN-4, run 20261218-202517-us-108. Verifier: Verification Agent (Phase 7). Date: 2026-12-19. HEAD is `0a090f3`. The change is uncommitted. Product code, tests and documents were not edited by this phase. The Maven commands ran from `todo-app/` in Git Bash. The two scripts ran with `powershell -NoProfile -File`. The paths below are relative to the repository root.

## Summary

- All checks passed: 79 JUnit tests, 13 of 13 Playwright tests, and the manual `%ZZ` check.
- Task T22 landed on outcome (b). Tomcat did not drop the malformed percent-escapes and answer 200 as D-1 predicted. It answered 400. The body is Spring Boot's default error JSON, not the app's error shape. This is listed under Gaps (G-1) for the user to see at the final gate.
- Nothing fails. The verdict is ready.

## Checks run

| Task | Command | Result |
|------|---------|--------|
| T20 | `cd todo-app && ./mvnw --batch-mode verify` | BUILD SUCCESS. `Tests run: 79, Failures: 0, Errors: 0, Skipped: 0`. Per class: RecentTasksApiTest 36, TaskApiTest 5, RecentTasksServiceTest 30, TaskServiceTest 7, TodoAppApplicationTests 1 (36 + 5 + 30 + 7 + 1 = 79). This matches the implementer's claim. The surefire XML lists 30 and 36 test cases for the two new classes. |
| T20 (README) | README line 33 compared with the total | README says `runs 79 JUnit tests`, and 79 is the surefire total. README line 34 says `runs 13 Playwright tests`, and the Playwright run below counted 13. Both numbers are correct. No other file outside `workflow-runs/` states a test count (searched `.md`, `.ps1`, `.json` and `.txt`). |
| extra | `./mvnw --batch-mode test "-Dsurefire.runOrder=reversealphabetical"` | BUILD SUCCESS, 79 tests, 0 failures. Order: TaskServiceTest 7, RecentTasksServiceTest 30, TaskApiTest 5, RecentTasksApiTest 36, TodoAppApplicationTests 1. No "table TASKS not found" appeared. This confirms the implementer's isolation claim. |
| T21 build | `powershell -NoProfile -File scripts/build.ps1` | BUILD SUCCESS, 79 tests, 0 failures. Jar `todo-app-0.0.1-SNAPSHOT.jar`, 56751075 bytes. |
| T21 e2e | `powershell -NoProfile -File scripts/test-e2e.ps1` | `npm install` ran by itself (`added 3 packages ... found 0 vulnerabilities`). The suite then ran with no network or hook problem: `Running 13 tests using 1 worker`, then `13 passed (14.4s)`. All 13 existing tests were green, including "S5 statistics > Statistics summarise tasks". The HTML report is in `tests/playwright-report`. |
| T21 git | `git status --short` after the run | No change to `tests/package.json` or `tests/package-lock.json`. The new `tests/node_modules`, `tests/playwright-report` and `tests/test-results` are git-ignored. Port 8081 was free before the run and nothing listens on it afterwards. |

### T22 manual checks (jar on port 8082)

Setup:
- Started with `java -jar todo-app/target/todo-app-0.0.1-SNAPSHOT.jar --server.port=8082 "--spring.datasource.url=jdbc:h2:mem:verify;DB_CLOSE_DELAY=-1"`. It ran as a background task, and the harness captured its log.
- `/actuator/health` returned 200 `{"status":"UP"}`.
- Port 8082 was held by one java process. The verifier confirmed that PID was the one it started.
- `todo-app/data/` does not exist, so the file database was never used.
- All requests used `curl.exe`.

Malformed percent-escapes (T22 proper):

| Request | Status line | Body |
|---------|-------------|------|
| `/api/tasks/recent?limit=%ZZ` | `HTTP/1.1 400` | `{"timestamp":"2026-12-19T11:18:41.179Z","status":400,"error":"Bad Request","path":"/api/tasks/recent"}` |
| `/api/tasks/recent?limit=%` | `HTTP/1.1 400` | `{"timestamp":"2026-12-19T11:18:41.252Z","status":400,"error":"Bad Request","path":"/api/tasks/recent"}` |
| `/api/tasks/recent?limit=%1` | `HTTP/1.1 400` | `{"timestamp":"2026-12-19T11:18:41.336Z","status":400,"error":"Bad Request","path":"/api/tasks/recent"}` |

- All three responses carried `Connection: close`.
- App log, one ERROR line per request: `Servlet.service() for servlet [dispatcherServlet] ... threw exception [Request processing failed: org.apache.tomcat.util.http.InvalidParameterException: Character decoding failed. Parameter [limit] with value [%ZZ] has been ignored. ...] with root cause`. The root cause was `UDecoder$DecodeException: The hexadecimal encoding is invalid`. The `%` and `%1` requests logged the same line with `End of file (EOF)`.
- **Classification: (b), any 400.** Nothing returned 200, and nothing returned 500. The design expected Tomcat to drop the value and answer 200 with the default 5 (AS-3, F-1). It did not. Tomcat raises an exception when the parameter is read, and the 400 comes from the container's default error page. Per T22 (b) and D-1, no code or requirement changes. The one difference from the approved design is described under Gaps (G-1).

Sanity checks on the live app:

| Request | Result |
|---------|--------|
| `GET /api/tasks/recent` on the empty database | `HTTP/1.1 200`, `Content-Length: 2`, body `[]` |
| `GET /api/tasks/recent?limit=0` | `HTTP/1.1 400`, `{"status":400,"error":"Bad Request","message":"limit must be a whole number from 1 to 50.","fieldErrors":[]}` |
| `GET /api/tasks/stats` (empty) | `HTTP/1.1 200`, `{"total":0,"completed":0,"pending":0,"overdue":0,"byPriority":{"LOW":0,"MEDIUM":0,"HIGH":0}}` |

Extra live checks, added to give independent evidence per criterion. Seven tasks were created through `POST` (all 201). Then task 2 was changed with `PUT` (200) and task 5 was completed with `PATCH` (200):

| Check | Result |
|-------|--------|
| `/recent` with no `limit` | Ids in order: 5, 2, 7, 6, 4. Exactly 5 items, newest updated first. Completed task 5 is first, and the `PUT` task 2 is second. |
| `/recent?limit=1` | `id` 5 only |
| `/recent?limit=05` | 5, 2, 7, 6, 4 (same as `limit=5`) |
| `/recent?limit=50` | 7 items (fewer tasks than the limit, so all are returned) |
| `/recent?limit=3`, raw response | 200, a JSON array of 3 items, each with the keys `id,title,description,completed,priority,dueDate,overdue,createdAt,updatedAt` in that order |
| `limit=51`, `abc`, `2.5`, `` (empty), `-1`, `%2B5`, `%205`, `99999999999`, `1&limit=2`, `5.0`, and the bare `?limit` | Every one returned HTTP 400 with the identical body `{"status":400,"error":"Bad Request","message":"limit must be a whole number from 1 to 50.","fieldErrors":[]}` |
| `GET /api/tasks/1` | 200, same nine fields |
| `GET /api/tasks/987654` | 404 `{"status":404,"error":"Not Found","message":"Task 987654 not found","fieldErrors":[]}` |
| `GET /api/tasks/abc` | 400 `Invalid value for parameter 'id'` |
| `GET /api/tasks?priority=NOPE` | 400 `Invalid value for parameter 'priority'` (unchanged) |
| `GET /api/tasks/stats` | 200 `{"total":7,"completed":1,"pending":6,"overdue":0,"byPriority":{"LOW":0,"MEDIUM":6,"HIGH":1}}` |
| `GET /api/tasks` (list) | 7 items |
| Read only: two `/recent` calls, hashed | Identical hashes |

Stop and check:
- Only the process the verifier started was stopped (`taskkill` on that PID, "SUCCESS").
- The background task then reported exit code 1. This is expected after a forced kill.
- Afterwards `netstat` showed nothing listening on 8081 or 8082, and no java process remained.
- `git status --short` was unchanged from before the checks, with nothing added or removed. HEAD is still `0a090f3`.

## Acceptance criteria

| AC | Status | Evidence |
|----|--------|----------|
| AC-18 order, tie-break, nulls last, completed, nine fields | Met | JUnit: `ordersNewestUpdatedAtFirst`, `equalUpdatedAtHigherIdFirst`, `tasksWithoutUpdatedAtComeLast`, `includesCompletedTasks` and `sqlSeamControlsTheOrder` at service level, plus `itemEqualsGetById` and `overdueFollowsTheRule` at API level. All ran in the 79 passing tests, in both class orders. Live: with 7 tasks, `/recent` returned 5, 2, 7, 6, 4. That is newest `updatedAt` first, with the completed task 5 first and the `PUT` task 2 second. Every item had exactly the nine keys. The tie-break and NULL `updatedAt` cases cannot be produced through the public API. They are proved by JUnit only, where `updated_at` is set with SQL. |
| AC-19 empty table gives `[]` | Met | Live: 200, `Content-Length: 2`, body `[]`. JUnit: `emptyTableReturnsEmptyList` and `emptyTableReturnsEmptyArray`. |
| AC-20 default 5, `limit=N`, `05`, 1 and 50 | Met | Live: default gave 5 items, `limit=1` gave 1, `limit=05` gave the same ids as 5, `limit=50` gave all 7. JUnit: `defaultLimitReturnsFirstFive`, `customLimitReturnsFirstN`, `leadingZeroLimitEqualsPlainLimit`, `fewerTasksThanLimitReturnsAll` and `maximumLimitWith51Tasks` (51 tasks: `limit=50` returns 50, `limit=51` returns 400), at both levels. |
| AC-21 invalid limits give the exact 400 | Met, with the one container-level exception in G-1 | Live: `51`, `abc`, `2.5`, `0`, the empty value, the bare `?limit`, `-1`, `%2B5`, `%205`, `5.0`, `99999999999` and the repeated `limit=1&limit=2` all returned 400 with the exact message and `fieldErrors: []`. JUnit: `requiredInvalidLimitsAreRejected` and `extraInvalidLimitFormsAreRejected` (service), and `requiredInvalidLimitsReturn400` and `extraInvalidLimitFormsReturn400` (API, checking status, JSON status, `error`, message and empty `fieldErrors`). Not covered by that exact body: `%ZZ`, `%` and `%1`. These come from the container and return 400 in Spring Boot's default body (T22 above). |
| AC-22 existing endpoints unchanged | Met | The existing 13 JUnit tests are still in the 79 and pass. The Playwright suite passed 13 of 13, including "Statistics summarise tasks". Live: `/stats` returned 200 with the statistics shape. `/1` returned 200. `/987654` returned 404 in the error shape. `/abc` and `?priority=NOPE` kept their messages. List, `POST`, `PUT` and `PATCH` all worked. JUnit guards: `statsStillResolves`, `getByIdStillResolves`, `otherParameterMessagesUnchanged`, `recentRouteIsNotHandledAsId`. |
| AC-23 JUnit tests cover the listed cases | Met | Each listed case maps to a named test that surefire reports as run and passed: 30 service tests and 36 API tests. `./mvnw verify` runs them. The malformed-percent-escape row is not a JUnit case, by D-1 (checked by hand in T22). |
| AC-24 README row, example, count | Met | The README row is at line 53, directly after `/stats`, and names the optional `limit` parameter. The example is at lines 60 to 98. Its field names, field order and value formats match what the live app returned. The keys and the ISO timestamp format were checked against the live capture. The `dueDate` string value in the example (task 1) comes from the implementer's T17 capture and was not re-captured. The count is 79, and the surefire total is 79. "13 Playwright" is unchanged and correct. |

## Task evidence (T23)

- T1 to T18: every task has real command output or an observation in `05-implementation.md`. The per-class counts, the 79 total, the reverse-order run, the scope and the line counts were checked against the verifier's own runs and `git diff --numstat`. Production files show 0 deleted lines: `TaskController` 5/0, `GlobalExceptionHandler` 5/0, `TaskRepository` 4/0, `TaskService` 45/0. README is 42/1, and the one deleted line is the old count.
- T19: `06-code-review.md` has a pass verdict, with four advisory Low findings accepted by the user.
- Scope: `git status` lists only the files in the plan's T16(c) list, plus `README.md`, `InvalidLimitException.java` and the run-folder files. These are unchanged: `pom.xml`, both `application.properties`, `static/`, `db/` and the three existing test classes.
- README is the only document changed by implementation.
- `02-architecture.md`, `03-design-review.md` and `04-plan.md` have no diff. `01-requirements.md` has exactly one changed line, the Source line, which now cites Jira KAN-4. That is expected: the orchestrator made it before Phase 4, with the user's approval. `state.json` and the new artifact files are pipeline bookkeeping.

## CR-3 and T24

- The README sentence is "400 for any other `limit`". The `%ZZ`, `%` and `%1` family also returns 400, so the sentence is true as written. The README does not promise a body shape.
- Outcome (b) means CR-3's concern (a 200 for `%ZZ`) did not materialise. **CR-3 can be closed with no README change.**
- **T24 is not needed.** The plan applies it only to outcome (a). Requirements and README are untouched.
- The one remaining difference from the requirement text is G-1.

## Documentation quality

- The README row, the example and the counts agree with each other and with the live app. The row says default 5, `limit` 1 to 50, and 400 otherwise, which matches the behavior.
- Nothing stale was found. The README's other lines were not changed. Searches for old counts such as "13 JUnit" found none outside `workflow-runs/`.
- The run-folder documents agree: AC ids, the 79 total, and the 30 and 36 per-class counts match across `05`, `06` and the verification results.
- Stale by decision Q-1, not checked and not updated: the former `docs/05-testing/test-plan-and-results.md` and `docs/03-design/low-level-design.md`. These files are no longer in the working tree and remain in commit `ea4c2ed`. The plan's text still cites them and its header says so.

## Secret scan

- Scanned every changed and new file: the five production files, `InvalidLimitException.java`, both new test classes, `README.md`, `01-requirements.md`, `05-implementation.md`, `06-code-review.md` and `state.json`.
- Patterns covered passwords, secrets, API and access keys, tokens, authorization headers, private keys, cloud and GitHub token prefixes, and email addresses.
- Result: no secrets, credentials or personal data in the changed content.
- Two hits, both harmless: README line 116 names an environment variable for GitHub access in existing setup text, with no value and outside this change's diff. `06-code-review.md` line 75 contains the word "tokens" in a sentence saying there are none.
- `.env*` files were not read.

## Gaps

- **G-1 (for the user to see at the final gate, not a failure).** The malformed percent-escape (`limit=%ZZ`, `%`, `%1`) does not reach the application. Tomcat raises `InvalidParameterException`, and the container answers 400 with Spring Boot's default error body, `{timestamp,status,error,path}`. That body has no `message` and no `fieldErrors`, so it is not the existing error shape. Each such request also writes an ERROR line to the app log. D-1 had accepted a container-level exception and predicted 200 with the default 5, so the status is closer to FR-12 than the design expected. No code or requirement was changed, as T22 (b) says. Whether to wire this family into the app's error shape is a separate decision for the user. Nothing in this story requires it.
- Untested or not checked here:
  - The null-last SQL mechanism. The tests prove the outcome only (R-3), because H2 already puts NULL last on a descending sort.
  - Behavior on a database other than H2. Behavior of other HTTP methods on `/recent` (A-5).
  - A live run of the tie-break and NULL `updatedAt` rows. They cannot be produced through the API and are covered by JUnit only.
  - The UI. There is no UI change, but the Playwright UI tests did pass.
  - Performance. No target was set (NFR-8).
- Advisory findings accepted by the user, unchanged: CR-1 (duplicated test helpers), CR-2 (literal Unicode digits in a test source), CR-4 (the `PUT` and `PATCH` responses carry the old `updatedAt`, which is pre-existing and out of scope). The verifier saw CR-4 in the T17 capture and did not re-test it.
- Failures: none. No test failed, and no check was blocked. The first Bash attempts of two of the verifier's own commands were refused by the guard hook because a redirection character appeared in a label or regex. They were rewritten, and that did not affect any result.

## Orchestrator cross-check

After the report arrived, the orchestrator checked the disk: nothing listens on ports 8081 or 8082, no java process remains, `todo-app/data/` does not exist, `tests/package.json` and `tests/package-lock.json` are unchanged, and HEAD is still `0a090f3`. The orchestrator did not re-run the tests.

## Verdict

**Ready.**

- BUILD SUCCESS with 79 of 79 JUnit tests, in normal and reverse class order.
- The 13 existing Playwright tests passed.
- All seven acceptance criteria (AC-18 to AC-24) have evidence. The README counts are correct.
- Scope is additive, and the secret scan is clean.
- G-1 is the one item to note at the final gate. All changes remain uncommitted, and nothing was committed, pushed or raised as a PR.
