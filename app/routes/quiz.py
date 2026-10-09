import json
from flask import Blueprint, render_template, redirect, request, session, flash
from flask_login import login_required, current_user
from app.models.quiz import (
    get_all_quiz_questions, get_quiz_question_by_id, create_quiz_question,
    update_quiz_question, delete_quiz_question, get_quiz_keywords,
    search_quiz_questions, search_quiz_questions_by_keywords,
    create_quiz_variant, add_question_to_quiz_variant, get_quiz_variant,
    get_user_quiz_variants, delete_quiz_variant, remove_question_from_quiz_variant,
    update_quiz_variant_title, save_quiz_result, normalize_keywords
)
from app.auth import admin_required
from app.db import get_db

from app.models.quiz import (
    # ... существующие импорты ...
    add_question_to_favorites, remove_question_from_favorites,
    is_question_in_favorites, get_favorite_question_ids,
    get_user_favorite_questions, search_favorite_questions,
    create_quiz_template, add_block_to_quiz_template,
    get_user_quiz_templates, get_quiz_template, delete_quiz_template
    )

quiz_bp = Blueprint('quiz', __name__)


# === ПОЛЬЗОВАТЕЛЬ: КОНСТРУКТОР ТЕСТОВ ===

@quiz_bp.route('/quiz-constructor')
@login_required
def quiz_constructor():
    """Страница конструктора тестов"""
    from app.models.variants import get_user_templates
    templates = get_user_templates(current_user.id)
    return render_template('quiz_constructor.html', templates=templates)


@quiz_bp.route('/quiz-constructor/generate', methods=['POST'])
@login_required
def quiz_constructor_generate():
    """Генерация теста из блоков"""
    try:
        data = request.get_json()
        blocks = data.get('blocks', []) if data else []

        if not blocks:
            return {'error': 'Нет блоков'}, 400

        all_questions = []
        warnings = []
        position = 1
        used_question_ids = set()

        for block in blocks:
            count = int(block.get('count', 1))
            keywords = block.get('keywords', '')
            question_type = block.get('question_type', None)  # None = все типы

            if not keywords:
                continue

            questions = search_quiz_questions_by_keywords(
                keywords, exclude_ids=list(used_question_ids), limit=count,
                question_type=question_type
            )

            if len(questions) < count:
                warnings.append({
                    'keywords': keywords,
                    'requested': count,
                    'found': len(questions)
                })

            for q in questions[:count]:
                all_questions.append({
                    'id': q['id'],
                    'position': position,
                    'keywords': keywords
                })
                used_question_ids.add(q['id'])
                position += 1

        session['quiz_preview_ids'] = [q['id'] for q in all_questions]
        session['quiz_preview_keywords'] = {q['id']: q['keywords'] for q in all_questions}
        session['quiz_preview_warnings'] = warnings

        return {
            'success': True,
            'question_count': len(all_questions),
            'warnings': warnings
        }

    except Exception as e:
        print(f"[ERROR] quiz_constructor_generate: {e}")
        import traceback
        traceback.print_exc()
        return {'error': str(e)}, 500


