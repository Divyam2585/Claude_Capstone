# AI-Assistant-Driven SDLC Workflow with Human-in-the-Loop

Project: `mm-learning-group-1`. Each phase is owned by one assistant. A human approves every gate before the next phase starts.

```mermaid
flowchart TD
    A[Analysis Assistant] --> H1{Human review}
    H1 --> B[Requirement Assistant<br/>Epic, stories to Jira]
    B --> H2{Human review}
    H2 --> C[Planning Assistant<br/>plan + PR]
    C --> H3{Human review}
    H3 --> D[Design Assistant<br/>Confluence]
    D --> H4{Human review}
    H4 --> E[Code Assistant<br/>claude-code via CodeMie]
    E --> H5{Human review}
    H5 --> F[Code Review Assistant<br/>PR comments]
    F --> H6{Human review}
    H6 --> G[Test Assistant<br/>Gherkin + Playwright]
    G --> H7{Human review}
    H7 --> I[Deployment Assistant<br/>local]
    I --> H8{Human review}
    H8 --> J[Documentation Assistant<br/>Confluence]
    J --> H9{Human review}
```

## Assistant roster

| # | Assistant | Input | Output | Tools / integrations | Repo artefact |
|---|-----------|-------|--------|----------------------|---------------|
| 1 | Analysis | Running v1 app, source | Gap list, enhancements | Git (read), CodeMie | `docs/01-analysis/gap-analysis.md` |
| 2 | Requirement | Gap list | Epic, stories, acceptance criteria, tasks | Jira | `docs/01-analysis/jira-backlog.md` |
| 3 | Planning | Approved stories | Implementation plan, PR | Git, Jira | `docs/02-plan/implementation-plan.md` |
| 4 | Design | Plan, stories | Architecture, HLD, LLD, wireframes | Confluence | `docs/03-design/` |
| 5 | Code | Design, plan | Backend, frontend, DB scripts, commits | claude-code CLI via CodeMie, Git | `todo-app/`, `db/` |
| 6 | Code Review | PR diff | Review comments | Git | `docs/04-review/code-review.md` |
| 7 | Test | Stories, code | Gherkin, Playwright scripts, results | Playwright, Jira | `tests/`, `docs/05-testing/` |
| 8 | Deployment | Jar, scripts | Local deployment, smoke check | PowerShell scripts | `scripts/`, `docs/06-deployment/` |
| 9 | Documentation | All artefacts | Confluence pages, README | Confluence | `docs/`, `README.md` |

## Human-in-the-loop gates

| Gate | Reviewer checks | Approve / reject action |
|------|-----------------|-------------------------|
| H1 | Gaps are real and in scope | Edit list or re-run analysis |
| H2 | Stories are testable, sized, correct acceptance criteria | Edit in Jira, move to Ready |
| H3 | Plan order and risks | Comment on PR |
| H4 | Design matches stack and constraints | Comment on Confluence page |
| H5 | Code builds, matches design | Request changes on commits |
| H6 | Review findings are valid, blocking issues fixed | Resolve or dismiss each comment |
| H7 | Scenarios cover acceptance criteria, results are green | Add scenarios, re-run |
| H8 | App starts and passes smoke check | Roll back to last jar |
| H9 | Docs match what shipped | Edit Confluence pages |

## Assistant prompts (starting point)

Create each in CodeMie from a template, attach the listed integrations, and keep the "stop and wait for approval" line.

**Requirement Assistant**
```
You are a business analyst. From the approved gap list, produce one Epic and user stories
(As a / I want / So that) with numbered acceptance criteria and sub-tasks. Create them in
Jira project mm-learning-group-1 only after I reply "approved". Output the draft first.
```

**Design Assistant**
```
You are a solution architect. From the approved stories and the Spring Boot (Java 17, H2) stack,
draft architecture, HLD, LLD and ASCII wireframes with Mermaid diagrams. Publish to the
Confluence space only after I reply "approved".
```

**Code Assistant (claude-code via CodeMie)**
```
codemie-claude "Implement stories S1-S8 per docs/03-design on branch feature/task-enhancements.
Keep commits small, run ./mvnw package before each commit, do not change unrelated code."
```

**Code Review Assistant**
```
Review the diff between main and feature/task-enhancements for correctness, security (OWASP),
error handling, tests and style. Output findings by severity with file and line. Post them as
PR comments only after I reply "approved".
```

**Test Assistant**
```
From the stories' acceptance criteria write Gherkin scenarios, then Playwright tests that
implement them. Run the suite and attach the HTML report to the Jira stories.
```

**Deployment Assistant**
```
Run scripts/build.ps1, then scripts/run.ps1, then check GET /actuator/health returns UP and
the home page loads. Report the result and wait for approval before marking the story Done.
```

**Documentation Assistant**
```
Convert docs/ to Confluence pages (one per file, same titles), keep Mermaid as code blocks, and
update README.md so setup and run steps match the scripts exactly.
```

## Joining assistants into a CodeMie workflow

Chain assistants 2 to 9 as workflow states. Put a user-approval state between each pair of assistants so the pipeline pauses for the human gate. Pass the previous state output (draft or link) as the next assistant input.
