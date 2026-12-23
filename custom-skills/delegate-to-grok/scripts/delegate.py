#!/usr/bin/env python3
"""Delegate one task to the xAI Grok Build CLI in headless mode.

Announces the dispatch (model, effort, session, worktree) as one JSON line
on stderr before grok starts, then prints a single JSON report on stdout;
exits 0 on success, 1 on failure (including invalid arguments), 2 when
refused by the recursion guard.

The Grok CLI behavior this script relies on (flags, output format, exit
codes, timeouts) is documented with sources in docs/grok-cli-research.md
of the shiro-agent repository.
"""

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import uuid
from typing import NamedTuple

DEPTH_ENV = "SHIRO_DELEGATE_DEPTH"
GROK_BIN_ENV = "GROK_BIN"
DEFAULT_MAX_TURNS = 200
DEFAULT_TIMEOUT_SECONDS = 3600
# Passed explicitly so the announced effort is the one that runs.
DEFAULT_EFFORT = "high"
MODEL_LOOKUP_TIMEOUT_SECONDS = 60
DEFAULT_MODEL_LINE = re.compile(r"^Default model:\s*(\S+)", re.MULTILINE)
# Grok's headless docs: wait longer than docker stop's 10 s before SIGKILL,
# or the session may not be saved up to its last finished tool call.
TERMINATE_GRACE_SECONDS = 30
GIT_TIMEOUT_SECONDS = 30
SUCCESS_STOP_REASON = "end_turn"
WORKTREE_PREFIX = "delegate-"
WORKTREE_SUFFIX_LENGTH = 8
EXIT_SUCCESS = 0
EXIT_FAILURE = 1
EXIT_REFUSED = 2


class Dispatch(NamedTuple):
    session_id: str
    worktree: str | None
    base_commit: str | None
    model: str
    effort: str


class UsageError(Exception):
    pass


class DispatchError(Exception):
    pass


def main(argv=None, env=None, run=None):
    env = dict(env) if env is not None else dict(os.environ)
    run = run or run_in_process_group
    try:
        args = _parse_args(argv)
    except UsageError as error:
        return _emit(_failure(None, f"invalid arguments: {error}"))
    if env.get(DEPTH_ENV):
        return _emit(_refused_report())
    return _emit(_delegate(args, env, run))


def _delegate(args, env, run):
    grok_bin = env.get(GROK_BIN_ENV, "grok")
    child_env = {**env, DEPTH_ENV: "1"}
    try:
        model = args.model or lookup_default_model(grok_bin, child_env, run)
        base_commit = (
            resolve_base_commit(args.cwd, child_env, run)
            if _opens_worktree(args)
            else None
        )
    except DispatchError as error:
        return _failure(None, str(error))
    dispatch = plan_dispatch(args, model, base_commit)
    _announce(dispatch)
    command = build_command(args, dispatch, grok_bin)
    return _run_grok(command, dispatch, child_env, args.timeout, run)


def lookup_default_model(grok_bin, env, run):
    """Read the account's default model from `grok models`."""
    try:
        _, stdout, _ = run([grok_bin, "models"], env, MODEL_LOOKUP_TIMEOUT_SECONDS)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise DispatchError(_model_lookup_error(error)) from error
    match = DEFAULT_MODEL_LINE.search(stdout)
    if match is None:
        raise DispatchError(_model_lookup_error("no 'Default model:' line"))
    return match.group(1)


def _model_lookup_error(reason):
    return f"cannot determine grok's default model ({reason}); pass --model"


def _opens_worktree(args):
    return not args.resume and not args.no_worktree


def resolve_base_commit(cwd, env, run):
    """Pin the new worktree to the commit checked out now.

    The cleanup check compares the worktree against this commit; a branch
    grok creates there would hide its commits from a branch-based check.
    """
    command = ["git", "-C", cwd, "rev-parse", "HEAD"]
    try:
        exit_code, stdout, stderr = run(command, env, GIT_TIMEOUT_SECONDS)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise DispatchError(_base_commit_error(cwd, error)) from error
    if exit_code != 0:
        raise DispatchError(_base_commit_error(cwd, stderr.strip()))
    return stdout.strip()


def _base_commit_error(cwd, reason):
    return (
        f"cannot read the HEAD commit of {cwd!r} ({reason}); a worktree needs "
        "a git repository with at least one commit, otherwise pass --no-worktree"
    )


def plan_dispatch(args, model, base_commit):
    effort = args.effort or DEFAULT_EFFORT
    if args.resume:
        return Dispatch(args.resume, None, None, model, effort)
    worktree = _new_worktree_name() if base_commit else None
    return Dispatch(str(uuid.uuid4()), worktree, base_commit, model, effort)


def _announce(dispatch):
    announcement = {"event": "dispatched", **dispatch._asdict()}
    print(json.dumps(announcement, ensure_ascii=False), file=sys.stderr, flush=True)


def _new_worktree_name():
    return f"{WORKTREE_PREFIX}{uuid.uuid4().hex[:WORKTREE_SUFFIX_LENGTH]}"


def build_command(args, dispatch, grok_bin):
    # `-p=<prompt>`: `-p` takes an optional value, so a prompt starting with
    # "-" would otherwise be parsed as grok flags.
    command = [
        grok_bin,
        f"-p={_build_prompt(args.skill, args.task)}",
        "--output-format",
        "json",
        "--cwd",
        args.cwd,
        "--always-approve",
        "--max-turns",
        str(args.max_turns),
        "--no-auto-update",
        f"--model={dispatch.model}",
        f"--reasoning-effort={dispatch.effort}",
    ]
    return command + _session_flags(args.resume, dispatch)


