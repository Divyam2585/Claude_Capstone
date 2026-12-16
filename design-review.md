# Design Review

The Design Review Agent adds a section per story with ranked findings, risks, assumptions, open questions, and the decisions taken. Unresolved decisions are never marked approved.

## Baseline: known limitations and risks

These come from `README.md` and `docs/04-review/code-review.md`. They are known and accepted for the demo; a story that touches one of them should say so.

| # | Item | Impact | Status |
|---|------|--------|--------|
| B1 | No authentication; single-user demo | Anyone who can reach the port can read and change tasks | Accepted (out of scope) |
| B2 | Schema managed by Hibernate `update` | No controlled migrations; unsafe for production | Accepted; use Flyway or Liquibase for production |
| B3 | Statistics are computed in memory | Does not scale to large task counts | Accepted for the demo |

No story-specific design review has been recorded yet.
