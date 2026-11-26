# Документация проекта «Arete»

## 1. Краткое описание
**Arete** — это веб-платформа для репетиторов, объединяющая функции CRM (учёт учеников, групп, занятий, финансов), конструктора образовательных материалов (банк задач, тесты, подборки) и AI-ассистента — **чат-генератора подборок** с поддержкой vision, function calling, RAG, памяти, генерации изображений и настраиваемых параметров генерации.

Проект написан на Python (Flask) и мигрирован со старого стека (PythonAnywhere + SQLite) на новый (Render + Supabase/PostgreSQL).

## 2. Технологический стек
- **Backend:** Python 3.14, Flask 3.1.3
- **База данных:** PostgreSQL (через Supabase)
- **Драйвер БД:** `psycopg2-binary` (`RealDictCursor`)
- **Хранилище изображений:** Supabase Storage (бакет `chat-images`, public read policy)
- **Авторизация:** Flask-Login 0.6.3
- **WSGI-сервер:** Gunicorn 23.0.0
- **AI-интеграции:** Venice.ai API
  - Модель чата по умолчанию: `openai-gpt-6-luna` (vision + function calling + reasoning)
  - Админ может выбрать другую модель в настройках чата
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
│   ├── db.py                # Подключение к PostgreSQL, схема БД, миграции (настройки чата)
│   ├── ai.py                # Venice.ai: chat, embeddings, generate_image, filter_reasoning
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
│   │   ├── chat.py          # Чаты, сообщения, update_chat_settings
│   │   └── storage.py       # Supabase Storage
│   ├── routes/
│   │   ├── main.py          # Дашборд
│   │   ├── chat.py          # Чат-генератор подборок + настройки + контекст адресата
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

## 5. Чат-генератор подборок

### Настройки чата
Каждый чат имеет индивидуальные настройки, сохраняемые в таблице `chats`:
- **Режим генерации** (`prompt_id`) — выбор промпта-пресета из `generation_prompts`
- **Адресат** (`student_profile_id` или `group_id`) — для подстановки контекста в системный промпт:
  - Ученик: имя, класс, школа, цели, предмет, заметки учителя
  - Группа: название, предмет, описание, заметки и прогресс-заметки
- **Параметры генерации**:
  - `temperature` (0–2, по умолчанию 0.7)
  - `top_p` (0–1, по умолчанию 1.0)
  - `top_k` (0–100, по умолчанию 40)
  - `max_tokens` (1000–64000, по умолчанию 16000)
  - `frequency_penalty` (−2 до 2, по умолчанию 0)
  - `presence_penalty` (−2 до 2, по умолчанию 0)
- **Reasoning** (`enable_reasoning`) — включить/выключить рассуждения ИИ (по умолчанию выключено)
- **Модель ИИ** (`model`) — только для роли `admin` (по умолчанию `openai-gpt-6-luna`)

Настройки сохраняются через `POST /chat/<id>/settings` и применяются при каждом запросе к ИИ.

### Контекст адресата
Если в настройках чата выбран ученик или группа, `build_system_prompt()` добавляет в системный промпт блок `### Контекст ученика` или `### Контекст группы` с данными из CRM. Это позволяет ИИ учитывать индивидуальные особенности ученика или группы при генерации материалов.

### Фильтрация reasoning
Venice.ai API может возвращать блоки reasoning внутри `content`. Функция `filter_reasoning_from_content()` в `app/ai.py` удаляет:
- ENCRYPTED_REASONING маркеры
- Строки, начинающиеся с `"reasoning:"`
- Фразы Venice.ai: `"I want to..."`, `"I'm considering..."`, `"I need..."`, `"I find..."`, `"I try..."`, `"Instead, I..."`, `"However, I..."`, `"Therefore, I..."` и др.
- NUL-байты (`\x00`)

### Обработка пустых ответов
Если ИИ возвращает пустой `content`:
1. Fallback на `reasoning_content`
2. Повторный запрос через 1 секунду
3. Если `finish_reason == "length"` — сообщение про увеличение `max_tokens`
4. Если всё ещё пусто — понятное сообщение пользователю

## 6. Печать и экспорт материалов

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

## 7. Схема базы данных (основные таблицы)

### Пользователи и связи
- `users` — id, email, password_hash, role, current_mode, **username** (уникальный)
- `connection_requests` — from_user_id, to_user_id, request_type, status (pending/accepted/rejected)
- `student_profiles` — id, user_id, name, grade, school, status
- `teacher_students` — teacher_user_id, student_profile_id, display_name, subject, hourly_rate
- `teacher_profiles` — display_name, phone, default_hourly_rate

### CRM
- `lessons`, `transactions`, `student_notes`, `student_progress_notes`, `teacher_notes`
- `groups`, `group_students`, `group_lessons`, `group_lesson_attendance`, `group_notes`, `group_progress_notes`

### Материалы
- `saved_collections` — сохранённые AI-генерации
- `tasks`, `exam_variants`, `exam_variant_tasks`, `exam_templates`
- `quiz_questions`, `quiz_variants`, `quiz_variant_questions`, `quiz_results`
- `assigned_materials`, `assigned_variants`, `assigned_quizzes` (индивидуальные и групповые)
- `assignment_field_visibility` — настройки видимости полей задач

### Чаты (с настройками)
- `chats` — id, user_id, title, student_profile_id, **group_id**, collection_content, collection_title, prompt_id, **temperature**, **top_p**, **top_k**, **max_tokens**, **enable_reasoning**, **model**, **frequency_penalty**, **presence_penalty**
- `chat_messages` — chat_id, role, content, image_url

### База знаний
- `knowledge_base` — title, content, keywords, embedding, type (rules/example), folder
Все README-файлы обновлены с учётом: настроек чата (параметры генерации, модель, reasoning), контекста адресата (ученик/группа), фильтрации reasoning, обработки пустых ответов, очистки NUL-байтов и новых эндпоинтов/функций. Если нужно что-то добавить или уточнить — дай знать.
