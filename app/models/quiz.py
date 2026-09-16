import sqlite3
import json
import random
from app.db import get_db

# === НОРМАЛИЗАЦИЯ КЛЮЧЕВЫХ СЛОВ ===

def normalize_keyword(kw):
    if not kw:
        return ''
    return ' '.join(kw.strip().split()).lower()

def normalize_keywords(keywords):
    if not keywords:
        return []
    parts = keywords.split(',')
    normalized = []
    for part in parts:
        kw = normalize_keyword(part)
        if kw:
            normalized.append(kw)
    return normalized


# === БАНК ТЕСТОВЫХ ВОПРОСОВ (CRUD) ===

def get_all_quiz_questions(limit=50, offset=0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT q.id, q.type, q.question, q.options, q.allow_multiple,
                             q.correct_answer, q.case_sensitive, q.acceptable_answers,
                             q.explanation, q.keywords, q.user_id, q.created_at,
                             u.email as author
                      FROM quiz_questions q
                      LEFT JOIN users u ON q.user_id = u.id
                      ORDER BY q.created_at DESC
                      LIMIT ? OFFSET ?''', (limit, offset))
    rows = cursor.fetchall()
    cursor.execute('SELECT COUNT(*) as cnt FROM quiz_questions')
    total = cursor.fetchone()['cnt']
    conn.close()
    return rows, total


def get_quiz_question_by_id(q_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT q.id, q.type, q.question, q.options, q.allow_multiple,
                             q.correct_answer, q.case_sensitive, q.acceptable_answers,
                             q.explanation, q.keywords, q.user_id, q.created_at,
                             u.email as author
                      FROM quiz_questions q
                      LEFT JOIN users u ON q.user_id = u.id
                      WHERE q.id = ?''', (q_id,))
    row = cursor.fetchone()
    conn.close()
    return row


