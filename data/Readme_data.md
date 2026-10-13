# Папка data/ — старая база данных

Содержит файл SQLite (`.db` или `.sqlite`) из версии проекта на PythonAnywhere.

## Назначение

Эта база — источник данных для миграции в PostgreSQL (Supabase). После миграции папка не нужна.

## Миграция

Скрипт миграции (будет написан отдельно) прочитает данные из SQLite-файла и вставит их в PostgreSQL через `DATABASE_URL`. Порядок миграции важен из-за внешних ключей:

1. `users` → `login_history`
2. `users` → `teacher_profiles`, `student_profiles`
3. `student_profiles` + `users` → `teacher_students`
4. `teacher_students` → `groups`, `group_students`
5. `tasks`, `quiz_questions` → варианты, шаблоны
6. `saved_collections`, `exam_variants`, `quiz_variants` → назначения
7. `lessons`, `transactions`, `notes`

## Безопасность

Файл `.db` исключён из git через `.gitignore` (`*.db`, `*.sqlite`). Не коммитить.
