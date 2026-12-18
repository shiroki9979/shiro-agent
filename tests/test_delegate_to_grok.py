#!/usr/bin/env python3
"""Unit tests for custom-skills/delegate-to-grok/scripts/delegate.py."""

import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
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


GROK_MODELS_STDOUT = """You are logged in with cursor.com.

Default model: grok-4.7

Available models:
  - default
  * grok-4.7 (default)
  - grok-4.6
"""


HEAD_SHA = "0b4d20b30e8f19cf1394be338eda364c79722447"


class FakeRunner:
    """Answers `grok models` and `git rev-parse`, and records grok runs."""

    def __init__(
        self,
        returncode=0,
        stdout="",
        stderr="",
        raises=None,
        models_stdout=GROK_MODELS_STDOUT,
        git_returncode=0,
    ):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.raises = raises
        self.models_stdout = models_stdout
        self.git_returncode = git_returncode
        self.model_lookups = 0
        self.git_calls = []
        self.calls = []

    def __call__(self, command, env, timeout):
        if command[0] == "git":
            self.git_calls.append(command)
            if self.git_returncode != 0:
                return self.git_returncode, "", "fatal: not a git repository"
            return 0, f"{HEAD_SHA}\n", ""
        if command[1:] == ["models"]:
            self.model_lookups += 1
            return 0, self.models_stdout, ""
        self.calls.append(
            {
                "command": command,
                "env": env,
                "timeout": timeout,
                "stderr_so_far": sys.stderr.getvalue(),
            }
        )
        if self.raises is not None:
            raise self.raises
        return self.returncode, self.stdout, self.stderr

    @property
    def command(self):
        return self.calls[0]["command"]


def grok_result(**overrides):
    # Shape of `grok -p --output-format json` per Grok 2.0.21's headless docs.
    payload = {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "text": "done",
        "result": "done",
        "stopReason": "end_turn",
        "sessionId": "s-1",
        "session_id": "s-1",
        "num_turns": 3,
        "cwd": "/home/u/.grok/worktrees/repo/delegate-1",
    }
    payload.update(overrides)
    return json.dumps(payload)


def flag_value(command, flag):
    prefix = f"{flag}="
    matches = [part[len(prefix) :] for part in command if part.startswith(prefix)]
    if not matches:
        raise AssertionError(f"{flag}=<value> not in {command}")
    return matches[0]


def run_main(argv, runner, env=None):
    exit_code, report, _ = run_main_with_stderr(argv, runner, env)
    return exit_code, report


def run_main_with_stderr(argv, runner, env=None):
    stdout, stderr = io.StringIO(), io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        exit_code = delegate.main(argv, env=env or {}, run=runner)
    return exit_code, json.loads(stdout.getvalue()), stderr.getvalue()


