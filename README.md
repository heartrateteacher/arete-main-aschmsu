# Документация проекта «Arete»

## 1. Краткое описание
**Arete** — это веб-платформа для репетиторов, объединяющая функции CRM (учёт учеников, групп, занятий, финансов), конструктора образовательных материалов (банк задач, тесты, подборки) и AI-ассистента — **чат-генератора подборок** с поддержкой vision, function calling, RAG (векторный поиск) и памятью.

Проект написан на Python (Flask) и мигрирован со старого стека (PythonAnywhere + SQLite) на новый (Render + Supabase/PostgreSQL).

## 2. Технологический стек
- **Backend:** Python 3.14, Flask 3.1.3
- **База данных:** PostgreSQL (через Supabase)
- **Драйвер БД:** `psycopg2-binary` (`RealDictCursor`)
- **Хранилище изображений:** Supabase Storage (бакет `chat-images`)
- **Авторизация:** Flask-Login 0.6.3
- **WSGI-сервер:** Gunicorn 23.0.0
- **AI-интеграции:** Venice.ai API
  - Модель чата: `openai-gpt-6-luna` (vision + function calling + reasoning)
  - Модель эмбеддингов: `text-embedding-bge-m3`
- **Векторная алгебра:** NumPy 2.1.3
- **Фронтенд-рендеринг:** MathJax (формулы), JSXGraph (чертежи), marked.js (Markdown)
- **Хостинг:**
  - Приложение: Render (Web Service)
  - База данных: Supabase (Connection Pooler, порт 6543)
  - Изображения: Supabase Storage

## 3. Архитектура и файловая структура

```text
arete/
├── app/
│   ├── __init__.py          # Инициализация Flask, регистрация Blueprint, Flask-Login
│   ├── config.py            # Конфигурация (БД, Venice, Supabase Storage)
│   ├── db.py                # Подключение к PostgreSQL и создание схемы БД
│   ├── ai.py                # Venice.ai: chat (vision + function calling), embeddings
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
│   │   ├── chat.py          # ЧАТЫ: CRUD для чатов и сообщений
│   │   └── storage.py       # Supabase Storage: загрузка/удаление изображений
│   ├── routes/
│   │   ├── main.py          # Дашборд (старый /generate → редирект на /chat/new)
│   │   ├── chat.py          # Чат-генератор подборок (HTML-формат, RAG)
│   │   ├── auth.py          # Вход/регистрация
│   │   ├── admin.py         # Админ-панель (база знаний с тегами и типами)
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
```
### 4. Структура базы данных (PostgreSQL)
База данных состоит из 45+ таблиц. В PostgreSQL используется SERIAL для автоинкремента, TIMESTAMP DEFAULT CURRENT_TIMESTAMP, доступ через RealDictCursor.

Блок 1. Пользователи и авторизация

users (включает роли: teacher, tester, admin)
login_history, teacher_profiles, student_profiles, teacher_students
Блок 2. CRM и Финансы

lessons, groups, group_students, group_lessons, group_lesson_attendance
transactions, различные типы заметок
Блок 3. Контент (Банк задач и тестов)

tasks, favorite_tasks, quiz_questions, favorite_questions
exam_variants, exam_variant_tasks, quiz_variants, quiz_variant_questions, quiz_results
Блок 4. Шаблоны и каталоги

exam_templates, exam_template_blocks, quiz_templates, quiz_template_blocks
catalog_templates, catalog_quiz_templates
Блок 5. AI и База знаний

knowledge_base (добавлена колонка type: rules или example; эмбеддинги как JSON)
generation_prompts, user_prompts, public_prompts, saved_collections
Блок 6. Назначения

assigned_materials, assigned_variants, assigned_quizzes (+ групповые версии)
assignment_field_visibility
Блок 7. Чаты генератора подборок

chats (id, user_id, title, student_profile_id, collection_content, collection_title, prompt_id, created_at, updated_at)
chat_messages (id, chat_id, role, content, image_url, created_at)

### 5. Роли и доступ
teacher — базовый доступ: генератор, мои материалы, CRM.
tester — доступ к каталогу, конструкторам вариантов и тестов, банку задач.
admin — полный доступ к админ-панели (промпты, база знаний, пользователи).
@tester_required — декоратор для скрытых разделов (допускает admin и tester).
current_mode (teacher / student) — переключение интерфейса между видом учителя и ученика (независимо от роли).

### 6. Чат-генератор подборок (главный функционал)
Архитектура

Backend: app/routes/chat.py — blueprint с маршрутами для CRUD чатов и отправки сообщений
AI: app/ai.py → chat_with_ai() — мульти-тур вызов с tools (function calling) и vision
Модель: app/models/chat.py — CRUD + get_messages_for_ai()
Хранилище: app/models/storage.py — загрузка изображений в Supabase Storage
Frontend: templates/chat_view.html — две вкладки («Чат» + «Подборка»)
Function calling
ИИ использует инструмент update_collection(content) — передаёт полное содержимое подборки в HTML формате.

### 7. Сборка контекста

Контекст к запросу в чате собирается в функции `build_system_prompt(chat, user_message)` в файле `app/routes/chat.py`. Эта функция формирует "системный промпт" — скрытую инструкцию, которая отправляется ИИ перед историей сообщений и текущим запросом пользователя.

Процесс состоит из 5 последовательных шагов:

#### 1. Загрузка базового промпта (специализации)
Система проверяет, привязан ли к чату конкретный промпт (`chat['prompt_id']`). Если да — из базы данных загружается текст этого промпта (например, "ЕГЭ Математика" или "ОГЭ Физика"). Если промпт не выбран, используется базовая заглушка: *"Ты опытный педагог-математик. Отвечай на русском..."*. Это задаёт основную специализацию ИИ.

