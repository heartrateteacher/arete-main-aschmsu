# Data handling

## 1. Historical files

The Git revision `a26a0474f9ca66072e426695565e5c3059c036b0` contains all three SQLite files
and nine SVGs in `static/uploads/images/`. The checkout has no live service to preserve.
Use the committed versions for recovery. Keep the originals in place. No backup pipeline is required.

| Tracked file | Read-only observations at that revision |
| --- | --- |
| `arete.db` | One application table, no rows. |
| `data/arete.db` | Ten application tables, no rows. |
| `tasks.db` | 45 application tables and 579 rows, including 57 saved collections. Two references to users fail the foreign-key check. |

The two relationships originate in `student_profiles.user_id` and `teacher_students.teacher_user_id`.
Do not infer ownership. SQLite does not contain all current PostgreSQL tables.
The tracked files are historical material and may contain private records.
Keep them out of test fixtures, model requests and future release artifacts.

For a requested import, work from a copy. Resolve account and profile identities before links,
group memberships, assignments, lessons and transactions. Map legacy fields explicitly.
Keep unmatched records intact and report conflicts. Check totals, references and imported material.
Do not overwrite originals or assign missing owners by guesswork.

Git covers committed versions only. It cannot establish the contents of remote databases,
private buckets or ignored local files. Consider a separate export only if such data is found
and needed for a specific operation.

## 2. Approved AI context

Send only the minimum approved information needed for the requested operation.
Use educational objectives, subject and difficulty when appropriate. Exclude names, school,
raw teacher notes and unrelated history by default. Check prompts, history, draft content,
retrieved text and attachments. Selecting a recipient alone does not grant consent to share notes.
The current [prompt builder](../../app/routes/chat.py) can include profile details and notes.

## 3. Operational logs

Record metadata only. Examples include an opaque request ID, operation, provider, model,
elapsed time, usage, status and error code. Apply this boundary to application logs, browser
diagnostics, exceptions, evaluation records and administrative views.

Exclude credentials, signed links, prompts, messages, reasoning, raw model output, student notes
and image content. Preserve ordinary chat and learning records separately.
The current [log model](../../app/models/ai_logs.py) can store full payloads.
Restrict historical logs pending a separate retention decision. Do not erase them during setup.

## 4. Student images

The [storage client](../../app/models/storage.py) returns public URLs today.
The [application factory](../../app/__init__.py) also exposes legacy local uploads.
Use private storage for student images. Store durable object references and check authorization
when serving them. Use short-lived access or controlled server delivery. Do not save an expiring
link as the only reference in a collection. Send an image to a model only for an approved operation.

Test old references, student and teacher visibility, denied access, expiry, print and export.
Do not assume all historical SVGs are student images. Verify ownership before changing access.

## 5. Local gallery and browser requests

The [administrator gallery](../../app/routes/admin.py) uploads, lists and deletes files in
`static/uploads/images/`. This path is independent of Supabase. Redirect all three operations
to the same temporary directory before testing. Use only synthetic files. Verify isolation
before the first write or deletion. Do not copy historical files into the fixture.

The [TikZ preview](rendering.md#4-external-diagrams) places source in an external request URL.
Treat URLs as disclosures. Block outbound browser requests by default before loading any page.
Allow the isolated application and intercept external assets locally. Fail on unexpected requests.
Apply the same controls to previews, student views and print. Keep full URLs out of logs.
