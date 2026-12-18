# 02 Architecture: US-108

> Migrated on 2026-12-18 from the `## US-108` section of the former root `architecture.md`; the text below is unchanged. In it, `requirements.md`, `architecture.md`, `design-review.md` and `impl-plan.md` mean the files `01-requirements.md` to `04-plan.md` in this folder, and "Baseline" means `.claude/skills/sdlc/baseline/`. Acceptance criteria keep their original ids (AC-18 to AC-24), numbered after the baseline. Files under `docs/`, the CI workflow and `.github/` that this text cites were removed from the working tree on 2026-12-18 and remain in commit `ea4c2ed`; the project rules that were in `.github/copilot-instructions.md` are now in `CLAUDE.md`, and the repository has no CI workflow.

## US-108: List recently updated tasks with GET /api/tasks/recent

**Status:** Approved by the user at the Phase 2 gate on 2026-12-16 (reply "Approve" to the approval request below, which named the design, the traceability table and Q-1). **Updated after the Phase 3 design review on 2026-12-17**, with decisions D-1 to D-5 approved by the user (the recommended option for each; see "Changes after design review"). Planning and implementation have not started. **Date:** 2026-12-16 (updated 2026-12-17).

**Inputs:** the approved US-108 section of `requirements.md` (FR-9..FR-15, NFR-1..NFR-8, A-1..A-6, AC-18..AC-24 and the four Phase 1 decisions), the code in `todo-app/` (`TaskController`, `TaskService`, `TaskRepository`, `Task`, `TaskResponse`, `ApiError`, `GlobalExceptionHandler`, `TaskNotFoundException`, `ClockConfig`, `pom.xml`, both `application.properties`), `db/schema.sql`, `db/seed.sql`, `TaskServiceTest`, `TaskApiTest`, `TodoAppApplicationTests`, `tests/e2e/task-api.spec.js` and the CI workflow. Nothing was run in this phase. Statements about framework behavior come from reading the code and the library rules; each one that matters is tied to a test in "Risks" so that the later phases prove it.

**Requirements are not changed by this section.** Where the design needs a decision that the requirements do not make, it is listed under "Open questions" and not decided here.

### Changes after design review

Applied on 2026-12-17 from the Phase 3 design review (`design-review.md`, section `## US-108`, updates AU-1 to AU-6 and confirmed inaccuracies CD-1 to CD-3). The user approved D-1 to D-5, taking the recommended option each time. The design itself (components, interfaces, ordering, routing, error shape, AD-1 to AD-9) is unchanged. Only the test design, the strict-rule table, the risk text and the traceability wording changed. `requirements.md` was not edited.

| Decision | Outcome | What changed here |
|----------|---------|-------------------|
| D-1 | A `limit` the servlet container cannot decode (for example `%ZZ`) is a container-level exception: it is treated as not seen by the application (200, default 5). Verification checks the real behavior once by hand and records it. No new code and no JUnit test. | New row in the strict-rule table (AU-5). Error handling table narrowed and extended. New risk R-12. Test design row and AC-21 traceability row. Manual check described in Testability. A clarifying sentence in FR-12 and AC-21 is considered only if Verification shows the value is dropped, and would need the user's re-approval. |
| D-2 | The service keeps taking the raw `limit` text (AD-1 unchanged). | No change. |
| D-3 | New test classes (one service, one API) with exactly `@SpringBootTest` and `@SpringBootTest(webEnvironment = RANDOM_PORT)`, so they reuse the two cached contexts. No `@DirtiesContext`, `@MockitoBean`, `@TestPropertySource` or `@ActiveProfiles`. Each class clears `tasks` before and after every test. | Testability opening paragraph and "Isolation" rewritten (AU-1). Components table (Tests row), Facts row on tests, NFR-7 row, AC-23 row and R-6 updated. |
| D-4 | Verification also runs the existing 13 Playwright tests (`scripts/build.ps1`, then `scripts/test-e2e.ps1`). No new Playwright or Gherkin tests. | New "Regression run" paragraph in Testability (AU-1). Scope table, FR-14 and NFR-7 rows, AC-22 row. |
| D-5 | Test-detail corrections AU-2, AU-3, AU-4 and AU-6. | See the list below. |

What changed, by update:

- **AU-1 (D-3, D-4).** Testability and the Components table: new test classes with the two existing configurations, clear-before-and-after rule, Playwright regression run.
- **AU-2 (D-5, fixes CD-1).** SQL test seam: bind a typed `Instant` through `?`, whole seconds, assert on ids and order. The `@Sql` `INSERT` sentence now says the `INSERT` must list `title`, `completed` and `priority`.
- **AU-3 (D-5).** Extra invalid-limit cases (`%D9%A5`, `%EF%BC%95`, `5%0A`, bare `?limit`), also added to the strict-rule table. Maximum test now has 51 tasks present, with `limit=51` as 400 and `limit=50` returning exactly 50, using a bulk setup.
- **AU-4 (D-5, fixes CD-2 and CD-3).** R-2 (no `List<String>`), R-3 (the null-last test proves the outcome only), R-4 (`/stats` UI and Playwright evidence, other-methods results), R-6 (two contexts, `create-drop`). The Facts row on tests now names the two contexts.
- **AU-5 (D-1).** Strict-rule table row, as above.
- **AU-6 (D-5).** Test rules: Jackson 3 (`tools.jackson.databind`) for JSON, and the README edit is the last task, with the count taken from the final `./mvnw verify` total and a real example response.

### Design in brief

The change is additive. One new GET route reads the most recently updated tasks through one new repository query, after the service has validated `limit` strictly. An invalid `limit` raises one new exception that one new handler method turns into the existing `ApiError` shape with the exact message. Nothing that exists today is edited except by adding to it.

