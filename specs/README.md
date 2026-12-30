# Arete knowledge map

## 1. Canonical owners

| Question | Owner |
| --- | --- |
| What does Arete do, for whom and in what language? | [Product design](design.md) |
| What is the next delivery? Which choices are open? | [Roadmap](roadmap.md) |
| What runs today and where do requests go? | [Application overview](architecture/overview.md) |
| Why keep, upgrade or replace a component? | [Stack decisions](architecture/decisions.md) |
| What must a caller observe? Which data and settings are allowed? | [Contract index](contracts/README.md) |
| How do we measure AI quality? | [Evaluation contract](contracts/evaluation.md) |
| How do I set up, run, test, build and deploy? | [Project README](../README.md) |
| What caused an implementation problem? | Nearest [developer notes](../DEV_NOTES.md) |
| What are the exact signatures, queries and pins? | [Application code](../app/), [database definitions](../app/db.py) and [dependency input](../requirements.txt) |

## 2. Agent entry points

Read the [root instructions](../AGENTS.md) and [engineering principles](../DEV_PHILOSOPHY.md).
Apply the directory rules in [app](../app/AGENTS.md), [templates](../templates/AGENTS.md),
[static](../static/AGENTS.md), [tests](../tests/AGENTS.md) and [specs](AGENTS.md) as applicable.

| Work | Shared skills |
| --- | --- |
| Clarify and design | [Change questionnaire](../.agents/skills/change-questionnaire/SKILL.md), [architecture impact](../.agents/skills/architecture-impact-review/SKILL.md) |
| Implement one step | [Feature delivery](../.agents/skills/feature-delivery/SKILL.md) |
| Verify evidence | [Scope verification](../.agents/skills/scope-verification/SKILL.md), [test quality](../.agents/skills/test-quality-review/SKILL.md), [evaluation gate](../.agents/skills/eval-gate/SKILL.md) |
| Review outcomes | [Product acceptance](../.agents/skills/product-acceptance-review/SKILL.md), [knowledge consistency](../.agents/skills/knowledge-consistency-review/SKILL.md), [repository principles](../.agents/skills/repo-principles-review/SKILL.md) |
| Finish work | [Feature closeout](../.agents/skills/feature-closeout/SKILL.md), [commit message](../.agents/skills/create-commit-message/SKILL.md) |

## 3. Maintenance

Update the owner and repair incoming links in the same change. Put exact code details in source.
Keep acceptance checks and pending choices in the roadmap. Once a choice is settled, move its
lasting rule to the contract or design. Distinguish observed behavior, required changes and proposals.
Treat [historical notes](../misc/) as evidence only.
