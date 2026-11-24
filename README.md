# Документация проекта «Arete»

## 1. Краткое описание
**Arete** — это веб-платформа для репетиторов, объединяющая функции CRM (учёт учеников, групп, занятий, финансов), конструктора образовательных материалов (банк задач, тесты, подборки) и AI-ассистента — **чат-генератора подборок** с поддержкой vision, function calling, RAG, памяти и генерации изображений.

Проект написан на Python (Flask) и мигрирован со старого стека (PythonAnywhere + SQLite) на новый (Render + Supabase/PostgreSQL).

## 2. Технологический стек
- **Backend:** Python 3.14, Flask 3.1.3
- **База данных:** PostgreSQL (через Supabase)
- **Драйвер БД:** `psycopg2-binary` (`RealDictCursor`)
- **Хранилище изображений:** Supabase Storage (бакет `chat-images`, public read policy)
- **Авторизация:** Flask-Login 0.6.3
- **WSGI-сервер:** Gunicorn 23.0.0
- **AI-интеграции:** Venice.ai API
  - Модель чата: `openai-gpt-6-luna` (vision + function calling + reasoning)
  - Модель эмбеддингов: `text-embedding-bge-m3`
  - Модель генерации изображений: `IMAGE_MODEL`
- **Векторная алгебра:** NumPy 2.1.3
- **Фронтенд-рендеринг:** MathJax, JSXGraph, marked.js, inline SVG
- **Хостинг:** Render (Web Service), Supabase (БД + Storage)

## 3. Система связей учитель–ученик

### Никнеймы
Каждый пользователь имеет уникальный никнейм (`@username`), который используется для поиска и идентификации.

### Заявки на связь
Связь между учителем и учеником устанавливается через двустороннюю систему заявок:
1. Пользователь ищет другого по нику на странице `/search-user`
2. Отправляется заявка типа `teacher_to_student` или `student_to_teacher`
3. Получатель видит заявки на страницах «Мои ученики» или «Мои учителя»
4. Принятие заявки автоматически создаёт `student_profile` (если нет) и связь в `teacher_students`
5. Любая сторона может разорвать связь кнопкой «Удалить связь»

### Группы
Группы создаются учителем вручную. В них добавляются ученики, с которыми есть подтверждённая связь. Добавление осуществляется через модальное окно поиска по нику.

## 4. Архитектура и файловая структура

```text
arete/
├── app/
│   ├── __init__.py          # Инициализация Flask, Flask-Login, контекстные процессоры
│   ├── config.py            # Конфигурация (БД, Venice, Supabase Storage)
│   ├── db.py                # Подключение к PostgreSQL, схема БД, миграции
│   ├── ai.py                # Venice.ai: chat, embeddings, generate_image
│   ├── auth.py              # Класс User, декораторы admin_required, tester_required
│   ├── utils.py             # Вспомогательные функции
│   ├── models/
│   │   ├── users.py         # Пользователи, заявки на связь, никнеймы
│   │   ├── students.py      # Ученики, заметки, прогресс
│   │   ├── groups.py        # Группы, занятия, заметки
│   │   ├── lessons.py       # Индивидуальные занятия и транзакции
│   │   ├── tasks.py         # Банк задач и избранное
│   │   ├── variants.py      # Подборки (без ИИ) и шаблоны
│   │   ├── quiz.py          # Банк тестовых вопросов, тесты и результаты
│   │   ├── knowledge.py     # База знаний, RAG
│   │   ├── collections.py   # Сохранённые AI-генерации, назначения
│   │   ├── assignments.py   # Назначения материалов, подборок, тестов
│   │   ├── catalog.py       # Каталог промптов и шаблонов
│   │   ├── chat.py          # Чаты и сообщения (vision-формат)
│   │   └── storage.py       # Supabase Storage
│   ├── routes/
│   │   ├── main.py          # Дашборд
│   │   ├── chat.py          # Чат-генератор подборок
│   │   ├── auth.py          # Авторизация, поиск, заявки
│   │   ├── admin.py         # Админ-панель
│   │   ├── students.py      # CRM учеников
│   │   ├── groups.py        # Группы
│   │   ├── student_mode.py  # Интерфейс ученика
│   │   ├── constructor.py   # Конструктор вариантов
│   │   ├── quiz.py          # Конструктор тестов
│   │   ├── catalog.py       # Каталог
│   │   └── collections.py   # Работа с подборками, экспорт
│   ├── templates/           # HTML-шаблоны Jinja2
│   └── static/              # CSS, JS, изображения
├── run.py                   # Точка входа
├── requirements.txt         # Зависимости
├── render.yaml              # Конфигурация деплоя
└── .gitignore
```

## 5. Печать и экспорт материалов

### Печать в PDF
- `/my/collections/<id>/print` — печать сохранённой подборки
- `/chat/<id>/print` (POST) — печать черновика из чата без сохранения
- Шаблон `print_collection.html` с `@page { margin: 0; size: A4; }` и автопечатью через 1 секунду

### Экспорт в Markdown
- `/my/collections/<id>/export/md` — создаёт `.md` файл с формулами LaTeX

### Экспорт в HTML
- `/my/collections/<id>/export/html` — standalone `.html` с JSXGraph, MathJax и встроенными стилями

### Кодировка имён файлов
Кириллица кодируется через `urllib.parse.quote()` в заголовке `Content-Disposition` (`filename*=UTF-8''...`).

## 6. Схема базы данных (основные таблицы)

### Пользователи и связи
- `users` — id, email, password_hash, role, current_mode, **username** (уникальный)
- `connection_requests` — from_user_id, to_user_id, request_type, status (pending/accepted/rejected)
- `student_profiles` — id, user_id, name, grade, school, status
- `teacher_students` — teacher_user_id, student_profile_id, display_name, subject, hourly_rate
- `teacher_profiles` — display_name, phone, default_hourly_rate

### CRM
- `lessons`, `transactions`, `student_notes`, `student_progress_notes`, `teacher_notes`
- `groups`, `group_students`, `group_lessons`, `group_lesson_attendance`, `group_notes`

### Материалы
- `saved_collections` — сохранённые AI-генерации
- `tasks`, `exam_variants`, `exam_variant_tasks`, `exam_templates`
- `quiz_questions`, `quiz_variants`, `quiz_variant_questions`, `quiz_results`
- `assigned_materials`, `assigned_variants`, `assigned_quizzes` (индивидуальные и групповые)
- `assignment_field_visibility` — настройки видимости полей задач

### Чаты
- `chats` — id, user_id, title, student_profile_id, collection_content, prompt_id
- `chat_messages` — chat_id, role, content, image_url

### База знаний
- `knowledge_base` — title, content, keywords, embedding, type (rules/example), folder