def _session_flags(resume, session):
    if resume:
        # A resumed session continues where it ran; `--worktree` would open
        # a new worktree without the session's uncommitted changes.
        return [f"--resume={resume}"]
    # A preset id keeps the session resumable even when grok's error output
    # or a timeout leaves no id to read back.
    flags = [f"--session-id={session.session_id}"]
    if session.worktree:
        # Without a ref grok copies the checkout's uncommitted changes, which
        # would mix them into the diff the caller reviews as grok's work.
        flags += [
            f"--worktree={session.worktree}",
            f"--worktree-ref={session.base_commit}",
        ]
    return flags


def _build_prompt(skill, task):
    if not skill:
        return task
    return f"/{skill} {task}".rstrip()


def _run_grok(command, dispatch, env, timeout, run):
    try:
        exit_code, stdout, stderr = run(command, env, timeout)
    except subprocess.TimeoutExpired:
        report = {
            "status": "timeout",
            "error": f"grok exceeded {timeout}s and was terminated",
        }
    except OSError as error:
        report = _failure(
            None,
            f"cannot run grok {command[0]!r}: {error}; "
            f"set {GROK_BIN_ENV} to the absolute path of an executable grok",
        )
    else:
        report = parse_result(exit_code, stdout, stderr)
    return _with_dispatch(report, dispatch)


def run_in_process_group(command, env, timeout):
    """Run command in its own process group so a timeout also stops its tools."""
    with subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        start_new_session=True,
    ) as process:
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            _terminate_group(process)
            raise
    return process.returncode, stdout, stderr


def _terminate_group(process):
    # SIGTERM first: grok handles it and exits 143 after cleaning up.
    _signal_group(process, signal.SIGTERM)
    try:
        process.communicate(timeout=TERMINATE_GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        _signal_group(process, getattr(signal, "SIGKILL", signal.SIGTERM))
        # wait(), not communicate(): a process that left the group may still
        # hold the pipes open, and reading them would block indefinitely.
        process.wait()


def _signal_group(process, signum):
    if not hasattr(os, "killpg"):
        process.kill()
        return
    try:
        os.killpg(process.pid, signum)
    except ProcessLookupError:
        pass


def parse_result(exit_code, stdout, stderr):
    payload = _load_payload(stdout)
    if payload is None:
        return _failure(exit_code, f"unparseable grok output; stderr: {stderr.strip()}")
    error = _find_error(exit_code, payload)
    report = {
        "status": "failed" if error else "success",
        "grok_exit_code": exit_code,
        "session_id": payload.get("sessionId") or payload.get("session_id"),
        "cwd": payload.get("cwd"),
        "num_turns": payload.get("num_turns"),
        "result": payload.get("result") or payload.get("text"),
        "models_used": sorted(payload.get("modelUsage") or {}),
    }
    if error:
        report["error"] = f"{error}; stderr: {stderr.strip()}"
    return report


def _load_payload(stdout):
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError:
        return None
    return payload if isinstance(payload, dict) else None


def _find_error(exit_code, payload):
    if exit_code != 0 or _is_error_payload(payload):
        return _describe_error(exit_code, payload)
    stop_reason = _stop_reason(payload)
    if stop_reason != SUCCESS_STOP_REASON:
        # Grok's docs: treat an unrecognized stop reason as not a success.
        return f"grok stopped with {stop_reason!r}, not {SUCCESS_STOP_REASON!r}"
    return None


def _describe_error(exit_code, payload):
    detail = payload.get("message") or payload.get("error")
    if detail:
        return detail
    # An early end (turn limit, cancel, hook) is only subtype "error" in the
    # json format; the stop reason is what tells them apart.
    summary = payload.get("subtype") or f"grok exited with code {exit_code}"
    stop_reason = _stop_reason(payload)
    return f"{summary} (stopReason {stop_reason!r})" if stop_reason else summary


def _stop_reason(payload):
    return payload.get("stopReason") or payload.get("stop_reason")


def _is_error_payload(payload):
    return payload.get("type") == "error" or payload.get("is_error") is True


def _with_dispatch(report, dispatch):
    report["session_id"] = report.get("session_id") or dispatch.session_id
    report["model"] = dispatch.model
    report["effort"] = dispatch.effort
    if dispatch.worktree:
        report["worktree"] = dispatch.worktree
        report["base_commit"] = dispatch.base_commit
    return report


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


class _ReportingParser(argparse.ArgumentParser):
    # argparse exits 2 on bad arguments, the code reserved for "refused";
    # raising lets main() report it as a failure instead.
    def error(self, message):
        raise UsageError(message)


def _parse_args(argv):
    parser = _ReportingParser(description=__doc__)
    parser.add_argument("task", nargs="?", default="", help="Task text for Grok")
    parser.add_argument("--cwd", required=True, help="Repository to work in")
    parser.add_argument("--skill", help="Grok skill to invoke as /<skill>")
    parser.add_argument("--resume", help="Session id to continue")
    parser.add_argument(
        "--model", help="Grok model id; defaults to the account's default model"
    )
    parser.add_argument(
        "--effort", help=f"Reasoning effort; defaults to {DEFAULT_EFFORT}"
    )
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
