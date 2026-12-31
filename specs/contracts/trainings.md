# Training and assessment

## 1. Series and publishing

An administrator creates a series with its context, then writes or generates a training.
Subscribers see published work in their training list. Preserve the intended publication instant
when showing it in local time.

Known mismatches in [routes](../../app/routes/trainings.py), [models](../../app/models/trainings.py)
and the [editor](../../templates/admin_training_edit.html) require tests.

- Series creation and editing omit the required context argument.
- The editor submits `prompt` for generation. The route reads `query`.
- The browser submits UTC with a space and seconds. The route expects a `T` separator and minutes.
  Verify the stored timestamp and publication visibility on each side of the boundary.

## 2. Answers and review

The [student page](../../templates/training_view.html) assembles answers and image references
as form fields. The submission route reads JSON keys `task-answers`, `task-images`,
`interactive_answers` and `notes`. Compare the structure of each answer and its task number.
The [administrator review](../../templates/admin_training_checks.html) also needs a form and
JSON compatibility check.

Preserve the following states and distinguish them in the interface.

1. `submitted` — the application retains answers, notes and attachments even if grading fails.
2. `ai_checked` — a valid assessment includes a score from 0 to 10 and a comment. A parsing error
   or missing score must leave the answer available for review.
3. `admin_requested` — the student can request a human review of their own answer.
4. `admin_checked` — the student can see the administrator's assessment.

The current data layer stores image references as a JSON list in `image_url`.
Check old responses as well as new submissions when changing [image access](data-handling.md).

## 3. Historical content

Authoring examples and review markup describe `mcq`, `fill`, `numeric`, `match`, `order`
and `categorize` tasks in `data-task` JSON. Keep stored answers and any existing examples.
Do not claim six working interactive types until each has a browser acceptance case.
Test free text, mathematics, diagrams and images independently of these optional formats.

## 4. Editor, access and repeated submissions

- Both [editor routes](../../app/routes/trainings.py) pass `series_id`. The
  [template](../../templates/admin_training_edit.html) needs `series.id` and `series.name`.
  Open the create and edit pages. Check the series name and return link before submitting.
- The [published list](../../app/models/trainings.py) filters by subscription and publication time.
  Direct view and submission use a lookup by ID. The [upload route](../../app/routes/trainings.py)
  accepts a training ID without checking access to that training before sending the file to storage.
  Test list, direct view, upload and submission
  separately for drafts, scheduled work and published work. Include current, former and
  never-subscribed accounts. Confirm the [access decision](../roadmap.md#section-3-business-behavior)
  before changing permissions.
- Saving an existing response replaces the answer, image references and interactive answers.
  It resets the status to `submitted` and clears both AI and administrator scores and comments.
  Simulate a lost response after grading. A retry of the original request must preserve the
  assessment. Verify that a repeated request does not start a second grading operation.
  Test a revised answer and a request for human review separately. Confirm the
  [resubmission policy](../roadmap.md#section-3-business-behavior) before adding attempt history.
