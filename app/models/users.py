import re
import psycopg2
from werkzeug.security import generate_password_hash
from app.db import get_db

def generate_unique_username(base):
    """Генерирует уникальный ник на основе email."""
    conn = get_db()
    cursor = conn.cursor()
    username = re.sub(r'[^a-zA-Z0-9_]', '', base.lower())
    if not username:
        username = 'user'
    
    cursor.execute('SELECT username FROM users WHERE username = %s', (username,))
    counter = 1
    while cursor.fetchone():
        username = f"{username}_{counter}"
        counter += 1
        cursor.execute('SELECT username FROM users WHERE username = %s', (username,))
    
    conn.close()
    return username

def create_user(email, password, role='teacher', username=None):
    conn = get_db()
    cursor = conn.cursor()
    p_hash = generate_password_hash(password)
    try:
        if not username:
            base = email.split('@')[0]
            username = generate_unique_username(base)
            
        cursor.execute("INSERT INTO users (email, username, password_hash, role) VALUES (%s, %s, %s, %s) RETURNING id", (email, username, p_hash, role))
        user_id = cursor.fetchone()['id']
        conn.commit()
        return user_id
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return None
    finally:
        conn.close()

def get_user_by_email(email):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, username, password_hash, role FROM users WHERE email = %s", (email,))
    user = cursor.fetchone()
    conn.close()
    return user

def get_user_by_id(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, username, password_hash, role, current_mode FROM users WHERE id = %s", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_user_by_username(username):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, username, role FROM users WHERE username = %s", (username,))
    user = cursor.fetchone()
    conn.close()
    return user

def get_all_users():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT u.id, u.email, u.username, u.role, (SELECT COUNT(*) FROM login_history WHERE user_id = u.id) as visits FROM users u ORDER BY u.id DESC''')
    users = cursor.fetchall()
    conn.close()
    return users

def update_user_role(user_id, new_role):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET role = %s WHERE id = %s", (new_role, user_id))
    conn.commit()
    conn.close()

def delete_user(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM login_history WHERE user_id = %s", (user_id,))
    cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
    conn.commit()
    conn.close()

def add_login_history(user_id, ip_address):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO login_history (user_id, ip_address) VALUES (%s, %s)", (user_id, ip_address))
    conn.commit()
    conn.close()

def find_user_by_email(email):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, role FROM users WHERE email = %s", (email,))
    row = cursor.fetchone()
    conn.close()
    return row

# === ЗАЯВКИ НА СВЯЗЬ ===

def send_connection_request(from_user_id, to_user_id, request_type):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id FROM connection_requests 
                      WHERE from_user_id = %s AND to_user_id = %s AND status = 'pending' ''', (from_user_id, to_user_id))
    if cursor.fetchone():
        conn.close()
        return False
    
    cursor.execute('''INSERT INTO connection_requests (from_user_id, to_user_id, request_type) 
                      VALUES (%s, %s, %s) RETURNING id''', (from_user_id, to_user_id, request_type))
    req_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return True

def get_pending_requests_to_user(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT cr.*, from_u.username as from_username, to_u.username as to_username
                      FROM connection_requests cr
                      JOIN users from_u ON cr.from_user_id = from_u.id
                      JOIN users to_u ON cr.to_user_id = to_u.id
                      WHERE cr.to_user_id = %s AND cr.status = 'pending'
                      ORDER BY cr.created_at DESC''', (user_id,))
    requests = cursor.fetchall()
    conn.close()
    return requests

def accept_connection_request(request_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT * FROM connection_requests 
                      WHERE id = %s AND to_user_id = %s AND status = 'pending' ''', (request_id, user_id))
    req = cursor.fetchone()
    if not req:
        conn.close()
        return False
    
    cursor.execute("UPDATE connection_requests SET status = 'accepted' WHERE id = %s", (request_id,))
    
    from_uid = req['from_user_id']
    to_uid = req['to_user_id']
    r_type = req['request_type']
    
    if r_type == 'teacher_to_student':
        # Учитель (from) добавляет ученика (to)
        cursor.execute('SELECT id, username FROM users WHERE id = %s', (to_uid,))
        u_data = cursor.fetchone()
        display_name = u_data['username'] if u_data else 'Ученик'
        
        cursor.execute('SELECT id FROM student_profiles WHERE user_id = %s', (to_uid,))
        sp = cursor.fetchone()
        if not sp:
            cursor.execute('''INSERT INTO student_profiles (user_id, name, status) 
                              VALUES (%s, %s, 'active') RETURNING id''', (to_uid, display_name))
            sp_id = cursor.fetchone()['id']
        else:
            sp_id = sp['id']
            
        cursor.execute('''INSERT INTO teacher_students (teacher_user_id, student_profile_id)
                          VALUES (%s, %s) ON CONFLICT DO NOTHING''', (from_uid, sp_id))
                          
    elif r_type == 'student_to_teacher':
        # Ученик (from) добавляет учителя (to)
        cursor.execute('SELECT id, username FROM users WHERE id = %s', (from_uid,))
        u_data = cursor.fetchone()
        display_name = u_data['username'] if u_data else 'Ученик'
        
        cursor.execute('SELECT id FROM student_profiles WHERE user_id = %s', (from_uid,))
        sp = cursor.fetchone()
        if not sp:
            cursor.execute('''INSERT INTO student_profiles (user_id, name, status) 
                              VALUES (%s, %s, 'active') RETURNING id''', (from_uid, display_name))
            sp_id = cursor.fetchone()['id']
        else:
            sp_id = sp['id']
            
        cursor.execute('''INSERT INTO teacher_students (teacher_user_id, student_profile_id)
                          VALUES (%s, %s) ON CONFLICT DO NOTHING''', (to_uid, sp_id))
                          
    conn.commit()
    conn.close()
    return True

def reject_connection_request(request_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE connection_requests SET status = 'rejected' WHERE id = %s AND to_user_id = %s", (request_id, user_id))
    conn.commit()
    conn.close()

def get_connections_for_user(user_id):
    conn = get_db()
    cursor = conn.cursor()
    # Ученики
    cursor.execute('''SELECT ts.student_profile_id, sp.user_id as student_user_id, u.username as student_username, u.email as student_email
                      FROM teacher_students ts
                      JOIN student_profiles sp ON ts.student_profile_id = sp.id
                      LEFT JOIN users u ON sp.user_id = u.id
                      WHERE ts.teacher_user_id = %s''', (user_id,))
    students = cursor.fetchall()
    
    # Учителя
    cursor.execute('''SELECT ts.teacher_user_id, u.username as teacher_username, u.email as teacher_email, tp.display_name as teacher_name
                      FROM teacher_students ts
                      JOIN users u ON ts.teacher_user_id = u.id
                      LEFT JOIN teacher_profiles tp ON u.id = tp.user_id
                      WHERE ts.student_profile_id IN (SELECT id FROM student_profiles WHERE user_id = %s)''', (user_id,))
    teachers = cursor.fetchall()
    
    conn.close()
    return {'students': students, 'teachers': teachers}
