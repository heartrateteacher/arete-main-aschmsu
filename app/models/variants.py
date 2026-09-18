from app.db import get_db

def create_variant(user_id, title=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO exam_variants (user_id, title) VALUES (%s, %s) RETURNING id", (user_id, title))
    variant_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return variant_id

def add_task_to_variant(variant_id, task_id, position, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO exam_variant_tasks (variant_id, task_id, position, keywords) VALUES (%s, %s, %s, %s)''', (variant_id, task_id, position, keywords))
    conn.commit()
    conn.close()

def get_variant(variant_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM exam_variants WHERE id = %s", (variant_id,))
    variant = cursor.fetchone()
    if not variant:
        conn.close()
        return None

    cursor.execute('''SELECT evt.id as vt_id, evt.task_id, evt.position, evt.keywords, t.condition, t.hint, t.solution, t.answer, t.keywords as task_keywords FROM exam_variant_tasks evt JOIN tasks t ON evt.task_id = t.id WHERE evt.variant_id = %s ORDER BY evt.position''', (variant_id,))
    tasks = []
    for row in cursor.fetchall():
        tasks.append({
            'vt_id': row['vt_id'], 'task_id': row['task_id'], 'position': row['position'],
            'keywords': row['keywords'], 'condition': row['condition'], 'hint': row['hint'],
            'solution': row['solution'], 'answer': row['answer'], 'task_keywords': row['task_keywords']
        })
    conn.close()
    return {
        'id': variant['id'], 'user_id': variant['user_id'], 'title': variant['title'],
        'created_at': variant['created_at'], 'tasks': tasks
    }

def get_user_variants(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT v.id, v.title, v.created_at, (SELECT COUNT(*) FROM exam_variant_tasks WHERE variant_id = v.id) as task_count FROM exam_variants v WHERE v.user_id = %s ORDER BY v.created_at DESC''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_variant(variant_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM exam_variants WHERE id = %s AND user_id = %s", (variant_id, user_id))
    if not cursor.fetchone():
        conn.close()
        return False
    cursor.execute("DELETE FROM exam_variant_tasks WHERE variant_id = %s", (variant_id,))
    cursor.execute("DELETE FROM exam_variants WHERE id = %s", (variant_id,))
    conn.commit()
    conn.close()
    return True

def remove_task_from_variant(variant_id, vt_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM exam_variant_tasks WHERE id = %s AND variant_id = %s", (vt_id, variant_id))
    conn.commit()
    conn.close()

def update_variant_title(variant_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE exam_variants SET title = %s WHERE id = %s", (title, variant_id))
    conn.commit()
    conn.close()

# --- ШАБЛОНЫ ---

def create_template(user_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO exam_templates (user_id, title) VALUES (%s, %s) RETURNING id", (user_id, title))
    template_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return template_id

def add_block_to_template(template_id, position, count, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO exam_template_blocks (template_id, position, count, keywords) VALUES (%s, %s, %s, %s)''', (template_id, position, count, keywords))
    conn.commit()
    conn.close()

def get_user_templates(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.id, t.title, t.created_at, (SELECT COUNT(*) FROM exam_template_blocks WHERE template_id = t.id) as block_count FROM exam_templates t WHERE t.user_id = %s ORDER BY t.created_at DESC''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_template(template_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM exam_templates WHERE id = %s", (template_id,))
    template = cursor.fetchone()
    if not template:
        conn.close()
        return None
    cursor.execute('''SELECT * FROM exam_template_blocks WHERE template_id = %s ORDER BY position''', (template_id,))
    blocks = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {
        'id': template['id'], 'user_id': template['user_id'], 'title': template['title'],
        'created_at': template['created_at'], 'blocks': blocks
    }

def delete_template(template_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM exam_templates WHERE id = %s AND user_id = %s", (template_id, user_id))
    if not cursor.fetchone():
        conn.close()
        return False
    cursor.execute("DELETE FROM exam_template_blocks WHERE template_id = %s", (template_id,))
    cursor.execute("DELETE FROM exam_templates WHERE id = %s", (template_id,))
    conn.commit()
    conn.close()
    return True

# === НАЗНАЧЕННЫЕ ПОДБОРКИ ===

def assign_variant_to_student(variant_id, teacher_id, student_profile_id, title=None):
    """Назначить подборку ученику"""
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM exam_variants WHERE id = %s', (variant_id,))
        v = cursor.fetchone()
        title = v['title'] if v else 'Подборка'
    cursor.execute('''SELECT id FROM assigned_variants
                      WHERE variant_id = %s AND student_profile_id = %s AND teacher_user_id = %s''',
                   (variant_id, student_profile_id, teacher_id))
    if cursor.fetchone():
        conn.close()
        return None
    cursor.execute('''INSERT INTO assigned_variants (variant_id, teacher_user_id, student_profile_id, title)
                      VALUES (%s, %s, %s, %s) RETURNING id''', (variant_id, teacher_id, student_profile_id, title))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id


def assign_variant_to_group(variant_id, teacher_id, group_id, title=None):
    """Назначить подборку группе"""
    conn = get_db()
    cursor = conn.cursor()
    if not title:
        cursor.execute('SELECT title FROM exam_variants WHERE id = %s', (variant_id,))
        v = cursor.fetchone()
        title = v['title'] if v else 'Подборка'
    cursor.execute('''SELECT id FROM assigned_group_variants
                      WHERE variant_id = %s AND group_id = %s AND teacher_user_id = %s''',
                   (variant_id, group_id, teacher_id))
    if cursor.fetchone():
        conn.close()
        return None
    cursor.execute('''INSERT INTO assigned_group_variants (variant_id, teacher_user_id, group_id, title)
                      VALUES (%s, %s, %s, %s) RETURNING id''', (variant_id, teacher_id, group_id, title))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id


def get_assigned_variants_for_student(student_profile_id, teacher_id):
    """Получить подборки, назначенные ученику конкретным учителем"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT av.id, av.variant_id, av.title, av.assigned_date, av.status, av.edited_at,
                             v.title as variant_title, v.created_at as variant_created
                      FROM assigned_variants av
                      JOIN exam_variants v ON av.variant_id = v.id
                      WHERE av.student_profile_id = %s AND av.teacher_user_id = %s
                      ORDER BY av.assigned_date DESC''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_assigned_group_variants(group_id, teacher_id):
    """Получить подборки, назначенные группе"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT agv.id, agv.variant_id, agv.title, agv.assigned_date, agv.status, agv.edited_at,
                             v.title as variant_title, v.created_at as variant_created
                      FROM assigned_group_variants agv
                      JOIN exam_variants v ON agv.variant_id = v.id
                      WHERE agv.group_id = %s AND agv.teacher_user_id = %s
                      ORDER BY agv.assigned_date DESC''', (group_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_all_assigned_variants(teacher_id):
    """Все подборки, назначенные учителем (для дашборда)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT av.id, av.variant_id, av.title, av.assigned_date, av.status, av.edited_at,
                             av.student_profile_id,
                             ts.display_name as student_name,
                             v.title as variant_title
                      FROM assigned_variants av
                      JOIN teacher_students ts ON av.student_profile_id = ts.student_profile_id AND ts.teacher_user_id = %s
                      JOIN exam_variants v ON av.variant_id = v.id
                      WHERE av.teacher_user_id = %s
                      ORDER BY av.assigned_date DESC''', (teacher_id, teacher_id))
    student_variants = cursor.fetchall()

    cursor.execute('''SELECT agv.id, agv.variant_id, agv.title, agv.assigned_date, agv.status, agv.edited_at,
                             agv.group_id,
                             g.name as group_name,
                             v.title as variant_title
                      FROM assigned_group_variants agv
                      JOIN groups g ON agv.group_id = g.id
                      JOIN exam_variants v ON agv.variant_id = v.id
                      WHERE agv.teacher_user_id = %s
                      ORDER BY agv.assigned_date DESC''', (teacher_id,))
    group_variants = cursor.fetchall()
    conn.close()
    return {'students': student_variants, 'groups': group_variants}


def update_assigned_variant_edited(assignment_id, teacher_id):
    """Пометить подборку как отредактированную"""
    from datetime import datetime
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    cursor.execute('''UPDATE assigned_variants SET edited_at = %s WHERE id = %s AND teacher_user_id = %s''',
                   (now, assignment_id, teacher_id))
    conn.commit()
    conn.close()


def update_assigned_group_variant_edited(assignment_id, teacher_id):
    """Пометить групповую подборку как отредактированную"""
    from datetime import datetime
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    cursor.execute('''UPDATE assigned_group_variants SET edited_at = %s WHERE id = %s AND teacher_user_id = %s''',
                   (now, assignment_id, teacher_id))
    conn.commit()
    conn.close()


def delete_assigned_variant(assignment_id, teacher_id):
    """Удалить назначение подборки ученику"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM assigned_variants WHERE id = %s AND teacher_user_id = %s''',
                   (assignment_id, teacher_id))
    conn.commit()
    conn.close()


def delete_assigned_group_variant(assignment_id, teacher_id):
    """Удалить назначение подборки группе"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM assigned_group_variants WHERE id = %s AND teacher_user_id = %s''',
                   (assignment_id, teacher_id))
    conn.commit()
    conn.close()


def get_student_assigned_variants(student_profile_id):
    """Все подборки, назначенные ученику (для режима ученика)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT av.id, av.variant_id, av.title, av.assigned_date, av.status, av.edited_at,
                             av.teacher_user_id,
                             u.email as teacher_email,
                             tp.display_name as teacher_name,
                             v.title as variant_title
                      FROM assigned_variants av
                      JOIN exam_variants v ON av.variant_id = v.id
                      JOIN users u ON av.teacher_user_id = u.id
                      LEFT JOIN teacher_profiles tp ON av.teacher_user_id = tp.user_id
                      WHERE av.student_profile_id = %s
                      ORDER BY av.assigned_date DESC''', (student_profile_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_group_assigned_variants_for_student(group_id):
    """Подборки, назначенные группе (для ученика в группе)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT agv.id, agv.variant_id, agv.title, agv.assigned_date, agv.status, agv.edited_at,
                             agv.teacher_user_id,
                             g.name as group_name,
                             v.title as variant_title
                      FROM assigned_group_variants agv
                      JOIN exam_variants v ON agv.variant_id = v.id
                      JOIN groups g ON agv.group_id = g.id
                      WHERE agv.group_id = %s
                      ORDER BY agv.assigned_date DESC''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows
