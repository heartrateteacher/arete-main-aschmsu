import json
import re
import uuid
from flask import Blueprint, render_template, redirect, request, jsonify
from flask_login import login_required, current_user
from app.db import get_db
from app.models.chat import (create_chat, get_chat, get_user_chats, update_chat_title,
                             update_chat_collection, delete_chat, add_message,
                             get_messages, get_messages_for_ai, touch_chat)
from app.models.storage import upload_image_to_storage, allowed_file, delete_image_from_storage
from app.models.catalog import get_generation_prompts, get_prompt_by_id
from app.models.knowledge import search_knowledge_advanced, search_examples
from app.models.students import get_students_by_teacher, get_student, get_all_student_notes
from app.models.collections import save_collection
from app.ai import chat_with_ai, generate_image_via_venice

chat_bp = Blueprint('chat', __name__)

# === ИНСТРУМЕНТЫ ДЛЯ FUNCTION CALLING ===
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "update_collection",
            "description": "Обновить содержимое подборки задач. Вызывай когда пользователь просит создать или изменить подборку. Всегда передавай ПОЛНОЕ содержимое.",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "Полное новое содержимое подборки в HTML. Включай все задачи, не только новые."
                    }
                },
                "required": ["content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_image",
            "description": "Сгенерировать изображение через ИИ. Используй для сложных визуальных элементов, которые нельзя создать через JSXGraph или SVG: физические эксперименты, реальные объекты, сложные иллюстрации. НЕ используй для геометрических чертежей, графиков функций, деревьев событий — для этого есть JSXGraph и SVG.",
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "Детальное описание изображения на английском. Опиши: объекты, их взаимное расположение, стиль (technical drawing, schematic diagram), цвета, подписи если нужны."
                    }
                },
                "required": ["prompt"]
            }
        }
    }
]


# === ПОСТ-ПРОЦЕССИНГ JSXGRAPH ===

def fix_jsxgraph_boundingbox(json_str):
    """Обрезает boundingbox до минимальных размеров +1.5 единицы от краев фигуры."""
    try:
        config = json.loads(json_str)
        if config.get('format') != 'jsxgraph':
            return json_str
        
        board = config.get('board', {})
        points = config.get('points', [])
        if not points:
            return json_str
        
        xs = [p['x'] for p in points if 'x' in p]
        ys = [p['y'] for p in points if 'y' in p]
        if not xs or not ys:
            return json_str
        
        board['xmin'] = min(xs) - 1.5
        board['xmax'] = max(xs) + 1.5
        board['ymin'] = min(ys) - 1.5
        board['ymax'] = max(ys) + 1.5
        
        if 'aspectRatio' in board:
            del board['aspectRatio']
            
        return json.dumps(config)
    except Exception as e:
        print(f"[JSON FIX ERROR] {e}")
        return json_str


def fix_jsxgraph_in_html(html_content):
    """Применяет fix_jsxgraph_boundingbox ко всем data-jsxgraph атрибутам в HTML."""
    def fix_match(match):
        return f"data-jsxgraph='{fix_jsxgraph_boundingbox(match.group(1))}'"
    
    pattern = r"data-jsxgraph=\'([^\']*)\'"
    return re.sub(pattern, fix_match, html_content)


