import requests
import json
import re
import uuid
import numpy as np
import time
from app.config import Config


import time

def query_ai_raw(messages, tools=None, temperature=0.7, max_tokens=8192,
                 model=None, top_p=None, top_k=None, enable_reasoning=False,
                 frequency_penalty=None, presence_penalty=None,
                 log_context=None):
    """Низкоуровневый вызов API. Возвращает полный JSON-ответ."""
    import uuid
    start_time = time.time()
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {Config.API_KEY}"}

    data = {
        "model": model or Config.MODEL_NAME,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "venice_parameters": {
            "enable_reasoning": enable_reasoning
        }
    }

    if top_p is not None:
        data["top_p"] = top_p
    if top_k is not None:
        data["top_k"] = top_k
    if frequency_penalty is not None:
        data["frequency_penalty"] = frequency_penalty
    if presence_penalty is not None:
        data["presence_penalty"] = presence_penalty

    if tools:
        data["tools"] = tools
        data["tool_choice"] = "auto"

    print(f"[AI DEBUG] Отправка запроса. Сообщений: {len(messages)}, модель: {data['model']}")

    system_prompt = ""
    for msg in messages:
        if msg.get('role') == 'system':
            system_prompt = msg.get('content', '')
            break

    log_parameters = {
        'temperature': temperature,
        'max_tokens': max_tokens,
        'top_p': top_p,
        'top_k': top_k,
        'enable_reasoning': enable_reasoning,
        'frequency_penalty': frequency_penalty,
        'presence_penalty': presence_penalty
    }

    # Генерируем group_id если нет в log_context
    request_group_id = None
    if log_context:
        request_group_id = log_context.get('request_group_id')

    try:
        response = requests.post(Config.API_URL, headers=headers, json=data, timeout=300)
        duration_ms = int((time.time() - start_time) * 1000)

        if response.status_code == 200:
            result = response.json()
            
            usage = result.get('usage', {})
            prompt_tokens = usage.get('prompt_tokens', 0)
            completion_tokens = usage.get('completion_tokens', 0)
            total_tokens = usage.get('total_tokens', 0)

            if not prompt_tokens:
                prompt_tokens = sum(len(str(m.get('content', ''))) for m in messages) // 3
            if not completion_tokens:
                msg = result['choices'][0].get('message', {})
                content = msg.get('content') or ''
                completion_tokens = len(content) // 3

            if log_context:
                try:
                    from app.models.ai_logs import add_ai_log
                    msg = result['choices'][0].get('message', {})
                    # === ИЗВЛЕКАЕМ REASONING ===
                    reasoning_content = msg.get('reasoning_content') or msg.get('reasoning') or ''
                    add_ai_log(
                        user_id=log_context.get('user_id'),
                        endpoint=log_context.get('endpoint', 'unknown'),
                        model=data['model'],
                        system_prompt=system_prompt,
                        messages=messages,
                        tools=tools,
                        parameters=log_parameters,
                        response_raw=json.dumps(result, ensure_ascii=False),
                        response_content=msg.get('content', ''),
                        tool_calls=msg.get('tool_calls', []),
                        finish_reason=result['choices'][0].get('finish_reason'),
                        duration_ms=duration_ms,
                        prompt_tokens=prompt_tokens,
                        completion_tokens=completion_tokens,
                        total_tokens=total_tokens or (prompt_tokens + completion_tokens),
                        status='success',
                        error_message=None,
                        reasoning_content=reasoning_content,
                        request_group_id=request_group_id
                    )
                except Exception as e:
                    print(f"[AI LOG ERROR] {e}")

            return result
        else:
            print(f"[AI ERROR] API {response.status_code}: {response.text[:500]}")
            if log_context:
                try:
                    from app.models.ai_logs import add_ai_log
                    add_ai_log(
                        user_id=log_context.get('user_id'),
                        endpoint=log_context.get('endpoint', 'unknown'),
                        model=data['model'],
                        system_prompt=system_prompt,
                        messages=messages,
                        tools=tools,
                        parameters=log_parameters,
                        response_raw=response.text[:5000],
                        response_content=None,
                        tool_calls=None,
                        finish_reason=None,
                        duration_ms=duration_ms,
                        prompt_tokens=0,
                        completion_tokens=0,
                        total_tokens=0,
                        status='error',
                        error_message=f"HTTP {response.status_code}: {response.text[:500]}",
                        reasoning_content=None,
                        request_group_id=request_group_id
                    )
                except Exception as e:
                    print(f"[AI LOG ERROR] {e}")
            return None
    except requests.Timeout:
        duration_ms = int((time.time() - start_time) * 1000)
        print(f"[AI ERROR] Таймаут")
        if log_context:
            try:
                from app.models.ai_logs import add_ai_log
                add_ai_log(
                    user_id=log_context.get('user_id'),
                    endpoint=log_context.get('endpoint', 'unknown'),
                    model=data['model'],
                    system_prompt=system_prompt,
                    messages=messages,
                    tools=tools,
                    parameters=log_parameters,
                    response_raw=None,
                    response_content=None,
                    tool_calls=None,
                    finish_reason=None,
                    duration_ms=duration_ms,
                    prompt_tokens=0,
                    completion_tokens=0,
                    total_tokens=0,
                    status='error',
                    error_message='Таймаут запроса',
                    reasoning_content=None,
                    request_group_id=request_group_id
                )
            except Exception as e:
                print(f"[AI LOG ERROR] {e}")
        return None
    except Exception as e:
        duration_ms = int((time.time() - start_time) * 1000)
        print(f"[AI ERROR] Исключение: {e}")
        if log_context:
            try:
                from app.models.ai_logs import add_ai_log
                add_ai_log(
                    user_id=log_context.get('user_id'),
                    endpoint=log_context.get('endpoint', 'unknown'),
                    model=data['model'],
                    system_prompt=system_prompt,
                    messages=messages,
                    tools=tools,
                    parameters=log_parameters,
                    response_raw=None,
                    response_content=None,
                    tool_calls=None,
                    finish_reason=None,
                    duration_ms=duration_ms,
                    prompt_tokens=0,
                    completion_tokens=0,
                    total_tokens=0,
                    status='error',
                    error_message=str(e),
                    reasoning_content=None,
                    request_group_id=request_group_id
                )
            except Exception as log_e:
                print(f"[AI LOG ERROR] {log_e}")
        return None


