---
name: product-acceptance-review
description: Review user-visible behavior against approved acceptance criteria and product contracts before feature closeout.
---

# Product acceptance review

## Purpose

Check that the result solves the user problem in the approved scope. Review
without editing files or external systems. Send gaps in test design, check
selection, or evaluation method to the relevant specialist.

## Required context

- The approved scope and observable acceptance criteria
- Product design and affected behavior contracts
- The actual diff and relevant test, runtime, UI, or evaluation evidence

Use the approved scope to decide feature acceptance. Use shipped contracts to
check existing behavior. If these conflict, identify which decision needs
agreement. Return `rejected` if the approved criteria are missing.

## Review method

1. Turn each acceptance criterion into an observable claim.
2. Map each claim to evidence. Use the kind of evidence that can show the result.

   - Automated behavior tests
   - Runtime or API smoke results
   - UI checks
   - Dataset evaluation results
   - Inspection of generated artifacts

3. Check results against product intent and contracts. Check that required
   errors are explicit, actionable, and fail fast where the contract requires.
4. Look for unintended behavior changes and work outside the approved scope.
   Code presence, implementation details, and test counts are not sufficient
   to prove the user-visible result.
5. Require manual evidence when automation cannot show the UI result. Require
   [eval-gate](../eval-gate/SKILL.md) evidence for probabilistic quality claims.

## Output

For each criterion, give the claim, evidence, status, and next action for any
gap. Use one status per claim:

- `met`
- `partial`
- `unmet`
- `unverified`

Report:

- Approved scope and reviewed diff references
- Regressions or unintended scope
- Required manual verification
- Inspected and skipped scope
- Verdict of `accepted`, `accepted_with_notes`, or `rejected`

A partial or unmet criterion, or a material unverified claim, blocks
acceptance. If the user changes a requirement, return to the
[change questionnaire](../change-questionnaire/SKILL.md) and review the new
scope. Replace evidence that the revised scope invalidates.