def build_system_prompt(chat, user_message):
    """Собирает system prompt с контекстом."""
    p_data = get_prompt_by_id(chat['prompt_id']) if chat['prompt_id'] else None
    if p_data and p_data['text']:
        system_prompt = p_data['text']
    else:
        system_prompt = "Ты опытный педагог-математик. Отвечай на русском. Формулы в LaTeX ($...$)."

    # Текущая подборка
    collection = chat.get('collection_content') or ""
    if collection.strip():
        system_prompt += "\n\n### Текущее содержимое подборки:\n" + collection
    else:
        system_prompt += "\n\n### Текущее содержимое подборки:\n(пусто — подборка ещё не создана)"

    # Контекст ученика
    if chat.get('student_profile_id'):
        try:
            student = get_student(chat['student_profile_id'], chat['user_id'])
            if student:
                system_prompt += "\n\n### Контекст ученика:\nИмя: " + student['name']
                if student.get('grade'):
                    system_prompt += ", класс: " + str(student['grade'])
                if student.get('goals'):
                    system_prompt += ", цели: " + student['goals']
                notes = get_all_student_notes(chat['student_profile_id'], chat['user_id'])
                if notes:
                    system_prompt += "\nЗаметки:"
                    for note in notes[:10]:
                        system_prompt += "\n- " + note['content']
        except Exception:
            pass

    # Конфиг поиска
    search_config = {'mode': 'vector', 'limit': 3, 'threshold': 0.5}
    if p_data and p_data.get('search_config'):
        try:
            search_config = json.loads(p_data['search_config'])
        except json.JSONDecodeError:
            pass

    if user_message.strip():
        # 1. Статьи с правилами (type='rules')
        found_rules = search_knowledge_advanced(user_message, search_config, type_filter='rules')
        if found_rules:
            system_prompt += "\n\n### Правила и методические указания:"
            for article in found_rules:
                system_prompt += "\n--- " + article['title'] + " ---\n" + article['content'] + "\n"

        # 2. Примеры (type='example') — 5 случайных из 15 релевантных
        found_examples = search_examples(user_message, search_config)
        if found_examples:
            system_prompt += "\n\n### Примеры заданий (референс УСЛОВИЙ, не оформления):"
            for i, example in enumerate(found_examples, 1):
                system_prompt += f"\n--- Пример {i}"
                if example.get('title'):
                    system_prompt += f" ({example['title']})"
                system_prompt += " ---\n" + example['content'] + "\n"

    # === АНАЛИЗ ПРИКРЕПЛЕННЫХ ИЗОБРАЖЕНИЙ ===
    visual_analysis = """
### ВАЖНО: Анализ прикреплённых изображений

Пользователь может прикрепить изображение с заданиями, схемами, формулами или любыми другими материалами.

ПРАВИЛА:
1. **ВСЕГДА** анализируй все изображения, которые прикрепил пользователь в сообщении
2. Если на картинке есть задания — используй ИХ как основу для создания аналогов, не придумывай новые темы
3. Если пользователь просит "аналоги", "похожие задачи", "решить" — используй контент картинки
4. Если пользователь прикрепил формулы/схемы — сохрани их стиль и формат в аналогах
5. Если пользователь прикрепил текст/задания — используй именно эти темы, не отклоняйся
"""
    system_prompt += visual_analysis

    # === ГЛАВНАЯ ИНСТРУКЦИЯ ПО ВИЗУАЛЬНЫМ ЭЛЕМЕНТАМ ===
    visual_guide = """
### Визуальные элементы — ВАЖНО!

У тебя есть 3 инструмента для создания визуальных элементов. ВЫБИРАЙ ПРАВИЛЬНЫЙ:

#### Инструмент 1: JSXGraph (data-jsxgraph) — ГЕОМЕТРИЯ и ГРАФИКИ ФУНКЦИЙ
Используй для: треугольники, окружности, многоугольники, графики функций, координатная плоскость
НЕ используй для: деревьев событий, блок-схем, физических схем, реальных объектов

ПРАВИЛА JSXGRAPH:
1. Bounding box = минимальный размер фигуры + 1-1.5 единицы отступа с каждой стороны
2. НЕ задавай aspectRatio — пропорции определяются bounding box автоматически
3. Для треугольников: используй РЕАЛЬНЫЕ координаты, чтобы треугольник выглядел правильно!
   Не делай все треугольники прямоугольными — это грубая ошибка!
   Произвольный треугольник: A(0,0), B(6,0), C(2,5) — НЕ прямоугольный
   Прямоугольный: A(0,0), B(6,0), C(0,4) — ТОЛЬКО если в условии прямой угол
4. Координаты точек должны соответствовать условию задачи

Пример компактного НЕпрямоугольного треугольника:
<div class="diagram float-right" data-jsxgraph='{"format":"jsxgraph","board":{"xmin":-1,"xmax":7,"ymin":-1,"ymax":6,"axis":false,"grid":false},"points":[{"id":"A","x":0,"y":0,"name":"A"},{"id":"B","x":6,"y":0,"name":"B"},{"id":"C","x":2,"y":5,"name":"C"}],"elements":[{"type":"segment","points":["A","B"]},{"type":"segment","points":["B","C"]},{"type":"segment","points":["C","A"]}]}'></div>

#### Инструмент 2: SVG — ПРОСТЫЕ СХЕМЫ, ДЕРЕВЬЯ, БЛОК-СХЕМЫ
Используй для: дерево событий (теория вероятностей), блок-схемы, схемы движения, простые схемы
НЕ используй для: геометрии, графиков функций, сложных иллюстраций

ПРАВИЛА SVG:
1. Inline SVG внутри <div class="diagram float-right">
2. viewBox: "0 0 W H" (рекомендуется не более 300x250)
3. Используй атрибуты (stroke, fill, font-size), НЕ style="..."
4. Текст: <text x="..." y="..." font-size="13" text-anchor="middle">...</text>

Пример дерева событий:
<div class="diagram float-right"><svg viewBox="0 0 280 200" xmlns="http://www.w3.org/2000/svg">
  <line x1="20" y1="100" x2="120" y2="50" stroke="#333" stroke-width="1.5"/>
  <line x1="20" y1="100" x2="120" y2="150" stroke="#333" stroke-width="1.5"/>
  <line x1="120" y1="50" x2="220" y2="25" stroke="#333" stroke-width="1.5"/>
  <line x1="120" y1="50" x2="220" y2="75" stroke="#333" stroke-width="1.5"/>
  <line x1="120" y1="150" x2="220" y2="125" stroke="#333" stroke-width="1.5"/>
  <line x1="120" y1="150" x2="220" y2="175" stroke="#333" stroke-width="1.5"/>
  <circle cx="20" cy="100" r="4" fill="#333"/>
  <text x="70" y="70" font-size="12" text-anchor="middle">0.6</text>
  <text x="70" y="135" font-size="12" text-anchor="middle">0.4</text>
  <text x="250" y="30" font-size="13" text-anchor="middle">A</text>
  <text x="250" y="80" font-size="13" text-anchor="middle">B</text>
  <text x="250" y="130" font-size="13" text-anchor="middle">C</text>
  <text x="250" y="180" font-size="13" text-anchor="middle">D</text>
</svg></div>

#### Инструмент 3: generate_image — СЛОЖНЫЕ ИЛЛЮСТРАЦИИ

У тебя ЕСТЬ функция generate_image для генерации изображений! Это реальный инструмент, не симуляция.

КОГДА ИСПОЛЬЗОВАТЬ:
- Физические эксперименты (блоки, рычаги, маятники, электрические цепи, оптика)
- Реальные объекты (предметы быта, техника, природа, лаборатории)
- Сложные сцены, которые нельзя нарисовать SVG или JSXGraph
- Когда пользователь явно просит "иллюстрацию", "рисунок", "картинку"

КАК ИСПОЛЬЗОВАТЬ:
1. ВЫЗОВИ функцию generate_image с детальным промптом на АНГЛИЙСКОМ ЯЗЫКЕ
   Пример промпта: "technical drawing of a pulley system with a lever, schematic style, clean lines, labeled parts, physics textbook illustration"
2. Получишь ответ с URL изображения
3. Вставь в подборку: <div class="diagram float-right"><img src="URL" alt="описание на русском"></div>
4. ВЫЗОВИ update_collection с ПОЛНОЙ подборкой (включая картинку)

ПОРЯДОК ДЕЙСТВИЙ ПРИ СОЗДАНИИ ПОДБОРКИ С КАРТИНКОЙ:
1. СНАЧАЛА вызови generate_image
2. Дождись ответа с URL
3. ЗАТЕМ вызови update_collection с ПОЛНОЙ подборкой, включающей <img src="URL">

КРИТИЧЕСКИ ВАЖНЫЕ ПРАВИЛА:
- НЕ говори "не удалось создать изображение" если ты НЕ вызвал generate_image
- НЕ говори "генератор не создал" если ты НЕ пытался его вызвать
- НЕ пропускай генерацию если пользователь просит иллюстрацию
- Если generate_image вернул ошибку — скажи об этом честно, но СНАЧАЛА ПОПРОБУЙ
- Если пользователь просит картинку — ТЫ ОБЯЗАН вызвать generate_image
- НЕ вызывай update_collection пока не получил URL от generate_image (если картинка нужна)

Пример правильного порядка:
Пользователь: "Составь задачу про блок с иллюстрацией"
Ты: [вызываешь generate_image с промптом "physics pulley system diagram..."]
Получаешь: {"success": true, "url": "https://..."}
Ты: [вызываешь update_collection с HTML, включающим <img src="https://...">]
Ты: "Добавил задачу с иллюстрацией блока."

#### Сводка выбора инструмента:
- Геометрическая фигура → JSXGraph
- График функции → JSXGraph
- Дерево событий / вероятности → SVG
- Блок-схема / алгоритм → SVG
- Схема движения (простая) → SVG
- Физический эксперимент → generate_image (ОБЯЗАТЕЛЬНО!)
- Реальный объект / сложная сцена → generate_image (ОБЯЗАТЕЛЬНО!)
- Пользователь просит "иллюстрацию" → generate_image (ОБЯЗАТЕЛЬНО!)
- Таблица → обычный HTML <table>
"""

    system_prompt += visual_guide

    # === ФОРМАТ ПОДБОРКИ ===
    html_format = """
### Формат подборки (HTML с CSS-классами):

Подборка должна быть в HTML. Используй ТОЛЬКО разрешённые CSS-классы.
ЗАПРЕЩЕНО: <script>, <iframe>, inline-стили (style="..."), тег <style>.
ИСКЛЮЧЕНИЕ: inline SVG разрешён (атрибуты stroke, fill, font-size — НЕ style="...").

#### Структура одной задачи:
<div class="task-card">
  <div class="task-number">№1</div>
  [ЧЕРТЁЖ/СХЕМА/КАРТИНКА — если нужен, перед условием]
  <div class="task-condition">Условие задачи. Формулы: $x^2 + y^2 = r^2$</div>
  <div class="task-hint">Подсказка (если нужна)</div>
  <div class="task-solution">Решение. Блочные формулы: $$S = \\pi r^2$$</div>
  <div class="task-answer">Ответ: 42</div>
</div>

#### Доступные CSS-классы:
- task-card — карточка задачи
- task-number — номер задачи
- task-condition — условие задачи
- task-hint — подсказка
- task-solution — решение
- task-answer — ответ
- diagram — контейнер чертежа/схемы/картинки
- diagram float-right — справа с обтеканием (ИСПОЛЬЗУЙ ПО УМОЛЧАНИЮ)
- diagram float-left — слева с обтеканием
- diagram small — 220px
- diagram medium — 320px
- diagram large — на всю ширину
- diagram inline — встроенный в текст
- two-columns — сетка из двух колонок
- task-grid — адаптивная сетка задач

#### Правила:
1. Каждая задача — в отдельном task-card
2. Визуальные элементы ставь ВНУТРИ task-card, ПЕРЕД task-condition
3. По умолчанию используй diagram float-right
4. Формулы: $...$ для инлайн, $$...$$ для блочных
5. Нумерация задач сквозная: №1, №2, №3...

ВАЖНОЕ ПРАВИЛО: Примеры даны как референс УСЛОВИЙ задач.
Используй их для понимания формата и стиля.
Создавай ОРИГИНАЛЬНЫЕ задачи, не копируй условия из примеров.
"""
    system_prompt += html_format

    # Правила работы
    rules = """
### Правила работы:
1. Когда пользователь просит создать или изменить подборку — вызывай функцию update_collection с ПОЛНЫМ HTML-содержимым.
2. ОБЯЗАТЕЛЬНО сопровождай вызов функции кратким текстовым комментарием.
3. Если пользователь просто задаёт вопрос — отвечай текстом без вызова функции.
4. Формулы в LaTeX: $...$ для инлайн, $$...$$ для блочных.
5. Не используй <script>, <iframe>, inline-стили или <style>.
6. Если нужна картинка — СНАЧАЛА вызови generate_image, получи URL, ЗАТЕМ вызови update_collection с URL.
7. НИКОГДА не говори что "не удалось" создать изображение, если не вызвал generate_image.
"""
    system_prompt += rules

    return system_prompt


