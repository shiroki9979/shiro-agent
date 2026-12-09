---
name: implement-spec-without-review
description: "Implement the result of /to-spec and /to-tickets in code, leaving the review for later."
disable-model-invocation: true
---

# Implement Spec Without Review

Run the `implement-spec` skill with the finish changed: the work ends **unreviewed**, ready for a review that happens elsewhere.

Read [`../implement-spec/SKILL.md`](../implement-spec/SKILL.md) and follow it, with the overrides below taking precedence wherever they conflict. If that file is missing, stop and report that the `implement-spec` skill was not found; the process comes only from that file.

## Overrides

### Unreviewed finish

The integration branch is finished by the full test run below, in place of the code review and its fix-up implementer subagent. Leave review reports out of every output.

### Full test run

Once every ticket is merged into the integration branch, run the project's full test suite on it. Find the command where the project documents it (agent instructions, `Makefile`, CI config).

- **Green**: go on to the hand-off.
- **Red**: dispatch a fresh implementer subagent to make it green, pointing it at the failing output. Allow at most 2 fix rounds. Still red after the second: stop, and report the failing tests and the fixes attempted.

### Hand-off

- **Draft PR exists**: rewrite its body to describe the final implementation, keeping the closing references. The PR stays a draft.
- **No draft PR**: the tickets stay open. Comment on each one with the integration branch name, then report the integration branch.
