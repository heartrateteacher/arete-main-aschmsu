from app.db import get_db
"""
def create_student(teacher_id, name, grade=None, school=None, parent_contact=None, student_contact=None, goals=None, hourly_rate=None, subject=None):
    conn = get_db()
    cursor = conn.cursor()
    pc = parent_contact.strip() if parent_contact and parent_contact.strip() else None
    sc = student_contact.strip() if student_contact and student_contact.strip() else None
    print(f"[DEBUG] create_student: name={name}, pc={pc}, sc={sc}")
    existing_id = None
    if pc or sc:
        if pc and sc:
            cursor.execute('''SELECT DISTINCT student_profile_id FROM teacher_students WHERE parent_contact = %s OR student_contact = %s''', (pc, sc))
        elif pc:
            cursor.execute('''SELECT DISTINCT student_profile_id FROM teacher_students WHERE parent_contact = %s''', (pc,))
        else:
            cursor.execute('''SELECT DISTINCT student_profile_id FROM teacher_students WHERE student_contact = %s''', (sc,))
        row = cursor.fetchone()
        if row:
            existing_id = row['student_profile_id']
            print(f"[DEBUG] Found existing student: {existing_id}")

    if existing_id:
        student_id = existing_id
        print(f"[DEBUG] Using existing profile: {student_id}")
        cursor.execute("UPDATE student_profiles SET status = 'active' WHERE id = %s", (student_id,))
        cursor.execute('''INSERT INTO teacher_students (teacher_user_id, student_profile_id, display_name, grade, school, parent_contact, student_contact, goals, subject, hourly_rate) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)''',
            (teacher_id, student_id, name, grade, school, pc, sc, goals, subject, hourly_rate))
        print(f"[DEBUG] Created teacher_students link for teacher {teacher_id}")
    else:
        cursor.execute('''INSERT INTO student_profiles (name, status) VALUES (%s, 'active') RETURNING id''', (name,))
        student_id = cursor.fetchone()['id']
        print(f"[DEBUG] Created new student_profile: {student_id}")
        cursor.execute('''INSERT INTO teacher_students (teacher_user_id, student_profile_id, display_name, grade, school, parent_contact, student_contact, goals, subject, hourly_rate) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)''',
            (teacher_id, student_id, name, grade, school, pc, sc, goals, subject, hourly_rate))
        print(f"[DEBUG] Created teacher_students link for teacher {teacher_id}")

    conn.commit()
    conn.close()
    return student_id
"""

