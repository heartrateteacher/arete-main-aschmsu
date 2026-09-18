# Conversation: Привет. Я когда-то занимался web-проектом для помощи репетиторам. Потом забросил на какое-то время, 

***15.09.2026, 19:19:31 - User:***

Привет. Я когда-то занимался web-проектом для помощи репетиторам. Потом забросил на какое-то время, сейчас хочу вернуться к нему. Резюме этого проекта я тебе высылаю. Скажи, какие еще файлы нужно тебе прислать, чтобы ты разобрался в проекте и мы смогли продолжить работу?
На данном этапе я хочу перезалить проект на Render, а базу данных на supabase. 

---

***15.09.2026, 19:19:32 - Venice:***

Привет! Отличный проект, архитектура выглядит очень логичной и продуманной. С удовольствием помогу вернуть его к жизни и переехать на новые стеки. 

Переезд на Render и Supabase (PostgreSQL) — это отличное решение для масштабирования, но оно потребует изменения логики подключения к БД (замена встроенного `sqlite3` на `psycopg2` или асинхронные драйверы) и, возможно, небольшой адаптации SQL-запросов, так как синтаксис SQLite и PostgreSQL немного отличается (например, `AUTOINCREMENT` заменится на `SERIAL`, могут быть отличия в работе с JSON и регистрами строк).

Чтобы я смог вникнуть в код и мы могли безопасно спланировать миграцию, пришли мне следующие файлы:

**1. Конфигурация и запуск:**
- `run.py` (точка входа)
- `app/__init__.py` (инициализация Flask, регистрация Blueprints)
- `app/config.py` (как сейчас хранятся настройки и пути к БД)
- `requirements.txt` (или `Pipfile` / `pyproject.toml`, если используются) — чтобы понять текущие зависимости и добавить драйвер для Postgres.

**2. Логика базы данных:**
- `app/db.py` — **самый важный файл для миграции на Supabase.** Нужно посмотреть, как сейчас открывается соединение и выполняются запросы.
- Один-два файла из папки `app/models/` (например, `users.py` и `tasks.py`) — чтобы я мог оценить плотность SQL-запросов и выявить места, где может потребоваться адаптация синтаксиса под PostgreSQL.

**3. Деплой (если есть):**
- Если у тебя уже есть какие-то наработки для Docker (`Dockerfile`, `docker-compose.yml`) или конфиги для рендера (`render.yaml`) — тоже присылай.

**Пара уточняющих вопросов, чтобы мы двигались быстрее:**
1. У тебя уже создан проект на Supabase, или мы будем планировать этот шаг?
2. Есть ли у тебя дамп старой базы данных SQLite (`.db` / `.sqlite` файл), из которого нужно будет переносить данные, или мы стартуем с чистой базы?

---

***15.09.2026, 19:39:35 - User:***

Вот файлы, которые ты просил. Деплоев нет никаких. Сейчас проект лежит на pythonanywhere.com. Я создам новый аккаунт на GitHub, через него создам новые аккаунты в supabase и render, чтобы сделать все чисто. Пока никаких аккаунтов нет. 
Старая база данных есть, да. 

---

***15.09.2026, 19:39:36 - Venice:***

Спасибо, картина становится ясной. Я вижу несколько важных моментов, которые нужно учесть при миграции, но прежде чем я дам полный план, мне нужен **самый критичный файл** — `app/db.py`. 

Именно там, судя по всему, находится `init_db()` со всей схемой таблиц (CREATE TABLE) и функция `get_db()`, которая сейчас открывает соединение с SQLite. Без него я не смогу спланировать миграцию схемы на PostgreSQL.

Пока ты ищешь этот файл, вот что я уже заметил и что предстоит изменить:

**1. Плейсхолдеры в SQL-запросах**
SQLite использует `?`, PostgreSQL (через `psycopg2`) использует `%s`. Это затронет **каждый** запрос во всех файлах моделей. Пример:
```python
# Сейчас (SQLite):
cursor.execute("INSERT INTO tasks (...) VALUES (?, ?, ?)", (val1, val2, val3))

# Должно стать (PostgreSQL):
cursor.execute("INSERT INTO tasks (...) VALUES (%s, %s, %s)", (val1, val2, val3))
```

**2. Получение ID новой записи**
`cursor.lastrowid` не работает в PostgreSQL так же, как в SQLite. Придётся переписать на `RETURNING id`:
```python
# Сейчас:
cursor.execute("INSERT INTO users (...) VALUES (?, ?, ?)", (...))
user_id = cursor.lastrowid

# Должно стать:
cursor.execute("INSERT INTO users (...) VALUES (%s, %s, %s) RETURNING id", (...))
user_id = cursor.fetchone()[0]
```

**3. Регистрочувствительность `LIKE`**
В SQLite `LIKE` нечувствителен к регистру по умолчанию. В PostgreSQL — чувствителен. Там, где у тебя `LOWER(t.condition) LIKE ?`, это будет работать, но простой `LIKE` нужно будет заменить на `ILIKE`.

**4. Исключения**
`sqlite3.IntegrityError` в `users.py` нужно будет заменить на `psycopg2.errors.UniqueViolation`.

**5. Доступ к колонкам по имени**
Сейчас ты, судя по всему, используешь `sqlite3.Row` (доступ к `row['keywords']`). В `psycopg2` для этого нужен `RealDictCursor` или `DictCursor`.

**6. Flask-SQLAlchemy в requirements, но не используется**
В `requirements.txt` есть `Flask-SQLAlchemy`, `SQLAlchemy`, `Flask-Migrate` и `alembic`, но код моделей — чистый `sqlite3`. Это была подготовка к миграции, или эти зависимости просто подтянулись случайно?

Пришли `app/db.py`, и я смогу составить полный план миграции: схему таблиц под PostgreSQL, обновлённый `db.py`, и список всех правок по файлам моделей.

---

***15.09.2026, 19:45:24 - User:***

Вот файл. Давай начнем собирать новый репозиторий и деплоить все на Render и Supabase.

---

***15.09.2026, 19:45:27 - Venice:***

Отлично, теперь у меня полная картина. Давай разложим всё по полочкам и начнём.

## План миграции

**Шаг 1:** Создать новый репозиторий на GitHub
**Шаг 2:** Обновить `requirements.txt` (добавить `psycopg2-binary`, `gunicorn`, убрать лишнее)
**Шаг 3:** Переписать `config.py` — подключение к Supabase через `DATABASE_URL`
**Шаг 4:** Переписать `db.py` — `psycopg2` вместо `sqlite3`, схема под PostgreSQL
**Шаг 5:** Адаптировать все модели — `?` → `%s`, `lastrowid` → `RETURNING`, `LIKE` → `ILIKE`
**Шаг 6:** Добавить `render.yaml` и `.gitignore`
**Шаг 7:** Залить на GitHub → подключить Render
**Шаг 8:** Перенести данные из старой SQLite

Начнём с того, что ты создаёшь пустой репозиторий на GitHub. Пока он создаётся, вот первые файлы, которые нужно в него положить.

---

### 1. `requirements.txt` (обновлённый)

```txt
Flask==3.1.3
Flask-Login==0.6.3
psycopg2-binary==2.9.10
gunicorn==23.0.0
requests==2.32.5
Werkzeug==3.1.6
Jinja2==3.1.6
MarkupSafe==3.0.3
```

Убрал `Flask-SQLAlchemy`, `SQLAlchemy`, `Flask-Migrate`, `alembic` — они не используются, раз ты пишешь чистые SQL-запросы. Добавил `psycopg2-binary` (драйвер PostgreSQL) и `gunicorn` (WSGI-сервер для Render).

---

### 2. `config.py` (обновлённый)

```python
import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'очень_секретный_ключ_123')

    # Supabase PostgreSQL
    DATABASE_URL = os.environ.get('DATABASE_URL', '')

    # Настройки Venice.ai
    API_KEY = os.environ.get('VENICE_API_KEY', '')
    API_URL = "https://api.venice.ai/api/v1/chat/completions"
    MODEL_NAME = "zai-org-glm-4.7"
    EMBEDDING_URL = "https://api.venice.ai/api/v1/embeddings"
    EMBEDDING_MODEL = "text-embedding-bge-m3"
```

`DB_NAME` убрал — теперь берём `DATABASE_URL` из переменных окружения Render. Supabase даст тебе строку вида `postgresql://postgres.xxxx:password@aws-0-region.pooler.supabase.com:6543/postgres`.

---

### 3. `db.py` (полностью переписанный)

Это самый объёмный файл. Основные изменения:
- `sqlite3` → `psycopg2` с `RealDictCursor` (чтобы `row['column']` работало как раньше)
- `AUTOINCREMENT` → `SERIAL`
- Убраны `PRAGMA` (это специфично для SQLite)
- Дублирующиеся таблицы объединены (в старом коде `assigned_materials` и `assigned_group_materials` определялись дважды — я взял версию с `edited_at`)

```python
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from app.config import Config

def get_db():
    conn = psycopg2.connect(Config.DATABASE_URL)
    conn.cursor_factory = RealDictCursor
    conn.autocommit = False
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # === ОСНОВНЫЕ ТАБЛИЦЫ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'teacher',
        current_mode TEXT DEFAULT 'teacher'
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS login_history (
        id SERIAL PRIMARY KEY,
        user_id INTEGER,
        ip_address TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS saved_collections (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT,
        query_text TEXT,
        content TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS knowledge_base (
        id SERIAL PRIMARY KEY,
        title TEXT NOT NULL,
        content TEXT,
        keywords TEXT,
        embedding TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS generation_prompts (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        key TEXT NOT NULL UNIQUE,
        text TEXT NOT NULL,
        type TEXT DEFAULT 'generation',
        search_config TEXT
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS public_prompts (
        id SERIAL PRIMARY KEY,
        content TEXT NOT NULL,
        keywords TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS user_prompts (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        keywords TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # === ТАБЛИЦЫ CRM ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS teacher_profiles (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL UNIQUE,
        display_name TEXT,
        phone TEXT,
        default_hourly_rate INTEGER DEFAULT 1000,
        notes TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS student_profiles (
        id SERIAL PRIMARY KEY,
        user_id INTEGER,
        name TEXT NOT NULL DEFAULT 'Ученик',
        grade INTEGER,
        school TEXT,
        parent_contact TEXT,
        student_contact TEXT,
        goals TEXT,
        notes TEXT,
        status TEXT DEFAULT 'active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS teacher_students (
        id SERIAL PRIMARY KEY,
        teacher_user_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        display_name TEXT,
        grade INTEGER,
        school TEXT,
        parent_contact TEXT,
        student_contact TEXT,
        goals TEXT,
        subject TEXT,
        hourly_rate INTEGER,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        UNIQUE(teacher_user_id, student_profile_id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS lessons (
        id SERIAL PRIMARY KEY,
        student_profile_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        date DATE NOT NULL,
        duration INTEGER DEFAULT 60,
        topic TEXT,
        content TEXT,
        homework TEXT,
        homework_status TEXT DEFAULT 'given',
        notes TEXT,
        price INTEGER,
        paid INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS student_topics (
        id SERIAL PRIMARY KEY,
        student_profile_id INTEGER NOT NULL,
        topic TEXT NOT NULL,
        level TEXT DEFAULT 'not_started',
        last_practiced DATE,
        notes TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS transactions (
        id SERIAL PRIMARY KEY,
        student_profile_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        amount INTEGER NOT NULL,
        trans_type TEXT NOT NULL,
        description TEXT,
        lesson_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (lesson_id) REFERENCES lessons(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS student_notes (
        id SERIAL PRIMARY KEY,
        student_profile_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS student_progress_notes (
        id SERIAL PRIMARY KEY,
        student_profile_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS teacher_notes (
        id SERIAL PRIMARY KEY,
        teacher_user_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    # === ТАБЛИЦЫ ДЛЯ ГРУПП ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS groups (
        id SERIAL PRIMARY KEY,
        teacher_user_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        subject TEXT,
        hourly_rate INTEGER,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS group_students (
        id SERIAL PRIMARY KEY,
        group_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        hourly_rate INTEGER,
        joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (group_id) REFERENCES groups(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        UNIQUE(group_id, student_profile_id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS group_lessons (
        id SERIAL PRIMARY KEY,
        group_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        date DATE NOT NULL,
        duration INTEGER DEFAULT 60,
        topic TEXT,
        content TEXT,
        homework TEXT,
        homework_status TEXT DEFAULT 'given',
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (group_id) REFERENCES groups(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS group_lesson_attendance (
        id SERIAL PRIMARY KEY,
        group_lesson_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        attended INTEGER DEFAULT 1,
        paid INTEGER DEFAULT 0,
        FOREIGN KEY (group_lesson_id) REFERENCES group_lessons(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS group_notes (
        id SERIAL PRIMARY KEY,
        group_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (group_id) REFERENCES groups(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS group_progress_notes (
        id SERIAL PRIMARY KEY,
        group_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (group_id) REFERENCES groups(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS student_group_notes (
        id SERIAL PRIMARY KEY,
        group_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (group_id) REFERENCES groups(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    # === БАНК ЗАДАЧ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS tasks (
        id SERIAL PRIMARY KEY,
        condition TEXT NOT NULL,
        hint TEXT,
        solution TEXT,
        answer TEXT,
        keywords TEXT,
        user_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    # === ВАРИАНТЫ И ШАБЛОНЫ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS exam_variants (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS exam_variant_tasks (
        id SERIAL PRIMARY KEY,
        variant_id INTEGER NOT NULL,
        task_id INTEGER NOT NULL,
        position INTEGER,
        keywords TEXT,
        FOREIGN KEY (variant_id) REFERENCES exam_variants(id),
        FOREIGN KEY (task_id) REFERENCES tasks(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS exam_templates (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS exam_template_blocks (
        id SERIAL PRIMARY KEY,
        template_id INTEGER NOT NULL,
        position INTEGER,
        count INTEGER,
        keywords TEXT,
        FOREIGN KEY (template_id) REFERENCES exam_templates(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS favorite_tasks (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        task_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (task_id) REFERENCES tasks(id),
        UNIQUE(user_id, task_id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS catalog_templates (
        id SERIAL PRIMARY KEY,
        title TEXT,
        keywords TEXT,
        blocks TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # === БАНК ТЕСТОВЫХ ВОПРОСОВ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_questions (
        id SERIAL PRIMARY KEY,
        type TEXT NOT NULL DEFAULT 'multiple_choice',
        question TEXT NOT NULL,
        options TEXT,
        allow_multiple INTEGER DEFAULT 0,
        correct_answer TEXT NOT NULL,
        case_sensitive INTEGER DEFAULT 0,
        acceptable_answers TEXT,
        explanation TEXT,
        keywords TEXT,
        user_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_variants (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_variant_questions (
        id SERIAL PRIMARY KEY,
        variant_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        position INTEGER,
        keywords TEXT,
        FOREIGN KEY (variant_id) REFERENCES quiz_variants(id),
        FOREIGN KEY (question_id) REFERENCES quiz_questions(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_results (
        id SERIAL PRIMARY KEY,
        variant_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        student_profile_id INTEGER,
        answers TEXT,
        score INTEGER,
        total INTEGER,
        assigned_quiz_id INTEGER,
        assignment_type TEXT DEFAULT 'individual',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (variant_id) REFERENCES quiz_variants(id),
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS favorite_questions (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        created_at TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (question_id) REFERENCES quiz_questions(id),
        UNIQUE(user_id, question_id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_templates (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        created_at TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_template_blocks (
        id SERIAL PRIMARY KEY,
        template_id INTEGER NOT NULL,
        position INTEGER NOT NULL,
        count INTEGER NOT NULL,
        keywords TEXT,
        question_type TEXT NOT NULL DEFAULT 'multiple_choice',
        FOREIGN KEY (template_id) REFERENCES quiz_templates(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS catalog_quiz_templates (
        id SERIAL PRIMARY KEY,
        title TEXT NOT NULL,
        keywords TEXT,
        blocks TEXT NOT NULL,
        created_at TEXT
    )''')

    # === НАЗНАЧЕННЫЕ МАТЕРИАЛЫ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS assigned_materials (
        id SERIAL PRIMARY KEY,
        collection_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        title TEXT,
        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'assigned',
        edited_at TEXT,
        notes TEXT,
        FOREIGN KEY (collection_id) REFERENCES saved_collections(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS assigned_group_materials (
        id SERIAL PRIMARY KEY,
        collection_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        group_id INTEGER NOT NULL,
        title TEXT,
        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'assigned',
        edited_at TEXT,
        notes TEXT,
        FOREIGN KEY (collection_id) REFERENCES saved_collections(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (group_id) REFERENCES groups(id)
    )''')

    # === НАЗНАЧЕННЫЕ ПОДБОРКИ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS assigned_variants (
        id SERIAL PRIMARY KEY,
        variant_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        title TEXT,
        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'assigned',
        edited_at TEXT,
        notes TEXT,
        FOREIGN KEY (variant_id) REFERENCES exam_variants(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS assigned_group_variants (
        id SERIAL PRIMARY KEY,
        variant_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        group_id INTEGER NOT NULL,
        title TEXT,
        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'assigned',
        edited_at TEXT,
        notes TEXT,
        FOREIGN KEY (variant_id) REFERENCES exam_variants(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (group_id) REFERENCES groups(id)
    )''')

    # === НАЗНАЧЕННЫЕ ТЕСТЫ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS assigned_quizzes (
        id SERIAL PRIMARY KEY,
        quiz_variant_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        title TEXT,
        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'assigned',
        edited_at TEXT,
        notes TEXT,
        FOREIGN KEY (quiz_variant_id) REFERENCES quiz_variants(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS assigned_group_quizzes (
        id SERIAL PRIMARY KEY,
        quiz_variant_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        group_id INTEGER NOT NULL,
        title TEXT,
        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'assigned',
        edited_at TEXT,
        notes TEXT,
        FOREIGN KEY (quiz_variant_id) REFERENCES quiz_variants(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (group_id) REFERENCES groups(id)
    )''')

    # === ВИДИМОСТЬ ПОЛЕЙ НАЗНАЧЕНИЙ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS assignment_field_visibility (
        id SERIAL PRIMARY KEY,
        assignment_type TEXT NOT NULL,
        assignment_id INTEGER NOT NULL,
        task_position INTEGER NOT NULL,
        show_task INTEGER DEFAULT 1,
        show_hint INTEGER DEFAULT 0,
        show_solution INTEGER DEFAULT 0,
        show_answer INTEGER DEFAULT 0,
        show_explanation INTEGER DEFAULT 0,
        UNIQUE(assignment_type, assignment_id, task_position)
    )''')

    # === ИНДЕКСЫ ===
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_favorite_questions_user ON favorite_questions(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_favorite_questions_question ON favorite_questions(question_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_templates_user ON quiz_templates(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_template_blocks_template ON quiz_template_blocks(template_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_afv_type_id ON assignment_field_visibility(assignment_type, assignment_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON tasks(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_tasks_keywords ON tasks(keywords)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_exam_variants_user ON exam_variants(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_exam_variant_tasks_variant ON exam_variant_tasks(variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_exam_variant_tasks_task ON exam_variant_tasks(task_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_exam_templates_user ON exam_templates(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_exam_template_blocks_template ON exam_template_blocks(template_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_questions_user ON quiz_questions(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_questions_keywords ON quiz_questions(keywords)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_variants_user ON quiz_variants(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_variant_questions_variant ON quiz_variant_questions(variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_variant_questions_question ON quiz_variant_questions(question_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_results_variant ON quiz_results(variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_results_user ON quiz_results(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_results_student ON quiz_results(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_results_assigned ON quiz_results(assigned_quiz_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_results_assignment_type ON quiz_results(assignment_type)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_saved_collections_user ON saved_collections(user_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_student_notes_student ON student_notes(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_student_notes_teacher ON student_notes(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_progress_notes_student ON student_progress_notes(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_progress_notes_teacher ON student_progress_notes(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_teacher_notes_teacher ON teacher_notes(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_teacher_notes_student ON teacher_notes(student_profile_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_teacher_students_teacher ON teacher_students(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_teacher_students_student ON teacher_students(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_student_profiles_user ON student_profiles(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_teacher_profiles_user ON teacher_profiles(user_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_lessons_student ON lessons(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_lessons_teacher ON lessons(teacher_user_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_student ON transactions(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_teacher ON transactions(teacher_user_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_groups_teacher ON groups(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_group_students_group ON group_students(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_group_students_student ON group_students(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_group_lessons_group ON group_lessons(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_group_notes_group ON group_notes(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_group_progress_group ON group_progress_notes(group_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_materials_teacher ON assigned_materials(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_materials_student ON assigned_materials(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_materials_collection ON assigned_materials(collection_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_materials_teacher ON assigned_group_materials(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_materials_group ON assigned_group_materials(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_materials_collection ON assigned_group_materials(collection_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_variants_teacher ON assigned_variants(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_variants_student ON assigned_variants(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_variants_variant ON assigned_variants(variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_variants_teacher ON assigned_group_variants(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_variants_group ON assigned_group_variants(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_variants_variant ON assigned_group_variants(variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_quizzes_teacher ON assigned_quizzes(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_quizzes_student ON assigned_quizzes(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_quizzes_quiz ON assigned_quizzes(quiz_variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_quizzes_teacher ON assigned_group_quizzes(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_quizzes_group ON assigned_group_quizzes(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_quizzes_quiz ON assigned_group_quizzes(quiz_variant_id)')

    conn.commit()
    conn.close()
```

