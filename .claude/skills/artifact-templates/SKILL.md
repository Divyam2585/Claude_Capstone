---
name: artifact-templates
description: Standard markdown formats and conciseness rules for the artifact each SDLC phase produces (requirements, architecture, design review, plan, implementation, code review, verification, PR). Use when writing or checking a phase artifact.
---

# Artifact templates

Each stage produces one markdown artifact in `workflow-runs/<run-id>/`. Phases 1 to 4, 6 and 7 return it as text and the orchestrator saves it; phase 5 returns a report; phase 8 writes `08-pr.md` itself.

Rules for every artifact:

- Cover this story only. `README.md` and the code are context, so do not restate them; point to them.
- Keep it concise. Aim for at most about 150 lines. Prefer a table or a short list to prose, and cut anything that no later stage or reviewer needs.
- Acceptance criteria restart at `AC-1` in each run. Elsewhere cite them as `<story-id>/AC-n` (for example `US-110/AC-3`).
- Never include secrets, credentials, tokens or personal data; write `<redacted>`. Do not read `.env*` files.
- Mark decisions the user has not approved as proposed, never as approved.

## 1. Requirements (`01-requirements.md`)

- **Story**: the story ID and title, and its source (the Jira issue key and URL the orchestrator read it from; never a document or issue you were not given).
- **Goal**: one or two sentences.
- **Functional requirements**: numbered (FR-1, FR-2, ...).
- **Non-functional requirements**: numbered (NFR-1, ...).
- **Acceptance criteria**: numbered (AC-1, ...). Each can be observed and tested, and traces to the story.
- **Constraints, assumptions and out of scope**: keep facts from the story, assumptions you propose, and exclusions apart.
- **Open questions** for the human. Do not answer them yourself.

## 2. Architecture (`02-architecture.md`)

- **Overview**: the approach in a short paragraph.
- **Components**: for each component that changes, its file, its responsibility and what changes. Reuse existing patterns; no new dependency unless the story needs one.
- **Interfaces and data flow**: the API contract, with a short diagram if it helps.
- **Key decisions**: decision, alternatives rejected, reason, cost.
- **Error handling, security and testability**
- **Coverage**: table mapping every AC to the component that satisfies it. Flag any AC with no path.
- **Risks**

## 3. Design review (`03-design-review.md`)

- **Coverage**: each requirement and AC mapped to design elements; list the gaps.
- **Findings**: table of ID, severity (High, Medium, Low), blocking or advisory, issue, evidence, suggested fix. Keep findings, open questions and trade-offs in separate lists.
- **Decisions needed** from the human, each with a recommended default.
- **Verdict**: approve, approve with changes, or reject, with a one-line reason. A finding is blocking only if the design cannot be built or would break an AC without the change.

## 4. Implementation plan (`04-plan.md`)

- **Tasks**: ordered; one block or table row per task using the task template below.
- **Test strategy**: tests mapped to AC ids.
- **Dependencies and risks**
- **Decisions needed from the human**

Task template:

| Field | Content |
|-------|---------|
| ID | `<story>-T<n>` |
| Priority | High, Medium or Low |
| Depends on | Task IDs, or none (only real prerequisites) |
| Files | Files to create or change |
| Done when | Observable completion criteria |
| Test approach | JUnit test, Gherkin scenario, Playwright spec, or manual check |
| Status | Not started, In progress, Done (with evidence), or Blocked (with reason) |

## 5. Implementation (`05-implementation.md`)

- **Tasks done**: task ID and status, with evidence.
- **Files changed**: path and a one-line summary each.
- **Tests**: the exact commands run and their real results (counts, failures).
- **Deviations from the plan** and why.
- **Open issues**

## 6. Code review (`06-code-review.md`)

- **Scope reviewed**: the diff and the artifacts you compared it with.
- **Findings**: table of ID, severity (High, Medium, Low), blocking or advisory, `file:line`, issue, evidence, suggested fix, confidence. Label what is confirmed and what is a question.
- **Verdict**: pass or changes required. If there are no findings, say what you checked and what you could not verify.

## 7. Verification (`07-verification.md`)

- **Checks run**: each command and its real result (counts, failures).
- **Acceptance criteria**: AC id, status (met, partly met, not met), evidence. A clean compile is not evidence.
- **Documentation quality**: findings.
- **Secret scan**: result.
- **Gaps**: what is untested and what still fails.
- **Verdict**: ready or not ready.

## 8. Pull request (`08-pr.md`)

Written by `sdlc-pr` before the orchestrator publishes, so it holds no PR URL; the URL is in the orchestrator's report and on GitHub.

- **Story, branch and commits**: story ID; the branch `story/<id>-<slug>`; the commit 1 hash (the change). Commit 2 adds this run folder as evidence and is made right after this file is written.
- **Changelog entry**: the text added to `CHANGELOG.md`.
- **PR title**
- **PR description**: exactly the contents of `target/pr-body.md`, with all six sections: `## Summary`, `## Author Profile`, `## Changes Made`, `## Test Evidence`, `## Known Limitations`, `## Reviewer Checklist`.
