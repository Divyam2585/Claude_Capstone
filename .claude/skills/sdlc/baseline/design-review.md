# Design Review

Snapshot of the known limitations and risks before the SDLC pipeline ran any story. Read it as context; do not edit it. Each story's design review, with ranked findings, risks, open questions and the decisions taken, is saved per run in `workflow-runs/<run-id>/03-design-review.md`.

## Baseline: known limitations and risks

These come from `README.md` and `docs/04-review/code-review.md` (removed on 2026-12-18; kept in the initial commit `ea4c2ed`). They are known and accepted for the demo; a story that touches one of them should say so.

| # | Item | Impact | Status |
|---|------|--------|--------|
| B1 | No authentication; single-user demo | Anyone who can reach the port can read and change tasks | Accepted (out of scope) |
| B2 | Schema managed by Hibernate `update` | No controlled migrations; unsafe for production | Accepted; use Flyway or Liquibase for production |
| B3 | Statistics are computed in memory | Does not scale to large task counts | Accepted for the demo |

Story-specific design reviews are saved per run in `workflow-runs/<run-id>/03-design-review.md`.