def create_quiz_question(type, question, options=None, allow_multiple=0,
                         correct_answer=None, case_sensitive=0,
                         acceptable_answers=None, explanation=None,
                         keywords=None, user_id=None):
    conn = get_db()
    cursor = conn.cursor()
    # Сериализуем JSON-поля
    if options and isinstance(options, list):
        options = json.dumps(options, ensure_ascii=False)
    if acceptable_answers and isinstance(acceptable_answers, list):
        acceptable_answers = json.dumps(acceptable_answers, ensure_ascii=False)

    cursor.execute('''INSERT INTO quiz_questions
        (type, question, options, allow_multiple, correct_answer,
         case_sensitive, acceptable_answers, explanation, keywords, user_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (type, question, options, allow_multiple, correct_answer,
         case_sensitive, acceptable_answers, explanation, keywords, user_id))
    q_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return q_id


def update_quiz_question(q_id, **kwargs):
    conn = get_db()
    cursor = conn.cursor()

    # Сериализуем JSON-поля если они списки
    if 'options' in kwargs and isinstance(kwargs['options'], list):
        kwargs['options'] = json.dumps(kwargs['options'], ensure_ascii=False)
    if 'acceptable_answers' in kwargs and isinstance(kwargs['acceptable_answers'], list):
        kwargs['acceptable_answers'] = json.dumps(kwargs['acceptable_answers'], ensure_ascii=False)

    allowed_fields = ['type', 'question', 'options', 'allow_multiple',
                      'correct_answer', 'case_sensitive', 'acceptable_answers',
                      'explanation', 'keywords']

    updates = []
    values = []
    for field, value in kwargs.items():
        if field in allowed_fields:
            updates.append(f"{field} = ?")
            values.append(value)

    if updates:
        values.append(q_id)
        sql = f"UPDATE quiz_questions SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(sql, values)
        conn.commit()

    conn.close()


def delete_quiz_question(q_id):
    conn = get_db()
    cursor = conn.cursor()
    # Удаляем из вариантов
    cursor.execute('DELETE FROM quiz_variant_questions WHERE question_id = ?', (q_id,))
    cursor.execute('DELETE FROM quiz_questions WHERE id = ?', (q_id,))
    conn.commit()
    conn.close()


def get_quiz_keywords():
    """Получить все ключевые слова из тестовых вопросов (для автокомплита)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT keywords FROM quiz_questions WHERE keywords IS NOT NULL AND keywords != ''")
    rows = cursor.fetchall()
    conn.close()

    keywords = set()
    for row in rows:
        if row['keywords']:
            parts = row['keywords'].split(',')
            for part in parts:
                kw = part.strip().lower()
                if kw:
                    keywords.add(kw)

    return sorted(list(keywords))


def search_quiz_questions(query, limit=20):
    """Поиск тестовых вопросов по тексту или ключевым словам"""
    conn = get_db()
    cursor = conn.cursor()
    search_pattern = f"%{query}%"
    cursor.execute('''SELECT id, type, question, keywords FROM quiz_questions
                      WHERE question LIKE ? OR keywords LIKE ?
                      ORDER BY created_at DESC LIMIT ?''',
                   (search_pattern, search_pattern, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows


def search_quiz_questions_by_keywords(keywords, exclude_ids=None, limit=50, question_type=None):
    """Поиск тестовых вопросов по ключевым словам с опциональной фильтрацией по типу"""
    conn = get_db()
    cursor = conn.cursor()

    keywords_list = normalize_keywords(keywords)
    if not keywords_list:
        conn.close()
        return []

    sql = "SELECT id, type, question, options, allow_multiple, correct_answer, case_sensitive, acceptable_answers, explanation, keywords FROM quiz_questions"
    conditions = []
    params = []

    if exclude_ids:
        placeholders = ','.join(['?' for _ in exclude_ids])
        conditions.append(f"id NOT IN ({placeholders})")
        params.extend(exclude_ids)

    if conditions:
        sql += " WHERE " + " AND ".join(conditions)

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    result = []
    for row in rows:
        question = dict(row)

        # Фильтрация по типу вопроса
        if question_type and question.get('type') != question_type:
            continue

        question_keywords_normalized = normalize_keywords(question.get('keywords', ''))
        question_lower = (question.get('question', '') or '').lower()

        all_match = True
        for kw in keywords_list:
            kw_in_keywords = any(kw in tk for tk in question_keywords_normalized)
            kw_in_question = kw in question_lower
            if not kw_in_keywords and not kw_in_question:
                all_match = False
                break

        if all_match:
            result.append(question)

    random.shuffle(result)
    return result[:limit]


# === ТЕСТЫ (ВАРИАНТЫ) ===

def create_quiz_variant(user_id, title=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO quiz_variants (user_id, title) VALUES (?, ?)",
                   (user_id, title))
    variant_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return variant_id


def add_question_to_quiz_variant(variant_id, question_id, position, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO quiz_variant_questions
                      (variant_id, question_id, position, keywords) VALUES (?, ?, ?, ?)''',
                   (variant_id, question_id, position, keywords))
    conn.commit()
    conn.close()