1. `TaskController` gets `GET /recent` and passes the raw `limit` text (or `null`) to the service.
2. `TaskService.recent(String limit)` checks `limit` against the strict digits rule, chooses the default 5 when `limit` is absent, asks the repository for the first N tasks in the order "newest `updatedAt` first, no-`updatedAt` last, higher `id` first on ties", and maps each task with the existing `TaskResponse.from(task, today)`.
3. `TaskRepository` gets one derived query that takes a `Pageable` and returns a `List`. The sort and the limit are carried by the `Pageable`, so the database sorts and cuts the result.
4. `InvalidLimitException` (new, package `exception`) carries the exact message. `GlobalExceptionHandler` gets one new handler method for it. The existing `MethodArgumentTypeMismatchException` handler is not touched, so messages for other parameters do not change.
5. Routing relies on Spring's rule that a literal path beats a path variable, the same rule that already lets `/stats` win over `/{id}`. `/{id}` is not changed.
6. No change to `Task`, `TaskResponse`, `ApiError`, `db/`, `static/` (UI), `pom.xml` or configuration.

### Scope

| In scope | Out of scope | Still uncertain |
|----------|--------------|-----------------|
| `GET /api/tasks/recent` with optional `limit` (default 5, 1 to 50), strict digits validation, ordering with null and tie rules, the exact 400, JUnit tests at service and API level, README row, example and test-count fix | Filters, sorting options and pagination on `/recent`; schema, index or entity changes (NFR-4); UI changes (NFR-5); changing when `updatedAt` is written; per-user filtering and authentication; caching; Gherkin and Playwright additions (the existing 13 Playwright tests are still run in Verification); behavior of other HTTP methods on `/api/tasks/recent` (A-5) | Repeated `limit` handling, `nullsLast` on the new query and route precedence are reasoned from the code but not run (R-2, R-3, R-4). A `limit` with a malformed percent-escape is reasoned to be dropped by the container and is checked once by hand in Verification (R-12). Whether other docs with test counts are updated (Q-1, resolved: README only) |

### Facts from the current code that the design relies on

| Fact | Where | Consequence for the design |
|------|-------|----------------------------|
| `/stats` and `/{id}` are both `GET` under `/api/tasks`. `/stats` already wins over `/{id}` at runtime (the Playwright test "Statistics summarise tasks" calls it over HTTP). | `TaskController`, `tests/e2e/task-api.spec.js` | A literal `/recent` mapping resolves the same way and `/{id}` needs no change. Today `GET /api/tasks/recent` goes to `/{id}` and returns 400 `Invalid value for parameter 'id'`. Nothing in the repository other than `requirements.md` and the story mentions `recent`, so no UI, script or test depends on that 400. |
| Sorting is a `Sort` constant in the service (`DEFAULT_SORT` with `nullsLast()`), passed to the repository. The repository has no query methods. | `TaskService`, `TaskRepository` | The recency order is another `Sort` constant in the service. The existing test `sortedByDueDateNullsLast` already exercises explicit `nullsLast()` on H2, with an ascending sort, where H2's default would put nulls first (so it can tell an honored `nullsLast()` from the default; see R-3). |
| `TaskResponse.from(task, today)` builds every response and computes `overdue` from the injected `Clock`. `updatedAt` is copied as is (may be `null`). | `TaskResponse`, `TaskService` | Reusing it gives the same fields, formats and `overdue` as `GET /{id}` (FR-9, NFR-2). A task with no `updatedAt` serializes as `"updatedAt": null`, as `/{id}` does. |
| `Task.updatedAt` is an `Instant`, set with `Instant.now()` in `@PrePersist` and `@PreUpdate`, with no setter. The column is nullable. `@PreUpdate` runs only when Hibernate finds the entity dirty. | `Task`, `db/schema.sql` | A-2 confirmed by reading: an update that changes no value leaves `updatedAt` unchanged, and `/recent` simply shows what is stored. Tests need explicit timestamps (see "Testability"). |
| `GlobalExceptionHandler` builds every error with `build(status, message, fieldErrors)`. The type mismatch handler returns `Invalid value for parameter '<name>'`. There is no catch-all handler. | `GlobalExceptionHandler` | A new exception plus one new handler method reuses `build` and the shape. Touching the mismatch handler would risk FR-14, so it is left alone. |
| `TaskServiceTest` clears the table before each test. `TaskApiTest` does not. The tests run two Spring contexts: `@SpringBootTest` (mock web environment) in `TaskServiceTest` and `TodoAppApplicationTests` shares one cached context, and `@SpringBootTest(webEnvironment = RANDOM_PORT)` in `TaskApiTest` gets a second. Both point at the same in-memory H2 database `testdb` (`DB_CLOSE_DELAY=-1`) with `ddl-auto=create-drop`, so each context drops and recreates `tasks` when it starts and drops it when it closes. Tests run sequentially (no parallel configuration). The current suite has 13 JUnit tests (7 service, 5 API, 1 context load), matching the README. | tests, `src/test/resources/application.properties`, `docs/05-testing/reports/` | A new test class that changes the context creates a third context, and closing any context drops the shared table under the others (symptom: "table TASKS not found" in a later class). Rows left behind break order and count tests. New tests must reuse the two cached contexts and clear the table (see "Testability"). The README count 13 becomes wrong when tests are added (AC-24). |
| Library versions (from the local Maven repository): Spring Boot 4.2.0, Spring MVC 7.1.0, Spring Data JPA 4.2.0, Hibernate 7.4, H2 2.5, JUnit Jupiter 6.1 (with `junit-jupiter-params`), `spring-jdbc` 7.1. | `pom.xml`, `~/.m2` | Every API used below (`Pageable`, `PageRequest`, `Sort.Order.nullsLast`, `JdbcTemplate`) is already available. No new dependency. |

### Components and responsibilities

```mermaid
flowchart LR
    Client["API caller or browser"] -->|"GET /api/tasks/recent?limit="| C["TaskController.recent - new"]
    C -->|"raw limit text or null"| S["TaskService.recent - new"]
    S -->|"bad limit"| X["InvalidLimitException - new"]
    X -.-> E["GlobalExceptionHandler - one new handler"]
    E -->|"400 ApiError, exact message"| Client
    S -->|"PageRequest of 0, n, RECENT_SORT"| R["TaskRepository.findAllBy - new"]
    R --> DB[("H2 tasks table - unchanged")]
    S -->|"TaskResponse.from - unchanged"| DTO["TaskResponse"]
    C -->|"200 JSON array"| Client
```

