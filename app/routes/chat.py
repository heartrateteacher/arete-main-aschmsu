import json
import re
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

    # === ГЛАВНАЯ ИНСТРУКЦИЯ ПО ВИЗУАЛЬНЫМ ЭЛЕМЕНТАМ ===
    visual_guide = """
### Визуальные элементы — ВАЖНО!

У тебя есть 3 инструмента для создания визуальных элементов. ВЫБИРАЙ ПРАВИЛЬНЫЙ:

#### Инструмент 1: JSXGraph (data-jsxgraph) — ГЕОМЕТРИЯ и ГРАФИКИ ФУНКЦИЙ
Используй для: треугольники, окружности, многоугольники, графики функций, координатная плоскость
НЕ используй для: деревьев событий, блок-схем, физических схем, реальных объектов

ПРАВИЛА JSXGRAPH:
1. Bounding box = минимальный размер фигуры + 1-1.5 единицы отступа с каждой стороны
   ПЛОХО: xmin:-1, xmax:11, ymin:-1, ymax:14 — слишком большой для треугольника 0-10, 0-12
   ХОРОШО: xmin:-1, xmax:7, ymin:-1, ymax:6 — компактно для треугольника с вершинами до (6,5)

**КРИТИЧЕСКИ ВАЖНО: КОМПАКТНЫЙ BOUNDING BOX!**

Вычисляй boundingbox из координат точек с минимальным отступом:

a. **Найди мин/макс координат:**
   - xmin = min(x всех точек) - 1 или 1.5
   - xmax = max(x всех точек) + 1 или 1.5
   - ymin = min(y всех точек) - 1 или 1.5
   - ymax = max(y всех точек) + 1 или 1.5

b. **ПРИМЕРЫ КОМПАКТНЫХ BOUNDING BOX:**
   
   **Треугольник с вершинами (0,0), (6,0), (2,5):**
   ❌ ПЛОХО: xmin:-1, xmax:11, ymin:-1, ymax:14 (слишком большой!)
   ✅ ХОРОШО: xmin:-1, xmax:7, ymin:-1, ymax:6 (компактно!)
   
   **Треугольник с вершинами (0,0), (10,0), (9,12):**
   ❌ ПЛОХО: xmin:-1, xmax:11, ymin:-1, ymax:13 (слишком большой!)
   ✅ ХОРОШО: xmin:-1, xmax:10, ymin:-1, ymax:13 (отступ 1 единица)
   
   **График функции y=x² от -5 до 5:**
   ✅ ХОРОШО: xmin:-5.5, xmax:5.5, ymin:-2, ymax:27

c. **Правила:**
   - boundingbox должен быть МАКСИМАЛЬНО компактным
   - Отступ от крайних точек: НЕ БОЛЬШЕ 1.5 единиц
   - НЕ задавай aspectRatio (пропорции определяются автоматически)
   - Для прямоугольных треугольников координаты должны соответствовать условию задачи

d. **Размеры чертежей:**
   - diagram float-right — ширина 280px (по CSS)
   - diagram float-left — ширина 280px (по CSS)
   - diagram small — ширина 220px
   - diagram medium — ширина 320px
   - diagram large — ширина 100%

Пример компактного треугольника:
<div class="diagram float-right" data-jsxgraph='{"format":"jsxgraph","board":{"xmin":-1,"xmax":7,"ymin":-1,"ymax":6,"axis":false,"grid":false},"points":[{"id":"A","x":0,"y":0,"name":"A"},{"id":"B","x":6,"y":0,"name":"B"},{"id":"C","x":2,"y":5,"name":"C"}],"elements":[{"type":"segment","points":["A","B"]},{"type":"segment","points":["B","C"]},{"type":"segment","points":["C","A"]}]}'></div>

2. НЕ задавай aspectRatio — пропорции определяются bounding box автоматически

3. Для треугольников: используй РЕАЛЬНЫЕ координаты.
   Не делай треугольники прямоугольными, если это не сказано в условии или не вытекает из него — это грубая ошибка! 
   То же касается равнобедренных, равносторонних треугольников.
   То же касается любых фигур с особенностями. Если эти особенности не прописаны в условии задачи или не вытекают из него, то этого не должно быть на чертеже. 
   Произвольный треугольник: A(0,0), B(6,0), C(2,5) — НЕ прямоугольный
   Прямоугольный: A(0,0), B(6,0), C(0,4) — ТОЛЬКО если в условии прямой угол

4. Координаты точек должны соответствовать условию задачи (если даны длины сторон)

5. Точки по умолчанию видны с подписями (name). Не скрывай их без необходимости. Координаты точек не должны быть видны на чертеже. 

Пример компактного НЕпрямоугольного треугольника:
<div class="diagram float-right" data-jsxgraph='{"format":"jsxgraph","board":{"xmin":-1,"xmax":7,"ymin":-1,"ymax":6,"axis":false,"grid":false},"points":[{"id":"A","x":0,"y":0,"name":"A"},{"id":"B","x":6,"y":0,"name":"B"},{"id":"C","x":2,"y":5,"name":"C"}],"elements":[{"type":"segment","points":["A","B"]},{"type":"segment","points":["B","C"]},{"type":"segment","points":["C","A"]}]}'></div>

Пример графика функции:
<div class="diagram float-right" data-jsxgraph='{"format":"jsxgraph","board":{"xmin":-5,"xmax":5,"ymin":-3,"ymax":10,"axis":true,"grid":false},"functions":[{"expr":"x*x","color":"#2c5f2d"}]}'></div>

#### Инструмент 2: SVG — ПРОСТЫЕ СХЕМЫ, ДЕРЕВЬЯ, БЛОК-СХЕМЫ
Используй для: дерево событий (теория вероятностей), блок-схемы, схемы движения, простые схемы
НЕ используй для: геометрии, графиков функций, сложных иллюстраций

ПРАВИЛА SVG:
1. Inline SVG внутри <div class="diagram float-right">
2. viewBox: "0 0 W H" (рекомендуется не более 300x250)
3. Используй атрибуты (stroke, fill, font-size), НЕ style="..."
4. Текст: <text x="..." y="..." font-size="13" text-anchor="middle">...</text>
5. Линии: <line x1="..." y1="..." x2="..." y2="..." stroke="#333" stroke-width="1.5"/>
6. Круги (узлы): <circle cx="..." cy="..." r="4" fill="#333"/>

Пример дерева событий для теории вероятностей:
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

Пример схемы движения (два объекта навстречу):
<div class="diagram float-right"><svg viewBox="0 0 280 100" xmlns="http://www.w3.org/2000/svg">
  <line x1="20" y1="50" x2="260" y2="50" stroke="#333" stroke-width="2"/>
  <polygon points="20,45 20,55 30,50" fill="#2c5f2d"/>
  <polygon points="260,45 260,55 250,50" fill="#c0392b"/>
  <text x="30" y="35" font-size="14" text-anchor="middle">A</text>
  <text x="250" y="35" font-size="14" text-anchor="middle">B</text>
  <text x="140" y="80" font-size="12" text-anchor="middle">S</text>
</svg></div>

#### Инструмент 3: generate_image — СЛОЖНЫЕ ИЛЛЮСТРАЦИИ
Используй для: физические эксперименты, реальные объекты, сложные сцены, которые нельзя нарисовать SVG
НЕ используй для: геометрии, графиков, простых схем (для этого есть JSXGraph и SVG)

ПРОЦЕСС:
1. Вызови функцию generate_image с детальным промптом на АНГЛИЙСКОМ ЯЗЫКЕ
2. Получишь ответ с URL изображения
3. Вставь в подборку: <div class="diagram float-right"><img src="URL" alt="описание"></div>

Промпт должен описывать: объекты, их расположение, стиль (technical drawing, schematic), цвета.

#### Сводка выбора инструмента:
- Геометрическая фигура (треугольник, круг, многоугольник) → JSXGraph
- График функции → JSXGraph
- Дерево событий / вероятности → SVG
- Блок-схема / алгоритм → SVG
- Схема движения (простая) → SVG
- Физический эксперимент → generate_image
- Реальный объект / сложная сцена → generate_image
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
- task-card — карточка задачи (рамка, отступы)
- task-number — номер задачи (зелёный, жирный)
- task-condition — условие задачи
- task-hint — подсказка (жёлтый фон)
- task-solution — решение
- task-answer — ответ (жирный, с разделителем)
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
3. По умолчанию используй diagram float-right (компактно, текст обтекает)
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
2. ОБЯЗАТЕЛЬНО сопровождай вызов функции кратким текстовым комментарием (что сделал, сколько задач).
3. Если пользователь просто задаёт вопрос — отвечай текстом без вызова функции.
4. Формулы в LaTeX: $...$ для инлайн, $$...$$ для блочных.
5. Не используй <script>, <iframe>, inline-стили или <style>.
6. Если нужна картинка — сначала вызови generate_image, дождись URL, затем включи его в update_collection.
"""
    system_prompt += rules

    return system_prompt

