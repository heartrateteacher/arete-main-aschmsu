# Repository instructions

- For a numbered delivery, read the [roadmap](specs/roadmap.md) and use
  [feature-delivery](.agents/skills/feature-delivery/SKILL.md). Distinguish
  existing behavior from required changes and open decisions. Report unmet
  prerequisites before starting a dependent change.
- Before non-trivial work, read [DEV_PHILOSOPHY.md](DEV_PHILOSOPHY.md),
  [the product design](specs/design.md), affected contracts, and the nearest
  `DEV_NOTES.md`. Read any additional `AGENTS.md` files on the path from the
  repository root to the files you will edit.
- Check the working tree and preserve unrelated edits. Keep the work within
  scope. Ask about decisions that affect the outcome.
- Follow the [knowledge map](specs/README.md). Update the owning file and the
  links or entry points made stale. Keep private agent notes limited to
  references to canonical sources.
- Keep the [roadmap](specs/roadmap.md) aligned with milestones, scope, and
  sequencing. Update [README.md](README.md) commands when entry points, ports,
  package names, scripts, or tools change.
- When a revision changes an earlier assumption, revisit decisions that
  depended on it. Update affected work within scope and flag remaining conflicts.
- Apply the configuration and failure rules in
  [DEV_PHILOSOPHY.md](DEV_PHILOSOPHY.md). Update and verify build context and
  install and build steps when shipped packages or workspace layout change.
- Run checks that cover the changed paths. Find the commands in the applicable
  README or project configuration. Report what passed, what failed, and what
  you could not verify.
- Propose a rule when it can prevent a repeat error. After approval, add it to
  the nearest `AGENTS.md` that covers all affected files. Keep it testable.
- Edit shared skills in `.agents/skills/`. Keep `.claude/skills` and
  `.cursor/skills` as links to that directory.

## Assess proposals and review findings

- Treat requests to consider, assess or review findings as requests for
  analysis. Leave files unchanged unless the user also authorizes edits.
  If the user requests both, separate the approved edits from the review.
- Check each claim against the evidence and the intended behavior. Assess
  the problem and the proposed fix separately. Explain disagreements,
  uncertainty and trade-offs. Recommend action, deferral or no change.
- A review comment alone does not expand the scope of an approved delivery.
  Continue authorized work and flag decisions that need the user's input.

## Arete

- Read the [data rules](specs/contracts/data-handling.md) before working with
  stored data, uploads, AI context, logs or fixtures. Preserve tracked originals.
  Never use historical records for automated tests.
- Check the [startup notes](DEV_NOTES.md) before importing the application.
  Use the [README](README.md) to check which tools are ready. Use uv for the
  first Python environment and subsequent dependency changes.
- Keep setup work separate from product changes. Apply new rules in the
  approved scope. Record unrelated conflicts in their owning documents.
- Read the [AI contract](specs/contracts/ai.md) for model and tool changes.
  Use the [evaluation contract](specs/contracts/evaluation.md) for quality
  changes. Keep unapproved live calls out of checks.
- Keep the Russian interface language. See the [product design](specs/design.md).
  Use [template instructions](templates/AGENTS.md) for inline browser code.

## Language

Use [ASD-STE100 Simplified Technical English](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf)
for new and revised English technical text. This includes code comments and
commit messages.

- Apply the writing rules in Part 1 and the dictionary in Part 2.
- Use short sentences, active voice, and consistent technical terms.
- Use a list for three or more items, cases, or steps. Use numbers when
  sequence matters. Use bullets otherwise.
- Keep code, identifiers, and quotations exact.
- Follow the service contract for the language of runtime text.