@quiz_bp.route('/quiz-constructor/preview')
@login_required
def quiz_constructor_preview():
    """Предпросмотр теста"""
    question_ids = session.get('quiz_preview_ids', [])
    keywords_map = session.get('quiz_preview_keywords', {})
    warnings = session.get('quiz_preview_warnings', [])

    if not question_ids:
        return redirect('/quiz-constructor')

    # Загружаем полные данные вопросов
    conn = get_db()
    cursor = conn.cursor()
    placeholders = ','.join(['%s' for _ in question_ids])
    cursor.execute(f'''SELECT id, type, question, options, allow_multiple,
                              correct_answer, case_sensitive, acceptable_answers,
                              explanation, keywords
                       FROM quiz_questions
                       WHERE id IN ({placeholders})''', question_ids)
    rows = cursor.fetchall()
    conn.close()

    # Собираем вопросы в нужном порядке
    questions = []
    for q_id in question_ids:
        for row in rows:
            if row['id'] == q_id:
                q = dict(row)
                # Десериализуем JSON-поля
                if q.get('options'):
                    try:
                        q['options'] = json.loads(q['options'])
                    except:
                        q['options'] = []
                else:
                    q['options'] = []

                if q.get('acceptable_answers'):
                    try:
                        q['acceptable_answers'] = json.loads(q['acceptable_answers'])
                    except:
                        q['acceptable_answers'] = []
                else:
                    q['acceptable_answers'] = []

                if q.get('type') == 'multiple_choice' and q.get('correct_answer'):
                    try:
                        q['correct_indices'] = json.loads(q['correct_answer'])
                    except:
                        q['correct_indices'] = []
                else:
                    q['correct_indices'] = []

                q['block_keywords'] = keywords_map.get(q_id, q.get('keywords', ''))
                questions.append(q)
                break

    all_keywords = get_quiz_keywords()

    return render_template('quiz_preview.html',
                          questions=questions,
                          warnings=warnings,
                          all_keywords_json=json.dumps(all_keywords),
                          checking=False)


@quiz_bp.route('/quiz-constructor/check', methods=['POST'])
@login_required
def quiz_check_answers():
    """Проверка ответов теста"""
    question_ids = session.get('quiz_preview_ids', [])
    keywords_map = session.get('quiz_preview_keywords', {})
    warnings = session.get('quiz_preview_warnings', [])

    if not question_ids:
        return redirect('/quiz-constructor')

    # Загружаем вопросы
    conn = get_db()
    cursor = conn.cursor()
    placeholders = ','.join(['%s' for _ in question_ids])
    cursor.execute(f'''SELECT id, type, question, options, allow_multiple,
                              correct_answer, case_sensitive, acceptable_answers,
                              explanation, keywords
                       FROM quiz_questions
                       WHERE id IN ({placeholders})''', question_ids)
    rows = cursor.fetchall()
    conn.close()

    questions = []
    for q_id in question_ids:
        for row in rows:
            if row['id'] == q_id:
                q = dict(row)
                if q.get('options'):
                    try: q['options'] = json.loads(q['options'])
                    except: q['options'] = []
                else: q['options'] = []
                if q.get('acceptable_answers'):
                    try: q['acceptable_answers'] = json.loads(q['acceptable_answers'])
                    except: q['acceptable_answers'] = []
                else: q['acceptable_answers'] = []
                if q.get('type') == 'multiple_choice' and q.get('correct_answer'):
                    try: q['correct_indices'] = json.loads(q['correct_answer'])
                    except: q['correct_indices'] = []
                else: q['correct_indices'] = []
                q['block_keywords'] = keywords_map.get(q_id, q.get('keywords', ''))
                questions.append(q)
                break

    # Проверяем ответы
    results = []
    score = 0
    total = len(questions)

    for i, q in enumerate(questions):
        user_answer = None
        is_correct = False
        correct_display = ''

        if q['type'] == 'multiple_choice':
            if q.get('allow_multiple'):
                selected = request.form.getlist(f'answer_{q["id"]}')
                user_answer = [int(x) for x in selected] if selected else []
                correct_indices = q.get('correct_indices', [])
                is_correct = sorted(user_answer) == sorted(correct_indices)
                correct_display = ', '.join([q['options'][i] for i in correct_indices if i < len(q['options'])])
            else:
                selected = request.form.get(f'answer_{q["id"]}', '')
                user_answer = int(selected) if selected.isdigit() else None
                correct_indices = q.get('correct_indices', [])
                is_correct = user_answer is not None and user_answer in correct_indices
                correct_display = ', '.join([q['options'][i] for i in correct_indices if i < len(q['options'])])

        elif q['type'] == 'string_check':
            user_answer = request.form.get(f'answer_{q["id"]}', '').strip()
            correct = q.get('correct_answer', '').strip()
            case_sensitive = q.get('case_sensitive', 0)

            if case_sensitive:
                is_correct = user_answer == correct
            else:
                is_correct = user_answer.lower() == correct.lower()

            if not is_correct and q.get('acceptable_answers'):
                for acc in q['acceptable_answers']:
                    if case_sensitive:
                        if user_answer == acc.strip():
                            is_correct = True
                            break
                    else:
                        if user_answer.lower() == acc.strip().lower():
                            is_correct = True
                            break

            correct_display = correct
            if q.get('acceptable_answers'):
                correct_display += ' (' + ', '.join(q['acceptable_answers']) + ')'

        if is_correct:
            score += 1

        results.append({
            'question_id': q['id'],
            'user_answer': user_answer,
            'is_correct': is_correct,
            'correct_display': correct_display
        })

    all_keywords = get_quiz_keywords()

    return render_template('quiz_preview.html',
                          questions=questions,
                          warnings=warnings,
                          all_keywords_json=json.dumps(all_keywords),
                          checking=True,
                          results=results,
                          score=score,
                          total=total)


