# Arete — платформа для репетиторов

Flask-приложение для управления учебным процессом: банк задач, конструктор вариантов, тесты, CRM для учеников и групп, ИИ-генерация материалов через Venice.ai API.

## Технологии

- **Backend:** Flask 3.1, psycopg2 (PostgreSQL), Flask-Login
- **База данных:** Supabase (PostgreSQL)
- **Хранилище изображений:** Supabase Storage (бакет `chat-images`)
- **Деплой:** Render (gunicorn)
- **ИИ:** Venice.ai API (chat completions + embeddings)
  - Модель чата: `openai-gpt-6-luna` (vision + function calling + reasoning)
  - Модель эмбеддингов: `text-embedding-bge-m3`

## Структура
├── app/ # Логика приложения (модели, роуты, конфиги)
├── templates/ # HTML-шаблоны Jinja2
├── static/ # Статика (CSS, JS, изображения)
├── data/ # Старая SQLite-база (для миграции)
├── run.py # Точка входа
├── requirements.txt # Зависимости
├── render.yaml # Конфиг деплоя на Render
└── .gitignore

## Быстрый старт

1. Установить зависимости: `pip install -r requirements.txt`
2. Задать переменные окружения (см. ниже)
3. Запустить локально: `python run.py`
4. При первом запуске `init_db()` создаст все таблицы автоматически

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | Connection string Supabase/PostgreSQL |
| `SECRET_KEY` | Ключ сессий Flask |
| `VENICE_API_KEY` | API-ключ Venice.ai |
| `SUPABASE_KEY` | Service Role Key Supabase (для Storage) |
| `SUPABASE_URL` | URL проекта Supabase (опционально, извлекается из DATABASE_URL) |
| `SUPABASE_STORAGE_BUCKET` | Имя бакета в Supabase Storage (по умолчанию `chat-images`) |

## Ключевые файлы для изучения

1. `run.py` — точка входа
2. `app/__init__.py` — фабрика приложения, регистрация blueprint'ов
3. `app/config.py` — конфигурация (БД, Venice, Supabase Storage)
4. `app/db.py` — схема БД и подключение
5. `app/routes/chat.py` — чат-генератор подборок (главный функционал)
6. `app/ai.py` — обёртки Venice API (chat, vision, function calling, embeddings)
7. `app/models/chat.py` — CRUD для чатов и сообщений
8. `app/models/storage.py` — загрузка изображений в Supabase Storage
9. `templates/chat_view.html` — интерфейс чата (вкладки «Чат» + «Подборка»)