| Component | Change | Responsibility for this story |
|-----------|--------|-------------------------------|
| `TaskController` | New method `recent(@RequestParam(required = false) String limit)` mapped `@GetMapping("/recent")`, placed after `/stats` and before `/{id}` (position is for readability, matching does not depend on it). Returns `List<TaskResponse>`. | HTTP binding only: pass the raw `limit` text through. No parsing, no ordering. |
| `TaskService` | New public method `recent(String limit)` with `@Transactional(readOnly = true)`. New constants: default 5, maximum 50, `RECENT_SORT`. New private parse helper. | Own the business rules: strict `limit` validation, default, ordering, bounded read, mapping to `TaskResponse` with one `today()` per request. |
| `TaskRepository` | New method `List<Task> findAllBy(Pageable pageable)` (derived, no `@Query`). | Read the first page of tasks in the order carried by the `Pageable`. Returns a `List`, so Spring Data runs no count query. |
| `InvalidLimitException` (new) | New unchecked exception in `exception`, with a no-argument constructor that sets the message `limit must be a whole number from 1 to 50.` | The one place that holds the exact message text (A-6). |
| `GlobalExceptionHandler` | One new `@ExceptionHandler(InvalidLimitException.class)` method: `build(BAD_REQUEST, ex.getMessage(), List.of())`. | Produce `{status: 400, error: "Bad Request", message, fieldErrors: []}`. |
| `TaskResponse`, `ApiError`, `Task`, `Priority`, `ClockConfig` | None. | Reused as they are. |
| `README.md` | New API row, example response, test count corrected. | FR-15, AC-24. |
| Tests | Two new test classes, one service-level and one API-level, that use exactly `@SpringBootTest` and `@SpringBootTest(webEnvironment = RANDOM_PORT)` and clear `tasks` before and after every test. Existing test classes and methods are not edited. | AC-23. |

Production files changed: `TaskController`, `TaskService`, `TaskRepository`, `GlobalExceptionHandler`, plus the new `InvalidLimitException`. Not touched: `Task`, `TaskResponse`, `TaskRequest`, `TaskStats`, `ApiError`, `ClockConfig`, `static/*`, `db/*`, `pom.xml`, `application.properties`.

### Interfaces

**HTTP contract**

| Item | Contract |
|------|----------|
| Request | `GET /api/tasks/recent` with optional `limit`. Other query parameters are ignored (A-4). Only `GET` is defined (A-5). |
| 200 | `application/json` array of items with the exact fields and formats of `GET /api/tasks/{id}`: `id, title, description, completed, priority, dueDate, overdue, createdAt, updatedAt`. At most 5 items by default, at most `limit` otherwise, never more than 50. `[]` when no task exists. Read only. |
| 400 | `{"status":400,"error":"Bad Request","message":"limit must be a whole number from 1 to 50.","fieldErrors":[]}` for every `limit` that breaks the strict digits rule. |

Illustrative 200 body (field names and formats as `GET /api/tasks/{id}`; the README example in AC-24 must come from a real response):

```json
[
  {"id": 7, "title": "Write status report", "description": "Weekly report for the team", "completed": false,
   "priority": "HIGH", "dueDate": "2026-12-19", "overdue": false,
   "createdAt": "2026-12-16T09:00:00.123456Z", "updatedAt": "2026-12-16T11:30:00.654321Z"}
]
```

**Internal interfaces**

| Interface | Signature (design level) | Notes |
|-----------|--------------------------|-------|
| Controller to service | `List<TaskResponse> recent(String limit)`; `limit` is `null` when the parameter is absent | The raw text crosses the layer on purpose: the rule belongs to the service so it is testable at both test levels. `list(..., String q)` already passes a raw string the same way. |
| Service to repository | `List<Task> findAllBy(Pageable pageable)` called with `PageRequest.of(0, n, RECENT_SORT)` | `n` is always 1 to 50 when the call is made, so `PageRequest` never rejects the size. |
| Ordering | `RECENT_SORT = updatedAt DESC NULLS LAST, id DESC` | Effective SQL: `ORDER BY updated_at DESC NULLS LAST, id DESC LIMIT n`. |
| Error | `InvalidLimitException` handled by `GlobalExceptionHandler` | Thrown before any query is issued. |

### Data flow

```mermaid
sequenceDiagram
    participant Client
    participant C as TaskController
    participant S as TaskService
    participant R as TaskRepository
    participant H as GlobalExceptionHandler
    Client->>C: GET /api/tasks/recent?limit=...
    C->>S: recent(raw limit or null)
    S->>S: validate limit (null means 5)
    alt limit is invalid
        S-->>H: InvalidLimitException
        H-->>Client: 400 ApiError, exact message, empty fieldErrors
    else limit is valid
        S->>R: findAllBy(PageRequest 0, n, updatedAt desc nulls last, id desc)
        R-->>S: at most n tasks, newest first
        S->>S: map each task with TaskResponse.from(task, today)
        S-->>C: List of TaskResponse
        C-->>Client: 200 JSON array, possibly empty
    end
```

