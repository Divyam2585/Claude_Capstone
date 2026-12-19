# 06 Code review: US-108

Jira KAN-4, run 20261218-202517-us-108. Reviewer: Code Review Agent (Phase 6, read-only). Paths are relative to the repository root.

## Scope reviewed

**Artifacts compared with the change:** `workflow-runs/20261218-202517-us-108/01-requirements.md` to `05-implementation.md` (decisions D-1 to D-5 and Q-1 as approved, plan T19 checklist, the implementer's report treated as claims).

**Change inspected (uncommitted working tree, HEAD is `0a090f3`):**
- Read-only git commands: `git status --short`, `git diff`, `git diff --numstat`, `git log --oneline -3`.
- Production files read in full: `todo-app/src/main/java/com/capstone/todo/controller/TaskController.java`, `service/TaskService.java`, `repository/TaskRepository.java`, `exception/GlobalExceptionHandler.java`, `exception/InvalidLimitException.java` (new), plus `model/Task.java`, `dto/TaskResponse.java`, `dto/TaskRequest.java` and `config/ClockConfig.java` for context.
- Tests read in full: `todo-app/src/test/java/com/capstone/todo/service/RecentTasksServiceTest.java` (new), `todo-app/src/test/java/com/capstone/todo/controller/RecentTasksApiTest.java` (new). The first 50 lines each of the existing `TaskServiceTest` and `TaskApiTest`, and `todo-app/src/test/resources/application.properties`, were read for style and isolation.
- `todo-app/pom.xml` and `README.md` read in full.
- Searches over `todo-app/src` for `sleep`, `Instant.now`, `Timestamp`, `@DirtiesContext`, `@MockitoBean`, `@TestPropertySource`, `@ActiveProfiles`, `@Transactional`, `com.fasterxml`, `parseInt`, `isDigit`. Search for `13 JUnit`, `13 Playwright`, `79` outside `workflow-runs/`. Search for `recent` in `static/`.

**Not done, by design:** Maven, the application and any test were not run. Every statement about tests passing in this review is the implementer's claim in `05-implementation.md`, not the reviewer's result. Those claims were cross-checked against the code and the diff where the diff can show them (counts, line numbers, scope).

**Working-tree change set (`git status --short`):**
- Modified: `README.md`, `TaskController.java`, `GlobalExceptionHandler.java`, `TaskRepository.java`, `TaskService.java`.
- New: `InvalidLimitException.java`, `RecentTasksServiceTest.java`, `RecentTasksApiTest.java`.
- Pipeline files, not code: `workflow-runs/.../01-requirements.md` (one line, the Source line now points to KAN-4), `state.json`, `05-implementation.md`.

## Summary

No blocking finding. The production change is small, additive and matches the approved design. The tests cover every architecture "Test design" row with named tests, and they carry real discriminating power (the ordering assertions differ from both id-ascending and id-descending order). There are four advisory Low findings. One is a pre-existing behavior the implementer reported, and it is judged advisory only.

## Checklist results (T19 and the extra checks)

**(a) AC-18 to AC-24 traced to code and named tests**

| AC | Code | Named tests (file:line of the method) |
|----|------|----------------------------------------|
| AC-18 order, tie-break, nulls last, completed, nine fields | `TaskController.java:45-48`, `TaskService.java:32-33` (`RECENT_SORT`) and `:60-67`, `TaskRepository.java:11`, `TaskResponse.from` unchanged | Service: `RecentTasksServiceTest.java:113` ordersNewestUpdatedAtFirst, `:128` equalUpdatedAtHigherIdFirst, `:141` tasksWithoutUpdatedAtComeLast, `:159` includesCompletedTasks, `:102` sqlSeamControlsTheOrder. API: `RecentTasksApiTest.java:158`, `:173`, `:186`, `:204`, `:219` itemEqualsGetById, `:243` overdueFollowsTheRule |
| AC-19 empty table | Empty list from the repository | Service `:97` emptyTableReturnsEmptyList. API `:138` emptyTableReturnsEmptyArray (body exactly `[]`) |
| AC-20 default 5, N, `05`, 1 and 50 | `TaskService.java:30-31`, `:62-65` | Service `:192`, `:202`, `:210`, `:220`, `:233`. API `:260`, `:270`, `:278`, `:288` (51 tasks: `limit=50` returns 50, `limit=51` is 400), `:301`, `:308` otherParametersAreIgnored |
| AC-21 exact 400 | `TaskService.java:137-160`, `InvalidLimitException.java:5-7`, `GlobalExceptionHandler.java:39-42` | Service `:241` (0, 51, abc, 2.5) and `:250` (14 extra forms). API `:326` (4 required) and `:337` (15 extra forms), both through `assertLimitRejected` at `:341` (status, JSON status, `error`, message, empty `fieldErrors`) |
| AC-22 no regression | Only additions; `/{id}` and `typeMismatch` untouched | API `:354` statsStillResolves, `:365` getByIdStillResolves (200, and 404 with `status` 404), `:378` otherParameterMessagesUnchanged, `:146` recentRouteIsNotHandledAsId. Existing test files are unmodified. Runtime proof by the Playwright suite is still pending (T21) |
| AC-23 JUnit tests | Two new classes | Counted by reading: service 2+5+5+4+14 = 30, API 2+4+2+6+19+3 = 36, existing 7+5+1 = 13, total 79. The run itself is not verified by the reviewer |
| AC-24 README | `README.md:33`, `:53`, `:60-98` | Table row sits directly after `/stats` and names the `limit` parameter. Example fields, order and values match the capture recorded in `05-implementation.md` item by item (id 2, 3, 1). Field order matches the `TaskResponse` record. The "13 to 79" change matches the reviewer's count of 79. "13 Playwright" is unchanged. No other document outside `workflow-runs/` states a test count |

**(b) Architecture "Test design" rows.** All 15 rows have a named test at the level the table asks for. The malformed percent-escape row is correctly not a JUnit case (D-1) and is left to T22. The read-only row is service-only (`RecentTasksServiceTest.java:174`). The "Fields" row is API-only (`:219`, `:243`).

**(c) Strict limit parse (`TaskService.java:137-160`).**
- There is no `Integer.parseInt` and no `Character.isDigit` anywhere in `todo-app/src` (searched).
- The check is `limit.matches("[0-9]+")`. `String.matches` is a full match, so `5\n` fails. The trailing-newline problem exists only with `$` plus `find`. `[0-9]` is a literal ASCII range, so U+0665 (Arabic-Indic five) and U+FF15 (full-width five) fail. Both are covered by tests at both levels (`RecentTasksServiceTest.java:249`, `RecentTasksApiTest.java:336`).
- The empty value (`limit=` and bare `?limit`) is not null in Spring for a `String` parameter without a default, so it reaches the regex and fails. This is reasoned from Spring's resolver behavior and covered by tests that were not run by the reviewer.
- Leading zeros are dropped. Zero digits left or more than 2 digits throws, so `99999999999` cannot overflow. A value above 50 throws. The final conversion is digit arithmetic on already validated characters.
- The limit is never put into query text: `PageRequest.of(0, n, RECENT_SORT)` carries an int. The message is a constant in the exception, never built from input.
- A repeated `limit` becomes `"1,2"` through Spring's array-to-string conversion (reasoned by the design review and the plan), which fails the regex. Any repeated or comma-containing value contains a comma, so no repeated form can pass. The API test at `RecentTasksApiTest.java:335` exists. It was not run by the reviewer.

**(d) Scope.**
- The five production files have 0 deleted lines (`git diff --numstat`: TaskController 5/0, GlobalExceptionHandler 5/0, TaskRepository 4/0, TaskService 45/0). README is 42/1 (the one deleted line is the old test count).
- `pom.xml`, both `application.properties`, `static/`, `db/` and the three existing test classes are not in `git status`. There is no new dependency. `grep recent` in `static/` finds nothing.
- The two `workflow-runs` modifications are pipeline bookkeeping outside the T16(c) list. The `01-requirements.md` diff is the single Source line (Jira KAN-4).

**(e) Test conventions.**
- Annotations are exactly `@SpringBootTest` (`RecentTasksServiceTest.java:30`) and `@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)` (`RecentTasksApiTest.java:43`), with no other attribute.
- No `@DirtiesContext`, `@MockitoBean`, `@TestPropertySource`, `@ActiveProfiles` or test-class `@Transactional` (searched).
- Both classes clear `tasks` in `@BeforeEach` and `@AfterEach`.
- Fixed whole-second `BASE = 2026-01-01T00:00:00Z` plus whole minutes, bound as a typed `Instant` through `?`. There is no `Instant.now`, `Timestamp` or sleep in the new tests (searched).
- The message is typed as a literal in the tests (inline in the service test, a test-local constant in the API test). It is not the production constant.
- JSON uses `tools.jackson.databind` (Jackson 3). No `com.fasterxml` anywhere.
- Existing tests are untouched.

**Extra checks**
- **Null-last and tie-break.** `RECENT_SORT = desc(updatedAt).nullsLast(), desc(id)` gives dated rows first (newest first), then NULL rows, higher id first, even where a NULL row has the highest id. This matches FR-10 and AC-18. The service and API tests use three NULL rows including one with the highest id. As the plan already says, these tests prove the outcome only, because H2 already puts NULL last on a descending sort. Whether `nullsLast()` is honored through the derived query is shown only indirectly by the existing ascending test `sortedByDueDateNullsLast`.
- **Derived `findAllBy(Pageable)` returning `List`.** Valid derived query. It returns a `List`, so no count query is issued. The sort and size come from the `Pageable`. `id desc` makes the order total.
- **Read-only transaction.** `TaskService.java:60` has `@Transactional(readOnly = true)`, overriding the class-level `@Transactional`. The parse runs inside it, and the exception is unchecked and unwrapped, so the handler sees `InvalidLimitException`.
- **Layering and error shape.** Controller to service to repository. The 400 is built by the existing `build(...)` helper, so the shape is `{status, error, message, fieldErrors[]}` with `Bad Request`. No request body, so Bean Validation is not involved or bypassed. `typeMismatch` and its message are unchanged.
- **Tests that could pass while the behavior is wrong.** No weak assertions that matter were found:
  - Ordering tests compare full id lists whose expected order differs from both id-ascending and id-descending.
  - Limit tests build a scrambled order (task i gets minute (i*5) mod count, with the assertion that count is not a multiple of 5) and compare against the first N of that order.
  - `otherParametersAreIgnored` would fail if `completed=true` were applied.
  - No state leaks between tests: both classes clear before and after.
- **HTML and secrets.** No UI change, so the HTML-escape rule is not touched. No secrets, tokens or personal data are in the diff.
- **Line endings.** No mixed endings. The files with CRLF (for example `TaskService.java`, `TaskController.java`, `GlobalExceptionHandler.java`) are CRLF on every line. `TaskRepository.java`, the three new files and `README.md` are LF on every line. Not a finding.

## Findings

| ID | Severity | Blocking | file:line | Issue | Evidence | Suggested fix | Confidence | Status |
|----|----------|----------|-----------|-------|----------|---------------|------------|--------|
| CR-1 | Low | Advisory | `todo-app/src/test/java/com/capstone/todo/service/RecentTasksServiceTest.java:33-94` and `todo-app/src/test/java/com/capstone/todo/controller/RecentTasksApiTest.java:46-135` | The two test classes duplicate their data helpers: `BASE`, `create` (two overloads), `setUpdatedAt`, `setUpdatedAtNull`, `createScrambled`. The same data setups are also repeated in the ordering tests (4-task, 3-task, 5-task NULL mix, completed mix). A future change to the seam (for example the AS-4 fallback or the table name) must be made in both places. | Both files contain the same method bodies; for example `createScrambled` is identical in both (`RecentTasksServiceTest.java:79-94`, `RecentTasksApiTest.java:120-135`). | Optional: move the helpers into one plain, non-Spring, package-private helper class in the test tree that takes `TaskService` and `JdbcTemplate` as arguments. This adds no annotation and no context, so the two cached contexts are still reused, and the test count (79) does not change. Not needed for approval. | High | Confirmed |
| CR-2 | Low | Advisory | `todo-app/src/test/java/com/capstone/todo/service/RecentTasksServiceTest.java:248-249` | The Arabic-Indic five and the full-width five are typed as literal non-ASCII characters in a Java source file. If the file were ever compiled or saved with a different encoding, the two values would turn into other text that is also rejected. The test would keep passing but would stop testing the Unicode-digit case (the one `Character.isDigit` or `Integer.parseInt` would wrongly accept). | The file reads as UTF-8 here and the characters display correctly. `todo-app/pom.xml` inherits `spring-boot-starter-parent`, which sets UTF-8 as the source encoding (reasoned from the parent, not run). The API test already uses ASCII percent-encoding (`%D9%A5`, `%EF%BC%95`) and is not affected. | Write them as the Unicode escapes `"٥"` and `"５"` so the intent is explicit and encoding-proof. | Medium | Confirmed (the risk is hypothetical today) |
| CR-3 | Low | Advisory | `README.md:53` | The row says "400 for any other `limit`". The approved design (D-1, R-12) accepts one exception: a `limit` with a malformed percent-escape (`%ZZ`, `%`, `%1`) is expected to be dropped by Tomcat and answered 200 with the default 5. If T22 confirms that, the README sentence is literally not true for that one family. | Architecture "Strict `limit` rule" table, row for `limit=%ZZ`; design review F-1 and D-1; plan T22 and T24. The behavior is reasoned and not yet checked by hand. | After T22, if the value is dropped, either leave the row (the exception is approved and obscure) or reword to "400 for any other `limit` value that reaches the application". If the user approves a one-line wording for `01-requirements.md` (T24), make the README follow it. No change before T22. | Low | Question |
| CR-4 | Low | Advisory | `todo-app/src/main/java/com/capstone/todo/service/TaskService.java:80-90` (with `todo-app/src/main/java/com/capstone/todo/model/Task.java:49-52`) | Pre-existing, reported by the implementer, out of scope: the response of `PUT /api/tasks/{id}` carries the old `updatedAt`. The same pattern exists in `setCompleted` (`PATCH /{id}/complete`). The response is built from the managed entity before the flush, and `@PreUpdate` runs only at flush and commit. A client that reads `updatedAt` from the PUT or PATCH response sees a value that differs from what `/recent` returns later. | The code at `TaskService.java:80-90` calls `TaskResponse.from(repository.save(task), today())` inside the same transaction. The implementer observed PUT returning `updatedAt` equal to `createdAt` in the T17 capture. PUT: confirmed by reading and by that observation. PATCH: reasoned from identical code, not observed. | Do not fix in this story: "Changing when or how `updatedAt` is maintained" is out of scope in `01-requirements.md`. Raise a separate story (for example `saveAndFlush`, or reading the stored value back after the flush). Advisory only. | Medium (PUT high, PATCH medium) | Confirmed (PUT), question (PATCH) |

**Does the new code or the new tests depend on the PUT behavior?** No.
- `TaskService.recent` reads rows in its own read-only transaction after earlier writes have committed, so it returns the stored `updatedAt`.
- The new tests never call PUT or PATCH. They set `updated_at` with SQL and compare `/recent` with `GET /{id}`, and both read the stored value (`RecentTasksApiTest.java:219`).
- The README example is a real `/recent` response after a PUT, and it shows the stored value.

## Could not verify (not run by the reviewer)

- Every test result in `05-implementation.md` (79 tests, the reverse-order run, two context starts only, no "table TASKS not found", the Instant binding on H2, the repeated-`limit` 400, the route precedence of `/recent` over `/{id}`, the real capture). Checked by reading: the code and test text agree with those claims, and the counts (30, 36, 79) and line counts in the diff match.
- That `nullsLast()` is honored through the derived `findAllBy(Pageable)` (the tests prove the outcome only; no discriminating test is possible on H2 without a production change).
- The Playwright suite (T21, D-4) and the manual `%ZZ`, `%`, `%1` check (T22, D-1). These are Phase 7 work.
- `limit=%ZZ` cannot be sent by the JUnit client, so it has no automated coverage by decision.

## Verdict

**Pass.** There is no blocking finding and no Medium or High finding, so no new fix task is required and T18 is not reopened. The count 79 matches the tests as written. CR-1 and CR-2 are optional test clean-ups. If CR-1 or CR-2 is done, the test count stays 79 and the README stays correct. CR-3 waits for the T22 result. CR-4 is a separate story. This verdict is a read-only review. The unverified items above, the Playwright run and the manual check are for Phase 7.
