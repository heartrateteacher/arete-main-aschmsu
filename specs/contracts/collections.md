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

1. Create a synthetic teacher and two students linked to that teacher. Use separate sessions.
   Verify distinct valid profiles. Give only the intended recipient this assignment.
   The shared teacher relationship isolates the recipient check from any relationship restriction.
2. Open a chat as the teacher. Request a collection. Control the provider response and exercise the real database.
3. Verify the generated material. Edit the title and body. Save the draft, then save to «Мои материалы».
4. Reopen the saved item and compare its ID, title and content. Assign it to the intended recipient.
5. Check the resulting collection and assignment rows. Record the ID actually sent. Detect an extra copy or assignment.
6. Read the persisted assignment before either student opens it. Verify the recipient and `assigned` status.
7. Request the exact teacher and assignment URL as the other linked student. Verify denial, no title
   or material in the response and unchanged `assigned` status in a new database read.
8. Open that URL as the intended student. Compare the edited title and body. Verify the stored
   transition from `assigned` to `viewed`.

Repeat the denial check with an unrelated student who also has a valid profile.
Use a fresh unread assignment for each denial case. A missing profile can cause an early 404.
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
recipients, group changes and assignment version policy in [steps 5–6](../roadmap.md#section-3-business-behavior).
Preserve existing assignments and viewed status. Never report success for a rolled-back request.

## 4. Editing shared material

The [teacher editor](../../app/routes/students.py) at `/my/assignments/<assignment_id>/edit`
updates the selected assignment's title and status. It writes the body to `saved_collections`.
Other assignments linked to that collection can therefore display the edit.

Assign one collection to two linked students. Record both assignments and the saved original.
Edit the first assignment through the teacher page. Reopen both student views and the saved
collection. Verify titles, bodies, collection IDs and statuses against the policy agreed
in step 5. Account for the viewed transition separately from the teacher's edit.
