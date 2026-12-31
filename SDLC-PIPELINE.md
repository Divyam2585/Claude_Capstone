# Agentic SDLC Pipeline

This workspace packages the full eight-phase SDLC as Claude Code subagents, two skills and two PowerShell hook guards, all under `.claude/`. Start the orchestrator for a guided cycle. Hooks enforce the gate order (see "Gate enforcement").

## How it fits together

| Piece | File | Role |
|---|---|---|
| Orchestrator (entry point) | `.claude/agents/sdlc-orchestrator.md` | The cycle, gates, retries, run state and publishing. Start it with `claude --agent sdlc-orchestrator "<story>"` |
| Phase subagents | `.claude/agents/sdlc-<phase>.md` | One per phase; each carries its own steps and boundaries |
| Hooks and permissions | `.claude/settings.json` | Registers the two gate guards, and a deny rule for reading `.env` files |
| Gate guards | `.claude/hooks/workflow-guard.ps1`, `.claude/hooks/bash-guard.ps1` | Block out-of-order phases, unapproved gates, secrets in artifacts, and unauthorized publishing |
| Publish target | `.claude/publish.json` | The one repository and base branch PRs go to. `bash-guard.ps1` refuses any other `origin` |
| Run folder | `workflow-runs/<run-id>/` | One folder per story run: artifacts `01` to `08` and `state.json` (written by the orchestrator). Committed with the PR as evidence |
| Run pointer | `workflow-runs/.active` (git-ignored) | Names the run in progress |
| Artifact formats | `.claude/skills/artifact-templates/SKILL.md` | What each phase's artifact contains |
| Shared rules | `.claude/skills/agent-boundaries/SKILL.md` | Secrets, `.env`, no sub-agents, no publishing; loaded by every phase agent |
| Project conventions | `.claude/skills/project-conventions/SKILL.md` | Layering, validation, escaping, demo limits, test commands; loaded by the design, plan, build, review and verify agents |
| Project rules | `CLAUDE.md` | Conventions Claude Code loads every session |

The orchestrator must run in the main session: subagents cannot launch other subagents or ask you the approval questions.

## Run in Claude Code

```bash
cd <path to this repository>
git switch main && git pull        # every story starts from an up-to-date main
claude
```

Then, inside Claude Code, run `claude --agent sdlc-orchestrator "<Jira issue key>"`, for example `claude --agent sdlc-orchestrator "KAN-4"`. Claude pauses for your approval at each gate; the last gate asks "Accept this verification and authorize raising the PR?". Start a new Claude Code session after pulling agent or hook changes so they load. The first time, complete "One-time setup" in [README.md](README.md).

## What the cycle does

1. Give the orchestrator the Jira issue key of a user story, for example `KAN-4`. The orchestrator reads the story from Jira.
2. The orchestrator works through the phases below in order, invokes each phase's subagent, checks its output (see "Retry after every stage"), and summarizes the outcome.
3. Review and approve requirements before architecture, architecture before implementation, and implementation before verification/PR preparation. The orchestrator pauses for your decision at these gates.
4. To pause or resume, ask it to stop at a phase boundary. Starting the orchestrator again for the same story resumes the active run from its saved state and artifacts; an earlier run that was stopped can be resumed the same way, by choosing to resume it when the orchestrator offers.

