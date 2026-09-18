import random
from app.db import get_db
from app.utils import normalize_keywords

def get_all_tasks(limit=50, offset=0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.id, t.condition, t.hint, t.solution, t.answer, t.keywords, t.user_id, t.created_at, u.email as author FROM tasks t LEFT JOIN users u ON t.user_id = u.id ORDER BY t.created_at DESC LIMIT %s OFFSET %s''', (limit, offset))
    rows = cursor.fetchall()
    cursor.execute('SELECT COUNT(*) as cnt FROM tasks')
    total = cursor.fetchone()['cnt']
    conn.close()
    return rows, total

def get_task_by_id(task_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT t.id, t.condition, t.hint, t.solution, t.answer, t.keywords, t.user_id, t.created_at, u.email as author FROM tasks t LEFT JOIN users u ON t.user_id = u.id WHERE t.id = %s''', (task_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def create_task(condition, hint=None, solution=None, answer=None, keywords=None, user_id=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO tasks (condition, hint, solution, answer, keywords, user_id) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id''', (condition, hint, solution, answer, keywords, user_id))
    task_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return task_id

def update_task(task_id, condition=None, hint=None, solution=None, answer=None, keywords=None):
    conn = get_db()
    cursor = conn.cursor()
    updates = []
    values = []
    if condition is not None:
        updates.append("condition = %s")
        values.append(condition)
    if hint is not None:
        updates.append("hint = %s")
        values.append(hint)
    if solution is not None:
        updates.append("solution = %s")
        values.append(solution)
    if answer is not None:
        updates.append("answer = %s")
        values.append(answer)
    if keywords is not None:
        updates.append("keywords = %s")
        values.append(keywords)
    if updates:
        values.append(task_id)
        cursor.execute(f"UPDATE tasks SET {', '.join(updates)} WHERE id = %s", values)
        conn.commit()
    conn.close()

def delete_task(task_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM tasks WHERE id = %s', (task_id,))
    conn.commit()
    conn.close()

def get_task_keywords():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT keywords FROM tasks WHERE keywords IS NOT NULL AND keywords != ''")
    rows = cursor.fetchall()
    conn.close()
    keywords = set()
    for row in rows:
        if row['keywords']:
            parts = row['keywords'].split(',')
            for part in parts:
                kw = part.strip().lower()
                if kw:
                    keywords.add(kw)
    return sorted(list(keywords))

def search_tasks(query, limit=20):
    conn = get_db()
    cursor = conn.cursor()
    search_pattern = f"%{query}%"
    cursor.execute('''SELECT t.id, t.condition, t.hint, t.solution, t.answer, t.keywords, t.user_id, t.created_at, u.email as author FROM tasks t LEFT JOIN users u ON t.user_id = u.id WHERE t.condition ILIKE %s OR t.keywords ILIKE %s ORDER BY t.created_at DESC LIMIT %s''', (search_pattern, search_pattern, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows

def search_tasks_by_keywords(keywords, exclude_ids=None, limit=50):
    print(f"[DEBUG] search_tasks_by_keywords called")
    print(f"[DEBUG] keywords: '{keywords}'")
    print(f"[DEBUG] exclude_ids: {exclude_ids}")
    print(f"[DEBUG] limit: {limit}")

    conn = get_db()
    cursor = conn.cursor()

    keywords_list = normalize_keywords(keywords)
    print(f"[DEBUG] normalized keywords: {keywords_list}")

    if not keywords_list:
        print(f"[DEBUG] No keywords after normalization!")
        conn.close()
        return []

    sql = "SELECT id, condition, hint, solution, answer, keywords FROM tasks"
    if exclude_ids:
        placeholders = ','.join(['%s' for _ in exclude_ids])
        sql += f" WHERE id NOT IN ({placeholders})"
        cursor.execute(sql, exclude_ids)
    else:
        cursor.execute(sql)

    rows = cursor.fetchall()
    print(f"[DEBUG] Loaded {len(rows)} tasks from DB")
    conn.close()

    result = []
    for row in rows:
        task = dict(row)
        task_keywords_normalized = normalize_keywords(task.get('keywords', ''))
        task_condition_lower = (task.get('condition', '') or '').lower()

        all_match = True
        for kw in keywords_list:
            kw_in_keywords = any(kw in tk for tk in task_keywords_normalized)
            kw_in_condition = kw in task_condition_lower
            if not kw_in_keywords and not kw_in_condition:
                all_match = False
                break

        if all_match:
            result.append(task)

    print(f"[DEBUG] Found {len(result)} matching tasks")
    random.shuffle(result)
    return result[:limit]

# --- ИЗБРАННЫЕ ЗАДАЧИ ---

def add_task_to_favorites(user_id, task_id):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute('''INSERT INTO favorite_tasks (user_id, task_id) VALUES (%s, %s)''', (user_id, task_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        return False
    finally:
        conn.close()

def remove_task_from_favorites(user_id, task_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM favorite_tasks WHERE user_id = %s AND task_id = %s''', (user_id, task_id))
    conn.commit()
    conn.close()
    return True

def is_task_in_favorites(user_id, task_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id FROM favorite_tasks WHERE user_id = %s AND task_id = %s''', (user_id, task_id))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def get_favorite_task_ids(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT task_id FROM favorite_tasks WHERE user_id = %s', (user_id,))
    ids = [row['task_id'] for row in cursor.fetchall()]
    conn.close()
    return ids

def get_user_favorite_tasks(user_id, limit=100, offset=0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT f.id as fav_id, f.created_at as fav_date, t.id, t.condition, t.hint, t.solution, t.answer, t.keywords FROM favorite_tasks f JOIN tasks t ON f.task_id = t.id WHERE f.user_id = %s ORDER BY f.created_at DESC LIMIT %s OFFSET %s''', (user_id, limit, offset))
    rows = cursor.fetchall()
    cursor.execute('SELECT COUNT(*) as cnt FROM favorite_tasks WHERE user_id = %s', (user_id,))
    total = cursor.fetchone()['cnt']
    conn.close()

    tasks = []
    for row in rows:
        tasks.append({
            'fav_id': row['fav_id'], 'id': row['id'], 'condition': row['condition'],
            'hint': row['hint'], 'solution': row['solution'], 'answer': row['answer'],
            'keywords': row['keywords'], 'fav_date': row['fav_date']
        })
    return tasks, total

def search_favorite_tasks(user_id, query, limit=50):
    conn = get_db()
    cursor = conn.cursor()
    search_pattern = f'%{query.lower()}%'
    cursor.execute('''SELECT f.id as fav_id, f.created_at as fav_date, t.id, t.condition, t.hint, t.solution, t.answer, t.keywords FROM favorite_tasks f JOIN tasks t ON f.task_id = t.id WHERE f.user_id = %s AND (LOWER(t.condition) LIKE %s OR LOWER(t.keywords) LIKE %s) ORDER BY f.created_at DESC LIMIT %s''', (user_id, search_pattern, search_pattern, limit))
    rows = cursor.fetchall()
    conn.close()

    tasks = []
    for row in rows:
        tasks.append({
            'fav_id': row['fav_id'], 'id': row['id'], 'condition': row['condition'],
            'hint': row['hint'], 'solution': row['solution'], 'answer': row['answer'],
            'keywords': row['keywords'], 'fav_date': row['fav_date']
        })
    return tasks
