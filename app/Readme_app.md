# Папка app/ — ядро приложения

Содержит всю серверную логику: инициализацию Flask, конфигурацию, работу с БД, модели данных и маршруты.

## Файлы

### `__init__.py`
Фабрика приложения (`create_app()`). Регистрирует все blueprint'ы, включая `chat_bp` и `trainings_bp`, инициализирует Flask-Login, вызывает `init_db()` при старте. Содержит `user_loader` и контекстные процессоры (tooltips, режим teacher/student, счётчик заявок `pending_requests_count`).

**Кастомный Jinja2-фильтр `fromjson`:**
- Регистрируется через `@app.template_filter('fromjson')`
- Парсит JSON-строку и возвращает Python-объект
- Используется в шаблонах для отображения списка изображений в ответах на тренировки
- Безопасно обрабатывает пустые значения и ошибки парсинга, возвращая пустой список `[]`

### `config.py`
Конфигурация. Берёт значения из переменных окружения:
- `SECRET_KEY`, `DATABASE_URL`, `VENICE_API_KEY`, `MODEL_NAME`, `EMBEDDING_MODEL`
- `SUPABASE_KEY`, `SUPABASE_URL`, `SUPABASE_STORAGE_BUCKET`
- `IMAGE_MODEL` — модель генерации изображений (Venice.ai)
- `IMAGE_API_URL` — URL API генерации изображений

### `db.py`
Содержит:
- `get_db()` — открывает соединение с PostgreSQL через psycopg2, возвращает connection с `RealDictCursor`
- `init_db()` — создаёт все таблицы (45+ таблиц) и индексы через `CREATE TABLE IF NOT EXISTS`
- Миграции для настроек чата (`temperature`, `top_p`, `top_k`, `max_tokens`, `enable_reasoning`, `model`, `group_id`, `frequency_penalty`, `presence_penalty`)
- **Таблицы тренировок:**
  - `training_series` (id, name, short_name, description, created_at)
  - `trainings` (id, series_id, content, publish_date, created_at)
  - `training_subscriptions` (id, user_id, series_id, UNIQUE)
  - `training_responses` (id, training_id, user_id, answer, image_url, status, ai_score, ai_comment, admin_score, admin_comment, created_at, updated_at, interactive_answers)
- **Миграции тренировок:**
  - `ALTER TABLE training_responses ADD COLUMN IF NOT EXISTS interactive_answers JSONB` — хранение результатов интерактивных заданий
- Создаёт таблицу `connection_requests` для системы заявок
- **Таблицы онлайн-досок:**
  - `whiteboards` (id, owner_id, title, share_token, bg_color, created_at, updated_at)
  - `whiteboard_strokes` (id, whiteboard_id, user_id, stroke_data, deleted, created_at) — штрихи с флагом мягкого удаления
  - `whiteboard_permissions` (whiteboard_id, user_id, can_draw, UNIQUE(whiteboard_id, user_id)) — индивидуальные права доступа
  - `whiteboard_group_permissions` (whiteboard_id, group_id, can_draw, UNIQUE(whiteboard_id, group_id)) — права для групп
- **Миграции досок:**
  - `ALTER TABLE whiteboard_strokes ADD COLUMN IF NOT EXISTS deleted BOOLEAN DEFAULT false` — мягкое удаление для корректной работы ластика
- **Таблица логов ИИ:**
  - `ai_logs` (id, created_at, user_id, endpoint, model, system_prompt, messages, tools, parameters, response_raw, response_content, tool_calls, finish_reason, duration_ms, prompt_tokens, completion_tokens, total_tokens, status, error_message)

### `auth.py`
Класс `User` для Flask-Login.
- `admin_required` — доступ только для роли `admin`
- `tester_required` — доступ для ролей `admin` и `tester`

### `ai.py`
Обёртки для Venice.ai API с поддержкой логирования:
- `query_ai_raw(messages, tools, temperature, max_tokens, model, top_p, top_k, enable_reasoning, frequency_penalty, presence_penalty, log_context)` — низкоуровневый вызов API. Если передан `log_context`, сохраняет полный лог запроса и ответа в БД.
- `query_ai()`, `ask_ai_chat(user_message, system_prompt, log_context)` — текстовый чат (используется для генерации тренировок и проверки ответов)
- `chat_with_ai(messages, tools, log_context, ...)` — мульти-тур чат с поддержкой vision, function calling и Agentic RAG (динамический поиск примеров). Внутри себя содержит функции `process_result` и `filter_reasoning_from_content`.
- `filter_reasoning_from_content(content)` — удаляет блоки reasoning (теперь является вложенной функцией внутри `chat_with_ai`)
- `generate_image_via_venice()` — генерация изображений, загрузка в Supabase Storage
- `get_embedding()` — embeddings для векторного поиска
- `cosine_similarity()` — косинусное сходство через NumPy

### `utils.py`
- `normalize_keywords()` — нормализация ключевых слов
- `load_tooltips()` — загрузка подсказок для UI
