# Папка app/ — ядро приложения

Содержит всю серверную логику: инициализацию Flask, конфигурацию, работу с БД, модели данных и маршруты.

## Файлы

### `__init__.py`
Фабрика приложения (`create_app()`). Регистрирует все blueprint'ы, инициализирует Flask-Login, вызывает `init_db()` при старте. Содержит `user_loader` для авторизации. Здесь же — маршрут для раздачи загруженных изображений и контекстные процессоры (tooltips, режим teacher/student).

**Важно:** `user_loader` обращается к колонкам по имени (`user_data['id']`, `user_data['email']`), а не по индексу — это требование `RealDictCursor` из psycopg2.

### `config.py`
Конфигурация. Берёт значения из переменных окружения:
- `SECRET_KEY` — ключ Flask-сессий
- `DATABASE_URL` — connection string PostgreSQL
- `VENICE_API_KEY` — ключ API Venice.ai
- Константы API: URL chat completions, embeddings, названия моделей

### `db.py`
**Самый объёмный файл.** Содержит:
- `get_db()` — открывает соединение с PostgreSQL через psycopg2, возвращает connection с `RealDictCursor` (доступ к колонкам по имени)
- `init_db()` — создаёт все таблицы (40+ таблиц) и индексы через `CREATE TABLE IF NOT EXISTS`

Все таблицы сгруппированы:
1. Основные (users, login_history, saved_collections, knowledge_base, prompts)
2. CRM (teacher_profiles, student_profiles, teacher_students, lessons, transactions, notes)
3. Группы (groups, group_students, group_lessons, attendance, notes)
4. Банк задач (tasks, exam_variants, exam_variant_tasks)
5. Тесты (quiz_questions, quiz_variants, quiz_results, favorites)
6. Назначения (assigned_materials, assigned_variants, assigned_quizzes + групповые версии)
7. Видимость полей (assignment_field_visibility)

### `auth.py`
Класс `User` для Flask-Login и декоратор `admin_required`.

### `ai.py`
Обёртки для Venice.ai API:
- `ask_ai_chat()` — chat completions
- `get_embedding()` — embeddings для векторного поиска
- `cosine_similarity()` — косинусное сходство

### `utils.py`
Вспомогательные функции:
- `normalize_keywords()` — нормализация ключевых слов
- `load_tooltips()` — загрузка подсказок для UI

## Подпапки

- `models/` — функции работы с БД (CRUD для каждой сущности)
- `routes/` — Flask blueprint'ы (контроллеры)
