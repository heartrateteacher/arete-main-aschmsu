---
name: eval-gate
description: Compare AI output quality when prompts, models, workflows, retrieval, schemas, datasets, or evaluators change.
---

# Evaluation gate

## Purpose

Compare a candidate and baseline on the same dataset. Use behavior categories
to explain regressions. Use deterministic tests for deterministic requirements
and evaluation runs for probabilistic quality.

Keep repository files unchanged. Read existing evaluation data as needed.
Obtain explicit authorization for each proposed batch that writes to an
external system, including runs, traces, scores, datasets, prompts, evaluators,
comments, or queues.

## Required Context

Read:

- Affected product intent and contracts
- The evaluation guide, applicable instructions, and developer notes
- The diff and relevant metadata for the data, runs, prompts, and scoring

Fetch large or sensitive observation fields only when needed. Omit secrets,
raw personal data, and unrelated observations from the report.

## Change Classification

Identify each area affected:

- Prompt, model, provider, or AI dependency that changes behavior.
- Routing, orchestration, structured output, or retrieval data or strategy.
- Dataset, expected outputs, scoring, or evaluator logic.
- Evaluation notebooks, review interface, or proxy.

## Gate Workflow

1. Identify output requirements, dataset, metrics, and acceptance criteria
   from the contract.
2. Select the baseline and candidate settings. Compare the same dataset
   version, scoring rules, and service state. If the evaluator changes,
   compare it on the same outputs against the same rubric.
3. Reuse compatible experiments when the evidence is sufficient. Get
   authorization for a new run before any writes. Propose:

   - Dataset version
   - Prompt, model, and service settings
   - Metrics and qualitative review plan

4. Compare correctness and quality by dataset and error category. Report task
   success and expected refusals separately. Include cost and latency when
   relevant.
5. Inspect representative regressions and improvements. Repeat cases when
   needed to distinguish output variation from a defect. Require human scoring
   when a contract or dataset depends on qualitative judgment.

## Output

Report:

- Change type and applicable contracts
- Dataset and configurations
- Overall and category results with representative examples
- Reads and authorized writes, including actions completed or deferred
- Missing human review and remaining uncertainty

Use one verdict:

- `pass` when the evidence meets the criteria
- `evidence_pending` when evidence is incomplete
- `regression` when the candidate worsens material behavior
- `block` when the comparison is invalid

Withhold acceptance for incompatible datasets, missing required scores,
incomplete evidence, or material regressions. A serious contract regression
still blocks acceptance when overall scores improve.
