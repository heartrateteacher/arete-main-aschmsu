import json
from app.db import get_db

# === СЕРИИ ===

def get_all_series():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT s.*, 
                      (SELECT COUNT(*) FROM trainings t WHERE t.series_id = s.id) as training_count,
                      (SELECT COUNT(*) FROM training_subscriptions sub WHERE sub.series_id = s.id) as subscriber_count
                      FROM training_series s ORDER BY s.created_at DESC''')
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_series(series_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM training_series WHERE id = %s', (series_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def create_series(name, short_name, description, context):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO training_series (name, short_name, description, context) 
                      VALUES (%s, %s, %s, %s) RETURNING id''', (name, short_name, description, context))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id

def update_series(series_id, name, short_name, description, context):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE training_series SET name = %s, short_name = %s, description = %s, context = %s 
                      WHERE id = %s''', (name, short_name, description, context, series_id))
    conn.commit()
    conn.close()

def delete_series(series_id):
    conn = get_db()
    cursor = conn.cursor()
    # Явно удаляем подписки (нет ON DELETE CASCADE)
    cursor.execute('DELETE FROM training_subscriptions WHERE series_id = %s', (series_id,))
    # Удаляем серию — trainings и training_responses удалятся каскадно
    cursor.execute('DELETE FROM training_series WHERE id = %s', (series_id,))
    conn.commit()
    conn.close()

# === ТРЕНИРОВКИ ===

def get_trainings_by_series(series_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM trainings WHERE series_id = %s ORDER BY publish_date DESC NULLS LAST', (series_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_training(training_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.*, s.name as series_name, s.short_name as series_short_name 
                      FROM trainings t 
                      JOIN training_series s ON t.series_id = s.id 
                      WHERE t.id = %s''', (training_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def create_training(series_id, content, publish_date):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO trainings (series_id, content, publish_date) 
                      VALUES (%s, %s, %s) RETURNING id''', (series_id, content, publish_date))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id

def update_training(training_id, content, publish_date):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE trainings SET content = %s, publish_date = %s WHERE id = %s''', 
                   (content, publish_date, training_id))
    conn.commit()
    conn.close()

def delete_training(training_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM trainings WHERE id = %s', (training_id,))
    conn.commit()
    conn.close()

def get_published_trainings_for_user(user_id):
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

# === ПОДПИСКИ ===

def subscribe_to_series(user_id, series_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO training_subscriptions (user_id, series_id) 
                      VALUES (%s, %s) ON CONFLICT DO NOTHING''', (user_id, series_id))
    conn.commit()
    conn.close()

def unsubscribe_from_series(user_id, series_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM training_subscriptions WHERE user_id = %s AND series_id = %s', 
                  (user_id, series_id))
    conn.commit()
    conn.close()

def get_user_subscriptions(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT series_id FROM training_subscriptions WHERE user_id = %s', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [r['series_id'] for r in rows]

def get_series_with_subscription_status(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT s.*, 
                      (SELECT COUNT(*) FROM trainings t WHERE t.series_id = s.id AND t.publish_date IS NOT NULL) as training_count,
                      CASE WHEN sub.user_id IS NOT NULL THEN true ELSE false END as is_subscribed
                      FROM training_series s
                      LEFT JOIN training_subscriptions sub ON sub.series_id = s.id AND sub.user_id = %s
                      ORDER BY s.created_at DESC''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

# === ОТВЕТЫ ===

def save_training_response(training_id, user_id, answer, image_url=None, interactive_answers=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM training_responses WHERE training_id = %s AND user_id = %s', (training_id, user_id))
    existing = cursor.fetchone()
    
    ia_json = json.dumps(interactive_answers) if interactive_answers else None
    
    if existing:
        cursor.execute('''UPDATE training_responses 
                          SET answer = %s, image_url = %s, interactive_answers = %s, status = 'submitted',
                          ai_score = NULL, ai_comment = NULL, admin_score = NULL, admin_comment = NULL,
                          updated_at = CURRENT_TIMESTAMP WHERE id = %s''',
                       (answer, image_url, ia_json, existing['id']))
        response_id = existing['id']
    else:
        cursor.execute('''INSERT INTO training_responses (training_id, user_id, answer, image_url, interactive_answers, status)
                          VALUES (%s, %s, %s, %s, %s, 'submitted') RETURNING id''', 
                       (training_id, user_id, answer, image_url, ia_json))
        response_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return response_id

def get_training_response(training_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT * FROM training_responses 
                      WHERE training_id = %s AND user_id = %s''', (training_id, user_id))
    row = cursor.fetchone()
    conn.close()
    return row

def get_response_by_id(response_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM training_responses WHERE id = %s', (response_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def update_response_ai_check(response_id, ai_score, ai_comment):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE training_responses SET ai_score = %s, ai_comment = %s, status = 'ai_checked',
                      updated_at = CURRENT_TIMESTAMP WHERE id = %s''', 
                   (ai_score, ai_comment, response_id))
    conn.commit()
    conn.close()

def request_admin_review(response_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE training_responses SET status = 'admin_requested', 
                      updated_at = CURRENT_TIMESTAMP WHERE id = %s''', (response_id,))
    conn.commit()
    conn.close()

def update_response_admin_check(response_id, admin_score, admin_comment):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE training_responses SET admin_score = %s, admin_comment = %s, status = 'admin_checked',
                      updated_at = CURRENT_TIMESTAMP WHERE id = %s''', 
                   (admin_score, admin_comment, response_id))
    conn.commit()
    conn.close()

def get_responses_for_admin(status=None):
    conn = get_db()
    cursor = conn.cursor()
    if status and status != 'all':
        cursor.execute('''SELECT r.*, t.content as training_content, t.publish_date,
                          s.name as series_name, s.short_name as series_short_name,
                          u.email as user_email, u.username as user_username
                          FROM training_responses r
                          JOIN trainings t ON r.training_id = t.id
                          JOIN training_series s ON t.series_id = s.id
                          JOIN users u ON r.user_id = u.id
                          WHERE r.status = %s
                          ORDER BY r.updated_at DESC''', (status,))
    else:
        cursor.execute('''SELECT r.*, t.content as training_content, t.publish_date,
                          s.name as series_name, s.short_name as series_short_name,
                          u.email as user_email, u.username as user_username
                          FROM training_responses r
                          JOIN trainings t ON r.training_id = t.id
                          JOIN training_series s ON t.series_id = s.id
                          JOIN users u ON r.user_id = u.id
                          ORDER BY r.updated_at DESC''')
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_user_responses(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT r.*, t.publish_date, s.name as series_name, s.short_name as series_short_name
                      FROM training_responses r
                      JOIN trainings t ON r.training_id = t.id
                      JOIN training_series s ON t.series_id = s.id
                      WHERE r.user_id = %s
                      ORDER BY r.updated_at DESC''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows
