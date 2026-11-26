# Папка app/models/ — слой данных

Каждый файл — набор функций для работы с определённой сущностью БД. Все используют `get_db()` из `app.db` и `RealDictCursor`.

## Файлы

### `users.py`
- `create_user(email, password, role, username)` — создаёт пользователя с уникальным никнеймом
- `get_user_by_email()`, `get_user_by_id()`, `get_user_by_username()` — поиск пользователей
- `add_login_history()`, `find_user_by_email()`, `get_all_users()`, `update_user_role()`, `delete_user()`
- `send_connection_request(from_user_id, to_user_id, request_type)` — отправка заявки на связь
- `get_pending_requests_to_user(user_id)` — входящие pending-заявки (с присоединением `from_username`)
- `accept_connection_request(request_id, user_id)` — принимает заявку, создаёт `student_profile` и `teacher_students` связь
- `reject_connection_request(request_id, user_id)` — отклоняет заявку
- `get_connections_for_user(user_id)` — список связанных пользователей

### `knowledge.py`
База знаний для RAG. Разделена на `rules` (статьи) и `example` (примеры).
- `get_all_knowledge()`, `get_knowledge_by_id()`, `add_knowledge()`, `update_knowledge()`, `delete_knowledge()`
- `get_all_knowledge_tags()` — все уникальные теги
- `search_knowledge_advanced(query, config, type_filter)` — векторный поиск с фильтром по типу
- `search_examples(query, config)` — векторный поиск примеров + few-shot
- `vectorize_all_knowledge()`

### `chat.py`
CRUD для чатов генератора подборок.
- `create_chat()`, `get_chat()`, `get_user_chats()`, `update_chat_title()`, `update_chat_collection()`, `delete_chat()`, `touch_chat()`
- **`update_chat_settings(chat_id, **kwargs)`** — обновление настроек чата
  - Принимает: `prompt_id`, `student_profile_id`, `group_id`, `temperature`, `top_p`, `top_k`, `max_tokens`, `enable_reasoning`, `model`, `frequency_penalty`, `presence_penalty`
  - Преобразует `None` в `NULL` для `student_profile_id`, `group_id`, `prompt_id`
  - Обновляет `updated_at` через `CURRENT_TIMESTAMP`
- `add_message()` — сохраняет сообщение, очищает NUL-байты из `content`
- `get_messages()`, `get_messages_for_ai()` — формирует мультимодальные сообщения (text + image_url)
- Очистка NUL-байтов (`\x00`) во всех функциях сохранения строк

### `students.py`
- `get_students_by_teacher(teacher_id, status)` — список учеников (с fallback на `username` если `display_name` пуст)
- `get_student(student_id, teacher_id)` — карточка ученика
- `update_teacher_student_link()` — обновление связи (приводит пустые строки к `None` для `INTEGER` полей)
- `delete_student()`, `get_student_balance()`
- `remove_teacher_student(teacher_user_id, student_profile_id)` — разрыв связи
- Заметки: `add_student_note()`, `get_student_notes()`, `get_all_student_notes()`, `delete_student_note()`, `add_progress_note()`, `update_progress_note()`, `delete_progress_note()`
- `get_student_profile_by_user(user_id)` — поиск профиля по `user_id`
- `get_teachers_by_student(student_profile_id)` — учителя ученика

### `groups.py`
- `create_group()`, `get_groups_by_teacher()`, `get_group()`, `update_group()`, `delete_group()`
- `add_student_to_group()`, `remove_student_from_group()`
- `get_group_students(group_id, teacher_id)` — список с `COALESCE(ts.display_name, sp.name, u.username)`
- `create_group_lesson()`, `get_group_lessons()`, `get_lesson_attendance()`, `update_attendance()`
- `get_groups_by_student()`, `get_group_for_student()` — для режима ученика
- Заметки: `add_group_note()`, `get_group_notes()`, `get_all_group_notes()`, `delete_group_note()`, `add_group_progress_note()`, `get_group_progress_notes()`, `delete_group_progress_note()`
- `assign_to_group()`, `get_group_assignments()`

### `collections.py`
- `save_collection()`, `get_user_collections()`, `get_collection()`, `update_collection()`, `delete_collection()`
- `assign_collection_to_students()` — назначение материалов
- `get_assigned_to_student()`, `get_assigned_by_student_and_teacher()`, `mark_assigned_viewed()`

### `assignments.py`
- CRUD для назначенных материалов, подборок и тестов (индивидуально и по группам)
- `save_field_visibility()`, `get_field_visibility()` — настройки видимости полей
- `save_quiz_result_detailed()`, `get_quiz_result()`, `get_quiz_results_for_assignment()`

### `storage.py`
- `allowed_file()`, `upload_image_to_storage()`, `delete_image_from_storage()`

## Общие паттерны
1. Плейсхолдеры: `%s` (PostgreSQL)
2. Получение ID: `RETURNING id` + `cursor.fetchone()['id']`
3. Доступ к колонкам: `row['column_name']`
4. Поиск: `ILIKE`
5. Fallback имён: `COALESCE(ts.display_name, sp.name, u.username)`
6. Очистка NUL-байтов: все строки очищаются через `content.replace('\x00', '')` перед сохранением
