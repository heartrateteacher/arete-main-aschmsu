# Папка app/models/ — слой данных

Каждый файл — набор функций для работы с определённой сущностью БД. Все используют `get_db()` из `app.db` и `RealDictCursor`.

## Файлы

### `trainings.py`
Система тренировок: серии, тренировки, подписки, ответы.

**Серии:**
- `get_all_series()` — все серии (с количеством тренировок и подписчиков)
- `get_series(series_id)` — серия по ID
- `create_series(name, short_name, description)` — создание
- `update_series(series_id, name, short_name, description)` — обновление
- `delete_series(series_id)` — удаление

**Тренировки:**
- `get_trainings_by_series(series_id)` — тренировки в серии (сортировка по дате публикации)
- `get_training(training_id)` — тренировка по ID (с JOIN серии для названия)
- `create_training(series_id, content, publish_date)` — создание
- `update_training(training_id, content, publish_date)` — обновление
- `delete_training(training_id)` — удаление
- `get_published_trainings_for_user(user_id)` — опубликованные тренировки из подписанных серий
  - Условие: `publish_date IS NOT NULL AND publish_date <= CURRENT_TIMESTAMP`
  - JOIN с `training_responses` для проверки наличия ответа

**Подписки:**
- `subscribe_to_series(user_id, series_id)` — подписка (ON CONFLICT DO NOTHING)
- `unsubscribe_from_series(user_id, series_id)` — отписка
- `get_user_subscriptions(user_id)` — список ID серий, на которые подписан пользователь
- `get_series_with_subscription_status(user_id)` — все серии с флагом `is_subscribed`

**Ответы:**
- `save_training_response(training_id, user_id, answer, image_url, interactive_answers)` — сохранение ответа
  - `image_url` — принимает JSON-строку со списком URL изображений (для поддержки ответов с картинками к каждому заданию)
  - `interactive_answers` — JSONB с результатами интерактивных заданий
  - Если ответ существует — обновляет (сбрасывает оценки ИИ и админа)
  - Если нет — создаёт новый
- `get_training_response(training_id, user_id)` — ответ пользователя на тренировку
- `get_response_by_id(response_id)` — ответ по ID
- `update_response_ai_check(response_id, ai_score, ai_comment)` — сохранение оценки ИИ (статус `ai_checked`)
- `request_admin_review(response_id)` — запрос проверки админом (статус `admin_requested`)
- `update_response_admin_check(response_id, admin_score, admin_comment)` — сохранение оценки админа (статус `admin_checked`)
- `get_responses_for_admin(status)` — ответы для проверки админом (с JOIN пользователей и тренировок)
- `get_user_responses(user_id)` — все ответы пользователя (с информацией о тренировках)

### `users.py`
- `create_user(email, password, role, username)` — создаёт пользователя с уникальным никнеймом
- `get_user_by_email()`, `get_user_by_id()`, `get_user_by_username()` — поиск пользователей
- `add_login_history()`, `find_user_by_email()`, `get_all_users()`, `update_user_role()`, `delete_user()`
- `send_connection_request(from_user_id, to_user_id, request_type)` — отправка заявки на связь
- `get_pending_requests_to_user(user_id)` — входящие pending-заявки
- `accept_connection_request(request_id, user_id)` — принимает заявку, создаёт `student_profile` и `teacher_students`
- `reject_connection_request(request_id, user_id)` — отклоняет заявку
- `get_connections_for_user(user_id)` — список связанных пользователей

### `knowledge.py`
База знаний для RAG. Разделена на `rules` (статьи) и `example` (примеры).
- `get_all_knowledge()`, `get_knowledge_by_id()`, `add_knowledge()`, `update_knowledge()`, `delete_knowledge()`
- `get_all_knowledge_tags()` — все уникальные теги
- `search_knowledge_advanced(query, config, type_filter)` — векторный поиск с фильтром по типу
- `search_examples(query, config)` — векторный поиск примеров для few-shot промптов. Вызывается динамически инструментом `search_examples` (Agentic RAG).
- `vectorize_all_knowledge()`

### `chat.py`
CRUD для чатов генератора подборок.
- `create_chat()`, `get_chat()`, `get_user_chats()`, `update_chat_title()`, `update_chat_collection()`, `delete_chat()`, `touch_chat()`
- `update_chat_settings(chat_id, **kwargs)` — обновление настроек чата
- `add_message()` — сохраняет сообщение, очищает NUL-байты из `content`
- `get_messages()`, `get_messages_for_ai()` — формирует мультимодальные сообщения

### `students.py`
- `get_students_by_teacher(teacher_id, status)` — список учеников
- `get_student(student_id, teacher_id)` — карточка ученика
- `update_teacher_student_link()` — обновление связи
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

### `whiteboard.py`
Модели для системы онлайн-досок.

**Доски и права:**
- `create_whiteboard`, `get_whiteboard`, `update_whiteboard`, `delete_whiteboard`
- `get_user_whiteboards` — список досок с учетом прав доступа (владелец, индивидуальный доступ, доступ через группу)
- `get_permissions`, `set_user_permission`, `remove_user_permission`, `set_group_permission`, `remove_group_permission`
- `can_user_access` — проверка прав доступа (возвращает `owner`, `draw`, `view` или `None`)

**Штрихи:**
- `add_stroke` — сохранение штриха в JSONB-формате
- `get_strokes` — получение активных (не удалённых) штрихов
- `delete_stroke` — мягкое удаление (установка `deleted = true`)
- `clear_whiteboard` — мягкое удаление всех штрихов доски

### `ai_logs.py`
Модели для логирования запросов к Venice API.
- `add_ai_log()` — сохранение полного лога (user_id, endpoint, model, system_prompt, messages, tools, parameters, response_raw, токены, длительность)
- `get_ai_logs()` — получение списка логов с фильтрами (endpoint, status, model) и пагинацией
- `get_ai_log_by_id()` — детальный лог
- `clear_ai_logs()` — полная очистка логов
- `get_unique_endpoints()`, `get_unique_models()` — список уникальных значений для фильтров

## Общие паттерны
1. Плейсхолдеры: `%s` (PostgreSQL)
2. Получение ID: `RETURNING id` + `cursor.fetchone()['id']`
3. Доступ к колонкам: `row['column_name']`
4. Поиск: `ILIKE`
5. Fallback имён: `COALESCE(ts.display_name, sp.name, u.username)`
6. Очистка NUL-байтов: все строки очищаются через `content.replace('\x00', '')` перед сохранением
7. Время публикации тренировок: хранится в UTC, сравнивается с `CURRENT_TIMESTAMP` (UTC на сервере)
8. Изображения в ответах на тренировки: сохраняются как JSON-строка с массивом URL в колонке `image_url`
