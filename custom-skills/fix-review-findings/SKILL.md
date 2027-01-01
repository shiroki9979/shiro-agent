---
name: fix-review-findings
description: "Fix the findings of a /code-review report that are worth fixing, with subagents, on the reviewed branch."
disable-model-invocation: true
---

# Fix Review Findings

Turn a `code-review` report into commits on the reviewed branch: triage every finding, fix the ones worth fixing through subagents, and report the rest with reasons. Nothing is pushed; pushing stays the user's call.

Delegate every code change to subagents, each started with a fresh context window. Brief them through context pointers (the finding quoted from the report, file paths, commit SHAs) rather than restating the code. Applying a finished commit is git work, so you cherry-pick it yourself (step 7).

## 1. Get the report

A report is one of two kinds, and each has a **range**, `<fixed-point>..<head-sha>`:

- **Axis report**, from `shiro-agent:code-review` ([`../code-review/SKILL.md`](../code-review/SKILL.md)): it opens with `Reviewed: <fixed-point>..<head-sha>`, which is its range.
- **Findings list**, from the built-in `/code-review`: one entry per finding (file, line, severity, failure scenario) and no `Reviewed:` line. Its range is the review's target and the head SHA the review read: for a PR, `origin/<base>..<sha>`, with the SHA taken from the review's own commands in this conversation, since the branch may have moved. Take the findings the review reported to the user; the ones it withheld (nits and pre-existing bugs, unless the user asked for them) stay out of every later step.

Pick the report:

- **One or more reports are in this conversation**: use the latest one.
- **No report, or a findings list whose head SHA the conversation doesn't show**: call the Skill tool with `shiro-agent:code-review`, passing on the user's argument (a fixed point or a PR number), and use the report it returns.

Done when you hold one report and its range.

## 2. Preflight

For a PR target, read _PR targets_ and _Trial merge_ in [`../code-review/SKILL.md`](../code-review/SKILL.md) first; the checks below use both. Read the PR as described there and fetch its base and head branches. A cross-repository PR stops here.

The **review worktree** is the git worktree that has the reviewed branch checked out. Everything this skill does to that branch happens there (`git -C <path>`), so every other checkout stays on the branch it is on. Find it with `git worktree list --porcelain`; the checkout you started in counts. When no worktree has the branch, open one outside the existing checkouts: `git worktree add <path> <branch>`, or `git worktree add --track -b <head> <path> origin/<head>` when a PR's head has no local branch yet.

In the review worktree, stop and ask the user at the first check that fails:

1. **Clean tree**: `git status --porcelain` prints nothing.
2. **Up to date** (PR target): `git merge --ff-only origin/<head>` succeeds. It fails when the local branch has diverged.
3. **Report still current**: `git rev-parse HEAD` equals the `<head-sha>` of the report's range. When they differ, the branch moved after the review; ask whether to rerun `code-review`.
4. **Merges into the base** (PR target): the trial merge is clean. On a conflict, name the files and recommend merging the base into the PR branch, then rerunning `code-review`: fixes made now may be undone by that merge. When git is older than 2.38, note the conflict check as skipped for the report and go on; any other error stops here.

Whenever this skill stops to ask, here or in step 4, first remove the review worktree if this run opened it (`git worktree remove --force <path>`, keeping the branch). If the user says to go on anyway, open it again with the first form above (the branch now exists) and continue with the next check or step.

## 3. Triage

Put every finding into exactly one bucket.

- **Axis report**: findings come from its `## Standards` and `## Spec` sections; the acceptance-criteria table is evidence for them, so act on its rows only through the findings that cite them.
- **Findings list**: a finding that quotes a broken documented rule is a Standards finding; every other one is a Correctness finding. Read the spec before triaging them, found the way _Identify the spec source_ and _PR targets_ in [`../code-review/SKILL.md`](../code-review/SKILL.md) find it.

The buckets:

- **Fix**:
  - Standards: hard violations of a documented standard.
  - Spec: requirements missing or partial (a), and implemented wrong (c).
  - Correctness: bugs whose fix leaves every value and behaviour the spec states as it is.
- **Judge**: baseline smells. Move one to Fix when its fix stays inside the hunks the diff already touches; otherwise to Skip.
- **Skip**, each with a one-line reason:
  - Spec scope creep (b): the user may have added it on purpose.
  - Findings that need a spec decision to settle. A Correctness finding is one when the code does what the spec says and the spec's own outcome is what fails. **Split** it when comments or docs misstate the behaviour it describes: correcting that text is a Fix of type standards, and the decision stays here, worded as the choice the user has to make.
  - Findings that conflict with a documented repo standard.
  - **Large** missing requirements: ones needing a new public interface or a new file, or a fix you estimate larger than the original diff's change to that file. These go back through the spec-and-tickets flow.

Tag each Fix finding by type: **behaviour** (Spec and Correctness) or **standards** (Standards, with judged smells and split text corrections).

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

