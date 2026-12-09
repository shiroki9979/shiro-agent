---
name: implement-spec-without-review
description: "Implement the result of /to-spec and /to-tickets in code, leaving the review for later."
disable-model-invocation: true
---

# Implement Spec Without Review

Run the `implement-spec` skill with the finish changed: the work ends **unreviewed**, ready for a review that happens elsewhere.

Read [`../implement-spec/SKILL.md`](../implement-spec/SKILL.md) and follow it, with the overrides below taking precedence wherever they conflict. If that file is missing, stop and report that the `implement-spec` skill was not found; the process comes only from that file.

## Overrides

### Integration worktree

Create the integration branch in a new git worktree, unless the user names another place. Every merge into the integration branch and the full test run happen in that worktree, so the checkout you started in stays as it was. Implementer worktrees are cleaned up as usual; the integration worktree stays for the reviewer.

### Unreviewed finish

The integration branch is finished by the full test run below, in place of the code review and its fix-up implementer subagent. Leave review reports out of every output.

### Full test run

Once every ticket is merged into the integration branch, run the project's full test suite on it. Find the command where the project documents it (agent instructions, `Makefile`, CI config).

- **Green**: go on to the hand-off.
- **Red**: dispatch a fresh implementer subagent to make it green, pointing it at the failing output. Allow at most 2 fix rounds. Still red after the second: stop, and report the failing tests and the fixes attempted alongside the final report.

### Hand-off

- **Draft PR exists**: rewrite its body to describe the final implementation, keeping the closing references. The PR stays a draft.
- **No draft PR**: the tickets stay open. Comment on each one with the integration branch name.

### Final report

Every run ends with a report naming the integration branch and the integration worktree path, whether the run finished green or stopped red.
