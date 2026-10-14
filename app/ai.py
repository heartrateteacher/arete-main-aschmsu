import requests
import json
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

    try:
        response = requests.post(Config.API_URL, headers=headers, json=data, timeout=300)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"[ERROR] API {response.status_code}: {response.text[:300]}")
            return None
    except requests.Timeout:
        return None
    except Exception as e:
        print(f"[ERROR] AI exception: {e}")
        return None

def query_ai(messages):
    """Простой вызов — возвращает только текст."""
    result = query_ai_raw(messages)
    if result:
        return result['choices'][0]['message']['content']
    return "Ошибка: нет ответа от ИИ."

def ask_ai_chat(user_message, system_prompt=None):
    if system_prompt is None:
        system_prompt = "Ты опытный педагог. Отвечай на русском. Формулы в LaTeX ($...$)."
    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_message}]
    result = query_ai_raw(messages)
    if result:
        return result['choices'][0]['message']['content']
    return "Ошибка: нет ответа от ИИ."

def chat_with_ai(messages, tools=None, temperature=0.7):
    """
    Мульти-тур чат с поддержкой vision и function calling.
    messages — список сообщений (включая system).
    Возвращает dict: {text, tool_calls, raw}
    """
    result = query_ai_raw(messages, tools=tools, temperature=temperature)
    if not result:
        return {"text": "Ошибка: нет ответа от ИИ.", "tool_calls": [], "raw": None}
    
    choice = result['choices'][0]['message']
    text = choice.get('content') or ""
    tool_calls = choice.get('tool_calls') or []
    
    # Парсим tool_calls
    parsed_calls = []
    for tc in tool_calls:
        fn = tc.get('function', {})
        name = fn.get('name', '')
        try:
            args = json.loads(fn.get('arguments', '{}'))
        except json.JSONDecodeError:
            args = {}
        parsed_calls.append({"name": name, "args": args})
    
    return {"text": text, "tool_calls": parsed_calls, "raw": result}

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