def process_chat_with_tools(chat_id, messages, max_iterations=7):
    """
    Мульти-тур чат с обработкой tool calls.
    Поддерживает последовательные вызовы: generate_image → update_collection.
    НЕ прерывается после update_collection — даёт ИИ закончить все вызовы.
    """
    collection_updated = False
    collection_content = None
    generated_images = []

    result = None

    try:
        for iteration in range(max_iterations):
            print(f"[CHAT DEBUG] === Iteration {iteration + 1}/{max_iterations} ===")
            
            result = chat_with_ai(messages, tools=TOOLS, temperature=0.7)

            print(f"[CHAT DEBUG] Tool calls: {len(result['tool_calls'])}")
            print(f"[CHAT DEBUG] Text length: {len(result['text'])}")

            # Если ИИ не вызвал инструменты — цикл закончен
            if not result['tool_calls']:
                break

            # Получаем raw tool_calls с ID
            raw_msg = result['raw']['choices'][0]['message'] if result.get('raw') else {}
            tool_calls_raw = raw_msg.get('tool_calls', [])

            # Добавляем assistant message с tool_calls
            assistant_msg = {
                'role': 'assistant',
                'content': result['text'] or '',
            }
            if tool_calls_raw:
                assistant_msg['tool_calls'] = tool_calls_raw
            messages.append(assistant_msg)

            # Обрабатываем каждый tool call
            for i, tc in enumerate(result['tool_calls']):
                # Получаем ID из raw
                tool_call_id = ''
                if i < len(tool_calls_raw):
                    tool_call_id = tool_calls_raw[i].get('id', '')

                tool_result = None

                if tc['name'] == 'update_collection':
                    content = tc['args'].get('content', '')
                    if content:
                        # Постпроцессинг JSXGraph
                        content = fix_jsxgraph_in_html(content)
                        update_chat_collection(chat_id, content)
                        collection_updated = True
                        collection_content = content
                        tool_result = {'success': True, 'message': 'Подборка обновлена'}
                        print(f"[CHAT DEBUG] update_collection: saved {len(content)} chars")
                    else:
                        tool_result = {'error': 'Пустое содержимое подборки'}

                elif tc['name'] == 'generate_image':
                    prompt = tc['args'].get('prompt', '')
                    if not prompt:
                        tool_result = {'error': 'Пустой промпт для генерации'}
                    else:
                        print(f"[CHAT DEBUG] Generating image: {prompt[:100]}...")
                        try:
                            image_url = generate_image_via_venice(prompt)
                            if image_url:
                                generated_images.append(image_url)
                                tool_result = {
                                    'success': True,
                                    'url': image_url,
                                    'instruction': f'Изображение готово. URL: {image_url}. Вставь его в HTML подборки так: <div class="diagram float-right"><img src="{image_url}" alt="описание на русском"></div>. Теперь вызови update_collection с ПОЛНОЙ подборкой, включающей это изображение.'
                                }
                                print(f"[CHAT DEBUG] Image generated: {image_url}")
                            else:
                                tool_result = {'error': 'Не удалось сгенерировать изображение. API вернул ошибку. Создай подборку без картинки или попробуй другой промпт.'}
                                print(f"[CHAT DEBUG] Image generation FAILED")
                        except Exception as e:
                            print(f"[CHAT DEBUG] Image generation exception: {e}")
                            tool_result = {'error': f'Ошибка генерации: {str(e)}'}

                else:
                    tool_result = {'error': f'Неизвестный инструмент: {tc["name"]}'}

                # Добавляем результат инструмента в историю
                messages.append({
                    'role': 'tool',
                    'tool_call_id': tool_call_id,
                    'name': tc['name'],
                    'content': json.dumps(tool_result, ensure_ascii=False)
                })

            # НЕ прерываем цикл после update_collection!
            # Даём ИИ возможность сделать ещё вызовы (например, generate_image)
            # Цикл прерывается только когда ИИ не возвращает tool_calls

        # Если последняя итерация вернула tool_calls (а не текст) — делаем финальный запрос
        # без инструментов, чтобы получить текстовый ответ
        if result and result['tool_calls']:
            print(f"[CHAT DEBUG] Final text request (no tools)")
            result = chat_with_ai(messages, tools=None, temperature=0.7)

    except Exception as e:
        print(f"[CHAT DEBUG] Exception in process_chat_with_tools: {e}")
        import traceback
        traceback.print_exc()
        return {
            'text': f'Ошибка обработки: {str(e)}',
            'collection_updated': False,
            'collection_content': None,
            'generated_images': []
        }

    return {
        'text': result['text'] if result else '',
        'collection_updated': collection_updated,
        'collection_content': collection_content,
        'generated_images': generated_images
    }


