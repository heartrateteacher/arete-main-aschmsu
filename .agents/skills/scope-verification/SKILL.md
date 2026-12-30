---
name: scope-verification
description: Run deterministic checks after implementation or fixes and report their coverage and limits.
---

# Scope verification

## Purpose

Verify the full change and its affected consumers. Use separate reviews for
architecture, documentation, test quality, or AI quality when they require
different evidence.

## Required Context

Read or inspect:

- Applicable instructions, developer notes, and README commands
- Manifests, build files, and test configuration
- Staged, unstaged, and untracked files

## Workflow

### 1. Verify the environment

Check:

- Repository root, working directory, and selected workspace
- Tool versions, test executable, and dependency environment
- Import paths for the package under test
- Required services and runtimes

Report environment blockers without switching environments silently or
recording them as code failures.

### 2. Map changes to checks

Find commands in the README, manifests, build files, and CI. Keep commands
with those sources. Map each changed path to relevant checks:

- Formatting, lint, types, schemas, unit tests, and contract tests.
- Builds for changed packages and consumers, plus runtime or API smoke tests.
- Build context and exclusions, install inputs and order, and artifact builds
  when shipped packaging or workspace layout changes.
- Stale paths and broken links after moves, removals, or documentation edits.

### 3. Run from narrow to broad

Run targeted checks first and then broader checks. Use check modes that keep
files unchanged. Rerun affected checks after a fix. Report any required
check you cannot run, even if it is expensive.

### 4. Check coverage of the change

Confirm each changed path has a check or a reason that none applies. Verify
that lockfiles and generated changes follow from intended source or
dependency edits.

## Output

Report:

- Environment and changed paths covered by each check
- Exact commands and results
- Skipped checks, reasons, and remaining risk
- Cause of each failure when known

Use one result:

- `verified` when required checks pass
- `incomplete` when required checks could not run
- `failed` when a required check fails
