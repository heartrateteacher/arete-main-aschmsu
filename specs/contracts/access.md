# Access and ownership

## 1. Existing behavior

The [login routes](../../app/routes/auth.py) support registration, username search and connection
requests in either direction. A teacher uses the linked student profile for individual work.
Group membership is a separate relationship. Preserve profile IDs, teacher-specific display names,
lesson history, balances and account links.

The [navigation](../../templates/base.html) uses an account role and a teacher or student display mode.
The [guards](../../app/auth.py) check roles. A mode switch alone cannot prove ownership.

| Feature | Current source evidence |
| --- | --- |
| Chat model selection | [Chat settings](../../app/routes/chat.py) restrict the model override to administrators. |
| Catalog and builders | [Catalog](../../app/routes/catalog.py), [worksheets](../../app/routes/constructor.py) and [quizzes](../../app/routes/quiz.py) have login-only entry pages. The menus apply different restrictions. |
| Boards | [Board routes](../../app/routes/whiteboard.py) use the tester or administrator guard. [Board permissions](../../app/models/whiteboard.py) also distinguish viewing and drawing for individuals and groups. |
| Administration | [Admin pages](../../app/routes/admin.py) and [training administration](../../app/routes/trainings.py) use administrator checks. |

## 2. Required checks

- Authorize reads and writes at the server, including direct requests, downloads and deletion.
  Compare collection deletion with the ownership check for editing in [collections](../../app/routes/collections.py).
- Verify the relevant account, profile, teacher relationship and group membership.
  Check assignment reads against both recipient and teacher. Verify each review request belongs to its sender.
- Keep the same policy for a page and its related actions. Reflect permissions in both menus.
  Reject an unavailable action without exposing another person's data.
- Preserve access to previously assigned material while changes to feature eligibility are under review.
  Resolve the [release policy](../roadmap.md#section-3-business-behavior) before changing role entitlements.

## 3. Known gaps

The denial path references `main.home`. Check the endpoint against the [main blueprint](../../app/routes/main.py).
The following literal template references have no corresponding file in the current template directory.

- [Account routes](../../app/routes/auth.py) — `my_connections.html`.
- [Group routes](../../app/routes/groups.py) — `add_group_lesson.html`, `view_group_lesson.html` and `group_assignments.html`.
- [Student routes](../../app/routes/students.py) — `edit_transaction.html`.