The **baseline commit** is the review worktree's `HEAD` now, before any fix. Note its full SHA: it stays the same through every fix round, while the start commit of step 6 moves.

The **check commands** are the project's test and lint commands, as the project documents them (agent instructions, `Makefile`, CI config). Their failing tests and lint errors at the baseline commit are the **baseline**. With no documented command, skip to step 6 and mark the result **unverified**.

For a PR target, CI may have run some of them on this commit already. Read its results the way the repo's agent docs say; otherwise run:

```bash
gh api --paginate "repos/{owner}/{repo}/commits/<baseline-commit>/check-runs" \
  --jq '.check_runs[] | [.name, .status, .conclusion, .html_url] | @tsv'
```

A check command is **covered by CI** when both hold:

- **Same check**: the CI config shows a job running that command over the same scope, in a step that always runs and fails the job when it fails. A job limited to changed files, a conditional step or `continue-on-error` doesn't qualify.
- **Proven here**: every job running it, all matrix entries and shards included, completed with `success` on the baseline commit. Skipped, cancelled, pending and failed jobs prove nothing.

A covered command has no baseline failures; note its jobs for the report. Run every other check command in the review worktree and record what fails. That is all of them when the target isn't a PR, when CI has no results for the commit, or when the results can't be read (note why for the report).

Done when every check command has a baseline, from CI or from a local run.

## 6. Group and fix

Group the Fix findings by file or module so that no two groups touch the same file; groups that would share a file merge into one.

For each group, start an **implementer subagent** in the background, in its own worktree on a new branch. Its brief carries the **start commit**: the full SHA of the review worktree's `HEAD` when the implementer starts. When a finding offers more than one fix, the brief names the one to make and why the others are out. Each implementer:

- compares `git rev-parse HEAD` with the start commit before anything else, and runs `git reset --hard <start-commit>` when they differ, because worktree tools often branch from the default branch;
- runs the repo's documented worktree setup, if there is one;
- fixes a **behaviour** finding by calling the Skill tool with `tdd`, starting from a test that goes red on the finding;
- fixes a **standards** finding by changing the code directly, with the existing tests as its guard;
- runs the tests covering the files it touched;
- squashes its work into one commit whose message names the findings it fixes, following the repo's commit conventions;
- reports the commit SHA, plus each finding it could not fix and why.

## 7. Merge

As each implementer finishes, cherry-pick its commit onto the reviewed branch yourself, in the review worktree, one commit at a time: `git -C <path> cherry-pick <sha>`. A clean cherry-pick is the whole job.

On a conflict, run `git -C <path> cherry-pick --abort` and hand the commit to a **merger subagent**: it repeats the cherry-pick and resolves the conflict keeping the intent of both sides; when it cannot, it aborts the cherry-pick and the group is **dropped**.

Done when every group is either cherry-picked or dropped.

## 8. Verify

Run every check command in the review worktree, the ones covered by CI included. A failure is **fix-introduced** only when it passed at baseline; baseline failures go to the report unchanged.

CI runs on another machine, so a pass there doesn't show that the check passes on this one. When a command covered by CI fails, first rerun just its failing tests, or the lint command, at the baseline commit. Do it in a **baseline worktree**, opened with `git worktree add --detach <path> <baseline-commit>` and prepared with the repo's documented worktree setup, if there is one; keep it for later rounds. Judge each failure by that rerun:

- **Fails there too**: add it to the baseline, as a failure of this machine.
- **Passes there, or the test doesn't exist there**: fix-introduced.

Then act on the fix-introduced failures:

- **No fix-introduced failure**: go on to step 9.
- **Fix-introduced failures**: start a fix round. One round is: a fresh implementer, set up as in step 6 with the review worktree's current `HEAD` (cherry-picks included) as its start commit, fixes the failures it is pointed at and squashes to one commit; the commit is cherry-picked as in step 7; the check commands run again and their failures are judged as above. Allow at most 2 rounds.
- **Still failing after round 2**: stop fixing and go on to step 9, reporting the result as **red**.

## 9. Clean up and report

Remove every implementer worktree and its branch (`git branch -D`: a cherry-pick gets a new SHA, so git sees the branch as unmerged), and the baseline worktree if step 8 opened one. If this run opened the review worktree, remove it too with `git worktree remove --force <path>`, keeping its branch: the fixes are committed there.

End with a report:

- the reviewed branch and the report's range;
- each group's commit SHA and the findings it fixes;
- Skip findings with their reasons, and findings an implementer could not fix;
- dropped groups and their findings;
- the verification result: **green**, **red** (with the fix-introduced failures and the fixes attempted) or **unverified**, plus the baseline failures listed apart;
- where the baseline came from: the check commands covered by CI with their jobs, the ones run locally, and why CI results couldn't be read, if they couldn't;
- the conflict check with the base, when it was skipped, and why;
- a reminder that nothing was pushed.
