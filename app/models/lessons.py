from app.db import get_db

def get_recent_lessons(student_id, limit=10):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, date, topic, duration, price, paid, homework_status FROM lessons WHERE student_profile_id = ? ORDER BY date DESC LIMIT ?''', (student_id, limit))
    rows = cursor.fetchall()
    conn.close()
    result = []
    for row in rows:
        result.append({
            'id': row['id'], 'date': row['date'], 'topic': row['topic'],
            'duration': int(row['duration']) if row['duration'] else 60,
            'price': int(row['price']) if row['price'] else 0,
            'paid': int(row['paid']) if row['paid'] else 0,
            'homework_status': row['homework_status']
        })
    return result

def create_lesson(teacher_id, student_id, date, time=None, duration=60, topic=None, content=None, price=None):
    conn = get_db()
    cursor = conn.cursor()
    datetime_str = f"{date} {time}" if time else date
    cursor.execute('''INSERT INTO lessons (student_profile_id, teacher_user_id, date, duration, topic, content, price, paid) VALUES (?, ?, ?, ?, ?, ?, ?, 0)''',
        (student_id, teacher_id, datetime_str, duration, topic, content, price))
    lesson_id = cursor.lastrowid
    if price and price > 0:
        cursor.execute('''INSERT INTO transactions (student_profile_id, teacher_user_id, amount, trans_type, description, lesson_id) VALUES (?, ?, ?, 'lesson', 'Занятие', ?)''',
            (student_id, teacher_id, -price, lesson_id))
    conn.commit()
    conn.close()
    return lesson_id

def get_lesson(lesson_id, teacher_id=None):
    conn = get_db()
    cursor = conn.cursor()
    if teacher_id:
        cursor.execute('''SELECT l.*, sp.name as student_name, sp.grade as student_grade FROM lessons l JOIN student_profiles sp ON l.student_profile_id = sp.id WHERE l.id = ? AND l.teacher_user_id = ?''', (lesson_id, teacher_id))
    else:
        cursor.execute('''SELECT l.*, sp.name as student_name, sp.grade as student_grade FROM lessons l JOIN student_profiles sp ON l.student_profile_id = sp.id WHERE l.id = ?''', (lesson_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def update_lesson(lesson_id, teacher_id, **kwargs):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM lessons WHERE id = ? AND teacher_user_id = ?', (lesson_id, teacher_id))
    if not cursor.fetchone():
        conn.close()
        return False
    allowed_fields = ['date', 'duration', 'topic', 'content', 'price', 'paid', 'homework', 'homework_status', 'notes']
    updates = []
    values = []
    for field, value in kwargs.items():
        if field in allowed_fields:
            updates.append(f"{field} = ?")
            values.append(value)
    if updates:
        values.append(lesson_id)
        sql = f"UPDATE lessons SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(sql, values)
        conn.commit()
    conn.close()
    return True

def get_lessons_by_teacher(teacher_id, student_id=None, date_from=None, date_to=None):
    conn = get_db()
    cursor = conn.cursor()
    sql = '''SELECT l.id, l.date, l.duration, l.topic, l.price, l.paid, l.homework_status, sp.name as student_name, sp.grade as student_grade FROM lessons l JOIN student_profiles sp ON l.student_profile_id = sp.id WHERE l.teacher_user_id = ?'''
    params = [teacher_id]
    if student_id:
        sql += ' AND l.student_profile_id = ?'
        params.append(student_id)
    if date_from:
        sql += ' AND l.date >= ?'
        params.append(date_from)
    if date_to:
        sql += ' AND l.date <= ?'
        params.append(date_to)
    sql += ' ORDER BY l.date DESC'
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_upcoming_lessons(teacher_id, days=7):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT l.id, l.date, l.topic, sp.name as student_name FROM lessons l JOIN student_profiles sp ON l.student_profile_id = sp.id WHERE l.teacher_user_id = ? AND l.date >= date('now') AND l.date <= date('now', '+' || ? || ' days') ORDER BY l.date''', (teacher_id, days))
    rows = cursor.fetchall()
    conn.close()
    return rows

def add_transaction(student_id, teacher_id, amount, trans_type, description=None, lesson_id=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO transactions (student_profile_id, teacher_user_id, amount, trans_type, description, lesson_id) VALUES (?, ?, ?, ?, ?, ?)''',
        (student_id, teacher_id, amount, trans_type, description, lesson_id))
    conn.commit()
    conn.close()
    return cursor.lastrowid

def get_transactions(student_id, teacher_id, limit=50):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, amount, trans_type, description, lesson_id, created_at FROM transactions WHERE student_profile_id = ? AND teacher_user_id = ? ORDER BY created_at DESC LIMIT ?''', (student_id, teacher_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_transaction(trans_id, new_date=None, new_amount=None, new_description=None):
    conn = get_db()
    cursor = conn.cursor()
    updates = []
    params = []
    if new_date:
        updates.append("created_at = ?")
        params.append(new_date)
    if new_amount is not None:
        updates.append("amount = ?")
        params.append(new_amount)
    if new_description is not None:
        updates.append("description = ?")
        params.append(new_description)
    if updates:
        params.append(trans_id)
        cursor.execute(f"UPDATE transactions SET {', '.join(updates)} WHERE id = ?", params)
        conn.commit()
    conn.close()