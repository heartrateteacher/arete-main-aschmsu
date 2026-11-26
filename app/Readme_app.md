# Папка app/ — ядро приложения

Содержит всю серверную логику: инициализацию Flask, конфигурацию, работу с БД, модели данных и маршруты.

## Файлы

### `__init__.py`
Фабрика приложения (`create_app()`). Регистрирует все blueprint'ы, включая `chat_bp`, инициализирует Flask-Login, вызывает `init_db()` при старте. Содержит `user_loader` и контекстные процессоры (tooltips, режим teacher/student, счётчик заявок `pending_requests_count`).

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
- Миграции (`ALTER TABLE ADD COLUMN IF NOT EXISTS`) для новых полей таблицы `chats`:
  - `temperature REAL DEFAULT 0.7`
  - `top_p REAL DEFAULT 1.0`
  - `top_k INTEGER DEFAULT 40`
  - `max_tokens INTEGER DEFAULT 16000`
  - `enable_reasoning BOOLEAN DEFAULT false`
  - `model TEXT DEFAULT 'openai-gpt-6-luna'`
  - `group_id INTEGER`
  - `frequency_penalty REAL DEFAULT 0`
  - `presence_penalty REAL DEFAULT 0`
- Создаёт таблицу `connection_requests` для системы заявок

### `auth.py`
Класс `User` для Flask-Login.
- `admin_required` — доступ только для роли `admin`
- `tester_required` — доступ для ролей `admin` и `tester`

### `ai.py`
Обёртки для Venice.ai API:
- `query_ai_raw(messages, tools, temperature, max_tokens, model, top_p, top_k, enable_reasoning, frequency_penalty, presence_penalty)` — низкоуровневый вызов API
  - Параметры `top_p`, `top_k`, `frequency_penalty`, `presence_penalty` добавляются в запрос только если не `None`
  - `model` по умолчанию берётся из `Config.MODEL_NAME` (`openai-gpt-6-luna`)
  - `enable_reasoning` передаётся через `venice_parameters.enable_reasoning`
- `query_ai()`, `ask_ai_chat()` — текстовый чат
- `chat_with_ai(messages, tools, temperature, max_tokens, model, top_p, top_k, enable_reasoning, frequency_penalty, presence_penalty)` — мульти-тур чат с поддержкой vision и function calling
  - Возвращает dict: `{text, tool_calls, raw}`
  - При пустом ответе делает повторный запрос через 1 секунду
  - Fallback на `reasoning_content` если `content` пустой
  - Обработка `finish_reason == "length"` — возвращает сообщение про max_tokens
- `filter_reasoning_from_content(content)` — удаляет блоки reasoning:
  - ENCRYPTED_REASONING маркеры
  - Строки, начинающиеся с `"reasoning:"`
  - Фразы Venice.ai: `"I want to..."`, `"I'm considering..."`, `"I need..."`, `"I find..."`, `"I try..."`, `"Instead, I..."`, `"However, I..."`, `"Therefore, I..."` и др.
  - Очистка NUL-байтов (`\x00`)
- `generate_image_via_venice()` — генерация изображений, загрузка в Supabase Storage
- `get_embedding()` — embeddings для векторного поиска
- `cosine_similarity()` — косинусное сходство через NumPy
- Подробное логирование (`[AI DEBUG]`, `[IMAGE DEBUG]`)

### `utils.py`
- `normalize_keywords()` — нормализация ключевых слов
- `load_tooltips()` — загрузка подсказок для UI
