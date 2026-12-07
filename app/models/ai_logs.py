import json
from app.db import get_db

def add_ai_log(user_id, endpoint, model, system_prompt, messages, tools, 
               parameters, response_raw, response_content, tool_calls,
               finish_reason, duration_ms, prompt_tokens, completion_tokens,
               total_tokens, status, error_message,
               reasoning_content=None, request_group_id=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO ai_logs (
            user_id, endpoint, model, system_prompt, messages, tools,
            parameters, response_raw, response_content, tool_calls,
            finish_reason, duration_ms, prompt_tokens, completion_tokens,
            total_tokens, status, error_message, reasoning_content, request_group_id
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    ''', (
        user_id, endpoint, model, system_prompt, 
        json.dumps(messages, ensure_ascii=False) if messages else None,
        json.dumps(tools, ensure_ascii=False) if tools else None,
        json.dumps(parameters, ensure_ascii=False) if parameters else None,
        response_raw, response_content, 
        json.dumps(tool_calls, ensure_ascii=False) if tool_calls else None,
        finish_reason, duration_ms, prompt_tokens, completion_tokens,
        total_tokens, status, error_message,
        reasoning_content, request_group_id
    ))
    conn.commit()
    conn.close()

def get_ai_logs(limit=50, offset=0, endpoint=None, status=None, model=None):
    conn = get_db()
    cursor = conn.cursor()
    sql = "SELECT * FROM ai_logs"
    conditions = []
    params = []
    
    if endpoint:
        conditions.append("endpoint = %s")
        params.append(endpoint)
    if status:
        conditions.append("status = %s")
        params.append(status)
    if model:
        conditions.append("model = %s")
        params.append(model)
    
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    
    sql += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
    params.extend([limit, offset])
    
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_ai_log_by_id(log_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM ai_logs WHERE id = %s", (log_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_logs_by_group(group_id):
    """Возвращает все логи из одной группы (одна цепочка tool calls)."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM ai_logs WHERE request_group_id = %s ORDER BY created_at ASC",
        (group_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_ai_logs_count(endpoint=None, status=None, model=None):
    conn = get_db()
    cursor = conn.cursor()
    sql = "SELECT COUNT(*) as cnt FROM ai_logs"
    conditions = []
    params = []
    
    if endpoint:
        conditions.append("endpoint = %s")
        params.append(endpoint)
    if status:
        conditions.append("status = %s")
        params.append(status)
    if model:
        conditions.append("model = %s")
        params.append(model)
    
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    
    cursor.execute(sql, params)
    count = cursor.fetchone()['cnt']
    conn.close()
    return count

def clear_ai_logs():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM ai_logs")
    conn.commit()
    conn.close()

def get_unique_endpoints():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT endpoint FROM ai_logs WHERE endpoint IS NOT NULL ORDER BY endpoint")
    rows = cursor.fetchall()
    conn.close()
    return [r['endpoint'] for r in rows]

def get_unique_models():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT model FROM ai_logs WHERE model IS NOT NULL ORDER BY model")
    rows = cursor.fetchall()
    conn.close()
    return [r['model'] for r in rows]
