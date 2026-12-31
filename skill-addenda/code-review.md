## Local amendments

These amendments come from the local skill build and take precedence over the steps above where they conflict.

### PR targets

When the fixed point is a PR number (`#85`), `HEAD` is the local checkout, not the PR.

**Read the PR**: get its base ref, its head ref, its description, and whether it is cross-repository. When the repo's agent docs say how to read a PR, follow them; otherwise run `gh pr view <n> --json baseRefName,headRefName,body,isCrossRepository`. `fix-review-findings` reads PRs through this paragraph too.

Fetch both branches, and use `git diff origin/<base>...origin/<head>` and `git log origin/<base>..origin/<head>` in place of the diff and log commands in step 1. Skip the untracked-files listing: those files belong to the local checkout, not the PR. Sub-agents read full files at the PR head with `git show origin/<head>:<path>`.

For the spec source, closing keywords in the PR body (`Closes #81`) come first, ahead of commit messages.

### Trial merge

The base can move after the PR branched, and the diff above hides it. For a PR target, once both branches are fetched, merge them without touching any checkout:

```bash
git merge-tree --write-tree --name-only --no-messages origin/<base> origin/<head>
```

Read the exit code:

- **0**: clean.
- **1**: conflict. The first output line is a tree id; the rest are the conflicting files.
- **Anything else**: not checked, with the error as the reason. Git older than 2.38 lacks `--write-tree` and lands here.

A conflict or an unchecked result goes in the report right after the `Reviewed:` line: list the conflicting files, or say the merge wasn't checked and why. Then review as usual.

### Reviewed line

Open the report with this line, before anything else:

```text
Reviewed: <fixed-point>..<head-sha>
```

`<fixed-point>` is the ref the diff was taken against, after any substitution (`origin/<base>` for a PR target). `<head-sha>` is the full SHA of the reviewed head: `git rev-parse HEAD` for a local target, `git rev-parse origin/<head>` for a PR target. `fix-review-findings` compares it against the branch before fixing anything.

### Correctness axis

A change can follow every standard and match the spec and still be wrong: two layers interact badly, or the spec's own numbers don't add up. In step 4, issue a third sub-agent call, **Correctness**, together with the other two. In step 5, present its report under `## Correctness`, after `## Spec`; the rule against merging or reranking covers all three axes, and the summary line counts each.

**Correctness sub-agent prompt** should include:

- Both diff commands and the commit list.
- The path or fetched contents of the spec, when there is one.
- The brief: "Hunt the bugs that no standard and no spec line names. (a) Read every hunk and the function around it, and for each ask what input, state, timing or partial failure makes it wrong. (b) Follow each value the diff sets to everything that depends on it, across files and layers: a timeout against the retries and queue ages around it, a client library's own retries against a write meant to happen once, a permission list against every action that reaches the same data. Work out each layer's worst case. (c) Where the spec fixes a value, check that the outcome the spec states is reachable with it; a spec that contradicts itself is a finding against the spec, labelled as one. Give every finding a failure scenario: the inputs or sequence, then the wrong result. Check each claim about an external service or library against its documentation or source, and label the finding as checked or unchecked."

The _Spec sub-agent test scope_ amendment below binds this sub-agent as it binds Spec. A diff that changes only prose skips this axis; note that in the report.

### Shared standards

Step 3's sources always include the **Coding Style & Engineering Principles** section at the end of this file: paste it into the Standards sub-agent prompt beside the repo's own sources. Where a repo documents a conflicting rule, the repo wins.

### Runtime configuration

When the diff changes runtime configuration (web server or proxy config, Compose files, Dockerfiles, CI workflows), the diff alone hides how requests actually behave. Add to the Spec sub-agent brief: run the changed configuration in an isolated environment (a detached git worktree, uniquely named containers and networks, a free host port), remove everything it creates, and label each finding as verified by running or by reading.

### Stale fixed point

A local branch used as the fixed point may be behind its upstream (the user merged `origin/master` into the feature branch, but never fast-forwarded local `master`). Then the merge-base is the old local tip, and the diff absorbs every upstream change that merge brought in. In step 1, before the resolve check:

1. Run `git fetch` once. If it fails (offline), keep the fixed point as given and say in the report that the upstream comparison was skipped.
2. If the fixed point is a local branch with an upstream (`git rev-parse --abbrev-ref <fixed-point>@{u}` succeeds), count both directions: `behind = git rev-list --count <fixed-point>..<fixed-point>@{u}`, `ahead = git rev-list --count <fixed-point>@{u}..<fixed-point>`.
3. `behind > 0` and `ahead == 0`: use `<fixed-point>@{u}` instead, in both the diff and the log command, and follow the `Reviewed:` line (see _Reviewed line_) with one line naming the substitution and the commit count.
4. `behind > 0` and `ahead > 0`: the branches diverged. Stop and ask the user which ref to review against; don't pick one.
5. Otherwise use the fixed point as given.

### Spec sub-agent test scope

The Spec axis reads code against the spec; it isn't a regression run. Add to the Spec sub-agent brief: don't run the test suite. Run a single test file only when one finding needs an execution result as evidence, and label that finding as verified by running. The full suite's result comes from the issue's acceptance record, and the main thread doesn't rerun it either. The Runtime configuration amendment above still applies as written.

### Acceptance criteria coverage

The diff shows what was added, not what lost its test. A test that still passes can stop proving a requirement when only its input source changes (it once fed module A's real output to module B, and now feeds B a hand-written fixture). Add to the Spec sub-agent brief:

1. Take the acceptance criteria from the spec. If the spec lists none, treat each requirement as a criterion and say so in the report.
2. For each criterion, name the test that proves it at the reviewed head, as `file::test name`. A criterion about a file's text rather than behaviour (a documentation or skill change) is proven by reading that file: write `read <path>`.
3. For every test the diff modifies or deletes, read its version at the merge-base the diff is taken against. Decide which criterion it proved there, then judge by its inputs and assertions whether it still proves that criterion now; a kept name and file is no evidence.
4. Report the mapping as a table under its own heading, with one row per criterion and its proof. Flag two kinds of rows in the table:
   - **manual only**: proven only by a one-off manual test, with no automated test;
   - **lost**: proven by a test this diff modified or deleted, which no longer proves it.

   A criterion left with no proof at all, including a **lost** one that no other test covers, also goes under (a).

This reads tests and doesn't run them: the Spec sub-agent test scope amendment above applies unchanged.

<!-- INCLUDE:shared/coding-style.md -->
