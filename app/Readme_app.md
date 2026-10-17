# Папка app/ — ядро приложения

Содержит всю серверную логику: инициализацию Flask, конфигурацию, работу с БД, модели данных и маршруты.

## Файлы

### `__init__.py`
Фабрика приложения (`create_app()`). Регистрирует все blueprint'ы, включая `chat_bp`, инициализирует Flask-Login, вызывает `init_db()` при старте. Содержит `user_loader` для авторизации. Здесь же — маршрут для раздачи загруженных изображений и контекстные процессоры (tooltips, режим teacher/student).

**Важно:** `user_loader` обращается к колонкам по имени (`user_data['id']`, `user_data['email']`), а не по индексу — это требование `RealDictCursor` из psycopg2.

### `config.py`
Конфигурация. Берёт значения из переменных окружения:
- `SECRET_KEY` — ключ Flask-сессий
- `DATABASE_URL` — connection string PostgreSQL (автоматически приводится к `postgresql://` и добавляется `sslmode=require`)
- `VENICE_API_KEY` — ключ API Venice.ai
- `MODEL_NAME` — `openai-gpt-6-luna` (vision + function calling + reasoning)
- `EMBEDDING_MODEL` — `text-embedding-bge-m3`
- `SUPABASE_KEY` — Service Role Key для Storage API
- `SUPABASE_URL` — URL проекта (извлекается из DATABASE_URL если не задана явно)
- `SUPABASE_STORAGE_BUCKET` — имя бакета (по умолчанию `chat-images`)

### `db.py`
**Самый объёмный файл.** Содержит:
- `get_db()` — открывает соединение с PostgreSQL через psycopg2, возвращает connection с `RealDictCursor`
- `init_db()` — создаёт все таблицы (45+ таблиц) и индексы через `CREATE TABLE IF NOT EXISTS`

Таблицы сгруппированы:
1. Основные (users, login_history, saved_collections, knowledge_base, prompts)
2. CRM (teacher_profiles, student_profiles, teacher_students, lessons, transactions, notes)
3. Группы (groups, group_students, group_lessons, attendance, notes)
4. Банк задач (tasks, exam_variants, exam_variant_tasks)
5. Тесты (quiz_questions, quiz_variants, quiz_results, favorites)
6. Назначения (assigned_materials, assigned_variants, assigned_quizzes + групповые версии)
7. Видимость полей (assignment_field_visibility)
8. **Чаты генератора подборок** (chats, chat_messages) — добавлены при реализации агентского чата

### `auth.py`
Класс `User` для Flask-Login и декоратор `admin_required`.

### `ai.py`
Обёртки для Venice.ai API:
- `query_ai_raw()` — низкоуровневый вызов API с поддержкой tools (function calling) и vision
- `query_ai()` — простой вызов, возвращает только текст
- `ask_ai_chat()` — одно-тур вызов с system prompt
- `chat_with_ai()` — мульти-тур чат с поддержкой vision и function calling, возвращает `{text, tool_calls, raw}`
- `get_embedding()` — embeddings для векторного поиска
- `cosine_similarity()` — косинусное сходство через NumPy

### `utils.py`
Вспомогательные функции:
- `normalize_keywords()` — нормализация ключевых слов
- `load_tooltips()` — загрузка подсказок для UI

## Подпапки

- `models/` — функции работы с БД (CRUD для каждой сущности)
- `routes/` — Flask blueprint'ы (контроллеры)
