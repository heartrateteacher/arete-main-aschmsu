# Папка templates/ — HTML-шаблоны Jinja2

Все шаблоны используют Jinja2-синтаксис. Базовый шаблон (если есть) определяет общую структуру: навбар, сайдбар, блоки content/scripts.

## Группы шаблонов

### Аутентификация
- `login.html` — форма входа
- `register.html` — форма регистрации

### Главные
- `dashboard.html` — дашборд (сводка после входа)
- `index.html` — ИИ-генерация (форма запроса + выбор промпта + контекст ученика)

### CRM: ученики
- `my_students.html` — список
- `add_student.html` — форма добавления
- `edit_student.html` — форма редактирования
- `student_card.html` — карточка (вкладки: занятия, баланс, контекст, прогресс, назначения)
- `add_lesson.html`, `edit_lesson.html` — занятия
- `add_transaction.html`, `edit_transaction.html` — финансы
- `find_student.html` — поиск по email

### CRM: группы
- `my_groups.html` — список
- `add_group.html` — создание
- `edit_group.html` — редактирование
- `group_card.html` — карточка группы (вкладки)
- `add_group_lesson.html` — занятие группы
- `view_group_lesson.html` — просмотр с посещаемостью
- `group_assignments.html` — назначения группы

### Конструктор вариантов
- `constructor.html` — конструктор (блоки ключевых слов)
- `constructor_preview.html` — предпросмотр севших задач
- `my_variants.html` — список вариантов
- `view_variant.html` — просмотр/редактирование варианта

### Конструктор тестов
- `quiz_constructor.html` — конструктор тестов
- `quiz_preview.html` — предпросмотр + проверка
- `my_quizzes.html` — список
- `view_quiz.html` — просмотр
- `edit_quiz_question.html` — форма вопроса

### Шаблоны
- `my_templates.html` — шаблоны (вкладки: варианты + тесты)
- `edit_my_template.html` — редактирование шаблона

### Каталог
- `catalog.html` — каталог промптов и шаблонов
- `favorites.html` — личные промпты
- `edit_favorite.html` — редактирование
- `my_favorites_tasks.html` — избранные задачи

### Назначения (режим ученика)
- `student_assigned.html` — все назначения
- `student_view_variant.html` — просмотр подборки (с учётом видимости полей)
- `student_take_quiz.html` — прохождение теста + результат
- `assigned_quiz_results.html` — результаты (для учителя)
- `assigned_quiz_result_detail.html` — детальный результат
- `student_groups.html` — группы ученика
- `student_group_card.html` — карточка группы
- `teacher_card.html` — карточка учителя (для ученика)
- `my_teachers.html` — список учителей
- `view_teacher_assignment.html` — просмотр материала от учителя

### Админка
- `admin_dashboard.html` — главная админки
- `admin_users.html` — пользователи
- `admin_prompts.html` — промпты
- `edit_prompt.html` — форма промпта
- `admin_knowledge.html` — база знаний
- `edit_knowledge.html` — статья
- `admin_catalog.html` — каталог промптов
- `edit_catalog.html` — форма
- `admin_catalog_templates.html` — каталог шаблонов
- `edit_catalog_template.html` — форма
- `admin_tasks.html` — банк задач
- `edit_task.html` — форма задачи
- `admin_parse.html` — парсер
- `parse_preview.html` — предпросмотр распарсенных задач
- `admin_quiz_questions.html` — банк вопросов

## Переменные из контекстных процессоров

Доступны во всех шаблонах:
- `tooltips` — словарь подсказок
- `current_mode` — 'teacher' или 'student'
- `current_user` — объект User (Flask-Login)