def get_quiz_variant(variant_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM quiz_variants WHERE id = ?", (variant_id,))
    variant = cursor.fetchone()
    if not variant:
        conn.close()
        return None

    cursor.execute('''SELECT vq.id as vq_id, vq.question_id, vq.position, vq.keywords,
                             q.type, q.question, q.options, q.allow_multiple,
                             q.correct_answer, q.case_sensitive, q.acceptable_answers,
                             q.explanation, q.keywords as question_keywords
                      FROM quiz_variant_questions vq
                      JOIN quiz_questions q ON vq.question_id = q.id
                      WHERE vq.variant_id = ?
                      ORDER BY vq.position''', (variant_id,))

    questions = []
    for row in cursor.fetchall():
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

        # Десериализуем correct_answer для multiple_choice
        if q.get('type') == 'multiple_choice' and q.get('correct_answer'):
            try:
                q['correct_indices'] = json.loads(q['correct_answer'])
            except:
                q['correct_indices'] = []
        else:
            q['correct_indices'] = []

        questions.append(q)

    conn.close()

    return {
        'id': variant['id'],
        'user_id': variant['user_id'],
        'title': variant['title'],
        'created_at': variant['created_at'],
        'questions': questions
    }


def get_user_quiz_variants(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT v.id, v.title, v.created_at,
                             (SELECT COUNT(*) FROM quiz_variant_questions WHERE variant_id = v.id) as question_count
                      FROM quiz_variants v
                      WHERE v.user_id = ?
                      ORDER BY v.created_at DESC''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def delete_quiz_variant(variant_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM quiz_variants WHERE id = ? AND user_id = ?", (variant_id, user_id))
    if not cursor.fetchone():
        conn.close()
        return False

    cursor.execute("DELETE FROM quiz_variant_questions WHERE variant_id = ?", (variant_id,))
    cursor.execute("DELETE FROM quiz_variants WHERE id = ?", (variant_id,))
    conn.commit()
    conn.close()
    return True


def remove_question_from_quiz_variant(variant_id, vq_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM quiz_variant_questions WHERE id = ? AND variant_id = ?", (vq_id, variant_id))
    conn.commit()
    conn.close()


def update_quiz_variant_title(variant_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE quiz_variants SET title = ? WHERE id = ?", (title, variant_id))
    conn.commit()
    conn.close()


# === РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ ===

def save_quiz_result(variant_id, user_id, answers, score, total):
    """Сохранить результат тестирования"""
    conn = get_db()
    cursor = conn.cursor()
    if isinstance(answers, dict):
        answers = json.dumps(answers, ensure_ascii=False)
    cursor.execute('''INSERT INTO quiz_results
        (variant_id, user_id, answers, score, total)
        VALUES (?, ?, ?, ?, ?)''',
        (variant_id, user_id, answers, score, total))
    conn.commit()
    conn.close()
    return cursor.lastrowid

# === ИЗБРАННЫЕ ВОПРОСЫ ===

def add_question_to_favorites(user_id, question_id):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute('''INSERT INTO favorite_questions (user_id, question_id) VALUES (?, ?)''',
                       (user_id, question_id))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()


def remove_question_from_favorites(user_id, question_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM favorite_questions WHERE user_id = ? AND question_id = ?''',
                   (user_id, question_id))
    conn.commit()
    conn.close()
    return True


def is_question_in_favorites(user_id, question_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id FROM favorite_questions WHERE user_id = ? AND question_id = ?''',
                   (user_id, question_id))
    result = cursor.fetchone()
    conn.close()
    return result is not None


def get_favorite_question_ids(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT question_id FROM favorite_questions WHERE user_id = ?', (user_id,))
    ids = [row['question_id'] for row in cursor.fetchall()]
    conn.close()
    return ids


def get_user_favorite_questions(user_id, limit=100, offset=0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT f.id as fav_id, f.created_at as fav_date,
                             q.id, q.type, q.question, q.options, q.allow_multiple,
                             q.correct_answer, q.case_sensitive, q.acceptable_answers,
                             q.explanation, q.keywords
                      FROM favorite_questions f
                      JOIN quiz_questions q ON f.question_id = q.id
                      WHERE f.user_id = ?
                      ORDER BY f.created_at DESC
                      LIMIT ? OFFSET ?''', (user_id, limit, offset))
    rows = cursor.fetchall()
    cursor.execute('SELECT COUNT(*) as cnt FROM favorite_questions WHERE user_id = ?', (user_id,))
    total = cursor.fetchone()['cnt']
    conn.close()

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
        questions.append(q)
    return questions, total


def search_favorite_questions(user_id, query, limit=50):
    conn = get_db()
    cursor = conn.cursor()
    search_pattern = f'%{query.lower()}%'
    cursor.execute('''SELECT f.id as fav_id, f.created_at as fav_date,
                             q.id, q.type, q.question, q.options, q.allow_multiple,
                             q.correct_answer, q.case_sensitive, q.acceptable_answers,
                             q.explanation, q.keywords
                      FROM favorite_questions f
                      JOIN quiz_questions q ON f.question_id = q.id
                      WHERE f.user_id = ? AND (LOWER(q.question) LIKE ? OR LOWER(q.keywords) LIKE ?)
                      ORDER BY f.created_at DESC LIMIT ?''',
                   (user_id, search_pattern, search_pattern, limit))
    rows = cursor.fetchall()
    conn.close()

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
        questions.append(q)
    return questions


# === ШАБЛОНЫ ТЕСТОВ ===

def create_quiz_template(user_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO quiz_templates (user_id, title) VALUES (?, ?)", (user_id, title))
    template_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return template_id


def add_block_to_quiz_template(template_id, position, count, keywords, question_type='multiple_choice'):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO quiz_template_blocks
                      (template_id, position, count, keywords, question_type) VALUES (?, ?, ?, ?, ?)''',
                   (template_id, position, count, keywords, question_type))
    conn.commit()
    conn.close()


def get_user_quiz_templates(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.id, t.title, t.created_at,
                             (SELECT COUNT(*) FROM quiz_template_blocks WHERE template_id = t.id) as block_count
                      FROM quiz_templates t
                      WHERE t.user_id = ?
                      ORDER BY t.created_at DESC''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_quiz_template(template_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM quiz_templates WHERE id = ?", (template_id,))
    template = cursor.fetchone()
    if not template:
        conn.close()
        return None
    cursor.execute('''SELECT * FROM quiz_template_blocks WHERE template_id = ? ORDER BY position''',
                   (template_id,))
    blocks = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {
        'id': template['id'], 'user_id': template['user_id'],
        'title': template['title'], 'created_at': template['created_at'],
        'blocks': blocks
    }


def delete_quiz_template(template_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM quiz_templates WHERE id = ? AND user_id = ?",
                   (template_id, user_id))
    if not cursor.fetchone():
        conn.close()
        return False
    cursor.execute("DELETE FROM quiz_template_blocks WHERE template_id = ?", (template_id,))
    cursor.execute("DELETE FROM quiz_templates WHERE id = ?", (template_id,))
    conn.commit()
    conn.close()
    return True


def update_quiz_template_title(template_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE quiz_templates SET title = ? WHERE id = ?", (title, template_id))
    conn.commit()
    conn.close()


# === КАТАЛОГ ШАБЛОНОВ ТЕСТОВ ===

def get_catalog_quiz_templates():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, keywords, blocks, created_at FROM catalog_quiz_templates ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    templates = []
    for row in rows:
        t = dict(row)
        try:
            t['block_count'] = len(json.loads(t['blocks'])) if t['blocks'] else 0
        except:
            t['block_count'] = 0
        templates.append(t)
    return templates


def get_catalog_quiz_template_by_id(t_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, keywords, blocks, created_at FROM catalog_quiz_templates WHERE id=?", (t_id,))
    row = cursor.fetchone()
    conn.close()
    return row


def get_catalog_quiz_template_keywords():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT keywords FROM catalog_quiz_templates WHERE keywords IS NOT NULL AND keywords != ''")
    rows = cursor.fetchall()
    conn.close()
    keywords = set()
    for row in rows:
        if row['keywords']:
            parts = [k.strip().lower() for k in row['keywords'].split(',') if k.strip()]
            keywords.update(parts)
    return sorted(list(keywords))

# === НАЗНАЧЕННЫЕ ТЕСТЫ ===

def assign_quiz_to_student(quiz_variant_id, teacher_id, student_profile_id, title=None):
    """Назначить тест ученику"""
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM quiz_variants WHERE id = ?', (quiz_variant_id,))
        q = cursor.fetchone()
        title = q['title'] if q else 'Тест'
    cursor.execute('''SELECT id FROM assigned_quizzes
                      WHERE quiz_variant_id = ? AND student_profile_id = ? AND teacher_user_id = ?''',
                   (quiz_variant_id, student_profile_id, teacher_id))
    if cursor.fetchone():
        conn.close()
        return None
    cursor.execute('''INSERT INTO assigned_quizzes (quiz_variant_id, teacher_user_id, student_profile_id, title)
                      VALUES (?, ?, ?, ?)''', (quiz_variant_id, teacher_id, student_profile_id, title))
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id


def assign_quiz_to_group(quiz_variant_id, teacher_id, group_id, title=None):
    """Назначить тест группе"""
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM quiz_variants WHERE id = ?', (quiz_variant_id,))
        q = cursor.fetchone()
        title = q['title'] if q else 'Тест'
    cursor.execute('''SELECT id FROM assigned_group_quizzes
                      WHERE quiz_variant_id = ? AND group_id = ? AND teacher_user_id = ?''',
                   (quiz_variant_id, group_id, teacher_id))
    if cursor.fetchone():
        conn.close()
        return None
    cursor.execute('''INSERT INTO assigned_group_quizzes (quiz_variant_id, teacher_user_id, group_id, title)
                      VALUES (?, ?, ?, ?)''', (quiz_variant_id, teacher_id, group_id, title))
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id


def get_assigned_quizzes_for_student(student_profile_id, teacher_id):
    """Получить тесты, назначенные ученику конкретным учителем"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT aq.id, aq.quiz_variant_id, aq.title, aq.assigned_date, aq.status, aq.edited_at,
                             qv.title as quiz_title, qv.created_at as quiz_created
                      FROM assigned_quizzes aq
                      JOIN quiz_variants qv ON aq.quiz_variant_id = qv.id
                      WHERE aq.student_profile_id = ? AND aq.teacher_user_id = ?
                      ORDER BY aq.assigned_date DESC''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_assigned_group_quizzes(group_id, teacher_id):
    """Получить тесты, назначенные группе"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT agq.id, agq.quiz_variant_id, agq.title, agq.assigned_date, agq.status, agq.edited_at,
                             qv.title as quiz_title, qv.created_at as quiz_created
                      FROM assigned_group_quizzes agq
                      JOIN quiz_variants qv ON agq.quiz_variant_id = qv.id
                      WHERE agq.group_id = ? AND agq.teacher_user_id = ?
                      ORDER BY agq.assigned_date DESC''', (group_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_all_assigned_quizzes(teacher_id):
    """Все тесты, назначенные учителем"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT aq.id, aq.quiz_variant_id, aq.title, aq.assigned_date, aq.status, aq.edited_at,
                             aq.student_profile_id,
                             ts.display_name as student_name,
                             qv.title as quiz_title
                      FROM assigned_quizzes aq
                      JOIN teacher_students ts ON aq.student_profile_id = ts.student_profile_id AND ts.teacher_user_id = ?
                      JOIN quiz_variants qv ON aq.quiz_variant_id = qv.id
                      WHERE aq.teacher_user_id = ?
                      ORDER BY aq.assigned_date DESC''', (teacher_id, teacher_id))
    student_quizzes = cursor.fetchall()

    cursor.execute('''SELECT agq.id, agq.quiz_variant_id, agq.title, agq.assigned_date, agq.status, agq.edited_at,
                             agq.group_id,
                             g.name as group_name,
                             qv.title as quiz_title
                      FROM assigned_group_quizzes agq
                      JOIN groups g ON agq.group_id = g.id
                      JOIN quiz_variants qv ON agq.quiz_variant_id = qv.id
                      WHERE agq.teacher_user_id = ?
                      ORDER BY agq.assigned_date DESC''', (teacher_id,))
    group_quizzes = cursor.fetchall()
    conn.close()
    return {'students': student_quizzes, 'groups': group_quizzes}


def update_assigned_quiz_edited(assignment_id, teacher_id):
    """Пометить тест как отредактированный"""
    from datetime import datetime
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    cursor.execute('''UPDATE assigned_quizzes SET edited_at = ? WHERE id = ? AND teacher_user_id = ?''',
                   (now, assignment_id, teacher_id))
    conn.commit()
    conn.close()


def update_assigned_group_quiz_edited(assignment_id, teacher_id):
    """Пометить групповой тест как отредактированный"""
    from datetime import datetime
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    cursor.execute('''UPDATE assigned_group_quizzes SET edited_at = ? WHERE id = ? AND teacher_user_id = ?''',
                   (now, assignment_id, teacher_id))
    conn.commit()
    conn.close()


def delete_assigned_quiz(assignment_id, teacher_id):
    """Удалить назначение теста ученику"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM assigned_quizzes WHERE id = ? AND teacher_user_id = ?''',
                   (assignment_id, teacher_id))
    conn.commit()
    conn.close()


def delete_assigned_group_quiz(assignment_id, teacher_id):
    """Удалить назначение теста группе"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM assigned_group_quizzes WHERE id = ? AND teacher_user_id = ?''',
                   (assignment_id, teacher_id))
    conn.commit()
    conn.close()


def get_student_assigned_quizzes(student_profile_id):
    """Все тесты, назначенные ученику (для режима ученика)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT aq.id, aq.quiz_variant_id, aq.title, aq.assigned_date, aq.status, aq.edited_at,
                             aq.teacher_user_id,
                             u.email as teacher_email,
                             tp.display_name as teacher_name,
                             qv.title as quiz_title
                      FROM assigned_quizzes aq
                      JOIN quiz_variants qv ON aq.quiz_variant_id = qv.id
                      JOIN users u ON aq.teacher_user_id = u.id
                      LEFT JOIN teacher_profiles tp ON aq.teacher_user_id = tp.user_id
                      WHERE aq.student_profile_id = ?
                      ORDER BY aq.assigned_date DESC''', (student_profile_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_group_assigned_quizzes_for_student(group_id):
    """Тесты, назначенные группе (для ученика в группе)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT agq.id, agq.quiz_variant_id, agq.title, agq.assigned_date, agq.status, agq.edited_at,
                             agq.teacher_user_id,
                             g.name as group_name,
                             qv.title as quiz_title
                      FROM assigned_group_quizzes agq
                      JOIN quiz_variants qv ON agq.quiz_variant_id = qv.id
                      JOIN groups g ON agq.group_id = g.id
                      WHERE agq.group_id = ?
                      ORDER BY agq.assigned_date DESC''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


# === РАСШИРЕННЫЕ РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ ===

def save_quiz_result_extended(variant_id, user_id, student_profile_id, assigned_quiz_id, answers, score, total):
    """Сохранить результат тестирования с привязкой к назначению"""
    conn = get_db()
    cursor = conn.cursor()
    if isinstance(answers, dict):
        import json
        answers = json.dumps(answers, ensure_ascii=False)
    cursor.execute('''INSERT INTO quiz_results
        (variant_id, user_id, student_profile_id, assigned_quiz_id, answers, score, total)
        VALUES (?, ?, ?, ?, ?, ?, ?)''',
        (variant_id, user_id, student_profile_id, assigned_quiz_id, answers, score, total))
    result_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return result_id

"""
def get_quiz_results_for_assigned(assigned_quiz_id):
    #Получить все результаты для конкретного назначения теста
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT qr.*, sp.name as student_name
                      FROM quiz_results qr
                      LEFT JOIN student_profiles sp ON qr.student_profile_id = sp.id
                      WHERE qr.assigned_quiz_id = ?
                      ORDER BY qr.created_at DESC''', (assigned_quiz_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_quiz_result_detail(result_id):
    #Получить детальный результат тестирования
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT qr.*, sp.name as student_name
                      FROM quiz_results qr
                      LEFT JOIN student_profiles sp ON qr.student_profile_id = sp.id
                      WHERE qr.id = ?''', (result_id,))
    row = cursor.fetchone()
    conn.close()
    return row
"""
