---
name: feature-closeout
description: Check the final feature diff and its review evidence before handing the work back for local review.
---

# Feature closeout

## Purpose

Confirm that the local changes meet the agreed requirements and are ready
for review. Keep this check read-only. Return missing actions to the
implementer.

## Preconditions

Check the approved scope and final diff. Run scope verification for each
change. Require each specialist verdict only when the change affects its scope.

| Check | When it applies | Result required |
| --- | --- | --- |
| [Scope verification](../scope-verification/SKILL.md) | Every change, with checks for the affected paths | `verified` |
| [Product acceptance](../product-acceptance-review/SKILL.md) | User-visible behavior or acceptance criteria change | `accepted` or `accepted_with_notes` |
| [Architecture impact](../architecture-impact-review/SKILL.md) | Responsibilities, public contracts, dependency boundaries, or the build or deployment design change | `pass` or `pass_with_notes` |
| [Knowledge consistency](../knowledge-consistency-review/SKILL.md) | Repository facts, their ownership, or their references change or need an update | `consistent` |
| [Test quality](../test-quality-review/SKILL.md) | Tests or required behavior change, or a regression risk needs new proof | `adequate` |
| [Eval gate](../eval-gate/SKILL.md) | Probabilistic output quality can change | `pass` |

Record a brief reason for skipping a specialist review. A small internal
refactor can close out with targeted verification when it leaves the
specialist review inputs unchanged.

A note can proceed when no action or material risk remains. Get any user
decision that a note requires. Report a missing or failed required check as
a blocker.

## Repository closeout

1. Confirm that the verdicts and proof cover the approved scope and current
   diff. For reused results, check that the inputs are unchanged and the
   reason for reuse is recorded.
2. Check the latest agreed requirements. If they changed, use the
   [change questionnaire](../change-questionnaire/SKILL.md) again and mark
   affected evidence as stale.
3. Check the knowledge review result when it applies. Return exact actions
   when the diff or documents need a correction.
4. After a correction, require new proof and verdicts for the affected checks
   before resuming closeout. A state-only roadmap update after closeout needs
   documentation checks for that edit.

## Closeout result

Return `delivery_ready` when the required gates pass. Otherwise return
`blocked` and name the action or decision still needed.

Include:

- Approved scope and final reviewed diff
- Required verdicts and evidence, with reasons for skipped reviews
- Skipped scope and remaining risk
- Follow-up decisions or actions, with an owner when known

If the user asks for an external handoff, prepare the exact summary for
approval and report its status separately from local readiness. Use the
appropriate external workflow for an authorized handoff. Keep repository
edits, commits, pushes, pull requests, merges, and deployments outside this
check.