---

### 4. `render.yaml` (новый файл)

```yaml
services:
  - type: web
    name: arete
    runtime: python
    buildCommand: pip install -r requirements.txt
    startCommand: gunicorn run:app
    envVars:
      - key: SECRET_KEY
        generateValue: true
      - key: DATABASE_URL
        sync: false
      - key: VENICE_API_KEY
        sync: false
```

---

### 5. `.gitignore` (новый файл)

```
__pycache__/
*.pyc
*.db
*.sqlite
.env
venv/
.venv/
static/uploads/images/*
```

---

### 6. `run.py` (без изменений)

Остаётся как есть — `gunicorn run:app` найдёт `app` автоматически.

---

## Что дальше

Твои действия:
1. Создай пустой репозиторий на GitHub
2. Положи туда всю структуру проекта из PythonAnywhere (все папки `app/`, `templates/`, `static/`, `data/`)
3. Замени файлы `requirements.txt`, `config.py`, `db.py` на те, что я дал выше
4. Добавь `render.yaml` и `.gitignore` в корень

Пока ты это делаешь, подготовься к следующему шагу — **адаптации моделей**. Тебе нужно будет прислать мне все файлы из `app/models/`, чтобы я переписал SQL-запросы. Их много, но изменения механические:
- `?` → `%s` во всех запросах
- `cursor.lastrowid` → `RETURNING id`
- `sqlite3.IntegrityError` → `psycopg2.errors.UniqueViolation`
- `LIKE` → `ILIKE` там, где нужна нечувствительность к регистру

Когда будешь готов, присылай модели по очереди — начнём с самых важных.

---

***15.09.2026, 19:59:29 - User:***

Вот файлы из app/models.

---

***15.09.2026, 19:59:30 - Venice:***

Отлично, теперь у меня есть все модели. Я переписал каждый файл: заменил `?` на `%s`, `cursor.lastrowid` на `RETURNING id`, `LIKE` на `ILIKE` там где нужна нечувствительность к регистру, убрал `import sqlite3`, заменил `sqlite3.IntegrityError` на `psycopg2.errors.UniqueViolation`, и исправил SQLite-специфичные функции дат в `lessons.py`.

Вот все обновлённые файлы моделей:

---

### `app/models/assignments.py`

```python
from app.db import get_db

# === НАЗНАЧЕННЫЕ МАТЕРИАЛЫ (дополнения) ===

def get_assigned_materials_by_student(student_profile_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT am.*, sc.title as collection_title, sc.content, sc.query_text
        FROM assigned_materials am
        JOIN saved_collections sc ON am.collection_id = sc.id
        WHERE am.student_profile_id = %s AND am.teacher_user_id = %s
        ORDER BY am.assigned_date DESC
    ''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_materials_by_group(group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT agm.*, sc.title as collection_title, sc.content, sc.query_text
        FROM assigned_group_materials agm
        JOIN saved_collections sc ON agm.collection_id = sc.id
        WHERE agm.group_id = %s
        ORDER BY agm.assigned_date DESC
    ''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_assigned_material(assignment_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assigned_materials WHERE id = %s AND teacher_user_id = %s', (assignment_id, teacher_id))
    conn.commit()
    conn.close()

def delete_assigned_group_material(assignment_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assigned_group_materials WHERE id = %s AND teacher_user_id = %s', (assignment_id, teacher_id))
    conn.commit()
    conn.close()

# === НАЗНАЧЕННЫЕ ПОДБОРКИ ===

def assign_variant_to_student(variant_id, teacher_id, student_profile_id, title=None):
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM exam_variants WHERE id = %s', (variant_id,))
        v = cursor.fetchone()
        title = v['title'] if v else 'Подборка'
    cursor.execute('''
        INSERT INTO assigned_variants (variant_id, teacher_user_id, student_profile_id, title)
        VALUES (%s, %s, %s, %s) RETURNING id
    ''', (variant_id, teacher_id, student_profile_id, title))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id

def assign_variant_to_group(variant_id, teacher_id, group_id, title=None):
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM exam_variants WHERE id = %s', (variant_id,))
        v = cursor.fetchone()
        title = v['title'] if v else 'Подборка'
    cursor.execute('''
        INSERT INTO assigned_group_variants (variant_id, teacher_user_id, group_id, title)
        VALUES (%s, %s, %s, %s) RETURNING id
    ''', (variant_id, teacher_id, group_id, title))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id

def get_assigned_variants_by_student(student_profile_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT av.*, ev.title as variant_title
        FROM assigned_variants av
        JOIN exam_variants ev ON av.variant_id = ev.id
        WHERE av.student_profile_id = %s AND av.teacher_user_id = %s
        ORDER BY av.assigned_date DESC
    ''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_variants_by_group(group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT agv.*, ev.title as variant_title, g.name as group_name
        FROM assigned_group_variants agv
        JOIN exam_variants ev ON agv.variant_id = ev.id
        JOIN groups g ON agv.group_id = g.id
        WHERE agv.group_id = %s
        ORDER BY agv.assigned_date DESC
    ''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_variant(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT av.*, ev.title as variant_title
        FROM assigned_variants av
        JOIN exam_variants ev ON av.variant_id = ev.id
        WHERE av.id = %s
    ''', (assignment_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def delete_assigned_variant(assignment_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assigned_variants WHERE id = %s AND teacher_user_id = %s', (assignment_id, teacher_id))
    conn.commit()
    conn.close()

def delete_assigned_group_variant(assignment_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assigned_group_variants WHERE id = %s AND teacher_user_id = %s', (assignment_id, teacher_id))
    conn.commit()
    conn.close()

def mark_variant_viewed(assignment_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE assigned_variants SET status = %s WHERE id = %s AND student_profile_id = %s', ('viewed', assignment_id, student_profile_id))
    conn.commit()
    conn.close()

# === НАЗНАЧЕННЫЕ ТЕСТЫ ===

def assign_quiz_to_student(quiz_variant_id, teacher_id, student_profile_id, title=None):
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM quiz_variants WHERE id = %s', (quiz_variant_id,))
        v = cursor.fetchone()
        title = v['title'] if v else 'Тест'
    cursor.execute('''
        INSERT INTO assigned_quizzes (quiz_variant_id, teacher_user_id, student_profile_id, title)
        VALUES (%s, %s, %s, %s) RETURNING id
    ''', (quiz_variant_id, teacher_id, student_profile_id, title))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id

def assign_quiz_to_group(quiz_variant_id, teacher_id, group_id, title=None):
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM quiz_variants WHERE id = %s', (quiz_variant_id,))
        v = cursor.fetchone()
        title = v['title'] if v else 'Тест'
    cursor.execute('''
        INSERT INTO assigned_group_quizzes (quiz_variant_id, teacher_user_id, group_id, title)
        VALUES (%s, %s, %s, %s) RETURNING id
    ''', (quiz_variant_id, teacher_id, group_id, title))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id

def get_assigned_quizzes_by_student(student_profile_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT aq.*, qv.title as quiz_title
        FROM assigned_quizzes aq
        JOIN quiz_variants qv ON aq.quiz_variant_id = qv.id
        WHERE aq.student_profile_id = %s AND aq.teacher_user_id = %s
        ORDER BY aq.assigned_date DESC
    ''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_quizzes_by_group(group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT agq.*, qv.title as quiz_title, g.name as group_name
        FROM assigned_group_quizzes agq
        JOIN quiz_variants qv ON agq.quiz_variant_id = qv.id
        JOIN groups g ON agq.group_id = g.id
        WHERE agq.group_id = %s
        ORDER BY agq.assigned_date DESC
    ''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_quiz(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT aq.*, qv.title as quiz_title
        FROM assigned_quizzes aq
        JOIN quiz_variants qv ON aq.quiz_variant_id = qv.id
        WHERE aq.id = %s
    ''', (assignment_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_assigned_group_quiz(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT agq.*, qv.title as quiz_title, g.name as group_name
        FROM assigned_group_quizzes agq
        JOIN quiz_variants qv ON agq.quiz_variant_id = qv.id
        JOIN groups g ON agq.group_id = g.id
        WHERE agq.id = %s
    ''', (assignment_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def delete_assigned_quiz(assignment_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assigned_quizzes WHERE id = %s AND teacher_user_id = %s', (assignment_id, teacher_id))
    conn.commit()
    conn.close()

def delete_assigned_group_quiz(assignment_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assigned_group_quizzes WHERE id = %s AND teacher_user_id = %s', (assignment_id, teacher_id))
    conn.commit()
    conn.close()

def mark_quiz_viewed(assignment_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE assigned_quizzes SET status = %s WHERE id = %s AND student_profile_id = %s', ('viewed', assignment_id, student_profile_id))
    conn.commit()
    conn.close()

# === РЕЗУЛЬТАТЫ ТЕСТОВ ===

def save_quiz_result_detailed(variant_id, user_id, student_profile_id, answers, score, total, assigned_quiz_id=None, assignment_type='individual'):
    import json
    conn = get_db()
    cursor = conn.cursor()
    if isinstance(answers, dict):
        answers = json.dumps(answers, ensure_ascii=False)
    cursor.execute('''
        INSERT INTO quiz_results (variant_id, user_id, student_profile_id, answers, score, total, assigned_quiz_id, assignment_type)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id
    ''', (variant_id, user_id, student_profile_id, answers, score, total, assigned_quiz_id, assignment_type))
    result_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return result_id

def get_quiz_results_for_assignment(assigned_quiz_id, assignment_type='individual'):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT qr.*, sp.name as student_name
        FROM quiz_results qr
        LEFT JOIN student_profiles sp ON qr.student_profile_id = sp.id
        WHERE qr.assigned_quiz_id = %s AND qr.assignment_type = %s
        ORDER BY qr.created_at DESC
    ''', (assigned_quiz_id, assignment_type))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_quiz_result(result_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM quiz_results WHERE id = %s', (result_id,))
    row = cursor.fetchone()
    conn.close()
    return row

# === ДЛЯ СТУДЕНТА: ВСЕ НАЗНАЧЕНИЯ ===

def get_all_assigned_to_student(student_profile_id):
    """Получить все назначения для ученика (от всех учителей)"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT am.*, u.email as teacher_email, ts.display_name as teacher_name
        FROM assigned_materials am
        JOIN users u ON am.teacher_user_id = u.id
        LEFT JOIN teacher_students ts ON ts.teacher_user_id = u.id AND ts.student_profile_id = %s
        WHERE am.student_profile_id = %s
        ORDER BY am.assigned_date DESC
    ''', (student_profile_id, student_profile_id))
    materials = cursor.fetchall()

    cursor.execute('''
        SELECT av.*, ev.title as variant_title, u.email as teacher_email, ts.display_name as teacher_name
        FROM assigned_variants av
        JOIN exam_variants ev ON av.variant_id = ev.id
        JOIN users u ON av.teacher_user_id = u.id
        LEFT JOIN teacher_students ts ON ts.teacher_user_id = u.id AND ts.student_profile_id = %s
        WHERE av.student_profile_id = %s
        ORDER BY av.assigned_date DESC
    ''', (student_profile_id, student_profile_id))
    variants = cursor.fetchall()

    cursor.execute('''
        SELECT aq.*, qv.title as quiz_title, u.email as teacher_email, ts.display_name as teacher_name
        FROM assigned_quizzes aq
        JOIN quiz_variants qv ON aq.quiz_variant_id = qv.id
        JOIN users u ON aq.teacher_user_id = u.id
        LEFT JOIN teacher_students ts ON ts.teacher_user_id = u.id AND ts.student_profile_id = %s
        WHERE aq.student_profile_id = %s
        ORDER BY aq.assigned_date DESC
    ''', (student_profile_id, student_profile_id))
    quizzes = cursor.fetchall()

    conn.close()
    return materials, variants, quizzes

def get_all_assigned_to_group(group_id):
    """Получить все назначения для группы"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT agm.*, sc.title as collection_title, g.name as group_name
        FROM assigned_group_materials agm
        JOIN saved_collections sc ON agm.collection_id = sc.id
        JOIN groups g ON agm.group_id = g.id
        WHERE agm.group_id = %s
        ORDER BY agm.assigned_date DESC
    ''', (group_id,))
    materials = cursor.fetchall()

    cursor.execute('''
        SELECT agv.*, ev.title as variant_title, g.name as group_name
        FROM assigned_group_variants agv
        JOIN exam_variants ev ON agv.variant_id = ev.id
        JOIN groups g ON agv.group_id = g.id
        WHERE agv.group_id = %s
        ORDER BY agv.assigned_date DESC
    ''', (group_id,))
    variants = cursor.fetchall()

    cursor.execute('''
        SELECT agq.*, qv.title as quiz_title, g.name as group_name
        FROM assigned_group_quizzes agq
        JOIN quiz_variants qv ON agq.quiz_variant_id = qv.id
        JOIN groups g ON agq.group_id = g.id
        WHERE agq.group_id = %s
        ORDER BY agq.assigned_date DESC
    ''', (group_id,))
    quizzes = cursor.fetchall()

    conn.close()
    return materials, variants, quizzes

def get_assigned_group_variant(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT agv.*, ev.title as variant_title, g.name as group_name
        FROM assigned_group_variants agv
        JOIN exam_variants ev ON agv.variant_id = ev.id
        JOIN groups g ON agv.group_id = g.id
        WHERE agv.id = %s
    ''', (assignment_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def mark_group_variant_viewed(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE assigned_group_variants SET status = %s WHERE id = %s', ('viewed', assignment_id))
    conn.commit()
    conn.close()

def mark_group_quiz_viewed(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE assigned_group_quizzes SET status = %s WHERE id = %s', ('viewed', assignment_id))
    conn.commit()
    conn.close()

def get_quiz_results_for_group_assignment(assigned_group_quiz_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT qr.*, sp.name as student_name, ts.display_name as display_name
        FROM quiz_results qr
        LEFT JOIN student_profiles sp ON qr.student_profile_id = sp.id
        LEFT JOIN teacher_students ts ON ts.student_profile_id = sp.id
        WHERE qr.assigned_quiz_id = %s AND qr.assignment_type = 'group'
        ORDER BY qr.created_at DESC
    ''', (assigned_group_quiz_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_students_in_group(group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT sp.id, ts.display_name as name
        FROM group_students gs
        JOIN student_profiles sp ON gs.student_profile_id = sp.id
        LEFT JOIN teacher_students ts ON ts.student_profile_id = sp.id
        WHERE gs.group_id = %s
    ''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

# === ВИДИМОСТЬ ПОЛЕЙ НАЗНАЧЕНИЙ ===

def save_field_visibility(assignment_type, assignment_id, visibility_settings):
    """
    Сохранить настройки видимости полей для назначения.
    visibility_settings — список словарей:
    [{'position': 1, 'show_task': 1, 'show_hint': 0, 'show_solution': 0, 'show_answer': 0, 'show_explanation': 0}, ...]
    """
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('DELETE FROM assignment_field_visibility WHERE assignment_type = %s AND assignment_id = %s',
                   (assignment_type, assignment_id))

    for setting in visibility_settings:
        cursor.execute('''INSERT INTO assignment_field_visibility
                          (assignment_type, assignment_id, task_position, show_task, show_hint, show_solution, show_answer, show_explanation)
                          VALUES (%s, %s, %s, %s, %s, %s, %s, %s)''',
                       (assignment_type, assignment_id, setting['position'],
                        setting.get('show_task', 1), setting.get('show_hint', 0),
                        setting.get('show_solution', 0), setting.get('show_answer', 0),
                        setting.get('show_explanation', 0)))

    conn.commit()
    conn.close()


def get_field_visibility(assignment_type, assignment_id):
    """
    Получить настройки видимости полей для назначения.
    Возвращает словарь: {position: {show_task, show_hint, show_solution, show_answer, show_explanation}}
    Если настроек нет — возвращает None (означает «показывать всё»).
    """
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT task_position, show_task, show_hint, show_solution, show_answer, show_explanation
                      FROM assignment_field_visibility
                      WHERE assignment_type = %s AND assignment_id = %s
                      ORDER BY task_position''',
                   (assignment_type, assignment_id))
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return None

    result = {}
    for row in rows:
        result[row['task_position']] = {
            'show_task': row['show_task'],
            'show_hint': row['show_hint'],
            'show_solution': row['show_solution'],
            'show_answer': row['show_answer'],
            'show_explanation': row['show_explanation']
        }
    return result
```