def reactivate_student(student_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE student_profiles SET status = 'active' WHERE id = %s", (student_id,))
    conn.commit()
    conn.close()

def get_students_by_teacher(teacher_id, status='active'):
    conn = get_db()
    cursor = conn.cursor()
    if status == 'all':
        cursor.execute('''
            SELECT sp.id as id, sp.status, 
                   COALESCE(ts.display_name, sp.name, u.username) as name, 
                   ts.grade, ts.school, ts.subject, ts.hourly_rate 
            FROM teacher_students ts 
            JOIN student_profiles sp ON ts.student_profile_id = sp.id
            LEFT JOIN users u ON sp.user_id = u.id
            WHERE ts.teacher_user_id = %s 
            ORDER BY ts.display_name
        ''', (teacher_id,))
    else:
        cursor.execute('''
            SELECT sp.id as id, sp.status, 
                   COALESCE(ts.display_name, sp.name, u.username) as name, 
                   ts.grade, ts.school, ts.subject, ts.hourly_rate 
            FROM teacher_students ts 
            JOIN student_profiles sp ON ts.student_profile_id = sp.id
            LEFT JOIN users u ON sp.user_id = u.id
            WHERE ts.teacher_user_id = %s AND sp.status = %s 
            ORDER BY ts.display_name
        ''', (teacher_id, status))
    rows = cursor.fetchall()
    print(f"[DEBUG] get_students_by_teacher({teacher_id}): found {len(rows)} students")
    conn.close()
    return rows

def get_student(student_id, teacher_id=None):
    conn = get_db()
    cursor = conn.cursor()
    if teacher_id:
        cursor.execute('''SELECT sp.id, sp.status, sp.user_id, ts.display_name as name, ts.grade, ts.school, ts.parent_contact, ts.student_contact, ts.goals, ts.subject, ts.hourly_rate as teacher_rate, ts.notes as teacher_notes, ts.id as link_id FROM student_profiles sp JOIN teacher_students ts ON sp.id = ts.student_profile_id AND ts.teacher_user_id = %s WHERE sp.id = %s''', (teacher_id, student_id))
    else:
        cursor.execute('SELECT id, status, user_id FROM student_profiles WHERE id = %s', (student_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def update_student(student_id, **kwargs):
    pass

def update_teacher_student_link(teacher_id, student_id, **kwargs):
    conn = get_db()
    cursor = conn.cursor()
    allowed_fields = ['display_name', 'grade', 'school', 'parent_contact', 'student_contact', 'goals', 'subject', 'hourly_rate', 'notes']
    updates = []
    values = []
    for field, value in kwargs.items():
        if field in allowed_fields:
            updates.append(f"{field} = %s")
            values.append(value)
    if updates:
        values.extend([teacher_id, student_id])
        sql = f"UPDATE teacher_students SET {', '.join(updates)} WHERE teacher_user_id = %s AND student_profile_id = %s"
        cursor.execute(sql, values)
        conn.commit()
    conn.close()

def delete_student(student_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute('''DELETE FROM group_students WHERE student_profile_id = %s AND group_id IN (SELECT id FROM groups WHERE teacher_user_id = %s)''', (student_id, teacher_id))
        cursor.execute('''DELETE FROM student_notes WHERE student_profile_id = %s AND teacher_user_id = %s''', (student_id, teacher_id))
        cursor.execute('''DELETE FROM student_progress_notes WHERE student_profile_id = %s AND teacher_user_id = %s''', (student_id, teacher_id))
        cursor.execute('''DELETE FROM teacher_students WHERE teacher_user_id = %s AND student_profile_id = %s''', (teacher_id, student_id))
        cursor.execute('SELECT COUNT(*) as cnt FROM teacher_students WHERE student_profile_id = %s', (student_id,))
        count = cursor.fetchone()['cnt']
        if count == 0:
            cursor.execute("UPDATE student_profiles SET status = 'archived' WHERE id = %s", (student_id,))
        conn.commit()
    except Exception as e:
        print(f"[ERROR] delete_student: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

def get_student_balance(student_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT COALESCE(SUM(amount), 0) as balance FROM transactions WHERE student_profile_id = %s AND teacher_user_id = %s''', (student_id, teacher_id))
    result = cursor.fetchone()
    conn.close()
    if result and result['balance']:
        return int(result['balance'])
    return 0

def find_existing_student(parent_contact=None, student_contact=None):
    if not parent_contact and not student_contact:
        return None
    conn = get_db()
    cursor = conn.cursor()
    if parent_contact and student_contact:
        cursor.execute('''SELECT DISTINCT student_profile_id as id, display_name as name FROM teacher_students WHERE parent_contact = %s OR student_contact = %s LIMIT 1''', (parent_contact, student_contact))
    elif parent_contact:
        cursor.execute('''SELECT DISTINCT student_profile_id as id, display_name as name FROM teacher_students WHERE parent_contact = %s LIMIT 1''', (parent_contact,))
    else:
        cursor.execute('''SELECT DISTINCT student_profile_id as id, display_name as name FROM teacher_students WHERE student_contact = %s LIMIT 1''', (student_contact,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_teachers_by_student(student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT u.id, u.email, tp.display_name, ts.subject, ts.hourly_rate FROM teacher_students ts JOIN users u ON ts.teacher_user_id = u.id LEFT JOIN teacher_profiles tp ON u.id = tp.user_id WHERE ts.student_profile_id = %s''', (student_profile_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_student_profile_by_user(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM student_profiles WHERE user_id = %s', (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row

"""
def create_student_profile_from_user(user_id, name=None, grade=None):
    conn = get_db()
    cursor = conn.cursor()
    if not name:
        cursor.execute('SELECT email FROM users WHERE id = %s', (user_id,))
        user = cursor.fetchone()
        name = user['email'].split('@')[0] if user else 'Ученик'
    cursor.execute('SELECT id FROM student_profiles WHERE user_id = %s', (user_id,))
    existing = cursor.fetchone()
    if existing:
        print(f"[DEBUG] Profile already exists for user {user_id}: {existing['id']}")
        conn.close()
        return existing['id']
    cursor.execute('''INSERT INTO student_profiles (user_id, name, grade, status) VALUES (%s, %s, %s, 'active') RETURNING id''', (user_id, name, grade))
    profile_id = cursor.fetchone()['id']
    print(f"[DEBUG] Created student_profile: {profile_id} for user {user_id}")
    conn.commit()
    conn.close()
    return profile_id
"""

def link_teacher_student(teacher_user_id, student_profile_id, subject=None, hourly_rate=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id FROM teacher_students WHERE teacher_user_id = %s AND student_profile_id = %s''', (teacher_user_id, student_profile_id))
    if cursor.fetchone():
        print(f"[DEBUG] Link already exists: teacher={teacher_user_id}, student={student_profile_id}")
        conn.close()
        return False
    cursor.execute('SELECT name FROM student_profiles WHERE id = %s', (student_profile_id,))
    profile = cursor.fetchone()
    display_name = profile['name'] if profile else 'Ученик'
    cursor.execute('''INSERT INTO teacher_students (teacher_user_id, student_profile_id, display_name, subject, hourly_rate) VALUES (%s, %s, %s, %s, %s)''', (teacher_user_id, student_profile_id, display_name, subject, hourly_rate))
    print(f"[DEBUG] Created link: teacher={teacher_user_id}, student={student_profile_id}, name={display_name}")
    conn.commit()
    conn.close()
    return True

def remove_teacher_student(teacher_user_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM teacher_students WHERE teacher_user_id = %s AND student_profile_id = %s''', (teacher_user_id, student_profile_id))
    conn.commit()
    conn.close()

# --- ЗАМЕТКИ ---
def add_student_note(student_id, teacher_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO student_notes (student_profile_id, teacher_user_id, content) VALUES (%s, %s, %s) RETURNING id''', (student_id, teacher_id, content))
    note_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return note_id

def get_student_notes(student_id, teacher_id, limit=10):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM student_notes WHERE student_profile_id = %s AND teacher_user_id = %s ORDER BY created_at DESC LIMIT %s''', (student_id, teacher_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_all_student_notes(student_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM student_notes WHERE student_profile_id = %s AND teacher_user_id = %s ORDER BY created_at DESC''', (student_id, teacher_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_student_note(note_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM student_notes WHERE id = %s AND teacher_user_id = %s''', (note_id, teacher_id))
    conn.commit()
    conn.close()

def get_student_note_by_id(note_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, content, created_at FROM student_notes WHERE id = %s', (note_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def add_progress_note(student_id, teacher_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO student_progress_notes (student_profile_id, teacher_user_id, content) VALUES (%s, %s, %s) RETURNING id''', (student_id, teacher_id, content))
    note_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return note_id

def get_progress_notes(student_id, teacher_id, limit=20):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM student_progress_notes WHERE student_profile_id = %s AND teacher_user_id = %s ORDER BY created_at DESC LIMIT %s''', (student_id, teacher_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_progress_note_by_id(note_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, content, created_at FROM student_progress_notes WHERE id = %s', (note_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def update_progress_note(note_id, teacher_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE student_progress_notes SET content = %s WHERE id = %s AND teacher_user_id = %s''', (content, note_id, teacher_id))
    conn.commit()
    conn.close()

def delete_progress_note(note_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM student_progress_notes WHERE id = %s AND teacher_user_id = %s''', (note_id, teacher_id))
    conn.commit()
    conn.close()

# --- ЗАМЕТКИ УЧЕНИКА ОБ УЧИТЕЛЕ ---
def add_teacher_note(teacher_id, student_profile_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO teacher_notes (teacher_user_id, student_profile_id, content) VALUES (%s, %s, %s) RETURNING id''', (teacher_id, student_profile_id, content))
    note_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return note_id

def get_teacher_notes(teacher_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM teacher_notes WHERE teacher_user_id = %s AND student_profile_id = %s ORDER BY created_at DESC''', (teacher_id, student_profile_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_teacher_note(note_id, student_profile_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE teacher_notes SET content = %s WHERE id = %s AND student_profile_id = %s''', (content, note_id, student_profile_id))
    conn.commit()
    conn.close()

def delete_teacher_note(note_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM teacher_notes WHERE id = %s AND student_profile_id = %s''', (note_id, student_profile_id))
    conn.commit()
    conn.close()

def get_teacher_card_for_student(teacher_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT u.id, u.email, tp.display_name, tp.phone, tp.default_hourly_rate, tp.notes as teacher_info FROM users u LEFT JOIN teacher_profiles tp ON u.id = tp.user_id WHERE u.id = %s''', (teacher_id,))
    teacher = cursor.fetchone()
    if not teacher:
        conn.close()
        return None
    cursor.execute('''SELECT subject, hourly_rate, notes FROM teacher_students WHERE teacher_user_id = %s AND student_profile_id = %s''', (teacher_id, student_profile_id))
    link = cursor.fetchone()
    conn.close()
    return {
        'id': teacher['id'], 'email': teacher['email'],
        'display_name': teacher['display_name'] or teacher['email'].split('@')[0],
        'phone': teacher['phone'], 'default_hourly_rate': teacher['default_hourly_rate'],
        'teacher_info': teacher['teacher_info'],
        'subject': link['subject'] if link else None,
        'hourly_rate': link['hourly_rate'] if link else None,
        'link_notes': link['notes'] if link else None
    }

def update_student_view_of_teacher(teacher_id, student_profile_id, **kwargs):
    conn = get_db()
    cursor = conn.cursor()
    allowed_fields = ['subject', 'hourly_rate']
    updates = []
    values = []
    for field, value in kwargs.items():
        if field in allowed_fields:
            updates.append(f"{field} = %s")
            values.append(value)
    if updates:
        values.extend([teacher_id, student_profile_id])
        sql = f"UPDATE teacher_students SET {', '.join(updates)} WHERE teacher_user_id = %s AND student_profile_id = %s"
        cursor.execute(sql, values)
        conn.commit()
    conn.close()
