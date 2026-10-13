# Папка app/models/ — слой данных

Каждый файл — набор функций для работы с определённой сущностью БД. Все используют `get_db()` из `app.db` и `RealDictCursor` (доступ к колонкам через `row['column_name']`).

## Файлы

### `users.py`
Аутентификация и управление пользователями.
- `create_user()` — регистрация с хешированием пароля (werkzeug), ловит `psycopg2.errors.UniqueViolation`
- `get_user_by_email()`, `get_user_by_id()` — поиск
- `add_login_history()` — лог входов
- `find_user_by_email()` — для поиска ученика по email

### `students.py`
**Один из самых больших файлов.** CRM для учеников.
- `create_student()` — создаёт ученика с логикой дедупликации (по parent_contact или student_contact ищет существующий профиль и привязывает учителя)
- `get_students_by_teacher()` — список учеников учителя
- `get_student()` — карточка ученика (с JOIN teacher_students)
- `update_teacher_student_link()` — обновление связи учитель-ученик
- `delete_student()` — мягкое удаление (archive, если нет других учителей)
- `get_student_balance()` — баланс по транзакциям
- `link_teacher_student()` — привязка существующего профиля к учителю
- Заметки: `add_student_note()`, `add_progress_note()`, `add_teacher_note()` + getters/delete/update

### `groups.py`
Управление группами.
- `create_group()`, `get_groups_by_teacher()`, `update_group()`, `delete_group()` (каскадное удаление связанных записей)
- `add_student_to_group()` — с обработкой дубликата через `try/except` + `rollback`
- `create_group_lesson()` — создаёт занятие + автоматически записи посещаемости + транзакции для каждого ученика
- Заметки: групповые и персональные (student_group_notes)

### `lessons.py`
Индивидуальные занятия и финансы.
- `create_lesson()` — создаёт занятие + автоматически транзакцию со списанием
- `get_upcoming_lessons()` — использует `CURRENT_DATE + INTERVAL` (PostgreSQL)
- `add_transaction()`, `get_transactions()`, `update_transaction()`

### `tasks.py`
Банк задач.
- CRUD: `create_task()`, `get_task_by_id()`, `update_task()`, `delete_task()`
- Поиск: `search_tasks()` (ILIKE), `search_tasks_by_keywords()` — загружает все задачи и фильтрует в Python по нормализованным ключевым словам
- Избранное: `add_task_to_favorites()` (ловит `UniqueViolation` через `try/except`), `get_user_favorite_tasks()`, `search_favorite_tasks()`

### `quiz.py`
**Самый большой файл.** Банк тестовых вопросов, конструкторы, результаты.
- Вопросы: CRUD + `search_quiz_questions_by_keywords()` с фильтрацией по типу
- Варианты тестов: `create_quiz_variant()`, `get_quiz_variant()` (собирает JSON-поля: options, acceptable_answers, correct_indices)
- Результаты: `save_quiz_result()`, `save_quiz_result_extended()`
- Шаблоны: `create_quiz_template()`, `get_quiz_template()`
- Назначения: `assign_quiz_to_student()`, `get_assigned_quizzes_for_student()` и групповые версии
- Каталог шаблонов: `get_catalog_quiz_templates()`

### `variants.py`
Конструктор экзаменационных вариантов (подборки задач).
- `create_variant()`, `add_task_to_variant()`, `get_variant()` (собирает задачи по позициям)
- Шаблоны: `create_template()`, `add_block_to_template()`, `get_template()`
- Назначения: `assign_variant_to_student()`, `get_assigned_variants_for_student()` и групповые версии
- Дубликаты при назначении проверяются вручную (SELECT перед INSERT)

### `collections.py`
Сохранённые ИИ-генерации.
- `save_collection()`, `get_user_collections()`, `update_collection()`, `delete_collection()`
- `assign_collection_to_students()` — назначение с проверкой дубликатов
- `get_assigned_to_student()` — все материалы для режима ученика (JOIN users + teacher_profiles)

### `assignments.py`
Назначения всех типов (материалы, подборки, тесты) — и индивидуальные, и групповые.
- `get_all_assigned_to_student()` — собирает все три типа назначений для ученика
- `get_all_assigned_to_group()` — то же для группы
- `save_field_visibility()` / `get_field_visibility()` — настройки видимости полей (показывать ли подсказку, решение, ответ)
- Результаты тестов: `save_quiz_result_detailed()`, `get_quiz_results_for_assignment()`

### `knowledge.py`
База знаний для RAG (Retrieval-Augmented Generation).
- CRUD + векторизация: `add_knowledge()` генерирует embedding через Venice API и сохраняет как JSON
- `search_knowledge_advanced()` — векторный поиск: загружает все записи, считает cosine_similarity в Python, фильтрует по threshold
- `vectorize_all_knowledge()` —批量 пере-векторизация

### `catalog.py`
Промпты и каталог шаблонов.
- `get_generation_prompts()`, `get_prompt_by_key()` — для ИИ-генерации
- Публичные промпты (каталог) + личные промпты пользователя
- Каталог шаблонов вариантов (catalog_templates, catalog_quiz_templates)

## Общие паттерны

1. **Плейсхолдеры:** `%s` (PostgreSQL), не `?` (SQLite)
2. **Получение ID:** `RETURNING id` + `cursor.fetchone()['id']`
3. **Доступ к колонкам:** `row['column_name']` (RealDictCursor)
4. **Регистронезависимый поиск:** `ILIKE` вместо `LIKE`
5. **Дубликаты:** `psycopg2.errors.UniqueViolation` или ручная проверка через SELECT
6. **JSON-поля:** хранятся как TEXT, парсятся через `json.loads()` в Python