class TestDelegateCommand(unittest.TestCase):
    def test_skill_task_runs_grok_headless_with_slash_prompt(self):
        runner = FakeRunner(stdout=grok_result())

        run_main(
            ["--cwd", "/repo", "--skill", "implement-spec-without-review", "spec #12"],
            runner,
        )

        command = runner.command
        self.assertEqual(command[0], "grok")
        self.assertEqual(
            flag_value(command, "-p"), "/implement-spec-without-review spec #12"
        )
        self.assertEqual(command[command.index("--output-format") + 1], "json")
        self.assertEqual(command[command.index("--cwd") + 1], "/repo")
        self.assertIn("--always-approve", command)
        self.assertIn("--max-turns", command)

    def test_task_starting_with_dash_stays_one_prompt_value(self):
        runner = FakeRunner(stdout=grok_result())

        run_main(["--cwd", "/repo", "-fix the flaky test"], runner)

        self.assertEqual(flag_value(runner.command, "-p"), "-fix the flaky test")

    def test_default_worktree_starts_clean_from_the_current_commit(self):
        runner = FakeRunner(stdout=grok_result())

        _, report = run_main(["--cwd", "/repo", "task"], runner)

        self.assertTrue(
            flag_value(runner.command, "--worktree").startswith("delegate-")
        )
        self.assertEqual(flag_value(runner.command, "--worktree-ref"), HEAD_SHA)
        self.assertEqual(report["base_commit"], HEAD_SHA)
        self.assertEqual(runner.git_calls[0][:3], ["git", "-C", "/repo"])

    def test_cwd_outside_git_reports_failure_without_running_grok(self):
        runner = FakeRunner(stdout=grok_result(), git_returncode=128)

        exit_code, report = run_main(["--cwd", "/tmp/plain", "task"], runner)

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertIn("--no-worktree", report["error"])
        self.assertEqual(runner.calls, [])

    def test_task_after_double_dash_may_look_like_an_option(self):
        for task in ["-fix", "-h"]:
            runner = FakeRunner(stdout=grok_result())

            exit_code, _ = run_main(["--cwd", "/repo", "--", task], runner)

            self.assertEqual(exit_code, 0)
            self.assertEqual(flag_value(runner.command, "-p"), task)

    def test_no_worktree_runs_in_cwd_directly(self):
        runner = FakeRunner(stdout=grok_result())

        _, report = run_main(["--cwd", "/repo", "--no-worktree", "fix typo"], runner)

        self.assertFalse(any(p.startswith("--worktree") for p in runner.command))
        self.assertNotIn("base_commit", report)

    def test_resume_stays_in_previous_worktree_instead_of_opening_new_one(self):
        runner = FakeRunner(stdout=grok_result())

        run_main(
            ["--cwd", "/home/u/.grok/worktrees/repo/w1", "--resume", "s-1", "more"],
            runner,
        )

        command = runner.command
        self.assertEqual(flag_value(command, "--resume"), "s-1")
        self.assertFalse(any(p.startswith("--worktree") for p in command))
        self.assertFalse(any(p.startswith("--session-id") for p in command))

    def test_default_model_comes_from_grok_and_effort_defaults_to_high(self):
        runner = FakeRunner(stdout=grok_result())

        run_main(["--cwd", "/repo", "task"], runner)

        self.assertEqual(flag_value(runner.command, "--model"), "grok-4.7")
        self.assertEqual(flag_value(runner.command, "--reasoning-effort"), "high")

    def test_explicit_model_and_effort_are_used_without_lookup(self):
        runner = FakeRunner(stdout=grok_result())

        run_main(
            ["--cwd", "/repo", "--model", "grok-4.6", "--effort", "low", "task"],
            runner,
        )

        self.assertEqual(flag_value(runner.command, "--model"), "grok-4.6")
        self.assertEqual(flag_value(runner.command, "--reasoning-effort"), "low")
        self.assertEqual(runner.model_lookups, 0)

    def test_unknown_default_model_reports_failure_without_running_grok(self):
        runner = FakeRunner(stdout=grok_result(), models_stdout="Not logged in\n")

        exit_code, report = run_main(["--cwd", "/repo", "task"], runner)

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertIn("--model", report["error"])
        self.assertEqual(runner.calls, [])

    def test_dispatch_is_announced_on_stderr_before_grok_runs(self):
        runner = FakeRunner(stdout=grok_result())

        run_main_with_stderr(["--cwd", "/repo", "task"], runner)

        announcement = json.loads(runner.calls[0]["stderr_so_far"])
        self.assertEqual(announcement["event"], "dispatched")
        self.assertEqual(announcement["model"], "grok-4.7")
        self.assertEqual(announcement["effort"], "high")
        self.assertEqual(
            announcement["session_id"], flag_value(runner.command, "--session-id")
        )
        self.assertEqual(
            announcement["worktree"], flag_value(runner.command, "--worktree")
        )
        self.assertEqual(announcement["base_commit"], HEAD_SHA)

    def test_child_process_is_marked_as_delegated(self):
        runner = FakeRunner(stdout=grok_result())

        run_main(["--cwd", "/repo", "task"], runner, env={"PATH": "/bin"})

        self.assertEqual(runner.calls[0]["env"]["SHIRO_DELEGATE_DEPTH"], "1")
        self.assertEqual(runner.calls[0]["env"]["PATH"], "/bin")


