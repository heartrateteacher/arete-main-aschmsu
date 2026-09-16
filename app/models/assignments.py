from app.db import get_db

# === НАЗНАЧЕННЫЕ МАТЕРИАЛЫ (дополнения) ===

def get_assigned_materials_by_student(student_profile_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT am.*, sc.title as collection_title, sc.content, sc.query_text
        FROM assigned_materials am
        JOIN saved_collections sc ON am.collection_id = sc.id
        WHERE am.student_profile_id = ? AND am.teacher_user_id = ?
        ORDER BY am.assigned_date DESC
    ''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_materials_by_group(group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT agm.*, sc.title as collection_title, sc.content, sc.query_text
        FROM assigned_group_materials agm
        JOIN saved_collections sc ON agm.collection_id = sc.id
        WHERE agm.group_id = ?
        ORDER BY agm.assigned_date DESC
    ''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_assigned_material(assignment_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assigned_materials WHERE id = ? AND teacher_user_id = ?', (assignment_id, teacher_id))
    conn.commit()
    conn.close()

def delete_assigned_group_material(assignment_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assigned_group_materials WHERE id = ? AND teacher_user_id = ?', (assignment_id, teacher_id))
    conn.commit()
    conn.close()

# === НАЗНАЧЕННЫЕ ПОДБОРКИ ===

def assign_variant_to_student(variant_id, teacher_id, student_profile_id, title=None):
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM exam_variants WHERE id = ?', (variant_id,))
        v = cursor.fetchone()
        title = v['title'] if v else 'Подборка'
    cursor.execute('''
        INSERT INTO assigned_variants (variant_id, teacher_user_id, student_profile_id, title)
        VALUES (?, ?, ?, ?)
    ''', (variant_id, teacher_id, student_profile_id, title))
    conn.commit()
    conn.close()
    return cursor.lastrowid

def assign_variant_to_group(variant_id, teacher_id, group_id, title=None):
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM exam_variants WHERE id = ?', (variant_id,))
        v = cursor.fetchone()
        title = v['title'] if v else 'Подборка'
    cursor.execute('''
        INSERT INTO assigned_group_variants (variant_id, teacher_user_id, group_id, title)
        VALUES (?, ?, ?, ?)
    ''', (variant_id, teacher_id, group_id, title))
    conn.commit()
    conn.close()
    return cursor.lastrowid

def get_assigned_variants_by_student(student_profile_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT av.*, ev.title as variant_title
        FROM assigned_variants av
        JOIN exam_variants ev ON av.variant_id = ev.id
        WHERE av.student_profile_id = ? AND av.teacher_user_id = ?
        ORDER BY av.assigned_date DESC
    ''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_variants_by_group(group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT agv.*, ev.title as variant_title, g.name as group_name
        FROM assigned_group_variants agv
        JOIN exam_variants ev ON agv.variant_id = ev.id
        JOIN groups g ON agv.group_id = g.id
        WHERE agv.group_id = ?
        ORDER BY agv.assigned_date DESC
    ''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_variant(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT av.*, ev.title as variant_title
        FROM assigned_variants av
        JOIN exam_variants ev ON av.variant_id = ev.id
        WHERE av.id = ?
    ''', (assignment_id,))
    row = cursor.fetchone()
    conn.close()
    return row

"""
def get_assigned_group_variant(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT agv.*, ev.title as variant_title, g.name as group_name
        FROM assigned_group_variants agv
        JOIN exam_variants ev ON agv.variant_id = ev.id
        JOIN groups g ON agv.group_id = g.id
        WHERE agv.id = ?
    ''', (assignment_id,))
    row = cursor.fetchone()
    conn.close()
    return row
"""

def delete_assigned_variant(assignment_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assigned_variants WHERE id = ? AND teacher_user_id = ?', (assignment_id, teacher_id))
    conn.commit()
    conn.close()

def delete_assigned_group_variant(assignment_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assigned_group_variants WHERE id = ? AND teacher_user_id = ?', (assignment_id, teacher_id))
    conn.commit()
    conn.close()

def mark_variant_viewed(assignment_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE assigned_variants SET status = ? WHERE id = ? AND student_profile_id = ?', ('viewed', assignment_id, student_profile_id))
    conn.commit()
    conn.close()

# === НАЗНАЧЕННЫЕ ТЕСТЫ ===

def assign_quiz_to_student(quiz_variant_id, teacher_id, student_profile_id, title=None):
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM quiz_variants WHERE id = ?', (quiz_variant_id,))
        v = cursor.fetchone()
        title = v['title'] if v else 'Тест'
    cursor.execute('''
        INSERT INTO assigned_quizzes (quiz_variant_id, teacher_user_id, student_profile_id, title)
        VALUES (?, ?, ?, ?)
    ''', (quiz_variant_id, teacher_id, student_profile_id, title))
    conn.commit()
    conn.close()
    return cursor.lastrowid

def assign_quiz_to_group(quiz_variant_id, teacher_id, group_id, title=None):
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM quiz_variants WHERE id = ?', (quiz_variant_id,))
        v = cursor.fetchone()
        title = v['title'] if v else 'Тест'
    cursor.execute('''
        INSERT INTO assigned_group_quizzes (quiz_variant_id, teacher_user_id, group_id, title)
        VALUES (?, ?, ?, ?)
    ''', (quiz_variant_id, teacher_id, group_id, title))
    conn.commit()
    conn.close()
    return cursor.lastrowid

def get_assigned_quizzes_by_student(student_profile_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT aq.*, qv.title as quiz_title
        FROM assigned_quizzes aq
        JOIN quiz_variants qv ON aq.quiz_variant_id = qv.id
        WHERE aq.student_profile_id = ? AND aq.teacher_user_id = ?
        ORDER BY aq.assigned_date DESC
    ''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_quizzes_by_group(group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT agq.*, qv.title as quiz_title, g.name as group_name
        FROM assigned_group_quizzes agq
        JOIN quiz_variants qv ON agq.quiz_variant_id = qv.id
        JOIN groups g ON agq.group_id = g.id
        WHERE agq.group_id = ?
        ORDER BY agq.assigned_date DESC
    ''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_quiz(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT aq.*, qv.title as quiz_title
        FROM assigned_quizzes aq
        JOIN quiz_variants qv ON aq.quiz_variant_id = qv.id
        WHERE aq.id = ?
    ''', (assignment_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_assigned_group_quiz(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT agq.*, qv.title as quiz_title, g.name as group_name
        FROM assigned_group_quizzes agq
        JOIN quiz_variants qv ON agq.quiz_variant_id = qv.id
        JOIN groups g ON agq.group_id = g.id
        WHERE agq.id = ?
    ''', (assignment_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def delete_assigned_quiz(assignment_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assigned_quizzes WHERE id = ? AND teacher_user_id = ?', (assignment_id, teacher_id))
    conn.commit()
    conn.close()

def delete_assigned_group_quiz(assignment_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assigned_group_quizzes WHERE id = ? AND teacher_user_id = ?', (assignment_id, teacher_id))
    conn.commit()
    conn.close()

def mark_quiz_viewed(assignment_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE assigned_quizzes SET status = ? WHERE id = ? AND student_profile_id = ?', ('viewed', assignment_id, student_profile_id))
    conn.commit()
    conn.close()

# === РЕЗУЛЬТАТЫ ТЕСТОВ ===

def save_quiz_result_detailed(variant_id, user_id, student_profile_id, answers, score, total, assigned_quiz_id=None, assignment_type='individual'):
    import json
    conn = get_db()
    cursor = conn.cursor()
    if isinstance(answers, dict):
        answers = json.dumps(answers, ensure_ascii=False)
    cursor.execute('''
        INSERT INTO quiz_results (variant_id, user_id, student_profile_id, answers, score, total, assigned_quiz_id, assignment_type)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (variant_id, user_id, student_profile_id, answers, score, total, assigned_quiz_id, assignment_type))
    result_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return result_id

def get_quiz_results_for_assignment(assigned_quiz_id, assignment_type='individual'):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT qr.*, sp.name as student_name
        FROM quiz_results qr
        LEFT JOIN student_profiles sp ON qr.student_profile_id = sp.id
        WHERE qr.assigned_quiz_id = ? AND qr.assignment_type = ?
        ORDER BY qr.created_at DESC
    ''', (assigned_quiz_id, assignment_type))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_quiz_result(result_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM quiz_results WHERE id = ?', (result_id,))
    row = cursor.fetchone()
    conn.close()
    return row

# === ДЛЯ СТУДЕНТА: ВСЕ НАЗНАЧЕНИЯ ===

def get_all_assigned_to_student(student_profile_id):
    """Получить все назначения для ученика (от всех учителей)"""
    conn = get_db()
    cursor = conn.cursor()

    # Материалы от учителей
    cursor.execute('''
        SELECT am.*, u.email as teacher_email, ts.display_name as teacher_name
        FROM assigned_materials am
        JOIN users u ON am.teacher_user_id = u.id
        LEFT JOIN teacher_students ts ON ts.teacher_user_id = u.id AND ts.student_profile_id = ?
        WHERE am.student_profile_id = ?
        ORDER BY am.assigned_date DESC
    ''', (student_profile_id, student_profile_id))
    materials = cursor.fetchall()

    # Подборки от учителей
    cursor.execute('''
        SELECT av.*, ev.title as variant_title, u.email as teacher_email, ts.display_name as teacher_name
        FROM assigned_variants av
        JOIN exam_variants ev ON av.variant_id = ev.id
        JOIN users u ON av.teacher_user_id = u.id
        LEFT JOIN teacher_students ts ON ts.teacher_user_id = u.id AND ts.student_profile_id = ?
        WHERE av.student_profile_id = ?
        ORDER BY av.assigned_date DESC
    ''', (student_profile_id, student_profile_id))
    variants = cursor.fetchall()

    # Тесты от учителей
    cursor.execute('''
        SELECT aq.*, qv.title as quiz_title, u.email as teacher_email, ts.display_name as teacher_name
        FROM assigned_quizzes aq
        JOIN quiz_variants qv ON aq.quiz_variant_id = qv.id
        JOIN users u ON aq.teacher_user_id = u.id
        LEFT JOIN teacher_students ts ON ts.teacher_user_id = u.id AND ts.student_profile_id = ?
        WHERE aq.student_profile_id = ?
        ORDER BY aq.assigned_date DESC
    ''', (student_profile_id, student_profile_id))
    quizzes = cursor.fetchall()

    conn.close()
    return materials, variants, quizzes

def get_all_assigned_to_group(group_id):
    """Получить все назначения для группы"""
    conn = get_db()
    cursor = conn.cursor()

    # Материалы группы
    cursor.execute('''
        SELECT agm.*, sc.title as collection_title, g.name as group_name
        FROM assigned_group_materials agm
        JOIN saved_collections sc ON agm.collection_id = sc.id
        JOIN groups g ON agm.group_id = g.id
        WHERE agm.group_id = ?
        ORDER BY agm.assigned_date DESC
    ''', (group_id,))
    materials = cursor.fetchall()

    # Подборки группы
    cursor.execute('''
        SELECT agv.*, ev.title as variant_title, g.name as group_name
        FROM assigned_group_variants agv
        JOIN exam_variants ev ON agv.variant_id = ev.id
        JOIN groups g ON agv.group_id = g.id
        WHERE agv.group_id = ?
        ORDER BY agv.assigned_date DESC
    ''', (group_id,))
    variants = cursor.fetchall()

    # Тесты группы
    cursor.execute('''
        SELECT agq.*, qv.title as quiz_title, g.name as group_name
        FROM assigned_group_quizzes agq
        JOIN quiz_variants qv ON agq.quiz_variant_id = qv.id
        JOIN groups g ON agq.group_id = g.id
        WHERE agq.group_id = ?
        ORDER BY agq.assigned_date DESC
    ''', (group_id,))
    quizzes = cursor.fetchall()

    conn.close()
    return materials, variants, quizzes

def get_assigned_group_variant(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT agv.*, ev.title as variant_title, g.name as group_name
        FROM assigned_group_variants agv
        JOIN exam_variants ev ON agv.variant_id = ev.id
        JOIN groups g ON agv.group_id = g.id
        WHERE agv.id = ?
    ''', (assignment_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def mark_group_variant_viewed(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE assigned_group_variants SET status = ? WHERE id = ?', ('viewed', assignment_id))
    conn.commit()
    conn.close()

def mark_group_quiz_viewed(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE assigned_group_quizzes SET status = ? WHERE id = ?', ('viewed', assignment_id))
    conn.commit()
    conn.close()

def get_quiz_results_for_group_assignment(assigned_group_quiz_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT qr.*, sp.name as student_name, ts.display_name as display_name
        FROM quiz_results qr
        LEFT JOIN student_profiles sp ON qr.student_profile_id = sp.id
        LEFT JOIN teacher_students ts ON ts.student_profile_id = sp.id
        WHERE qr.assigned_quiz_id = ? AND qr.assignment_type = 'group'
        ORDER BY qr.created_at DESC
    ''', (assigned_group_quiz_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_students_in_group(group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT sp.id, ts.display_name as name
        FROM group_students gs
        JOIN student_profiles sp ON gs.student_profile_id = sp.id
        LEFT JOIN teacher_students ts ON ts.student_profile_id = sp.id
        WHERE gs.group_id = ?
    ''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

# === ВИДИМОСТЬ ПОЛЕЙ НАЗНАЧЕНИЙ ===

def save_field_visibility(assignment_type, assignment_id, visibility_settings):
    """
    Сохранить настройки видимости полей для назначения.
    visibility_settings — список словарей:
    [{'position': 1, 'show_task': 1, 'show_hint': 0, 'show_solution': 0, 'show_answer': 0, 'show_explanation': 0}, ...]
    """
    conn = get_db()
    cursor = conn.cursor()

    # Удаляем старые настройки
    cursor.execute('DELETE FROM assignment_field_visibility WHERE assignment_type = ? AND assignment_id = ?',
                   (assignment_type, assignment_id))

    for setting in visibility_settings:
        cursor.execute('''INSERT INTO assignment_field_visibility
                          (assignment_type, assignment_id, task_position, show_task, show_hint, show_solution, show_answer, show_explanation)
                          VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                       (assignment_type, assignment_id, setting['position'],
                        setting.get('show_task', 1), setting.get('show_hint', 0),
                        setting.get('show_solution', 0), setting.get('show_answer', 0),
                        setting.get('show_explanation', 0)))

    conn.commit()
    conn.close()


def get_field_visibility(assignment_type, assignment_id):
    """
    Получить настройки видимости полей для назначения.
    Возвращает словарь: {position: {show_task, show_hint, show_solution, show_answer, show_explanation}}
    Если настроек нет — возвращает None (означает «показывать всё»).
    """
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT task_position, show_task, show_hint, show_solution, show_answer, show_explanation
                      FROM assignment_field_visibility
                      WHERE assignment_type = ? AND assignment_id = ?
                      ORDER BY task_position''',
                   (assignment_type, assignment_id))
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return None

    result = {}
    for row in rows:
        result[row['task_position']] = {
            'show_task': row['show_task'],
            'show_hint': row['show_hint'],
            'show_solution': row['show_solution'],
            'show_answer': row['show_answer'],
            'show_explanation': row['show_explanation']
        }
    return result