**Strict `limit` rule (the service's private helper).** Decision 1 of the Phase 1 gate in steps:

1. `null` (parameter absent) means the default, 5.
2. Otherwise the text must be non-empty and every character must be an ASCII digit `0` to `9`. Anything else is invalid. This rejects `""`, `-1`, `+5`, `5.0`, `abc`, text with spaces and non-ASCII digits.
3. Drop leading zeros. If nothing is left (the value is 0) the text is invalid. If more than 2 digits are left it is invalid. This also rejects numbers too large for 32 bits without raising a number-format error.
4. Convert the remaining 1 or 2 digits. A value above 50 is invalid. Otherwise it is `n`.

The helper must not call `Integer.parseInt` on the raw text: that method accepts `+5`, `-1` and non-ASCII digits, and throws on overflow. If a regular expression is used for step 2 it must be a full match of `[0-9]+`, not a search.

| Request | Result | Why |
|---------|--------|-----|
| no `limit` | 200, up to 5 | default |
| `limit=1`, `limit=50` | 200, up to 1 or 50 | inside the range |
| `limit=05`, `limit=0050` | 200, up to 5 or 50 | leading zeros allowed |
| `limit=0`, `limit=00` | 400 | value 0 |
| `limit=51`, `limit=100` | 400 | above 50 |
| `limit=abc`, `limit=2.5`, `limit=5.0`, `limit=-1`, `limit=%2B5`, `limit=%205`, `limit=5%20`, `limit=0x5` | 400 | not only digits |
| `limit=%D9%A5` (Arabic-Indic five), `limit=%EF%BC%95` (full-width 5) | 400 | non-ASCII digits are not accepted (R-1) |
| `limit=5%0A` (trailing newline) | 400 | a full match is required, so `5\n` fails (R-1) |
| `limit=` and bare `limit` (no `=`) | 400 | both arrive as an empty value, which is not "no limit" |
| `limit=99999999999` | 400 | more than 2 digits after leading zeros |
| `limit=1&limit=2` | 400 | repeated value (see R-2) |
| `limit=3&completed=true`, `Limit=3` | 200; 3 items for the first, up to 5 for the second | other parameters and a differently cased name are ignored (A-4) |
| `limit=%ZZ`, `limit=%`, `limit=%1` (malformed percent-escape) | Expected: 200, up to 5 (the container drops the parameter, so it is treated as no `limit`). Reasoned, not run. | The servlet container (Tomcat) cannot decode the value and is expected to drop that one parameter before the application sees it (D-1, R-12), so the rule above never receives it. This is a container-level exception to FR-12's "every other value returns 400". Not tested in JUnit, because the test client builds a `java.net.URI`, which rejects a malformed escape, so it cannot send this request. Checked once by hand in Verification and the result is recorded. |

### Ordering design

- The database does the ordering and the cut, so the result is exactly the first N rows of the FR-10 order and no more than N rows are read.
- `id` is a unique primary key, so `updatedAt DESC NULLS LAST, id DESC` is a total order. Two calls with no change in between return the same body (NFR-1), and ties are always broken the same way (higher `id` first).
- Null placement is stated in the `Sort` (`nullsLast()`), not left to the database default. This matches `DEFAULT_SORT` and is meant to keep the rule independent of H2 or any later database (untested beyond H2, and a database change is out of scope, NFR-4). On H2 a descending sort already puts nulls last, so the null-last test proves the outcome only (R-3).
- "Equal `updatedAt`" is compared by the database on the stored value (A-3). The column is `TIMESTAMP WITH TIME ZONE`, so the order follows the instant. The service never compares timestamps in Java.
- Tasks without `updatedAt` come after all tasks that have one, higher `id` first among themselves, even when their `id` is higher than every dated task (Phase 1 decision 2).
- Completed tasks are included because the query has no filter (FR-9).

### Routing

`@GetMapping("/recent")` is a literal path. Spring MVC prefers the more specific of two matching patterns, and a pattern with no path variable is more specific than `/api/tasks/{id}`. The mapping order in the class does not matter. The `/{id}` mapping is not changed (not even by a regular expression on `id`, see "Alternatives"), so every numeric id, every non-numeric id other than `recent` and every other method keeps today's behavior. By reading the mappings, `PUT` and `DELETE` on `/api/tasks/recent` still match `/{id}` and give today's 400 (see R-4 for why), and `POST` and `PATCH` on that path give Spring's default 405; this story does not change that (A-5).

### Technology choices and trade-offs

| ID | Choice | Reason (requirement) | What it costs |
|----|--------|----------------------|---------------|
| AD-1 | `limit` is bound as a `String` in the controller and parsed by the service | Only the raw text can enforce the strict digits rule, including empty and repeated values (FR-12). The service can then be tested directly (AC-23). | The service signature takes a text value, a small layering compromise. `list(..., String q)` already does the same. Hand-written parsing (R-1). |
| AD-2 | New `InvalidLimitException` plus one new handler method | Exact message and shape with no change to the type mismatch handler (FR-12, FR-14). One definition of the message (A-6). | One more small class and handler. Specific to `limit` on purpose, a general "bad parameter" exception is not needed yet. |
| AD-3 | Derived repository query `findAllBy(Pageable)` returning `List`, with a `PageRequest` that carries the sort and the limit | Reads at most N rows and runs no count query. Same sort-in-service pattern as `DEFAULT_SORT`. No `@Query` text to maintain. No new dependency (NFR-3, NFR-6). | The repository gets its first method. With no index on `updated_at` the database sorts the whole table (R-5). |
| AD-4 | Explicit `RECENT_SORT = desc(updatedAt).nullsLast(), desc(id)` | The no-`updatedAt` rule and the tie-break are stated, not inherited from a database default (FR-10). | None beyond one constant. |
| AD-5 | Reuse `TaskResponse.from(task, today)` | Identical fields, formats and `overdue` (FR-9, NFR-2). | None. |
| AD-6 | `@Transactional(readOnly = true)` on `recent` | The call never writes, so it cannot change `updatedAt` (NFR-1). Same as `list`, `get` and `stats`. | None. |
| AD-7 | Literal route, `/{id}` untouched | No regression on `/stats` and numeric ids (FR-14). | Relies on Spring's specificity rule, guarded by tests (R-4). |
| AD-8 | JUnit tests, with direct SQL to set `updated_at` | Only way to create equal and null `updatedAt` without changing production code (see "Testability"). | Tests know the table and column names `tasks` and `updated_at`. |
| AD-9 | No new dependency, no schema, no UI change | NFR-4, NFR-5, NFR-6. | No index for the new query (R-5). |

### Alternatives considered

| Area | Alternative | Why it was not chosen |
|------|-------------|-----------------------|
| `limit` binding | `Integer limit` with the existing type mismatch handler | From reading Spring's conversion rules (not run): an empty `limit=` becomes `null` and silently means the default (Phase 1 decision 1 forbids it); a repeated `limit` uses the first value; number conversion trims spaces and accepts `+5` and hexadecimal text. The generic handler also writes `Invalid value for parameter 'limit'`, so the exact message would need a special case by parameter name inside a generic handler. |
| `limit` binding | Bean Validation on the parameter (`@Min`/`@Max`, or `@Pattern` with a range regex) | Needs a handler for the method-validation exception, which then also applies to every future parameter constraint. A range regex is hard to read. The rule could not be tested at service level. |
| Validation location | Controller parses and throws; service takes `int` | Cleaner layering and a close call. The rule would not be reachable from service tests, and the service would still need a guard because `PageRequest` rejects a size below 1. If design review prefers it, only the helper moves. |
| Error response | Build the 400 with `ResponseEntity` or `ResponseStatusException` in the controller | Creates a second place that builds `ApiError`, away from `GlobalExceptionHandler`. |
| Repository | Inherited `findAll(Pageable)` returning `Page` | Needs no repository change, but runs an extra count query whenever the page is full. Acceptable fallback if `findAllBy(Pageable)` misbehaves (R-3). |
| Repository | Spring Data `Limit` with `Sort` (`findAllBy(Sort, Limit)`) | Equivalent. `Pageable` was chosen as the longer-established form. Either passes the same tests, so no decision is needed. |
| Repository | Name-derived `findAllByOrderByUpdatedAtDescIdDesc(Pageable)` | No null placement in the method name, so the no-`updatedAt` rule would depend on the database default. |
| Repository | `@Query` with `order by t.updatedAt desc nulls last, t.id desc` | Explicit and valid, but puts the sort in the repository, which `DEFAULT_SORT` does not do. Fallback if `nullsLast()` is not honored on the new query (R-3). |
| Reading | `findAll()` then sort and cut in memory (as `stats()` does) | Reads the whole table for at most 50 rows. |
| Routing | Restrict `/{id}` to digits with a regular expression | Changes the status for non-numeric ids from 400 to 404, which breaks FR-14. |
| Testing | Make `Task` use the injected `Clock` or add an `updatedAt` setter | A production change to how `updatedAt` is written, which is out of scope (requirements "Out of scope"). |
| Storage | Add an index on `updated_at` | A database change (NFR-4, D-6). |

### Error handling

| Situation | Detected in | Result |
|-----------|-------------|--------|
| Invalid `limit` (any form in the table above that reaches the application, which is every form except the malformed percent-escape) | `TaskService.recent`, before any query | 400 `ApiError` with `message` exactly `limit must be a whole number from 1 to 50.` and `fieldErrors: []`, built by the new handler. |
| `limit` with a malformed percent-escape (`%ZZ`) | The servlet container, before the application | Expected to be dropped and treated as no `limit`: 200, up to 5 items (D-1). No application code handles it. Checked once by hand in Verification (R-12). |
| No tasks | Not an error | 200 `[]` |
| Other parameter errors, for example `GET /api/tasks?priority=NOPE` or `GET /api/tasks/abc` | Existing type mismatch handler, unchanged | 400 `Invalid value for parameter 'priority'` and `Invalid value for parameter 'id'` as today |
| Unknown numeric id on `/{id}` | Existing `TaskNotFoundException` handler, unchanged | 404 in the `ApiError` shape |
| Unexpected failure, for example the database is unreachable | No catch-all handler exists today | Spring Boot's default 500 body, not in the `ApiError` shape. Unchanged baseline behavior, not addressed here. |

### Security and privacy boundaries

- There is no authentication and no per-user data (Baseline B1, A-1). `/recent` returns data that `GET /api/tasks` and `GET /api/tasks/{id}` already return to anyone who can reach the port. It adds no field and returns a bounded subset (at most 50 tasks), so it widens nothing.
- The only user-controlled input is `limit`. It is never put into query text (Spring Data binds the page size), never echoed in the response (the message is a constant) and never used to choose a sort field. The sort is a constant.
- The strict parse avoids number-format exceptions, so no input can turn into a 500.
- The call is a read-only `GET`, so it adds no state-changing or cross-site request surface. No new port, dependency, configuration or actuator endpoint.
- The UI is not changed, so the rule about escaping task text in `static/` is not affected.

### Operational assumptions

- One JVM on Java 17, Spring Boot on port 8080, H2 file database in `todo-app/data/`, as in the baseline. The tests use the in-memory H2 database.
- The query sorts the table without an index. That is fine at demo scale and is the same kind of accepted limit as B3 (statistics in memory). If the task count grows, an index on `updated_at` needs its own story (R-5).
- No caching, no new logging, no new metrics. Each call is one read-only statement, so it sees a consistent snapshot.
- The old design documents in `docs/03-design/` are not updated by this story (Q-1).

### Testability

Tests are JUnit at service level and API level (Phase 1 decision 3). No Gherkin or Playwright additions. The new tests go into two new test classes, one service-level and one API-level, configured as described under "Isolation" so that they reuse the two cached application contexts. Existing test classes and methods are not edited (NFR-7). Class and test names are a planning decision.

**Producing equal and null `updatedAt`.** `Task` sets `updatedAt` itself with `Instant.now()` and has no setter, so neither case can be made through the API or the entity. The design uses native SQL in the test, the way `db/seed.sql` writes timestamps:

1. Create the tasks through `TaskService.create` or `POST /api/tasks`.
2. Run `UPDATE tasks SET updated_at = ? WHERE id = ?` through the Spring-managed `JdbcTemplate`. The `spring-boot-starter-data-jpa` already brings `spring-jdbc` (through `spring-boot-starter-jdbc`), so there is no new dependency (the fallback is `EntityManager.createNativeQuery` inside a transaction). Native SQL does not run `@PreUpdate`, so the stored value is the written value. The table name `tasks` and the column name `updated_at` match `Task` and `db/schema.sql`.
3. Equal timestamps: write the same value to two or more ids. Null: write `NULL`. Ordering: write fixed, well-separated instants, never `Instant.now()` and never `Thread.sleep`, so the result never depends on clock resolution.

**Binding the timestamp.** Bind a typed `java.time.Instant` (or an `OffsetDateTime` in UTC) through the `?` placeholder. Never use a string literal or `java.sql.Timestamp`: both are read in the JVM time zone, so a timestamp assertion would then differ between machines. Use whole-second values. Assert on ids and order, not on timestamp text. (Reasoned: H2 2.x accepts `Instant` in `setObject`, and `JdbcTemplate` passes an unknown type straight to `setObject`. The first seam test proves it.)

Other ways, and why not: reflection on the entity (the lifecycle callbacks overwrite the value on save), waiting between creates (cannot make equal or null values and can be flaky), a `Clock` or setter in `Task` (production change, out of scope). Inline `@Sql` statements that `INSERT` rows with explicit timestamps also work, but such an `INSERT` must list `title`, `completed` and `priority`: the test schema is generated by Hibernate from `Task`, where `completed` is a primitive `boolean` and `priority` is `nullable = false`, so both are `NOT NULL` with no `DEFAULT` (unlike `db/schema.sql`, which has defaults). The primary design (create through the service or API, then `UPDATE`) is not affected, so it is the one to use.

**Isolation.** The suite runs two Spring contexts on one shared `create-drop` H2 database (see the Facts table). To avoid a third context and a dropped table:

- The two new classes use exactly `@SpringBootTest` (service level) and `@SpringBootTest(webEnvironment = RANDOM_PORT)` (API level), the same two configurations as the existing classes, so they reuse the two cached contexts.
- No `@DirtiesContext`, `@MockitoBean`, `@TestPropertySource` or `@ActiveProfiles`, and no other attribute on `@SpringBootTest`, because each of these creates a new context, and closing any context drops the shared `tasks` table under the others.
- Each new class clears `tasks` before and after every test (for example with a `@BeforeEach` and an `@AfterEach` in the new class), so that its rows never reach the other classes and an earlier class's rows never reach it. This matters because `TaskApiTest` never clears, and the maximum test below would otherwise leave 51 rows behind.
- The existing classes are not changed to add this, so the existing tests run as before.

**Regression run (existing Playwright tests).** The project rule in `.github/copilot-instructions.md` is to run the Playwright suite after an API change, and this story changes API behavior (`GET /api/tasks/recent` goes from 400 to 200). Verification therefore also runs the existing 13 Playwright tests (`scripts/build.ps1`, then `scripts/test-e2e.ps1`) and reports the real result. No Playwright or Gherkin tests are added (Phase 1 decision 3 stands). This is the runtime proof of FR-14: the existing "Statistics summarise tasks" test and the UI's `refresh()` both call `/api/tasks/stats` over HTTP.

**One manual check in Verification (D-1).** Once, run the application and send `GET /api/tasks/recent?limit=%ZZ` with a client that does not validate or re-encode the URL (for example `curl.exe`). Record the status and body. See R-12.

**Test design (maps to AC-23)**

| Case | Level | Notes |
|------|-------|-------|
| Order newest first | Service, API | Fixed distinct timestamps written in a different order from the ids, so the ids in the result differ from the id order. |
| Tie-break | Service, API | Three tasks with one identical timestamp: ids come out descending. |
| No `updatedAt` last | Service, API | Mix of dated and null rows, including a null row with a higher id than every dated row. Nulls come last, higher id first among them. |
| Completed included | Service, API | One completed task appears in the result. |
| Default limit | Service, API | 6 or more tasks: exactly the first 5 of the order. |
| Custom limit | Service, API | `limit=1`, `limit=3`; `limit=05` equals `limit=5`. |
| Maximum | Service, API | With exactly 51 tasks present (created with a bulk setup, then cleaned up by the class's clear rule), `limit=51` is 400 and `limit=50` returns exactly the first 50 of the order. Together they prove the validation and the cap (NFR-3). Fewer tasks than the limit returns all of them. |
| Each invalid limit | Service, API | `0`, `51`, `abc`, `2.5` (the required four), each checking status 400, `error` `Bad Request`, exact message and empty `fieldErrors`. Extra cases: the forms listed in AC-21 (empty, `-1`, `%2B5`, `5.0`, spaces, `99999999999`, repeated `limit`), plus `0x5`, which this design adds because Spring's own number conversion would accept it, plus `%D9%A5` (Arabic-Indic five), `%EF%BC%95` (full-width 5), `5%0A` (trailing newline) and a bare `?limit` (no `=`). At service level the check is the exception and its message, and the percent-encoded forms are passed already decoded (for example the Arabic-Indic five and the text `"5\n"`). |
| Malformed percent-escape | Not tested in JUnit | `limit=%ZZ` cannot be sent by the test client (`java.net.URI` rejects it) and is expected to be dropped by the container. Checked once by hand in Verification (D-1, R-12). |
| Empty table | Service, API | 200 and body exactly `[]`. |
| `/stats` still resolves | API | 200 with the statistics fields. |
| `/{id}` still resolves | API | 200 for an existing id, 404 for an unknown numeric id. |
| Other parameter messages unchanged | API | `GET /api/tasks?priority=NOPE` is 400 with `Invalid value for parameter 'priority'`; `GET /api/tasks/abc` is 400 with `Invalid value for parameter 'id'`. |
| Read only | Service | Two calls with no change return equal lists, and the stored `updatedAt` values are the same before and after. |
| Fields | API | An item has the nine fields, and `overdue` follows FR-3. |

Test rules: assert the exact message with the literal text copied from the story, not with the production constant, so a typo in the constant is caught. A raw `+` in a query string means a space, so `+5` is sent as `%2B5` and spaces are URL-encoded. An empty `limit=`, a missing `limit` and a repeated `limit` are three different requests. JSON can be read with the existing regular-expression style or with the JSON mapper that Spring Boot already provides, with no new dependency. Spring Boot 4 provides Jackson 3, so parse JSON with `tools.jackson.databind`, not `com.fasterxml.jackson.databind` (Jackson 2 databind is not expected on the test classpath, so that import would fail to compile). The new tests change the JUnit count, so the README edit is the last implementation task: the JUnit count is taken from the final `./mvnw verify` total (surefire counts each parameterized invocation as a test) and the example response is copied from a real response, so the application or an API test must run before the README is written (AC-24).

### Requirement to component mapping

| Requirement | Handled by |
|-------------|------------|
| FR-9 endpoint, fields, completed included | `TaskController.recent`, `TaskService.recent`, `TaskResponse.from` (unchanged), no filter in the query |
| FR-10 ordering and null rule | `RECENT_SORT` in `TaskService`, applied by the database through `TaskRepository.findAllBy(Pageable)` |
| FR-11 limit and default | `TaskService` strict parse, constants 5 and 50, `PageRequest.of(0, n, ...)` |
| FR-12 invalid limit and the exact 400 | `TaskService` parse helper, `InvalidLimitException`, new method in `GlobalExceptionHandler`. A malformed percent-escape never reaches these: it is a container-level exception (D-1, R-12). |
| FR-13 empty result | Empty `List` from the repository, serialized as `[]` |
| FR-14 no regression | Additive change, literal route, `/{id}` and the type mismatch handler untouched, regression tests, and the existing 13 Playwright tests run in Verification (D-4) |
| FR-15 README | `README.md` API table row and example, edited last (AU-6) |
| NFR-1 read only | `@Transactional(readOnly = true)`, no write call, total order |
| NFR-2 consistency | `TaskResponse` and `ApiError` reused |
| NFR-3 bounded response | Maximum 50 enforced before the query, default 5 |
| NFR-4 no storage change, NFR-5 no UI change | No change to `Task`, `db/`, `static/`, configuration |
| NFR-6 platform | Existing stack and layering, no new dependency |
| NFR-7 tests | JUnit tests in two new classes that reuse the two cached contexts, existing test classes and methods unchanged, `./mvnw verify`, then the existing Playwright run |
| NFR-8 performance | No target set; see R-5 |

### Acceptance criteria to design (traceability)

| AC | Story label | Path through the design | Proven by | Gap |
|----|-------------|-------------------------|-----------|-----|
| AC-18 | US-108 AC-01 | `GET /recent` in `TaskController` calls `TaskService.recent`. The repository returns tasks in `RECENT_SORT` order: `updatedAt` descending, no-`updatedAt` last, `id` descending. Each task is mapped by `TaskResponse.from`. The query has no filter, so completed tasks are included. | Order, tie-break, null-last, completed-included and fields tests (service and API) using explicit SQL timestamps | None. Needs the SQL test seam (R-6). |
| AC-19 | US-108 AC-02 | An empty table gives an empty `List`, which serializes as `[]` with status 200. No special code. | Empty-table test (service and API) after clearing the table | None |
| AC-20 | US-108 AC-03 | `limit` absent means 5. A valid `limit` means n. `PageRequest.of(0, n, RECENT_SORT)` returns the first n tasks, and fewer if fewer exist. Leading zeros are accepted by the parse helper. The maximum of 50 is checked before the query. | Default, custom (`1`, `3`, `50`, `05` equals `5`) and the maximum test: with 51 tasks present, `limit=50` returns exactly 50 and `limit=51` is 400 | None |
| AC-21 | US-108 AC-04 | The parse helper rejects every value outside the strict rule and throws `InvalidLimitException`. The new handler returns status 400, `Bad Request`, the exact message and `fieldErrors: []`. A malformed percent-escape is dropped by the container before the helper sees it (D-1). | Tests for `0`, `51`, `abc`, `2.5` (required) and the extra forms (including `%D9%A5`, `%EF%BC%95`, `5%0A` and bare `?limit`), at service and API level. The malformed percent-escape is checked once by hand in Verification. | R-2 for the repeated `limit` case until its test passes. R-12 for the malformed percent-escape: not a JUnit case, and a clarifying sentence in FR-12 and AC-21 is considered only if the hand check shows the value is dropped (would need the user's re-approval). |
| AC-22 | US-108 AC-05 | Only additions: new route, new methods, new exception and handler. `/{id}`, `/stats`, the type mismatch handler and all other methods are untouched. A literal route outranks `/{id}`. | Existing JUnit suite unchanged and green. New API tests for `/stats`, `/{id}` (existing and unknown), `priority=NOPE` message and `/api/tasks/abc` message. Verification also runs the existing 13 Playwright tests (`scripts/build.ps1`, then `scripts/test-e2e.ps1`), including "Statistics summarise tasks", with no additions (D-4). | None. Route precedence is proved by tests (R-4). |
| AC-23 | US-108 AC-06 | JUnit tests at service and API level, in two new classes that reuse the two cached contexts and clear `tasks` before and after every test, run by `./mvnw verify`, using the test design above. No production hook is needed. | The "Test design" table has one row for each case that AC-23 lists, plus completed included | None |
| AC-24 | US-108 AC-07 | `README.md` API table gets a `GET /api/tasks/recent?limit=` row (ordering, default 5, range 1 to 50, 400 on a bad value) next to the `/stats` row. An example response is copied from a real response. The "13 JUnit tests" count is replaced by the total from the final `./mvnw verify` after this story's tests exist. "13 Playwright tests" stays, because no Playwright tests are added. The README edit is the last implementation task (AU-6). | Compare the row and example with a real call, and the counts with the test run | The new JUnit count is known only when the tests are written, so the README is edited last (R-7) |

All seven criteria (AC-18 to AC-24) have a path. No criterion is left without a component.

### Risks

| ID | Risk | Impact | Guard or mitigation | Needs a user decision |
|----|------|--------|---------------------|-----------------------|
| R-1 | The strict parse is hand-written. Common mistakes: using `Integer.parseInt` (accepts `+5` and non-ASCII digits, throws on overflow), or a regular expression used with a search instead of a full match. | Wrong accept or reject, or a 500 | The rule is written as steps above. Tests include the extra forms (empty and bare `?limit`, `-1`, `%2B5`, `5.0`, spaces, `99999999999`, `0x5`, `%D9%A5`, `%EF%BC%95`, `5%0A`) and `05`. | No |
| R-2 | A repeated `limit` must give 400. With a `String` parameter, Spring is expected to join repeated values into one text with a comma (`1,2`), which fails the digits check. A single `limit=1,2` also contains a comma and fails the same way. This is from reading the conversion rules and has not been run. | AC-21 extra case could return 200 | A named test for `limit=1&limit=2`. If it fails, read `HttpServletRequest.getParameterValues("limit")` in the controller and reject more than one value. Only the controller signature changes. Do not bind `limit` as `List<String>`: `limit=` would then bind to an empty list and look like an absent `limit`, which would break the empty-value rule. | No |
| R-3 | `nullsLast()` is used today only through `findAll(Specification, Sort)`. The new derived query with a `Pageable` is expected to honor it (a derived `findAllBy(Pageable)` converts its `Sort` the same way), but this is not run. | Tasks with null `updatedAt` could come first | The null-last test with a row that has a higher id than every dated row proves the outcome only. It cannot tell whether `nullsLast()` is honored, because H2's default already puts nulls last on a descending sort. What shows that `nullsLast()` is honored is the existing ascending test `sortedByDueDateNullsLast` (H2's default would put nulls first there), which passes through Spring Data JPA 4.2 and Hibernate 7.4 on the Specification path. No fallback is expected to be needed. If a test fails: the `@Query` with `nulls last`, or the inherited `findAll(Pageable)`. | No |
| R-4 | Route precedence of `/recent` over `/{id}` is reasoned from Spring's specificity rule and from the existing `/stats` behavior, not run. | `/recent` could still return `Invalid value for parameter 'id'` | API test that `/recent` returns 200 (not 400), plus `/stats` and `/{id}` tests. Evidence that the rule works here: `/stats` already beats `/{id}` on every page load (the UI's `refresh()` in `static/app.js` calls `/api/tasks/stats`) and in the existing Playwright test "Statistics summarise tasks" (`tests/e2e/task-api.spec.js`). Other methods (reasoned from `TaskController`, unchanged by this story): `PUT` and `DELETE` on `/api/tasks/recent` match `/{id}` and fail on the `Long id` conversion, which is the first argument, so they give today's 400 `Invalid value for parameter 'id'` before the body is read, and nothing is deleted. `POST` and `PATCH` have no match for that path and give 405. `HEAD` follows the new `GET`. `PATCH /api/tasks/recent/complete` still gives 400 as today. | No |
| R-5 | No index on `updated_at`, so each call sorts the table. A database change is out of scope (NFR-4). | Slower calls at large task counts | Accepted for the demo, in line with B3. Record as a follow-up story if the task count grows. | Later, only if needed |
| R-6 | Test fragility: two Spring contexts (mock web environment and `RANDOM_PORT`) share one in-memory database and each runs `create-drop` on it. A new test class that changes the context creates a third context, and closing any context drops the shared `tasks` table under the others. Rows left behind break order and count tests. `Instant.now()` can give equal values, and the test seam writes SQL against `tasks` and `updated_at`. | Flaky or order-dependent tests, or "table TASKS not found" in a later class, which would show up at verification and not during development | The new test classes use exactly `@SpringBootTest` and `@SpringBootTest(webEnvironment = RANDOM_PORT)`, with no `@DirtiesContext`, `@MockitoBean`, `@TestPropertySource` or `@ActiveProfiles`, and clear `tasks` before and after every test (see "Isolation"). Fixed timestamps bound as `Instant`, no sleeps. If the entity naming changed, the SQL fails loudly. | No |
| R-7 | The README JUnit count must match the final suite, and surefire counts each parameterized invocation as a test. Other documents also state 13, for example `docs/05-testing/test-plan-and-results.md` (13 JUnit, 13 Playwright), and decision 4 limits the update to `README.md`. | A stale count in a document nobody updates | AC-24 compares the README with the surefire result. See Q-1 for the other documents. | Yes, see Q-1 |
| R-8 | `GET /api/tasks/recent` changes from 400 to 200. This is intended and described in the requirements. A search of the repository found no UI, script or test that uses the old 400. | Low | Called out here so design review can confirm. | No |
| R-9 | A-2: an update that changes no value does not change `updatedAt`, so such a "touch" does not move the task up in `/recent`. | Surprise for a user who saves a task unchanged | Accepted in A-2. Tests that need a task to become newest must change a field value or write an explicit timestamp. | No |
| R-10 | The service takes the raw `limit` text, a small layering compromise (AD-1). | Design preference | Alternative in the table above; only the helper would move. Reviewed in Phase 3 and kept (D-2): the service-level wording of AC-23 stays literally true. | No (decided, D-2) |
| R-11 | Behavior of other methods on `/api/tasks/recent` (A-5) is unspecified and follows from routing: `PUT` and `DELETE` give the old 400, `POST` and `PATCH` give 405. | Low | Unchanged by this story. No test is required. Detail and reasoning in R-4. | No |
| R-12 | A `limit` with a malformed percent-escape (`%ZZ`, `%`, `%1`) cannot be URL-decoded. The embedded Tomcat is expected to log that the character decoding failed and drop that one parameter, so `limit` looks absent and the response is 200 with the default 5, not the 400 that FR-12 and AC-21 promise for every other value. Reasoned, not run (Tomcat sources are not available locally). | The approved wording is not literally met for this one family. Only a hand-built, malformed URL triggers it, and the result is a harmless default list, not an error or an exposure. | Accepted as a container-level exception (D-1). No new code and no JUnit test: the test client builds a `java.net.URI`, which rejects a malformed escape, so it cannot send the request. Verification checks the real behavior once by hand and records it. If the container actually returns 400, nothing changes. If it drops the value, a one-line clarification in FR-12 and AC-21 is considered then, and `requirements.md` is edited only with the user's re-approval. | Only if the hand check shows the value is dropped |

### Open questions

**Q-1 (resolved at the Phase 2 gate: the user approved the section including the stated default, so no other documents are updated in this story).** The question was: should this story also update documents other than `README.md` that state test counts or list service methods: `docs/05-testing/test-plan-and-results.md` (says 13 JUnit and 13 Playwright passed) and `docs/03-design/low-level-design.md` (lists the `TaskService` methods)? Phase 1 decision 4 limits the count update to `README.md`. The default in this design is no: the results file records one past test run and the Verification phase can refresh it, and no acceptance criterion needs the design documents. The AC-24 count check is done against `README.md` only.

No other question needs the user. Design review (Phase 3, 2026-12-17) looked at R-1 to R-4, R-10 and the choice of `Pageable` over `Limit` (equivalent, no decision needed). Its decisions D-1 to D-5 were approved by the user and are applied above (see "Changes after design review"). The one item still open for Verification is the hand check of a malformed percent-escape (R-12).

### Approval request

Approval was requested for this US-108 architecture section (the design above, the traceability table and Q-1). The user approved it on 2026-12-16. Design review (Phase 3) may now start.

**Phase 3 update (2026-12-17).** Design review ran and the user approved decisions D-1 to D-5, taking the recommended option for each. The updates listed under "Changes after design review" were applied to this section. They do not change the Phase 2 approval above. Planning (Phase 4) and implementation have not started.
