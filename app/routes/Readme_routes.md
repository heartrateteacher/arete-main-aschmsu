# Папка app/routes/ — контроллеры (Flask Blueprints)

## Файлы

### `chat.py` (blueprint: chat) — ГЛАВНЫЙ ФУНКЦИОНАЛ
Чат-генератор подборок — агентский чат с памятью, vision и function calling.
- `/chat`, `/chat/new`, `/chat/<id>`
- `/chat/<id>/send` — AJAX: вызов ИИ, `build_system_prompt` собирает контекст (промпт + правила + примеры RAG + ученик), ИИ возвращает **HTML-подборку**
- `/chat/<id>/upload` — загрузка изображения в Supabase
- `/chat/<id>/collection`, `/title`, `/save-collection`, `/delete`, `/prompt`

### `admin.py` (blueprint: admin, prefix: /admin)
Админ-панель. Требует роль admin (`@admin_required`).
- База знаний: CRUD + фильтрация по тегам и типам (`rules` / `example`)
- Промпты, каталог, банк задач, парсер, загрузка изображений

### `constructor.py`, `quiz.py`, `catalog.py`
Конструкторы вариантов/тестов и каталог промптов.
- Доступны для ролей `admin` и `tester` (`@tester_required`)

### `auth.py`, `students.py`, `groups.py`, `student_mode.py`, `collections.py`, `main.py`
CRM и стандартные маршруты. `main.py` содержит редирект `/generate` → `/chat/new`.

## Общие паттерны
1. `@login_required` на всех маршрутах кроме auth
2. `@admin_required` на админ-маршрутах
3. `@tester_required` на скрытых разделах (конструкторы, каталог, банк задач)
4. `current_user.id` — идентификатор учителя
5. AJAX-эндпоинты возвращают JSON, остальные рендерят шаблоны
