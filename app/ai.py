import requests
import json
import re
import numpy as np
from app.config import Config

def query_ai_raw(messages, tools=None, temperature=0.7, max_tokens=8192):
    """Низкоуровневый вызов API. Возвращает полный JSON-ответ."""
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {Config.API_KEY}"}
    data = {
        "model": Config.MODEL_NAME,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    if tools:
        data["tools"] = tools
        data["tool_choice"] = "auto"

    print(f"[AI DEBUG] Отправка запроса. Сообщений: {len(messages)}")
    print(f"[AI DEBUG] Tools: {'да' if tools else 'нет'}")

    try:
        response = requests.post(Config.API_URL, headers=headers, json=data, timeout=300)
        print(f"[AI DEBUG] Статус: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print(f"[AI DEBUG] Ключи ответа: {list(result.keys())}")
            if 'choices' in result:
                msg = result['choices'][0].get('message', {})
                print(f"[AI DEBUG] Ключи message: {list(msg.keys())}")
                print(f"[AI DEBUG] content: {(msg.get('content') or '')[:200]}")
                print(f"[AI DEBUG] reasoning: {(msg.get('reasoning') or '')[:200]}")
                print(f"[AI DEBUG] tool_calls: {msg.get('tool_calls')}")
            return result
        else:
            print(f"[AI ERROR] API {response.status_code}: {response.text[:500]}")
            return None
    except requests.Timeout:
        print(f"[AI ERROR] Таймаут")
        return None
    except Exception as e:
        print(f"[AI ERROR] Исключение: {e}")
        return None

def query_ai(messages):
    result = query_ai_raw(messages)
    if result:
        msg = result['choices'][0]['message']
        return msg.get('content') or msg.get('reasoning') or ""
    return "Ошибка: нет ответа от ИИ."

def ask_ai_chat(user_message, system_prompt=None):
    if system_prompt is None:
        system_prompt = "Ты опытный педагог. Отвечай на русском. Формулы в LaTeX ($...$)."
    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_message}]
    result = query_ai_raw(messages)
    if result:
        msg = result['choices'][0]['message']
        return msg.get('content') or msg.get('reasoning') or ""
    return "Ошибка: нет ответа от ИИ."

def chat_with_ai(messages, tools=None, temperature=0.7):
    """
    Мульти-тур чат с поддержкой vision и function calling.
    Возвращает dict: {text, tool_calls, raw}
    """
    result = query_ai_raw(messages, tools=tools, temperature=temperature)
    if not result:
        return {"text": "Ошибка: нет ответа от ИИ.", "tool_calls": [], "raw": None}

    choice = result['choices'][0]
    msg = choice.get('message', {})

    # Берём content, а если пусто — reasoning
    text = msg.get('content') or msg.get('reasoning') or ""
    tool_calls_raw = msg.get('tool_calls') or []

    # Парсим tool_calls
    parsed_calls = []
    for tc in tool_calls_raw:
        fn = tc.get('function', {})
        name = fn.get('name', '')
        try:
            args = json.loads(fn.get('arguments', '{}'))
        except json.JSONDecodeError:
            args = {}
        parsed_calls.append({"name": name, "args": args})

    # Fallback: если tool_calls пустые, но в тексте есть JSON-блок с функцией
    if not parsed_calls and text:
        fallback = parse_fallback_tool_call(text)
        if fallback:
            parsed_calls = [fallback]
            # Удаляем JSON-блок из текста, оставляем только пояснение
            text = remove_json_block(text)

    print(f"[AI DEBUG] Итог: text={len(text)} симв, tool_calls={len(parsed_calls)}")

    return {"text": text, "tool_calls": parsed_calls, "raw": result}


def parse_fallback_tool_call(text):
    """
    Ищет в тексте JSON-блок с вызовом функции.
    Поддерживает форматы:
    - ```json\n{"name": "update_collection", "args": {...}}\n```
    - ```json\n{"content": "..."}\n```  (упрощённый)
    """
    # Ищем json-блок
    json_match = re.search(r'```json\s*\n(.*?)\n```', text, re.DOTALL)
    if not json_match:
        # Ищем просто json без маркера
        json_match = re.search(r'\{[^{}]*"content"\s*:\s*"[^"]*".*\}', text, re.DOTALL)
    
    if not json_match:
        return None

    json_str = json_match.group(1) if json_match.lastindex else json_match.group(0)

    try:
        parsed = json.loads(json_str)
    except json.JSONDecodeError:
        return None

    # Формат 1: {"name": "update_collection", "args": {"content": "..."}}
    if 'name' in parsed and parsed['name'] == 'update_collection':
        return {"name": "update_collection", "args": parsed.get('args', {})}

    # Формат 2: {"content": "..."} — упрощённый
    if 'content' in parsed and isinstance(parsed['content'], str):
        return {"name": "update_collection", "args": {"content": parsed['content']}}

    return None


def remove_json_block(text):
    """Удаляет JSON-блок из текста, оставляя только пояснение."""
    # Удаляем ```json ... ```
    cleaned = re.sub(r'```json\s*\n.*?\n```', '', text, flags=re.DOTALL)
    # Удаляем ``` ... ``` если там был json
    cleaned = re.sub(r'```\s*\n\{.*?\}\n```', '', cleaned, flags=re.DOTALL)
    # Подчищаем пустые строки в конце
    cleaned = cleaned.strip()
    return cleaned if cleaned else "Подборка обновлена."


def get_embedding(text):
    if not text or not text.strip():
        return None
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {Config.API_KEY}"}
    data = {"model": Config.EMBEDDING_MODEL, "input": text}
    try:
        response = requests.post(Config.EMBEDDING_URL, headers=headers, json=data, timeout=30)
        if response.status_code == 200:
            return response.json()['data'][0]['embedding']
        return None
    except Exception as e:
        print(f"Ошибка эмбеддинга: {e}")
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
            cursor.execute("UPDATE knowledge_base SET embedding=%s WHERE id=%s", (embedding_json, row['id']))
            updated_count += 1

    conn.commit()
    conn.close()
    return f"Обновлено {updated_count} статей."
