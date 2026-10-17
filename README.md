# arete-main

Полная документация к проекту **Arete**.

---

# Документация проекта «Arete»

## 1. Краткое описание
**Arete** — это веб-платформа для репетиторов, объединяющая функции CRM (учёт учеников, групп, занятий, финансов), конструктора образовательных материалов (банк задач, тесты, подборки) и AI-ассистента — **чат-генератора подборок** с поддержкой vision, function calling и памятью.

Проект написан на Python (Flask) и мигрирован со старого стека (PythonAnywhere + SQLite) на новый (Render + Supabase/PostgreSQL).

## 2. Технологический стек
- **Backend:** Python 3.14, Flask 3.1.3
- **База данных:** PostgreSQL (через Supabase)
- **Драйвер БД:** `psycopg2-binary` (`RealDictCursor`)
- **Хранилище изображений:** Supabase Storage (бакет `chat-images`)
- **Авторизация:** Flask-Login 0.6.3
- **WSGI-сервер:** Gunicorn 23.0.0
- **AI-интеграции:** Venice.ai API
  - Модель чата: `openai-gpt-6-luna` (vision + function calling + reasoning)
  - Модель эмбеддингов: `text-embedding-bge-m3`
- **Векторная алгебра:** NumPy 2.1.3
- **Фронтенд-рендеринг:** MathJax (формулы), JSXGraph (чертежи), marked.js (Markdown)
- **Хостинг:**
  - Приложение: Render (Web Service)
  - База данных: Supabase (Connection Pooler, порт 6543)
  - Изображения: Supabase Storage

## 3. Архитектура и файловая структура

