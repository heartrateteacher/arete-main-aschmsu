# Папка templates/ — HTML-шаблоны Jinja2

Все шаблоны используют Jinja2-синтаксис. Базовый шаблон `base.html` определяет общую структуру: навбар, сайдбар, блоки content/scripts. Подключает MathJax, JSXGraph, marked.js, `scripts.js`.

## Базовые шаблоны
- `base.html` — общий каркас (десктопное и мобильное меню, модальные окна)
  - Меню различается для режимов `teacher` и `student`
  - В шапке: кнопка «Каталог тренировок» (в режиме ученика)
  - В меню ученика: секция «Тренировки» (Каталог тренировок, Мои тренировки, Мои проверки)
  - В админ-панели: кнопка «Тренировки» (управление сериями, тренировками и проверками)
  - Контекстный процессор `pending_requests_count` — счётчик заявок

## Система связей
- `search_user.html` — поиск пользователя по нику (`@username`), AJAX-поиск через `/api/search-user/`, отправка заявки через AJAX
- Заявки отображаются прямо на страницах `my_students.html` и `my_teachers.html` (зелёные блоки с кнопками «Принять» / «Отклонить»)

## Группы шаблонов

### Тренировки
- `trainings_catalog.html` — каталог серий тренировок с возможностью подписки/отписки
- `my_trainings.html` — список опубликованных тренировок из подписанных серий
  - Отображает время публикации в формате `HH:MM`
  - Статусы: «Новое», «Ответ отправлен», «Проверено», «На проверке»
- `training_view.html` — страница прохождения тренировки:
  - Рендеринг HTML-контента с MathJax (LaTeX) и JSXGraph (чертежи/графики)
  - Интерактивные задания MCQ с мультивыбором (клик по вариантам, кнопка «Проверить»)
  - Форма ответа с редактором Markdown+LaTeX (вкладки «Редактор» и «Просмотр»)
  - Загрузка изображений (через файловый ввод)
  - Отображение результата ИИ-проверки (оценка X/10, комментарий)
  - Кнопка «Отправить на проверку админу» (если не согласен с ИИ)
  - Отображение результата проверки админом
- `my_checks.html` — список проверок пользователя с статусами и оценками
- `admin_trainings.html` — список серий тренировок в админке
- `admin_training_series_edit.html` — создание/редактирование серии
- `admin_training_series_view.html` — просмотр серии со списком тренировок
- `admin_training_edit.html` — создание/редактирование тренировки:
  - HTML-редактор с вкладками «Редактор» и «Просмотр»
  - Кнопка «Опубликовать» (модальное окно с выбором даты/времени, конвертация в UTC)
  - Кнопка «Сгенерировать с ИИ» (модальное окно с вводом запроса)
  - Вставка изображений через галерею
- `admin_training_checks.html` — список ответов на проверку админом
  - Фильтр по статусу (`admin_requested`, `ai_checked`, `all`)
  - Форма для ввода оценки и комментария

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
- `admin_dashboard.html` — главная страница админки (кнопка «Тренировки»)
- `admin_users.html`
- `admin_prompts.html`, `edit_prompt.html`
- `admin_knowledge.html`, `edit_knowledge.html`
- `admin_catalog.html`, `edit_catalog.html`
- `admin_tasks.html`, `edit_task.html`, `admin_parse.html`, `parse_preview.html`
- `admin_trainings.html`, `admin_training_series_edit.html`, `admin_training_series_view.html`
- `admin_training_edit.html`, `admin_training_checks.html`

### Печать и экспорт
- `print_collection.html` — шаблон страницы печати (PDF)

## Стандарты UI в шаблонах
1. **Редактор-поле**: вкладки «Редактор» (textarea) и «Просмотр» (превью). Использует `openEditorTab(event, 'name', 'tab')`.
2. **HTML-поле (подборки и тренировки)**: редактор для HTML-кода, превью рендерится через `renderEditorPreviewHTML`.
3. **Теги-плашки**: контейнер `tagsContainer`, поле ввода `tagInput`, блок `tagSuggestions` с автокомплитом.
4. **Даты**: использование `strftime()` вместо среза строк (`[:10]`), т.к. PostgreSQL возвращает `datetime` объекты.
5. **Настройки чата**: модальное окно с слайдерами, выпадающими списками и чекбоксом reasoning.
6. **Бейдж адресата**: `.recipient-badge` — отображает выбранного ученика или группу в шапке чата.
7. **Интерактивные задания MCQ**: `.interactive-task`, `.mcq-options`, `.mcq-result` — клик по вариантам, кнопка «Проверить».
8. **JSXGraph в тренировках**: `data-jsxgraph` атрибут с JSON-конфигом, рендерится через `initAllJSXGraphs()`.
9. **Время публикации тренировок**: конвертация локального времени в UTC перед отправкой на сервер, обратная конвертация при отображении.

## Переменные из контекстных процессоров
- `tooltips`, `current_mode` ('teacher'/'student'), `current_user` (объект User), `pending_requests_count` (int)
