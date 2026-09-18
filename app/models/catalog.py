import json
from app.db import get_db

# --- ПРОМПТЫ ---
def get_all_prompts():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, key, text, type FROM generation_prompts ORDER BY name")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_generation_prompts():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, key, text, type, search_config FROM generation_prompts WHERE type='generation' ORDER BY name")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_prompt_by_id(p_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, key, text, type, search_config FROM generation_prompts WHERE id=%s", (p_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_prompt_by_key(key):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT text FROM generation_prompts WHERE key=%s", (key,))
    row = cursor.fetchone()
    conn.close()
    return row['text'] if row else None

def update_prompt(p_id, name, key, text, p_type, search_config=None):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE generation_prompts SET name=%s, key=%s, text=%s, type=%s, search_config=%s WHERE id=%s", (name, key, text, p_type, search_config, p_id))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error updating prompt: {e}")
        return False
    finally:
        conn.close()

def add_prompt(name, key, text, p_type, search_config=None):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO generation_prompts (name, key, text, type, search_config) VALUES (%s, %s, %s, %s, %s)", (name, key, text, p_type, search_config))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error adding prompt: {e}")
        return False
    finally:
        conn.close()

def delete_prompt(p_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM generation_prompts WHERE id=%s", (p_id,))
    conn.commit()
    conn.close()

def get_parse_prompts():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, key, text FROM generation_prompts WHERE type='parsing' ORDER BY name")
    rows = cursor.fetchall()
    conn.close()
    return rows

# --- ПУБЛИЧНЫЕ ПРОМПТЫ ---
def get_public_prompts():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, content, keywords FROM public_prompts ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_public_prompt_by_id(p_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, content, keywords FROM public_prompts WHERE id=%s", (p_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def add_public_prompt(content, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO public_prompts (content, keywords) VALUES (%s, %s)", (content, keywords))
    conn.commit()
    conn.close()

def update_public_prompt(p_id, content, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE public_prompts SET content=%s, keywords=%s WHERE id=%s", (content, keywords, p_id))
    conn.commit()
    conn.close()

def delete_public_prompt(p_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM public_prompts WHERE id=%s", (p_id,))
    conn.commit()
    conn.close()

# --- ИЗБРАННЫЕ ПРОМПТЫ ---
def get_user_prompts(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, content, keywords FROM user_prompts WHERE user_id=%s ORDER BY created_at DESC", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_user_prompt_by_id(p_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, content, keywords FROM user_prompts WHERE id=%s AND user_id=%s", (p_id, user_id))
    row = cursor.fetchone()
    conn.close()
    return row

def add_user_prompt(user_id, content, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO user_prompts (user_id, content, keywords) VALUES (%s, %s, %s) RETURNING id", (user_id, content, keywords))
    p_id = cursor.fetchone()['id']
    conn.commit()
    conn.close()
    return p_id

def update_user_prompt(p_id, user_id, content, keywords):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE user_prompts SET content=%s, keywords=%s WHERE id=%s AND user_id=%s", (content, keywords, p_id, user_id))
    conn.commit()
    conn.close()

def delete_user_prompt(p_id, user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM user_prompts WHERE id=%s AND user_id=%s", (p_id, user_id))
    conn.commit()
    conn.close()

# --- КАТАЛОГ ШАБЛОНОВ ---
def get_catalog_templates():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, keywords, blocks, created_at FROM catalog_templates ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    templates = []
    for row in rows:
        t = dict(row)
        try:
            t['block_count'] = len(json.loads(t['blocks'])) if t['blocks'] else 0
        except:
            t['block_count'] = 0
        templates.append(t)
    return templates

def get_catalog_template_by_id(t_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, keywords, blocks, created_at FROM catalog_templates WHERE id=%s", (t_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def add_catalog_template(title, keywords, blocks):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO catalog_templates (title, keywords, blocks) VALUES (%s, %s, %s)", (title, keywords, blocks))
    conn.commit()
    conn.close()

def update_catalog_template(t_id, title, keywords, blocks):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE catalog_templates SET title=%s, keywords=%s, blocks=%s WHERE id=%s", (title, keywords, blocks, t_id))
    conn.commit()
    conn.close()

def delete_catalog_template(t_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM catalog_templates WHERE id=%s", (t_id,))
    conn.commit()
    conn.close()

def get_catalog_template_keywords():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT keywords FROM catalog_templates WHERE keywords IS NOT NULL AND keywords != ''")
    rows = cursor.fetchall()
    conn.close()
    keywords = set()
    for row in rows:
        if row['keywords']:
            parts = [k.strip().lower() for k in row['keywords'].split(',') if k.strip()]
            keywords.update(parts)
    return sorted(list(keywords))
