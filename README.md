# Документация проекта «Arete»

## 1. Краткое описание
**Arete** — это веб-платформа для репетиторов, объединяющая функции CRM (учёт учеников, групп, занятий, финансов), конструктора образовательных материалов (банк задач, тесты, подборки) и AI-ассистента — **чат-генератора подборок** с поддержкой vision, function calling, RAG (векторный поиск), памяти и генерации изображений.

Проект написан на Python (Flask) и мигрирован со старого стека (PythonAnywhere + SQLite) на новый (Render + Supabase/PostgreSQL).

## 2. Технологический стек
- **Backend:** Python 3.14, Flask 3.1.3
- **База данных:** PostgreSQL (через Supabase)
- **Драйвер БД:** `psycopg2-binary` (`RealDictCursor`)
- **Хранилище изображений:** Supabase Storage (бакет `chat-images`, public read policy)
- **Авторизация:** Flask-Login 0.6.3
- **WSGI-сервер:** Gunicorn 23.0.0
- **AI-интеграции:** Venice.ai API
  - Модель чата: `openai-gpt-6-luna` (vision + function calling + reasoning)
  - Модель эмбеддингов: `text-embedding-bge-m3`
  - Модель генерации изображений: `IMAGE_MODEL` (из конфига)
- **Векторная алгебра:** NumPy 2.1.3
- **Фронтенд-рендеринг:** MathJax (формулы), JSXGraph (чертежи), marked.js (Markdown), inline SVG (схемы)
- **Хостинг:**
  - Приложение: Render (Web Service)
  - База данных: Supabase (Connection Pooler, порт 6543)
  - Изображения: Supabase Storage

## 3. Архитектура и файловая структура

```text
arete/
├── app/
│   ├── __init__.py          # Инициализация Flask, регистрация Blueprint, Flask-Login
│   ├── config.py            # Конфигурация (БД, Venice, Supabase Storage, IMAGE_MODEL)
│   ├── db.py                # Подключение к PostgreSQL и создание схемы БД
│   ├── ai.py                # Venice.ai: chat (vision + function calling), embeddings, generate_image_via_venice
│   ├── auth.py              # Класс User, декораторы admin_required, tester_required
│   ├── utils.py             # Вспомогательные функции
│   ├── models/
│   │   ├── users.py         # Пользователи
│   │   ├── students.py      # Ученики и заметки
│   │   ├── groups.py        # Группы и групповые занятия
│   │   ├── lessons.py       # Индивидуальные занятия и транзакции
│   │   ├── tasks.py         # Банк задач и избранное
│   │   ├── variants.py      # Подборки (без ИИ) и шаблоны
│   │   ├── quiz.py          # Банк тестовых вопросов, тесты и результаты
│   │   ├── knowledge.py     # База знаний, теги, векторный поиск, RAG для примеров
│   │   ├── collections.py   # Сохранённые AI-генерации
│   │   ├── assignments.py   # Назначения материалов, подборок и тестов
│   │   ├── catalog.py       # Каталог промптов и шаблонов
│   │   ├── chat.py          # ЧАТЫ: CRUD для чатов и сообщений (vision-формат)
│   │   └── storage.py       # Supabase Storage: загрузка/удаление изображений
│   ├── routes/
│   │   ├── main.py          # Дашборд (старый /generate → редирект на /chat/new)
│   │   ├── chat.py          # Чат-генератор подборок (HTML-формат, RAG, generate_image, постпроцессинг JSXGraph)
│   │   ├── auth.py          # Вход/регистрация
│   │   ├── admin.py         # Админ-панель (база знаний с тегами и типами, загрузка изображений)
│   │   ├── students.py      # CRM учеников
│   │   ├── groups.py        # Группы
│   │   ├── constructor.py   # Конструктор вариантов (@tester_required)
│   │   ├── quiz.py          # Конструктор тестов (@tester_required)
│   │   ├── catalog.py       # Каталог (@tester_required)
│   │   ├── collections.py   # Работа с подборками
│   │   └── student_mode.py  # Интерфейс ученика
│   ├── templates/           # HTML-шаблоны Jinja2
│   └── static/              # CSS, JS, изображения
├── run.py                   # Точка входа
├── requirements.txt         # Зависимости
├── render.yaml              # Конфигурация деплоя
└── .gitignore
