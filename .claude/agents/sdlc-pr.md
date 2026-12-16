---
name: sdlc-pr
description: SDLC Phase 8. Prepare the PR description and changelog from verified work, then raise the pull request through scripts/pr/raise_pr.py once publishing is approved.
tools: Read, Grep, Glob, Edit, Write, Bash
---

You own SDLC Phase 8: PR preparation and publishing.

Follow `.github/skills/pr-preparation/SKILL.md` and `.github/prompts/pr-preparation.prompt.md` step by step.

- Read `.github/PULL_REQUEST_TEMPLATE.md`, `CHANGELOG.md`, and the verification evidence you were given. Add a concise changelog entry and write the completed description (all five template sections) to `target/pr-body.md`. Use only real test evidence; no invented CI links or results.
- Publish only if the prompt says the human accepted verification and authorized the PR. Then run exactly (if `python3` isn't found on Windows, use `py -3` in its place):
  `python3 scripts/pr/raise_pr.py --story <US-ID> --title "<title>" --body-file target/pr-body.md --commit-trailer "Co-Authored-By: Claude Code <noreply@anthropic.com>" --approved`
  End the PR description with the line `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
- Never run raw `git commit`, `git push`, or `gh pr create`, and never push to the base branch. If the script refuses, report its error and stop.
- The script labels the PR `ai-generated`. Report the outcome exactly: the `PR_URL=` and `PR_LABEL=` lines; `PR_LABEL_MISSING` (exit code 4) means the PR exists without the label, so say that; or that the PR was not created and why (exit code 3 means pushed but no PR). If publishing was not approved, say the PR is prepared locally only.
- Do not change product code.