@chat_bp.route('/chat')
@login_required
def chat_list():
    chats = get_user_chats(current_user.id)
    return render_template('chat_list.html', chats=chats)


@chat_bp.route('/chat/new')
@login_required
def chat_new():
    prompts = get_generation_prompts()
    default_id = None
    for p in prompts:
        if p['key'] == 'general':
            default_id = p['id']
            break
    if not default_id and prompts:
        default_id = prompts[0]['id']

    student_id = request.args.get('student_id', type=int)
    prompt_id = request.args.get('prompt_id', type=int) or default_id

    chat_id = create_chat(current_user.id, 'Новый чат', student_id, prompt_id)
    return redirect(f'/chat/{chat_id}')


@chat_bp.route('/chat/<int:chat_id>')
@login_required
def chat_view(chat_id):
    chat = get_chat(chat_id, current_user.id)
    if not chat:
        return "Чат не найден", 404

    messages = get_messages(chat_id)
    prompts = get_generation_prompts()
    students = get_students_by_teacher(current_user.id)

    selected_student_name = None
    if chat.get('student_profile_id'):
        try:
            student = get_student(chat['student_profile_id'], current_user.id)
            if student:
                selected_student_name = student['name']
        except Exception:
            pass

    return render_template('chat_view.html',
                          chat=chat,
                          messages=messages,
                          prompts=prompts,
                          students=students,
                          selected_student_name=selected_student_name)


