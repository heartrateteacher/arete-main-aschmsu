# Папка app/routes/ — контроллеры (Flask Blueprints)

Каждый файл — один blueprint с маршрутами. Роуты вызывают функции из `app/models/`, рендерят шаблоны из `templates/`.

## Файлы

### `main.py` (blueprint: main)
Главные страницы и ИИ-генерация.
- `/` — дашборд (сводка: последние коллекции, варианты, тесты, счётчики)
- `/generate` — ИИ-генерация задач с контекстом из базы знаний и заметок об ученике/группе
- `/switch_mode/<mode>` — переключение teacher/student
- `/assign-collection`, `/assign-variant`, `/assign-quiz` — модальные назначения (AJAX)
- `/api/students`, `/my/assign-modal-data` — API для фронтенда

**Ключевая логика:** `/generate` собирает system_prompt из промпта + контекста базы знаний (векторный поиск) + заметок об ученике, затем вызывает `ask_ai_chat()`.

### `auth.py` (blueprint: auth)
- `/login` — вход
- `/register` — регистрация (роль teacher по умолчанию)
- `/logout` — выход

### `admin.py` (blueprint: admin, prefix: /admin)
Админ-панель. Требует роль admin (`@admin_required`).
- Пользователи: список, удаление, смена роли
- Промпты: CRUD (generation + parsing)
- База знаний: CRUD + векторизация
- Каталог промптов: CRUD
- Банк задач: CRUD + парсер текста через ИИ (`/parse` — AI разбивает текст на задачи, возвращает JSON)
- Каталог шаблонов: CRUD
- Загрузка изображений: `/upload-image`, `/images`, `/delete-image/<filename>`

### `students.py` (blueprint: students)
CRM для учеников.
- `/my/students` — список
- `/my/students/add` — добавление
- `/my/students/<id>` — карточка (вкладки: занятия, баланс, контекст, прогресс, назначения)
- `/my/students/<id>/edit` — редактирование
- `/my/students/find` — поиск по email (для связи с существующим аккаунтом)
- `/my/lessons/add`, `/my/lessons/<id>` — занятия
- `/my/transactions/add`, `/my/transactions/<id>/edit` — финансы
- Заметки: контекстные, прогресс, API для получения содержимого
- Назначения: просмотр результатов тестов

### `groups.py` (blueprint: groups)
Управление группами.
- `/my/groups` — список
- `/my/groups/add` — создание
- `/my/groups/<id>` — карточка (вкладки: инфо, ученики, занятия, контекст, прогресс, назначения)
- Ученики в группе: добавление, удаление, ставка
- Занятия группы: создание, просмотр с посещаемостью
- Назначения: удаление, результаты тестов

### `student_mode.py` (blueprint: student)
Интерфейс ученика.
- `/my/teachers` — список учителей + поиск по email
- `/my/teachers/<id>` — карточка учителя (назначения, заметки ученика об учителе)
- `/my/student/assigned` — все назначения (материалы, подборки, тесты)
- `/my/student/groups` — группы ученика
- Прохождение тестов: `/my/student/assigned/quiz/<id>` + `/submit` — приём ответов, подсчёт, сохранение результата
- Групповые назначения: аналогично

### `constructor.py` (blueprint: constructor)
Конструктор экзаменационных вариантов.
- `/constructor` — главная (шаблоны)
- `/constructor/generate` — AJAX: генерация из блоков (ключевые слова → поиск задач)
- `/constructor/preview` — предпросмотр с избранным
- `/constructor/save` — сохранение варианта
- `/constructor/remove-task`, `/constructor/replace-task` — AJAX-управление превью
- `/my/variants` — список сохранённых вариантов
- `/my/variants/<id>` — просмотр/редактирование
- `/my/templates` — шаблоны (варианты + тесты)

### `quiz.py` (blueprint: quiz)
Конструктор тестов.
- `/quiz-constructor` — главная
- `/quiz-constructor/generate` — AJAX: генерация из блоков
- `/quiz-constructor/preview` — предпросмотр
- `/quiz-constructor/check` — проверка ответов
- `/quiz-constructor/save` — сохранение
- `/my/quizzes` — список
- `/my/quizzes/<id>` — просмотр
- `/admin/quiz-questions` — банк вопросов (CRUD, постраничный список)
- Избранные вопросы: toggle, batch-status
- Шаблоны тестов: сохранение, использование, удаление

### `collections.py` (blueprint: coll)
Сохранённые ИИ-генерации.
- `/my/collections` — список
- `/my/collections/save` — AJAX-сохранение
- `/my/collections/<id>` — просмотр/редактирование
- `/my/collections/delete/<id>` — удаление

### `catalog.py` (blueprint: catalog)
Каталог промптов и шаблонов.
- `/catalog` — главная (рандомные промпты + теги + шаблоны)
- `/catalog/generate/<id>` — перейти к генерации с промптом
- `/catalog/favorite/<id>` — добавить в избранное
- `/my/favorites` — личные промпты (CRUD)
- `/my/favorites-tasks` — избранные задачи
- `/favorites/toggle/<task_id>` — AJAX toggle
- Каталог шаблонов: использование, сохранение в личные
- API: ключевые слова для автокомплита

## Общие паттерны

1. `@login_required` на всех маршрутах кроме auth
2. `@admin_required` на админ-маршрутах
3. `current_user.id` — идентификатор учителя (везде)
4. Сырые SQL-запросы в некоторых роутах (где логика проще inline) — плейсхолдеры `%s`
5. Вкладки в карточках через `?tab=...`
6. AJAX-эндпоинты возвращают JSON, остальные рендерят шаблоны
