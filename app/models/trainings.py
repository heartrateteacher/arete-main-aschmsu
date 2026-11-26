from app.db import get_db

# === СЕРИИ ТРЕНИРОВОК ===

def get_training_series():
    """Получить все серии тренировок."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM training_series ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_training_series_by_id(series_id):
    """Получить серию по ID."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM training_series WHERE id = %s", (series_id,))
    row = cursor.fetchone()
    conn.close()
    return row

# Псевдоним для обратной совместимости
get_training_series = get_training_series_by_id

def save_training_series(name, short_name, description):
    """Создать новую серию."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO training_series (name, short_name, description) 
                      VALUES (%s, %s, %s) RETURNING id''',
                   (name, short_name, description))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id

def update_training_series(series_id, name, short_name, description):
    """Обновить серию."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE training_series 
                      SET name = %s, short_name = %s, description = %s 
                      WHERE id = %s''',
                   (name, short_name, description, series_id))
    conn.commit()
    conn.close()

def delete_training_series(series_id):
    """Удалить серию."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM training_series WHERE id = %s", (series_id,))
    conn.commit()
    conn.close()

# === ТРЕНИРОВКИ ===

def get_training_series_trainings(series_id):
    """Получить все тренировки в серии."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM trainings WHERE series_id = %s ORDER BY publish_date DESC", (series_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def save_training(series_id, content, publish_date):
    """Создать новую тренировку."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO trainings (series_id, content, publish_date) 
                      VALUES (%s, %s, %s) RETURNING id''',
                   (series_id, content, publish_date))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id

def update_training(training_id, content, publish_date):
    """Обновить тренировку."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE trainings 
                      SET content = %s, publish_date = %s 
                      WHERE id = %s''',
                   (content, publish_date, training_id))
    conn.commit()
    conn.close()

def get_training(training_id):
    """Получить тренировку по ID."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.*, s.name as series_name, s.short_name as series_short_name 
                      FROM trainings t 
                      JOIN training_series s ON t.series_id = s.id 
                      WHERE t.id = %s''', (training_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def delete_training(training_id):
    """Удалить тренировку."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM trainings WHERE id = %s", (training_id,))
    conn.commit()
    conn.close()

# === ПОДПИСКИ ===

def get_user_subscriptions(user_id):
    """Получить список ID серий, на которые подписан пользователь."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT series_id FROM training_subscriptions WHERE user_id = %s", (user_id,))
    rows = cursor.fetchall()
    series_ids = [r['series_id'] for r in rows]
    conn.close()
    return series_ids

def save_training_subscription(user_id, series_id):
    """Подписать пользователя на серию."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO training_subscriptions (user_id, series_id) 
                      VALUES (%s, %s) ON CONFLICT DO NOTHING''',
                   (user_id, series_id))
    conn.commit()
    conn.close()

def remove_training_subscription(user_id, series_id):
    """Отписать пользователя от серии."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM training_subscriptions WHERE user_id = %s AND series_id = %s", (user_id, series_id))
    conn.commit()
    conn.close()

def get_series_subscribers_count(series_id):
    """Получить количество подписчиков серии."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as cnt FROM training_subscriptions WHERE series_id = %s", (series_id,))
    count = cursor.fetchone()['cnt']
    conn.close()
    return count

def get_published_trainings_for_user(user_id):
    """Получить опубликованные тренировки из серий, на которые подписан пользователь."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.*, s.name as series_name, s.short_name as series_short_name,
                      CASE WHEN r.id IS NOT NULL THEN true ELSE false END as has_response,
                      r.status as response_status
                      FROM trainings t
                      JOIN training_series s ON t.series_id = s.id
                      JOIN training_subscriptions sub ON sub.series_id = t.series_id
                      LEFT JOIN training_responses r ON r.training_id = t.id AND r.user_id = %s
                      WHERE sub.user_id = %s AND t.publish_date IS NOT NULL AND t.publish_date <= CURRENT_TIMESTAMP
                      ORDER BY t.publish_date DESC''', (user_id, user_id))
    rows = cursor.fetchall()
    conn.close()
    return rows

# === ОТВЕТЫ НА ТРЕНИРОВКИ ===

def save_training_response(training_id, user_id, answer, image_url):
    """Сохранить ответ ученика."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO training_responses (training_id, user_id, answer, image_url, status) 
                      VALUES (%s, %s, %s, %s, 'submitted') RETURNING id''',
                   (training_id, user_id, answer, image_url))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id

def update_response_ai_check(response_id, ai_score, ai_comment):
    """Обновить оценку и комментарий ИИ."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE training_responses 
                      SET ai_score = %s, ai_comment = %s, status = 'ai_checked' 
                      WHERE id = %s''',
                   (ai_score, ai_comment, response_id))
    conn.commit()
    conn.close()

def update_response_status(response_id, status):
    """Обновить статус ответа."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE training_responses SET status = %s WHERE id = %s", (status, response_id))
    conn.commit()
    conn.close()

def update_response_admin_check(response_id, admin_score, admin_comment):
    """Обновить оценку и комментарий админа."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE training_responses 
                      SET admin_score = %s, admin_comment = %s, status = 'admin_checked' 
                      WHERE id = %s''',
                   (admin_score, admin_comment, response_id))
    conn.commit()
    conn.close()

def get_user_responses(user_id):
    """Получить все ответы пользователя."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT r.*, t.series_id, s.name as series_name, s.short_name as series_short_name,
                      t.publish_date
                      FROM training_responses r
                      JOIN trainings t ON r.training_id = t.id
                      JOIN training_series s ON t.series_id = s.id
                      WHERE r.user_id = %s 
                      ORDER BY r.created_at DESC''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_responses_for_admin(status):
    """Получить ответы для проверки админом по статусу."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT r.*, t.series_id, t.content as training_content, 
                      s.name as series_name, s.short_name as series_short_name,
                      t.publish_date, u.email as user_email, u.username as user_username
                      FROM training_responses r
                      JOIN trainings t ON r.training_id = t.id
                      JOIN training_series s ON t.series_id = s.id
                      JOIN users u ON r.user_id = u.id
                      WHERE r.status = %s 
                      ORDER BY r.created_at DESC''', (status,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_response_by_id(response_id):
    """Получить ответ по ID."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT r.*, t.series_id, t.content as training_content,
                      s.name as series_name, s.short_name as series_short_name,
                      t.publish_date, u.email as user_email, u.username as user_username
                      FROM training_responses r
                      JOIN trainings t ON r.training_id = t.id
                      JOIN training_series s ON t.series_id = s.id
                      JOIN users u ON r.user_id = u.id
                      WHERE r.id = %s''', (response_id,))
    row = cursor.fetchone()
    conn.close()
    return row
