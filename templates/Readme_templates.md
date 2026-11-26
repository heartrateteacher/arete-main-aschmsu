# Папка templates/ — HTML-шаблоны Jinja2

Все шаблоны используют Jinja2-синтаксис. Базовый шаблон `base.html` определяет общую структуру: навбар, сайдбар, блоки content/scripts. Подключает MathJax, JSXGraph, marked.js, `scripts.js`.

## Базовые шаблоны
- `base.html` — общий каркас (десктопное и мобильное меню, модальные окна)
  - Меню различается для режимов `teacher` и `student`
  - Контекстный процессор `pending_requests_count` — счётчик заявок

## Система связей
- `search_user.html` — поиск пользователя по нику (`@username`), AJAX-поиск через `/api/search-user/`, отправка заявки через AJAX
- Заявки отображаются прямо на страницах `my_students.html` и `my_teachers.html` (зелёные блоки с кнопками «Принять» / «Отклонить»)

## Группы шаблонов

### Чат-генератор подборок
- `chat_list.html` — список чатов пользователя
- `chat_view.html` — страница чата с двумя вкладками: «Чат» (история) и «Подборка» (HTML-редактор с превью)
  - Загрузка изображений через Supabase Storage
  - Поддержка drag&drop и Ctrl+V для изображений
  - **Окно настроек чата** (`#settingsModal`): вызывается кнопкой «⚙️ Настройки чата»
    - Выбор режима генерации (промпта) — выпадающий список
    - Выбор адресата (ученик/группа/без адресата) — для подстановки контекста в промпт
    - Параметры генерации: temperature, top_p, top_k, frequency_penalty, presence_penalty, max_tokens
    - Переключатель reasoning (включить/выключить рассуждения ИИ)
    - Выбор модели ИИ — **только для роли `admin`** (выпадающий список моделей Venice.ai)
    - Бейдж адресата отображается в шапке чата
  - Сохранение настроек через `POST /chat/<id>/settings`

### CRM: ученики и группы
- `my_students.html` — список учеников + блок заявок + кнопка «Удалить связь»
- `edit_student.html` — редактирование карточки ученика
- `student_card.html` — карточка ученика (вкладки: занятия, баланс, прогресс, контекст, отправленное)
- `my_groups.html` — список групп
- `add_group.html` — создание группы
- `edit_group.html` — редактирование группы
- `group_card.html` — карточка группы (вкладки: ученики, занятия, прогресс, контекст, отправленное)
  - Добавление учеников через модальное окно поиска по нику
  - CSS-класс `.group-tab-content` для правильного переключения вкладок

### Режим ученика
- `my_teachers.html` — список учителей + блок заявок + кнопка «Удалить связь»
- `teacher_card.html` — карточка учителя (вкладки: заметки, присланное)
- `student_assigned.html` — все назначения (вкладки: материалы, подборки, тесты)
- `student_view_variant.html` — просмотр подборки
- `student_take_quiz.html` — прохождение теста
- `student_groups.html` — группы ученика
- `student_group_card.html` — карточка группы для ученика

### Конструкторы (доступ: admin, tester)
- `constructor.html`, `constructor_preview.html`, `my_variants.html`, `view_variant.html`
- `quiz_constructor.html`, `quiz_preview.html`, `my_quizzes.html`, `view_quiz.html`, `edit_quiz_question.html`

### Каталог (доступ: admin, tester)
- `catalog.html`, `favorites.html`, `edit_favorite.html`, `my_favorites_tasks.html`

### Назначения (режим ученика)
- `assigned_quiz_results.html`, `assigned_quiz_result_detail.html`

### Админка (доступ: admin)
- `admin_dashboard.html`, `admin_users.html`
- `admin_prompts.html`, `edit_prompt.html`
- `admin_knowledge.html`, `edit_knowledge.html`
- `admin_catalog.html`, `edit_catalog.html`
- `admin_tasks.html`, `edit_task.html`, `admin_parse.html`, `parse_preview.html`

### Печать и экспорт
- `print_collection.html` — шаблон страницы печати (PDF)

## Стандарты UI в шаблонах
1. **Редактор-поле**: вкладки «Редактор» (textarea) и «Просмотр» (превью). Использует `openEditorTab(event, 'name', 'tab')`.
2. **Теги-плашки**: контейнер `tagsContainer`, поле ввода `tagInput`, блок `tagSuggestions` с автокомплитом.
3. **HTML-поле (подборка)**: редактор для HTML-кода, превью рендерится через `renderEditorPreviewHTML`.
4. **Даты**: использование `strftime()` вместо среза строк (`[:10]`), т.к. PostgreSQL возвращает `datetime` объекты.
5. **Настройки чата**: модальное окно с слайдерами (`input[type="range"]`), выпадающими списками и чекбоксом reasoning. CSS-классы: `.settings-section`, `.settings-slider-row`, `.settings-slider-label`, `.settings-slider-value`, `.settings-input-row`, `.settings-checkbox-row`.
6. **Бейдж адресата**: `.recipient-badge` — отображает выбранного ученика или группу в шапке чата.

## Переменные из контекстных процессоров
- `tooltips`, `current_mode` ('teacher'/'student'), `current_user` (объект User), `pending_requests_count` (int)
