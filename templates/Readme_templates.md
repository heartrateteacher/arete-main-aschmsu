# Папка templates/ — HTML-шаблоны Jinja2

Все шаблоны используют Jinja2-синтаксис. Базовый шаблон `base.html` определяет общую структуру: навбар (с кнопкой "Генератор"), сайдбар с аккордеон-меню "Кабинет" (включает секцию "Генератор" с кнопкой "Мои чаты"), блоки content/scripts. Подключает MathJax, JSXGraph, marked.js, `scripts.js`.

## Группы шаблонов

### Чат-генератор подборок
- `chat_list.html` — список чатов пользователя
- `chat_view.html` — страница чата с двумя вкладками: «Чат» (история) и «Подборка» (HTML-редактор с превью)
  - Загрузка изображений через Supabase Storage
  - Поддержка drag&drop и Ctrl+V для изображений
  - Подробное логирование в консоли браузера (`[SEND]`, `[UPLOAD]`)

### CRM: ученики и группы
- `my_students.html`, `add_student.html`, `edit_student.html`, `student_card.html`
- `add_lesson.html`, `edit_lesson.html`, `add_transaction.html`, `edit_transaction.html`
- `my_groups.html`, `add_group.html`, `edit_group.html`, `group_card.html`, `add_group_lesson.html`

### Конструкторы (доступ: admin, tester)
- `constructor.html`, `constructor_preview.html`, `my_variants.html`, `view_variant.html`
- `quiz_constructor.html`, `quiz_preview.html`, `my_quizzes.html`, `view_quiz.html`, `edit_quiz_question.html`

### Каталог (доступ: admin, tester)
- `catalog.html`, `favorites.html`, `edit_favorite.html`, `my_favorites_tasks.html`

### Назначения (режим ученика)
- `student_assigned.html`, `student_view_variant.html`, `student_take_quiz.html`
- `assigned_quiz_results.html`, `assigned_quiz_result_detail.html`
- `student_groups.html`, `student_group_card.html`, `teacher_card.html`, `my_teachers.html`

### Админка (доступ: admin)
- `admin_dashboard.html`, `admin_users.html`
- `admin_prompts.html`, `edit_prompt.html`
- `admin_knowledge.html` — список статей/примеров с фильтрацией по тегам и типам
- `edit_knowledge.html` — редактор статьи/примера с тегами-плашками и автокомплитом
- `admin_catalog.html`, `edit_catalog.html`
- `admin_tasks.html`, `edit_task.html`, `admin_parse.html`, `parse_preview.html`

## Стандарты UI в шаблонах
1. **Редактор-поле**: вкладки «Редактор» (textarea) и «Просмотр» (превью). Использует `openEditorTab(event, 'name', 'tab')`.
2. **Теги-плашки**: контейнер `tagsContainer`, поле ввода `tagInput`, блок `tagSuggestions` с автокомплитом.
3. **HTML-поле (подборка)**: редактор для HTML-кода, превью рендерится через `renderEditorPreviewHTML`.

## Переменные из контекстных процессоров
- `tooltips`, `current_mode` ('teacher'/'student'), `current_user` (объект User)
