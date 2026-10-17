# Папка app/routes/ — контроллеры (Flask Blueprints)

Каждый файл — один blueprint с маршрутами. Роуты вызывают функции из `app/models/`, рендерят шаблоны из `templates/`.

## Файлы

### `main.py` (blueprint: main)
Главные страницы.
- `/` — дашборд (сводка: последние коллекции, варианты, тесты, счётчики)
- `/generate` — **редирект на `/chat/new`** (старая ИИ-генерация заменена чат-генератором)
- `/switch_mode/<mode>` — переключение teacher/student
- `/assign-collection`, `/assign-variant`, `/assign-quiz` — модальные назначения (AJAX)
- `/api/students`, `/my/assign-modal-data` — API для фронтенда

### `chat.py` (blueprint: chat) — **НОВЫЙ, главный функционал**
Чат-генератор подборок — агентский чат с памятью, vision и function calling.
- `/chat` — список чатов пользователя
- `/chat/new` — создание нового чата (с выбором промпта и ученика)
- `/chat/<id>` — страница чата (две вкладки: «Чат» + «Подборка»)
- `/chat/<id>/send` — AJAX: отправка сообщения, вызов ИИ с tools, обновление подборки
- `/chat/<id>/upload` — AJAX: загрузка изображения в Supabase Storage
- `/chat/<id>/collection` — AJAX: ручное редактирование подборки
- `/chat/<id>/title` — AJAX: смена названия чата
- `/chat/<id>/save-collection` — AJAX: сохранение подборки в «Мои материалы»
- `/chat/<id>/delete` — удаление чата
- `/chat/<id>/prompt` — смена промпта (специализации)

**Ключевая логика:**
- `build_system_prompt()` собирает контекст: промпт + текущая подборка + контекст ученика + база знаний (векторный поиск)
- Используется function calling: инструмент `update_collection` — ИИ вызывает его, передавая полное содержимое подборки
- Vision: если в сообщении есть `image_url`, оно отправляется как мультимодальное (text + image_url)
- Поддержка вставки изображений через Ctrl+V (обработка paste-события на фронтенде)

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
- Банк задач: CRUD + парсер текста через ИИ
- Каталог шаблонов: CRUD
- Загрузка изображений: `/upload-image`, `/images`, `/delete-image/<filename>`

### `students.py` (blueprint: students)
CRM для учеников.
- `/my/students` — список
- `/my/students/<id>` — карточка (вкладки: занятия, баланс, контекст, прогресс, назначения)
- `/my/students/find` — поиск по email
- Занятия, финансы, заметки

### `groups.py` (blueprint: groups)
Управление группами.
- `/my/groups` — список
- `/my/groups/<id>` — карточка (вкладки: инфо, ученики, занятия, контекст, прогресс, назначения)
- Ученики в группе, занятия, назначения

### `student_mode.py` (blueprint: student)
Интерфейс ученика.
- `/my/teachers` — список учителей
- `/my/student/assigned` — все назначения
- Прохождение тестов, групповые назначения

### `constructor.py` (blueprint: constructor)
Конструктор экзаменационных вариантов (без ИИ, подбор из банка задач).
- `/constructor` — главная (шаблоны)
- `/constructor/generate` — AJAX: генерация из блоков (ключевые слова → поиск задач)
- `/constructor/preview` — предпросмотр
- `/constructor/save` — сохранение варианта
- `/constructor/remove-task`, `/constructor/replace-task` — AJAX-управление
- `/my/variants` — список сохранённых вариантов
- `/my/variants/<id>` — просмотр/редактирование

### `quiz.py` (blueprint: quiz)
Конструктор тестов.
- `/quiz-constructor` — главная
- `/quiz-constructor/generate` — AJAX: генерация из блоков
- `/quiz-constructor/preview`, `/check`, `/save`
- `/my/quizzes` — список
- `/admin/quiz-questions` — банк вопросов

### `collections.py` (blueprint: coll)
Сохранённые ИИ-генерации (включая сохранённые из чата).
- `/my/collections` — список
- `/my/collections/save` — AJAX-сохранение
- `/my/collections/<id>` — просмотр/редактирование
- `/my/collections/delete/<id>` — удаление

### `catalog.py` (blueprint: catalog)
Каталог промптов и шаблонов.
- `/catalog` — главная
- `/catalog/generate/<id>` — перейти к генерации с промптом (редирект на `/chat/new`)
- `/catalog/favorite/<id>` — добавить в избранное
- `/my/favorites` — личные промпты
- `/my/favorites-tasks` — избранные задачи

## Общие паттерны

1. `@login_required` на всех маршрутах кроме auth
2. `@admin_required` на админ-маршрутах
3. `current_user.id` — идентификатор учителя
4. Сырые SQL-запросы, плейсхолдеры `%s`
5. Вкладки в карточках через `?tab=...`
6. AJAX-эндпоинты возвращают JSON, остальные рендерят шаблоны