@quiz_bp.route('/quiz-constructor/save', methods=['POST'])
@login_required
def quiz_constructor_save():
    """Сохранение теста"""
    title = request.form.get('title', 'Тест без названия')

    question_ids = session.get('quiz_preview_ids', [])
    keywords_map = session.get('quiz_preview_keywords', {})

    if not question_ids:
        return redirect('/quiz-constructor')

    # Создаём вариант теста
    variant_id = create_quiz_variant(current_user.id, title)

    # Добавляем вопросы
    for position, q_id in enumerate(question_ids, 1):
        keywords = keywords_map.get(q_id, '')
        add_question_to_quiz_variant(variant_id, q_id, position, keywords)

    # Очищаем сессию
    session.pop('quiz_preview_ids', None)
    session.pop('quiz_preview_keywords', None)
    session.pop('quiz_preview_warnings', None)

    return redirect(f'/my/quizzes/{variant_id}')


@quiz_bp.route('/quiz-constructor/remove-question', methods=['POST'])
@login_required
def quiz_constructor_remove_question():
    """Удаление вопроса из превью"""
    try:
        data = request.get_json()
        index = data.get('index', 0)

        question_ids = session.get('quiz_preview_ids', [])
        keywords_map = session.get('quiz_preview_keywords', {})

        if index < len(question_ids):
            q_id = question_ids[index]
            question_ids.pop(index)
            if q_id in keywords_map:
                del keywords_map[q_id]

            session['quiz_preview_ids'] = question_ids
            session['quiz_preview_keywords'] = keywords_map

        return {'success': True}

    except Exception as e:
        print(f"[ERROR] quiz_constructor_remove_question: {e}")
        return {'error': str(e)}, 500


@quiz_bp.route('/quiz-constructor/replace-question', methods=['POST'])
@login_required
def quiz_constructor_replace_question():
    """Замена вопроса на другой с теми же ключевыми словами"""
    try:
        data = request.get_json()
        index = data.get('index', 0)

        question_ids = session.get('quiz_preview_ids', [])
        keywords_map = session.get('quiz_preview_keywords', {})

        if index >= len(question_ids):
            return {'error': 'Индекс вне диапазона'}, 400

        q_id = question_ids[index]
        keywords = keywords_map.get(q_id, '')

        # Ищем замену
        questions = search_quiz_questions_by_keywords(keywords, exclude_ids=question_ids, limit=1)

        if not questions:
            return {'error': 'Нет других вопросов с такими ключевыми словами'}, 400

        new_q = questions[0]
        question_ids[index] = new_q['id']
        keywords_map[new_q['id']] = keywords

        session['quiz_preview_ids'] = question_ids
        session['quiz_preview_keywords'] = keywords_map

        return {'success': True}

    except Exception as e:
        print(f"[ERROR] quiz_constructor_replace_question: {e}")
        return {'error': str(e)}, 500


# === МОИ ТЕСТЫ ===

