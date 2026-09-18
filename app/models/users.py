import psycopg2
from werkzeug.security import generate_password_hash
from app.db import get_db

def create_user(email, password, role='teacher'):
    conn = get_db()
    cursor = conn.cursor()
    p_hash = generate_password_hash(password)
    try:
        cursor.execute("INSERT INTO users (email, password_hash, role) VALUES (%s, %s, %s) RETURNING id", (email, p_hash, role))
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
    cursor.execute("SELECT id, email, password_hash, role FROM users WHERE email = %s", (email,))
    user = cursor.fetchone()
    conn.close()
    return user

def get_user_by_id(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, password_hash, role, current_mode FROM users WHERE id = %s", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_all_users():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT u.id, u.email, u.role, (SELECT COUNT(*) FROM login_history WHERE user_id = u.id) as visits FROM users u ORDER BY u.id DESC''')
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