---

### `app/models/catalog.py`

```python
import json
from app.db import get_db

# --- ПРОМПТЫ ---
def get_all_prompts():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, key, text, type FROM generation_prompts ORDER BY name")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_generation_prompts():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, key, text, type, search_config FROM generation_prompts WHERE type='generation' ORDER BY name")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_prompt_by_id(p_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, key, text, type, search_config FROM generation_prompts WHERE id=%s", (p_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_prompt_by_key(key):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT text FROM generation_prompts WHERE key=%s", (key,))
    row = cursor.fetchone()
    conn.close()
    return row['text'] if row else None

def update_prompt(p_id, name, key, text, p_type, search_config=None):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE generation_prompts SET name=%s, key=%s, text=%s, type=%s, search_config=%s WHERE id=%s", (name, key, text, p_type, search_config, p_id))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error updating prompt: {e}")
        return False
    finally:
        conn.close()

def add_prompt(name, key, text, p_type, search_config=None):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO generation_prompts (name, key, text, type, search_config) VALUES (%s, %s, %s, %s, %s)", (name, key, text, p_type, search_config))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error adding prompt: {e}")
        return False
    finally:
        conn.close()

def delete_prompt(p_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM generation_prompts WHERE id=%s", (p_id,))
    conn.commit()
    conn.close()

def get_parse_prompts():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, key, text FROM generation_prompts WHERE type='parsing' ORDER BY name")
    rows = cursor.fetchall()
    conn.close()
    return rows

# --- ПУБЛИЧНЫЕ ПРОМПТЫ ---
def get_public_prompts():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, content, keywords FROM public_prompts ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_public_prompt_by_id(p_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, content, keywords FROM public_prompts WHERE id=%s", (p_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def add_public_prompt(content, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO public_prompts (content, keywords) VALUES (%s, %s)", (content, keywords))
    conn.commit()
    conn.close()

def update_public_prompt(p_id, content, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE public_prompts SET content=%s, keywords=%s WHERE id=%s", (content, keywords, p_id))
    conn.commit()
    conn.close()

def delete_public_prompt(p_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM public_prompts WHERE id=%s", (p_id,))
    conn.commit()
    conn.close()

# --- ИЗБРАННЫЕ ПРОМПТЫ ---
def get_user_prompts(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, content, keywords FROM user_prompts WHERE user_id=%s ORDER BY created_at DESC", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_user_prompt_by_id(p_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, content, keywords FROM user_prompts WHERE id=%s AND user_id=%s", (p_id, user_id))
    row = cursor.fetchone()
    conn.close()
    return row

def add_user_prompt(user_id, content, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO user_prompts (user_id, content, keywords) VALUES (%s, %s, %s) RETURNING id", (user_id, content, keywords))
    p_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return p_id

def update_user_prompt(p_id, user_id, content, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE user_prompts SET content=%s, keywords=%s WHERE id=%s AND user_id=%s", (content, keywords, p_id, user_id))
    conn.commit()
    conn.close()

def delete_user_prompt(p_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM user_prompts WHERE id=%s AND user_id=%s", (p_id, user_id))
    conn.commit()
    conn.close()

# --- КАТАЛОГ ШАБЛОНОВ ---
def get_catalog_templates():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, keywords, blocks, created_at FROM catalog_templates ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    templates = []
    for row in rows:
        t = dict(row)
        try:
            t['block_count'] = len(json.loads(t['blocks'])) if t['blocks'] else 0
        except:
            t['block_count'] = 0
        templates.append(t)
    return templates

def get_catalog_template_by_id(t_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, keywords, blocks, created_at FROM catalog_templates WHERE id=%s", (t_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def add_catalog_template(title, keywords, blocks):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO catalog_templates (title, keywords, blocks) VALUES (%s, %s, %s)", (title, keywords, blocks))
    conn.commit()
    conn.close()

def update_catalog_template(t_id, title, keywords, blocks):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE catalog_templates SET title=%s, keywords=%s, blocks=%s WHERE id=%s", (title, keywords, blocks, t_id))
    conn.commit()
    conn.close()

def delete_catalog_template(t_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM catalog_templates WHERE id=%s", (t_id,))
    conn.commit()
    conn.close()

def get_catalog_template_keywords():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT keywords FROM catalog_templates WHERE keywords IS NOT NULL AND keywords != ''")
    rows = cursor.fetchall()
    conn.close()
    keywords = set()
    for row in rows:
        if row['keywords']:
            parts = [k.strip().lower() for k in row['keywords'].split(',') if k.strip()]
            keywords.update(parts)
    return sorted(list(keywords))
```

---

### `app/models/collections.py`

```python
from app.db import get_db

def save_collection(user_id, title, query, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO saved_collections (user_id, title, query_text, content) VALUES (%s, %s, %s, %s) RETURNING id", (user_id, title, query, content))
    collection_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return collection_id

def get_user_collections(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, created_at, content FROM saved_collections WHERE user_id = %s ORDER BY created_at DESC", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_collection(coll_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM saved_collections WHERE id = %s", (coll_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def update_collection(coll_id, title, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE saved_collections SET title=%s, content=%s WHERE id=%s", (title, content, coll_id))
    conn.commit()
    conn.close()

def delete_collection(coll_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM saved_collections WHERE id=%s", (coll_id,))
    conn.commit()
    conn.close()

def assign_collection_to_students(teacher_id, collection_id, student_ids, title=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT title, query_text, content FROM saved_collections WHERE id = %s', (collection_id,))
    coll = cursor.fetchone()
    if not coll:
        conn.close()
        return False
    if not title:
        title = coll['title']
    for student_id in student_ids:
        cursor.execute('''SELECT id FROM assigned_materials WHERE collection_id = %s AND student_profile_id = %s AND teacher_user_id = %s''', (collection_id, student_id, teacher_id))
        if cursor.fetchone():
            continue
        cursor.execute('''INSERT INTO assigned_materials (collection_id, teacher_user_id, student_profile_id, title) VALUES (%s, %s, %s, %s)''', (collection_id, teacher_id, student_id, title))
    conn.commit()
    conn.close()
    return True

def get_assigned_to_teacher(teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.id, am.collection_id, am.title, am.assigned_date, am.status, ts.display_name as student_name FROM assigned_materials am JOIN teacher_students ts ON am.student_profile_id = ts.student_profile_id WHERE am.teacher_user_id = %s AND ts.teacher_user_id = %s ORDER BY am.assigned_date DESC''', (teacher_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_to_student(student_profile_id):
    """Все материалы, назначенные ученику (для режима ученика)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.id, am.collection_id, am.title, am.assigned_date, am.status, am.edited_at,
                             am.teacher_user_id,
                             u.email as teacher_email,
                             tp.display_name as teacher_name,
                             sc.content, sc.query_text
                      FROM assigned_materials am
                      JOIN saved_collections sc ON am.collection_id = sc.id
                      JOIN users u ON am.teacher_user_id = u.id
                      LEFT JOIN teacher_profiles tp ON am.teacher_user_id = tp.user_id
                      WHERE am.student_profile_id = %s
                      ORDER BY am.assigned_date DESC''', (student_profile_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_by_student_and_teacher(student_profile_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.id, am.collection_id, am.title, am.assigned_date, am.status, sc.content FROM assigned_materials am JOIN saved_collections sc ON am.collection_id = sc.id WHERE am.student_profile_id = %s AND am.teacher_user_id = %s ORDER BY am.assigned_date DESC''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def mark_assigned_viewed(assignment_id, student_profile_id):
    """Отметить подборку как просмотренную"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE assigned_materials
                      SET status = 'viewed'
                      WHERE id = %s AND student_profile_id = %s''',
                   (assignment_id, student_profile_id))
    conn.commit()
    conn.close()

def get_assigned_to_student_by_teacher(student_profile_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.id, am.collection_id, am.title, am.assigned_date, am.status, sc.content, sc.query_text FROM assigned_materials am JOIN saved_collections sc ON am.collection_id = sc.id WHERE am.student_profile_id = %s AND am.teacher_user_id = %s ORDER BY am.assigned_date DESC''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows
```

---

### `app/models/groups.py`

```python
from app.db import get_db

def create_group(teacher_id, name, subject=None, hourly_rate=None, notes=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO groups (teacher_user_id, name, subject, hourly_rate, notes) VALUES (%s, %s, %s, %s, %s) RETURNING id''', (teacher_id, name, subject, hourly_rate, notes))
    group_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return group_id

def get_groups_by_teacher(teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT g.id, g.name, g.subject, g.hourly_rate, (SELECT COUNT(*) FROM group_students WHERE group_id = g.id) as student_count FROM groups g WHERE g.teacher_user_id = %s ORDER BY g.name''', (teacher_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_group(group_id, teacher_id=None):
    conn = get_db()
    cursor = conn.cursor()
    if teacher_id:
        cursor.execute('''SELECT * FROM groups WHERE id = %s AND teacher_user_id = %s''', (group_id, teacher_id))
    else:
        cursor.execute('SELECT * FROM groups WHERE id = %s', (group_id,))
    group = cursor.fetchone()
    conn.close()
    return group

def update_group(group_id, teacher_id, **kwargs):
    conn = get_db()
    cursor = conn.cursor()
    allowed_fields = ['name', 'subject', 'hourly_rate', 'notes']
    updates = []
    values = []
    for field, value in kwargs.items():
        if field in allowed_fields:
            updates.append(f"{field} = %s")
            values.append(value)
    if updates:
        values.extend([group_id, teacher_id])
        cursor.execute(f"UPDATE groups SET {', '.join(updates)} WHERE id = %s AND teacher_user_id = %s", values)
        conn.commit()
    conn.close()

def delete_group(group_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM groups WHERE id = %s AND teacher_user_id = %s', (group_id, teacher_id))
    if not cursor.fetchone():
        conn.close()
        return False
    cursor.execute('DELETE FROM group_students WHERE group_id = %s', (group_id,))
    cursor.execute('DELETE FROM group_notes WHERE group_id = %s', (group_id,))
    cursor.execute('DELETE FROM group_progress_notes WHERE group_id = %s', (group_id,))
    cursor.execute('DELETE FROM group_lessons WHERE group_id = %s', (group_id,))
    cursor.execute('DELETE FROM assigned_group_materials WHERE group_id = %s', (group_id,))
    cursor.execute('DELETE FROM student_group_notes WHERE group_id = %s', (group_id,))
    cursor.execute('DELETE FROM groups WHERE id = %s', (group_id,))
    conn.commit()
    conn.close()
    return True

def add_student_to_group(group_id, student_profile_id, hourly_rate=None):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute('''INSERT INTO group_students (group_id, student_profile_id, hourly_rate) VALUES (%s, %s, %s)''', (group_id, student_profile_id, hourly_rate))
        conn.commit()
        conn.close()
        return True
    except Exception:
        conn.rollback()
        conn.close()
        return False

def remove_student_from_group(group_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM group_students WHERE group_id = %s AND student_profile_id = %s', (group_id, student_profile_id))
    conn.commit()
    conn.close()

def get_group_students(group_id, teacher_id=None):
    conn = get_db()
    cursor = conn.cursor()
    if teacher_id:
        cursor.execute('''SELECT sp.id, ts.display_name as name, ts.hourly_rate as individual_rate, gs.hourly_rate as group_rate, gs.joined_at FROM group_students gs JOIN student_profiles sp ON gs.student_profile_id = sp.id JOIN teacher_students ts ON sp.id = ts.student_profile_id AND ts.teacher_user_id = %s WHERE gs.group_id = %s''', (teacher_id, group_id))
    else:
        cursor.execute('''SELECT sp.id, ts.display_name as name, ts.hourly_rate as individual_rate, gs.hourly_rate as group_rate, gs.joined_at FROM group_students gs JOIN student_profiles sp ON gs.student_profile_id = sp.id JOIN teacher_students ts ON sp.id = ts.student_profile_id WHERE gs.group_id = %s''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_student_group_rate(group_id, student_profile_id, hourly_rate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE group_students SET hourly_rate = %s WHERE group_id = %s AND student_profile_id = %s''', (hourly_rate, group_id, student_profile_id))
    conn.commit()
    conn.close()

def create_group_lesson(group_id, teacher_id, date, time=None, duration=60, topic=None, content=None):
    conn = get_db()
    cursor = conn.cursor()
    datetime_str = f"{date} {time}" if time else date
    cursor.execute('SELECT hourly_rate FROM groups WHERE id = %s', (group_id,))
    group = cursor.fetchone()
    base_rate = group['hourly_rate'] if group and group['hourly_rate'] else 0
    cursor.execute('''INSERT INTO group_lessons (group_id, teacher_user_id, date, duration, topic, content) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id''', (group_id, teacher_id, datetime_str, duration, topic, content))
    lesson_id = cursor.fetchone()['id']
    cursor.execute('SELECT student_profile_id, hourly_rate FROM group_students WHERE group_id = %s', (group_id,))
    students = cursor.fetchall()
    for student in students:
        rate = student['hourly_rate'] if student['hourly_rate'] else base_rate
        cursor.execute('''INSERT INTO group_lesson_attendance (group_lesson_id, student_profile_id, attended, paid) VALUES (%s, %s, 1, %s)''', (lesson_id, student['student_profile_id'], rate))
        if rate and rate > 0:
            cursor.execute('''INSERT INTO transactions (student_profile_id, teacher_user_id, amount, trans_type, description, lesson_id) VALUES (%s, %s, %s, 'group_lesson', %s, %s)''', (student['student_profile_id'], teacher_id, -rate, f'Групповое занятие: {topic or "Без темы"}', lesson_id))
    conn.commit()
    conn.close()
    return lesson_id

def get_group_lessons(group_id, limit=20):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, date, topic, duration, created_at FROM group_lessons WHERE group_id = %s ORDER BY date DESC LIMIT %s''', (group_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_group_lesson(lesson_id, teacher_id=None):
    conn = get_db()
    cursor = conn.cursor()
    if teacher_id:
        cursor.execute('''SELECT gl.*, g.name as group_name FROM group_lessons gl JOIN groups g ON gl.group_id = g.id WHERE gl.id = %s AND gl.teacher_user_id = %s''', (lesson_id, teacher_id))
    else:
        cursor.execute('''SELECT gl.*, g.name as group_name FROM group_lessons gl JOIN groups g ON gl.group_id = g.id WHERE gl.id = %s''', (lesson_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_lesson_attendance(lesson_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT gla.id, gla.student_profile_id, gla.attended, gla.paid, ts.display_name as name FROM group_lesson_attendance gla JOIN group_students gs ON gla.student_profile_id = gs.student_profile_id JOIN teacher_students ts ON gs.student_profile_id = ts.student_profile_id WHERE gla.group_lesson_id = %s''', (lesson_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_attendance(attendance_id, attended, paid):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE group_lesson_attendance SET attended = %s, paid = %s WHERE id = %s''', (1 if attended else 0, paid, attendance_id))
    conn.commit()
    conn.close()

def add_group_note(group_id, teacher_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO group_notes (group_id, teacher_user_id, content) VALUES (%s, %s, %s) RETURNING id''', (group_id, teacher_id, content))
    note_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return note_id

def get_group_notes(group_id, limit=10):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM group_notes WHERE group_id = %s ORDER BY created_at DESC LIMIT %s''', (group_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_all_group_notes(group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM group_notes WHERE group_id = %s ORDER BY created_at DESC''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_group_note(note_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM group_notes WHERE id = %s AND teacher_user_id = %s', (note_id, teacher_id))
    conn.commit()
    conn.close()

def add_group_progress_note(group_id, teacher_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO group_progress_notes (group_id, teacher_user_id, content) VALUES (%s, %s, %s) RETURNING id''', (group_id, teacher_id, content))
    note_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return note_id

def get_group_progress_notes(group_id, limit=20):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM group_progress_notes WHERE group_id = %s ORDER BY created_at DESC LIMIT %s''', (group_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_group_progress_note(note_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM group_progress_notes WHERE id = %s AND teacher_user_id = %s', (note_id, teacher_id))
    conn.commit()
    conn.close()

def assign_to_group(collection_id, teacher_id, group_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO assigned_group_materials (collection_id, teacher_user_id, group_id, title) VALUES (%s, %s, %s, %s) RETURNING id''', (collection_id, teacher_id, group_id, title))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id

def get_group_assignments(group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT agm.id, agm.collection_id, agm.title, agm.assigned_date, agm.status, sc.content FROM assigned_group_materials agm JOIN saved_collections sc ON agm.collection_id = sc.id WHERE agm.group_id = %s ORDER BY agm.assigned_date DESC''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_groups_by_student(student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT g.id, g.name, g.subject, g.hourly_rate, ts.display_name as teacher_name FROM group_students gs JOIN groups g ON gs.group_id = g.id JOIN users u ON g.teacher_user_id = u.id LEFT JOIN teacher_students ts ON ts.teacher_user_id = u.id AND ts.student_profile_id = %s WHERE gs.student_profile_id = %s''', (student_profile_id, student_profile_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_student_group_notes(group_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM student_group_notes WHERE group_id = %s AND student_profile_id = %s ORDER BY created_at DESC''', (group_id, student_profile_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def add_student_group_note(group_id, student_profile_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO student_group_notes (group_id, student_profile_id, content) VALUES (%s, %s, %s) RETURNING id''', (group_id, student_profile_id, content))
    note_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return note_id

def delete_student_group_note(note_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM student_group_notes WHERE id = %s AND student_profile_id = %s''', (note_id, student_profile_id))
    conn.commit()
    conn.close()

def get_group_for_student(group_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT gs.group_id FROM group_students gs WHERE gs.group_id = %s AND gs.student_profile_id = %s''', (group_id, student_profile_id))
    if not cursor.fetchone():
        conn.close()
        return None
    cursor.execute('''SELECT g.id, g.name, g.subject, g.hourly_rate, ts.display_name as teacher_name, u.email as teacher_email FROM groups g JOIN users u ON g.teacher_user_id = u.id LEFT JOIN teacher_students ts ON ts.teacher_user_id = u.id AND ts.student_profile_id = %s WHERE g.id = %s''', (student_profile_id, group_id))
    group = cursor.fetchone()
    conn.close()
    return group
```

---

### `app/models/knowledge.py`

```python
import json
from app.db import get_db
from app.ai import get_embedding, cosine_similarity

def get_all_knowledge():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, keywords, created_at FROM knowledge_base ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_knowledge_by_id(k_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content, keywords FROM knowledge_base WHERE id=%s", (k_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def add_knowledge(title, content, keywords):
    conn = get_db()
    cursor = conn.cursor()
    embedding_json = None
    embedding = get_embedding(f"{title}. {content}")
    if embedding:
        embedding_json = json.dumps(embedding)
    cursor.execute("INSERT INTO knowledge_base (title, content, keywords, embedding) VALUES (%s, %s, %s, %s)", (title, content, keywords, embedding_json))
    conn.commit()
    conn.close()

def update_knowledge(k_id, title, content, keywords):
    conn = get_db()
    cursor = conn.cursor()
    embedding_json = None
    embedding = get_embedding(f"{title}. {content}")
    if embedding:
        embedding_json = json.dumps(embedding)
    cursor.execute("UPDATE knowledge_base SET title=%s, content=%s, keywords=%s, embedding=%s WHERE id=%s", (title, content, keywords, embedding_json, k_id))
    conn.commit()
    conn.close()

def delete_knowledge(k_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM knowledge_base WHERE id=%s", (k_id,))
    conn.commit()
    conn.close()

def search_knowledge_advanced(query_text, config):
    mode = config.get('mode', 'vector')
    limit = config.get('limit', 3)
    tags = config.get('tags', [])
    threshold = config.get('threshold', 0.5)

    conn = get_db()
    cursor = conn.cursor()
    sql = "SELECT id, title, content, embedding FROM knowledge_base WHERE embedding IS NOT NULL"
    params = []
    if tags:
        tag_conditions = " OR ".join(["keywords ILIKE %s" for _ in tags])
        sql += f" AND ({tag_conditions})"
        params = [f"%{tag}%" for tag in tags]
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    results = []

    if mode == 'all':
        for row in rows:
            results.append({'id': row['id'], 'title': row['title'], 'content': row['content'], 'score': 1.0})
        return results
    elif mode == 'vector':
        query_vector = get_embedding(query_text)
        if not query_vector:
            return []
        scored_rows = []
        for row in rows:
            if not row['embedding']: continue
            try:
                db_vector = json.loads(row['embedding'])
                score = cosine_similarity(query_vector, db_vector)
                if score >= threshold:
                    scored_rows.append((row, score))
            except Exception as e:
                print(f"Ошибка вектора: {e}")
                continue
        scored_rows.sort(key=lambda x: x[1], reverse=True)
        for row, score in scored_rows[:limit]:
            results.append({'id': row['id'], 'title': row['title'], 'content': row['content'], 'score': score})
        return results
    return []

def search_knowledge(query):
    conn = get_db()
    cursor = conn.cursor()
    keywords = [kw for kw in query.split() if len(kw) > 3]
    if not keywords: return []
    like_parts = []
    params = []
    for kw in keywords:
        like_parts.append("title ILIKE %s")
        params.append(f"%{kw}%")
    for kw in keywords:
        like_parts.append("keywords ILIKE %s")
        params.append(f"%{kw}%")
    for kw in keywords:
        like_parts.append("content ILIKE %s")
        params.append(f"%{kw}%")
    sql_query = "SELECT title, content FROM knowledge_base WHERE " + " OR ".join(like_parts) + " LIMIT 3"
    cursor.execute(sql_query, params)
    rows = cursor.fetchall()
    conn.close()
    return rows

def vectorize_all_knowledge():
    """Прогоняет все статьи базы знаний через векторизацию."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content FROM knowledge_base")
    rows = cursor.fetchall()
    updated_count = 0
    for row in rows:
        text_to_embed = f"{row['title']}. {row['content']}"
        embedding = get_embedding(text_to_embed)
        if embedding:
            embedding_json = json.dumps(embedding)
            cursor.execute("UPDATE knowledge_base SET embedding=%s WHERE id=%s", (embedding_json, row['id']))
            updated_count += 1
    conn.commit()
    conn.close()
    return f"Обновлено {updated_count} статей."
```

---

### `app/models/lessons.py`