Phase subagents 1 to 4, 6 and 7 are read-only: they return their artifact as text and the orchestrator saves it. Only `sdlc-implementation` (code and tests) and `sdlc-pr` (changelog, PR body, `08-pr.md`, the branch and local commits) change files. **Nothing is committed, pushed, deployed, or opened as a pull request without your explicit approval.** That approval is given once, at the final gate (accepting verification and authorizing the PR). After it, `sdlc-pr` prepares the commits and the orchestrator pushes and opens the PR with no further prompts; see [Raising the PR](#raising-the-pr).

## Where the output goes

Every run gets its own folder, `workflow-runs/<run-id>/`, with a run id like `20261218-202517-us-108`:

```
workflow-runs/20261218-202517-us-108/
  01-requirements.md   02-architecture.md   03-design-review.md   04-plan.md
  05-implementation.md 06-code-review.md    07-verification.md    08-pr.md
  state.json           (story, approvals, publish authorization, decisions)
```

The folder is the evidence trail for the story, including the review and verification results. `sdlc-pr` commits it as the second commit of the PR, except `workflow-runs/.active`, which only points at the run in progress. The PR URL is not saved in the folder, because `08-pr.md` is committed before the PR exists. Nothing in the repository root is a pipeline document: the app's current behavior is in the code and `README.md`, and each story's changes are in its run folder.

## Provide the story from Jira

Stories live in Jira (project KAN) and are read through the `atlassian` MCP server. The pipeline never reads a story from a file in this repository or any other local folder, and does not run from pasted story text.

1. **Connect once.** The server is configured in [`.mcp.json`](.mcp.json). In Claude Code run `/mcp` and sign in to `atlassian` (see [mcp.md](mcp.md)).
2. **Write the story as a Jira Story** in project KAN. Start the summary with the story ID, for example `US-108: List recently updated tasks with GET /api/tasks/recent`. In the description put:
   - a role/goal/benefit sentence: `As a <role>, I want <goal>, so that <benefit>.`
   - the decisions already confirmed, with exact names, values, ranges, error message text in quotes, and what is out of scope;
   - numbered acceptance criteria, each testable (`AC-01: ...`), including that unit tests and the README are covered where they apply.
3. **Run it:** `claude --agent sdlc-orchestrator "KAN-4"`. A Jira issue URL works too.

The orchestrator reads the issue, tells you which issue it read and shows the summary and the first lines of the description so a wrong issue is caught. The agents copy exact text verbatim, so typos in the story become typos in the code. The story ID used for the run folder, branch, PR title and CHANGELOG is the `US-nnn` ID at the start of the summary, or the Jira key if the summary has none. The requirements record the Jira key and URL as the story source.

If the Atlassian tools need sign-in, the orchestrator tells you to run `/mcp` and stops; if the issue cannot be read, it reports Jira's message and stops. It does not fall back to a file.

**Jira status.** The orchestrator keeps the issue in step with the run. When it starts a run it moves the issue to **In Progress** (unless it already is). After the PR is raised it adds one comment, which lists the phases completed with their artifacts, the review and verification results, the known limitations accepted at the gates and the PR link, and then moves the issue to **Done**. If you choose not to raise a PR, or the run stops early, it comments what was done and why, and leaves the issue In Progress. These are the only Jira writes it makes. A Jira write that fails is reported to you and never blocks the pipeline or the PR.

## Phases

| # | Phase | Subagent | Main artifact / outcome |
|---:|---|---|---|
| 1 | Requirements | `sdlc-requirements` | `01-requirements.md` — clarified functional and non-functional requirements and acceptance criteria |
| 2 | Architecture | `sdlc-architecture` | `02-architecture.md` — components, data flow, technology choices, boundaries |
| 3 | Design review | `sdlc-design-review` | `03-design-review.md` — findings, decisions needed, verdict |
| 4 | Implementation planning | `sdlc-planning` | `04-plan.md` — prioritized, dependency-ordered tasks and blockers |
| 5 | Implementation | `sdlc-implementation` | Code, focused tests and related docs; `05-implementation.md` reports what changed and the test results |
| 6 | Review | `sdlc-code-review` | `06-code-review.md` — structured findings against the acceptance criteria |
| 7 | Verification | `sdlc-verification` | `07-verification.md` — test/build evidence per acceptance criterion |
| 8 | PR preparation and publishing | `sdlc-pr`, then the orchestrator | Changelog entry, `target/pr-body.md`, `08-pr.md`, the branch and two local commits (`sdlc-pr`); then the push and the opened pull request (orchestrator) |

Each subagent file (`.claude/agents/sdlc-<phase>.md`) holds the role, the step-by-step workflow, its tool limits and its boundaries in one place. The code-review subagent is read-only; the verification subagent never changes product code.

The separate `task-reviewer` subagent (`.claude/agents/task-reviewer.md`) is a read-only reviewer for task-manager changes outside the full cycle.

## Retry after every stage

The orchestrator (`.claude/agents/sdlc-orchestrator.md`) checks each phase's output before it shows it to you or opens a gate:

| # | Stage check |
|---:|---|
| 1 | `01-requirements.md` has numbered acceptance criteria and a list of open questions (which may be empty) |
| 2 | `02-architecture.md` gives every acceptance criterion a path through the design |
| 3 | `03-design-review.md` has ranked findings, the decisions to take and a verdict |
| 4 | `04-plan.md` gives every task a test approach and marks any blockers |
| 5 | The tests it ran passed, and it reports the command and the real result |
| 6 | The review lists findings with file, line and severity, or says what was checked and found nothing |
| 7 | Every acceptance criterion has a command or observation behind it, and failures are listed |
| 8 | `sdlc-pr` reports the branch and both commit hashes, and `08-pr.md` and `target/pr-body.md` exist. After publishing, `gh pr create` printed the PR URL |

If a check fails because the specialist errored, called itself blocked on something it could fix, or left the artifact incomplete, the orchestrator calls it again with the exact failure. Each stage gets two retries (three attempts in all), and you're told about each one. If the last attempt fails, the pipeline stops and asks whether to try again, skip the stage, or abort.

Some failures are not retried, because a second attempt would give the same result: a decision only you can make, a hook denial, `gh` reporting you are not signed in, and a denied or failed publish command. A change you ask for at a gate is a revision and doesn't use up a retry.

The orchestrator records retries used per phase in `attempts` in `workflow-runs/<run-id>/state.json`, so the limit of two holds even if the run is stopped and resumed. The count resets to 0 when the phase passes, or when you choose to try again after the last retry fails.

## Human approval gates

- **After requirements:** confirm assumptions, acceptance criteria, and scope.
- **After design review:** approve architecture and identified trade-offs before implementation.
- **After review and verification:** decide whether findings are fixed and checks are sufficient.
- **Final gate (after verification):** accept the verification evidence and authorize the PR. This single approval covers the commits, push, and PR for that story. Deployment is never covered.

The pipeline records its evidence in the run folder. It does not claim a phase is complete when required input, approval, or verification is missing; it records that phase as blocked and explains why.

## Raising the PR

Publishing is split in two, so the agent that writes code never holds publish rights:

1. **`sdlc-pr` prepares the PR and never pushes.** It adds the changelog entry, writes `target/pr-body.md` (git-ignored) and `08-pr.md`, creates the branch `story/<id>-<slug>` and makes two local commits: commit 1 is the change (code, tests, docs, changelog), commit 2 adds the run folder as evidence.
2. **The orchestrator publishes**, only if you chose "Accept and raise PR" at the final gate. It runs these commands, each on its own, and `bash-guard.ps1` allows nothing else:

```bash
gh auth status
git remote get-url origin
git push -u origin story/us-101-add-bulk-delete
gh pr create --repo <repo_slug> --base <base_branch> --head story/us-101-add-bulk-delete --title "[AI-Generated] Add bulk delete" --body-file target/pr-body.md --label ai-generated
```

The repository and base branch come from `.claude/publish.json`. It never force-pushes and never pushes the base branch. If `gh` is not signed in, it stops and tells you to run `gh auth login`; it never asks for a token. If the `ai-generated` label does not exist in the repository, the PR is created without it and you are told to add it. If the push worked but the PR could not be created, you get the branch name and the GitHub compare link.

Maven `verify` runs in the verification phase, not again at publish time. One-time setup: install `gh` and sign in with `gh auth login`.

## Useful commands

Run these from the repository root. On Windows, use `.\mvnw.cmd -B ...` in PowerShell, or `./mvnw ...` in Git Bash.

- Run the unit and API tests: `cd todo-app && ./mvnw --batch-mode test`
- Build and run all CI verification: `cd todo-app && ./mvnw --batch-mode verify`
- Build the jar: `.\scripts\build.ps1`
- Start the app on http://localhost:8080: `.\scripts\run.ps1`
- Run the Playwright suite (needs the jar from `build.ps1`): `.\scripts\test-e2e.ps1`

## Scope boundary

This workflow guides agent-assisted work in this repository; it does not implement a production SDLC platform, a Jira/Confluence integration beyond reading a story from Jira, autonomous deployment, or real authentication. The existing task manager's limitations remain as stated in [README.md](README.md).

## Gate enforcement

The orchestrator records each approval in the run's `state.json`, and hooks check it, so a skipped gate is blocked rather than just discouraged.

| Gate key | Approved after | A later phase starts only when |
|---|---|---|
| `requirements` | Phase 1 | `01-requirements.md` is saved and the gate is approved |
| `architecture` | Phase 2 | `02-architecture.md` is saved and the gate is approved |
| `design-review` | Phase 3 | `03-design-review.md` is saved and the gate is approved |
| `plan` | Phase 4 | `04-plan.md` is saved and the gate is approved |
| (none) | Phase 5 | `05-implementation.md` is saved |
| `review` | Phase 6 | `06-code-review.md` is saved and the gate is approved |
| `final` | Phase 7 | `07-verification.md` is saved and the gate is approved |

So `sdlc-architecture` needs phase 1 done, `sdlc-implementation` needs phases 1 to 4 done, `sdlc-pr` needs phases 1 to 7 done, and so on. A missing or empty artifact blocks just like an open gate.

`state.json` holds `story_id`, `approvals` (the six gate keys above, each `true` or `false`), `publish_authorized` and `decisions`. The orchestrator edits it with Write or Edit as described in "Run state and enforcement" in `.claude/agents/sdlc-orchestrator.md`: gates are approved in order, and a change request at a gate reopens that gate and every later one.

Two PowerShell hooks, run by `powershell.exe` and registered in `.claude/settings.json`, do the enforcing. A denial is reported back to Claude Code, which shows the reason to Claude.

- **`workflow-guard.ps1`** (Agent, Write, Edit):
  - **Phases out of order.** A `sdlc-*` subagent cannot start without an active run, every earlier artifact saved and every earlier gate approved. The orchestrator itself cannot be launched as a subagent.
  - **Secrets in artifacts.** `Write`/`Edit` to anything under `workflow-runs/`, to `CHANGELOG.md` and to `target/pr-body.md` is blocked if the new text looks like a key, token, private key, credentialed URL or `password = ...` value. Write `<redacted>` instead.
- **`bash-guard.ps1`** (Bash, PowerShell):
  - **Publishing.** `git push`, `git remote add` and `gh pr create` run only for the repository in `.claude/publish.json`, only while the run's `final` gate is approved and `publish_authorized` is true, only for a `story/<story id>-...` branch, and never chained, forced or aimed at the base branch. Read-only `gh` (`auth status`, `pr view|list|status|checks`) is always allowed.
  - **Git config writes and `.env*` access**, for every agent.
  - **Roles.** Four subagents pass `-Role` in their frontmatter for a tighter shell: `sdlc-code-review` (`review`) may run one read-only git command at a time; `sdlc-verification` (`verify`) may run checks (Maven, the build and E2E scripts, calls to the app on localhost) but may not change files, Git state or dependencies; `sdlc-implementation` and `sdlc-pr` (`nopublish`) may not run any publishing command.

These are guardrails against mistakes, not a security boundary. Approval is still the user's answer to the orchestrator's question: a hook can check that a gate was recorded, not who recorded it. If a hook fails to start (for example `powershell.exe` is missing), Claude Code treats that as a non-blocking error and the call goes ahead, so check `/hooks` after any change. Claude Code loads hooks when a session starts, so restart `claude` after changing them.

If a guard blocks something you legitimately need (for example, publishing with a different `--base` branch), run that command yourself in the terminal (type `!` before it in Claude Code), or change the guard on purpose. To publish to a different repository, edit `.claude/publish.json` on purpose; no agent should.

`.claude/settings.json` also denies reading `.env` files (`Read(./.env)`, `Read(./.env.*)`, `Read(**/.env)`, `Read(**/.env.*)`), on top of the shell guard that blocks `.env` access through commands.
