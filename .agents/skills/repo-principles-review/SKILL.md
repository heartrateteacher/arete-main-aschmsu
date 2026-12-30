---
name: repo-principles-review
description: Audit several areas of a repository against its engineering rules or provide a second review of a change.
---

# Repository principles review

## Purpose

Review the requested scope against the canonical engineering rules. Read the
rules from their owning files. Keep this review read-only. Use existing check
results and leave verification commands to the verification workflow.

## Required Context

Read:

- Root instructions, `DEV_PHILOSOPHY.md`, and product design
- Applicable directory instructions, developer notes, and contracts
- Files or diffs in the requested scope

Report missing sources and leave uncertain rules open until there is evidence.

## Review Method

Check for:

- Silent fallback or degradation that conflicts with required failures.
- Overloaded settings, special values that stand for modes, and repeated
  interpretation after validation.
- Misplaced responsibilities and framework or runtime concerns in core logic.
- Names that conflict with product terms, oversized units, and unnecessary
  abstractions or layers.
- Tests that depend on implementation details.
- Contract facts that drift across code, documentation, tests, prompts, and
  configuration.
- Missing updates to specs, commands, or packaging after behavior, settings,
  or layout changes. Check that install inputs and build context still agree.

## Output

Lead with findings in severity order. For each finding, give:

- Path or symbol
- Evidence and the violated rule
- Recommended correction and its reason

List weak evidence as open questions. End with the review scope, a short
summary, and a verdict without a numeric grade:

- `pass`
- `pass_with_notes`
- `block`

Recommend fallback only if an explicit contract requires it.
