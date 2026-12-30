# AI evaluation

## 1. Evidence levels

The application has no automated evaluation baseline yet. These criteria guide the first suite.

- Run deterministic tests with synthetic records and controlled provider responses.
  Assert tool contracts, permissions, structured results, draft protection and retry bounds.
- Measure educational quality through the real application workflow on a fixed, versioned
  synthetic dataset. Obtain approval for live calls, cost limits and any external writes.
  A simulated response cannot establish model quality.
- Keep scoring independent of the implementation. Use reviewed answers where possible.
  Request teacher review for ambiguous mathematics or grading disagreements.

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
Use the [evaluation gate](../../.agents/skills/eval-gate/SKILL.md) for the final comparison.
