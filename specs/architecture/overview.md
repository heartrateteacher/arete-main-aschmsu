# Current application

## 1. Runtime

This inventory describes source at the start of modernization. It does not certify a successful run.
See the [startup notes](../../DEV_NOTES.md#startup) before running the application.

1. [run.py](../../run.py) creates the Flask app at import time.
2. [The application factory](../../app/__init__.py) configures Flask-Login, calls
   [database initialization](../../app/db.py), then registers the blueprints.
   Initialization creates and alters PostgreSQL tables and indexes. Some errors are caught and ignored.
3. [The dashboard](../../app/routes/main.py) at `/` requires login. Routes use Flask sessions,
   render Jinja pages, redirect, return JSON or produce downloads.
   The factory provides the current mode and a JSON decoding filter. [Utilities](../../app/utils.py)
   load [Russian tooltips](../../data/tooltips.json).
4. [Model modules](../../app/models/) and several routes issue SQL. The database helper creates
   psycopg2 connections with dictionary rows and manual transactions. Some helpers commit separately.
   The tracked SQLite files are historical inputs.

## 2. First workflow

Follow the [chat page](../../templates/chat_view.html) to the [chat routes](../../app/routes/chat.py).
The route checks chat ownership, records the message and builds context from the preset, recent
history and draft. An explanation can prefetch rules. The model can also request a search.
The [AI client](../../app/ai.py) uses Requests for Venice chat, embedding and image calls.
[Knowledge queries](../../app/models/knowledge.py) combine PostgreSQL filtering with NumPy scoring.
[Storage](../../app/models/storage.py) uses Supabase HTTP requests.

The chat route can update [draft data](../../app/models/chat.py) during a tool loop.
[Saved materials](../../app/models/collections.py) are separate records. Both [main](../../app/routes/main.py)
and [collections](../../app/routes/collections.py) register recipient lookup and assignment URLs.
The factory registers main first. The [student route](../../app/routes/student_mode.py) joins the assignment
to saved content and marks it viewed. See [chat](../contracts/chat.md) and [collections](../contracts/collections.md)
for the browser interface and expected behavior.

## 3. Other paths

| Area | Inspect first | Associated storage or UI |
| --- | --- | --- |
| Accounts, roles and links | [Account routes](../../app/routes/auth.py), [guards](../../app/auth.py) | [Users](../../app/models/users.py), [shared navigation](../../templates/base.html) |
| Tutoring | [Students](../../app/routes/students.py), [groups](../../app/routes/groups.py) | [Students](../../app/models/students.py), [groups](../../app/models/groups.py), [lessons](../../app/models/lessons.py) |
| Authoring | [Catalog](../../app/routes/catalog.py), [constructor](../../app/routes/constructor.py), [quizzes](../../app/routes/quiz.py) | [Prompts](../../app/models/catalog.py), [tasks](../../app/models/tasks.py), [variants](../../app/models/variants.py), [quizzes](../../app/models/quiz.py) |
| Assigned work | [Student pages](../../app/routes/student_mode.py), [student list](../../templates/student_assigned.html) | [Assignment queries and visibility](../../app/models/assignments.py) |
| Training | [Training routes](../../app/routes/trainings.py), [student view](../../templates/training_view.html) | [Series, subscriptions and responses](../../app/models/trainings.py) |
| Administration | [Admin routes](../../app/routes/admin.py), [log list](../../templates/admin_ai_logs.html) | [AI logs](../../app/models/ai_logs.py), [detail page](../../templates/admin_ai_log_detail.html) |
| Experimental boards | [Board routes](../../app/routes/whiteboard.py), [canvas and polling](../../templates/whiteboard.html) | [Board permissions and strokes](../../app/models/whiteboard.py) |
| Shared presentation | [Jinja layouts](../../templates/), [styles](../../static/style.css) | [Browser rendering](../../static/scripts.js), [print layout](../../templates/print_collection.html) |

## 4. Integration boundaries

The [configuration contract](../contracts/configuration.md) separates current environment inputs
from the desired model catalog. The [deployment contract](../contracts/deployment.md) describes the
shipping boundary. No separate frontend package or compiled asset pipeline is present.
Flask serves the static directory publicly. See [local gallery and external rendering](../contracts/data-handling.md#5-local-gallery-and-browser-requests) before browser checks.

The [stack decisions](decisions.md) describe proposed replacements. The source still owns exact
route registrations, SQL, response construction and function signatures.