def fix_jsxgraph_boundingbox(json_str):
    """Автоматически уменьшает boundingbox до компактных размеров."""
    try:
        config = json.loads(json_str)
        if config.get('format') != 'jsxgraph':
            return json_str
        
        board = config.get('board', {})
        points = config.get('points', [])
        
        if not points:
            return json_str
        
        # Находим реальные min/max координат
        xs = [p['x'] for p in points if 'x' in p]
        ys = [p['y'] for p in points if 'y' in p]
        
        if not xs or not ys:
            return json_str
        
        real_min_x = min(xs)
        real_max_x = max(xs)
        real_min_y = min(ys)
        real_max_y = max(ys)
        
        # Вычисляем новый boundingbox с отступом 1.5 единицы
        board['xmin'] = real_min_x - 1.5
        board['xmax'] = real_max_x + 1.5
        board['ymin'] = real_min_y - 1.5
        board['ymax'] = real_max_y + 1.5
        
        # Удаляем aspectRatio, если ИИ его зачем-то добавил
        if 'aspectRatio' in board:
            del board['aspectRatio']
            
        return json.dumps(config)
    except Exception as e:
        print(f"[JSON FIX ERROR] {e}")
        return json_str

def fix_jsxgraph_in_html(html_content):
    """Находит все data-jsxgraph в HTML и делает их boundingbox компактными."""
    def fix_match(match):
        json_str = match.group(1)
        fixed_json = fix_jsxgraph_boundingbox(json_str)
        return f'data-jsxgraph=\'{fixed_json}\''
    
    # Ищем data-jsxgraph='...' (одинарные кавычки)
    pattern = r'data-jsxgraph=\'([^\']*)\''
    return re.sub(pattern, fix_match, html_content)