class TestDelegateResult(unittest.TestCase):
    def test_success_reports_session_and_result(self):
        exit_code, report = run_main(
            ["--cwd", "/repo", "task"], FakeRunner(stdout=grok_result())
        )

        self.assertEqual(exit_code, 0)
        self.assertEqual(report["status"], "success")
        self.assertEqual(report["session_id"], "s-1")
        self.assertEqual(report["result"], "done")
        self.assertEqual(report["cwd"], "/home/u/.grok/worktrees/repo/delegate-1")

    def test_report_names_requested_and_actually_used_models(self):
        stdout = grok_result(modelUsage={"grok-4.7": {}, "grok-4.6-mini": {}})

        _, report = run_main(["--cwd", "/repo", "task"], FakeRunner(stdout=stdout))

        self.assertEqual(report["model"], "grok-4.7")
        self.assertEqual(report["effort"], "high")
        self.assertEqual(report["models_used"], ["grok-4.6-mini", "grok-4.7"])

    def test_refusal_with_zero_exit_reports_failure_and_keeps_reply(self):
        stdout = grok_result(stopReason="refusal", result="I can't help with that")

        exit_code, report = run_main(
            ["--cwd", "/repo", "task"], FakeRunner(stdout=stdout)
        )

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertIn("refusal", report["error"])
        self.assertEqual(report["result"], "I can't help with that")

    def test_nonzero_exit_reports_failure_with_error_message(self):
        stdout = json.dumps({"type": "error", "message": "auth expired"})
        exit_code, report = run_main(
            ["--cwd", "/repo", "task"], FakeRunner(returncode=1, stdout=stdout)
        )

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["grok_exit_code"], 1)
        self.assertIn("auth expired", report["error"])

    def test_error_after_session_start_keeps_session_cwd_and_partial_reply(self):
        # Grok's error object carries cwd and partial text but no session id.
        stdout = json.dumps(
            {
                "type": "error",
                "message": "network error",
                "cwd": "/home/u/.grok/worktrees/repo/delegate-1",
                "text": "half done",
            }
        )
        runner = FakeRunner(returncode=1, stdout=stdout)

        _, report = run_main(["--cwd", "/repo", "task"], runner)

        self.assertEqual(report["cwd"], "/home/u/.grok/worktrees/repo/delegate-1")
        self.assertEqual(report["result"], "half done")
        self.assertEqual(
            report["session_id"], flag_value(runner.command, "--session-id")
        )

    def test_turn_limit_with_zero_exit_reports_failure_naming_stop_reason(self):
        # The json format reports an early end as subtype "error", no errors.
        stdout = grok_result(
            subtype="error", is_error=True, stopReason="max_turn_requests"
        )
        exit_code, report = run_main(
            ["--cwd", "/repo", "task"], FakeRunner(stdout=stdout)
        )

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["session_id"], "s-1")
        self.assertIn("max_turn_requests", report["error"])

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

    def test_timeout_reports_where_the_unfinished_work_is(self):
        runner = FakeRunner(raises=subprocess.TimeoutExpired("grok", 5))

        exit_code, report = run_main(
            ["--cwd", "/repo", "--timeout", "5", "task"], runner
        )

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "timeout")
        self.assertEqual(runner.calls[0]["timeout"], 5)
        self.assertEqual(
            report["session_id"], flag_value(runner.command, "--session-id")
        )
        self.assertEqual(report["worktree"], flag_value(runner.command, "--worktree"))

    def test_missing_grok_binary_reports_failure_with_grok_bin_hint(self):
        runner = FakeRunner(raises=FileNotFoundError("grok"))

        exit_code, report = run_main(["--cwd", "/repo", "task"], runner)

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertIn("GROK_BIN", report["error"])

    def test_non_executable_grok_binary_reports_failure(self):
        runner = FakeRunner(raises=PermissionError("Permission denied"))

        exit_code, report = run_main(["--cwd", "/repo", "task"], runner)

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertIn("Permission denied", report["error"])