#### 2. Текущее состояние подборки
ИИ должен понимать, что уже находится в подборке, чтобы не дублировать задачи. В промпт вставляется содержимое `chat['collection_content']`. Если подборка пуста — ИИ видит пометку "(пусто — подборка ещё не создана)".

#### 3. Контекст ученика
Если к чату привязан конкретный ученик (`student_profile_id`), система подгружает его данные из CRM:
- Имя и класс
- Цели обучения (например, "Подготовка к ЕГЭ")
- Последние 10 заметок, оставленных учителем (контекстные и прогресс-заметки)

Это позволяет ИИ адаптировать сложность и тематику задач под конкретного ученика.

#### 4. Поиск по базе знаний (RAG)
Это ключевой этап. Текст запроса пользователя (`user_message`) используется для семантического поиска в базе знаний. Поиск идёт в два потока:

**А. Статьи и правила (`type='rules'`)**
- Запрос превращается в вектор (эмбеддинг) через модель `text-embedding-bge-m3`.
- Идёт поиск по всем статьям базы знаний, у которых есть векторы.
- Вычисляется косинусное сходство между вектором запроса и векторами статей.
- Берутся топ-3 статьи (порог сходства 0.5 по умолчанию), и их текст вставляется в промпт под заголовком "### Правила и методические указания".

**Б. Примеры заданий (`type='example'`)**
- Тот же векторный поиск, но только среди примеров.
- Система находит 15 наиболее релевантных примеров (пул).
- Из этого пула случайным образом выбираются 5 примеров.
- Их содержимое (условие, решение, ответ) вставляется в промпт под заголовком "### Примеры заданий (референс УСЛОВИЙ, не оформления)".

*Важно: и статьи, и примеры векторизуются с учётом тегов, поэтому теги влияют на то, какие материалы найдёт RAG.*

#### 5. Инструкция по HTML-формату и правила работы
В конец системного промпта добавляется жёсткая инструкция о том, как ИИ должен оформлять подборку:
- Использовать только разрешённые CSS-классы (`task-card`, `task-number`, `diagram float-right` и т.д.)
- Не использовать `<script>`, inline-стили или тег `<style>`.
- Формулы писать в LaTeX (`$...$` и `$$...$$`).
- Чертежи оформлять через `data-jsxgraph` с JSON-конфигом.
- Примеры использовать только как референс условий, а не копировать их.
- Обязательно вызывать функцию `update_collection` с полным HTML-содержимым.

#### Итоговая структура
Финальный системный промпт выглядит примерно так:
1. Базовый промпт специализации
2. Текущая подборка
3. Контекст ученика
4. Найденные статьи (RAG)
5. Найденные примеры (RAG)
6. Инструкция по HTML-формату
7. Правила работы

Весь этот текст отправляется в Venice API вместе с историей сообщений чата (`get_messages_for_ai`, последние 20 сообщений) и текущим запросом пользователя. ИИ анализирует весь этот контекст и генерирует ответ, вызывая функцию `update_collection` с готовой HTML-подборкой.

### 8. Стандарты и наработки (UI/UX)
#### Стандарт 1: Markdown-LaTeX-JSXGraph поле
Используется для редактирования статей, задач, тестов, заметок.

Вкладки «Редактор» (textarea) и «Просмотр» (превью).
Функция renderEditorPreview(editorName) в scripts.js.
Поддержка Markdown (marked.js), формул LaTeX (MathJax), чертежей JSXGraph (JSON-блоки), TikZ (CodeCogs API).
Кнопка вставки изображений из галереи с настройками выравнивания.

#### Стандарт 2: Плашки тегов с автокомплитом
Используется для тегирования статей базы знаний и задач.

Поле ввода + контейнер выбранных тегов.
При вводе появляются плашки с подсказками (существующие теги из БД).
Нажатие на плашку добавляет тег, крестик — удаляет.
Скрытое поле keywordsHidden синхронизируется перед сабмитом.
На странице списка — фильтр по тегам (кликабельные плашки).
Тэги участвуют в векторизации статей и примеров в базе данных.


#### Стандарт 3: HTML-LaTeX-JSXGraph поле
Используется для генерации подборок (чат-генератор).

ИИ возвращает HTML с CSS-классами (.task-card, .diagram.float-right и т.д.).
Функция renderEditorPreviewHTML(editorName) в scripts.js.
Безопасный рендер: safeRenderHTML() удаляет <script>, <iframe>, on* атрибуты.
Чертежи через data-jsxgraph атрибут (вместо JSON-блоков Markdown).
MathJax рендерит формулы внутри HTML.

### 9. Особенности кода
Сырые SQL-запросы без ORM
Плейсхолдеры: %s (PostgreSQL)
Получение ID: INSERT ... RETURNING id
Регистронезависимый поиск: ILIKE
Доступ к колонкам: row['column_name'] (RealDictCursor)
Инициализация БД: init_db() при старте, CREATE TABLE IF NOT EXISTS
Векторы: эмбеддинги в JSON, поиск через NumPy cosine_similarity
Рендеринг на фронтенде: safeMarkdown() для Markdown, safeRenderHTML() для HTML

### 10. Деплой и окружение
Деплой на Render. При пуше в main происходит автоматический пересбор.

Переменные окружения:

Переменная	Назначение
DATABASE_URL	Строка подключения к Supabase
SECRET_KEY	Ключ для сессий Flask
VENICE_API_KEY	Ключ Venice.ai API
SUPABASE_KEY	Service Role Key Supabase (для Storage)
SUPABASE_URL	URL проекта Supabase
SUPABASE_STORAGE_BUCKET	Имя бакета (по умолчанию chat-images)
Команды Render:

Build: pip install -r requirements.txt
Start: gunicorn run:app --timeout 300
