# AI evaluation

## 1. Evidence levels

The application has no automated evaluation baseline yet. Choose evidence by the effect
of the change. Separate independent changes when they need different evidence.

### Deterministic compatibility

Use synthetic records and a controlled provider. Compare the effective model ID, parameters,
messages, tools and response handling at the provider boundary. Check permissions, redaction,
structured results, draft protection and retry limits where relevant. These tests are sufficient
for an equivalent configuration move, an equivalent adapter or a logging-only change.
Run them locally without credentials or live model calls.

### Educational quality

Apply the [evaluation gate](../../.agents/skills/eval-gate/SKILL.md) when a change can affect
probabilistic output. Examples include different prompts, models, generation values, student
context or retrieved references. A request test proves what was sent. It cannot establish
the quality of the answer.

Compare the real workflow on a fixed, versioned synthetic dataset. Keep scoring independent
of the implementation. Use reviewed answers where possible. Ask a teacher to review ambiguous
mathematics or grading disagreements. Obtain approval for live calls, cost limits and external writes.

If the original provider or model is unavailable, report the missing comparison and request
a decision on an alternative baseline before accepting the quality change. Continue independent
work. Never send private records to reproduce an earlier request.

## 2. Cases and measurements

| Case | Check |
| --- | --- |
| Generate and edit material | Task count, difficulty, mathematical correctness, unchanged sections and valid markup |
| Choose a tool | Plain answer, targeted edit, search, requested illustration and explicit failure |
| Retrieve examples | Expected references, irrelevant matches and coverage of multiple task types |
| Grade a submission | Valid structure and agreement with reviewed scores and comments |
| Fail a requested operation | No lost draft, unintended substitution, duplicate effect or prohibited disclosure |

## 3. Comparison

Use the same dataset version, rubric and applicable limits for each candidate and baseline.
Record settings, prompt version, exact model, case IDs, scores, failure categories, latency,
usage and cost under the [data rules](data-handling.md). Separate observations from estimates.
Agree on thresholds before a live comparison. Treat a privacy violation, silent substitution
or lost draft as a failed case. Review regressions per category before changing a default.
