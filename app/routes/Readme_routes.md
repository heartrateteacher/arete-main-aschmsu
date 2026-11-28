# Папка app/routes/ — контроллеры (Flask Blueprints)

### `trainings.py` (blueprint: trainings)
Система тренировок — серии, тренировки, подписки, ответы с ИИ-проверкой.

**Мои тренировки:**
- `/my/trainings/<int:training_id>/submit` (POST) — отправка ответа:
  - Приём JSON-массивов `task-answers` и `task-images` (из динамических полей)
  - Сохранение текстового ответа и списка URL изображений в БД
  - Автоматическая ИИ-проверка (оценка X/10, комментарий). Формирование мультимодального запроса со всеми прикреплёнными изображениями.

**ИИ-генерация:**
- `/admin/trainings/generate` (POST, JSON) — генерация HTML-кода тренировки через Venice.ai
  - Расширенный системный промпт с требованиями к LaTeX, 6 типам интерактивных заданий (mcq, fill, numeric, match, order, categorize) и JSXGraph.

### `auth.py` (blueprint: auth)
Авторизация, регистрация, поиск пользователей и система заявок.

### `chat.py` (blueprint: chat)
Чат-генератор подборок — агентский чат с памятью, vision, function calling.

### `students.py`, `student_mode.py`, `groups.py`, `admin.py`, `constructor.py`, `quiz.py`, `catalog.py`, `collections.py`, `main.py`
Стандартные маршруты. 

## Общие паттерны
1. `@login_required` на всех маршрутах кроме auth
2. `@admin_required` на админ-маршрутах
3. AJAX-эндпоинты возвращают JSON, остальные рендерят шаблоны
4. Время публикации тренировок хранится в UTC, конвертируется при отображении
