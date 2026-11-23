from app.db import get_db

def create_group(teacher_id, name, subject=None, hourly_rate=None, notes=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO groups (teacher_user_id, name, subject, hourly_rate, notes) VALUES (%s, %s, %s, %s, %s) RETURNING id''', (teacher_id, name, subject, hourly_rate, notes))
    group_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return group_id

def get_groups_by_teacher(teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT g.id, g.name, g.subject, g.hourly_rate, (SELECT COUNT(*) FROM group_students WHERE group_id = g.id) as student_count FROM groups g WHERE g.teacher_user_id = %s ORDER BY g.name''', (teacher_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_group(group_id, teacher_id=None):
    conn = get_db()
    cursor = conn.cursor()
    if teacher_id:
        cursor.execute('''SELECT * FROM groups WHERE id = %s AND teacher_user_id = %s''', (group_id, teacher_id))
    else:
        cursor.execute('SELECT * FROM groups WHERE id = %s', (group_id,))
    group = cursor.fetchone()
    conn.close()
    return group

def update_group(group_id, teacher_id, **kwargs):
    conn = get_db()
    cursor = conn.cursor()
    allowed_fields = ['name', 'subject', 'hourly_rate', 'notes']
    updates = []
    values = []
    for field, value in kwargs.items():
        if field in allowed_fields:
            updates.append(f"{field} = %s")
            values.append(value)
    if updates:
        values.extend([group_id, teacher_id])
        cursor.execute(f"UPDATE groups SET {', '.join(updates)} WHERE id = %s AND teacher_user_id = %s", values)
        conn.commit()
    conn.close()

def delete_group(group_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM groups WHERE id = %s AND teacher_user_id = %s', (group_id, teacher_id))
    if not cursor.fetchone():
        conn.close()
        return False
    cursor.execute('DELETE FROM group_students WHERE group_id = %s', (group_id,))
    cursor.execute('DELETE FROM group_notes WHERE group_id = %s', (group_id,))
    cursor.execute('DELETE FROM group_progress_notes WHERE group_id = %s', (group_id,))
    cursor.execute('DELETE FROM group_lessons WHERE group_id = %s', (group_id,))
    cursor.execute('DELETE FROM assigned_group_materials WHERE group_id = %s', (group_id,))
    cursor.execute('DELETE FROM student_group_notes WHERE group_id = %s', (group_id,))
    cursor.execute('DELETE FROM groups WHERE id = %s', (group_id,))
    conn.commit()
    conn.close()
    return True

def add_student_to_group(group_id, student_profile_id, hourly_rate=None):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute('''INSERT INTO group_students (group_id, student_profile_id, hourly_rate) VALUES (%s, %s, %s)''', (group_id, student_profile_id, hourly_rate))
        conn.commit()
        conn.close()
        return True
    except Exception:
        conn.rollback()
        conn.close()
        return False

def remove_student_from_group(group_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM group_students WHERE group_id = %s AND student_profile_id = %s', (group_id, student_profile_id))
    conn.commit()
    conn.close()

def get_group_students(group_id, teacher_id=None):
    conn = get_db()
    cursor = conn.cursor()
    if teacher_id:
        cursor.execute('''
            SELECT sp.id, 
                   COALESCE(ts.display_name, sp.name, u.username) as name, 
                   ts.hourly_rate as individual_rate, 
                   gs.hourly_rate as group_rate, 
                   gs.joined_at 
            FROM group_students gs 
            JOIN student_profiles sp ON gs.student_profile_id = sp.id 
            LEFT JOIN teacher_students ts ON sp.id = ts.student_profile_id AND ts.teacher_user_id = %s 
            LEFT JOIN users u ON sp.user_id = u.id
            WHERE gs.group_id = %s
        ''', (teacher_id, group_id))
    else:
        cursor.execute('''
            SELECT sp.id, 
                   COALESCE(ts.display_name, sp.name, u.username) as name, 
                   ts.hourly_rate as individual_rate, 
                   gs.hourly_rate as group_rate, 
                   gs.joined_at 
            FROM group_students gs 
            JOIN student_profiles sp ON gs.student_profile_id = sp.id 
            LEFT JOIN teacher_students ts ON sp.id = ts.student_profile_id 
            LEFT JOIN users u ON sp.user_id = u.id
            WHERE gs.group_id = %s
        ''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_student_group_rate(group_id, student_profile_id, hourly_rate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE group_students SET hourly_rate = %s WHERE group_id = %s AND student_profile_id = %s''', (hourly_rate, group_id, student_profile_id))
    conn.commit()
    conn.close()

def create_group_lesson(group_id, teacher_id, date, time=None, duration=60, topic=None, content=None):
    conn = get_db()
    cursor = conn.cursor()
    datetime_str = f"{date} {time}" if time else date
    cursor.execute('SELECT hourly_rate FROM groups WHERE id = %s', (group_id,))
    group = cursor.fetchone()
    base_rate = group['hourly_rate'] if group and group['hourly_rate'] else 0
    cursor.execute('''INSERT INTO group_lessons (group_id, teacher_user_id, date, duration, topic, content) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id''', (group_id, teacher_id, datetime_str, duration, topic, content))
    lesson_id = cursor.fetchone()['id']
    cursor.execute('SELECT student_profile_id, hourly_rate FROM group_students WHERE group_id = %s', (group_id,))
    students = cursor.fetchall()
    for student in students:
        rate = student['hourly_rate'] if student['hourly_rate'] else base_rate
        cursor.execute('''INSERT INTO group_lesson_attendance (group_lesson_id, student_profile_id, attended, paid) VALUES (%s, %s, 1, %s)''', (lesson_id, student['student_profile_id'], rate))
        if rate and rate > 0:
            cursor.execute('''INSERT INTO transactions (student_profile_id, teacher_user_id, amount, trans_type, description, lesson_id) VALUES (%s, %s, %s, 'group_lesson', %s, %s)''', (student['student_profile_id'], teacher_id, -rate, f'Групповое занятие: {topic or "Без темы"}', lesson_id))
    conn.commit()
    conn.close()
    return lesson_id

def get_group_lessons(group_id, limit=20):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, date, topic, duration, created_at FROM group_lessons WHERE group_id = %s ORDER BY date DESC LIMIT %s''', (group_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_group_lesson(lesson_id, teacher_id=None):
    conn = get_db()
    cursor = conn.cursor()
    if teacher_id:
        cursor.execute('''SELECT gl.*, g.name as group_name FROM group_lessons gl JOIN groups g ON gl.group_id = g.id WHERE gl.id = %s AND gl.teacher_user_id = %s''', (lesson_id, teacher_id))
    else:
        cursor.execute('''SELECT gl.*, g.name as group_name FROM group_lessons gl JOIN groups g ON gl.group_id = g.id WHERE gl.id = %s''', (lesson_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_lesson_attendance(lesson_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT gla.id, gla.student_profile_id, gla.attended, gla.paid, ts.display_name as name FROM group_lesson_attendance gla JOIN group_students gs ON gla.student_profile_id = gs.student_profile_id JOIN teacher_students ts ON gs.student_profile_id = ts.student_profile_id WHERE gla.group_lesson_id = %s''', (lesson_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_attendance(attendance_id, attended, paid):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE group_lesson_attendance SET attended = %s, paid = %s WHERE id = %s''', (1 if attended else 0, paid, attendance_id))
    conn.commit()
    conn.close()

def add_group_note(group_id, teacher_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO group_notes (group_id, teacher_user_id, content) VALUES (%s, %s, %s) RETURNING id''', (group_id, teacher_id, content))
    note_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return note_id

def get_group_notes(group_id, limit=10):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM group_notes WHERE group_id = %s ORDER BY created_at DESC LIMIT %s''', (group_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_all_group_notes(group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM group_notes WHERE group_id = %s ORDER BY created_at DESC''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_group_note(note_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM group_notes WHERE id = %s AND teacher_user_id = %s', (note_id, teacher_id))
    conn.commit()
    conn.close()

def add_group_progress_note(group_id, teacher_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO group_progress_notes (group_id, teacher_user_id, content) VALUES (%s, %s, %s) RETURNING id''', (group_id, teacher_id, content))
    note_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return note_id

def get_group_progress_notes(group_id, limit=20):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM group_progress_notes WHERE group_id = %s ORDER BY created_at DESC LIMIT %s''', (group_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_group_progress_note(note_id, teacher_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM group_progress_notes WHERE id = %s AND teacher_user_id = %s', (note_id, teacher_id))
    conn.commit()
    conn.close()

def assign_to_group(collection_id, teacher_id, group_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO assigned_group_materials (collection_id, teacher_user_id, group_id, title) VALUES (%s, %s, %s, %s) RETURNING id''', (collection_id, teacher_id, group_id, title))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id

def get_group_assignments(group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT agm.id, agm.collection_id, agm.title, agm.assigned_date, agm.status, sc.content FROM assigned_group_materials agm JOIN saved_collections sc ON agm.collection_id = sc.id WHERE agm.group_id = %s ORDER BY agm.assigned_date DESC''', (group_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_groups_by_student(student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT g.id, g.name, g.subject, g.hourly_rate, ts.display_name as teacher_name FROM group_students gs JOIN groups g ON gs.group_id = g.id JOIN users u ON g.teacher_user_id = u.id LEFT JOIN teacher_students ts ON ts.teacher_user_id = u.id AND ts.student_profile_id = %s WHERE gs.student_profile_id = %s''', (student_profile_id, student_profile_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_student_group_notes(group_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, created_at FROM student_group_notes WHERE group_id = %s AND student_profile_id = %s ORDER BY created_at DESC''', (group_id, student_profile_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

def add_student_group_note(group_id, student_profile_id, content):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO student_group_notes (group_id, student_profile_id, content) VALUES (%s, %s, %s) RETURNING id''', (group_id, student_profile_id, content))
    note_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return note_id

def delete_student_group_note(note_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM student_group_notes WHERE id = %s AND student_profile_id = %s''', (note_id, student_profile_id))
    conn.commit()
    conn.close()

def get_group_for_student(group_id, student_profile_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT gs.group_id FROM group_students gs WHERE gs.group_id = %s AND gs.student_profile_id = %s''', (group_id, student_profile_id))
    if not cursor.fetchone():
        conn.close()
        return None
    cursor.execute('''SELECT g.id, g.name, g.subject, g.hourly_rate, ts.display_name as teacher_name, u.email as teacher_email FROM groups g JOIN users u ON g.teacher_user_id = u.id LEFT JOIN teacher_students ts ON ts.teacher_user_id = u.id AND ts.student_profile_id = %s WHERE g.id = %s''', (student_profile_id, group_id))
    group = cursor.fetchone()
    conn.close()
    return group
