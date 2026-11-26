# Документация проекта «Arete»

## 1. Краткое описание
**Arete** — это веб-платформа для репетиторов, объединяющая функции CRM (учёт учеников, групп, занятий, финансов), конструктора образовательных материалов (банк задач, тесты, подборки), AI-ассистента — чат-генератора подборок с поддержкой vision, function calling, RAG, памяти, генерации изображений и настраиваемых параметров генерации, а также **систему ежедневных тренировок** с ИИ-генерацией, ИИ-проверкой и интерактивными заданиями.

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
- **Фронтенд-рендеринг:** MathJax (LaTeX), JSXGraph (чертежи/графики), marked.js (Markdown), inline SVG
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
Группы создаются учителем вручную. В них добавляются ученики, с которыми есть подтверждённая связь.

## 4. Система тренировок

### Обзор
Тренировки — это ежедневные задания на 10-15 минут, которые публикуются по сериям и автоматически рассылаются подписчикам.

### Структура
- **Серия тренировок** (`training_series`) — набор тренировок по теме (название, краткое название, описание)
- **Тренировка** (`trainings`) — конкретное задание на день (HTML-контент, дата публикации)
- **Подписка** (`training_subscriptions`) — связь пользователя с серией
- **Ответ** (`training_responses`) — ответ ученика с ИИ-проверкой и возможностью запросить проверку админа

### Типы заданий
1. **Интерактивные задания (MCQ)** — множественный выбор с мгновенной программной проверкой:
   - Формат: `<div class="interactive-task" data-type="mcq" data-correct="0,2">`
   - Поддержка выбора нескольких правильных вариантов
   - Минимум 6 вариантов ответа
2. **Задания с развёрнутым ответом** — проверяются ИИ:
   - Ученик пишет решение в Markdown+LaTeX поле
   - Можно прикрепить изображение
   - ИИ ставит оценку (X/10) и пишет комментарий
   - Ученик может запросить проверку админа
3. **Чертежи и графики** — JSXGraph в JSON-формате
4. **Формулы** — LaTeX ($...$ и $$...$$) рендерится через MathJax

### ИИ-генерация тренировок
Админ может сгенерировать тренировку через ИИ:
- Системный промпт требует использования LaTeX, MCQ-формата, JSXGraph
- Пост-обработка: конвертация стандартных `<ul>` в интерактивные MCQ-блоки
- ИИ возвращает чистый HTML-код

### ИИ-проверка ответов
При отправке ответа учеником:
1. Извлекается текст тренировки (HTML → plain text)
2. Формируется промпт для ИИ с текстом тренировки и ответом ученика
3. ИИ возвращает оценку (X/10) и комментарий
4. Результат сохраняется в БД (статус `ai_checked`)
5. Ученик может запросить проверку админа (статус `admin_requested`)
6. Админ проверяет и отправляет свою оценку (статус `admin_checked`)

### Время публикации
- Админ выбирает время в своём часовом поясе
- Браузер конвертирует в UTC перед отправкой на сервер
- Сервер хранит UTC
- При отображении: `publish_date <= CURRENT_TIMESTAMP` (серверное UTC)
- В списке тренировок время отображается в формате `HH:MM`

### Процесс
1. Админ создаёт серию тренировок
2. Админ создаёт тренировки (вручную или через ИИ)
3. Админ публикует тренировку, выбирая дату/время
4. Ученик подписывается на серии в каталоге
5. В «Моих тренировках» ученик видит опубликованные тренировки
6. Ученик выполняет задания и отправляет ответ
7. ИИ автоматически проверяет развёрнутые ответы
8. Ученик может запросить проверку админа
9. Админ проверяет и отправляет свою оценку

## 5. Архитектура и файловая структура

```text
arete/
├── app/
│   ├── __init__.py          # Инициализация Flask, Flask-Login, контекстные процессоры
│   ├── config.py            # Конфигурация (БД, Venice, Supabase Storage)
│   ├── db.py                # Подключение к PostgreSQL, схема БД, миграции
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
│   │   ├── trainings.py     # Серии, тренировки, подписки, ответы
│   │   └── storage.py       # Supabase Storage
│   ├── routes/
│   │   ├── main.py          # Дашборд
│   │   ├── chat.py          # Чат-генератор подборок + настройки
│   │   ├── trainings.py     # Тренировки: каталог, мои, проверки, админка, ИИ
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

## 6. Чат-генератор подборок

### Настройки чата
Каждый чат имеет индивидуальные настройки, сохраняемые в таблице `chats`:
- **Режим генерации** (`prompt_id`) — выбор промпта-пресета
- **Адресат** (`student_profile_id` или `group_id`) — для подстановки контекста
- **Параметры генерации**: `temperature`, `top_p`, `top_k`, `max_tokens`, `frequency_penalty`, `presence_penalty`
- **Reasoning** (`enable_reasoning`) — включить/выключить рассуждения ИИ
- **Модель ИИ** (`model`) — только для роли `admin`

### Контекст адресата
Если выбран ученик или группа, `build_system_prompt()` добавляет в системный промпт блок с данными из CRM.

### Фильтрация reasoning
`filter_reasoning_from_content()` удаляет блоки reasoning из ответа ИИ.

## 7. Печать и экспорт материалов

### Печать в PDF
- `/my/collections/<id>/print` — печать сохранённой подборки
- `/chat/<id>/print` (POST) — печать черновика из чата

### Экспорт в Markdown/HTML
- `/my/collections/<id>/export/md` — `.md` файл с LaTeX
- `/my/collections/<id>/export/html` — standalone `.html` с JSXGraph, MathJax

## 8. Схема базы данных (основные таблицы)

### Пользователи и связи
- `users` — id, email, password_hash, role, current_mode, username
- `connection_requests` — from_user_id, to_user_id, request_type, status
- `student_profiles` — id, user_id, name, grade, school, status
- `teacher_students` — teacher_user_id, student_profile_id, display_name, subject

### CRM
- `lessons`, `transactions`, `student_notes`, `student_progress_notes`, `teacher_notes`
- `groups`, `group_students`, `group_lessons`, `group_lesson_attendance`, `group_notes`, `group_progress_notes`

### Материалы
- `saved_collections`, `tasks`, `exam_variants`, `quiz_variants`
- `assigned_materials`, `assigned_variants`, `assigned_quizzes`
- `assignment_field_visibility`

### Чаты
- `chats` — id, user_id, title, student_profile_id, group_id, collection_content, prompt_id, temperature, top_p, top_k, max_tokens, enable_reasoning, model, frequency_penalty, presence_penalty
- `chat_messages` — chat_id, role, content, image_url

### Тренировки
- `training_series` — id, name, short_name, description, created_at
- `trainings` — id, series_id, content, publish_date, created_at
- `training_subscriptions` — id, user_id, series_id, UNIQUE(user_id, series_id)
- `training_responses` — id, training_id, user_id, answer, image_url, status, ai_score, ai_comment, admin_score, admin_comment, created_at, updated_at

### База знаний
- `knowledge_base` — title, content, keywords, embedding, type, folder
