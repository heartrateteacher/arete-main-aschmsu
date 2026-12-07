import json
import random
from app.db import get_db
from app.ai import get_embedding, cosine_similarity


def get_all_knowledge():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, keywords, type, created_at FROM knowledge_base ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_knowledge_by_id(k_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content, keywords, type FROM knowledge_base WHERE id=%s", (k_id,))
    row = cursor.fetchone()
    conn.close()
    return row


def add_knowledge(title, content, keywords, k_type='rules'):
    conn = get_db()
    cursor = conn.cursor()
    
    text_for_embedding = f"{title}. {content}"
    if keywords:
        text_for_embedding += f"\n\nТеги: {keywords}"
        
    embedding_json = None
    embedding = get_embedding(text_for_embedding)
    if embedding:
        embedding_json = json.dumps(embedding)
        
    cursor.execute(
        "INSERT INTO knowledge_base (title, content, keywords, embedding, type) VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (title, content, keywords, embedding_json, k_type)
    )
    new_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return new_id


def update_knowledge(k_id, title, content, keywords, k_type='rules'):
    conn = get_db()
    cursor = conn.cursor()
    
    text_for_embedding = f"{title}. {content}"
    if keywords:
        text_for_embedding += f"\n\nТеги: {keywords}"
        
    embedding_json = None
    embedding = get_embedding(text_for_embedding)
    if embedding:
        embedding_json = json.dumps(embedding)
        
    cursor.execute(
        "UPDATE knowledge_base SET title=%s, content=%s, keywords=%s, embedding=%s, type=%s WHERE id=%s",
        (title, content, keywords, embedding_json, k_type, k_id)
    )
    conn.commit()
    conn.close()


def delete_knowledge(k_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM knowledge_base WHERE id=%s", (k_id,))
    conn.commit()
    conn.close()


def get_all_knowledge_tags():
    """Возвращает все уникальные тэги из базы знаний."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT keywords FROM knowledge_base WHERE keywords IS NOT NULL AND keywords != ''")
    rows = cursor.fetchall()
    conn.close()
    tags = set()
    for row in rows:
        if row['keywords']:
            parts = [t.strip() for t in row['keywords'].split(',') if t.strip()]
            tags.update(parts)
    return sorted(tags)


def search_knowledge_advanced(query_text, config, type_filter=None, extra_tags=None):
    """
    Векторный поиск по базе знаний.
    
    Параметры:
      query_text — текст запроса пользователя
      config — dict с ключами: mode, limit, threshold, tags, tag_mode
      type_filter — 'rules', 'example' или None (все)
      extra_tags — список тэгов для AND-фильтрации (используется при мульти-тип поиске)
    
    Логика тэг-фильтрации:
      - tags из config: OR-логика (если tag_mode='include') или NOT-логика (если 'exclude')
      - extra_tags: AND-логика (каждый тэг должен присутствовать)
    """
    mode = config.get('mode', 'vector')
    limit = config.get('limit', 3)
    tags = config.get('tags', [])
    tag_mode = config.get('tag_mode', 'include')
    threshold = config.get('threshold', 0.5)

    conn = get_db()
    cursor = conn.cursor()
    sql = "SELECT id, title, content, keywords, type, embedding FROM knowledge_base WHERE embedding IS NOT NULL"
    params = []

    if type_filter:
        sql += " AND type = %s"
        params.append(type_filter)

    if tags:
        if tag_mode == 'exclude':
            tag_conditions = " OR ".join(["keywords ILIKE %s" for _ in tags])
            sql += f" AND NOT ({tag_conditions})"
            params.extend([f"%{tag}%" for tag in tags])
        else:
            tag_conditions = " OR ".join(["keywords ILIKE %s" for _ in tags])
            sql += f" AND ({tag_conditions})"
            params.extend([f"%{tag}%" for tag in tags])

    if extra_tags:
        for et in extra_tags:
            sql += " AND keywords ILIKE %s"
            params.append(f"%{et}%")

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    results = []

    if mode == 'all':
        for row in rows:
            results.append({
                'id': row['id'], 'title': row['title'],
                'content': row['content'], 'score': 1.0
            })
        return results
    elif mode == 'vector':
        query_vector = get_embedding(query_text)
        if not query_vector:
            return []
        scored_rows = []
        for row in rows:
            if not row['embedding']:
                continue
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
            results.append({
                'id': row['id'], 'title': row['title'],
                'content': row['content'], 'score': score
            })
        return results
    return []


def search_knowledge_by_keywords(query_text, config, type_filter=None):
    """
    ILIKE-поиск по keywords, title, content. Fallback для векторного поиска.
    Возвращает результаты в том же формате, что и search_knowledge_advanced.
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Стоп-слова для русского языка
    stop_words = {
        'для', 'как', 'это', 'или', 'при', 'что', 'чем', 'над', 'под', 'все', 'всех',
        'когда', 'тогда', 'чтобы', 'быть', 'также', 'так', 'но', 'и', 'в', 'на', 'с',
        'по', 'к', 'у', 'о', 'а', 'же', 'ли', 'бы', 'то', 'не', 'ни', 'из', 'от', 'до',
        'про', 'со', 'об', 'за', 'вы', 'мо', 'то', 'этом', 'этот', 'эта', 'эти', 'того'
    }
    keywords = [kw for kw in query_text.split() if len(kw) > 3 and kw.lower() not in stop_words]
    if not keywords:
        return []
    
    tags = config.get('tags', [])
    tag_mode = config.get('tag_mode', 'include')
    limit = config.get('limit', 5)
    
    sql = "SELECT id, title, content, keywords, type FROM knowledge_base WHERE 1=1"
    params = []
    
    if type_filter:
        sql += " AND type = %s"
        params.append(type_filter)
    
    if tags:
        if tag_mode == 'exclude':
            tag_conditions = " OR ".join(["keywords ILIKE %s" for _ in tags])
            sql += f" AND NOT ({tag_conditions})"
            params.extend([f"%{t}%" for t in tags])
        else:
            tag_conditions = " OR ".join(["keywords ILIKE %s" for _ in tags])
            sql += f" AND ({tag_conditions})"
            params.extend([f"%{t}%" for t in tags])
    
    # ILIKE по запросу — каждое ключевое слово ищем в title, keywords или content
    like_conditions = []
    for kw in keywords:
        like_conditions.append("(title ILIKE %s OR keywords ILIKE %s OR content ILIKE %s)")
        params.extend([f"%{kw}%", f"%{kw}%", f"%{kw}%"])
    
    sql += " AND (" + " OR ".join(like_conditions) + ")"
    sql += " LIMIT %s"
    params.append(limit * 2)  # берём больше, потом отсортируем и обрежем
    
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    
    # Считаем простую релевантность: сколько ключевых слов найдено
    results = []
    for row in rows:
        text_lower = (
            (row.get('title', '') or '') + ' ' + 
            (row.get('keywords', '') or '') + ' ' + 
            (row.get('content', '') or '')
        ).lower()
        matches = sum(1 for kw in keywords if kw.lower() in text_lower)
        score = matches / len(keywords) if keywords else 0
        
        results.append({
            'id': row['id'],
            'type': row['type'],
            'title': row['title'],
            'content': row['content'],
            'score': score
        })
    
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:limit]


def search_knowledge_hybrid(query_text, config, type_filter=None):
    """
    Гибридный поиск: сначала vector, если недостаточно — дополняем keywords.
    Дедупликация по id.
    """
    limit = config.get('limit', 5)
    
    # Векторный поиск
    vector_results = search_knowledge_advanced(query_text, config, type_filter=type_filter)
    
    # Если векторный поиск нашёл достаточно — возвращаем его
    if len(vector_results) >= limit:
        return vector_results
    
    # Дополняем keywords-поиском
    keyword_config = dict(config)
    keyword_config['limit'] = limit * 2
    keyword_results = search_knowledge_by_keywords(query_text, keyword_config, type_filter=type_filter)
    
    # Дедупликация по id
    seen_ids = {r['id'] for r in vector_results}
    merged = list(vector_results)
    for kr in keyword_results:
        if kr['id'] not in seen_ids:
            merged.append(kr)
            seen_ids.add(kr['id'])
    
    return merged[:limit]


def matches_task_type(keywords_str, type_num):
    """
    Проверяет, есть ли в keywords тэг, содержащий номер задания типа.
    Точное сопоставление: 'задание 4' не матчит 'задание 14'.
    Универсально для любых экзаменов (ЕГЭ, ОГЭ, вступительные и т.д.).
    """
    if not keywords_str:
        return False
    tags = [t.strip().lower() for t in keywords_str.split(',')]
    target_patterns = [
        f"задание {type_num}",
        f"задания {type_num}",
        f"заданию {type_num}",
        f"заданием {type_num}",
        f"задача {type_num}",
        f"задачи {type_num}",
        f"задачу {type_num}",
        f"№{type_num}",
        f"№ {type_num}",
        f"номер {type_num}",
        f"тип {type_num}",
        f"типа {type_num}",
    ]
    for tag in tags:
        for p in target_patterns:
            if tag == p or tag.endswith(" " + p):
                return True
    return False


def search_examples(query_text, config, extra_tags=None):
    """
    Векторный поиск примеров (type='example').
    1. Находит example_pool релевантных примеров
    2. Возвращает example_count случайных
    
    extra_tags — список тэгов для AND-фильтрации (для мульти-тип поиска).
    """
    count = config.get('example_count', 5)
    pool_size = config.get('example_pool', 15)

    example_config = dict(config)
    example_config['limit'] = pool_size
    if 'example_threshold' in config:
        example_config['threshold'] = config['example_threshold']

    found = search_knowledge_advanced(query_text, example_config, 
                                        type_filter='example', 
                                        extra_tags=extra_tags)
    if not found:
        return []
    if len(found) <= count:
        return found
    return random.sample(found, count)


def search_examples_keywords(query_text, config, extra_tags=None):
    """
    Keywords-поиск примеров (type='example').
    1. Находит example_pool релевантных примеров через ILIKE
    2. Возвращает example_count случайных
    """
    count = config.get('example_count', 5)
    pool_size = config.get('example_pool', 15)
    
    keyword_config = dict(config)
    keyword_config['limit'] = pool_size
    found = search_knowledge_by_keywords(query_text, keyword_config, type_filter='example')
    
    if not found:
        return []
    if len(found) <= count:
        return found
    return random.sample(found, count)


def search_examples_hybrid(query_text, config, extra_tags=None):
    """
    Гибридный поиск примеров: vector + keywords fallback.
    1. Находим pool примеров через vector
    2. Если недостаточно — дополняем через keywords
    3. Дедупликация по id
    4. Возвращаем example_count случайных
    """
    count = config.get('example_count', 5)
    pool_size = config.get('example_pool', 15)

    # Векторный поиск
    example_config = dict(config)
    example_config['limit'] = pool_size
    if 'example_threshold' in config:
        example_config['threshold'] = config['example_threshold']
    
    vector_found = search_knowledge_advanced(query_text, example_config, 
                                              type_filter='example', 
                                              extra_tags=extra_tags)
    
    # Если достаточно — возвращаем случайные
    if len(vector_found) >= count:
        if len(vector_found) <= count:
            return vector_found
        return random.sample(vector_found, count)
    
    # Дополняем keywords
    keyword_config = dict(config)
    keyword_config['limit'] = pool_size
    keyword_found = search_knowledge_by_keywords(query_text, keyword_config, type_filter='example')
    
    # Дедупликация
    seen_ids = {r['id'] for r in vector_found}
    merged = list(vector_found)
    for kr in keyword_found:
        if kr['id'] not in seen_ids:
            merged.append(kr)
            seen_ids.add(kr['id'])
    
    if not merged:
        return []
    if len(merged) <= count:
        return merged
    return random.sample(merged, count)


def search_examples_balanced(query_text, config, detected_types=None):
    """
    Балансированная выборка примеров по типам заданий.
    Сохранена для совместимости, но в основной архитектуре не используется —
    ИИ делает отдельные вызовы для разных типов.
    """
    if not detected_types:
        return search_examples(query_text, config)

    count_total = config.get('example_count', 5)
    pool_size = config.get('example_pool', 15)
    domain_tags = config.get('tags', [])
    tag_mode = config.get('tag_mode', 'include')
    example_threshold = config.get('example_threshold', config.get('threshold', 0.5))

    query_vector = get_embedding(query_text)
    if not query_vector:
        return []

    conn = get_db()
    cursor = conn.cursor()
    sql = ("SELECT id, title, content, keywords, embedding "
           "FROM knowledge_base WHERE embedding IS NOT NULL "
           "AND type = 'example'")
    params = []
    
    if domain_tags:
        if tag_mode == 'exclude':
            tag_conditions = " OR ".join(["keywords ILIKE %s" for _ in domain_tags])
            sql += f" AND NOT ({tag_conditions})"
            params.extend([f"%{t}%" for t in domain_tags])
        else:
            tag_conditions = " OR ".join(["keywords ILIKE %s" for _ in domain_tags])
            sql += f" AND ({tag_conditions})"
            params.extend([f"%{t}%" for t in domain_tags])
    
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    scored = []
    for row in rows:
        try:
            db_vec = json.loads(row['embedding'])
            score = cosine_similarity(query_vector, db_vec)
            if score >= example_threshold:
                scored.append((row, score))
        except Exception:
            continue

    type_buckets = {}
    for row, score in scored:
        kws = row.get('keywords', '') or ''
        for _, type_num in detected_types:
            if matches_task_type(kws, type_num):
                type_buckets.setdefault(type_num, []).append((row, score))
                break

    for tn in type_buckets:
        type_buckets[tn].sort(key=lambda x: x[1], reverse=True)

    results = []
    num_types = len(detected_types)
    
    for type_count, type_num in detected_types:
        bucket = type_buckets.get(type_num, [])
        target = type_count or max(1, count_total // num_types)
        if not bucket:
            continue
        pool = bucket[:pool_size]
        if len(pool) <= target:
            results.extend(pool)
        else:
            results.extend(random.sample(pool, target))

    if not results:
        return search_examples(query_text, config)

    return [{'id': r['id'], 'title': r['title'],
             'content': r['content'], 'score': s} for r, s in results]


def search_knowledge(query):
    """Старый полнотекстовый поиск (для обратной совместимости)."""
    conn = get_db()
    cursor = conn.cursor()
    keywords = [kw for kw in query.split() if len(kw) > 3]
    if not keywords:
        return []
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
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content, keywords FROM knowledge_base")
    rows = cursor.fetchall()
    updated_count = 0
    for row in rows:
        text_for_embedding = f"{row['title']}. {row['content']}"
        if row.get('keywords'):
            text_for_embedding += f"\n\nТеги: {row['keywords']}"
            
        embedding = get_embedding(text_for_embedding)
        if embedding:
            embedding_json = json.dumps(embedding)
            cursor.execute("UPDATE knowledge_base SET embedding=%s WHERE id=%s", (embedding_json, row['id']))
            updated_count += 1
    conn.commit()
    conn.close()
    return f"Обновлено {updated_count} статей (с учётом тегов)."
