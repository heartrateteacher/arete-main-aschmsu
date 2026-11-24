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
- Включает миграции (`ALTER TABLE users ADD COLUMN IF NOT EXISTS username TEXT UNIQUE`)
- Создаёт таблицу `connection_requests` для системы заявок

### `auth.py`
Класс `User` для Flask-Login.
- `admin_required` — доступ только для роли `admin`
- `tester_required` — доступ для ролей `admin` и `tester`

### `ai.py`
Обёртки для Venice.ai API:
- `query_ai_raw()`, `query_ai()`, `ask_ai_chat()` — текстовый чат
- `chat_with_ai()` — мульти-тур чат с поддержкой vision и function calling
- `generate_image_via_venice()` — генерация изображений, загрузка в Supabase Storage
- `get_embedding()` — embeddings для векторного поиска
- `cosine_similarity()` — косинусное сходство через NumPy
- Подробное логирование (`[AI DEBUG]`, `[IMAGE DEBUG]`)

### `utils.py`
- `normalize_keywords()` — нормализация ключевых слов
- `load_tooltips()` — загрузка подсказок для UI
