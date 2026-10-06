# arete-main

Ниже представлена полная документация к проекту **Arete** на текущем этапе. Этот документ подойдёт для передачи любому новому разработчику, чтобы он быстро вник в структуру.

---

# Документация проекта «Arete»

## 1. Краткое описание
**Arete** — это веб-платформа для репетиторов, объединяющая функции CRM (учёт учеников, групп, занятий, финансов), конструктора образовательных материалов (банк задач, тесты, подборки) и AI-ассистента (генерация задач, векторный поиск по базе знаний). 

Проект написан на Python (Flask) и недавно был мигрирован со старого стека (PythonAnywhere + SQLite) на новый (Render + Supabase/PostgreSQL).

## 2. Технологический стек
- **Backend:** Python 3.14, Flask 3.1.3
- **База данных:** PostgreSQL (через Supabase)
- **Драйвер БД:** `psycopg2-binary` (с использованием `RealDictCursor` для доступа к колонкам по имени)
- **Авторизация:** Flask-Login 0.6.3
- **WSGI-сервер:** Gunicorn 23.0.0
- **AI-интеграции:** Venice.ai API (модели `zai-org-glm-4.7` для чата и `text-embedding-bge-m3` для эмбеддингов)
- **Векторная алгебра:** NumPy 2.1.3 (для косинусного сходства при поиске по базе знаний)
- **Хостинг:** 
  - Приложение: Render (Web Service)
  - База данных: Supabase (Connection Pooler, порт 6543)

## 3. Архитектура и файловая структура

Проект следует классической паттерну Flask-приложений с разделением на модели (данные), роуты (контроллеры) и шаблоны (представления).

```text
arete/
├── app/
│   ├── __init__.py          # Инициализация Flask, регистрация Blueprint, Flask-Login user_loader
│   ├── config.py            # Конфигурация (чтение DATABASE_URL, API ключей из env)
│   ├── db.py                # Подключение к PostgreSQL (get_db) и создание схемы БД (init_db)
│   ├── ai.py                # Логика взаимодействия с Venice.ai (генерация, эмбеддинги)
│   ├── auth.py              # Класс User для Flask-Login
│   ├── utils.py             # Вспомогательные функции (нормализация ключевых слов, подсказки)
│   ├── models/              # Слой работы с данными (чистый SQL через psycopg2)
│   │   ├── users.py         # Пользователи
│   │   ├── students.py      # Ученики и заметки
│   │   ├── groups.py        # Группы и групповые занятия
│   │   ├── lessons.py       # Индивидуальные занятия и транзакции
│   │   ├── tasks.py         # Банк задач и избранное
│   │   ├── variants.py      # Подборки (экзаменационные варианты) и шаблоны
│   │   ├── quiz.py          # Банк тестовых вопросов, тесты и результаты
│   │   ├── knowledge.py     # База знаний и векторный поиск
│   │   ├── collections.py   # Сохранённые AI-генерации
│   │   ├── assignments.py   # Назначения материалов, подборок и тестов
│   │   └── catalog.py       # Каталог публичных промптов и шаблонов
│   ├── routes/              # Blueprint-роуты (контроллеры)
│   │   ├── main.py          # Главные дашборды
│   │   ├── auth.py          # Вход/регистрация
│   │   ├── admin.py         # Админ-панель
│   │   ├── students.py      # Маршруты CRM учеников
│   │   ├── groups.py        # Маршруты групп
│   │   ├── constructor.py   # Конструктор задач и вариантов
│   │   ├── quiz.py          # Конструктор тестов
│   │   ├── catalog.py       # Каталог
│   │   ├── collections.py   # Работа с подборками AI
│   │   └── student_mode.py  # Интерфейс ученика
│   ├── templates/           # HTML-шаблоны Jinja2
│   └── static/              # CSS, JS, изображения, загруженные файлы
├── run.py                   # Точка входа (создаёт объект app для gunicorn)
├── requirements.txt         # Зависимости Python
├── render.yaml              # Конфигурация деплоя для Render
└── .gitignore               # Исключения Git
```

## 4. Структура базы данных (PostgreSQL)

База данных состоит из ~45 таблиц, которые логически можно разделить на несколько блоков. В PostgreSQL используется тип `SERIAL` для автоинкремента, `TIMESTAMP DEFAULT CURRENT_TIMESTAMP` для дат, доступ к строкам осуществляется через `RealDictCursor`.

