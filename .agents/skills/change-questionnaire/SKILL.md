---
name: change-questionnaire
description: Inspect project context and ask the questions that clarify a change or new service before planning implementation.
---

# Change questionnaire

## Purpose

Use repository evidence to clarify intent and explain trade-offs. Read the
canonical rules for each review. Keep project rules in their owning files.

## Required Context

Read:

- `AGENTS.md` and applicable directory instructions
- `DEV_PHILOSOPHY.md` and the nearest developer notes
- `specs/README.md`, `specs/design.md`, and affected contracts
- The roadmap for milestone or new-service work
- Affected code and documents, including files, diffs, or errors the user identifies

Report missing contracts or notes when their absence affects the scope.

## Discovery Method

Keep discovery read-only. For narrow work, read and search the affected files.
For work across several components, trace the relevant boundaries and callers
before asking questions.

## Documentation Changes

Use the knowledge map to identify documentation changes. For each changed
fact, give:

- The file that owns it
- The exact edit
- Copies to remove or replace with links

Create a file only if no existing owner fits. Explain when the change needs no
documentation update.

## Clarification First

Start with questions backed by what you found. Use structured multiple-choice
questions when available. Otherwise, ask concise questions in chat. Ask all
questions needed to resolve decisions that affect the work.

Resolve blocking questions before planning. Check what can change:

- Product behavior, user experience, or public interfaces
- Data ownership, persistence, or privacy
- Configuration or failures
- Documentation or contracts
- Tests, evaluations, or other verification
- Build or package layout
- Compatibility

## Pushback And Assumptions

Explain conflicts with product intent, contracts, or engineering rules. Check
fail-fast behavior, layer boundaries, and ownership of repository knowledge.

Always check for fallback or graceful degradation. Apply the no-fallback rule.
If a proposal needs an exception, get explicit approval and record the
exception in the controlling contract or rule before implementation. Apply any
existing exception only when it is explicit and applies to this case.

List important assumptions you rejected. Establish compatibility requirements
from shipped behavior, persisted data, or stable public interfaces.

## Outputs

In the first response, give:

- Context checked
- Areas likely to change
- Conflicts and rejected assumptions, if any
- Questions for the user

After clarification, give:

- Goal and scope
- Affected code and contracts
- Implementation approach, or milestones for a new service
- Tests, evaluations, and verification
- Risks and trade-offs
- Documentation changes and their owners

Start implementation only when the user has expressly authorized it.
