# AI operations

## 1. Capability boundaries

A workflow selects the approved provider, model and capabilities through
[configuration](configuration.md). Support chat with tools, image input, task parsing,
training generation, structured grading, embeddings and image generation as separate needs.
One model need not support every operation.

- The existing [chat integration](../../app/routes/chat.py) exposes `search_knowledge_base`,
  `generate_image` and `update_collection`. Preserve tool identifiers and matching results.
  Use [retrieval](retrieval.md) for rule and example requests.
- Distinguish a conversational answer from a complete collection update. Validate tool names,
  arguments and output before applying changes. Keep internal reasoning out of displayed answers.
- Preserve editable presets and their associations. Validate structured responses such as
  [grades](trainings.md) at the workflow boundary. Follow [data handling](data-handling.md)
  when preparing prompts or recording results.

## 2. Failure and retry

These requirements apply to the modernization. The [existing client](../../app/ai.py)
and its callers do not yet meet them in all paths.

1. Keep input and the last valid result. Stage changes until all required operations succeed.
2. Bound tool calls, total elapsed time and attempts. Retry only a recoverable failure of the
   same operation. Keep the provider, model, input, capabilities and output contract fixed.
   If a write may already have succeeded, check its outcome before retrying.
3. Do not silently substitute a model, omit a requested image, switch search methods or accept
   an invalid grade. Check gateway routing as well as application behavior.
4. On failure, return an explicit error and keep a retry possible without duplicate side effects.
   Distinguish a saved student answer from a failed assessment. Follow the [chat rules](chat.md)
   when a teacher edits the draft while a request is pending.

The exact limits are pending measurements. Compare configurations under the
[evaluation contract](evaluation.md) before changing defaults.
