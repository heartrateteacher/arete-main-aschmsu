import requests
import numpy as np
from app.config import Config

def query_ai(messages):
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {Config.API_KEY}"}
    data = {"model": Config.MODEL_NAME, "messages": messages, "temperature": 0.1, "max_tokens": 8192}

    try:
        print(f"[DEBUG] Запрос к API: {Config.API_URL}")
        response = requests.post(Config.API_URL, headers=headers, json=data, timeout=300)
        print(f"[DEBUG] Статус ответа: {response.status_code}")

        if response.status_code == 200:
            result = response.json()['choices'][0]['message']['content']
            print(f"[DEBUG] Успех, длина ответа: {len(result)}")
            return result
        else:
            print(f"[ERROR] API ошибка: {response.status_code} - {response.text}")
            return f"Ошибка API: {response.status_code} - {response.text}"
    except requests.Timeout:
        print(f"[ERROR] Таймаут API")
        return "Ошибка: превышено время ожидания ответа от ИИ."
    except Exception as e:
        print(f"[ERROR] Исключение: {str(e)}")
        return f"Ошибка соединения: {str(e)}"

def ask_ai_chat(user_message, system_prompt=None):
    if system_prompt is None:
        system_prompt = "Ты опытный педагог. Отвечай на русском. Формулы в LaTeX ($...$)."
    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_message}]
    print(f"[DEBUG] Отправка в API. System prompt length: {len(system_prompt)}")
    print(f"[DEBUG] User message: {user_message[:100]}...")
    result = query_ai(messages)
    print(f"[DEBUG] Ответ получен: {result[:100] if result else 'None'}...")
    return result

def get_embedding(text):
    if not text or not text.strip():
        return None

    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {Config.API_KEY}"}
    data = {"model": Config.EMBEDDING_MODEL, "input": text}

    try:
        response = requests.post(Config.EMBEDDING_URL, headers=headers, json=data, timeout=30)
        if response.status_code == 200:
            return response.json()['data'][0]['embedding']
        else:
            print(f"Ошибка эмбеддинга: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"Ошибка соединения при векторизации: {e}")
        return None

def cosine_similarity(v1, v2):
    if not v1 or not v2:
        return 0.0
    vec1 = np.array(v1)
    vec2 = np.array(v2)
    dot_product = np.dot(vec1, vec2)
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot_product / (norm1 * norm2)

def vectorize_all_knowledge():
    from app.models.knowledge import get_all_knowledge_ids_and_texts
    from app.db import get_db

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content FROM knowledge_base")
    rows = cursor.fetchall()

    updated_count = 0
    for row in rows:
        text_to_embed = f"{row['title']}. {row['content']}"
        embedding = get_embedding(text_to_embed)

        if embedding:
            import json
            embedding_json = json.dumps(embedding)
            cursor.execute("UPDATE knowledge_base SET embedding=? WHERE id=?", (embedding_json, row['id']))
            updated_count += 1

    conn.commit()
    conn.close()
    return f"Обновлено {updated_count} статей."
