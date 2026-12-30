# Configuration

## 1. Current inputs

[Configuration code](../../app/config.py) reads process environment variables at import.
No application bootstrap loads a local environment file. Set explicit development values.
Never rely on the built-in session secret.

| Input | Current use |
| --- | --- |
| `SECRET_KEY` | Flask session signing. Supply a private value per environment. |
| `DATABASE_URL` | PostgreSQL connection. The loader normalizes the scheme and appends an SSL option when missing. See [startup notes](../../DEV_NOTES.md). |
| `VENICE_API_KEY` | Venice requests. Keep live credentials out of deterministic tests. |
| `SUPABASE_URL` | Storage project endpoint. The loader attempts to infer it from some database URLs. |
| `SUPABASE_KEY` | Storage authorization. The current loader also recognizes `SUPABASE_SERVICE_KEY` if the primary name is absent. |
| `SUPABASE_STORAGE_BUCKET` | Current bucket name. The code default is `chat-images`. |

The provider endpoints and `MODEL_NAME`, `EMBEDDING_MODEL`, `IMAGE_MODEL` and `IMAGE_API_URL`
are currently constants. Editing environment variables with those names has no effect.
The [chat page](../../templates/chat_view.html) repeats model choices. The [schema](../../app/db.py)
also supplies a model default. Audit all three before changing the catalog.

## 2. Required configuration model

Use three sources when implementing step 11.

| Owner | Values |
| --- | --- |
| `config/app.yaml` | Per-workflow provider, default model alias, generation values, prompt paths, timeouts, retry and tool budgets. |
| `config/models/<provider>.yaml` | Alias to exact model ID, capabilities, accepted parameters, output token field, structured output mode and approved inference hosts where applicable. |
| Runtime environment | Private credentials and deployment endpoints. List names and non-secret examples in `.env.example`. |

Validate the combined settings once at startup. Reject unknown keys, absent required values,
unsupported tools or image input, invalid limits and incompatible parameters. Preserve valid zero
values. Validate only the selected integrations. Keep secrets out of browser configuration.

## 3. Compatibility checks

- Derive allowed administrator choices from the same validated catalog used by the server.
  Preserve stored `chats.model` values. Require explicit selection for an unavailable legacy ID.
- Switch an implemented provider or model by changing configuration and reloading.
  A new protocol needs an adapter. Test each supported workflow independently.
- Keep user-edited presets in their existing owner. Audit references before moving any
  static prompt text to files.
- Keep a previous working configuration for rollback. Follow [retrieval](retrieval.md)
  when the selected embedding model changes.
