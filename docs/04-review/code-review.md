# Code Review: `feature/task-enhancements` vs `main`

Reviewer: AI review (to be approved by a human, then posted as PR comments).

| # | Severity | File | Finding | Suggested action |
|---|----------|------|---------|------------------|
| 1 | Medium | `TaskController.update` / `TaskService.apply` | PUT replaces the task, so omitting `completed` resets it to `false`. Clients that only edit the title will silently reopen a done task. | Document PUT as full replace (done in README) or switch to PATCH semantics for partial edits. |
| 2 | Medium | `TaskService.stats` | Loads every task to count. Fine at demo scale, O(n) memory at larger scale. | Replace with count queries when data grows. |
| 3 | Low | `app.js` submit handler | Edit flow does an extra GET to read `completed`, which can race with another client. | Send `completed` from the already loaded task. |
| 4 | Low | `pom.xml` | `spring-boot-h2console` is on the classpath but unused. | Remove, or enable explicitly in a dev profile only. |
| 5 | Low | `GlobalExceptionHandler` | No catch-all handler; unexpected errors use the framework default 500 body, not `ApiError`. | Add an `Exception` handler that logs and returns a generic message. |
| 6 | Info | `application.properties` | `ddl-auto=update` is not safe for production. | Adopt Flyway, using `db/schema.sql` as the baseline. |
| 7 | Info | Security | No authentication or authorization. UI renders data with `textContent` (no HTML injection); search input is escaped for `LIKE` wildcards and parameterised by JPA (no SQL injection). | Add auth before any shared deployment. |

## Verified positives

- Input validated at the boundary; invalid enum values return 400 rather than 500.
- Overdue logic depends on an injected `Clock`.
- Tests cover validation, filters, wildcard escaping, sorting, stats, and the end-to-end API and UI paths.

## Decision

Approve with follow-ups 1 and 5. No blocking issues.
