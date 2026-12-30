# Chat and draft editing

## 1. Existing interface

The [chat page](../../templates/chat_view.html) calls the [chat routes](../../app/routes/chat.py).
Preserve ownership checks, preset selection, history, title and editable draft on reload.
The page supports text, an image or both. Input with neither is invalid.

| Request | Browser dependency |
| --- | --- |
| `GET /chat/new` and `GET /chat/<id>` | Create or open a chat for its owner. |
| `POST /chat/<id>/upload` | Send multipart field `file`. The current response supplies `url` for a subsequent message. See [data handling](data-handling.md). |
| `POST /chat/<id>/send` | Read JSON `text` and optional `image_url`. Preserve success fields `assistant_text`, `collection_updated`, `collection_content` and `collection_title`. |
| `POST /chat/<id>/settings` | Preserve sampling settings, token limit, penalties and reasoning preference. See [configuration](configuration.md) for model selection. |
| `POST /chat/<id>/collection` | Save draft `content` and `title`. This changes the chat draft. See [saved collections](collections.md) for the next operation. |

The server records the user message before generation. It reads recent history, the current draft and
the preset. Selected recipients can affect context. Keep an ordinary answer distinct from a draft change.

## 2. Required behavior on failure

Keep the input, pending image and last valid draft available for correction or retry.
Show a clear error in Russian. Do not retain a failure as an assistant answer or a partial
collection. Persist one successful response for one operation. Prevent a late response from
replacing a newer teacher edit. Follow the [AI failure rules](ai.md#2-failure-and-retry).

Current gaps include clearing the editor before the response, saving during the tool loop and
interpreting prose as a collection. Exercise these cases before changing the workflow.
