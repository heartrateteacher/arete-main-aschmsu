# Knowledge retrieval

## 1. Current behavior

[Chat](../../app/routes/chat.py) can prefetch explanatory rules and request examples through
the [knowledge tool](ai.md). [Knowledge queries](../../app/models/knowledge.py) separate
`rules` from `example` records. The tool takes a required `query`, an optional `count`,
a `type` filter (`rules`, `example` or `all`) and a `search_method` (`vector`, `keywords` or `hybrid`).
The existing hybrid path can use keyword results when vector matches are insufficient.
The [AI client](../../app/ai.py) supplies embeddings and cosine similarity.

## 2. Required behavior

- Keep the chosen method explicit. A configured hybrid search must state how to combine sources.
  A vector service failure must surface as a failure. Distinguish it from a successful empty search.
- Preserve source titles, text, tags, category and folder information where present.
  Check a request for two different task types against references for both types.
- Keep the last valid index if embedding generation fails. Identify vectors by source and model.
  Rebuild a separate index from the source text before switching embedding models.
  Compare relevance, filters, latency and coverage. Keep the prior index for rollback.
- Use the [evaluation cases](evaluation.md) to check successful searches, missing references,
  empty results, irrelevant material and rejected results from an incompatible vector space.
