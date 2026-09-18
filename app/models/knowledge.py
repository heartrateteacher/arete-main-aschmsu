import json
from app.db import get_db
from app.ai import get_embedding, cosine_similarity

def get_all_knowledge():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, keywords, created_at FROM knowledge_base ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_knowledge_by_id(k_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content, keywords FROM knowledge_base WHERE id=%s", (k_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def add_knowledge(title, content, keywords):
    conn = get_db()
    cursor = conn.cursor()
    embedding_json = None
    embedding = get_embedding(f"{title}. {content}")
    if embedding:
        embedding_json = json.dumps(embedding)
    cursor.execute("INSERT INTO knowledge_base (title, content, keywords, embedding) VALUES (%s, %s, %s, %s)", (title, content, keywords, embedding_json))
    conn.commit()
    conn.close()

def update_knowledge(k_id, title, content, keywords):
    conn = get_db()
    cursor = conn.cursor()
    embedding_json = None
    embedding = get_embedding(f"{title}. {content}")
    if embedding:
        embedding_json = json.dumps(embedding)
    cursor.execute("UPDATE knowledge_base SET title=%s, content=%s, keywords=%s, embedding=%s WHERE id=%s", (title, content, keywords, embedding_json, k_id))
    conn.commit()
    conn.close()

def delete_knowledge(k_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM knowledge_base WHERE id=%s", (k_id,))
    conn.commit()
    conn.close()

def search_knowledge_advanced(query_text, config):
    mode = config.get('mode', 'vector')
    limit = config.get('limit', 3)
    tags = config.get('tags', [])
    threshold = config.get('threshold', 0.5)

    conn = get_db()
    cursor = conn.cursor()
    sql = "SELECT id, title, content, embedding FROM knowledge_base WHERE embedding IS NOT NULL"
    params = []
    if tags:
        tag_conditions = " OR ".join(["keywords ILIKE %s" for _ in tags])
        sql += f" AND ({tag_conditions})"
        params = [f"%{tag}%" for tag in tags]
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    results = []

    if mode == 'all':
        for row in rows:
            results.append({'id': row['id'], 'title': row['title'], 'content': row['content'], 'score': 1.0})
        return results
    elif mode == 'vector':
        query_vector = get_embedding(query_text)
        if not query_vector:
            return []
        scored_rows = []
        for row in rows:
            if not row['embedding']: continue
            try:
                db_vector = json.loads(row['embedding'])
                score = cosine_similarity(query_vector, db_vector)
                if score >= threshold:
                    scored_rows.append((row, score))
            except Exception as e:
                print(f"Ошибка вектора: {e}")
                continue
        scored_rows.sort(key=lambda x: x[1], reverse=True)
        for row, score in scored_rows[:limit]:
            results.append({'id': row['id'], 'title': row['title'], 'content': row['content'], 'score': score})
        return results
    return []

def search_knowledge(query):
    conn = get_db()
    cursor = conn.cursor()
    keywords = [kw for kw in query.split() if len(kw) > 3]
    if not keywords: return []
    like_parts = []
    params = []
    for kw in keywords:
        like_parts.append("title ILIKE %s")
        params.append(f"%{kw}%")
    for kw in keywords:
        like_parts.append("keywords ILIKE %s")
        params.append(f"%{kw}%")
    for kw in keywords:
        like_parts.append("content ILIKE %s")
        params.append(f"%{kw}%")
    sql_query = "SELECT title, content FROM knowledge_base WHERE " + " OR ".join(like_parts) + " LIMIT 3"
    cursor.execute(sql_query, params)
    rows = cursor.fetchall()
    conn.close()
    return rows

def vectorize_all_knowledge():
    """Прогоняет все статьи базы знаний через векторизацию."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content FROM knowledge_base")
    rows = cursor.fetchall()
    updated_count = 0
    for row in rows:
        text_to_embed = f"{row['title']}. {row['content']}"
        embedding = get_embedding(text_to_embed)
        if embedding:
            embedding_json = json.dumps(embedding)
            cursor.execute("UPDATE knowledge_base SET embedding=%s WHERE id=%s", (embedding_json, row['id']))
            updated_count += 1
    conn.commit()
    conn.close()
    return f"Обновлено {updated_count} статей."
