# Папка app/routes/ — контроллеры (Flask Blueprints)

## Файлы

### `trainings.py` (blueprint: trainings)
Система тренировок — серии, тренировки, подписки, ответы с ИИ-проверкой.

**Каталог (для всех авторизованных):**
- `/trainings/catalog` — список серий с флагом подписки пользователя
- `/trainings/subscribe/<series_id>` (POST) — подписка на серию
- `/trainings/unsubscribe/<series_id>` (POST) — отписка от серии

**Мои тренировки:**
- `/my/trainings` — список опубликованных тренировок из подписанных серий
- `/my/trainings/<training_id>` — просмотр тренировки
- `/my/trainings/<training_id>/submit` (POST) — отправка ответа:
  - Приём JSON-массивов `task-answers` (текстовые ответы по заданиям) и `task-images` (URL изображений по заданиям) из динамических полей
  - Формирование единого текстового ответа из всех ответов по заданиям
  - Сохранение текстового ответа и JSON-строки со списком URL изображений в БД
  - Автоматическая ИИ-проверка (оценка X/10, комментарий) с передачей `log_context`
  - Извлечение текста из HTML тренировки для контекста ИИ
  - Формирование мультимодального запроса (текст + все прикреплённые изображения) при наличии изображений
- `/my/trainings/<training_id>/upload-image` (POST) — загрузка изображения в ответ (Supabase Storage)

**Мои проверки:**
- `/my/checks` — список ответов пользователя с статусами и оценками
- `/my/checks/<response_id>/request-admin` (POST) — запрос проверки админом

**Админка — серии:**
- `/admin/trainings` — список серий (с количеством тренировок и подписчиков)
- `/admin/trainings/series/add` (GET/POST) — создание серии
- `/admin/trainings/series/<series_id>/edit` (GET/POST) — редактирование серии
- `/admin/trainings/series/<series_id>/delete` (POST) — удаление серии
- `/admin/trainings/series/<series_id>` — просмотр серии со списком тренировок

**Админка — тренировки:**
- `/admin/trainings/series/<series_id>/training/add` (GET/POST) — создание тренировки
- `/admin/trainings/series/<series_id>/training/<training_id>/edit` (GET/POST) — редактирование тренировки
- `/admin/trainings/series/<series_id>/training/<training_id>/delete` (POST) — удаление тренировки

**Админка — проверки:**
- `/admin/trainings/checks` — список ответов на проверку (фильтр по статусу)
- `/admin/trainings/checks/<response_id>/submit` (POST) — отправка проверки админом (оценка, комментарий)

**ИИ-генерация:**
- `/admin/trainings/generate` (POST, JSON) — генерация HTML-кода тренировки через Venice.ai
  - Системный промпт с требованиями к LaTeX, 6 типам интерактивных заданий (mcq, fill, numeric, match, order, categorize), JSXGraph
  - ИИ генерирует только условия задач (`.task-card`), без полей ответа
  - Передаётся `log_context` для логирования запроса
  - Возвращает JSON `{html: "..."}`

### `auth.py` (blueprint: auth)
Авторизация, регистрация, поиск пользователей и система заявок.
- `/login`, `/register`, `/logout`
- `/search-user` — страница поиска пользователя по нику
- `/api/search-user/<username>` — API поиска (JSON)
- `/send-request` (POST) — отправка заявки на связь (AJAX/JSON)
- `/my/requests/<id>/accept` (POST) — принятие заявки
- `/my/requests/<id>/reject` (POST) — отклонение заявки

### `chat.py` (blueprint: chat)
Чат-генератор подборок — агентский чат с памятью, vision, function calling и Agentic RAG.
- `/chat`, `/chat/new`, `/chat/<id>`
- `/chat/<id>/send` — AJAX: вызов ИИ, `build_system_prompt`, `build_rag_context` (только правила), `process_chat_with_tools` (обработка tool calls)
- `/chat/<id>/upload` — загрузка изображения в Supabase Storage
- `/chat/<id>/collection`, `/title`, `/save-collection`, `/delete`, `/prompt`, `/print`
- `/chat/<id>/settings` (POST) — сохранение настроек чата (JSON)
- **Инструменты ИИ (Tools):**
  - `update_collection` — сохранение HTML-кода подборки
  - `generate_image` — генерация изображения через Venice API
  - `search_examples` — динамический поиск примеров в базе знаний (Agentic RAG)