def ask_ai_chat(user_message, system_prompt=None, log_context=None):
    if system_prompt is None:
        system_prompt = "Ты опытный педагог. Отвечай на русском. Формулы в LaTeX ($...$)."
    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_message}]
    result = query_ai_raw(messages, log_context=log_context)
    if result:
        msg = result['choices'][0]['message']
        return msg.get('content') or msg.get('reasoning_content') or msg.get('reasoning') or ""
    return "Ошибка: нет ответа от ИИ."


def query_ai(messages):
    result = query_ai_raw(messages)
    if result:
        msg = result['choices'][0]['message']
        return msg.get('content') or msg.get('reasoning_content') or msg.get('reasoning') or ""
    return "Ошибка: нет ответа от ИИ."


def chat_with_ai(messages, tools=None, temperature=0.7, max_tokens=16000,
                 model=None, top_p=None, top_k=None, enable_reasoning=False,
                 frequency_penalty=None, presence_penalty=None,
                 log_context=None):
    """
    Мульти-тур чат с поддержкой vision и function calling.
    Возвращает dict: {text, tool_calls, raw}
    """

    def process_result(result):
        if not result or not result.get('choices'):
            print("[AI DEBUG] process_result: no choices in response")
            return None, "No choices in response"

        choice = result['choices'][0]
        msg = choice.get('message', {})
        finish_reason = choice.get('finish_reason', 'unknown')

        raw_content = msg.get('content') or ""
        text = filter_reasoning_from_content(raw_content)

        # Fallback: если content был пустым — пробуем reasoning_content
        if not raw_content.strip():
            reasoning = msg.get('reasoning_content') or msg.get('reasoning') or ""
            if reasoning:
                print(f"[AI DEBUG] Content был пустым, использую reasoning_content ({len(reasoning)} симв)")
                text = reasoning.strip()

        # Если текст всё ещё пустой но есть tool_calls — это нормально
        tool_calls_raw = msg.get('tool_calls') or []

        parsed_calls = []
        for tc in tool_calls_raw:
            fn = tc.get('function', {})
            name = fn.get('name', '')
            try:
                args = json.loads(fn.get('arguments', '{}'))
            except json.JSONDecodeError:
                args = {}
            parsed_calls.append({"name": name, "args": args})

        # Fallback: парсим tool_call из текста
        if not parsed_calls and text:
            fallback = parse_fallback_tool_call(text)
            if fallback:
                parsed_calls = [fallback]
                text = remove_json_block(text)

        is_empty = not text and not parsed_calls

        if is_empty:
            print(f"[AI DEBUG] ПУСТОЙ ОТВЕТ. finish_reason={finish_reason}, raw_content_len={len(raw_content)}, has_reasoning={bool(msg.get('reasoning_content'))}")

        return {
            "text": text,
            "tool_calls": parsed_calls,
            "raw": result,
            "finish_reason": finish_reason,
            "is_empty": is_empty
        }, None

    def filter_reasoning_from_content(content):
      """Удаляет блоки reasoning из контента. Работает для Venice.ai API."""
      if not content:
          return ""
      
      # 0. Удаляем NUL-байты
      content = content.replace('\x00', '')
  
      # 1. Удаляем ENCRYPTED_REASONING маркеры
      content = re.sub(r'ENCRYPTED_REASONING__[^\n]*', '', content)
  
      # 2. Удаляем блоки с reasoning: (старый формат)
      lines = content.split('\n')
      filtered_lines = []
      in_reasoning_block = False
      for line in lines:
          stripped = line.strip()
          if stripped.lower().startswith('reasoning:'):
              in_reasoning_block = True
              continue
          if in_reasoning_block:
              if stripped == '':
                  in_reasoning_block = False
              continue
          filtered_lines.append(line)
  
      content = '\n'.join(filtered_lines)
  
      # 3. Удаляем блоки рассуждений Venice.ai (начинаются с заголовка в жирном шрифте)
      content = re.sub(r'\*\*[^*]+\*\*\n\nI want to.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      
      # 4. Удаляем блоки, начинающиеся с типичных фраз reasoning Venice.ai
      content = re.sub(r'\n\nI want to.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\nI\'m considering.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\nI need.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\nI find.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\nI try.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\nInstead, I.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\nHowever, I.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\nTherefore, I.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\nSo I.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\nBut I.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      
      # 5. Удаляем блоки с кодом/вычислениями, если они выглядят как reasoning
      content = re.sub(r'\n\n.*?considering.*?coefficients.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\n.*?leads to.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\n.*?results in.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\n.*?yields.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
      content = re.sub(r'\n\n.*?feels.*?(?=\n\n|\n[A-Z][a-z])', '', content, flags=re.DOTALL)
  
      # 6. Подчищаем пустые строки
      content = re.sub(r'\n{3,}', '\n\n', content)
      content = re.sub(r'\n{2,}', '\n', content)
  
      return content.strip()
  
    # Собираем параметры для query_ai_raw
    ai_params = {
        'temperature': temperature,
        'max_tokens': max_tokens,
        'model': model,
        'top_p': top_p,
        'top_k': top_k,
        'enable_reasoning': enable_reasoning,
        'frequency_penalty': frequency_penalty,
        'presence_penalty': presence_penalty,
    }

    # === ПОПЫТКА 1 ===
    print("[AI DEBUG] Отправка запроса (попытка 1)...")
    raw_result = query_ai_raw(messages, tools=tools, log_context=log_context, **ai_params)
    processed, error = process_result(raw_result)

    if error:
        print("[AI DEBUG] Попытка 1 провалена: " + str(error))
    else:
        print(f"[AI DEBUG] Попытка 1: finish_reason={processed['finish_reason']}, text={len(processed['text'])} симв, tool_calls={len(processed['tool_calls'])}")

    # === ПОВТОРНЫЙ ЗАПРОС ЕСЛИ ПУСТО ===
    if error or (processed and processed["is_empty"]):
        print("[AI DEBUG] Ответ пустой или ошибка. Ждем 1 сек и повторяем...")
        time.sleep(1)

        print("[AI DEBUG] Отправка запроса (попытка 2)...")
        raw_result = query_ai_raw(messages, tools=tools, log_context=log_context, **ai_params)
        processed, error = process_result(raw_result)

        if error:
            print("[AI DEBUG] Попытка 2 провалена: " + str(error))
            return {"text": "Ошибка: нет ответа от ИИ. Попробуйте позже.", "tool_calls": [], "raw": None}
        else:
            print(f"[AI DEBUG] Попытка 2: finish_reason={processed['finish_reason']}, text={len(processed['text'])} симв, tool_calls={len(processed['tool_calls'])}")

    # Если после всех попыток всё ещё пусто
    if processed["is_empty"]:
        print("[AI DEBUG] Ответ так и остался пустым после повторной попытки.")
        if processed["finish_reason"] == "length":
            return {"text": "Ответ обрезан из-за ограничения длины. Увеличьте max_tokens в настройках чата.", "tool_calls": [], "raw": raw_result}
        return {"text": "ИИ вернул пустой ответ. Попробуйте переформулировать запрос или измените параметры в настройках чата.", "tool_calls": [], "raw": raw_result}

    return {"text": processed["text"], "tool_calls": processed["tool_calls"], "raw": processed["raw"]}


def parse_fallback_tool_call(text):
    """Ищет в тексте JSON-блок с вызовом функции."""
    json_match = re.search(r'```json\s*\n(.*?)\n```', text, re.DOTALL)
    if not json_match:
        json_match = re.search(r'\{[^{}]*"content"\s*:\s*"[^"]*".*\}', text, re.DOTALL)

    if not json_match:
        return None

    json_str = json_match.group(1) if json_match.lastindex else json_match.group(0)

    try:
        parsed = json.loads(json_str)
    except json.JSONDecodeError:
        return None

    if 'name' in parsed and parsed['name'] == 'update_collection':
        return {"name": "update_collection", "args": parsed.get('args', {})}

    if 'content' in parsed and isinstance(parsed['content'], str):
        return {"name": "update_collection", "args": {"content": parsed['content']}}

    return None


def remove_json_block(text):
    """Удаляет JSON-блок из текста."""
    cleaned = re.sub(r'```json\s*\n.*?\n```', '', text, flags=re.DOTALL)
    cleaned = re.sub(r'```\s*\n\{.*?\}\n```', '', cleaned, flags=re.DOTALL)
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

            if isinstance(result, dict) and 'images' in result:
                images = result['images']
                if images and isinstance(images, list) and len(images) > 0:
                    img = images[0]
                    if isinstance(img, dict) and 'image' in img and isinstance(img['image'], str):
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
