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

def create_series(name, short_name, description):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO training_series (name, short_name, description) 
                      VALUES (%s, %s, %s) RETURNING id''', (name, short_name, description))
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id

def update_series(series_id, name, short_name, description):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''UPDATE training_series SET name = %s, short_name = %s, description = %s 
                      WHERE id = %s''', (name, short_name, description, series_id))
    conn.commit()
    conn.close()

def delete_series(series_id):
    conn = get_db()
    cursor = conn.cursor()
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
