---

### 2. `Readme_app.md`

```markdown
# Папка app/ — ядро приложения

Содержит всю серверную логику: инициализацию Flask, конфигурацию, работу с БД, модели данных и маршруты.

## Файлы

### `__init__.py`
Фабрика приложения (`create_app()`). Регистрирует все blueprint'ы, включая `chat_bp`, инициализирует Flask-Login, вызывает `init_db()` при старте. Содержит `user_loader` и контекстные процессоры (tooltips, режим teacher/student).

### `config.py`
Конфигурация. Берёт значения из переменных окружения:
- `SECRET_KEY`, `DATABASE_URL`, `VENICE_API_KEY`, `MODEL_NAME`, `EMBEDDING_MODEL`
- `SUPABASE_KEY`, `SUPABASE_URL`, `SUPABASE_STORAGE_BUCKET`

### `db.py`
**Самый объёмный файл.** Содержит:
- `get_db()` — открывает соединение с PostgreSQL через psycopg2, возвращает connection с `RealDictCursor`
- `init_db()` — создаёт все таблицы (45+ таблиц) и индексы через `CREATE TABLE IF NOT EXISTS`
- Включает миграции (например, `ALTER TABLE knowledge_base ADD COLUMN IF NOT EXISTS type TEXT DEFAULT 'rules'`)

### `auth.py`
Класс `User` для Flask-Login.
- `admin_required` — доступ только для роли `admin`
- `tester_required` — доступ для ролей `admin` и `tester` (для конструкторов, каталога, банка задач)

### `ai.py`
Обёртки для Venice.ai API:
- `query_ai_raw()`, `query_ai()`, `ask_ai_chat()`
- `chat_with_ai()` — мульти-тур чат с поддержкой vision и function calling
- `get_embedding()` — embeddings для векторного поиска
- `cosine_similarity()` — косинусное сходство через NumPy

### `utils.py`
- `normalize_keywords()` — нормализация ключевых слов
- `load_tooltips()` — загрузка подсказок для UI
