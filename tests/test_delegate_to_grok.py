#!/usr/bin/env python3
"""Unit tests for custom-skills/delegate-to-grok/scripts/delegate.py."""

import importlib.util
import io
import json
import subprocess
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = (
    REPO_ROOT / "custom-skills" / "delegate-to-grok" / "scripts" / "delegate.py"
)


def load_delegate_module():
    spec = importlib.util.spec_from_file_location("delegate", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


delegate = load_delegate_module()


class FakeRunner:
    def __init__(self, returncode=0, stdout="", stderr="", raises=None):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.raises = raises
        self.calls = []

    def __call__(self, command, **kwargs):
        self.calls.append((command, kwargs))
        if self.raises is not None:
            raise self.raises
        return subprocess.CompletedProcess(
            command, self.returncode, self.stdout, self.stderr
        )


SUCCESS_STDOUT = json.dumps(
    {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "result": "done",
        "session_id": "s-1",
        "num_turns": 3,
        "cwd": "/repo/.grok/worktrees/w1",
    }
)


def run_main(argv, runner, env=None):
    stdout = io.StringIO()
    with redirect_stdout(stdout):
        exit_code = delegate.main(argv, env=env or {}, run=runner)
    return exit_code, json.loads(stdout.getvalue())


class TestDelegateCommand(unittest.TestCase):
    def test_skill_task_runs_grok_headless_with_slash_prompt_in_worktree(self):
        runner = FakeRunner(stdout=SUCCESS_STDOUT)

        run_main(
            ["--cwd", "/repo", "--skill", "implement-spec-without-review", "spec #12"],
            runner,
        )

        command, _ = runner.calls[0]
        self.assertEqual(command[0], "grok")
        prompt = command[command.index("-p") + 1]
        self.assertEqual(prompt, "/implement-spec-without-review spec #12")
        self.assertEqual(command[command.index("--output-format") + 1], "json")
        self.assertEqual(command[command.index("--cwd") + 1], "/repo")
        self.assertIn("--always-approve", command)
        self.assertIn("--worktree", command)
        self.assertIn("--max-turns", command)

    def test_no_worktree_runs_in_cwd_directly(self):
        runner = FakeRunner(stdout=SUCCESS_STDOUT)

        run_main(["--cwd", "/repo", "--no-worktree", "fix typo"], runner)

        command, _ = runner.calls[0]
        self.assertNotIn("--worktree", command)
        self.assertEqual(command[command.index("-p") + 1], "fix typo")

    def test_resume_continues_existing_session(self):
        runner = FakeRunner(stdout=SUCCESS_STDOUT)

        run_main(["--cwd", "/repo", "--resume", "s-1", "now add tests"], runner)

        command, _ = runner.calls[0]
        self.assertEqual(command[command.index("--resume") + 1], "s-1")

    def test_resume_stays_in_previous_worktree_instead_of_opening_new_one(self):
        runner = FakeRunner(stdout=SUCCESS_STDOUT)

        run_main(
            ["--cwd", "/repo/.grok/worktrees/w1", "--resume", "s-1", "continue"],
            runner,
        )

        command, _ = runner.calls[0]
        self.assertNotIn("--worktree", command)
        self.assertEqual(
            command[command.index("--cwd") + 1], "/repo/.grok/worktrees/w1"
        )

    def test_child_process_is_marked_as_delegated(self):
        runner = FakeRunner(stdout=SUCCESS_STDOUT)

        run_main(["--cwd", "/repo", "task"], runner, env={"PATH": "/bin"})

        _, kwargs = runner.calls[0]
        self.assertEqual(kwargs["env"]["SHIRO_DELEGATE_DEPTH"], "1")
        self.assertEqual(kwargs["env"]["PATH"], "/bin")


class TestDelegateResult(unittest.TestCase):
    def test_success_reports_session_and_result(self):
        exit_code, report = run_main(
            ["--cwd", "/repo", "task"], FakeRunner(stdout=SUCCESS_STDOUT)
        )

        self.assertEqual(exit_code, 0)
        self.assertEqual(report["status"], "success")
        self.assertEqual(report["session_id"], "s-1")
        self.assertEqual(report["result"], "done")
        self.assertEqual(report["cwd"], "/repo/.grok/worktrees/w1")

    def test_nonzero_exit_reports_failure_with_error_message(self):
        stdout = json.dumps({"type": "error", "message": "auth expired"})
        exit_code, report = run_main(
            ["--cwd", "/repo", "task"], FakeRunner(returncode=1, stdout=stdout)
        )

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["grok_exit_code"], 1)
        self.assertIn("auth expired", report["error"])

    def test_error_result_with_zero_exit_reports_failure(self):
        stdout = json.dumps(
            {
                "type": "result",
                "subtype": "error_max_turns",
                "is_error": True,
                "session_id": "s-2",
            }
        )
        exit_code, report = run_main(
            ["--cwd", "/repo", "task"], FakeRunner(stdout=stdout)
        )

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["session_id"], "s-2")
        self.assertIn("error_max_turns", report["error"])

    def test_unparseable_output_reports_failure_with_stderr(self):
        exit_code, report = run_main(
            ["--cwd", "/repo", "task"],
            FakeRunner(returncode=1, stdout="panic", stderr="boom"),
        )

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertIn("boom", report["error"])

    def test_non_object_json_output_reports_failure(self):
        exit_code, report = run_main(
            ["--cwd", "/repo", "task"],
            FakeRunner(returncode=1, stdout="null", stderr="boom"),
        )

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertIn("boom", report["error"])

    def test_timeout_reports_timeout(self):
        runner = FakeRunner(raises=subprocess.TimeoutExpired("grok", 5))

        exit_code, report = run_main(
            ["--cwd", "/repo", "--timeout", "5", "task"], runner
        )

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "timeout")
        self.assertEqual(runner.calls[0][1]["timeout"], 5)

    def test_missing_grok_binary_reports_failure(self):
        runner = FakeRunner(raises=FileNotFoundError("grok"))

        exit_code, report = run_main(["--cwd", "/repo", "task"], runner)

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertIn("grok", report["error"])


class TestRecursionGuard(unittest.TestCase):
    def test_delegated_process_refuses_to_delegate_again(self):
        runner = FakeRunner(stdout=SUCCESS_STDOUT)

        exit_code, report = run_main(
            ["--cwd", "/repo", "task"], runner, env={"SHIRO_DELEGATE_DEPTH": "1"}
        )

        self.assertEqual(exit_code, 2)
        self.assertEqual(report["status"], "refused")
        self.assertEqual(runner.calls, [])


if __name__ == "__main__":
    unittest.main()