def process_chat_with_tools(chat_id, messages, max_iterations=5):
    """
    Мульти-тур чат с обработкой tool calls.
    Поддерживает последовательные вызовы инструментов (generate_image → update_collection).
    """
    collection_updated = False
    collection_content = None
    generated_images = []

    result = None

    for iteration in range(max_iterations):
        result = chat_with_ai(messages, tools=TOOLS, temperature=0.7)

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

        has_update_collection = False

        for i, tc in enumerate(result['tool_calls']):
            # Получаем ID из raw
            tool_call_id = ''
            if i < len(tool_calls_raw):
                tool_call_id = tool_calls_raw[i].get('id', '')

            tool_result = None

            if tc['name'] == 'update_collection':
                has_update_collection = True
                content = tc['args'].get('content', '')
                if content:
                    # === ФИКС ЧЕРТЕЖЕЙ ===
                    content = fix_jsxgraph_in_html(content)
                    
                    update_chat_collection(chat_id, content)
                    collection_updated = True
                    collection_content = content
                    tool_result = {'success': True, 'message': 'Подборка обновлена'}
                else:
                    tool_result = {'error': 'Пустое содержимое подборки'}

            elif tc['name'] == 'generate_image':
                prompt = tc['args'].get('prompt', '')
                if not prompt:
                    tool_result = {'error': 'Пустой промпт для генерации'}
                else:
                    print(f"[CHAT DEBUG] Generating image: {prompt[:100]}...")
                    image_url = generate_image_via_venice(prompt)
                    if image_url:
                        generated_images.append(image_url)
                        tool_result = {'success': True, 'url': image_url}
                        print(f"[CHAT DEBUG] Image generated: {image_url}")
                    else:
                        tool_result = {'error': 'Не удалось сгенерировать изображение. Создай подборку без картинки.'}

            else:
                tool_result = {'error': f'Неизвестный инструмент: {tc["name"]}'}

            # Добавляем результат инструмента
            messages.append({
                'role': 'tool',
                'tool_call_id': tool_call_id,
                'name': tc['name'],
                'content': json.dumps(tool_result, ensure_ascii=False)
            })

        # Если был вызван update_collection — делаем последний запрос без tools для текстового ответа
        if has_update_collection:
            result = chat_with_ai(messages, tools=None, temperature=0.7)
            break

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
    chat = get_chat(chat_id, current_user.id)
    if not chat:
        return jsonify({"error": "Чат не найден"}), 404

    data = request.get_json()
    user_text = data.get('text', '').strip()
    image_url = data.get('image_url', None)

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

    messages = [{"role": "system", "content": system_prompt}] + history

    # === МУЛЬТИ-ТУР ВЫЗОВ С ИНСТРУМЕНТАМИ ===
    tool_result = process_chat_with_tools(chat_id, messages)

    assistant_text = tool_result['text']
    collection_updated = tool_result['collection_updated']

    print(f"[CHAT DEBUG] Assistant text length: {len(assistant_text)}")
    print(f"[CHAT DEBUG] Collection updated: {collection_updated}")
    print(f"[CHAT DEBUG] Generated images: {len(tool_result['generated_images'])}")

    # Если ИИ вернул tool_call без текста — добавляем заглушку
    if not assistant_text.strip() and collection_updated:
        assistant_text = "Подборка обновлена ✅ Переключитесь на вкладку «Подборка»."

    # Fallback: если tool_calls не было, но текст содержит HTML-подборку
    if not collection_updated and assistant_text and len(assistant_text) > 100:
        if looks_like_collection(assistant_text):
            # === ФИКС ЧЕРТЕЖЕЙ В FALLBACK ===
            assistant_text = fix_jsxgraph_in_html(assistant_text)
            
            update_chat_collection(chat_id, assistant_text)
            collection_updated = True
            assistant_text = "Подборка обновлена. Смотрите вкладку «Подборку»."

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
        return jsonify({"error": "Чат не найден"}), 404

    if 'file' not in request.files:
        return jsonify({"error": "Нет файла"}), 400

    file = request.files['file']
    if not file.filename:
        return jsonify({"error": "Файл не выбран"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Недопустимый формат"}), 400

    content_type = file.content_type or 'image/png'
    file_data = file.read()

    public_url = upload_image_to_storage(file_data, file.filename, content_type)
    if public_url:
        return jsonify({"url": public_url})
    else:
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
