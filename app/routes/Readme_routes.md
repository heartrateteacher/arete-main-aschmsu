# Папка app/routes/ — контроллеры (Flask Blueprints)

## Файлы

### `chat.py` (blueprint: chat) — ГЛАВНЫЙ ФУНКЦИОНАЛ
Чат-генератор подборок — агентский чат с памятью, vision и function calling.
- `/chat`, `/chat/new`, `/chat/<id>`
- `/chat/<id>/send` — AJAX: вызов ИИ, `build_system_prompt` собирает контекст (промпт + правила + примеры RAG + ученик + инструкция по визуальным элементам), ИИ возвращает **HTML-подборку**
- `/chat/<id>/upload` — загрузка изображения в Supabase Storage
- `/chat/<id>/collection`, `/title`, `/save-collection`, `/delete`, `/prompt`

**Инструменты (function calling):**
- `update_collection(content)` — обновить подборку
- `generate_image(prompt)` — сгенерировать изображение через Venice.ai

**Постпроцессинг JSXGraph:**
- `fix_jsxgraph_boundingbox()` — обрезает boundingbox до минимальных размеров +1.5 единицы
- `fix_jsxgraph_in_html()` — применяет исправление ко всем `data-jsxgraph` атрибутам в HTML

**Мульти-тур чат:**
- `process_chat_with_tools()` — поддерживает последовательные вызовы `generate_image` → `update_collection`, не прерывается после `update_collection`

**Системный промпт (`build_system_prompt`):**
1. Базовый промпт специализации
2. Текущая подборка
3. Контекст ученика
4. Найденные статьи (RAG)
5. Найденные примеры (RAG)
6. Инструкция по анализу прикреплённых изображений
7. Инструкция по визуальным элементам (JSXGraph / SVG / generate_image)
8. Формат подборки (HTML с CSS-классами)
9. Правила работы

### `admin.py` (blueprint: admin, prefix: /admin)
Админ-панель. Требует роль admin (`@admin_required`).
- База знаний: CRUD + фильтрация по тегам и типам (`rules` / `example`)
- Промпты, каталог, банк задач, парсер, загрузка изображений
- `/admin/upload-image`, `/admin/images`, `/admin/delete-image` — работа с изображениями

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
6. Подробное логирование в чате (`[CHAT DEBUG]`, `[MSG DEBUG]`)
