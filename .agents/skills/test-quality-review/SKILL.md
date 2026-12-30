---
name: test-quality-review
description: Review whether tests prove changed behavior and required errors without redundant or brittle checks.
---

# Test quality review

## Purpose

Treat tests as executable specifications. Assess evidence and maintainability.
Use existing verification results and keep the review read-only. Leave test
execution to the verification workflow.

## Required Context

Read:

- Testing principles in `DEV_PHILOSOPHY.md` and affected contracts
- Applicable test instructions and developer notes
- Production and test diffs

## Review Method

- List behaviors and failures from the acceptance criteria and contracts.
  Name the test that proves each one and check it against the test rules.
- Check normal and boundary cases, malformed inputs, unavailable dependencies,
  and fail-fast behavior where applicable.
- Check assertions at the public boundary that owns the behavior. Flag private
  calls, incidental ordering, and framework details used as proof.
- Flag repeated coverage at one layer. Preserve tests at several layers when
  each proves a different contract. Use data-driven tests for several inputs
  that exercise one rule.
- Apply the property-based test and coverage rules in `DEV_PHILOSOPHY.md`.
  Use coverage to find gaps and the contract to decide acceptance.
- Check deterministic tests and dataset evaluation separately. Flag missing
  `eval-gate` evidence when quality depends on probabilistic output.

## Output

Report:

- Requirements and the tests that prove them
- Missing proof and remaining risks
- Brittle or repeated tests, with required fixes separate from optional improvements
- Evidence used and scope inspected or skipped

Use one verdict:

- `block` when changed public behavior, required errors, or a regression fix
  lack proof and the user has granted no exception
- `changes_required` for other required fixes
- `adequate` when the tests provide enough evidence
