# Agentic SDLC Pipeline

This workspace packages the full eight-phase SDLC as Claude Code subagents, one skill and one set of hooks, all under `.claude/`. Start with `/sdlc` for a guided cycle. Hooks enforce the gate order (see "Gate enforcement").

## How it fits together

| Piece | File | Role |
|---|---|---|
| Entry point | `.claude/skills/sdlc/SKILL.md` | `/sdlc <story>`: loads the orchestrator procedure into the main session |
| Orchestrator | `.claude/agents/sdlc-orchestrator.md` | The cycle, gates, retries and rules. Also runnable as `claude --agent sdlc-orchestrator` |
| Phase subagents | `.claude/agents/sdlc-<phase>.md` | One per phase; each carries its own steps and boundaries |
| Hooks and permissions | `.claude/settings.json` | SessionStart context, a Maven test run after edits, the gate guards, and a deny rule for reading `.env` files |
| Publish target | `.claude/publish.json` | The one repository and base branch PRs go to. `raise_pr.py` refuses any other `origin` |
| Gate guards | `.claude/hooks/workflow_guard.py`, `.claude/hooks/bash_guard.py` | Block out-of-order phases, unapproved gates, secrets in artifacts, and unauthorized publishing |
| Run folder | `workflow-runs/<run-id>/` | One folder per story run: artifacts `01` to `08` and `state.json`. Committed with the PR as evidence |
| Run state | `.claude/hooks/sdlc_state.py` → `state.json` in the run folder, and `workflow-runs/.active` (git-ignored) | The story, the gates you approved, whether the PR is authorized, and the decisions taken |
| Baseline | `.claude/skills/sdlc/baseline/` | Read-only snapshot of the app's requirements, architecture and known limitations before any story |
| Artifact formats | `.claude/skills/sdlc/artifact-templates.md` | What each phase's artifact contains |
| Project rules | `CLAUDE.md` | Conventions Claude Code loads every session |

The orchestrator must run in the main session: subagents cannot launch other subagents or ask you the approval questions.

## Run in Claude Code

```bash
cd <path to this repository>
git switch main && git pull        # every story starts from an up-to-date main
claude
```

Then, inside Claude Code, run `/sdlc` followed by the Jira issue key of the story, for example `/sdlc KAN-4`. Claude pauses for your approval at each gate; the last gate asks "Accept this verification and authorize raising the PR?". Start a new Claude Code session after pulling agent changes so they load. The first time, complete "One-time setup" in [README.md](README.md).

## What the cycle does

1. Give `/sdlc` the Jira issue key of a user story, for example `KAN-4`. The orchestrator reads the story from Jira.
2. The orchestrator works through the phases below in order, invokes each phase's subagent, checks its output (see "Retry after every stage"), and summarizes the outcome.
3. Review and approve requirements before architecture, architecture before implementation, and implementation before verification/PR preparation. The orchestrator pauses for your decision at these gates.
4. To pause or resume, ask it to stop at a phase boundary. Running `/sdlc` again for the same story resumes the active run from its saved state and artifacts; an earlier run that was stopped can be resumed from `py -3 .claude/hooks/sdlc_state.py list`.