@chat_bp.route('/chat/<int:chat_id>/send', methods=['POST'])
@login_required
def chat_send(chat_id):
    """Отправка сообщения в чат с полной обработкой ошибок."""
    try:
        chat = get_chat(chat_id, current_user.id)
        if not chat:
            return jsonify({"error": "Чат не найден"}), 404

        data = request.get_json()
        if not data:
            return jsonify({"error": "Неверный формат данных"}), 400
            
        user_text = data.get('text', '').strip()
        image_url = data.get('image_url', None)

        print(f"[CHAT DEBUG] Received: text='{user_text[:50]}...', image_url={image_url}")

        if not user_text and not image_url:
            return jsonify({"error": "Пустое сообщение"}), 400

        # Сохраняем сообщение пользователя
        add_message(chat_id, 'user', user_text, image_url)
        touch_chat(chat_id)

        # Собираем system prompt
        system_prompt = build_system_prompt(chat, user_text)
        print(f"[CHAT DEBUG] System prompt length: {len(system_prompt)}")

        # Собираем историю
        history = get_messages_for_ai(chat_id, limit=20)
        print(f"[CHAT DEBUG] History messages: {len(history)}")

        # Логируем последние 3 сообщения
        for i, msg in enumerate(history[-3:]):
            content = msg.get('content')
            if isinstance(content, list):
                types = [item.get('type') for item in content]
                print(f"[CHAT DEBUG] Last msg {i}: role={msg['role']}, multimodal types={types}")
            else:
                print(f"[CHAT DEBUG] Last msg {i}: role={msg['role']}, text_len={len(content) if content else 0}")

        messages = [{"role": "system", "content": system_prompt}] + history

        # === МУЛЬТИ-ТУР ВЫЗОВ С ИНСТРУМЕНТАМИ ===
        tool_result = process_chat_with_tools(chat_id, messages)

        assistant_text = tool_result['text']
        collection_updated = tool_result['collection_updated']

        print(f"[CHAT DEBUG] Final assistant text length: {len(assistant_text)}")
        print(f"[CHAT DEBUG] Collection updated: {collection_updated}")
        print(f"[CHAT DEBUG] Generated images: {len(tool_result['generated_images'])}")

        # Если ИИ вернул tool_call без текста — добавляем заглушку
        if not assistant_text.strip() and collection_updated:
            if tool_result['generated_images']:
                assistant_text = "Подборка обновлена с иллюстрацией ✅ Переключитесь на вкладку «Подборка»."
            else:
                assistant_text = "Подборка обновлена ✅ Переключитесь на вкладку «Подборка»."

        # Fallback: если tool_calls не было, но текст содержит HTML-подборку
        if not collection_updated and assistant_text and len(assistant_text) > 100:
            if looks_like_collection(assistant_text):
                # Постпроцессинг JSXGraph
                assistant_text = fix_jsxgraph_in_html(assistant_text)
                update_chat_collection(chat_id, assistant_text)
                collection_updated = True
                assistant_text = "Подборка обновлена. Смотрите вкладку «Подборка»."

        # Если ответ совсем пустой — выдаём понятное сообщение
        if not assistant_text.strip():
            assistant_text = "ИИ вернул пустой ответ. Попробуйте переформулировать запрос."

        # Сохраняем ответ ассистента
        add_message(chat_id, 'assistant', assistant_text)
        touch_chat(chat_id)

        # Подгружаем обновлённый чат
        chat = get_chat(chat_id, current_user.id)

        return jsonify({
            "assistant_text": assistant_text,
            "collection_updated": collection_updated,
            "collection_content": chat.get('collection_content') or "",
            "collection_title": chat.get('collection_title') or ""
        })

    except Exception as e:
        print(f"[CHAT DEBUG] Exception in chat_send: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "error": f"Ошибка сервера: {str(e)}"
        }), 500


