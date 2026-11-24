import requests
import json
import re
import uuid
import numpy as np
from app.config import Config


def query_ai_raw(messages, tools=None, temperature=0.7, max_tokens=8192):
    """Низкоуровневый вызов API. Возвращает полный JSON-ответ."""
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {Config.API_KEY}"}
    
    multimodal_count = 0
    for i, msg in enumerate(messages):
        content = msg.get('content')
        if isinstance(content, list):
            multimodal_count += 1
            types = [item.get('type', 'unknown') for item in content]
            print(f"[AI DEBUG] Message {i} (role={msg['role']}): multimodal types={types}")
    
    print(f"[AI DEBUG] Multimodal messages: {multimodal_count} из {len(messages)}")
    
    data = {
        "model": Config.MODEL_NAME,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        # Отключаем reasoning, чтобы ИИ не тратил токены на рассуждения
        "venice_parameters": {
            "enable_reasoning": False
        }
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
                print(f"[AI DEBUG] reasoning_content: {(msg.get('reasoning_content') or '')[:200]}")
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


import time
import json

def chat_with_ai(messages, tools=None, temperature=0.7, max_tokens=16000):
    """
    Мульти-тур чат с поддержкой vision и function calling.
    Возвращает dict: {text, tool_calls, raw}
    """
    import time
    import json
    import re

    def process_result(result):
        if not result or not result.get('choices'):
            return None, "No choices in response"
        
        choice = result['choices'][0]
        msg = choice.get('message', {})
        finish_reason = choice.get('finish_reason', 'unknown')

        # Берём content, фильтруем reasoning из него
        raw_content = msg.get('content') or ""
        text = filter_reasoning_from_content(raw_content)
        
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
                text = remove_json_block(text)

        is_empty = not text and not parsed_calls
        return {
            "text": text,
            "tool_calls": parsed_calls,
            "raw": result,
            "finish_reason": finish_reason,
            "is_empty": is_empty
        }, None

    def filter_reasoning_from_content(content):
        """
        Удаляет блоки reasoning из контента, если они попали туда.
        """
        if not content:
            return ""
        
        # Удаляем блок ENCRYPTED_REASONING
        content = re.sub(r'\s*ENCRYPTED_REASONING__[^\n]*\n', '', content)
        
        # Удаляем блоки с reasoning, если они есть в тексте
        content = re.sub(r'\s*reasoning:.*?(?=\n\n|\n[A-Z])', '', content, flags=re.DOTALL)
        
        # Убираем лишние пустые строки
        content = re.sub(r'\n{3,}', '\n\n', content)
        
        return content.strip()

    # === ПОПЫТКА 1 ===
    print("[AI DEBUG] Отправка запроса (попытка 1)...")
    raw_result = query_ai_raw(messages, tools=tools, temperature=temperature, max_tokens=max_tokens)
    processed, error = process_result(raw_result)
    
    if error:
        print("[AI DEBUG] Попытка 1 провалена: " + str(error))
    else:
        print("[AI DEBUG] Попытка 1: finish_reason=" + str(processed["finish_reason"]) + ", text=" + str(len(processed["text"])) + " симв, tool_calls=" + str(len(processed["tool_calls"])))
        if processed["is_empty"]:
            print("[AI DEBUG] ПУСТОЙ ОТВЕТ. finish_reason: " + str(processed["finish_reason"]))

    # === ПОВТОРНЫЙ ЗАПРОС ЕСЛИ ПУСТО ===
    if error or (processed and processed["is_empty"]):
        print("[AI DEBUG] Ответ пустой или ошибка. Ждем 1 сек и повторяем...")
        time.sleep(1)
        
        print("[AI DEBUG] Отправка запроса (попытка 2)...")
        raw_result = query_ai_raw(messages, tools=tools, temperature=temperature, max_tokens=max_tokens)
        processed, error = process_result(raw_result)
        
        if error:
            print("[AI DEBUG] Попытка 2 провалена: " + str(error))
            return {"text": "Ошибка: нет ответа от ИИ. Попробуйте позже.", "tool_calls": [], "raw": None}
        else:
            print("[AI DEBUG] Попытка 2: finish_reason=" + str(processed["finish_reason"]) + ", text=" + str(len(processed["text"])) + " симв, tool_calls=" + str(len(processed["tool_calls"])))

    # Если после всех попыток всё ещё пусто
    if processed["is_empty"]:
        print("[AI DEBUG] Ответ так и остался пустым после повторной попытки.")
        return {"text": "ИИ вернул пустой ответ. Попробуйте переформулировать запрос.", "tool_calls": [], "raw": raw_result}

    return {"text": processed["text"], "tool_calls": processed["tool_calls"], "raw": processed["raw"]}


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


def generate_image_via_venice(prompt, width=768, height=768):
    """Генерация изображения через Venice API и загрузка в Supabase Storage."""
    import base64
    from app.models.storage import upload_image_to_storage

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {Config.API_KEY}"
    }

    data = {
        "model": Config.IMAGE_MODEL,
        "prompt": prompt,
        "width": width,
        "height": height,
        "steps": 30,
        "cfg_scale": 7.5,
        "negative_prompt": "text, watermark, low quality, blurry, distorted, deformed",
        "hide_watermark": True,
        "safe_mode": False,
        "public": False,
        "return_binary": False
    }

    try:
        print(f"[IMAGE DEBUG] Sending request to: {Config.IMAGE_API_URL}")
        print(f"[IMAGE DEBUG] Model: {Config.IMAGE_MODEL}")
        print(f"[IMAGE DEBUG] Prompt: {prompt[:200]}")

        response = requests.post(Config.IMAGE_API_URL, headers=headers, json=data, timeout=120)
        print(f"[IMAGE DEBUG] Status: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print(f"[IMAGE DEBUG] Response keys: {list(result.keys()) if isinstance(result, dict) else type(result)}")

            # Стандартный ответ Venice API: {"images": [{"image": "base64", "image_type": "..."}]}
            if isinstance(result, dict) and 'images' in result:
                images = result['images']
                if images and isinstance(images, list) and len(images) > 0:
                    img = images[0]
                    if isinstance(img, dict) and 'image' in img and isinstance(img['image'], str):
                        # img['image'] содержит base64 строку
                        b64_data = img['image'].split(',')[-1] if ',' in img['image'] else img['image']
                        img_bytes = base64.b64decode(b64_data)
                        content_type = img.get('image_type', 'image/png')
                        ext = content_type.split('/')[-1] if '/' in content_type else 'png'
                        filename = f"generated_{uuid.uuid4().hex[:8]}.{ext}"
                        
                        print(f"[IMAGE DEBUG] Uploading to Supabase: {filename}")
                        public_url = upload_image_to_storage(img_bytes, filename, content_type)
                        
                        if public_url:
                            print(f"[IMAGE DEBUG] Success: {public_url}")
                            return public_url
                        else:
                            print(f"[IMAGE ERROR] Failed to upload to Supabase")
                            return None
            
            # OpenAI-совместимый формат: {"data": [{"url": "..."}]} или {"data": [{"b64_json": "..."}]}
            elif isinstance(result, dict) and 'data' in result:
                data_list = result['data']
                if data_list and isinstance(data_list, list) and len(data_list) > 0:
                    img = data_list[0]
                    if isinstance(img, dict):
                        if 'url' in img:
                            print(f"[IMAGE DEBUG] Got direct URL: {img['url']}")
                            return img['url']
                        elif 'b64_json' in img:
                            img_bytes = base64.b64decode(img['b64_json'])
                            filename = f"generated_{uuid.uuid4().hex[:8]}.png"
                            print(f"[IMAGE DEBUG] Uploading b64_json to Supabase: {filename}")
                            return upload_image_to_storage(img_bytes, filename, 'image/png')

            print(f"[IMAGE ERROR] Unexpected response format: {str(result)[:500]}")
        else:
            print(f"[IMAGE ERROR] {response.status_code}: {response.text[:500]}")

        return None
    except Exception as e:
        print(f"[IMAGE ERROR] Exception: {e}")
        import traceback
        traceback.print_exc()
        return None