```python
from app.db import get_db

def get_recent_lessons(student_id, limit=10):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, date, topic, duration, price, paid, homework_status FROM lessons WHERE student_profile_id = %s ORDER BY date DESC LIMIT %s''', (student_id, limit))
    rows = cursor.fetchall()
    conn.close()
    result = []
    for row in rows:
        result.append({
            'id': row['id'], 'date': row['date'], 'topic': row['topic'],
            'duration': int(row['duration']) if row['duration'] else 60,
            'price': int(row['price']) if row['price'] else 0,
            'paid': int(row['paid']) if row['paid'] else 0,
            'homework_status': row['homework_status']
        })
    return result

def create_lesson(teacher_id, student_id, date, time=None, duration=60, topic=None, content=None, price=None):
    conn = get_db()
    cursor = conn.cursor()
    datetime_str = f"{date} {time}" if time else date
    cursor.execute('''INSERT INTO lessons (student_profile_id, teacher_user_id, date, duration, topic, content, price, paid) VALUES (%s, %s, %s, %s, %s, %s, %s, 0) RETURNING id''',
        (student_id, teacher_id, datetime_str, duration, topic, content, price))
    lesson_id = cursor.fetchone()['id']
    if price and price > 0:
        cursor.execute('''INSERT INTO transactions (student_profile_id, teacher_user_id, amount, trans_type, description, lesson_id) VALUES (%s, %s, %s, 'lesson', 'Занятие', %s)''',
            (student_id, teacher_id, -price, lesson_id))
    conn.commit()
    conn.close()
    return lesson_id

def get_lesson(lesson_id, teacher_id=None):
    conn = get_db()
    cursor = conn.cursor()
    if teacher_id:
        cursor.execute('''SELECT l.*, sp.name as student_name, sp.grade as student_grade FROM lessons l JOIN student_profiles sp ON l.student_profile_id = sp.id WHERE l.id = %s AND l.teacher_user_id = %s''', (lesson_id, teacher_id))
    else:
        cursor.execute('''SELECT l.*, sp.name as student_name, sp.grade as student_grade FROM lessons l JOIN student_profiles sp ON l.student_profile_id = sp.id WHERE l.id = %s''', (lesson_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def update_lesson(lesson_id, teacher_id, **kwargs):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM lessons WHERE id = %s AND teacher_user_id = %s', (lesson_id, teacher_id))
    if not cursor.fetchone():
        conn.close()
        return False
    allowed_fields = ['date', 'duration', 'topic', 'content', 'price', 'paid', 'homework', 'homework_status', 'notes']
    updates = []
    values = []
    for field, value in kwargs.items():
        if field in allowed_fields:
            updates.append(f"{field} = %s")
            values.append(value)
    if updates:
        values.append(lesson_id)
        sql = f"UPDATE lessons SET {', '.join(updates)} WHERE id = %s"
        cursor.execute(sql, values)
        conn.commit()
    conn.close()
    return True

def get_lessons_by_teacher(teacher_id, student_id=None, date_from=None, date_to=None):
    conn = get_db()
    cursor = conn.cursor()
    sql = '''SELECT l.id, l.date, l.duration, l.topic, l.price, l.paid, l.homework_status, sp.name as student_name, sp.grade as student_grade FROM lessons l JOIN student_profiles sp ON l.student_profile_id = sp.id WHERE l.teacher_user_id = %s'''
    params = [teacher_id]
    if student_id:
        sql += ' AND l.student_profile_id = %s'
        params.append(student_id)
    if date_from:
        sql += ' AND l.date >= %s'
        params.append(date_from)
    if date_to:
        sql += ' AND l.date <= %s'
        params.append(date_to)
    sql += ' ORDER BY l.date DESC'
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_upcoming_lessons(teacher_id, days=7):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT l.id, l.date, l.topic, sp.name as student_name FROM lessons l JOIN student_profiles sp ON l.student_profile_id = sp.id WHERE l.teacher_user_id = %s AND l.date >= CURRENT_DATE AND l.date <= CURRENT_DATE + INTERVAL '1 day' * %s ORDER BY l.date''', (teacher_id, days))
    rows = cursor.fetchall()
    conn.close()
    return rows

def add_transaction(student_id, teacher_id, amount, trans_type, description=None, lesson_id=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO transactions (student_profile_id, teacher_user_id, amount, trans_type, description, lesson_id) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id''',
        (student_id, teacher_id, amount, trans_type, description, lesson_id))
    trans_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return trans_id

def get_transactions(student_id, teacher_id, limit=50):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, amount, trans_type, description, lesson_id, created_at FROM transactions WHERE student_profile_id = %s AND teacher_user_id = %s ORDER BY created_at DESC LIMIT %s''', (student_id, teacher_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_transaction(trans_id, new_date=None, new_amount=None, new_description=None):
    conn = get_db()
    cursor = conn.cursor()
    updates = []
    params = []
    if new_date:
        updates.append("created_at = %s")
        params.append(new_date)
    if new_amount is not None:
        updates.append("amount = %s")
        params.append(new_amount)
    if new_description is not None:
        updates.append("description = %s")
        params.append(new_description)
    if updates:
        params.append(trans_id)
        cursor.execute(f"UPDATE transactions SET {', '.join(updates)} WHERE id = %s", params)
        conn.commit()
    conn.close()
```

---

### `app/models/quiz.py`

```python
import json
import random
from app.db import get_db

# === НОРМАЛИЗАЦИЯ КЛЮЧЕВЫХ СЛОВ ===

def normalize_keyword(kw):
    if not kw:
        return ''
    return ' '.join(kw.strip().split()).lower()

def normalize_keywords(keywords):
    if not keywords:
        return []
    parts = keywords.split(',')
    normalized = []
    for part in parts:
        kw = normalize_keyword(part)
        if kw:
            normalized.append(kw)
    return normalized


# === БАНК ТЕСТОВЫХ ВОПРОСОВ (CRUD) ===

def get_all_quiz_questions(limit=50, offset=0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT q.id, q.type, q.question, q.options, q.allow_multiple,
                             q.correct_answer, q.case_sensitive, q.acceptable_answers,
                             q.explanation, q.keywords, q.user_id, q.created_at,
                             u.email as author
                      FROM quiz_questions q
                      LEFT JOIN users u ON q.user_id = u.id
                      ORDER BY q.created_at DESC
                      LIMIT %s OFFSET %s''', (limit, offset))
    rows = cursor.fetchall()
    cursor.execute('SELECT COUNT(*) as cnt FROM quiz_questions')
    total = cursor.fetchone()['cnt']
    conn.close()
    return rows, total


def get_quiz_question_by_id(q_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT q.id, q.type, q.question, q.options, q.allow_multiple,
                             q.correct_answer, q.case_sensitive, q.acceptable_answers,
                             q.explanation, q.keywords, q.user_id, q.created_at,
                             u.email as author
                      FROM quiz_questions q
                      LEFT JOIN users u ON q.user_id = u.id
                      WHERE q.id = %s''', (q_id,))
    row = cursor.fetchone()
    conn.close()
    return row


def create_quiz_question(type, question, options=None, allow_multiple=0,
                         correct_answer=None, case_sensitive=0,
                         acceptable_answers=None, explanation=None,
                         keywords=None, user_id=None):
    conn = get_db()
    cursor = conn.cursor()
    if options and isinstance(options, list):
        options = json.dumps(options, ensure_ascii=False)
    if acceptable_answers and isinstance(acceptable_answers, list):
        acceptable_answers = json.dumps(acceptable_answers, ensure_ascii=False)

    cursor.execute('''INSERT INTO quiz_questions
        (type, question, options, allow_multiple, correct_answer,
         case_sensitive, acceptable_answers, explanation, keywords, user_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id''',
        (type, question, options, allow_multiple, correct_answer,
         case_sensitive, acceptable_answers, explanation, keywords, user_id))
    q_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return q_id


def update_quiz_question(q_id, **kwargs):
    conn = get_db()
    cursor = conn.cursor()

    if 'options' in kwargs and isinstance(kwargs['options'], list):
        kwargs['options'] = json.dumps(kwargs['options'], ensure_ascii=False)
    if 'acceptable_answers' in kwargs and isinstance(kwargs['acceptable_answers'], list):
        kwargs['acceptable_answers'] = json.dumps(kwargs['acceptable_answers'], ensure_ascii=False)

    allowed_fields = ['type', 'question', 'options', 'allow_multiple',
                      'correct_answer', 'case_sensitive', 'acceptable_answers',
                      'explanation', 'keywords']

    updates = []
    values = []
    for field, value in kwargs.items():
        if field in allowed_fields:
            updates.append(f"{field} = %s")
            values.append(value)

    if updates:
        values.append(q_id)
        sql = f"UPDATE quiz_questions SET {', '.join(updates)} WHERE id = %s"
        cursor.execute(sql, values)
        conn.commit()

    conn.close()


def delete_quiz_question(q_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM quiz_variant_questions WHERE question_id = %s', (q_id,))
    cursor.execute('DELETE FROM quiz_questions WHERE id = %s', (q_id,))
    conn.commit()
    conn.close()


def get_quiz_keywords():
    """Получить все ключевые слова из тестовых вопросов (для автокомплита)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT keywords FROM quiz_questions WHERE keywords IS NOT NULL AND keywords != ''")
    rows = cursor.fetchall()
    conn.close()

    keywords = set()
    for row in rows:
        if row['keywords']:
            parts = row['keywords'].split(',')
            for part in parts:
                kw = part.strip().lower()
                if kw:
                    keywords.add(kw)

    return sorted(list(keywords))


def search_quiz_questions(query, limit=20):
    """Поиск тестовых вопросов по тексту или ключевым словам"""
    conn = get_db()
    cursor = conn.cursor()
    search_pattern = f"%{query}%"
    cursor.execute('''SELECT id, type, question, keywords FROM quiz_questions
                      WHERE question ILIKE %s OR keywords ILIKE %s
                      ORDER BY created_at DESC LIMIT %s''',
                   (search_pattern, search_pattern, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows


def search_quiz_questions_by_keywords(keywords, exclude_ids=None, limit=50, question_type=None):
    """Поиск тестовых вопросов по ключевым словам с опциональной фильтрацией по типу"""
    conn = get_db()
    cursor = conn.cursor()

    keywords_list = normalize_keywords(keywords)
    if not keywords_list:
        conn.close()
        return []

    sql = "SELECT id, type, question, options, allow_multiple, correct_answer, case_sensitive, acceptable_answers, explanation, keywords FROM quiz_questions"
    conditions = []
    params = []

    if exclude_ids:
        placeholders = ','.join(['%s' for _ in exclude_ids])
        conditions.append(f"id NOT IN ({placeholders})")
        params.extend(exclude_ids)

    if conditions:
        sql += " WHERE " + " AND ".join(conditions)

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    result = []
    for row in rows:
        question = dict(row)

        if question_type and question.get('type') != question_type:
            continue

        question_keywords_normalized = normalize_keywords(question.get('keywords', ''))
        question_lower = (question.get('question', '') or '').lower()

        all_match = True
        for kw in keywords_list:
            kw_in_keywords = any(kw in tk for tk in question_keywords_normalized)
            kw_in_question = kw in question_lower
            if not kw_in_keywords and not kw_in_question:
                all_match = False
                break

        if all_match:
            result.append(question)

    random.shuffle(result)
    return result[:limit]


# === ТЕСТЫ (ВАРИАНТЫ) ===

def create_quiz_variant(user_id, title=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO quiz_variants (user_id, title) VALUES (%s, %s) RETURNING id",
                   (user_id, title))
    variant_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return variant_id


def add_question_to_quiz_variant(variant_id, question_id, position, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO quiz_variant_questions
                      (variant_id, question_id, position, keywords) VALUES (%s, %s, %s, %s)''',
                   (variant_id, question_id, position, keywords))
    conn.commit()
    conn.close()


def get_quiz_variant(variant_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM quiz_variants WHERE id = %s", (variant_id,))
    variant = cursor.fetchone()
    if not variant:
        conn.close()
        return None

    cursor.execute('''SELECT vq.id as vq_id, vq.question_id, vq.position, vq.keywords,
                             q.type, q.question, q.options, q.allow_multiple,
                             q.correct_answer, q.case_sensitive, q.acceptable_answers,
                             q.explanation, q.keywords as question_keywords
                      FROM quiz_variant_questions vq
                      JOIN quiz_questions q ON vq.question_id = q.id
                      WHERE vq.variant_id = %s
                      ORDER BY vq.position''', (variant_id,))

    questions = []
    for row in cursor.fetchall():
        q = dict(row)
        if q.get('options'):
            try:
                q['options'] = json.loads(q['options'])
            except:
                q['options'] = []
        else:
            q['options'] = []

        if q.get('acceptable_answers'):
            try:
                q['acceptable_answers'] = json.loads(q['acceptable_answers'])
            except:
                q['acceptable_answers'] = []
        else:
            q['acceptable_answers'] = []

        if q.get('type') == 'multiple_choice' and q.get('correct_answer'):
            try:
                q['correct_indices'] = json.loads(q['correct_answer'])
            except:
                q['correct_indices'] = []
        else:
            q['correct_indices'] = []

        questions.append(q)

    conn.close()

    return {
        'id': variant['id'],
        'user_id': variant['user_id'],
        'title': variant['title'],
        'created_at': variant['created_at'],
        'questions': questions
    }


def get_user_quiz_variants(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT v.id, v.title, v.created_at,
                             (SELECT COUNT(*) FROM quiz_variant_questions WHERE variant_id = v.id) as question_count
                      FROM quiz_variants v
                      WHERE v.user_id = %s
                      ORDER BY v.created_at DESC''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def delete_quiz_variant(variant_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM quiz_variants WHERE id = %s AND user_id = %s", (variant_id, user_id))
    if not cursor.fetchone():
        conn.close()
        return False

    cursor.execute("DELETE FROM quiz_variant_questions WHERE variant_id = %s", (variant_id,))
    cursor.execute("DELETE FROM quiz_variants WHERE id = %s", (variant_id,))
    conn.commit()
    conn.close()
    return True


def remove_question_from_quiz_variant(variant_id, vq_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM quiz_variant_questions WHERE id = %s AND variant_id = %s", (vq_id, variant_id))
    conn.commit()
    conn.close()


def update_quiz_variant_title(variant_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE quiz_variants SET title = %s WHERE id = %s", (title, variant_id))
    conn.commit()
    conn.close()


# === РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ ===

def save_quiz_result(variant_id, user_id, answers, score, total):
    """Сохранить результат тестирования"""
    conn = get_db()
    cursor = conn.cursor()
    if isinstance(answers, dict):
        answers = json.dumps(answers, ensure_ascii=False)
    cursor.execute('''INSERT INTO quiz_results
        (variant_id, user_id, answers, score, total)
        VALUES (%s, %s, %s, %s, %s) RETURNING id''',
        (variant_id, user_id, answers, score, total))
    result_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return result_id

# === ИЗБРАННЫЕ ВОПРОСЫ ===

def add_question_to_favorites(user_id, question_id):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute('''INSERT INTO favorite_questions (user_id, question_id) VALUES (%s, %s)''',
                       (user_id, question_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        return False
    finally:
        conn.close()


def remove_question_from_favorites(user_id, question_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM favorite_questions WHERE user_id = %s AND question_id = %s''',
                   (user_id, question_id))
    conn.commit()
    conn.close()
    return True


def is_question_in_favorites(user_id, question_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id FROM favorite_questions WHERE user_id = %s AND question_id = %s''',
                   (user_id, question_id))
    result = cursor.fetchone()
    conn.close()
    return result is not None


def get_favorite_question_ids(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT question_id FROM favorite_questions WHERE user_id = %s', (user_id,))
    ids = [row['question_id'] for row in cursor.fetchall()]
    conn.close()
    return ids


def get_user_favorite_questions(user_id, limit=100, offset=0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT f.id as fav_id, f.created_at as fav_date,
                             q.id, q.type, q.question, q.options, q.allow_multiple,
                             q.correct_answer, q.case_sensitive, q.acceptable_answers,
                             q.explanation, q.keywords
                      FROM favorite_questions f
                      JOIN quiz_questions q ON f.question_id = q.id
                      WHERE f.user_id = %s
                      ORDER BY f.created_at DESC
                      LIMIT %s OFFSET %s''', (user_id, limit, offset))
    rows = cursor.fetchall()
    cursor.execute('SELECT COUNT(*) as cnt FROM favorite_questions WHERE user_id = %s', (user_id,))
    total = cursor.fetchone()['cnt']
    conn.close()

    questions = []
    for row in rows:
        q = dict(row)
        if q.get('options'):
            try:
                q['options'] = json.loads(q['options'])
            except:
                q['options'] = []
        else:
            q['options'] = []
        if q.get('acceptable_answers'):
            try:
                q['acceptable_answers'] = json.loads(q['acceptable_answers'])
            except:
                q['acceptable_answers'] = []
        else:
            q['acceptable_answers'] = []
        if q.get('type') == 'multiple_choice' and q.get('correct_answer'):
            try:
                q['correct_indices'] = json.loads(q['correct_answer'])
            except:
                q['correct_indices'] = []
        else:
            q['correct_indices'] = []
        questions.append(q)
    return questions, total


def search_favorite_questions(user_id, query, limit=50):
    conn = get_db()
    cursor = conn.cursor()
    search_pattern = f'%{query.lower()}%'
    cursor.execute('''SELECT f.id as fav_id, f.created_at as fav_date,
                             q.id, q.type, q.question, q.options, q.allow_multiple,
                             q.correct_answer, q.case_sensitive, q.acceptable_answers,
                             q.explanation, q.keywords
                      FROM favorite_questions f
                      JOIN quiz_questions q ON f.question_id = q.id
                      WHERE f.user_id = %s AND (LOWER(q.question) LIKE %s OR LOWER(q.keywords) LIKE %s)
                      ORDER BY f.created_at DESC LIMIT %s''',
                   (user_id, search_pattern, search_pattern, limit))
    rows = cursor.fetchall()
    conn.close()

    questions = []
    for row in rows:
        q = dict(row)
        if q.get('options'):
            try:
                q['options'] = json.loads(q['options'])
            except:
                q['options'] = []
        else:
            q['options'] = []
        if q.get('type') == 'multiple_choice' and q.get('correct_answer'):
            try:
                q['correct_indices'] = json.loads(q['correct_answer'])
            except:
                q['correct_indices'] = []
        else:
            q['correct_indices'] = []
        questions.append(q)
    return questions


# === ШАБЛОНЫ ТЕСТОВ ===

def create_quiz_template(user_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO quiz_templates (user_id, title) VALUES (%s, %s) RETURNING id", (user_id, title))
    template_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return template_id


def add_block_to_quiz_template(template_id, position, count, keywords, question_type='multiple_choice'):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO quiz_template_blocks
                      (template_id, position, count, keywords, question_type) VALUES (%s, %s, %s, %s, %s)''',
                   (template_id, position, count, keywords, question_type))
    conn.commit()
    conn.close()


def get_user_quiz_templates(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.id, t.title, t.created_at,
                             (SELECT COUNT(*) FROM quiz_template_blocks WHERE template_id = t.id) as block_count
                      FROM quiz_templates t
                      WHERE t.user_id = %s
                      ORDER BY t.created_at DESC''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_quiz_template(template_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM quiz_templates WHERE id = %s", (template_id,))
    template = cursor.fetchone()
    if not template:
        conn.close()
        return None
    cursor.execute('''SELECT * FROM quiz_template_blocks WHERE template_id = %s ORDER BY position''',
                   (template_id,))
    blocks = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {
        'id': template['id'], 'user_id': template['user_id'],
        'title': template['title'], 'created_at': template['created_at'],
        'blocks': blocks
    }


def delete_quiz_template(template_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM quiz_templates WHERE id = %s AND user_id = %s",
                   (template_id, user_id))
    if not cursor.fetchone():
        conn.close()
        return False
    cursor.execute("DELETE FROM quiz_template_blocks WHERE template_id = %s", (template_id,))
    cursor.execute("DELETE FROM quiz_templates WHERE id = %s", (template_id,))
    conn.commit()
    conn.close()
    return True


def update_quiz_template_title(template_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE quiz_templates SET title = %s WHERE id = %s", (title, template_id))
    conn.commit()
    conn.close()


# === КАТАЛОГ ШАБЛОНОВ ТЕСТОВ ===

def get_catalog_quiz_templates():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, keywords, blocks, created_at FROM catalog_quiz_templates ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    templates = []
    for row in rows:
        t = dict(row)
        try:
            t['block_count'] = len(json.loads(t['blocks'])) if t['blocks'] else 0
        except:
            t['block_count'] = 0
        templates.append(t)
    return templates


def get_catalog_quiz_template_by_id(t_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, keywords, blocks, created_at FROM catalog_quiz_templates WHERE id=%s", (t_id,))
    row = cursor.fetchone()
    conn.close()
    return row


def get_catalog_quiz_template_keywords():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT keywords FROM catalog_quiz_templates WHERE keywords IS NOT NULL AND keywords != ''")
    rows = cursor.fetchall()
    conn.close()
    keywords = set()
    for row in rows:
        if row['keywords']:
            parts = [k.strip().lower() for k in row['keywords'].split(',') if k.strip]
            keywords.update(parts)
    return sorted(list(keywords))

# === НАЗНАЧЕННЫЕ ТЕСТЫ ===

def assign_quiz_to_student(quiz_variant_id, teacher_id, student_profile_id, title=None):
    """Назначить тест ученику"""
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM quiz_variants WHERE id = %s', (quiz_variant_id,))
        q = cursor.fetchone()
        title = q['title'] if q else 'Тест'
    cursor.execute('''SELECT id FROM assigned_quizzes
                      WHERE quiz_variant_id = %s AND student_profile_id = %s AND teacher_user_id = %s''',
                   (quiz_variant_id, student_profile_id, teacher_id))
    if cursor.fetchone():
        conn.close()
        return None
    cursor.execute('''INSERT INTO assigned_quizzes (quiz_variant_id, teacher_user_id, student_profile_id, title)
                      VALUES (%s, %s, %s, %s) RETURNING id''', (quiz_variant_id, teacher_id, student_profile_id, title))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id


def assign_quiz_to_group(quiz_variant_id, teacher_id, group_id, title=None):
    """Назначить тест группе"""
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM quiz_variants WHERE id = %s', (quiz_variant_id,))
        q = cursor.fetchone()
        title = q['title'] if q else 'Тест'
    cursor.execute('''SELECT id FROM assigned_group_quizzes
                      WHERE quiz_variant_id = %s AND group_id = %s AND teacher_user_id = %s''',
                   (quiz_variant_id, group_id, teacher_id))
    if cursor.fetchone():
        conn.close()
        return None
    cursor.execute('''INSERT INTO assigned_group_quizzes (quiz_variant_id, teacher_user_id, group_id, title)
                      VALUES (%s, %s, %s, %s) RETURNING id''', (quiz_variant_id, teacher_id, group_id, title))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id


def get_assigned_quizzes_for_student(student_profile_id, teacher_id):
    """Получить тесты, назначенные ученику конкретным учителем"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT aq.id, aq.quiz_variant_id, aq.title, aq.assigned_date, aq.status, aq.edited_at,
                             qv.title as quiz_title, qv.created_at as quiz_created
                      FROM assigned_quizzes aq
                      JOIN quiz_variants qv ON aq.quiz_variant_id = qv.id
                      WHERE aq.student_profile_id = %s AND aq.teacher_user_id = %s
                      ORDER BY aq.assigned_date DESC''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_assigned_group_quizzes(group_id, teacher_id):
    """Получить тесты, назначенные группе"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT agq.id, agq.quiz_variant_id, agq.title, agq.assigned_date, agq.status, agq.edited_at,
                             qv.title as quiz_title, qv.created_at as quiz_created
                      FROM assigned_group_quizzes agq
                      JOIN quiz_variants qv ON agq.quiz_variant_id = qv.id
                      WHERE agq.group_id = %s AND agq.teacher_user_id = %s
                      ORDER BY agq.assigned_date DESC''', (group_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_all_assigned_quizzes(teacher_id):
    """Все тесты, назначенные учителем"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT aq.id, aq.quiz_variant_id, aq.title, aq.assigned_date, aq.status, aq.edited_at,
                             aq.student_profile_id,
                             ts.display_name as student_name,
                             qv.title as quiz_title
                      FROM assigned_quizzes aq
                      JOIN teacher_students ts ON aq.student_profile_id = ts.student_profile_id AND ts.teacher_user_id = %s
                      JOIN quiz_variants qv ON aq.quiz_variant_id = qv.id
                      WHERE aq.teacher_user_id = %s
                      ORDER BY aq.assigned_date DESC''', (teacher_id, teacher_id))
    student_quizzes = cursor.fetchall()

    cursor.execute('''SELECT agq.id, agq.quiz_variant_id, agq.title, agq.assigned_date, agq.status, agq.edited_at,
                             agq.group_id,
                             g.name as group_name,
                             qv.title as quiz_title
                      FROM assigned_group_quizzes agq
                      JOIN groups g ON agq.group_id = g.id
                      JOIN quiz_variants qv ON agq.quiz_variant_id = qv.id
                      WHERE agq.teacher_user_id = %s
                      ORDER BY agq.assigned_date DESC''', (teacher_id,))
    group_quizzes = cursor.fetchall()
    conn.close()
    return {'students': student_quizzes, 'groups': group_quizzes}


def update_assigned_quiz_edited(assignment_id, teacher_id):
    """Пометить тест как отредактированный"""
    from datetime import datetime
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    cursor.execute('''UPDATE assigned_quizzes SET edited_at = %s WHERE id = %s AND teacher_user_id = %s''',
                   (now, assignment_id, teacher_id))
    conn.commit()
    conn.close()


def update_assigned_group_quiz_edited(assignment_id, teacher_id):
    """Пометить групповой тест как отредактированный"""
    from datetime import datetime
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    cursor.execute('''UPDATE assigned_group_quizzes SET edited_at = %s WHERE id = %s AND teacher_user_id = %s''',
                   (now, assignment_id, teacher_id))
    conn.commit()
    conn.close()


def delete_assigned_quiz(assignment_id, teacher_id):
    """Удалить назначение теста ученику"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM assigned_quizzes WHERE id = %s AND teacher_user_id = %s''',
                   (assignment_id, teacher_id))
    conn.commit()
    conn.close()


def delete_assigned_group_quiz(assignment_id, teacher_id):
    """Удалить назначение теста группе"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM assigned_group_quizzes WHERE id = %s AND teacher_user_id = %s''',
                   (assignment_id, teacher_id))
    conn.commit()
    conn.close()


def get_student_assigned_quizzes(student_profile_id):
    """Все тесты, назначенные ученику (для режима ученика)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT aq.id, aq.quiz_variant_id, aq.title, aq.assigned_date, aq.status, aq.edited_at,
                             aq.teacher_user_id,
                             u.email as teacher_email,
                             tp.display_name as teacher_name,
                             qv.title as quiz_title
                      FROM assigned_quizzes aq
                      JOIN quiz_variants qv ON aq.quiz_variant_id = qv.id
                      JOIN users u ON aq.teacher_user_id = u.id
                      LEFT JOIN teacher_profiles tp ON aq.teacher_user_id = tp.user_id
                      WHERE aq.student_profile_id = %s
                      ORDER BY aq.assigned_date DESC''', (student_profile_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_group_assigned_quizzes_for_student(group_id):
    """Тесты, назначенные группе (для ученика в группе)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT agq.id, agq.quiz_variant_id, agq.title, agq.assigned_date, agq.status, agq.edited_at,
                             agq.teacher_user_id,
                             g.name as group_name,
                             qv.title as quiz_title
                      FROM assigned_group_quizzes agq
                      JOIN quiz_variants qv ON agq.quiz_variant_id = qv.id
                      JOIN groups g ON agq.group_id = g.id
                      WHERE agq.group_id = %s
                      ORDER BY agq.assigned_date DESC''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


# === РАСШИРЕННЫЕ РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ ===

def save_quiz_result_extended(variant_id, user_id, student_profile_id, assigned_quiz_id, answers, score, total):
    """Сохранить результат тестирования с привязкой к назначению"""
    conn = get_db()
    cursor = conn.cursor()
    if isinstance(answers, dict):
        answers = json.dumps(answers, ensure_ascii=False)
    cursor.execute('''INSERT INTO quiz_results
        (variant_id, user_id, student_profile_id, assigned_quiz_id, answers, score, total)
        VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id''',
        (variant_id, user_id, student_profile_id, assigned_quiz_id, answers, score, total))
    result_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return result_id
```

---

### `app/models/students.py`

```python
from app.db import get_db

def create_student(teacher_id, name, grade=None, school=None, parent_contact=None, student_contact=None, goals=None, hourly_rate=None, subject=None):
    conn = get_db()
    cursor = conn.cursor()
    pc = parent_contact.strip() if parent_contact and parent_contact.strip() else None
    sc = student_contact.strip() if student_contact and student_contact.strip() else None
    print(f"[DEBUG] create_student: name={name}, pc={pc}, sc={sc}")
    existing_id = None
    if pc or sc:
        if pc and sc:
            cursor.execute('''SELECT DISTINCT student_profile_id FROM teacher_students WHERE parent_contact = %s OR student_contact = %s''', (pc, sc))
        elif pc:
            cursor.execute('''SELECT DISTINCT student_profile_id FROM teacher_students WHERE parent_contact = %s''', (pc,))
        else:
            cursor.execute('''SELECT DISTINCT student_profile_id FROM teacher_students WHERE student_contact = %s''', (sc,))
        row = cursor.fetchone()
        if row:
            existing_id = row['student_profile_id']
            print(f"[DEBUG] Found existing student: {existing_id}")

    if existing_id:
        student_id = existing_id
        print(f"[DEBUG] Using existing profile: {student_id}")
        cursor.execute("UPDATE student_profiles SET status = 'active' WHERE id = %s", (student_id,))
        cursor.execute('''INSERT INTO teacher_students (teacher_user_id, student_profile_id, display_name, grade, school, parent_contact, student_contact, goals, subject, hourly_rate) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)''',
            (teacher_id, student_id, name, grade, school, pc, sc, goals, subject, hourly_rate))
        print(f"[DEBUG] Created teacher_students link for teacher {teacher_id}")
    else:
        cursor.execute('''INSERT INTO student_profiles (name, status) VALUES (%s, 'active') RETURNING id''', (name,))
        student_id = cursor.fetchone()['id']
        print(f"[DEBUG] Created new student_profile: {student_id}")
        cursor.execute('''INSERT INTO teacher_students (teacher_user_id, student_profile_id, display_name, grade, school, parent_contact, student_contact, goals, subject, hourly_rate) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)''',
            (teacher_id, student_id, name, grade, school, pc, sc, goals, subject, hourly_rate))
        print(f"[DEBUG] Created teacher_students link for teacher {teacher_id}")

    conn.commit()
    conn.close()
    return student_id

def reactivate_student(student_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE student_profiles SET status = 'active' WHERE id = %s", (student_id,))
    conn.commit()
    conn.close()

def get_students_by_teacher(teacher_id, status='active'):
    conn = get_db()
    cursor = conn.cursor()
    if status == 'all':
        cursor.execute('''SELECT sp.id as id, sp.status, ts.display_name as name, ts.grade, ts.school, ts.subject, ts.hourly_rate FROM teacher_students ts JOIN student_profiles sp ON ts.student_profile_id = sp.id WHERE ts.teacher_user_id = %s ORDER BY ts.display_name''', (teacher_id,))
    else:
        cursor.execute('''SELECT sp.id as id, sp.status, ts.display_name as name, ts.grade, ts.school, ts.subject, ts.hourly_rate FROM teacher_students ts JOIN student_profiles sp ON ts.student_profile_id = sp.id WHERE ts.teacher_user_id = %s AND sp.status = %s ORDER BY ts.display_name''', (teacher_id, status))
    rows = cursor.fetchall()
    print(f"[DEBUG] get_students_by_teacher({teacher_id}): found {len(rows)} students")
    conn.close()
    return rows

def get_student(student_id, teacher_id=None):
    conn = get_db()
    cursor = conn.cursor()
    if teacher_id:
        cursor.execute('''SELECT sp.id, sp.status, sp.user_id, ts.display_name as name, ts.grade, ts.school, ts.parent_contact, ts.student_contact, ts.goals, ts.subject, ts.hourly_rate as teacher_rate, ts.notes as teacher_notes, ts.id as link_id FROM student_profiles sp JOIN teacher_students ts ON sp.id = ts.student_profile_id AND ts.teacher_user_id = %s WHERE sp.id = %s''', (teacher_id, student_id))
    else:
        cursor.execute('SELECT id, status, user_id FROM student_profiles WHERE id = %s', (student_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def update_student(student_id, **kwargs):
    pass

def update_teacher_student_link(teacher_id, student_id, **kwargs):
    conn = get_db()
    cursor = conn.cursor()
    allowed_fields = ['display_name', 'grade', 'school', 'parent_contact', 'student_contact', 'goals', 'subject', 'hourly_rate', 'notes']
    updates = []
    values = []
    for field, value in kwargs.items():
        if field in allowed_fields:
            updates.append(f"{field} = %s")
            values.append(value)
    if updates:
        values.extend([teacher_id, student_id])
        sql = f"UPDATE teacher_students SET {', '.join(updates)} WHERE teacher_user_id = %s AND student_profile_id = %s"
        cursor.execute(sql, values)
        conn.commit()
    conn.close()

def delete_student(student_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute('''DELETE FROM group_students WHERE student_profile_id = %s AND group_id IN (SELECT id FROM groups WHERE teacher_user_id = %s)''', (student_id, teacher_id))
        cursor.execute('''DELETE FROM student_notes WHERE student_profile_id = %s AND teacher_user_id = %s''', (student_id, teacher_id))
        cursor.execute('''DELETE FROM student_progress_notes WHERE student_profile_id = %s AND teacher_user_id = %s''', (student_id, teacher_id))
        cursor.execute('''DELETE FROM teacher_students WHERE teacher_user_id = %s AND student_profile_id = %s''', (teacher_id, student_id))
        cursor.execute('SELECT COUNT(*) as cnt FROM teacher_students WHERE student_profile_id = %s', (student_id,))
        count = cursor.fetchone()['cnt']
        if count == 0:
            cursor.execute("UPDATE student_profiles SET status = 'archived' WHERE id = %s", (student_id,))
        conn.commit()
    except Exception as e:
        print(f"[ERROR] delete_student: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

def get_student_balance(student_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT COALESCE(SUM(amount), 0) as balance FROM transactions WHERE student_profile_id = %s AND teacher_user_id = %s''', (student_id, teacher_id))
    result = cursor.fetchone()
    conn.close()
    if result and result['balance']:
        return int(result['balance'])
    return 0

def find_existing_student(parent_contact=None, student_contact=None):
    if not parent_contact and not student_contact:
        return None
    conn = get_db()
    cursor = conn.cursor()
    if parent_contact and student_contact:
        cursor.execute('''SELECT DISTINCT student_profile_id as id, display_name as name FROM teacher_students WHERE parent_contact = %s OR student_contact = %s LIMIT 1''', (parent_contact, student_contact))
    elif parent_contact:
        cursor.execute('''SELECT DISTINCT student_profile_id as id, display_name as name FROM teacher_students WHERE parent_contact = %s LIMIT 1''', (parent_contact,))
    else:
        cursor.execute('''SELECT DISTINCT student_profile_id as id, display_name as name FROM teacher_students WHERE student_contact = %s LIMIT 1''', (student_contact,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_teachers_by_student(student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT u.id, u.email, tp.display_name, ts.subject, ts.hourly_rate FROM teacher_students ts JOIN users u ON ts.teacher_user_id = u.id LEFT JOIN teacher_profiles tp ON u.id = tp.user_id WHERE ts.student_profile_id = %s''', (student_profile_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_student_profile_by_user(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM student_profiles WHERE user_id = %s', (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def create_student_profile_from_user(user_id, name=None, grade=None):
    conn = get_db()
    cursor = conn.cursor()
    if not name:
        cursor.execute('SELECT email FROM users WHERE id = %s', (user_id,))
        user = cursor.fetchone()
        name = user['email'].split('@')[0] if user else 'Ученик'
    cursor.execute('SELECT id FROM student_profiles WHERE user_id = %s', (user_id,))
    existing = cursor.fetchone()
    if existing:
        print(f"[DEBUG] Profile already exists for user {user_id}: {existing['id']}")
        conn.close()
        return existing['id']
    cursor.execute('''INSERT INTO student_profiles (user_id, name, grade, status) VALUES (%s, %s, %s, 'active') RETURNING id''', (user_id, name, grade))
    profile_id = cursor.fetchone()['id']
    print(f"[DEBUG] Created student_profile: {profile_id} for user {user_id}")
    conn.commit()
    conn.close()
    return profile_id

def link_teacher_student(teacher_user_id, student_profile_id, subject=None, hourly_rate=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id FROM teacher_students WHERE teacher_user_id = %s AND student_profile_id = %s''', (teacher_user_id, student_profile_id))
    if cursor.fetchone():
        print(f"[DEBUG] Link already exists: teacher={teacher_user_id}, student={student_profile_id}")
        conn.close()
        return False
    cursor.execute('SELECT name FROM student_profiles WHERE id = %s', (student_profile_id,))
    profile = cursor.fetchone()
    display_name = profile['name'] if profile else 'Ученик'
    cursor.execute('''INSERT INTO teacher_students (teacher_user_id, student_profile_id, display_name, subject, hourly_rate) VALUES (%s, %s, %s, %s, %s)''', (teacher_user_id, student_profile_id, display_name, subject, hourly_rate))
    print(f"[DEBUG] Created link: teacher={teacher_user_id}, student={student_profile_id}, name={display_name}")
    conn.commit()
    conn.close()
    return True

def remove_teacher_student(teacher_user_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM teacher_students WHERE teacher_user_id = %s AND student_profile_id = %s''', (teacher_user_id, student_profile_id))
    conn.commit()
    conn.close()

# --- ЗАМЕТКИ ---
def add_student_note(student_id, teacher_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO student_notes (student_profile_id, teacher_user_id, content) VALUES (%s, %s, %s) RETURNING id''', (student_id, teacher_id, content))
    note_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return note_id

def get_student_notes(student_id, teacher_id, limit=10):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM student_notes WHERE student_profile_id = %s AND teacher_user_id = %s ORDER BY created_at DESC LIMIT %s''', (student_id, teacher_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_all_student_notes(student_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM student_notes WHERE student_profile_id = %s AND teacher_user_id = %s ORDER BY created_at DESC''', (student_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_student_note(note_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM student_notes WHERE id = %s AND teacher_user_id = %s''', (note_id, teacher_id))
    conn.commit()
    conn.close()

def get_student_note_by_id(note_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, content, created_at FROM student_notes WHERE id = %s', (note_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def add_progress_note(student_id, teacher_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO student_progress_notes (student_profile_id, teacher_user_id, content) VALUES (%s, %s, %s) RETURNING id''', (student_id, teacher_id, content))
    note_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return note_id

def get_progress_notes(student_id, teacher_id, limit=20):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM student_progress_notes WHERE student_profile_id = %s AND teacher_user_id = %s ORDER BY created_at DESC LIMIT %s''', (student_id, teacher_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_progress_note_by_id(note_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, content, created_at FROM student_progress_notes WHERE id = %s', (note_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def update_progress_note(note_id, teacher_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE student_progress_notes SET content = %s WHERE id = %s AND teacher_user_id = %s''', (content, note_id, teacher_id))
    conn.commit()
    conn.close()

def delete_progress_note(note_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM student_progress_notes WHERE id = %s AND teacher_user_id = %s''', (note_id, teacher_id))
    conn.commit()
    conn.close()

# --- ЗАМЕТКИ УЧЕНИКА ОБ УЧИТЕЛЕ ---
def add_teacher_note(teacher_id, student_profile_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO teacher_notes (teacher_user_id, student_profile_id, content) VALUES (%s, %s, %s) RETURNING id''', (teacher_id, student_profile_id, content))
    note_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return note_id

def get_teacher_notes(teacher_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM teacher_notes WHERE teacher_user_id = %s AND student_profile_id = %s ORDER BY created_at DESC''', (teacher_id, student_profile_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_teacher_note(note_id, student_profile_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE teacher_notes SET content = %s WHERE id = %s AND student_profile_id = %s''', (content, note_id, student_profile_id))
    conn.commit()
    conn.close()

def delete_teacher_note(note_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM teacher_notes WHERE id = %s AND student_profile_id = %s''', (note_id, student_profile_id))
    conn.commit()
    conn.close()

def get_teacher_card_for_student(teacher_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT u.id, u.email, tp.display_name, tp.phone, tp.default_hourly_rate, tp.notes as teacher_info FROM users u LEFT JOIN teacher_profiles tp ON u.id = tp.user_id WHERE u.id = %s''', (teacher_id,))
    teacher = cursor.fetchone()
    if not teacher:
        conn.close()
        return None
    cursor.execute('''SELECT subject, hourly_rate, notes FROM teacher_students WHERE teacher_user_id = %s AND student_profile_id = %s''', (teacher_id, student_profile_id))
    link = cursor.fetchone()
    conn.close()
    return {
        'id': teacher['id'], 'email': teacher['email'],
        'display_name': teacher['display_name'] or teacher['email'].split('@')[0],
        'phone': teacher['phone'], 'default_hourly_rate': teacher['default_hourly_rate'],
        'teacher_info': teacher['teacher_info'],
        'subject': link['subject'] if link else None,
        'hourly_rate': link['hourly_rate'] if link else None,
        'link_notes': link['notes'] if link else None
    }

def update_student_view_of_teacher(teacher_id, student_profile_id, **kwargs):
    conn = get_db()
    cursor = conn.cursor()
    allowed_fields = ['subject', 'hourly_rate']
    updates = []
    values = []
    for field, value in kwargs.items():
        if field in allowed_fields:
            updates.append(f"{field} = %s")
            values.append(value)
    if updates:
        values.extend([teacher_id, student_profile_id])
        sql = f"UPDATE teacher_students SET {', '.join(updates)} WHERE teacher_user_id = %s AND student_profile_id = %s"
        cursor.execute(sql, values)
        conn.commit()
    conn.close()
```