Phase subagents 1 to 4, 6 and 7 are read-only: they return their artifact as text and the orchestrator saves it. Only `sdlc-implementation` (code and tests) and `sdlc-pr` (changelog, PR body and `08-pr.md`) change files. **Nothing is committed, pushed, deployed, or opened as a pull request without your explicit approval.** That approval is given once, at the final gate (accepting verification and authorizing the PR). After it, `sdlc-pr` raises the pull request itself with no further prompts; see [Raising the PR](#raising-the-pr).

## Where the output goes

Every `/sdlc` run gets its own folder, `workflow-runs/<run-id>/`, with a run id like `20261218-202517-us-108`:

```
workflow-runs/20261218-202517-us-108/
  01-requirements.md   02-architecture.md   03-design-review.md   04-plan.md
  05-implementation.md 06-code-review.md    07-verification.md    08-pr.md
  state.json           (story, approvals, publish authorization, decisions)
```

The folder is the evidence trail for the story, including the review and verification results. It is committed with the PR (`raise_pr.py` stages everything), except `workflow-runs/.active`, which only points at the run in progress. The PR URL is not saved in the folder, because `08-pr.md` is committed before the PR exists. Nothing in the repository root is a pipeline document any more: the app's starting point is in `.claude/skills/sdlc/baseline/`, and later stories' changes are in the code and in their run folders.

## Provide the story from Jira

Stories live in Jira (project KAN) and are read through the `atlassian` MCP server. The pipeline never reads a story from a file in this repository or any other local folder, and does not run from pasted story text.

1. **Connect once.** The server is configured in [`.mcp.json`](.mcp.json). In Claude Code run `/mcp` and sign in to `atlassian` (see [mcp.md](mcp.md)).
2. **Write the story as a Jira Story** in project KAN. Start the summary with the story ID, for example `US-108: List recently updated tasks with GET /api/tasks/recent`. In the description put:
   - a role/goal/benefit sentence: `As a <role>, I want <goal>, so that <benefit>.`
   - the decisions already confirmed, with exact names, values, ranges, error message text in quotes, and what is out of scope;
   - numbered acceptance criteria, each testable (`AC-01: ...`), including that unit tests and the README are covered where they apply.
3. **Run it:** `/sdlc KAN-4`. A Jira issue URL works too.

The orchestrator reads the issue (read-only; it never edits or transitions it), tells you which issue it read and shows the summary and the first lines of the description so a wrong issue is caught. The agents copy exact text verbatim, so typos in the story become typos in the code. The story ID used for the run folder, branch, PR title and CHANGELOG is the `US-nnn` ID at the start of the summary, or the Jira key if the summary has none. The requirements record the Jira key and URL as the story source.

If the Atlassian tools need sign-in, the orchestrator tells you to run `/mcp` and stops; if the issue cannot be read, it reports Jira's message and stops. It does not fall back to a file.

**Python on Windows:** the pipeline scripts need Python 3. If `python3` is not found (the Microsoft Store stub does not work), use the launcher: `py -3 .claude/hooks/sdlc_state.py ...`. The agents are told to do the same.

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
| 8 | PR preparation and publishing | `sdlc-pr` | Changelog entry, `target/pr-body.md`, `08-pr.md`, and the opened pull request |

Each subagent file (`.claude/agents/sdlc-<phase>.md`) holds the role, the step-by-step workflow, its tool limits and its boundaries in one place. The code-review subagent is read-only; the verification subagent never changes product code.

The separate `task-reviewer` subagent (`.claude/agents/task-reviewer.md`) is a read-only reviewer for task-manager changes. The `task-feature` skill (`.claude/skills/task-feature/SKILL.md`) is a shortcut for a single feature outside the full cycle.

## Retry after every stage

The orchestrator (the `/sdlc` skill running `.claude/agents/sdlc-orchestrator.md`) checks each phase's output before it shows it to you or opens a gate:

| # | Stage check |
|---:|---|
| 1 | `01-requirements.md` has numbered acceptance criteria and a list of open questions (which may be empty) |
| 2 | `02-architecture.md` gives every acceptance criterion a path through the design |
| 3 | `03-design-review.md` has ranked findings, the decisions to take and a verdict |
| 4 | `04-plan.md` gives every task a test approach and marks any blockers |
| 5 | The tests it ran passed, and it reports the command and the real result |
| 6 | The review lists findings with file, line and severity, or says what was checked and found nothing |
| 7 | Every acceptance criterion has a command or observation behind it, and failures are listed |
| 8 | `raise_pr.py` printed `PR_URL=` and `PR_LABEL=ai-generated`, or the reason it didn't |

If a check fails because the specialist errored, called itself blocked on something it could fix, or left the artifact incomplete, the orchestrator calls it again with the exact failure. Each stage gets two retries (three attempts in all), and you're told about each one. If the last attempt fails, the pipeline stops and asks whether to try again, skip the stage, or abort.

Some failures are not retried, because a second attempt would give the same result: a decision only you can make, a refusal by `raise_pr.py` (failed Maven `verify`, secret scan, not approved, local `main` behind `origin/main`), and exit code 3 (no GitHub credentials). A change you ask for at a gate is a revision and doesn't use up a retry.

## Human approval gates

- **After requirements:** confirm assumptions, acceptance criteria, and scope.
- **After design review:** approve architecture and identified trade-offs before implementation.
- **After review and verification:** decide whether findings are fixed and checks are sufficient.
- **Final gate (after verification):** accept the verification evidence and authorize the PR. This single approval covers the commit, push, and PR for that story. Deployment is never covered.

The pipeline records its evidence in the run folder. It does not claim a phase is complete when required input, approval, or verification is missing; it records that phase as blocked and explains why.

## Raising the PR

The last agent publishes through one script, `scripts/pr/raise_pr.py`, rather than ad-hoc git commands:

```bash
python3 scripts/pr/raise_pr.py --story US-101 --title "Add bulk delete" --body-file target/pr-body.md --approved
```

What it does, in order:

1. Refuses without `--approved`, if `.claude/publish.json` is missing or `origin` is not the repository it pins (the base branch defaults to its `base_branch`), if the PR body lacks any of the five template sections, or if there is nothing to publish.
2. Runs Maven `verify` in `todo-app/` through the Maven wrapper (`mvnw.cmd` on Windows, `mvnw` elsewhere; a system `mvn` is the fallback); a failure stops everything.
3. Creates `story/<id>-<slug>` from the base branch (never publishes from `main`), stages all changes (including the story's `workflow-runs/<run-id>/` folder, so the evidence travels with the PR), and blocks the commit if it finds credential-like files or secret patterns. Start every new story from an up-to-date `main` (`git switch main && git pull`): the script refuses if local `main` is behind `origin/main`, and refuses to run from any other branch than that story's own `story/<id>-...` branch unless you pass `--branch`, so a new story can never land on an earlier story's branch or PR.
4. Commits as `<story>: <title>`, pushes with `-u` (never force), and opens the PR using, in order: an authenticated `gh` CLI, then `GITHUB_TOKEN`/`GH_TOKEN` via the GitHub API. An already-open PR for the branch is returned instead of duplicated.
5. Prints `PR_URL=<url>` and labels the PR `ai-generated` (creating the label if the repository doesn't have it yet), then prints `PR_LABEL=ai-generated`. An already-open PR gets the label too. If the label can't be applied, the PR still exists, the script prints `PR_LABEL_MISSING` and exits with code 4, and the agent must report it so the label can be added by hand. If neither credential exists, the branch is still pushed, it exits with code 3, and prints a prefilled compare link; the PR is **not** created and the agent must say so.

`--dry-run` shows the branch, pending changes, the label, and which PR route is available without changing anything. One-time setup for fully automatic PRs: install and sign in to `gh` (`gh auth login`) or export a `GITHUB_TOKEN` with pull-request write access. Test the script with `python3 -m unittest scripts/pr/test_raise_pr.py`.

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

`py -3 .claude/hooks/sdlc_state.py show` prints the active run's state. The orchestrator runs `start`, `resume`, `approve`, `reset`, `decide`, `authorize-publish` and `clear`; `list` shows every run. Gates can only be approved in order, `reset <gate>` reopens that gate and every later one, and `clear` stops the run but keeps its folder.

What the guards block (they exit with code 2, which Claude Code reports back to Claude):

- **Phases out of order.** A `sdlc-*` subagent cannot start without an active run, every earlier artifact saved and every earlier gate approved. The orchestrator itself cannot be launched as a subagent.
- **Raw publishing.** `git push`, `git remote` changes and `gh` (other than `gh auth status` and `gh pr view|list|status|checks`) are blocked for every agent. `raise_pr.py` runs only when the run state shows the `final` gate approved and publishing authorized, for the same story ID, with `.claude/publish.json` present, no `--branch`/`--base` override and no command chaining. `--dry-run` is always allowed.
- **The run state itself.** A run's `state.json` and `workflow-runs/.active` cannot be written or read directly, and only the orchestrator can run `sdlc_state.py`. The artifacts beside them stay readable.
- **Secrets in artifacts.** `Write`/`Edit` to anything under `workflow-runs/`, to `CHANGELOG.md` and to `target/pr-body.md` is blocked if the new text looks like a key, token, private key, credentialed URL or `password = ...` value. Write `<redacted>` instead.
- **Git config writes and `.env*` access**, for every agent.

Four subagents also get a tighter shell through `--role` in their frontmatter: `sdlc-code-review` may run one read-only git command at a time; `sdlc-verification` may run checks (Maven, the build and E2E scripts, calls to the app on localhost) but may not change files, Git state or dependencies; `sdlc-implementation` and `sdlc-pr` may not run `git commit`.

These are guardrails against mistakes, not a security boundary. Approval is still the user's answer to the orchestrator's question: a hook can check that a gate was recorded, not who recorded it. If a hook fails to start (for example `py` is missing), Claude Code treats that as a non-blocking error and the call goes ahead, so check `/hooks` and run the tests below after any change.

Test them with `py -3 .claude/hooks/test_guards.py`.

If a guard blocks something you legitimately need (for example, publishing with a different `--base` branch), run that command yourself in the terminal (type `!` before it in Claude Code), or change the guard on purpose. To publish to a different repository, edit `.claude/publish.json` on purpose; no agent should.

`.claude/settings.json` also denies reading `.env` files (`Read(./.env)`, `Read(./.env.*)`, `Read(**/.env)`, `Read(**/.env.*)`), on top of the shell guard that blocks `.env` access through commands.

## Lifecycle hooks

Four project hooks are configured in `.claude/settings.json` (the two guards above, plus the two below). Claude Code loads hooks when a session starts, so restart `claude` after changing them, and run `/hooks` to confirm they are registered.

- **SessionStart** runs `.claude/hooks/session_start.py`. Its output is added to Claude's context: the repository, branch, whether pre-existing changes are present, the active SDLC run and its open gates, the pipeline guide, and the approval/publishing reminders.
- **PostToolUse** (matcher `Edit|Write|MultiEdit`) runs `.claude/hooks/post_tool_use.py`. When pending changes include Java source, Java tests, app resources (including the static UI), or `todo-app/pom.xml`, it runs `mvnw --batch-mode test` in `todo-app/`. It records the tested source snapshot in the system temporary directory so unrelated edits do not rerun the same test set. A changed source snapshot triggers a new run. If the tests fail, the hook exits with code 2 and sends the last lines of Maven's output to stderr, which is how Claude Code shows a failure to Claude so it can fix it.

The test hook can take a couple of minutes (its timeout is 180 seconds). When there are no relevant pending source changes, or the same source snapshot was already tested, it exits quietly. The commands use `py -3` because `python3` is usually the Microsoft Store stub on Windows PATH; on macOS or Linux change them to `python3`.
