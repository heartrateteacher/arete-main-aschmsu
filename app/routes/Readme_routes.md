# Папка app/routes/ — контроллеры (Flask Blueprints)

## Файлы

### `auth.py` (blueprint: auth)
Авторизация, регистрация, поиск пользователей и система заявок.
- `/login`, `/register`, `/logout`
- `/search-user` — страница поиска пользователя по нику
- `/api/search-user/<username>` — API поиска (JSON)
- `/send-request` (POST) — отправка заявки на связь (AJAX/JSON)
- `/my/requests/<id>/accept` (POST) — принятие заявки (редирект на `request.referrer`)
- `/my/requests/<id>/reject` (POST) — отклонение заявки

### `chat.py` (blueprint: chat) — ГЛАВНЫЙ ФУНКЦИОНАЛ
Чат-генератор подборок — агентский чат с памятью, vision, function calling и настраиваемыми параметрами генерации.
- `/chat`, `/chat/new`, `/chat/<id>`
- `/chat/<id>/send` — AJAX: вызов ИИ, `build_system_prompt`, ИИ возвращает HTML-подборку
  - Чтение настроек из БД: `temperature`, `top_p`, `top_k`, `max_tokens`, `enable_reasoning`, `frequency_penalty`, `presence_penalty`, `model`
  - Модель: только админ может задавать (проверка `current_user.role == 'admin'`), по умолчанию `openai-gpt-6-luna`
  - Контекст адресата: если выбран ученик — подставляются имя, класс, школа, цели, предмет и заметки; если группа — название, предмет, описание, заметки и прогресс-заметки
- `/chat/<id>/upload` — загрузка изображения в Supabase Storage
- `/chat/<id>/collection`, `/title`, `/save-collection`, `/delete`, `/prompt`, `/print`
- **`/chat/<id>/settings` (POST)** — сохранение настроек чата (JSON)
  - Принимает: `prompt_id`, `student_profile_id`, `group_id`, `temperature`, `top_p`, `top_k`, `max_tokens`, `enable_reasoning`, `model` (админ), `frequency_penalty`, `presence_penalty`
  - Поле `model` игнорируется для не-админов
  - Вызывает `update_chat_settings()` из `app/models/chat.py`

**Инструменты (function calling):**
- `update_collection(content)` — обновить подборку
- `generate_image(prompt)` — сгенерировать изображение через Venice.ai

**Постпроцессинг JSXGraph:**
- `fix_jsxgraph_boundingbox()` — обрезает boundingbox до минимальных размеров +1.5 единицы
- `fix_jsxgraph_in_html()` — применяет исправление ко всем `data-jsxgraph` атрибутам

**Обработка ответов ИИ:**
- `filter_reasoning_from_content()` — удаляет блоки reasoning (ENCRYPTED_REASONING, "reasoning:", фразы Venice.ai типа "I want to...", "I'm considering...", "I need..." и др.)
- Очистка NUL-байтов (`\x00`) перед сохранением в БД
- Fallback на `reasoning_content` если `content` пустой
- Обработка `finish_reason == "length"` — понятное сообщение про max_tokens

### `students.py` (blueprint: students)
CRM учеников (только для подтверждённых связей).
- `/my/students` — список учеников + входящие заявки (`student_to_teacher`)
- `/my/students/<id>` — карточка ученика
- `/my/students/<id>/edit` — редактирование (приводит пустые строки к `None` для `INTEGER`)
- `/my/students/<id>/remove-connection` (POST) — разрыв связи
- `/my/students/<id>/notes/add`, `/notes/<id>/delete` — заметки
- `/my/students/<id>/progress/add`, `/progress/<id>/delete` — прогресс
- `/my/lessons/add`, `/my/lessons/<id>` — занятия
- `/my/transactions/add`, `/my/transactions/<id>/edit` — транзакции
- Удаление назначений: `/my/students/<id>/assigned-variant/<aid>/delete` и т.д.

### `student_mode.py` (blueprint: student)
Интерфейс ученика.
- `/my/teachers` — список учителей + входящие заявки (`teacher_to_student`)
- `/my/teachers/<id>` — карточка учителя
- `/my/teachers/<id>/notes/add`, `/notes/<id>/delete`, `/notes/<id>/edit`
- `/my/teachers/<id>/remove-connection` (POST) — разрыв связи
- `/my/student/assigned` — все назначения (материалы, подборки, тесты)
- `/my/student/assigned/variant/<id>` — просмотр подборки
- `/my/student/assigned/quiz/<id>` — прохождение теста
- `/my/student/groups` — группы ученика
- `/my/student/groups/<id>` — карточка группы (с заметками и назначениями)

### `groups.py` (blueprint: groups)
- `/my/groups` — список групп
- `/my/groups/add`, `/my/groups/<id>/edit` — создание/редактирование
- `/my/groups/<id>` — карточка группы (вкладки: ученики, занятия, прогресс, контекст, отправленное)
- `/my/groups/<id>/students/add` — добавление ученика (по `user_id` через поиск по нику, с автоматическим нахождением `student_profile_id`)
- `/my/groups/<id>/students/<id>/remove` — удаление из группы
- `/my/groups/<id>/lessons/add` — добавление занятия
- `/my/groups/<id>/notes/add`, `/progress/add` — заметки
- Удаление назначений для групп

### `admin.py`, `constructor.py`, `quiz.py`, `catalog.py`, `collections.py`, `main.py`
Стандартные маршруты. `main.py` содержит редирект `/generate` → `/chat/new`.

## Общие паттерны
1. `@login_required` на всех маршрутах кроме auth
2. `@admin_required` на админ-маршрутах
3. `@tester_required` на скрытых разделах
4. `current_user.id` — идентификатор пользователя
5. AJAX-эндпоинты возвращают JSON, остальные рендерят шаблоны
6. Принятие/отклонение заявок редиректит на `request.referrer`
7. Все строки, сохраняемые в БД, очищаются от NUL-байтов (`\x00`)