@quiz_bp.route('/my/quizzes')
@login_required
def my_quizzes():
    """Список сохранённых тестов"""
    variants = get_user_quiz_variants(current_user.id)
    return render_template('my_quizzes.html', variants=variants)


@quiz_bp.route('/my/quizzes/<int:variant_id>')
@login_required
def view_quiz(variant_id):
    """Просмотр сохранённого теста"""
    variant = get_quiz_variant(variant_id)
    if not variant:
        return "Тест не найден", 404

    if variant['user_id'] != current_user.id:
        return "Нет доступа", 403

    all_keywords = get_quiz_keywords()
    favorite_question_ids = get_favorite_question_ids(current_user.id)

    return render_template('view_quiz.html',
                          variant=variant,
                          all_keywords_json=json.dumps(all_keywords),
                          favorite_question_ids=favorite_question_ids)


@quiz_bp.route('/my/quizzes/<int:variant_id>/delete', methods=['POST'])
@login_required
def delete_quiz_variant_route(variant_id):
    """Удаление теста"""
    if delete_quiz_variant(variant_id, current_user.id):
        return redirect('/my/quizzes')
    return "Нет доступа", 403


@quiz_bp.route('/my/quizzes/<int:variant_id>/remove-question/<int:vq_id>', methods=['POST'])
@login_required
def quiz_variant_remove_question(variant_id, vq_id):
    """Удаление вопроса из теста"""
    remove_question_from_quiz_variant(variant_id, vq_id)
    return redirect(f'/my/quizzes/{variant_id}')


@quiz_bp.route('/my/quizzes/<int:variant_id>/replace-question/<int:vq_id>', methods=['POST'])
@login_required
def quiz_variant_replace_question(variant_id, vq_id):
    """Замена вопроса в тесте"""
    variant = get_quiz_variant(variant_id)
    if not variant or variant['user_id'] != current_user.id:
        return "Нет доступа", 403

    # Находим ключевые слова вопроса
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT keywords FROM quiz_variant_questions WHERE id = %s", (vq_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return redirect(f'/my/quizzes/{variant_id}')

    keywords = row['keywords']

    # IDs вопросов в тесте
    used_ids = [q['question_id'] for q in variant['questions']]

    # Ищем замену
    new_questions = search_quiz_questions_by_keywords(keywords, exclude_ids=used_ids, limit=1)

    if new_questions:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE quiz_variant_questions SET question_id = %s WHERE id = %s",
                       (new_questions[0]['id'], vq_id))
        conn.commit()
        conn.close()

    return redirect(f'/my/quizzes/{variant_id}')


@quiz_bp.route('/my/quizzes/<int:variant_id>/title', methods=['POST'])
@login_required
def quiz_variant_update_title(variant_id):
    """Обновление названия теста"""
    title = request.form.get('title', 'Тест без названия')
    update_quiz_variant_title(variant_id, title)
    return redirect(f'/my/quizzes/{variant_id}')


# === API ===

@quiz_bp.route('/api/quiz_keywords')
@login_required
def api_quiz_keywords():
    """API для автокомплита ключевых слов тестов"""
    query = request.args.get('q', '').lower().strip()
    keywords_list = get_quiz_keywords()

    if query:
        filtered = [kw for kw in keywords_list if query in kw]
    else:
        filtered = keywords_list

    return {'keywords': filtered[:50]}


@quiz_bp.route('/api/search-quiz-questions')
@login_required
def api_search_quiz_questions():
    """API для поиска тестовых вопросов"""
    keywords = request.args.get('q', '')
    limit = int(request.args.get('limit', 20))
    exclude = request.args.get('exclude', '')

    exclude_ids = [int(x) for x in exclude.split(',') if x.strip().isdigit()] if exclude else []

    questions = search_quiz_questions_by_keywords(keywords, exclude_ids=exclude_ids, limit=limit)

    return {
        'questions': [{
            'id': q['id'],
            'type': q['type'],
            'question': q['question'][:200] + ('...' if len(q['question']) > 200 else ''),
            'keywords': q.get('keywords', '')
        } for q in questions]
    }