**Блок 1. Пользователи и авторизация**
- `users` (id, email, password_hash, role, current_mode)
- `login_history` (id, user_id, ip_address, timestamp)
- `teacher_profiles` (профили учителей: имя, телефон, ставка)
- `student_profiles` (глобальные профили учеников, привязка к user_id если есть)
- `teacher_students` (связь учителя и ученика: ставка, предмет, контакты)

**Блок 2. CRM и Финансы**
- `lessons` (индивидуальные занятия: дата, тема, цена, статус ДЗ)
- `groups` (учебные группы)
- `group_students` (состав групп)
- `group_lessons` (групповые занятия)
- `group_lesson_attendance` (посещаемость и оплата групповых занятий)
- `transactions` (финансовые операции: списания, начисления)
- `student_notes`, `student_progress_notes`, `teacher_notes`, `group_notes`, `group_progress_notes`, `student_group_notes` (различные типы заметок)

**Блок 3. Контент (Банк задач и тестов)**
- `tasks` (задачи: условие, подсказка, решение, ответ, ключевые слова)
- `favorite_tasks` (избранные задачи пользователей)
- `quiz_questions` (тестовые вопросы: тип, варианты ответов, правильный ответ)
- `favorite_questions` (избранные тестовые вопросы)
- `exam_variants` (подборки задач)
- `exam_variant_tasks` (задачи внутри подборок)
- `quiz_variants` (тесты)
- `quiz_variant_questions` (вопросы внутри тестов)
- `quiz_results` (результаты прохождения тестов учениками)

**Блок 4. Шаблоны и каталоги**
- `exam_templates`, `exam_template_blocks` (шаблоны для автогенерации подборок)
- `quiz_templates`, `quiz_template_blocks` (шаблоны для тестов)
- `catalog_templates`, `catalog_quiz_templates` (публичные шаблоны в каталоге)

**Блок 5. AI и База знаний**
- `knowledge_base` (статьи: заголовок, контент, эмбеддинг (JSON вектор), ключевые слова)
- `generation_prompts` (системные промпты для AI)
- `user_prompts`, `public_prompts` (пользовательские и публичные промпты)
- `saved_collections` (сохранённые результаты генераций AI)

**Блок 6. Назначения (проверка знаний)**
- `assigned_materials`, `assigned_group_materials` (назначение коллекций)
- `assigned_variants`, `assigned_group_variants` (назначение подборок)
- `assigned_quizzes`, `assigned_group_quizzes` (назначение тестов)
- `assignment_field_visibility` (настройки видимости полей: показывать ли подсказку/решение для каждой задачи)

## 5. Особенности кода и важные нюансы для разработчика

1. **Сырые SQL-запросы**: Проект НЕ использует SQLAlchemy. Все запросы пишутся вручную с использованием `psycopg2`.
2. **Плейсхолдеры**: В SQL-запросах используются `%s` (синтаксис PostgreSQL), а НЕ `?` (как было в SQLite).
3. **Получение ID новой записи**: Вместо `cursor.lastrowid` используется конструкция `INSERT ... RETURNING id` и `cursor.fetchone()['id']`.
4. **Регистронезависимый поиск**: Вместо `LIKE` используется `ILIKE`.
5. **Доступ к колонкам**: Курсор настроен как `RealDictCursor`, поэтому обращение к данным идет по ключам словаря (`row['column_name']`), а не по индексам (`row[0]`).
6. **Инициализация БД**: Функция `init_db()` вызывается при создании приложения в `app/__init__.py`. Она использует `CREATE TABLE IF NOT EXISTS`, поэтому безопасно вызывается при каждом старте.
7. **Векторы**: Эмбеддинги хранятся в таблице `knowledge_base` в виде JSON-строки. Поиск происходит путём выгрузки векторов в память Python и вычисления косинусного сходства через NumPy (функция `cosine_similarity` в `app/ai.py`).

## 6. Деплой и окружение

Деплой осуществляется на **Render**. При пуше в ветку `main` GitHub-репозитория, Render автоматически пересобирает контейнер.

**Переменные окружения (Environment Variables в Render):**
- `DATABASE_URL` — строка подключения к Supabase (обязательно с суффиксом `?sslmode=require` и использованием Pooler-адреса на порту 6543, например: `postgresql://postgres.xxxx:password@aws-0-region.pooler.supabase.com:6543/postgres?sslmode=require`)
- `SECRET_KEY` — ключ для сессий Flask
- `VENICE_API_KEY` — ключ для доступа к Venice.ai API

**Команды Render:**
- Build: `pip install -r requirements.txt`
- Start: `gunicorn run:app`