### `students.py` (blueprint: students)
CRM учеников (только для подтверждённых связей).
- `/my/students` — список учеников + входящие заявки
- `/my/students/<id>` — карточка ученика
- `/my/students/<id>/edit` — редактирование
- `/my/students/<id>/remove-connection` (POST) — разрыв связи
- `/my/students/<id>/notes/add`, `/notes/<id>/delete` — заметки
- `/my/students/<id>/progress/add`, `/progress/<id>/delete` — прогресс
- `/my/lessons/add`, `/my/lessons/<id>` — занятия
- `/my/transactions/add`, `/my/transactions/<id>/edit` — транзакции

### `student_mode.py` (blueprint: student)
Интерфейс ученика.
- `/my/teachers` — список учителей + входящие заявки
- `/my/teachers/<id>` — карточка учителя
- `/my/teachers/<id>/notes/add`, `/notes/<id>/delete`, `/notes/<id>/edit`
- `/my/teachers/<id>/remove-connection` (POST) — разрыв связи
- `/my/student/assigned` — все назначения (материалы, подборки, тесты)
- `/my/student/assigned/variant/<id>` — просмотр подборки
- `/my/student/assigned/quiz/<id>` — прохождение теста
- `/my/student/groups` — группы ученика
- `/my/student/groups/<id>` — карточка группы

### `groups.py` (blueprint: groups)
- `/my/groups` — список групп
- `/my/groups/add`, `/my/groups/<id>/edit` — создание/редактирование
- `/my/groups/<id>` — карточка группы
- `/my/groups/<id>/students/add` — добавление ученика
- `/my/groups/<id>/students/<id>/remove` — удаление из группы
- `/my/groups/<id>/lessons/add` — добавление занятия
- `/my/groups/<id>/notes/add`, `/progress/add` — заметки

### `whiteboard.py` (blueprint: whiteboard)
Онлайн-доски для совместного рисования. **Доступ закрыт декоратором `@tester_required`** (только admin и tester).

- `/whiteboards` — список доступных досок (с фильтром "только мои")
- `/whiteboards/create` — создание новой доски
- `/whiteboards/<id>` — просмотр и рисование на доске
- `/whiteboards/<id>/settings` — настройки доски и управление правами доступа (ученики и группы)
- `/api/whiteboards/<id>/strokes` (GET, POST) — получение и добавление штрихов
- `/api/whiteboards/<id>/strokes/<stroke_id>` (DELETE) — удаление штриха (ластик)
- `/api/whiteboards/<id>/clear` (POST) — полная очистка доски
- `/api/whiteboards/<id>/permissions/user` и `/permissions/group` (POST, DELETE) — управление правами

**Особенности реализации:**
- Polling-синхронизация каждые 200 мс.
- Использование Pointer Events (мышь, стилус, тач).

### `admin.py`, `constructor.py`, `quiz.py`, `catalog.py`, `collections.py`, `main.py`
Стандартные маршруты. `main.py` содержит редирект `/generate` → `/chat/new`.
**`admin.py` включает:**
- Управление промптами, базой знаний, банком задач, каталогом
- `/admin/ai-logs` — список логов ИИ-запросов (с фильтрами по endpoint, модели, статусу)
- `/admin/ai-logs/<id>` — детальный просмотр лога
- `/admin/ai-logs/clear` (POST) — очистка всех логов
- `/admin/parse` (POST) — разбор текста на задачи через ИИ (с передачей `log_context`)

## Общие паттерны
1. `@login_required` на всех маршрутах кроме auth
2. `@admin_required` на админ-маршрутах (включая `/admin/trainings/*`)
3. `@tester_required` на скрытых разделах
4. AJAX-эндпоинты возвращают JSON, остальные рендерят шаблоны
5. Принятие/отклонение заявок редиректит на `request.referrer`
6. Все строки, сохраняемые в БД, очищаются от NUL-байтов (`\x00`)
7. Время публикации тренировок хранится в UTC, конвертируется при отображении
8. Изображения в ответах на тренировки сохраняются как JSON-строка с массивом URL
9. В шаблонах для парсинга JSON используется кастомный Jinja2-фильтр `fromjson`
10. Все вызовы Venice API логируются через параметр `log_context` (endpoint, user_id)
