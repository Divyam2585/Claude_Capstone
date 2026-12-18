"""Tests for the SDLC hook guards and the run-state helper.

Run from the repository root:  py -3 .claude/hooks/test_guards.py
"""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bash_guard  # noqa: E402
import sdlc_state  # noqa: E402
import workflow_guard  # noqa: E402

RAISE = 'py -3 scripts/pr/raise_pr.py --story US-108 --title "Add search & filter" --body-file target/pr-body.md --commit-trailer "Co-Authored-By: Claude Code <noreply@anthropic.com>" --approved'
ARTIFACTS = {stage[0]: stage[1] for stage in workflow_guard.STAGES}


class TempRoot(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def run_state(self, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return sdlc_state.main(list(args), root=self.root)

    def start(self, story="US-108"):
        self.assertEqual(self.run_state("start", story), 0)
        return sdlc_state.load(self.root)

    def approve_through(self, gate):
        for g in sdlc_state.GATES[: sdlc_state.GATES.index(gate) + 1]:
            self.assertEqual(self.run_state("approve", g), 0)

    def save_artifact(self, name, text="content"):
        state = sdlc_state.load(self.root)
        (sdlc_state.run_dir(state["run_id"], self.root) / name).write_text(text, encoding="utf-8")


class StateTests(TempRoot):
    def test_start_makes_a_run_folder_and_marks_it_active(self):
        state = self.start("us-108")
        self.assertEqual(state["story_id"], "US-108")
        self.assertRegex(state["run_id"], r"^\d{8}-\d{6}-us-108$")
        self.assertTrue(sdlc_state.state_path(state["run_id"], self.root).is_file())
        self.assertEqual(sdlc_state.active_path(self.root).read_text().strip(), state["run_id"])

    def test_run_id_uses_the_given_time(self):
        state, _ = sdlc_state.start("US-5", self.root, now=datetime(2026, 12, 18, 9, 5, 7))
        self.assertEqual(state["run_id"], "20261218-090507-us-5")

    def test_gates_must_be_approved_in_order(self):
        self.start()
        self.assertEqual(self.run_state("approve", "plan"), 1)
        self.assertEqual(self.run_state("approve", "requirements"), 0)
        self.assertEqual(self.run_state("approve", "architecture"), 0)
        self.assertEqual(self.run_state("approve", "plan"), 1)  # design-review still open

    def test_story_is_validated(self):
        self.assertEqual(self.run_state("start", "not a story"), 1)

    def test_second_story_needs_clear_and_clear_keeps_the_folder(self):
        first = self.start("US-108")
        self.assertEqual(self.run_state("start", "US-109"), 1)
        self.assertEqual(self.run_state("start", "US-108"), 0)  # same story resumes the same run
        self.assertEqual(sdlc_state.load(self.root)["run_id"], first["run_id"])
        self.run_state("clear")
        self.assertIsNone(sdlc_state.load(self.root))
        self.assertTrue(sdlc_state.run_dir(first["run_id"], self.root).is_dir())  # evidence stays
        self.assertEqual(self.run_state("start", "US-109"), 0)

    def test_resume_reactivates_an_earlier_run_with_its_approvals(self):
        first = self.start("US-108")
        self.approve_through("design-review")
        self.run_state("clear")
        self.assertEqual(self.run_state("resume", first["run_id"]), 0)
        state = sdlc_state.load(self.root)
        self.assertTrue(state["approvals"]["design-review"])
        self.assertFalse(state["approvals"]["plan"])

    def test_resume_refuses_while_another_run_is_active_or_the_run_is_unknown(self):
        first = self.start("US-108")
        self.run_state("clear")
        self.start("US-109")
        self.assertEqual(self.run_state("resume", first["run_id"]), 1)
        self.run_state("clear")
        self.assertEqual(self.run_state("resume", "20200101-000000-us-1"), 1)
        self.assertEqual(self.run_state("resume", "../escape"), 1)

    def test_reset_clears_that_gate_and_later_ones_and_publish(self):
        self.start()
        self.approve_through("final")
        self.run_state("authorize-publish")
        self.run_state("reset", "design-review")
        state = sdlc_state.load(self.root)
        self.assertTrue(state["approvals"]["architecture"])
        for gate in ("design-review", "plan", "review", "final"):
            self.assertFalse(state["approvals"][gate], gate)
        self.assertFalse(state["publish_authorized"])

    def test_publish_needs_final_gate(self):
        self.start()
        self.assertEqual(self.run_state("authorize-publish"), 1)
        self.approve_through("final")
        self.assertEqual(self.run_state("authorize-publish"), 0)

    def test_decisions_are_recorded_and_checked(self):
        self.start()
        self.assertEqual(self.run_state("decide", "scope", "Only GET /recent; no UI change"), 0)
        self.assertEqual(sdlc_state.load(self.root)["decisions"]["scope"], "Only GET /recent; no UI change")
        self.assertEqual(self.run_state("decide", "Bad Key", "x"), 1)
        self.assertEqual(self.run_state("decide", "token", "use AKIA" "ABCDEFGHIJKLMNOP"), 1)
        self.assertEqual(self.run_state("decide", "big", "x" * 3000), 1)

    def test_commands_without_a_run_fail(self):
        self.assertEqual(self.run_state("approve", "requirements"), 1)
        self.assertEqual(self.run_state("decide", "k", "v"), 1)
        self.assertEqual(self.run_state("show"), 0)

    def test_list_shows_every_run_and_marks_the_active_one(self):
        self.start("US-108")
        self.run_state("clear")
        self.start("US-109")
        runs = sdlc_state.list_runs(self.root)
        self.assertEqual([r["story_id"] for r in runs], ["US-108", "US-109"])
        self.assertEqual([r["active"] for r in runs], [False, True])

    def test_corrupt_state_is_an_error_not_a_crash(self):
        state = self.start()
        sdlc_state.state_path(state["run_id"], self.root).write_text("{not json", encoding="utf-8")
        self.assertEqual(self.run_state("show"), 1)

    def test_active_pointer_with_a_bad_id_is_an_error(self):
        sdlc_state.active_path(self.root).parent.mkdir(parents=True)
        sdlc_state.active_path(self.root).write_text("../../etc\n", encoding="utf-8")
        self.assertEqual(self.run_state("show"), 1)


class AgentGuardTests(TempRoot):
    def launch(self, subagent):
        return workflow_guard.evaluate({"tool_name": "Agent", "tool_input": {"subagent_type": subagent}}, self.root)

    def test_non_sdlc_agents_are_untouched(self):
        self.assertIsNone(self.launch("Explore"))
        self.assertIsNone(self.launch("task-reviewer"))

    def test_phase_agents_need_a_run(self):
        self.assertIn("No active SDLC run", self.launch("sdlc-requirements"))

    def test_orchestrator_cannot_be_a_subagent(self):
        self.assertIn("main session", self.launch("sdlc-orchestrator"))

    def test_legacy_task_tool_name_is_guarded_too(self):
        payload = {"tool_name": "Task", "tool_input": {"subagent_type": "sdlc-architecture"}}
        self.assertIn("No active SDLC run", workflow_guard.evaluate(payload, self.root))

    def test_first_stage_needs_only_a_run(self):
        self.start()
        self.assertIsNone(self.launch("sdlc-requirements"))

    def test_each_stage_needs_the_earlier_artifacts_and_gates(self):
        self.start()
        stages = workflow_guard.STAGES
        for index, (agent, artifact, gate) in enumerate(stages):
            if index:
                previous_agent, previous_artifact, previous_gate = stages[index - 1]
                # the earlier stage has not saved its artifact yet
                self.assertIn("Stage order violation", self.launch(agent), f"{agent} before {previous_artifact}")
                self.save_artifact(previous_artifact)
                # saved, but its approval gate (if it has one) is still open
                if previous_gate and not sdlc_state.is_approved(sdlc_state.load(self.root), previous_gate):
                    self.assertIn("Approval required", self.launch(agent), f"{agent} before gate {previous_gate}")
                    self.approve_through(previous_gate)
            self.assertIsNone(self.launch(agent), agent)

    def test_an_empty_artifact_does_not_count(self):
        self.start()
        self.save_artifact("01-requirements.md", "")
        self.approve_through("requirements")
        self.assertIn("Stage order violation", self.launch("sdlc-architecture"))

    def test_resetting_a_gate_blocks_later_phases_again(self):
        self.start()
        for name in ARTIFACTS.values():
            self.save_artifact(name)
        self.approve_through("plan")
        self.assertIsNone(self.launch("sdlc-implementation"))
        self.run_state("reset", "architecture")
        self.assertIn("architecture", self.launch("sdlc-implementation"))


class WriteGuardTests(TempRoot):
    def write(self, name, content="", **extra):
        tool_input = {"file_path": str(self.root / name), "content": content, **extra}
        return workflow_guard.evaluate({"tool_name": "Write", "tool_input": tool_input}, self.root)

    def test_run_state_files_are_never_written_directly(self):
        self.assertIn("sdlc_state.py", self.write("workflow-runs/.active", "x"))
        self.assertIn("sdlc_state.py", self.write("workflow-runs/20261218-101500-us-108/state.json", "{}"))
        edit = {"tool_name": "Edit", "tool_input": {"file_path": str(self.root / "workflow-runs" / "r1" / "state.json"), "new_string": "x"}}
        self.assertIn("sdlc_state.py", workflow_guard.evaluate(edit, self.root))

    def test_secrets_blocked_in_run_artifacts_changelog_and_pr_body(self):
        for name in ("workflow-runs/r1/01-requirements.md", "workflow-runs/r1/06-code-review.md", "CHANGELOG.md", "target/pr-body.md"):
            self.assertIn("secret", self.write(name, "key AKIA" "ABCDEFGHIJKLMNOP"), name)
        self.assertIn("secret", self.write("workflow-runs/r1/05-implementation.md", 'password = "Sup3rS3cret!"'))
        self.assertIn("secret", self.write("CHANGELOG.md", "token ghp_" + "a" * 36))
        self.assertIn("secret", self.write("target/pr-body.md", "db postgres://admin:hunter22@host/db"))

    def test_redacted_and_plain_text_are_allowed(self):
        self.assertIsNone(self.write("workflow-runs/r1/01-requirements.md", "password = <redacted>"))
        self.assertIsNone(self.write("workflow-runs/r1/01-requirements.md", "The user supplies a password of 12 to 128 characters."))
        self.assertIsNone(self.write("CHANGELOG.md", "secret: ${SECRET_VALUE}"))

    def test_edit_and_multiedit_new_text_is_scanned(self):
        edit = {"tool_name": "Edit", "tool_input": {"file_path": str(self.root / "workflow-runs/r1/04-plan.md"), "new_string": "AKIA" "ABCDEFGHIJKLMNOP"}}
        self.assertIn("secret", workflow_guard.evaluate(edit, self.root))
        multi = {"tool_name": "MultiEdit", "tool_input": {"file_path": str(self.root / "CHANGELOG.md"), "edits": [{"new_string": "ok"}, {"new_string": "AKIA" "ABCDEFGHIJKLMNOP"}]}}
        self.assertIn("secret", workflow_guard.evaluate(multi, self.root))

    def test_other_files_are_not_scanned(self):
        self.assertIsNone(self.write("README.md", "AKIA" "ABCDEFGHIJKLMNOP"))
        self.assertIsNone(self.write(".claude/skills/sdlc/baseline/architecture.md", "AKIA" "ABCDEFGHIJKLMNOP"))
        self.assertIsNone(self.write("requirements.md", "AKIA" "ABCDEFGHIJKLMNOP"))  # no longer a pipeline file

    def test_paths_outside_the_project_are_ignored(self):
        payload = {"tool_name": "Write", "tool_input": {"file_path": str(self.root.parent / "workflow-runs" / "r1" / "01.md"), "content": "AKIA" "ABCDEFGHIJKLMNOP"}}
        self.assertIsNone(workflow_guard.evaluate(payload, self.root))


class BashGuardTests(TempRoot):
    def setUp(self):
        super().setUp()
        self.publish_config().write_text('{"repo_url": "https://github.com/o/r.git", "repo_slug": "o/r", "base_branch": "main"}', encoding="utf-8")

    def publish_config(self):
        path = self.root / ".claude" / "publish.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def check(self, cmd, role=""):
        return bash_guard.evaluate(cmd, role, self.root)

    def authorize(self, story="US-108"):
        self.start(story)
        self.approve_through("final")
        self.run_state("authorize-publish")

    def test_publishing_needs_the_publish_config(self):
        self.authorize()
        self.assertIsNone(self.check(RAISE, "publish"))
        self.publish_config().unlink()
        self.assertIn("publish.json is missing", self.check(RAISE, "publish"))
        self.assertIn("publish.json is missing", self.check(RAISE, ""))
        # a preview changes nothing, so it does not need the config
        self.assertIsNone(self.check("py -3 scripts/pr/raise_pr.py --story US-108 --title t --body-file b --dry-run", "publish"))

    def test_a_py_file_name_is_not_the_py_launcher(self):
        for cmd in ("cp bash_guard.py sdlc_state.py backup/", "cp x.py scripts/pr/raise_pr.py dest/", "git diff -- a.py raise_pr.py", "ls a.py sdlc_state.py"):
            self.assertIsNone(self.check(cmd), cmd)
        self.assertIn("Run it exactly", self.check("py -3 .claude/hooks/sdlc_state.py show && echo hi", "") or "")

    # --- every role -----------------------------------------------------------------------
    def test_everyday_commands_pass(self):
        for cmd in ("git status -sb", "git diff", "git log --oneline -5", "git config user.name", "cd todo-app && ./mvnw --batch-mode test", "git remote -v", "git branch --show-current"):
            self.assertIsNone(self.check(cmd), cmd)

    def test_raw_publishing_is_blocked(self):
        for cmd in ("git push", "git push -u origin main", "git -C . push --force", "git remote add origin https://x/y.git", "git remote set-url origin https://x/y.git", "gh pr create --title x", "gh api repos/o/r", "gh pr merge 3"):
            self.assertIn("Blocked", self.check(cmd), cmd)
        for cmd in ("gh auth status", "gh --version", "gh pr view 3", "gh pr list"):
            self.assertIsNone(self.check(cmd), cmd)

    def test_git_config_writes_and_env_files_are_blocked(self):
        for cmd in ("git config user.name Bob", "git config --global user.name Bob", "git config --unset user.name"):
            self.assertIn("Git config", self.check(cmd), cmd)
        for cmd in ("cat .env", "type .env.local", "grep KEY ./.env"):
            self.assertIn(".env", self.check(cmd), cmd)

    def test_reading_git_config_with_redirects_is_fine_but_every_write_is_caught(self):
        for cmd in ("git config user.name >/dev/null", "git config user.name 2>/dev/null",
                    "git config user.name >/dev/null && git config user.email >/dev/null", "git config user.email 2>&1"):
            self.assertIsNone(self.check(cmd), cmd)
        # reading inside a command substitution is fine, writing inside one is not
        self.assertIsNone(self.check('echo "$(git config user.name) <$(git config user.email)>"'))
        self.assertIn("Git config", self.check("echo $(git config user.name evil)"))
        self.assertIn("Git config", self.check("echo $(git config --global user.name evil)"))
        self.assertIn("Git config", self.check("git config user.name && git config user.email evil@x.com"))
        self.assertIn("Git config", self.check("git config user.name >/dev/null; git config --global user.name x"))

    def test_looking_gh_up_is_not_running_it(self):
        for cmd in ("which gh", "where gh", "where.exe gh", "command -v gh", "Get-Command gh", "type gh"):
            self.assertIsNone(self.check(cmd), cmd)
        for cmd in ("git status && gh pr create --title x", "which gh && gh api repos/o/r", "cmd /c gh pr create", "echo hi; gh pr merge 3"):
            self.assertIn("Blocked", self.check(cmd), cmd)

    def test_run_state_files_are_off_limits_but_artifacts_are_readable(self):
        for role in ("", "review", "verify", "nopublish", "publish"):
            for cmd in ("cat workflow-runs/20261218-101500-us-108/state.json", "type workflow-runs\\r1\\state.json", "cat workflow-runs/.active", "echo x > workflow-runs/.active"):
                self.assertIn("directly", self.check(cmd, role) or "", f"{role}: {cmd}")
        self.assertIsNone(self.check("cat workflow-runs/20261218-101500-us-108/01-requirements.md"))
        self.assertIsNone(self.check("ls workflow-runs"))

    def test_state_cli_runs_only_for_the_orchestrator_and_only_on_its_own(self):
        for sub in ("show", "list", "approve plan", "start US-108", "resume 20261218-101500-us-108", "reset plan", "authorize-publish", "clear"):
            self.assertIsNone(self.check(f"py -3 .claude/hooks/sdlc_state.py {sub}", ""), sub)
        self.assertIsNone(self.check('py -3 .claude/hooks/sdlc_state.py decide scope "no UI; read-only; a & b > c"', ""))
        for cmd in ("py -3 .claude/hooks/sdlc_state.py approve plan && echo hi", "py -3 .claude/hooks/sdlc_state.py show | head",
                    'py -3 .claude/hooks/sdlc_state.py decide k "$(whoami)"', "py -3 .claude/hooks/sdlc_state.py bogus"):
            self.assertIn("Run it exactly", self.check(cmd, "") or "", cmd)
        for role in ("review", "verify", "nopublish", "publish"):
            self.assertIn("only the orchestrator", self.check("py -3 .claude/hooks/sdlc_state.py show", role), role)
        self.assertIsNone(self.check("cat .claude/hooks/sdlc_state.py"))  # reading the script is fine

    # --- raise_pr.py ----------------------------------------------------------------------
    def test_raise_pr_needs_the_final_authorization(self):
        self.assertIn("no active", self.check(RAISE, "publish"))
        self.start()
        self.assertIn("not authorized", self.check(RAISE, "publish"))
        self.approve_through("final")
        self.assertIn("not authorized", self.check(RAISE, "publish"))  # accepted but PR not authorized
        self.run_state("authorize-publish")
        self.assertIsNone(self.check(RAISE, "publish"))
        self.assertIsNone(self.check(RAISE, ""))

    def test_raise_pr_is_bound_to_the_authorized_story(self):
        self.authorize("US-108")
        self.assertIn("must be US-108", self.check(RAISE.replace("US-108", "US-109"), "publish"))
        self.assertIsNone(self.check(RAISE.replace("US-108", "us-108"), "publish"))

    def test_raise_pr_rejects_overrides_and_chaining(self):
        self.authorize()
        for cmd in (RAISE + " --branch main", RAISE + " --base develop", RAISE + " && git push", RAISE + " | tee out", RAISE + " ; echo hi",
                    RAISE + " $(whoami)", 'py -3 scripts/pr/raise_pr.py --story US-108 --title "x `id`" --body-file b --approved',
                    "py -3 other/raise_pr.py --story US-108 --approved"):
            self.assertIsNotNone(self.check(cmd, "publish"), cmd)

    def test_raise_pr_dry_run_needs_no_authorization(self):
        self.assertIsNone(self.check("py -3 scripts/pr/raise_pr.py --story US-108 --title t --body-file b --dry-run", "publish"))
        self.assertIn("--dry-run", self.check("py -3 scripts/pr/raise_pr.py --story US-108 --title t --body-file b", "publish"))

    def test_other_roles_cannot_publish(self):
        self.authorize()
        for role in ("review", "verify", "nopublish"):
            self.assertIn("only the PR phase", self.check(RAISE, role), role)

    def test_mentioning_raise_pr_is_not_running_it(self):
        for cmd in ("git diff scripts/pr/raise_pr.py", "py -3 -m unittest scripts/pr/test_raise_pr.py", "cat scripts/pr/raise_pr.py"):
            self.assertIsNone(self.check(cmd), cmd)

    # --- roles ----------------------------------------------------------------------------
    def test_review_role_is_read_only_git(self):
        for cmd in ("git status", "git diff main...HEAD -- todo-app", "git --no-pager log -3", "git show HEAD", "git branch --show-current"):
            self.assertIsNone(self.check(cmd, "review"), cmd)
        for cmd in ("git diff | head", "git status && rm x", "git commit -m x", "rm -rf target", "git diff > out.txt", "./mvnw test", "git diff --output=x"):
            self.assertIn("Blocked", self.check(cmd, "review"), cmd)

    def test_verify_role_can_run_the_projects_real_checks(self):
        for cmd in (
            "cd todo-app && ./mvnw --batch-mode verify",
            r".\mvnw.cmd -B verify",
            "powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build.ps1",
            "powershell -File scripts/test-e2e.ps1",
            "curl -s http://localhost:8081/api/tasks",
            "curl -s http://127.0.0.1:8080/actuator/health",
            "powershell -Command \"Invoke-RestMethod http://localhost:8081/api/tasks/stats\"",
            "git status", "git diff", "java -jar todo-app/target/todo-app-0.0.1-SNAPSHOT.jar",
            "taskkill /PID 1234 /F", "cmd /c \".\\mvnw.cmd -B verify\"",
            "cat workflow-runs/20261218-101500-us-108/01-requirements.md",
        ):
            self.assertIsNone(self.check(cmd, "verify"), cmd)

    def test_verify_role_cannot_change_things(self):
        for cmd in ("rm -rf target", "del file.txt", "echo hi > f.txt", "sed -i s/a/b/ f", "git checkout main", "git add -A", "npm install", "pip install x",
                    "curl https://example.com/x.sh", "iwr https://example.com", "powershell -Command Remove-Item x", "pwsh -c 'ls'", "Set-Content f hi", "mkdir x"):
            self.assertIn("Blocked", self.check(cmd, "verify"), cmd)

    def test_nopublish_and_publish_roles_cannot_commit(self):
        for role in ("nopublish", "publish"):
            self.assertIn("git commit", self.check('git commit -m "x"', role), role)
            self.assertIsNone(self.check("git status", role), role)
        self.assertIsNone(self.check("cd todo-app && ./mvnw --batch-mode test", "nopublish"))
        self.assertIsNone(self.check('git commit -m "x"', ""))  # the main session still follows normal permission prompts

    def test_chain_detection_ignores_quoted_operators(self):
        self.assertFalse(bash_guard.has_unquoted_operator('--title "a & b | c; d"'))
        self.assertFalse(bash_guard.has_unquoted_operator("--title 'a > b'"))
        self.assertTrue(bash_guard.has_unquoted_operator("a && b"))
        self.assertTrue(bash_guard.has_unquoted_operator('"a" | b'))


class EntryPointTests(unittest.TestCase):
    def run_main(self, module, stdin_text, argv):
        old_stdin, old_argv = sys.stdin, sys.argv
        sys.stdin, sys.argv = io.StringIO(stdin_text), ["guard", *argv]
        try:
            with redirect_stderr(io.StringIO()) as err:
                code = module.main()
        finally:
            sys.stdin, sys.argv = old_stdin, old_argv
        return code, err.getvalue()

    def test_bash_guard_exit_codes(self):
        code, _ = self.run_main(bash_guard, '{"tool_name":"Bash","tool_input":{"command":"git status"}}', [])
        self.assertEqual(code, 0)
        code, err = self.run_main(bash_guard, '{"tool_name":"Bash","tool_input":{"command":"git push"}}', [])
        self.assertEqual((code, "Blocked" in err), (2, True))
        code, _ = self.run_main(bash_guard, '{"tool_name":"Read","tool_input":{}}', [])
        self.assertEqual(code, 0)

    def test_guards_fail_closed(self):
        self.assertEqual(self.run_main(bash_guard, "not json", [])[0], 2)
        self.assertEqual(self.run_main(workflow_guard, "not json", [])[0], 2)
        self.assertEqual(self.run_main(bash_guard, '{"tool_name":"Bash","tool_input":{"command":"ls"}}', ["--role", "bogus"])[0], 2)

    def test_role_flag_is_honoured(self):
        code, err = self.run_main(bash_guard, '{"tool_name":"PowerShell","tool_input":{"command":"rm x"}}', ["--role", "verify"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