# === АДМИНКА: БАНК ТЕСТОВЫХ ВОПРОСОВ ===

@quiz_bp.route('/admin/quiz-questions')
@login_required
@admin_required
def admin_quiz_questions():
    """Список тестовых вопросов"""
    page = request.args.get('page', 1, type=int)
    query = request.args.get('q', '')
    per_page = 20

    conn = get_db()
    cursor = conn.cursor()

    # Подсчёт общего количества
    if query:
        count_sql = "SELECT COUNT(*) as cnt FROM quiz_questions WHERE LOWER(question) LIKE %s OR LOWER(keywords) LIKE %s"
        cursor.execute(count_sql, (f'%{query.lower()}%', f'%{query.lower()}%'))
    else:
        cursor.execute("SELECT COUNT(*) as cnt FROM quiz_questions")

    total = cursor.fetchone()['cnt']

    # Получаем вопросы
    offset = (page - 1) * per_page

    if query:
        sql = '''SELECT id, type, question, options, allow_multiple, correct_answer,
                        case_sensitive, acceptable_answers, explanation, keywords, created_at
                 FROM quiz_questions
                 WHERE LOWER(question) LIKE %s OR LOWER(keywords) LIKE %s
                 ORDER BY created_at DESC LIMIT %s OFFSET %s'''
        cursor.execute(sql, (f'%{query.lower()}%', f'%{query.lower()}%', per_page, offset))
    else:
        sql = '''SELECT id, type, question, options, allow_multiple, correct_answer,
                        case_sensitive, acceptable_answers, explanation, keywords, created_at
                 FROM quiz_questions ORDER BY created_at DESC LIMIT %s OFFSET %s'''
        cursor.execute(sql, (per_page, offset))

    rows = cursor.fetchall()
    conn.close()

    # Парсим JSON-поля для шаблона
    questions = []
    for row in rows:
        q = dict(row)
        if q.get('options'):
            try:
                q['options'] = json.loads(q['options'])
            except:
                q['options'] = []
        else:
            q['options'] = []

        if q.get('type') == 'multiple_choice' and q.get('correct_answer'):
            try:
                q['correct_indices'] = json.loads(q['correct_answer'])
            except:
                q['correct_indices'] = []
        else:
            q['correct_indices'] = []

        if q.get('acceptable_answers'):
            try:
                q['acceptable_answers'] = json.loads(q['acceptable_answers'])
            except:
                q['acceptable_answers'] = []
        else:
            q['acceptable_answers'] = []

        questions.append(q)

    total_pages = (total + per_page - 1) // per_page

    return render_template('admin_quiz_questions.html',
                          questions=questions,
                          total=total,
                          page=page,
                          total_pages=total_pages,
                          query=query)

