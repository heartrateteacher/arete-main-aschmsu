from app.db import get_db

def save_collection(user_id, title, query, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO saved_collections (user_id, title, query_text, content) VALUES (?, ?, ?, ?)", (user_id, title, query, content))
    collection_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return collection_id

def get_user_collections(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, created_at, content FROM saved_collections WHERE user_id = ? ORDER BY created_at DESC", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_collection(coll_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM saved_collections WHERE id = ?", (coll_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def update_collection(coll_id, title, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE saved_collections SET title=?, content=? WHERE id=?", (title, content, coll_id))
    conn.commit()
    conn.close()

def delete_collection(coll_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM saved_collections WHERE id=?", (coll_id,))
    conn.commit()
    conn.close()

def assign_collection_to_students(teacher_id, collection_id, student_ids, title=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT title, query_text, content FROM saved_collections WHERE id = ?', (collection_id,))
    coll = cursor.fetchone()
    if not coll:
        conn.close()
        return False
    if not title:
        title = coll['title']
    for student_id in student_ids:
        cursor.execute('''SELECT id FROM assigned_materials WHERE collection_id = ? AND student_profile_id = ? AND teacher_user_id = ?''', (collection_id, student_id, teacher_id))
        if cursor.fetchone():
            continue
        cursor.execute('''INSERT INTO assigned_materials (collection_id, teacher_user_id, student_profile_id, title) VALUES (?, ?, ?, ?)''', (collection_id, teacher_id, student_id, title))
    conn.commit()
    conn.close()
    return True

def get_assigned_to_teacher(teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.id, am.collection_id, am.title, am.assigned_date, am.status, ts.display_name as student_name FROM assigned_materials am JOIN teacher_students ts ON am.student_profile_id = ts.student_profile_id WHERE am.teacher_user_id = ? AND ts.teacher_user_id = ? ORDER BY am.assigned_date DESC''', (teacher_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_to_student(student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.id, am.collection_id, am.title, am.assigned_date, am.status, am.teacher_user_id, u.email as teacher_email FROM assigned_materials am JOIN users u ON am.teacher_user_id = u.id WHERE am.student_profile_id = ? ORDER BY am.assigned_date DESC''', (student_profile_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_assigned_by_student_and_teacher(student_profile_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.id, am.collection_id, am.title, am.assigned_date, am.status, sc.content FROM assigned_materials am JOIN saved_collections sc ON am.collection_id = sc.id WHERE am.student_profile_id = ? AND am.teacher_user_id = ? ORDER BY am.assigned_date DESC''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def mark_assigned_viewed(assignment_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE assigned_materials SET status = 'viewed' WHERE id = ? AND student_profile_id = ?''', (assignment_id, student_profile_id))
    conn.commit()
    conn.close()

def get_assigned_to_student_by_teacher(student_profile_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.id, am.collection_id, am.title, am.assigned_date, am.status, sc.content, sc.query_text FROM assigned_materials am JOIN saved_collections sc ON am.collection_id = sc.id WHERE am.student_profile_id = ? AND am.teacher_user_id = ? ORDER BY am.assigned_date DESC''', (student_profile_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def mark_assigned_viewed(assignment_id, student_profile_id):
    """Отметить подборку как просмотренную"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE assigned_materials
                      SET status = 'viewed'
                      WHERE id = ? AND student_profile_id = ?''',
                   (assignment_id, student_profile_id))
    conn.commit()
    conn.close()

def get_assigned_to_student(student_profile_id):
    """Все материалы, назначенные ученику (для режима ученика)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.id, am.collection_id, am.title, am.assigned_date, am.status, am.edited_at,
                             am.teacher_user_id,
                             u.email as teacher_email,
                             tp.display_name as teacher_name,
                             sc.content, sc.query_text
                      FROM assigned_materials am
                      JOIN saved_collections sc ON am.collection_id = sc.id
                      JOIN users u ON am.teacher_user_id = u.id
                      LEFT JOIN teacher_profiles tp ON am.teacher_user_id = tp.user_id
                      WHERE am.student_profile_id = ?
                      ORDER BY am.assigned_date DESC''', (student_profile_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows