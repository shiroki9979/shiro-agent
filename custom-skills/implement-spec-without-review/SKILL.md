---
name: implement-spec-without-review
description: "Implement the result of /to-spec and /to-tickets in code, leaving the review for later."
disable-model-invocation: true
---

# Implement Spec Without Review

Follow the `implement-spec` process with the finish changed: the work ends **unreviewed**, ready for a review that happens elsewhere.

Read [`../implement-spec/SKILL.md`](../implement-spec/SKILL.md) and follow it, with the overrides below taking precedence wherever they conflict. If that file is missing, stop and report that the `implement-spec` skill was not found; the process comes only from that file.

## Overrides

### Integration worktree

Create the integration branch in a new git worktree, unless the user names another place. Every merge into the integration branch and the full test run happen in that worktree, so the checkout you started in stays as it was. Implementer worktrees are cleaned up as usual; the integration worktree stays for the reviewer.

### Unreviewed finish

The integration branch is finished by the full test run below, in place of the code review and its fix-up implementer subagent. Leave review reports out of every output.

### Unreviewed marking

Every PR this run opens or edits is marked unreviewed from the moment it opens:

- **Title**: prefixed with `[Unreviewed]`, as in `[Unreviewed] Add export command`.
- **Body**: starts with this notice, kept every time the body is rewritten:

  ```markdown
  > [!WARNING]
  > **Unreviewed**: this PR has not been through `/shiro-agent:code-review`. Remove this notice and the `[Unreviewed]` title prefix once that review is done.
  ```

Before the final report, read the PR back and confirm both the title prefix and the notice are present.

### Full test run

Once every ticket is merged into the integration branch, run the project's full test suite on it. Find the command where the project documents it (agent instructions, `Makefile`, CI config). If no documented command exists, skip the run and mark the integration branch **unverified** in the final report.

- **Green**: go on to the hand-off.
- **Red**: start a fix round. One round is: a fresh implementer subagent fixes the failure in its own worktree, pointed at the failing output; a merger subagent merges its work into the integration branch; the full test suite runs again. Allow at most 2 rounds.
- **Still red after round 2**: stop. Skip the hand-off, still clean up the implementer worktrees, and give the final report with the failing tests and the fixes attempted.

### Hand-off

- **Draft PR exists**: rewrite its body to describe the final implementation, keeping the unreviewed notice and the closing references. The PR stays a draft.
- **No draft PR**: push the integration branch. The tickets stay open; comment on each one with the integration branch name.

### Final report

Every run ends with a report naming the integration branch and the integration worktree path, whether it finished green, unverified or red.
