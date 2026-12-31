---
name: feature-delivery
description: Deliver an explicitly requested feature through scope agreement, implementation, independent reviews, verification, and local closeout.
---

# Feature delivery

## Purpose

Coordinate delivery of one feature from agreed requirements to a verified
local diff. Use this workflow for an explicit delivery request. Once the
scope is approved, continue through the reviews and fixes that scope needs.

## Boundaries

- Read repository rules from their owners. Use the user's approved scope for
  the change and repository contracts for shipped behavior.
- Record the initial working tree before editing. Include staged, unstaged,
  and untracked paths. Preserve existing work. Resolve overlapping edits
  before changing files the user is editing.
- Assign repository edits to the implementer. Keep reviewers read-only and
  independent when separate agent contexts are available and authorized.
- Get explicit authorization for a proposed batch before it writes to an
  external service.
- Leave the diff for review. Keep commits, pushes, pull requests, merges,
  and deployments outside this workflow.

## Delivery workflow

### 1. Confirm scope

If the user names a roadmap step, read it in `specs/roadmap.md`. Use that
step's goal, dependencies, and completion checks to define the scope. Report
any prerequisites that block the step. Keep other milestones outside its scope.
If the step is already done, report its state and confirm any new work before
reopening it.

An explicit request to deliver a clear, approved step authorizes its
implementation. Use the [change questionnaire](../change-questionnaire/SKILL.md)
when a gap or change needs a decision. Inspect the affected code, tests, and
documents. Record the approved scope and a stable reference to it.

- Goal and user-visible behavior
- Observable acceptance criteria and scope limits
- Dependencies, blocking decisions, and required approvals
- Affected contracts and planned updates to owning documents

Start implementation once the user has authorized the work and the blocking
dependencies and decisions are resolved.

### 2. Review the design

Use the [review criteria in feature closeout](../feature-closeout/SKILL.md#preconditions)
to select the checks for this scope. When an architecture decision needs
review, run [architecture impact review](../architecture-impact-review/SKILL.md)
before writing code. Resolve required actions and material risks first. If
the decision changes the approved scope, agree on the new scope and review it.

### 3. Implement the change

- Make the smallest coherent change that meets the agreed requirements.
- Follow the affected instructions, contracts, and developer notes.
- Update the owning documents and replace duplicate rules or values with links.
- Add or revise tests for required behavior and failures.

Classify related work:

- **Required now.** Include fixes necessary for correctness or contract integrity.
- **Small local cleanup.** Include and report low-risk changes that preserve behavior
  and stay within the affected area.
- **Future proposal.** Describe separate work and leave it for a later decision.

### 4. Collect evidence

Build the complete diff against the initial working tree. Include all changes
made for this delivery and exclude pre-existing work. Give each version of the
diff a stable reference. Record which documents changed and why.

- Run [scope verification](../scope-verification/SKILL.md) on the complete diff.
- Confirm which specialist reviews apply to the actual diff. Record a
  reason for each review that does not apply.
- Attach the approved scope and diff references to every check and review.

### 5. Review and resolve findings

Run only the reviews that apply. Use separate read-only contexts and run
independent reviews in parallel when this is available and authorized. Give
each reviewer the approved scope, candidate diff, and available evidence.
Keep the implementer's conclusions out of the review input. Disclose limits
on independence and report a blocker if independent review is required.

Validate findings and fix confirmed issues within scope. Rebuild the diff
and rerun affected checks and reviews after a fix. Carry forward evidence
only when its inputs are unchanged. Record why it still applies to the
updated diff.
Keep acceptance criteria and gate requirements in force. Stop for a decision
when approved behavior must change, an architecture choice needs approval,
a required external write awaits authorization, or required proof is missing.

### 6. Close out

Use [feature closeout](../feature-closeout/SKILL.md) with the final diff,
approved scope, and applicable verdicts. If it returns local actions, make
the fixes and verify the new diff before requesting closeout again.

After closeout passes for a roadmap step, set that step to `Ready for review`
and verify the state edit. Check that the edit changes only the step's state.
When the user accepts the reviewed result, set the step to `Done`. If the
reviewed work has not changed, verify only the state edit.

## Handoff

- Delivered behavior and acceptance evidence
- Important design decisions and contract or documentation updates
- Verification commands, results, and evaluation evidence
- Necessary fixes, small cleanups, and separate follow-up proposals
- Closeout result, limits on review, and remaining risks or decisions
- Suggested commit grouping if it helps the user review the diff