class TestInvalidArguments(unittest.TestCase):
    def test_missing_task_and_skill_reports_failure_not_refusal(self):
        runner = FakeRunner(stdout=grok_result())

        exit_code, report = run_main(["--cwd", "/repo"], runner)

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(runner.calls, [])

    def test_missing_cwd_reports_failure_not_refusal(self):
        exit_code, report = run_main(["task"], FakeRunner(stdout=grok_result()))

        self.assertEqual(exit_code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertIn("--cwd", report["error"])


class TestRecursionGuard(unittest.TestCase):
    def test_delegated_process_refuses_to_delegate_again(self):
        runner = FakeRunner(stdout=grok_result())

        exit_code, report = run_main(
            ["--cwd", "/repo", "task"], runner, env={"SHIRO_DELEGATE_DEPTH": "1"}
        )

        self.assertEqual(exit_code, 2)
        self.assertEqual(report["status"], "refused")
        self.assertEqual(runner.calls, [])


# A stand-in for grok that starts a long-running tool process and hangs.
# {detach} controls whether the tool leaves grok's process group.
FAKE_GROK_SCRIPT = """
import subprocess, sys, time
child = subprocess.Popen(
    [sys.executable, "-c", "import time; time.sleep(60)"],
    start_new_session={detach},
)
with open(sys.argv[1], "w") as pid_file:
    pid_file.write(str(child.pid))
time.sleep(60)
"""


def process_exists(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return not _is_zombie(pid)


def _is_zombie(pid):
    # Without an init that reaps orphans (e.g. some containers), a killed
    # process lingers as a zombie, which has already stopped running.
    stat = Path(f"/proc/{pid}/stat")
    if not stat.exists():
        return False
    return stat.read_text().rsplit(")", 1)[1].split()[0] == "Z"


def kill_quietly(pid):
    try:
        os.kill(pid, 9)
    except ProcessLookupError:
        pass


class TestTerminationGrace(unittest.TestCase):
    def test_grace_exceeds_the_10s_grok_needs_to_save_its_session(self):
        # Grok's headless docs: wait longer than docker stop's 10 s.
        self.assertGreater(delegate.TERMINATE_GRACE_SECONDS, 10)


@unittest.skipUnless(hasattr(os, "killpg"), "process groups are POSIX-only")
class TestTimeoutStopsSpawnedProcesses(unittest.TestCase):
    def test_timeout_also_terminates_processes_grok_started(self):
        child_pid, _ = self.run_fake_grok_until_timeout(detach=False)

        self.assertFalse(wait_until_gone(child_pid))

    def test_timeout_returns_even_if_a_detached_process_holds_the_output(self):
        original_grace = delegate.TERMINATE_GRACE_SECONDS
        delegate.TERMINATE_GRACE_SECONDS = 0.2
        self.addCleanup(setattr, delegate, "TERMINATE_GRACE_SECONDS", original_grace)

        _, elapsed = self.run_fake_grok_until_timeout(detach=True)

        self.assertLess(elapsed, 10)

    def run_fake_grok_until_timeout(self, detach):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "fake_grok.py"
            script.write_text(FAKE_GROK_SCRIPT.format(detach=detach), encoding="utf-8")
            pid_file = Path(tmp) / "child.pid"
            command = [sys.executable, str(script), str(pid_file)]

            started = time.monotonic()
            with self.assertRaises(subprocess.TimeoutExpired):
                delegate.run_in_process_group(command, dict(os.environ), timeout=1)
            elapsed = time.monotonic() - started

            child_pid = int(pid_file.read_text())
        self.addCleanup(kill_quietly, child_pid)
        return child_pid, elapsed


def wait_until_gone(pid, seconds=3):
    # The orphaned child is reaped by init asynchronously after the signal.
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline and process_exists(pid):
        time.sleep(0.05)
    return process_exists(pid)


if __name__ == "__main__":
    unittest.main()