@quiz_bp.route('/admin/quiz-questions/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_quiz_question_route():
    """Добавление тестового вопроса"""
    if request.method == 'POST':
        q_type = request.form.get('type', 'multiple_choice')
        question = request.form.get('question')
        explanation = request.form.get('explanation')
        keywords = request.form.get('keywords')

        if not question or not question.strip():
            return "Ошибка: вопрос обязателен", 400

        # Нормализуем ключевые слова
        if keywords:
            keywords = ', '.join([k.strip() for k in keywords.split(',') if k.strip()])

        if q_type == 'multiple_choice':
            # Собираем варианты ответа
            options = []
            for i in range(10):  # Максимум 10 вариантов
                opt = request.form.get(f'option_{i}', '').strip()
                if opt:
                    options.append(opt)

            # Определяем правильные ответы
            allow_multiple = int(request.form.get('allow_multiple', 0))
            correct_indices = []

            if allow_multiple:
                for i in range(len(options)):
                    if request.form.get(f'correct_{i}'):
                        correct_indices.append(i)
            else:
                correct_str = request.form.get('correct_single', '')
                if correct_str.isdigit():
                    correct_indices.append(int(correct_str))

            create_quiz_question(
                type=q_type,
                question=question.strip(),
                options=options,
                allow_multiple=allow_multiple,
                correct_answer=json.dumps(correct_indices),
                explanation=explanation.strip() if explanation else None,
                keywords=keywords if keywords else None,
                user_id=current_user.id
            )

        elif q_type == 'string_check':
            correct_answer = request.form.get('correct_answer', '').strip()
            case_sensitive = int(request.form.get('case_sensitive', 0))

            # Допустимые ответы
            acceptable = []
            for i in range(5):  # Максимум 5 допустимых ответов
                acc = request.form.get(f'acceptable_{i}', '').strip()
                if acc:
                    acceptable.append(acc)

            create_quiz_question(
                type=q_type,
                question=question.strip(),
                correct_answer=correct_answer,
                case_sensitive=case_sensitive,
                acceptable_answers=acceptable if acceptable else None,
                explanation=explanation.strip() if explanation else None,
                keywords=keywords if keywords else None,
                user_id=current_user.id
            )

        return redirect('/admin/quiz-questions')

    return render_template('edit_quiz_question.html', question=None)


@quiz_bp.route('/admin/quiz-questions/edit/<int:q_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_quiz_question_route(q_id):
    """Редактирование тестового вопроса"""
    question = get_quiz_question_by_id(q_id)
    if not question:
        return "Вопрос не найден", 404

    if request.method == 'POST':
        q_type = request.form.get('type', 'multiple_choice')
        question_text = request.form.get('question')
        explanation = request.form.get('explanation')
        keywords = request.form.get('keywords')

        if not question_text or not question_text.strip():
            return "Ошибка: вопрос обязателен", 400

        if keywords:
            keywords = ', '.join([k.strip() for k in keywords.split(',') if k.strip()])

        if q_type == 'multiple_choice':
            options = []
            for i in range(10):
                opt = request.form.get(f'option_{i}', '').strip()
                if opt:
                    options.append(opt)

            allow_multiple = int(request.form.get('allow_multiple', 0))
            correct_indices = []

            if allow_multiple:
                for i in range(len(options)):
                    if request.form.get(f'correct_{i}'):
                        correct_indices.append(i)
            else:
                correct_str = request.form.get('correct_single', '')
                if correct_str.isdigit():
                    correct_indices.append(int(correct_str))

            update_quiz_question(q_id,
                type=q_type,
                question=question_text.strip(),
                options=options,
                allow_multiple=allow_multiple,
                correct_answer=json.dumps(correct_indices),
                explanation=explanation.strip() if explanation else None,
                keywords=keywords if keywords else None
            )

        elif q_type == 'string_check':
            correct_answer = request.form.get('correct_answer', '').strip()
            case_sensitive = int(request.form.get('case_sensitive', 0))

            acceptable = []
            for i in range(5):
                acc = request.form.get(f'acceptable_{i}', '').strip()
                if acc:
                    acceptable.append(acc)

            update_quiz_question(q_id,
                type=q_type,
                question=question_text.strip(),
                correct_answer=correct_answer,
                case_sensitive=case_sensitive,
                acceptable_answers=acceptable if acceptable else None,
                explanation=explanation.strip() if explanation else None,
                keywords=keywords if keywords else None
            )

        return redirect('/admin/quiz-questions')

    # Подготавливаем данные для шаблона
    q = dict(question)
    if q.get('options'):
        try:
            q['options'] = json.loads(q['options'])
        except:
            q['options'] = []
    else:
        q['options'] = []

    if q.get('acceptable_answers'):
        try:
            q['acceptable_answers'] = json.loads(q['acceptable_answers'])
        except:
            q['acceptable_answers'] = []
    else:
        q['acceptable_answers'] = []

    if q.get('type') == 'multiple_choice' and q.get('correct_answer'):
        try:
            q['correct_indices'] = json.loads(q['correct_answer'])
        except:
            q['correct_indices'] = []
    else:
        q['correct_indices'] = []

    return render_template('edit_quiz_question.html', question=q)


@quiz_bp.route('/admin/quiz-questions/delete/<int:q_id>', methods=['POST'])
@login_required
@admin_required
def delete_quiz_question_route(q_id):
    """Удаление тестового вопроса"""
    delete_quiz_question(q_id)
    return redirect('/admin/quiz-questions')

# === ИЗБРАННЫЕ ВОПРОСЫ ===

@quiz_bp.route('/favorites/toggle-question/<int:question_id>', methods=['POST'])
@login_required
def toggle_favorite_question(question_id):
    try:
        if is_question_in_favorites(current_user.id, question_id):
            remove_question_from_favorites(current_user.id, question_id)
            return {'status': 'removed', 'in_favorites': False}
        else:
            add_question_to_favorites(current_user.id, question_id)
            return {'status': 'added', 'in_favorites': True}
    except Exception as e:
        return {'error': str(e)}, 500


@quiz_bp.route('/favorites/question-status/<int:question_id>')
@login_required
def favorite_question_status(question_id):
    in_fav = is_question_in_favorites(current_user.id, question_id)
    return {'in_favorites': in_fav}


@quiz_bp.route('/favorites/batch-question-status', methods=['POST'])
@login_required
def batch_favorite_question_status():
    try:
        data = request.get_json()
        if not data:
            return {'favorites': []}
        question_ids = data.get('question_ids', [])
        fav_ids = get_favorite_question_ids(current_user.id)
        return {'favorites': [qid for qid in question_ids if qid in fav_ids]}
    except Exception:
        return {'favorites': []}


@quiz_bp.route('/my/favorite-questions')
@login_required
def my_favorite_questions():
    page = request.args.get('page', 1, type=int)
    query = request.args.get('q', '')
    if query:
        questions = search_favorite_questions(current_user.id, query)
        total = len(questions)
    else:
        questions, total = get_user_favorite_questions(current_user.id)
    return render_template('my_favorite_questions.html', questions=questions, total=total, query=query)


# === ШАБЛОНЫ ТЕСТОВ ===

@quiz_bp.route('/quiz-constructor/save-template', methods=['POST'])
@login_required
def quiz_save_template():
    blocks_data = request.form.get('blocks')
    title = request.form.get('title', 'Шаблон теста')
    try:
        blocks = json.loads(blocks_data) if blocks_data else []
    except json.JSONDecodeError:
        return {'error': 'Ошибка данных'}, 400

    template_id = create_quiz_template(current_user.id, title)
    for pos, block in enumerate(blocks, 1):
        add_block_to_quiz_template(
            template_id, pos,
            block.get('count', 1),
            block.get('keywords', ''),
            block.get('question_type', 'multiple_choice')
        )
    return {'success': True, 'template_id': template_id}


@quiz_bp.route('/my/quiz-templates')
@login_required
def my_quiz_templates():
    templates = get_user_quiz_templates(current_user.id)
    return render_template('my_quiz_templates.html', templates=templates)


@quiz_bp.route('/my/quiz-templates/<int:template_id>/use')
@login_required
def use_quiz_template(template_id):
    template = get_quiz_template(template_id)
    if not template or template['user_id'] != current_user.id:
        return "Шаблон не найден", 404
    blocks = [{'count': b['count'], 'keywords': b['keywords'], 'question_type': b.get('question_type', 'multiple_choice')} for b in template['blocks']]
    return render_template('quiz_constructor.html',
                          templates=get_user_quiz_templates(current_user.id),
                          template_id=template_id,
                          template_title=template['title'],
                          template_blocks=json.dumps(blocks))


@quiz_bp.route('/my/quiz-templates/<int:template_id>/delete', methods=['POST'])
@login_required
def delete_quiz_template_route(template_id):
    if delete_quiz_template(template_id, current_user.id):
        return redirect('/my/quiz-templates')
    return "Нет доступа", 403
