# Папка app/models/ — слой данных

Каждый файл — набор функций для работы с определённой сущностью БД. Все используют `get_db()` из `app.db` и `RealDictCursor`.

## Файлы

### `users.py`
Аутентификация и управление пользователями.
- `create_user()`, `get_user_by_email()`, `get_user_by_id()`, `add_login_history()`, `find_user_by_email()`

### `students.py`
CRM для учеников. Один из самых больших файлов.
- `create_student()` — с дедупликацией по контактам
- `get_students_by_teacher()`, `get_student()`, `update_teacher_student_link()`, `delete_student()`
- `get_student_balance()`, `link_teacher_student()`
- Заметки: `add_student_note()`, `add_progress_note()`, `add_teacher_note()` + getters/delete/update

### `groups.py`
Управление группами.
- `create_group()`, `get_groups_by_teacher()`, `update_group()`, `delete_group()`
- `add_student_to_group()` — с обработкой дубликата
- `create_group_lesson()` — занятие + посещаемость + транзакции
- Заметки: групповые и персональные

### `lessons.py`
Индивидуальные занятия и финансы.
- `create_lesson()` — занятие +自动ическая транзакция
- `get_upcoming_lessons()` — `CURRENT_DATE + INTERVAL`
- `add_transaction()`, `get_transactions()`, `update_transaction()`

### `tasks.py`
Банк задач.
- CRUD + `search_tasks()` (ILIKE), `search_tasks_by_keywords()`
- Избранное: `add_task_to_favorites()`, `get_user_favorite_tasks()`, `search_favorite_tasks()`

### `quiz.py`
Самый большой файл. Банк тестовых вопросов, конструкторы, результаты.
- Вопросы: CRUD + поиск
- Варианты тестов, результаты, шаблоны, назначения
- Каталог шаблонов

### `variants.py`
Конструктор экзаменационных вариантов (без ИИ).
- `create_variant()`, `add_task_to_variant()`, `get_variant()`
- Шаблоны, назначения (индивидуальные и групповые)

### `collections.py`
Сохранённые ИИ-генерации (включая сохранённые из чата).
- `save_collection()`, `get_user_collections()`, `update_collection()`, `delete_collection()`
- `assign_collection_to_students()` — назначение с проверкой дубликатов
- `get_assigned_to_student()` — все материалы для режима ученика

### `assignments.py`
Назначения всех типов (материалы, подборки, тесты).
- `get_all_assigned_to_student()`, `get_all_assigned_to_group()`
- `save_field_visibility()`, `get_field_visibility()`
- Результаты тестов: `save_quiz_result_detailed()`, `get_quiz_results_for_assignment()`

### `knowledge.py`
База знаний для RAG.
- CRUD + `add_knowledge()` генерирует embedding
- `search_knowledge_advanced()` — векторный поиск (cosine_similarity в Python)
- `vectorize_all_knowledge()` —批量 пере-векторизация

### `catalog.py`
Промпты и каталог шаблонов.
- `get_generation_prompts()`, `get_prompt_by_id()`, `get_prompt_by_key()`
- Публичные промпты + личные промпты
- Каталог шаблонов

### `chat.py` — **НОВЫЙ**
CRUD для чатов генератора подборок.
- `create_chat(user_id, title, student_profile_id, prompt_id)` — создание чата
- `get_chat(chat_id, user_id)` — получение чата (с проверкой владельца)
- `get_user_chats(user_id)` — список чатов пользователя (с количеством сообщений)
- `update_chat_title(chat_id, title)` — смена названия
- `update_chat_collection(chat_id, content, title)` — обновление содержимого подборки
- `delete_chat(chat_id, user_id)` — удаление (с проверкой владельца)
- `touch_chat(chat_id)` — обновление `updated_at`
- `add_message(chat_id, role, content, image_url)` — добавление сообщения
- `get_messages(chat_id)` — все сообщения (хронологически)
- `get_messages_for_ai(chat_id, limit)` — последние N сообщений в формате API (с поддержкой vision: если есть `image_url`, формирует мультимодальный content с `text` + `image_url`)

### `storage.py` — **НОВЫЙ**
Загрузка изображений в Supabase Storage.
- `allowed_file(filename)` — проверка расширения (png, jpg, jpeg, gif, webp)
- `upload_image_to_storage(file_data, filename, content_type)` — загружает файл в бакет, возвращает публичный URL
- `delete_image_from_storage(file_url)` — удаляет файл по публичному URL

## Общие паттерны

1. **Плейсхолдеры:** `%s` (PostgreSQL)
2. **Получение ID:** `RETURNING id` + `cursor.fetchone()['id']`
3. **Доступ к колонкам:** `row['column_name']` (RealDictCursor)
4. **Регистронезависимый поиск:** `ILIKE`
5. **Дубликаты:** `psycopg2.errors.UniqueViolation` или ручная проверка
6. **JSON-поля:** хранятся как TEXT, парсятся через `json.loads()`
