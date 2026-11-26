from app.db import get_db

def create_chat(user_id, title='Новый чат', student_profile_id=None, prompt_id=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO chats (user_id, title, student_profile_id, prompt_id)
                      VALUES (%s, %s, %s, %s) RETURNING id''',
                   (user_id, title, student_profile_id, prompt_id))
    chat_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return chat_id

def get_chat(chat_id, user_id=None):
    conn = get_db()
    cursor = conn.cursor()
    if user_id:
        cursor.execute("SELECT * FROM chats WHERE id = %s AND user_id = %s", (chat_id, user_id))
    else:
        cursor.execute("SELECT * FROM chats WHERE id = %s", (chat_id,))
    chat = cursor.fetchone()
    conn.close()
    return chat

def get_user_chats(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT c.id, c.title, c.collection_title, c.created_at, c.updated_at,
                             c.student_profile_id,
                             (SELECT COUNT(*) FROM chat_messages WHERE chat_id = c.id) as msg_count
                      FROM chats c WHERE c.user_id = %s ORDER BY c.updated_at DESC''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_chat_title(chat_id, title):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE chats SET title = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s", (title, chat_id))
    conn.commit()
    conn.close()

def update_chat_collection(chat_id, content, title=None):
    conn = get_db()
    cursor = conn.cursor()
    
    # Удаляем NUL-байты
    if content:
        content = content.replace('\x00', '')
        
    if title:
        title = title.replace('\x00', '')
        
    if title:
        cursor.execute("UPDATE chats SET collection_content = %s, collection_title = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s",
                       (content, title, chat_id))
    else:
        cursor.execute("UPDATE chats SET collection_content = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s",
                       (content, chat_id))
    conn.commit()
    conn.close()

def delete_chat(chat_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM chats WHERE id = %s AND user_id = %s", (chat_id, user_id))
    if not cursor.fetchone():
        conn.close()
        return False
    cursor.execute("DELETE FROM chat_messages WHERE chat_id = %s", (chat_id,))
    cursor.execute("DELETE FROM chats WHERE id = %s", (chat_id,))
    conn.commit()
    conn.close()
    return True

def touch_chat(chat_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE chats SET updated_at = CURRENT_TIMESTAMP WHERE id = %s", (chat_id,))
    conn.commit()
    conn.close()

# === СООБЩЕНИЯ ===

def add_message(chat_id, role, content, image_url=None):
    conn = get_db()
    cursor = conn.cursor()
    
    # Удаляем NUL-байты, если они есть
    if content:
        content = content.replace('\x00', '')
        
    print(f"[MSG DEBUG] add_message: chat_id={chat_id}, role={role}, content_len={len(content) if content else 0}, image_url={image_url}")
    cursor.execute('''INSERT INTO chat_messages (chat_id, role, content, image_url)
                      VALUES (%s, %s, %s, %s) RETURNING id''',
                   (chat_id, role, content, image_url))
    msg_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return msg_id

def get_messages(chat_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, role, content, image_url, created_at
                      FROM chat_messages WHERE chat_id = %s ORDER BY created_at ASC''', (chat_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_messages_for_ai(chat_id, limit=20):
    """Возвращает последние N сообщений в формате для API."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT role, content, image_url FROM chat_messages
                      WHERE chat_id = %s ORDER BY created_at DESC LIMIT %s''', (chat_id, limit))
    rows = cursor.fetchall()
    conn.close()
    rows.reverse()  # хронологический порядок

    messages = []
    images_found = 0
    for row in rows:
        if row['image_url']:
            images_found += 1
            # Мультимодальное сообщение с картинкой
            content = []
            if row['content']:
                content.append({"type": "text", "text": row['content']})
            content.append({"type": "image_url", "image_url": {"url": row['image_url']}})
            messages.append({"role": row['role'], "content": content})
            print(f"[MSG DEBUG] Image message: role={row['role']}, url={row['image_url'][:80]}...")
        else:
            messages.append({"role": row['role'], "content": row['content'] or ""})
    
    print(f"[MSG DEBUG] Total messages: {len(messages)}, with images: {images_found}")
    return messages

def update_chat_settings(chat_id, **kwargs):
    """Обновляет настройки чата (температура, модель, адресат и т.д.)."""
    conn = get_db()
    cursor = conn.cursor()
    allowed_fields = [
        'prompt_id', 'student_profile_id', 'group_id',
        'temperature', 'top_p', 'top_k', 'max_tokens',
        'enable_reasoning', 'model',
        'frequency_penalty', 'presence_penalty'
    ]
    updates = []
    values = []
    for field, value in kwargs.items():
        if field in allowed_fields:
            if value is None and field in ('student_profile_id', 'group_id', 'prompt_id'):
                updates.append(f"{field} = NULL")
            else:
                updates.append(f"{field} = %s")
                values.append(value)
    if updates:
        values.append(chat_id)
        sql = f"UPDATE chats SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP WHERE id = %s"
        cursor.execute(sql, values)
        conn.commit()
    conn.close()
