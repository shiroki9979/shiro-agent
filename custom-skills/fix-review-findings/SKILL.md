---
name: fix-review-findings
description: "Fix the findings of a /code-review report that are worth fixing, with subagents, on the reviewed branch."
disable-model-invocation: true
---

# Fix Review Findings

Turn a `code-review` report into commits on the reviewed branch: triage every finding, fix the ones worth fixing through subagents, and report the rest with reasons. Nothing is pushed; pushing stays the user's call.

Delegate every code change to subagents, each started with a fresh context window. Brief them through context pointers (the finding quoted from the report, file paths, commit SHAs) rather than restating the code.

## 1. Get the report

A `code-review` report opens with `Reviewed: <fixed-point>..<head-sha>`.

- **A report with that line is in this conversation**: use the latest one.
- **No report, or none with that line**: call the Skill tool with `code-review`, passing on the user's argument (a fixed point or a PR number), and use the report it returns.

Done when you hold one report with its `Reviewed:` line.

## 2. Preflight

Stop and ask the user at the first check that fails:

1. **Clean tree**: `git status --porcelain` prints nothing.
2. **Reviewed branch checked out**: for a local fixed point, the branch that was reviewed. For a PR target, run `gh pr view <n> --json headRefName,isCrossRepository`; a cross-repository PR stops here. Otherwise fetch, then switch to the head branch, fast-forwarding it to `origin/<head>`; a local branch that has diverged from `origin/<head>` stops here.
3. **Report still current**: `git rev-parse HEAD` equals the report's `<head-sha>`. When they differ, the branch moved after the review; ask whether to rerun `code-review`.

## 3. Triage

Put every finding of both axes into exactly one bucket. Findings come from the `## Standards` and `## Spec` sections; the acceptance-criteria table is evidence for them, so act on its rows only through the findings that cite them.

- **Fix**:
  - Standards: hard violations of a documented standard.
  - Spec: requirements missing or partial (a), and implemented wrong (c).
- **Judge**: baseline smells. Move one to Fix when its fix stays inside the hunks the diff already touches; otherwise to Skip.
- **Skip**, each with a one-line reason:
  - Spec scope creep (b): the user may have added it on purpose.
  - Findings that need a spec decision to settle.
  - Findings that conflict with a documented repo standard.
  - **Large** missing requirements: ones needing a new public interface or a new file, or a fix you estimate larger than the original diff's change to that file. These go back through the spec-and-tickets flow.

Tag each Fix finding by type: **behaviour** (from the Spec axis) or **standards** (from the Standards axis, judged smells included).

Done when every finding sits in one bucket and every Skip carries its reason. An empty Fix bucket skips to step 8.

## 4. Baseline

Run the project's test and lint commands on the reviewed branch, as the project documents them (agent instructions, `Makefile`, CI config). Record each failing test and lint error: this is the **baseline**. With no documented command, skip the run and mark the result **unverified**.

## 5. Group and fix

Group the Fix findings by file or module so that no two groups touch the same file; groups that would share a file merge into one.

For each group, start an **implementer subagent** in the background, in its own worktree on a new branch created from the reviewed branch's `HEAD`. Each implementer:

- fixes a **behaviour** finding by calling the Skill tool with `tdd`, starting from a test that goes red on the finding;
- fixes a **standards** finding by changing the code directly, with the existing tests as its guard;
- runs the tests covering the files it touched;
- squashes its work into one commit whose message names the findings it fixes, following the repo's commit conventions;
- reports the commit SHA, plus each finding it could not fix and why.

## 6. Merge

As each implementer finishes, a **merger subagent** cherry-picks its commit onto the reviewed branch. Run mergers one at a time. On a conflict the merger resolves it keeping the intent of both sides; when it cannot, it aborts the cherry-pick and the group is **dropped**.

Done when every group is either cherry-picked or dropped.

## 7. Verify

Rerun the baseline commands on the reviewed branch. A failure is **fix-introduced** only when it passed at baseline; baseline failures go to the report unchanged.

- **No fix-introduced failure**: go on to step 8.
- **Fix-introduced failures**: start a fix round. One round is: a fresh implementer, in its own worktree from the reviewed branch's `HEAD`, fixes the failures it is pointed at and squashes to one commit; a merger cherry-picks it; the commands run again. Allow at most 2 rounds.
- **Still failing after round 2**: stop fixing and go on to step 8, reporting the result as **red**.

## 8. Clean up and report

Remove every implementer worktree and its branch.

End with a report:

- the reviewed branch and the `Reviewed:` range;
- each group's commit SHA and the findings it fixes;
- Skip findings with their reasons, and findings an implementer could not fix;
- dropped groups and their findings;
- the verification result: **green**, **red** (with the fix-introduced failures and the fixes attempted) or **unverified**, plus the baseline failures listed apart;
- a reminder that nothing was pushed.