---

### `app/models/tasks.py`

```python
import random
from app.db import get_db
from app.utils import normalize_keywords

def get_all_tasks(limit=50, offset=0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.id, t.condition, t.hint, t.solution, t.answer, t.keywords, t.user_id, t.created_at, u.email as author FROM tasks t LEFT JOIN users u ON t.user_id = u.id ORDER BY t.created_at DESC LIMIT %s OFFSET %s''', (limit, offset))
    rows = cursor.fetchall()
    cursor.execute('SELECT COUNT(*) as cnt FROM tasks')
    total = cursor.fetchone()['cnt']
    conn.close()
    return rows, total

def get_task_by_id(task_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.id, t.condition, t.hint, t.solution, t.answer, t.keywords, t.user_id, t.created_at, u.email as author FROM tasks t LEFT JOIN users u ON t.user_id = u.id WHERE t.id = %s''', (task_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def create_task(condition, hint=None, solution=None, answer=None, keywords=None, user_id=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO tasks (condition, hint, solution, answer, keywords, user_id) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id''', (condition, hint, solution, answer, keywords, user_id))
    task_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return task_id

def update_task(task_id, condition=None, hint=None, solution=None, answer=None, keywords=None):
    conn = get_db()
    cursor = conn.cursor()
    updates = []
    values = []
    if condition is not None:
        updates.append("condition = %s")
        values.append(condition)
    if hint is not None:
        updates.append("hint = %s")
        values.append(hint)
    if solution is not None:
        updates.append("solution = %s")
        values.append(solution)
    if answer is not None:
        updates.append("answer = %s")
        values.append(answer)
    if keywords is not None:
        updates.append("keywords = %s")
        values.append(keywords)
    if updates:
        values.append(task_id)
        cursor.execute(f"UPDATE tasks SET {', '.join(updates)} WHERE id = %s", values)
        conn.commit()
    conn.close()

def delete_task(task_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM tasks WHERE id = %s', (task_id,))
    conn.commit()
    conn.close()

def get_task_keywords():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT keywords FROM tasks WHERE keywords IS NOT NULL AND keywords != ''")
    rows = cursor.fetchall()
    conn.close()
    keywords = set()
    for row in rows:
        if row['keywords']:
            parts = row['keywords'].split(',')
            for part in parts:
                kw = part.strip().lower()
                if kw:
                    keywords.add(kw)
    return sorted(list(keywords))

def search_tasks(query, limit=20):
    conn = get_db()
    cursor = conn.cursor()
    search_pattern = f"%{query}%"
    cursor.execute('''SELECT t.id, t.condition, t.hint, t.solution, t.answer, t.keywords, t.user_id, t.created_at, u.email as author FROM tasks t LEFT JOIN users u ON t.user_id = u.id WHERE t.condition ILIKE %s OR t.keywords ILIKE %s ORDER BY t.created_at DESC LIMIT %s''', (search_pattern, search_pattern, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def search_tasks_by_keywords(keywords, exclude_ids=None, limit=50):
    print(f"[DEBUG] search_tasks_by_keywords called")
    print(f"[DEBUG] keywords: '{keywords}'")
    print(f"[DEBUG] exclude_ids: {exclude_ids}")
    print(f"[DEBUG] limit: {limit}")

    conn = get_db()
    cursor = conn.cursor()

    keywords_list = normalize_keywords(keywords)
    print(f"[DEBUG] normalized keywords: {keywords_list}")

    if not keywords_list:
        print(f"[DEBUG] No keywords after normalization!")
        conn.close()
        return []

    sql = "SELECT id, condition, hint, solution, answer, keywords FROM tasks"
    if exclude_ids:
        placeholders = ','.join(['%s' for _ in exclude_ids])
        sql += f" WHERE id NOT IN ({placeholders})"
        cursor.execute(sql, exclude_ids)
    else:
        cursor.execute(sql)

    rows = cursor.fetchall()
    print(f"[DEBUG] Loaded {len(rows)} tasks from DB")
    conn.close()

    result = []
    for row in rows:
        task = dict(row)
        task_keywords_normalized = normalize_keywords(task.get('keywords', ''))
        task_condition_lower = (task.get('condition', '') or '').lower()

        all_match = True
        for kw in keywords_list:
            kw_in_keywords = any(kw in tk for tk in task_keywords_normalized)
            kw_in_condition = kw in task_condition_lower
            if not kw_in_keywords and not kw_in_condition:
                all_match = False
                break

        if all_match:
            result.append(task)

    print(f"[DEBUG] Found {len(result)} matching tasks")
    random.shuffle(result)
    return result[:limit]

# --- ИЗБРАННЫЕ ЗАДАЧИ ---

def add_task_to_favorites(user_id, task_id):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute('''INSERT INTO favorite_tasks (user_id, task_id) VALUES (%s, %s)''', (user_id, task_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        return False
    finally:
        conn.close()

def remove_task_from_favorites(user_id, task_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM favorite_tasks WHERE user_id = %s AND task_id = %s''', (user_id, task_id))
    conn.commit()
    conn.close()
    return True

def is_task_in_favorites(user_id, task_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id FROM favorite_tasks WHERE user_id = %s AND task_id = %s''', (user_id, task_id))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def get_favorite_task_ids(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT task_id FROM favorite_tasks WHERE user_id = %s', (user_id,))
    ids = [row['task_id'] for row in cursor.fetchall()]
    conn.close()
    return ids

def get_user_favorite_tasks(user_id, limit=100, offset=0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT f.id as fav_id, f.created_at as fav_date, t.id, t.condition, t.hint, t.solution, t.answer, t.keywords FROM favorite_tasks f JOIN tasks t ON f.task_id = t.id WHERE f.user_id = %s ORDER BY f.created_at DESC LIMIT %s OFFSET %s''', (user_id, limit, offset))
    rows = cursor.fetchall()
    cursor.execute('SELECT COUNT(*) as cnt FROM favorite_tasks WHERE user_id = %s', (user_id,))
    total = cursor.fetchone()['cnt']
    conn.close()

    tasks = []
    for row in rows:
        tasks.append({
            'fav_id': row['fav_id'], 'id': row['id'], 'condition': row['condition'],
            'hint': row['hint'], 'solution': row['solution'], 'answer': row['answer'],
            'keywords': row['keywords'], 'fav_date': row['fav_date']
        })
    return tasks, total

def search_favorite_tasks(user_id, query, limit=50):
    conn = get_db()
    cursor = conn.cursor()
    search_pattern = f'%{query.lower()}%'
    cursor.execute('''SELECT f.id as fav_id, f.created_at as fav_date, t.id, t.condition, t.hint, t.solution, t.answer, t.keywords FROM favorite_tasks f JOIN tasks t ON f.task_id = t.id WHERE f.user_id = %s AND (LOWER(t.condition) LIKE %s OR LOWER(t.keywords) LIKE %s) ORDER BY f.created_at DESC LIMIT %s''', (user_id, search_pattern, search_pattern, limit))
    rows = cursor.fetchall()
    conn.close()

    tasks = []
    for row in rows:
        tasks.append({
            'fav_id': row['fav_id'], 'id': row['id'], 'condition': row['condition'],
            'hint': row['hint'], 'solution': row['solution'], 'answer': row['answer'],
            'keywords': row['keywords'], 'fav_date': row['fav_date']
        })
    return tasks
```