def looks_like_collection(text):
    """Проверяет, похож ли текст на подборку задач (HTML или Markdown)."""
    # HTML-паттерны
    has_task_cards = '<div class="task-card"' in text
    has_task_number = '<div class="task-number"' in text
    if has_task_cards or has_task_number:
        return True

    # Markdown-паттерны
    numbered = len(re.findall(r'^\s*\d+[\.$$]\s', text, re.MULTILINE))
    has_task_word = bool(re.search(r'(?i)задач[аиу]|задание|пример|вариант', text))
    return numbered >= 2 or (has_task_word and len(text) > 200)


@chat_bp.route('/chat/<int:chat_id>/upload', methods=['POST'])
@login_required
def chat_upload_image(chat_id):
    chat = get_chat(chat_id, current_user.id)
    if not chat:
        print("[UPLOAD DEBUG] Чат не найден")
        return jsonify({"error": "Чат не найден"}), 404

    if 'file' not in request.files:
        print("[UPLOAD DEBUG] Нет файла в request.files")
        return jsonify({"error": "Нет файла"}), 400

    file = request.files['file']
    if not file.filename:
        print("[UPLOAD DEBUG] Пустое имя файла")
        return jsonify({"error": "Файл не выбран"}), 400

    if not allowed_file(file.filename):
        print(f"[UPLOAD DEBUG] Недопустимый формат: {file.filename}")
        return jsonify({"error": "Недопустимый формат"}), 400

    content_type = file.content_type or 'image/png'
    file_data = file.read()
    
    print(f"[UPLOAD DEBUG] Загрузка файла: {file.filename}, размер={len(file_data)}, тип={content_type}")

    public_url = upload_image_to_storage(file_data, file.filename, content_type)
    if public_url:
        print(f"[UPLOAD DEBUG] Успех, URL: {public_url}")
        return jsonify({"url": public_url})
    else:
        print("[UPLOAD DEBUG] Ошибка загрузки в Supabase")
        return jsonify({"error": "Ошибка загрузки в хранилище. Проверьте SUPABASE_KEY."}), 500


