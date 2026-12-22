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

For a PR target, read _PR targets_ and _Trial merge_ in [`../code-review/SKILL.md`](../code-review/SKILL.md) first; the checks below use both. Read the PR as described there and fetch its base and head branches. A cross-repository PR stops here.

The **review worktree** is the git worktree that has the reviewed branch checked out. Everything this skill does to that branch happens there (`git -C <path>`), so every other checkout stays on the branch it is on. Find it with `git worktree list --porcelain`; the checkout you started in counts. When no worktree has the branch, open one outside the existing checkouts: `git worktree add <path> <branch>`, or `git worktree add --track -b <head> <path> origin/<head>` when a PR's head has no local branch yet.

In the review worktree, stop and ask the user at the first check that fails:

1. **Clean tree**: `git status --porcelain` prints nothing.
2. **Up to date** (PR target): `git merge --ff-only origin/<head>` succeeds. It fails when the local branch has diverged.
3. **Report still current**: `git rev-parse HEAD` equals the report's `<head-sha>`. When they differ, the branch moved after the review; ask whether to rerun `code-review`.
4. **Merges into the base** (PR target): the trial merge is clean. On a conflict, name the files and recommend merging the base into the PR branch, then rerunning `code-review`: fixes made now may be undone by that merge. When git is older than 2.38, note the conflict check as skipped for the report and go on; any other error stops here.

Whenever this skill stops to ask, here or in step 4, first remove the review worktree if this run opened it (`git worktree remove --force <path>`, keeping the branch). If the user says to go on anyway, open it again with the first form above (the branch now exists) and continue with the next check or step.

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

Done when every finding sits in one bucket and every Skip carries its reason. An empty Fix bucket skips to step 9.

## 4. Check the fixes against the base

For a local fixed point, go on to step 5.

A clean trial merge only rules out text conflicts: a base that deleted or rewrote a module the fixes rely on still merges cleanly. In the review worktree, list what the base changed since the PR branched:

```bash
git diff --name-only --no-renames HEAD...origin/<base>
```

Compare that list with every file the Fix findings will change and every module those files directly depend on. On any overlap, stop and ask the user: name the overlapping files and what the base changed in them, and recommend merging the base into the PR branch, then rerunning `code-review`.

Done when every Fix file and its direct dependencies have been compared.

## 5. Baseline

If this run opened the review worktree, run the repo's documented worktree setup in it first, if there is one.

Run the project's test and lint commands in the review worktree, as the project documents them (agent instructions, `Makefile`, CI config). Record each failing test and lint error: this is the **baseline**. With no documented command, skip the run and mark the result **unverified**.

## 6. Group and fix

Group the Fix findings by file or module so that no two groups touch the same file; groups that would share a file merge into one.

For each group, start an **implementer subagent** in the background, in its own worktree on a new branch. Its brief carries the **start commit**: the full SHA of the review worktree's `HEAD` when the implementer starts. Each implementer:

- compares `git rev-parse HEAD` with the start commit before anything else, and runs `git reset --hard <start-commit>` when they differ, because worktree tools often branch from the default branch;
- runs the repo's documented worktree setup, if there is one;
- fixes a **behaviour** finding by calling the Skill tool with `tdd`, starting from a test that goes red on the finding;
- fixes a **standards** finding by changing the code directly, with the existing tests as its guard;
- runs the tests covering the files it touched;
- squashes its work into one commit whose message names the findings it fixes, following the repo's commit conventions;
- reports the commit SHA, plus each finding it could not fix and why.

## 7. Merge

As each implementer finishes, a **merger subagent** cherry-picks its commit onto the reviewed branch, in the review worktree. Run mergers one at a time. On a conflict the merger resolves it keeping the intent of both sides; when it cannot, it aborts the cherry-pick and the group is **dropped**.

Done when every group is either cherry-picked or dropped.

## 8. Verify

Rerun the baseline commands in the review worktree. A failure is **fix-introduced** only when it passed at baseline; baseline failures go to the report unchanged.

- **No fix-introduced failure**: go on to step 9.
- **Fix-introduced failures**: start a fix round. One round is: a fresh implementer, set up as in step 6 with the review worktree's current `HEAD` (cherry-picks included) as its start commit, fixes the failures it is pointed at and squashes to one commit; a merger cherry-picks it; the commands run again. Allow at most 2 rounds.
- **Still failing after round 2**: stop fixing and go on to step 9, reporting the result as **red**.

## 9. Clean up and report

Remove every implementer worktree and its branch (`git branch -D`: a cherry-pick gets a new SHA, so git sees the branch as unmerged). If this run opened the review worktree, remove it too with `git worktree remove --force <path>`, keeping its branch: the fixes are committed there.

End with a report:

- the reviewed branch and the `Reviewed:` range;
- each group's commit SHA and the findings it fixes;
- Skip findings with their reasons, and findings an implementer could not fix;
- dropped groups and their findings;
- the verification result: **green**, **red** (with the fix-introduced failures and the fixes attempted) or **unverified**, plus the baseline failures listed apart;
- the conflict check with the base, when it was skipped, and why;
- a reminder that nothing was pushed.