---

### `app/models/users.py`

```python
import psycopg2
from werkzeug.security import generate_password_hash
from app.db import get_db

def create_user(email, password, role='teacher'):
    conn = get_db()
    cursor = conn.cursor()
    p_hash = generate_password_hash(password)
    try:
        cursor.execute("INSERT INTO users (email, password_hash, role) VALUES (%s, %s, %s) RETURNING id", (email, p_hash, role))
        user_id = cursor.fetchone()['id']
        conn.commit()
        return user_id
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return None
    finally:
        conn.close()

def get_user_by_email(email):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, password_hash, role FROM users WHERE email = %s", (email,))
    user = cursor.fetchone()
    conn.close()
    return user

def get_user_by_id(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, password_hash, role, current_mode FROM users WHERE id = %s", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_all_users():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT u.id, u.email, u.role, (SELECT COUNT(*) FROM login_history WHERE user_id = u.id) as visits FROM users u ORDER BY u.id DESC''')
    users = cursor.fetchall()
    conn.close()
    return users

def update_user_role(user_id, new_role):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET role = %s WHERE id = %s", (new_role, user_id))
    conn.commit()
    conn.close()

def delete_user(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM login_history WHERE user_id = %s", (user_id,))
    cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
    conn.commit()
    conn.close()

def add_login_history(user_id, ip_address):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO login_history (user_id, ip_address) VALUES (%s, %s)", (user_id, ip_address))
    conn.commit()
    conn.close()

def find_user_by_email(email):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, role FROM users WHERE email = %s", (email,))
    row = cursor.fetchone()
    conn.close()
    return row
```

---

### `app/models/variants.py`

```python
from app.db import get_db

def create_variant(user_id, title=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO exam_variants (user_id, title) VALUES (%s, %s) RETURNING id", (user_id, title))
    variant_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return variant_id

def add_task_to_variant(variant_id, task_id, position, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO exam_variant_tasks (variant_id, task_id, position, keywords) VALUES (%s, %s, %s, %s)''', (variant_id, task_id, position, keywords))
    conn.commit()
    conn.close()

def get_variant(variant_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM exam_variants WHERE id = %s", (variant_id,))
    variant = cursor.fetchone()
    if not variant:
        conn.close()
        return None

    cursor.execute('''SELECT evt.id as vt_id, evt.task_id, evt.position, evt.keywords, t.condition, t.hint, t.solution, t.answer, t.keywords as task_keywords FROM exam_variant_tasks evt JOIN tasks t ON evt.task_id = t.id WHERE evt.variant_id = %s ORDER BY evt.position''', (variant_id,))
    tasks = []
    for row in cursor.fetchall():
        tasks.append({
            'vt_id': row['vt_id'], 'task_id': row['task_id'], 'position': row['position'],
            'keywords': row['keywords'], 'condition': row['condition'], 'hint': row['hint'],
            'solution': row['solution'], 'answer': row['answer'], 'task_keywords': row['task_keywords']
        })
    conn.close()
    return {
        'id': variant['id'], 'user_id': variant['user_id'], 'title': variant['title'],
        'created_at': variant['created_at'], 'tasks': tasks
    }

def get_user_variants(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT v.id, v.title, v.created_at, (SELECT COUNT(*) FROM exam_variant_tasks WHERE variant_id = v.id) as task_count FROM exam_variants v WHERE v.user_id = %s ORDER BY v.created_at DESC''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_variant(variant_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM exam_variants WHERE id = %s AND user_id = %s", (variant_id, user_id))
    if not cursor.fetchone():
        conn.close()
        return False
    cursor.execute("DELETE FROM exam_variant_tasks WHERE variant_id = %s", (variant_id,))
    cursor.execute("DELETE FROM exam_variants WHERE id = %s", (variant_id,))
    conn.commit()
    conn.close()
    return True

def remove_task_from_variant(variant_id, vt_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM exam_variant_tasks WHERE id = %s AND variant_id = %s", (vt_id, variant_id))
    conn.commit()
    conn.close()

def update_variant_title(variant_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE exam_variants SET title = %s WHERE id = %s", (title, variant_id))
    conn.commit()
    conn.close()

# --- ШАБЛОНЫ ---

def create_template(user_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO exam_templates (user_id, title) VALUES (%s, %s) RETURNING id", (user_id, title))
    template_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return template_id

def add_block_to_template(template_id, position, count, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO exam_template_blocks (template_id, position, count, keywords) VALUES (%s, %s, %s, %s)''', (template_id, position, count, keywords))
    conn.commit()
    conn.close()

def get_user_templates(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.id, t.title, t.created_at, (SELECT COUNT(*) FROM exam_template_blocks WHERE template_id = t.id) as block_count FROM exam_templates t WHERE t.user_id = %s ORDER BY t.created_at DESC''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_template(template_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM exam_templates WHERE id = %s", (template_id,))
    template = cursor.fetchone()
    if not template:
        conn.close()
        return None
    cursor.execute('''SELECT * FROM exam_template_blocks WHERE template_id = %s ORDER BY position''', (template_id,))
    blocks = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {
        'id': template['id'], 'user_id': template['user_id'], 'title': template['title'],
        'created_at': template['created_at'], 'blocks': blocks
    }

def delete_template(template_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM exam_templates WHERE id = %s AND user_id = %s", (template_id, user_id))
    if not cursor.fetchone():
        conn.close()
        return False
    cursor.execute("DELETE FROM exam_template_blocks WHERE template_id = %s", (template_id,))
    cursor.execute("DELETE FROM exam_templates WHERE id = %s", (template_id,))
    conn.commit()
    conn.close()
    return True

# === НАЗНАЧЕННЫЕ ПОДБОРКИ ===

def assign_variant_to_student(variant_id, teacher_id, student_profile_id, title=None):
    """Назначить подборку ученику"""
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM exam_variants WHERE id = %s', (variant_id,))
        v = cursor.fetchone()
        title = v['title'] if v else 'Подборка'
    cursor.execute('''SELECT id FROM assigned_variants
                      WHERE variant_id = %s AND student_profile_id = %s AND teacher_user_id = %s''',
                   (variant_id, student_profile_id, teacher_id))
    if cursor.fetchone():
        conn.close()
        return None
    cursor.execute('''INSERT INTO assigned_variants (variant_id, teacher_user_id, student_profile_id, title)
                      VALUES (%s, %s, %s, %s) RETURNING id''', (variant_id, teacher_id, student_profile_id, title))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id


def assign_variant_to_group(variant_id, teacher_id, group_id, title=None):
    """Назначить подборку группе"""
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM exam_variants WHERE id = %s', (variant_id,))
        v = cursor.fetchone()
        title = v['title'] if v else 'Подборка'
    cursor.execute('''SELECT id FROM assigned_group_variants
                      WHERE variant_id = %s AND group_id = %s AND teacher_user_id = %s''',
                   (variant_id, group_id, teacher_id))
    if cursor.fetchone():
        conn.close()
        return None
    cursor.execute('''INSERT INTO assigned_group_variants (variant_id, teacher_user_id, group_id, title)
                      VALUES (%s, %s, %s, %s) RETURNING id''', (variant_id, teacher_id, group_id, title))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id


def get_assigned_variants_for_student(student_profile_id, teacher_id):
    """Получить подборки, назначенные ученику конкретным учителем"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT av.id, av.variant_id, av.title, av.assigned_date, av.status, av.edited_at,
                             v.title as variant_title, v.created_at as variant_created
                      FROM assigned_variants av
                      JOIN exam_variants v ON av.variant_id = v.id
                      WHERE av.student_profile_id = %s AND av.teacher_user_id = %s
                      ORDER BY av.assigned_date DESC''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_assigned_group_variants(group_id, teacher_id):
    """Получить подборки, назначенные группе"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT agv.id, agv.variant_id, agv.title, agv.assigned_date, agv.status, agv.edited_at,
                             v.title as variant_title, v.created_at as variant_created
                      FROM assigned_group_variants agv
                      JOIN exam_variants v ON agv.variant_id = v.id
                      WHERE agv.group_id = %s AND agv.teacher_user_id = %s
                      ORDER BY agv.assigned_date DESC''', (group_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_all_assigned_variants(teacher_id):
    """Все подборки, назначенные учителем (для дашборда)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT av.id, av.variant_id, av.title, av.assigned_date, av.status, av.edited_at,
                             av.student_profile_id,
                             ts.display_name as student_name,
                             v.title as variant_title
                      FROM assigned_variants av
                      JOIN teacher_students ts ON av.student_profile_id = ts.student_profile_id AND ts.teacher_user_id = %s
                      JOIN exam_variants v ON av.variant_id = v.id
                      WHERE av.teacher_user_id = %s
                      ORDER BY av.assigned_date DESC''', (teacher_id, teacher_id))
    student_variants = cursor.fetchall()

    cursor.execute('''SELECT agv.id, agv.variant_id, agv.title, agv.assigned_date, agv.status, agv.edited_at,
                             agv.group_id,
                             g.name as group_name,
                             v.title as variant_title
                      FROM assigned_group_variants agv
                      JOIN groups g ON agv.group_id = g.id
                      JOIN exam_variants v ON agv.variant_id = v.id
                      WHERE agv.teacher_user_id = %s
                      ORDER BY agv.assigned_date DESC''', (teacher_id,))
    group_variants = cursor.fetchall()
    conn.close()
    return {'students': student_variants, 'groups': group_variants}


def update_assigned_variant_edited(assignment_id, teacher_id):
    """Пометить подборку как отредактированную"""
    from datetime import datetime
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    cursor.execute('''UPDATE assigned_variants SET edited_at = %s WHERE id = %s AND teacher_user_id = %s''',
                   (now, assignment_id, teacher_id))
    conn.commit()
    conn.close()


def update_assigned_group_variant_edited(assignment_id, teacher_id):
    """Пометить групповую подборку как отредактированную"""
    from datetime import datetime
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    cursor.execute('''UPDATE assigned_group_variants SET edited_at = %s WHERE id = %s AND teacher_user_id = %s''',
                   (now, assignment_id, teacher_id))
    conn.commit()
    conn.close()


def delete_assigned_variant(assignment_id, teacher_id):
    """Удалить назначение подборки ученику"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM assigned_variants WHERE id = %s AND teacher_user_id = %s''',
                   (assignment_id, teacher_id))
    conn.commit()
    conn.close()


def delete_assigned_group_variant(assignment_id, teacher_id):
    """Удалить назначение подборки группе"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM assigned_group_variants WHERE id = %s AND teacher_user_id = %s''',
                   (assignment_id, teacher_id))
    conn.commit()
    conn.close()


def get_student_assigned_variants(student_profile_id):
    """Все подборки, назначенные ученику (для режима ученика)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT av.id, av.variant_id, av.title, av.assigned_date, av.status, av.edited_at,
                             av.teacher_user_id,
                             u.email as teacher_email,
                             tp.display_name as teacher_name,
                             v.title as variant_title
                      FROM assigned_variants av
                      JOIN exam_variants v ON av.variant_id = v.id
                      JOIN users u ON av.teacher_user_id = u.id
                      LEFT JOIN teacher_profiles tp ON av.teacher_user_id = tp.user_id
                      WHERE av.student_profile_id = %s
                      ORDER BY av.assigned_date DESC''', (student_profile_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_group_assigned_variants_for_student(group_id):
    """Подборки, назначенные группе (для ученика в группе)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT agv.id, agv.variant_id, agv.title, agv.assigned_date, agv.status, agv.edited_at,
                             agv.teacher_user_id,
                             g.name as group_name,
                             v.title as variant_title
                      FROM assigned_group_variants agv
                      JOIN exam_variants v ON agv.variant_id = v.id
                      JOIN groups g ON agv.group_id = g.id
                      WHERE agv.group_id = %s
                      ORDER BY agv.assigned_date DESC''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows
```

---

## Что было изменено — сводка

| Изменение | Где | Было | Стало |
|---|---|---|---|
| Плейсхолдеры | Все файлы | `?` | `%s` |
| Получение ID | Все INSERT | `cursor.lastrowid` | `RETURNING id` + `cursor.fetchone()['id']` |
| Регистронезависимый поиск | `tasks.py`, `quiz.py`, `knowledge.py` | `LIKE` | `ILIKE` |
| Исключение дубликата | `users.py` | `sqlite3.IntegrityError` | `psycopg2.errors.UniqueViolation` |
| Исключение дубликата | `tasks.py`, `quiz.py`, `groups.py` | `except Exception:` | добавлен `conn.rollback()` |
| Дата | `lessons.py` | `date('now', '+' \|\| ? \|\| ' days')` | `CURRENT_DATE + INTERVAL '1 day' * %s` |
| Доступ к колонке | `students.py` | `row[0]` | `row['student_profile_id']` |
| Баг | `knowledge.py` | `tags LIKE ?` | `keywords ILIKE %s` |
| Импорт | `quiz.py`, `students.py` | `import sqlite3` | убран |
| Дубликаты функций | `collections.py` | `mark_assigned_viewed` и `get_assigned_to_student` определены дважды | оставлена последняя (более полная) версия |

## Дальнейшие шаги

1. **Создай аккаунт на Supabase** — после создания проекта они дадут строку подключения (Connection String). Она выглядит примерно так: `postgresql://postgres.xxxx:password@aws-0-region.pooler.supabase.com:6543/postgres`

2. **Создай аккаунт на Render** — подключи свой GitHub репозиторий

3. В **Render** добавь переменные окружения:
   - `DATABASE_URL` — строка подключения из Supabase
   - `SECRET_KEY` — любой случайный ключ
   - `VENICE_API_KEY` — твой ключ от Venice.ai

4. Когда всё будет настроено, `init_db()` при первом запуске создаст все таблицы в PostgreSQL автоматически.

5. Для **переноса данных** из старой SQLite — я напишу скрипт миграции, когда будешь готов.

Что осталось прислать? Файлы из `app/routes/` — там тоже могут быть SQL-запросы или SQLite-специфичный код, который нужно будет адаптировать. Но если роуты только вызывают функции из моделей, то они могут не требовать изменений.

