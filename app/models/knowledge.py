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

    # OR-фильтр по доменным тэгам (include) или NOT-фильтр (exclude)
    if tags:
        if tag_mode == 'exclude':
            # Исключаем статьи, содержащие ЛЮБОЙ из указанных тэгов
            tag_conditions = " OR ".join(["keywords ILIKE %s" for _ in tags])
            sql += f" AND NOT ({tag_conditions})"
            params.extend([f"%{tag}%" for tag in tags])
        else:
            # Включаем статьи, содержащие ХОТЯ БЫ ОДИН из указанных тэгов
            tag_conditions = " OR ".join(["keywords ILIKE %s" for _ in tags])
            sql += f" AND ({tag_conditions})"
            params.extend([f"%{tag}%" for tag in tags])

    # AND-фильтр по extra_tags (каждый тэг должен присутствовать)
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


def matches_task_type(keywords_str, type_num):
    """
    Проверяет, есть ли в keywords тэг, содержащий номер задания типа.
    Точное сопоставление: 'задание 4' не матчит 'задание 14'.
    Универсально для любых экзаменов (ЕГЭ, ОГЭ, вступительные и т.д.).
    """
    if not keywords_str:
        return False
    tags = [t.strip().lower() for t in keywords_str.split(',')]
    # Паттерны для разных формулировок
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
            # Точное совпадение тэга или совпадение конца тэга (с пробелом перед)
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


def search_examples_balanced(query_text, config, detected_types=None):
    """
    Балансированная выборка примеров по типам заданий.
    
    Если detected_types пуст — fallback на search_examples() с обычной логикой.
    Если detected_types есть — для каждого типа:
      1. Фильтруем примеры по тэгу типа (AND с доменными тэгами из config)
      2. Сортируем по векторному сходству
      3. Берём топ pool_size в пул
      4. Выбираем count (или равную долю от example_count) случайных из пула
    
    Универсально: работает для любых нумерованных заданий, не только ЕГЭ.
    """
    if not detected_types:
        return search_examples(query_text, config)

    count_total = config.get('example_count', 5)
    pool_size = config.get('example_pool', 15)
    domain_tags = config.get('tags', [])
    tag_mode = config.get('tag_mode', 'include')
    example_threshold = config.get('example_threshold', config.get('threshold', 0.5))

    # Получаем эмбеддинг запроса один раз
    query_vector = get_embedding(query_text)
    if not query_vector:
        return []

    # Загружаем ВСЕ примеры с доменными тэгами (без порога — порог применим позже)
    conn = get_db()
    cursor = conn.cursor()
    sql = ("SELECT id, title, content, keywords, embedding "
           "FROM knowledge_base WHERE embedding IS NOT NULL "
           "AND type = 'example'")
    params = []
    
    # OR/NOT-фильтр по доменным тэгам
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

    # Считаем векторное сходство для всех
    scored = []
    for row in rows:
        try:
            db_vec = json.loads(row['embedding'])
            score = cosine_similarity(query_vector, db_vec)
            if score >= example_threshold:
                scored.append((row, score))
        except Exception:
            continue

    # Раскладываем по типам заданий
    type_buckets = {}
    for row, score in scored:
        kws = row.get('keywords', '') or ''
        for _, type_num in detected_types:
            if matches_task_type(kws, type_num):
                type_buckets.setdefault(type_num, []).append((row, score))
                break  # пример относится к одному типу

    # Сортируем каждый бакет по релевантности
    for tn in type_buckets:
        type_buckets[tn].sort(key=lambda x: x[1], reverse=True)

    # Выбираем из каждого бакета
    results = []
    num_types = len(detected_types)
    
    for type_count, type_num in detected_types:
        bucket = type_buckets.get(type_num, [])
        # Если для типа указано количество — берём его, иначе делим поровну
        target = type_count or max(1, count_total // num_types)
        if not bucket:
            continue
        pool = bucket[:pool_size]
        if len(pool) <= target:
            results.extend(pool)
        else:
            results.extend(random.sample(pool, target))

    # Если ничего не нашли по типам — fallback на обычный поиск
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
