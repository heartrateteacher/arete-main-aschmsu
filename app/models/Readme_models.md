# Папка app/models/ — слой данных

Каждый файл — набор функций для работы с определённой сущностью БД. Все используют `get_db()` из `app.db` и `RealDictCursor`.

## Файлы

### `users.py`
- `create_user()`, `get_user_by_email()`, `get_user_by_id()`, `add_login_history()`, `find_user_by_email()`

### `knowledge.py`
База знаний для RAG. Разделена на `rules` (статьи) и `example` (примеры).
- `get_all_knowledge()`, `get_knowledge_by_id()`, `add_knowledge(title, content, keywords, k_type)`, `update_knowledge()`, `delete_knowledge()`
- `get_all_knowledge_tags()` — все уникальные теги (для автокомплита)
- `search_knowledge_advanced(query, config, type_filter)` — векторный поиск с фильтром по типу
- `search_examples(query, config)` — векторный поиск примеров + выбор случайных N из пула (few-shot)
- `vectorize_all_knowledge()`

### `chat.py`
CRUD для чатов генератора подборок.
- `create_chat()`, `get_chat()`, `get_user_chats()`, `update_chat_title()`, `update_chat_collection()`, `delete_chat()`, `touch_chat()`
- `add_message()`, `get_messages()`, `get_messages_for_ai()` — формирует мультимодальные сообщения (text + image_url) для vision API
- Логирование (`[MSG DEBUG]`)

### `storage.py`
Загрузка изображений в Supabase Storage.
- `allowed_file()`, `upload_image_to_storage()` — возвращает публичный URL, `delete_image_from_storage()`
- Бакет должен иметь public read policy

## Общие паттерны
1. Плейсхолдеры: `%s` (PostgreSQL)
2. Получение ID: `RETURNING id` + `cursor.fetchone()['id']`
3. Доступ к колонкам: `row['column_name']`
4. Поиск: `ILIKE`