@chat_bp.route('/chat/<int:chat_id>/collection', methods=['POST'])
@login_required
def chat_update_collection(chat_id):
    chat = get_chat(chat_id, current_user.id)
    if not chat:
        return jsonify({"error": "Чат не найден"}), 404

    data = request.get_json()
    content = data.get('content', '')
    title = data.get('title', None)

    update_chat_collection(chat_id, content, title)
    return jsonify({"success": True})


@chat_bp.route('/chat/<int:chat_id>/title', methods=['POST'])
@login_required
def chat_update_title(chat_id):
    chat = get_chat(chat_id, current_user.id)
    if not chat:
        return jsonify({"error": "Чат не найден"}), 404

    data = request.get_json()
    title = data.get('title', 'Чат')
    update_chat_title(chat_id, title)
    return jsonify({"success": True})


@chat_bp.route('/chat/<int:chat_id>/save-collection', methods=['POST'])
@login_required
def chat_save_to_collections(chat_id):
    """Сохраняет подборку в saved_collections."""
    chat = get_chat(chat_id, current_user.id)
    if not chat:
        return jsonify({"error": "Чат не найден"}), 404

    content = chat.get('collection_content') or ""
    if not content.strip():
        return jsonify({"error": "Подборка пуста"}), 400

    title = chat.get('collection_title') or chat.get('title') or 'Подборка'

    collection_id = save_collection(current_user.id, title, '', content)
    return jsonify({"success": True, "collection_id": collection_id})


@chat_bp.route('/chat/<int:chat_id>/delete', methods=['POST'])
@login_required
def chat_delete(chat_id):
    if delete_chat(chat_id, current_user.id):
        return redirect('/chat')
    return "Нет доступа", 403


@chat_bp.route('/chat/<int:chat_id>/prompt', methods=['POST'])
@login_required
def chat_change_prompt(chat_id):
    """Сменить промпт (специализацию) для чата."""
    chat = get_chat(chat_id, current_user.id)
    if not chat:
        return jsonify({"error": "Чат не найден"}), 404

    prompt_id = request.form.get('prompt_id', type=int)
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE chats SET prompt_id = %s WHERE id = %s", (prompt_id, chat_id))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@chat_bp.route('/chat/<int:chat_id>/print', methods=['POST'])
@login_required
def chat_print(chat_id):
    """Открывает подборку из чата для печати (без сохранения в БД)."""
    chat = get_chat(chat_id, current_user.id)
    if not chat:
        return "Чат не найден", 404
    
    # Берем название и контент из формы (отправлены из браузера)
    title = request.form.get('title') or 'Подборка'
    content = request.form.get('content') or ''
    
    coll = {
        'title': title,
        'content': content
    }
    return render_template('print_collection.html', coll=coll)
