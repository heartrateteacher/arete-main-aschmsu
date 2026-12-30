# Collections and assignment

## 1. Existing interface

| Action | Caller and result |
| --- | --- |
| Save the chat draft | [Chat controls](../../templates/chat_view.html) use the [draft operation](chat.md). |
| Save to «Мои материалы» | `POST /chat/<id>/save-collection` stores a nonempty collection. Keep `success` and `collection_id`. |
| Open saved material | `/my/collections` and `/my/collections/<id>` show the owner's list and editor. Preserve title, content, source query and [export](rendering.md). |
| Select recipients | `GET /my/assign-modal-data` supplies students and groups. Preserve the IDs expected by the controls. |
| Assign | `POST /assign-collection` reads form fields `collection_id`, `title`, repeated `student_ids` and `group_ids`. The browser checks `success` and an error `message`. |
| Read | `GET /my/teachers/<teacher_id>/assignments/<assignment_id>` checks the profile and teacher, joins saved material and marks the result viewed. |

## 2. First acceptance scenario

1. Create a synthetic teacher, a linked student and an unrelated student. Use separate sessions.
2. Open a chat as the teacher. Request a collection. Control the provider response and exercise the real database.
3. Verify the generated material. Edit the title and body. Save the draft, then save to «Мои материалы».
4. Reopen the saved item and compare its ID, title and content. Assign that saved work to the linked student.
5. Check the resulting collection and assignment rows. Record the ID actually sent. Detect an extra copy or assignment.
6. Open the assignment as the intended student. Compare the edited title and body. Verify the viewed state.
7. Request the same URL as the unrelated student. Verify denial and no change of state.

Run the send path from chat and from the saved list. Check a failed draft save, a double click and a
revoked connection. Keep a known defect separate from a passing assertion.

## 3. Current gaps and pending decisions

[Saving](../../app/models/collections.py) inserts a new row. The chat send flow calls save again.
The [main handler](../../app/routes/main.py) can roll back and continue before reporting success.
The [collections handler](../../app/routes/collections.py) checks ownership and returns a count.
Compare [saved list](../../templates/my_collections.html), [collection view](../../templates/view_collection.html)
and chat callers before consolidating them.

The [student view](../../app/routes/student_mode.py) reads current saved content.
[Group assignments](../../app/models/groups.py) reference groups. Confirm batch failure, overlapping
recipients, group changes and assignment version policy in [steps 5–6](../roadmap.md#3-business-behavior).
Preserve existing assignments and viewed status. Never report success for a rolled-back request.
