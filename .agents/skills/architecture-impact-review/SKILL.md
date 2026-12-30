---
name: architecture-impact-review
description: Review architectural fit before implementation and verify boundaries, contracts, and deployment after implementation.
---

# Architecture impact review

## Purpose

Decide whether the architecture can support the requirement and whether the
implementation preserves the agreed boundaries. Review without edits to the
repository or external systems.

## Required Context

Read:

- Root and applicable directory instructions
- `DEV_PHILOSOPHY.md`, the knowledge map, and product design
- Affected architecture documents, contracts, and developer notes
- The roadmap for milestone or direction changes

Identify missing contracts and how they limit the review.

## Review Modes

### Pre-implementation

Read the requirement and plan. Check:

- Which component can own each responsibility.
- Which public APIs, contracts, settings, stored data, or deployment steps
  must change.
- Whether module boundaries, entry points, dependency direction, or ownership
  must change.
- Whether an abstraction would take a second responsibility or the current
  design approach limits the change.
- Whether an existing public interface can support the change.

Raise architectural decisions before implementation. Explain alternatives
and trade-offs.

### Post-implementation

Read the actual diff. Check:

- Framework and runtime concerns in core logic, imports of package internals,
  dependencies pointing the wrong way, and unintended coupling.
- Logic outside its owning component, oversized units, and unnecessary
  abstractions or layers.
- Overloaded settings, repeated interpretation, silent fallback, and changes
  to required failures.
- Duplicated contract knowledge and package or workspace changes that lack
  related build context, installation, or deployment updates.

## Documentation Check

Use architecture documents for structure, boundaries, entry points, and
dependencies. Use source files for exact symbols and signatures. Flag facts
copied from source or maintained in several documents. Use the knowledge map
to name the owner and the copies to remove or replace with links.

## Finding Standard

For each finding, give:

- Severity of `blocker`, `should_fix`, or `note`
- Affected path or symbol
- Evidence and the applicable rule or contract
- Recommended fix and its reason

List weak evidence as an open question.

## Verdict

- `block` when a blocker or unresolved `should_fix` remains.
- `pass_with_notes` when only observations remain.
- `pass` when the review finds no issues.

Also state:

- What you checked or skipped
- Whether the architecture fits
- Required design and documentation changes
- Future needs to monitor
