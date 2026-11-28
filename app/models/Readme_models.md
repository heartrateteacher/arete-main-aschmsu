# Папка app/models/ — слой данных

### `trainings.py`
Система тренировок: серии, тренировки, подписки, ответы.

**Ответы:**
- `save_training_response(training_id, user_id, answer, image_url, interactive_answers)` — сохранение ответа
  - `image_url` теперь принимает JSON-строку со списком URL изображений (для поддержки ответов с картинками к каждому заданию).
- `update_response_ai_check(response_id, ai_score, ai_comment)` — сохранение оценки ИИ

### `users.py`, `knowledge.py`, `chat.py`, `students.py`, `groups.py`, `collections.py`, `assignments.py`, `storage.py`
Стандартные CRUD-функции. Очистка NUL-байтов перед сохранением.
