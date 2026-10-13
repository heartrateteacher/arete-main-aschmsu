# Arete — платформа для репетиторов

Flask-приложение для управления учебным процессом: банк задач, конструктор вариантов, тесты, CRM для учеников и групп, ИИ-генерация материалов через Venice.ai API.

## Технологии

- **Backend:** Flask 3.1, psycopg2 (PostgreSQL), Flask-Login
- **База данных:** Supabase (PostgreSQL)
- **Деплой:** Render (gunicorn)
- **ИИ:** Venice.ai API (chat completions + embeddings)

## Структура

```
├── app/              # Логика приложения (модели, роуты, конфиги)
├── templates/        # HTML-шаблоны Jinja2
├── static/           # Статика (CSS, JS, изображения)
├── data/             # Старая SQLite-база (для миграции)
├── run.py            # Точка входа
├── requirements.txt  # Зависимости
├── render.yaml       # Конфиг деплоя на Render
└── .gitignore
```

## Быстрый старт

1. Установить зависимости: `pip install -r requirements.txt`
2. Задать переменные окружения: `DATABASE_URL`, `SECRET_KEY`, `VENICE_API_KEY`
3. Запустить локально: `python run.py`
4. При первом запуске `init_db()` создаст все таблицы автоматически

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | Connection string Supabase/PostgreSQL |
| `SECRET_KEY` | Ключ сессий Flask |
| `VENICE_API_KEY` | API-ключ Venice.ai |

## Ключевые файлы для изучения

1. `run.py` — точка входа
2. `app/__init__.py` — фабрика приложения, регистрация blueprint'ов
3. `app/config.py` — конфигурация
4. `app/db.py` — схема БД и подключение
5. `app/routes/main.py` — главный дашборд и ИИ-генерация
```
