#!/usr/bin/env python3
"""Delegate one task to the xAI Grok Build CLI in headless mode.

Prints a single JSON report on stdout; exits 0 on success, 1 on failure,
2 when refused by the recursion guard.
"""

import argparse
import json
import os
import subprocess
import sys

DEPTH_ENV = "SHIRO_DELEGATE_DEPTH"
GROK_BIN_ENV = "GROK_BIN"
DEFAULT_MAX_TURNS = 200
DEFAULT_TIMEOUT_SECONDS = 3600
EXIT_SUCCESS = 0
EXIT_FAILURE = 1
EXIT_REFUSED = 2


def main(argv=None, env=None, run=subprocess.run):
    env = dict(env) if env is not None else dict(os.environ)
    args = _parse_args(argv)
    if env.get(DEPTH_ENV):
        return _emit(_refused_report())
    command = build_command(args, grok_bin=env.get(GROK_BIN_ENV, "grok"))
    report = _run_grok(command, env, args.timeout, run)
    return _emit(report)


def build_command(args, grok_bin):
    command = [
        grok_bin,
        "-p",
        _build_prompt(args.skill, args.task),
        "--output-format",
        "json",
        "--cwd",
        args.cwd,
        "--always-approve",
        "--max-turns",
        str(args.max_turns),
        "--no-auto-update",
    ]
    if args.resume:
        # A resumed session continues in the worktree it already has; a new
        # worktree would start from HEAD without its uncommitted changes.
        command += ["--resume", args.resume]
    elif not args.no_worktree:
        command.append("--worktree")
    return command


def _build_prompt(skill, task):
    if not skill:
        return task
    return f"/{skill} {task}".rstrip()


def _run_grok(command, env, timeout, run):
    child_env = {**env, DEPTH_ENV: "1"}
    try:
        completed = run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=child_env,
        )
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "error": f"grok exceeded {timeout}s"}
    except FileNotFoundError:
        return _failure(
            None,
            f"grok executable not found: {command[0]!r}; "
            f"set {GROK_BIN_ENV} to its absolute path",
        )
    return parse_result(completed.returncode, completed.stdout, completed.stderr)


def parse_result(exit_code, stdout, stderr):
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError:
        return _unparseable(exit_code, stderr)
    if not isinstance(payload, dict):
        return _unparseable(exit_code, stderr)
    if exit_code != 0 or _is_error_payload(payload):
        report = _failure(exit_code, _describe_error(payload, stderr))
        report["session_id"] = payload.get("session_id")
        return report
    return {
        "status": "success",
        "grok_exit_code": exit_code,
        "session_id": payload.get("session_id"),
        "cwd": payload.get("cwd"),
        "num_turns": payload.get("num_turns"),
        "result": payload.get("result"),
    }


def _is_error_payload(payload):
    return payload.get("type") == "error" or payload.get("is_error") is True


def _describe_error(payload, stderr):
    detail = payload.get("message") or payload.get("error") or payload.get("subtype")
    return f"{detail or 'unknown grok error'}; stderr: {stderr.strip()}"


def _unparseable(exit_code, stderr):
    return _failure(exit_code, f"unparseable grok output; stderr: {stderr.strip()}")


def _failure(exit_code, error):
    return {"status": "failed", "grok_exit_code": exit_code, "error": error}


def _refused_report():
    return {
        "status": "refused",
        "error": f"{DEPTH_ENV} is set: already running inside a delegated agent",
    }


def _emit(report):
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return {
        "success": EXIT_SUCCESS,
        "refused": EXIT_REFUSED,
    }.get(report["status"], EXIT_FAILURE)


def _parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", nargs="?", default="", help="Task text for Grok")
    parser.add_argument("--cwd", required=True, help="Repository to work in")
    parser.add_argument("--skill", help="Grok skill to invoke as /<skill>")
    parser.add_argument("--resume", help="Session id to continue")
    parser.add_argument(
        "--no-worktree",
        action="store_true",
        help="Work in --cwd directly instead of a new git worktree",
    )
    parser.add_argument("--max-turns", type=int, default=DEFAULT_MAX_TURNS)
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    args = parser.parse_args(argv)
    if not args.task and not args.skill:
        parser.error("give a task, a --skill, or both")
    return args


if __name__ == "__main__":
    sys.exit(main())
