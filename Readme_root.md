# Arete — платформа для репетиторов

Flask-приложение для управления учебным процессом: банк задач, конструктор вариантов, тесты, CRM для учеников и групп, ИИ-генерация материалов через Venice.ai API.

## Технологии
- **Backend:** Flask 3.1, psycopg2 (PostgreSQL), Flask-Login
- **База данных:** Supabase (PostgreSQL)
- **Хранилище изображений:** Supabase Storage (бакет `chat-images`)
- **Деплой:** Render (gunicorn)
- **ИИ:** Venice.ai API
  - Чат: `openai-gpt-6-luna` (vision + function calling + reasoning)
  - Эмбеддинги: `text-embedding-bge-m3`
  - Генерация изображений: модель из конфига (`IMAGE_MODEL`)

## Роли пользователей
- `teacher` — базовый доступ
- `tester` — доступ к конструкторам, каталогу, банку задач
- `admin` — полный доступ к админ-панели

## Система связей
Связь между учителем и учеником устанавливается через **заявки**:
- Любой пользователь может найти другого по уникальному никнейму (`@username`)
- Отправляется заявка на связь (`teacher_to_student` или `student_to_teacher`)
- Получатель принимает или отклоняет заявку на страницах «Мои ученики» или «Мои учителя»
- После принятия автоматически создаётся `student_profile` и связь в `teacher_students`
- Любая сторона может разорвать связь кнопкой «Удалить связь»

## Структура
├── app/ # Логика приложения (модели, роуты, конфиги)
├── templates/ # HTML-шаблоны Jinja2
├── static/ # Статика (CSS, JS, изображения)
├── data/ # Старая SQLite-база (для миграции)
├── run.py # Точка входа
├── requirements.txt # Зависимости
├── render.yaml # Конфиг деплоя
└── .gitignore

## Быстрый старт
1. `pip install -r requirements.txt`
2. Задать переменные окружения (см. ниже)
3. `python run.py`
4. `init_db()` создаст все таблицы автоматически

## Переменные окружения
| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | Connection string Supabase/PostgreSQL |
| `SECRET_KEY` | Ключ сессий Flask |
| `VENICE_API_KEY` | API-ключ Venice.ai |
| `SUPABASE_KEY` | Service Role Key Supabase (для Storage) |
| `SUPABASE_URL` | URL проекта Supabase |
| `SUPABASE_STORAGE_BUCKET` | Имя бакета (по умолчанию `chat-images`) |
| `IMAGE_MODEL` | Модель генерации изображений Venice.ai |
| `IMAGE_API_URL` | URL API генерации изображений Venice.ai |

## Ключевые файлы для изучения
1. `run.py` — точка входа
2. `app/__init__.py` — фабрика приложения
3. `app/db.py` — схема БД и подключение
4. `app/routes/chat.py` — чат-генератор подборок (главный функционал)
5. `app/routes/auth.py` — поиск пользователей, заявки на связь
6. `app/ai.py` — обёртки Venice API (чат + генерация изображений)
7. `app/models/knowledge.py` — RAG: статьи и примеры
8. `templates/chat_view.html` — интерфейс чата
9. `static/scripts.js` — рендеринг Markdown/HTML/JSXGraph
