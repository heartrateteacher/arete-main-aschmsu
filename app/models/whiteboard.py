import json
import secrets
from app.db import get_db


# === ДОСКИ ===

def create_whiteboard(owner_id, title='Новая доска', bg_color='#ffffff'):
    conn = get_db()
    cursor = conn.cursor()
    token = secrets.token_urlsafe(12)
    cursor.execute(
        '''INSERT INTO whiteboards (title, owner_id, share_token, bg_color)
           VALUES (%s, %s, %s, %s) RETURNING id''',
        (title, owner_id, token, bg_color)
    )
    wb_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return wb_id


def get_whiteboard(wb_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM whiteboards WHERE id = %s', (wb_id,))
    row = cursor.fetchone()
    conn.close()
    return row


def get_whiteboard_by_token(token):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM whiteboards WHERE share_token = %s', (token,))
    row = cursor.fetchone()
    conn.close()
    return row


def update_whiteboard(wb_id, **kwargs):
    conn = get_db()
    cursor = conn.cursor()
    allowed = ['title', 'bg_color']
    updates, values = [], []
    for k, v in kwargs.items():
        if k in allowed:
            updates.append(f"{k} = %s")
            values.append(v)
    if updates:
        values.append(wb_id)
        cursor.execute(f"UPDATE whiteboards SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP WHERE id = %s", values)
        conn.commit()
    conn.close()


def delete_whiteboard(wb_id, owner_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM whiteboards WHERE id = %s AND owner_id = %s', (wb_id, owner_id))
    conn.commit()
    conn.close()


def get_user_whiteboards(user_id, only_owned=False):
    """Возвращает доски, доступные пользователю: свои + расшаренные."""
    conn = get_db()
    cursor = conn.cursor()
    if only_owned:
        cursor.execute('''
            SELECT w.*, 
                   (SELECT COUNT(*) FROM whiteboard_strokes WHERE whiteboard_id = w.id) as stroke_count
            FROM whiteboards w
            WHERE w.owner_id = %s
            ORDER BY w.updated_at DESC
        ''', (user_id,))
    else:
        cursor.execute('''
            SELECT w.*,
                   (SELECT COUNT(*) FROM whiteboard_strokes WHERE whiteboard_id = w.id) as stroke_count
            FROM whiteboards w
            WHERE w.owner_id = %s
               OR w.id IN (SELECT whiteboard_id FROM whiteboard_permissions WHERE user_id = %s)
               OR w.id IN (
                   SELECT wp.whiteboard_id FROM whiteboard_group_permissions wp
                   JOIN group_students gs ON gs.group_id = wp.group_id
                   JOIN student_profiles sp ON gs.student_profile_id = sp.id
                   WHERE sp.user_id = %s
               )
            ORDER BY w.updated_at DESC
        ''', (user_id, user_id, user_id))
    rows = cursor.fetchall()
    conn.close()
    return rows


# === ПРАВА ДОСТУПА ===

def get_permissions(wb_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT wp.*, u.username, u.email
        FROM whiteboard_permissions wp
        JOIN users u ON wp.user_id = u.id
        WHERE wp.whiteboard_id = %s
    ''', (wb_id,))
    user_perms = cursor.fetchall()
    cursor.execute('''
        SELECT wgp.*, g.name as group_name
        FROM whiteboard_group_permissions wgp
        JOIN groups g ON wgp.group_id = g.id
        WHERE wgp.whiteboard_id = %s
    ''', (wb_id,))
    group_perms = cursor.fetchall()
    conn.close()
    return {'users': user_perms, 'groups': group_perms}


def set_user_permission(wb_id, user_id, can_draw):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO whiteboard_permissions (whiteboard_id, user_id, can_draw)
        VALUES (%s, %s, %s)
        ON CONFLICT (whiteboard_id, user_id) DO UPDATE SET can_draw = EXCLUDED.can_draw
    ''', (wb_id, user_id, can_draw))
    conn.commit()
    conn.close()


def remove_user_permission(wb_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM whiteboard_permissions WHERE whiteboard_id = %s AND user_id = %s', (wb_id, user_id))
    conn.commit()
    conn.close()


def set_group_permission(wb_id, group_id, can_draw):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO whiteboard_group_permissions (whiteboard_id, group_id, can_draw)
        VALUES (%s, %s, %s)
        ON CONFLICT (whiteboard_id, group_id) DO UPDATE SET can_draw = EXCLUDED.can_draw
    ''', (wb_id, group_id, can_draw))
    conn.commit()
    conn.close()


def remove_group_permission(wb_id, group_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM whiteboard_group_permissions WHERE whiteboard_id = %s AND group_id = %s', (wb_id, group_id))
    conn.commit()
    conn.close()


def can_user_access(wb_id, user_id):
    """Возвращает 'owner' / 'draw' / 'view' / None."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT owner_id FROM whiteboards WHERE id = %s', (wb_id,))
    wb = cursor.fetchone()
    if not wb:
        conn.close()
        return None
    if wb['owner_id'] == user_id:
        conn.close()
        return 'owner'
    cursor.execute('SELECT can_draw FROM whiteboard_permissions WHERE whiteboard_id = %s AND user_id = %s', (wb_id, user_id))
    perm = cursor.fetchone()
    if perm:
        conn.close()
        return 'draw' if perm['can_draw'] else 'view'
    # Проверяем групповые права
    cursor.execute('''
        SELECT wp.can_draw FROM whiteboard_group_permissions wp
        JOIN group_students gs ON gs.group_id = wp.group_id
        JOIN student_profiles sp ON gs.student_profile_id = sp.id
        WHERE wp.whiteboard_id = %s AND sp.user_id = %s
        LIMIT 1
    ''', (wb_id, user_id))
    gperm = cursor.fetchone()
    conn.close()
    if gperm:
        return 'draw' if gperm['can_draw'] else 'view'
    return None


# === ШТРИХИ ===

def add_stroke(wb_id, user_id, stroke_data):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        '''INSERT INTO whiteboard_strokes (whiteboard_id, user_id, stroke_data)
           VALUES (%s, %s, %s) RETURNING id''',
        (wb_id, user_id, json.dumps(stroke_data))
    )
    stroke_id = cursor.fetchone()['id']
    cursor.execute('UPDATE whiteboards SET updated_at = CURRENT_TIMESTAMP WHERE id = %s', (wb_id,))
    conn.commit()
    conn.close()
    return stroke_id

def get_strokes(wb_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, user_id, stroke_data, created_at
        FROM whiteboard_strokes
        WHERE whiteboard_id = %s AND deleted = false
        ORDER BY id ASC
    ''', (wb_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_stroke(wb_id, stroke_id):
    conn = get_db()
    cursor = conn.cursor()
    # Помечаем штрих как удалённый
    cursor.execute('UPDATE whiteboard_strokes SET deleted = true WHERE id = %s AND whiteboard_id = %s', (stroke_id, wb_id))
    conn.commit()
    conn.close()


def clear_whiteboard(wb_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM whiteboard_strokes WHERE whiteboard_id = %s', (wb_id,))
    cursor.execute('UPDATE whiteboards SET updated_at = CURRENT_TIMESTAMP WHERE id = %s', (wb_id,))
    conn.commit()
    conn.close()
