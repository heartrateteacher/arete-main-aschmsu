---
name: knowledge-consistency-review
description: Find missing, stale, conflicting, or duplicate repository guidance after a change.
---

# Knowledge consistency review

## Purpose

Keep each repository fact complete, current, and in one place. Inspect the
material and recommend edits. Leave the files as they are.

## Required Context

Read:

- Root instructions, `DEV_PHILOSOPHY.md`, the knowledge map, and product design
- The roadmap when project direction or milestones change
- Affected contracts and architecture
- Applicable developer notes, README files, and directory instructions
- The actual code, configuration, and documentation diff

## Review Method

### Coverage

For each changed fact, record:

- What changed and the file that owns it
- The exact update the owner needs
- Copies to remove or replace with links

Check that all required owners were updated. Check setup and run commands
when their inputs change. Explain when the change needs no documentation
update.

### Ownership

Use the knowledge map. Check for:

- Runtime contracts in README files or developer notes
- Source mechanics in developer notes
- Implementation rationale in product design
- Settled behavior only in the roadmap
- Setup instructions in contracts
- Project rules repeated in skills

### Redundancy

Search for the same fact in different words. Include terms, settings, valid
values, defaults, paths, and lists. Keep the full statement with its owner.

### Consistency

Verify facts against current code and configuration. Check:

- Links and anchors, especially after moves or deletions
- Commands, environment names, and workspace paths
- Public symbols and product terms
- Architecture against the current layout

## Output

Report:

- Reviewed subjects and their owners
- Missing updates, conflicting claims, or duplicate facts
- Broken or risky references
- Exact changes needed
- Scope inspected or skipped

Use one verdict:

- `block` for a missing required contract update, conflicting guidance,
  a rule with several owners, or removal of unique information
- `changes_required` for other required edits
- `consistent` when the reviewed facts agree with their sources
