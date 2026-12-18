---
name: to-spec-and-tickets
description: "Turn the current conversation into a spec and its tickets in one run, published to the project issue tracker."
disable-model-invocation: true
---

# To Spec and Tickets

Run the `to-spec` process, then the `to-tickets` process on the spec it produced, as one run that stops for the user at most once.

Read [`../to-spec/SKILL.md`](../to-spec/SKILL.md) and [`../to-tickets/SKILL.md`](../to-tickets/SKILL.md) and follow them in that order, with the overrides below taking precedence wherever they conflict. If either file is missing, stop and report which skill was not found; the processes come only from those files.

## Overrides

### Tracker mode

Read the issue tracker configuration before drafting anything. If none was provided, stop and tell the user to run `/setup-matt-pocock-skills`. The configuration sets the mode for the whole run:

- **Local mode**: the tracker is Local Markdown (files under `.scratch/`).
- **Remote mode**: every other tracker, GitHub, Linear and custom trackers included.

### Drafts first

Draft the spec, then draft the ticket breakdown from that draft spec, before publishing anything. The draft spec is the source `to-tickets` works from.

### Single checkpoint

This replaces the seam check in `to-spec` and the breakdown quiz in `to-tickets`.

- **Local mode**: no checkpoint. Publish once both drafts are done.
- **Remote mode**: stop once and present, together:
  - the target the issues will be filed into (on GitHub, the repository from `gh repo view --json nameWithOwner`); this also settles the tracker's own check before its first issue
  - the test seams
  - the ticket breakdown, shown as `to-tickets` shows it (title, blocked by, what it delivers)

  Iterate until the user approves all three. When a change to the spec alters the breakdown, redraft the tickets and present them again. Publishing starts only after approval.

### Publishing

1. Publish the spec as `to-spec` does.
2. Publish the tickets as `to-tickets` does, with the published spec as their source:
   - **Remote mode**: each ticket is a sub-issue of the spec issue.
   - **Local mode**: the tickets go under the same `.scratch/<feature-slug>/` as the spec's `spec.md`.

### Partial failure

When publishing fails partway, stop. Everything already published stays as published; go straight to the final report.

### Final report

Every run ends with a report listing:

- the spec's location (issue link or file path)
- each ticket's title, location and blockers
- after a partial failure, the tickets left unpublished and the error that stopped the run