```text
arete/
├── app/
│   ├── __init__.py          # Инициализация Flask, регистрация Blueprint, Flask-Login
│   ├── config.py            # Конфигурация (БД, Venice, Supabase Storage)
│   ├── db.py                # Подключение к PostgreSQL и создание схемы БД
│   ├── ai.py                # Venice.ai: chat (vision + function calling), embeddings
│   ├── auth.py              # Класс User для Flask-Login
│   ├── utils.py             # Вспомогательные функции
│   ├── models/
│   │   ├── users.py         # Пользователи
│   │   ├── students.py      # Ученики и заметки
│   │   ├── groups.py        # Группы и групповые занятия
│   │   ├── lessons.py       # Индивидуальные занятия и транзакции
│   │   ├── tasks.py         # Банк задач и избранное
│   │   ├── variants.py      # Подборки (без ИИ) и шаблоны
│   │   ├── quiz.py          # Банк тестовых вопросов, тесты и результаты
│   │   ├── knowledge.py     # База знаний и векторный поиск
│   │   ├── collections.py   # Сохранённые AI-генерации
│   │   ├── assignments.py   # Назначения материалов, подборок и тестов
│   │   ├── catalog.py       # Каталог промптов и шаблонов
│   │   ├── chat.py          # ЧАТЫ: CRUD для чатов и сообщений — НОВОЕ
│   │   └── storage.py       # Supabase Storage: загрузка/удаление изображений — НОВОЕ
│   ├── routes/
│   │   ├── main.py          # Дашборд (старый /generate → редирект на /chat/new)
│   │   ├── chat.py          # Чат-генератор подборок — НОВОЕ, главный функционал
│   │   ├── auth.py          # Вход/регистрация
│   │   ├── admin.py         # Админ-панель
│   │   ├── students.py      # CRM учеников
│   │   ├── groups.py        # Группы
│   │   ├── constructor.py   # Конструктор вариантов (без ИИ)
│   │   ├── quiz.py          # Конструктор тестов
│   │   ├── catalog.py       # Каталог
│   │   ├── collections.py   # Работа с подборками
│   │   └── student_mode.py  # Интерфейс ученика
│   ├── templates/           # HTML-шаблоны Jinja2
│   └── static/              # CSS, JS, изображения
├── run.py                   # Точка входа
├── requirements.txt         # Зависимости
├── render.yaml              # Конфигурация деплоя
└── .gitignore
4. Структура базы данных (PostgreSQL)
База данных состоит из 45+ таблиц. В PostgreSQL используется SERIAL для автоинкремента, TIMESTAMP DEFAULT CURRENT_TIMESTAMP, доступ через RealDictCursor.

Блок 1. Пользователи и авторизация

users, login_history, teacher_profiles, student_profiles, teacher_students
Блок 2. CRM и Финансы

lessons, groups, group_students, group_lessons, group_lesson_attendance
transactions, различные типы заметок
Блок 3. Контент (Банк задач и тестов)

tasks, favorite_tasks, quiz_questions, favorite_questions
exam_variants, exam_variant_tasks, quiz_variants, quiz_variant_questions, quiz_results
Блок 4. Шаблоны и каталоги

exam_templates, exam_template_blocks, quiz_templates, quiz_template_blocks
catalog_templates, catalog_quiz_templates
Блок 5. AI и База знаний

knowledge_base (эмбеддинги как JSON), generation_prompts, user_prompts, public_prompts, saved_collections
Блок 6. Назначения

assigned_materials, assigned_variants, assigned_quizzes (+ групповые версии)
assignment_field_visibility
Блок 7. Чаты генератора подборок — НОВОЕ

chats (id, user_id, title, student_profile_id, collection_content, collection_title, prompt_id, created_at, updated_at)
chat_messages (id, chat_id, role, content, image_url, created_at)
5. Чат-генератор подборок (главный функционал)
Архитектура
Backend: app/routes/chat.py — blueprint с маршрутами для CRUD чатов и отправки сообщений
AI: app/ai.py → chat_with_ai() — мульти-тур вызов с tools (function calling) и vision
Модель: app/models/chat.py — CRUD + get_messages_for_ai() (формирует мультимодальные сообщения с image_url)
Хранилище: app/models/storage.py — загрузка изображений в Supabase Storage
Frontend: templates/chat_view.html — две вкладки («Чат» + «Подборка»), синхронизация через JS-переменные
Function calling
ИИ использует инструмент update_collection(content) — передаёт полное содержимое подборки в Markdown. Backend сохраняет его в chats.collection_content.

Vision
Пользователь может прикрепить изображение (кнопка 📎 или Ctrl+V). Изображение загружается в Supabase Storage, URL сохраняется в chat_messages.image_url. При отправке в API формируется мультимодальное сообщение.

System prompt
build_system_prompt() собирает контекст:

Базовый промпт (из generation_prompts по chat.prompt_id)
Текущее содержимое подборки
Контекст ученика (имя, класс, цели, заметки)
Информация из базы знаний (векторный поиск по запросу пользователя)
Правила работы (вызвать функцию, объяснить, формат)
6. Особенности кода
Сырые SQL-запросы без ORM
Плейсхолдеры: %s (PostgreSQL)
Получение ID: INSERT ... RETURNING id
Регистронезависимый поиск: ILIKE
Доступ к колонкам: row['column_name'] (RealDictCursor)
Инициализация БД: init_db() при старте, CREATE TABLE IF NOT EXISTS
Векторы: эмбеддинги в JSON, поиск через NumPy cosine_similarity
Рендеринг на фронтенде: safeMarkdown() обрабатывает Markdown + LaTeX + JSXGraph-блоки
7. Деплой и окружение
Деплой на Render. При пуше в main происходит автоматический пересбор.

Переменные окружения:

Переменная	Назначение
DATABASE_URL	Строка подключения к Supabase (с ?sslmode=require, порт 6543)
SECRET_KEY	Ключ для сессий Flask
VENICE_API_KEY	Ключ Venice.ai API
SUPABASE_KEY	Service Role Key Supabase (для Storage)
SUPABASE_URL	URL проекта Supabase (опционально)
SUPABASE_STORAGE_BUCKET	Имя бакета (по умолчанию chat-images)
Настройка Supabase Storage:

Создать бакет chat-images в Supabase Dashboard → Storage
Включить Public access (чтобы ИИ мог читать картинки по URL)
Добавить SUPABASE_KEY (Service Role Key) в переменные окружения Render
Команды Render:

Build: pip install -r requirements.txt
Start: gunicorn run:app --timeout 300
---

# Readme_data.md

```markdown
# Папка data/ — старая база данных

Содержит файл SQLite (`.db` или `.sqlite`) из версии проекта на PythonAnywhere.

## Назначение

Эта база — источник данных для миграции в PostgreSQL (Supabase). После миграции папка не нужна.

## Миграция

Скрипт миграции прочитает данные из SQLite-файла и вставит их в PostgreSQL через `DATABASE_URL`. Порядок миграции важен из-за внешних ключей:

1. `users` → `login_history`
2. `users` → `teacher_profiles`, `student_profiles`
3. `student_profiles` + `users` → `teacher_students`
4. `teacher_students` → `groups`, `group_students`
5. `tasks`, `quiz_questions` → варианты, шаблоны
6. `saved_collections`, `exam_variants`, `quiz_variants` → назначения
7. `lessons`, `transactions`, `notes`

## Безопасность

Файл `.db` исключён из git через `.gitignore` (`*.db`, `*.sqlite`). Не коммитить.
