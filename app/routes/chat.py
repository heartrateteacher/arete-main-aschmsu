import json
import re
import uuid
from flask import Blueprint, render_template, redirect, request, jsonify
from flask_login import login_required, current_user
from app.db import get_db
from app.models.chat import (create_chat, get_chat, get_user_chats, update_chat_title,
                             update_chat_collection, delete_chat, add_message,
                             get_messages, get_messages_for_ai, touch_chat, update_chat_settings)
from app.models.storage import upload_image_to_storage, allowed_file, delete_image_from_storage
from app.models.catalog import get_generation_prompts, get_prompt_by_id
from app.models.knowledge import (search_knowledge_advanced, search_knowledge_by_keywords,
                                  search_knowledge_hybrid, search_examples, search_examples_hybrid,
                                  search_examples_keywords)
from app.models.students import get_students_by_teacher, get_student, get_all_student_notes
from app.models.groups import get_groups_by_teacher, get_group, get_all_group_notes, get_group_progress_notes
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
            "description": "Сгенерировать изображение через ИИ. Используй для сложных визуальных элементов, которые нельзя создать через JSXGraph или SVG: физические эксперименты, реальные объекты, сложные иллюстрации. НЕ используй для геометрических чертежей, графиков функций, деревьев событий — для этого есть SVG и JSXGraph.",
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "Детальное описание изображения на английском. Опиши: объекты, их взаимное расположение, стиль (technical drawing, schematic diagram или что-то еще), цвета, подписи если нужны."
                    }
                },
                "required": ["prompt"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": """Искать статьи/правила или примеры заданий в базе знаний. ВЫЗЫВАЙ ОБЯЗАТЕЛЬНО перед генерацией задач.

Формируй ТОЧНЫЙ поисковый запрос (query), как если бы ты искал в поисковой системе:
- Указывай экзамен, предмет, тему, при необходимости — номер задания
- Примеры: 'ЕГЭ математика задание 4 вероятность', 'логарифмические уравнения решение', 'показательные уравнения сложные'

ЕСЛИ ПОЛЬЗОВАТЕЛЬ ПРОСИТ РАЗНЫЕ ТИПЫ ИЛИ ТЕМЫ — сделай ОТДЕЛЬНЫЙ вызов для каждой темы/типа.
Примеры:
- '5 заданий типа 2 и 5 заданий типа 5' → 2 вызова: query='ЕГЭ математика задание 2' и query='ЕГЭ математика задание 5'
- 'логарифмические и показательные уравнения' → 2 вызова: query='логарифмические уравнения' и query='показательные уравнения'

Параметр count: сколько результатов вернуть. Ориентируйся на количество запрошенных задач:
- Если просят 5 задач — возьми 5-7 примеров
- Если просят 10 задач — возьми 8-12 примеров
- Если просят более разнообразные задачи — увеличь count
- Без необходимости не увеличивай count — это раздувает контекст

Параметр search_method:
- 'hybrid' (по умолчанию) — векторный поиск + fallback на keywords если ничего не найдено
- 'vector' — только векторный поиск (точнее, но может ничего не найти)
- 'keywords' — только поиск по ключевым словам (если векторный не работает)""",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Точный поисковый запрос. Указывай экзамен, предмет, тему, при необходимости — номер задания."
                    },
                    "type": {
                        "type": "string",
                        "enum": ["rules", "example", "all"],
                        "description": "rules — статьи и правила; example — примеры задач; all — всё. По умолчанию all."
                    },
                    "count": {
                        "type": "integer",
                        "description": "Сколько результатов вернуть. Для примеров 5-10, для правил 2-3. По умолчанию 5."
                    },
                    "search_method": {
                        "type": "string",
                        "enum": ["hybrid", "vector", "keywords"],
                        "description": "Метод поиска: hybrid (по умолчанию), vector, keywords."
                    }
                },
                "required": ["query"]
            }
        }
    }
]


# === КЛАССИФИКАЦИЯ ЗАПРОСОВ ===

def classify_request(text):
    """
    Грубая классификация запроса на сервере (regex).
    Возвращает: 'edit', 'generate', 'explain', 'answer'
    
    edit — изменение подборки, не нужен search
    generate — генерация задач, нужен agentic search
    explain — объяснение темы, сервер делает pre-fetch правил
    answer — простой ответ, не нужен search
    """
    text_lower = text.lower().strip()
    
    # === ИЗМЕНЕНИЕ ПОДБОРКИ ===
    # Сначала проверяем edit — потому что "измени задачу 3" может попасть в generate
    edit_patterns = [
        r'\b(измени|изменить|поменяй|замени|убери|добавь|удали|перенумеруй)\b',
        r'\b(задач[ау]\s*н?\d|задани[ея]\s*н?\d)\b.*\b(измени|поменяй|убери|добавь|замени)',
    ]
    for p in edit_patterns:
        if re.search(p, text_lower):
            return 'edit'
    
    # === ГЕНЕРАЦИЯ ЗАДАЧ ===
    generate_patterns = [
        r'\b(составь|сгенерируй|создай|придумай)\b.*\b(\d+|задач|задан|вариант|пример|уравнен|неравенств)',
        r'\b(сделай|подготовь)\b.*\b(\d+|задач|задан|вариант|пример|уравнен|неравенств)',
        r'\bзадач\w*\s+\d+',
        r'\b(нужно|надо|хочу)\b.*\b(\d+|задач|задан|вариант|пример)',
    ]
    for p in generate_patterns:
        if re.search(p, text_lower):
            return 'generate'
    
    # === ОБЪЯСНЕНИЕ ТЕМЫ ===
    explain_patterns = [
        r'\b(объясни|расскажи|как решать|как решить|что такое|чем отличается|в чём разница)\b',
        r'\b(помоги понять|не понимаю|разбери|покажи как)\b',
    ]
    for p in explain_patterns:
        if re.search(p, text_lower):
            return 'explain'
    
    return 'answer'


def build_rag_context_for_explain(user_text, chat):
    """
    Pre-fetch правил для запросов типа 'explain'.
    Возвращает строку для добавления в user-сообщение.
    """
    p_data = get_prompt_by_id(chat['prompt_id']) if chat.get('prompt_id') else None
    search_config = {'mode': 'vector', 'limit': 3, 'threshold': 0.4}
    if p_data and p_data.get('search_config'):
        try:
            sc = json.loads(p_data['search_config'])
            search_config.update(sc)
        except:
            pass
    search_config['limit'] = 3  # для explain достаточно 3 правил
    
    rules = search_knowledge_hybrid(user_text, search_config, type_filter='rules')
    if rules:
        context = "\n\n### Релевантные правила из базы знаний:\n"
        for r in rules:
            context += f"**{r['title']}**\n{r['content']}\n\n"
        return context
    return ""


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


# === СБОРКА СИСТЕМНОГО ПРОМПТА (СТАБИЛЬНАЯ ЧАСТЬ) ===

def build_system_prompt(chat, user_message):
    """
    Собирает СТАБИЛЬНУЮ часть system prompt — кэшируется Venice API.
    Collection_content вынесен в user-сообщение для улучшения кэширования.
    """
    p_data = get_prompt_by_id(chat['prompt_id']) if chat['prompt_id'] else None
    if p_data and p_data['text']:
        system_prompt = p_data['text']
    else:
        system_prompt = "Ты опытный педагог-методист. Отвечай на русском. Формулы в LaTeX ($...$). По умолчанию чертежи, графики и схемы в svg. Если пользователь попросит иначе - сделай как просит пользователь."

    # === ИНСТРУКЦИЯ ПО AGENTIC RAG ===
    rag_instruction = """
### Инструкция по работе с базой знаний (Agentic RAG) — КРИТИЧЕСКИ ВАЖНО

ПРАВИЛО 1: При генерации задач ВЫ ОБЯЗАНЫ сначала вызвать инструмент `search_knowledge_base`.
СНАЧАЛА поиск, ПОТОМ генерация. Если не вызовете — задачи могут не соответствовать формату.

ПРАВИЛО 2: Формируйте точный поисковый запрос (query):
- Указывайте экзамен, предмет, тему: "ЕГЭ математика задание 4 вероятность"
- Для тематических запросов без номера задания: "логарифмические уравнения решение"
- Для разной сложности: "показательные уравнения сложные"

ПРАВИЛО 3: Если пользователь просит РАЗНЫЕ ТИПЫ или ТЕМЫ — делайте ОТДЕЛЬНЫЙ вызов 
для каждого типа/темы. Не пытайтесь усреднить в один запрос.
Примеры:
- "5 заданий типа 2 и 5 заданий типа 5" → 2 вызова: query="ЕГЭ математика задание 2" 
  и query="ЕГЭ математика задание 5"
- "логарифмические и показательные уравнения" → 2 вызова: 
  query="логарифмические уравнения" и query="показательные уравнения"

ПРАВИЛО 4: Параметр `count` — сколько результатов вернуть. Ориентируйтесь на количество 
запрошенных задач:
- 5 задач → 5-7 примеров
- 10 задач → 8-12 примеров
- Если просят "более разнообразные" → увеличьте count
- Без необходимости не увеличивайте — это раздувает контекст

ПРАВИЛО 5: Если векторный поиск ничего не нашёл — используйте search_method='keywords'.
Если и keywords ничего не нашёл — генерируйте на основе своих знаний.

ПРАВИЛО 6: Не копируйте примеры напрямую. Используйте их как РЕФЕРЕНС формата, 
темы, сложности. Создавайте НОВЫЕ уникальные задачи.
"""
    system_prompt += "\n\n" + rag_instruction

    # === ГАЙД ПО ВИЗУАЛЬНЫМ ЭЛЕМЕНТАМ ===
    visual_guide = """
### Визуальные элементы — ВАЖНО!

У тебя есть 3 инструмента для создания визуальных элементов. ВЫБИРАЙ ПРАВИЛЬНЫЙ:

#### Инструмент 1: SVG — ЧЕРТЕЖИ, ПРОСТЫЕ СХЕМЫ, ДЕРЕВЬЯ, БЛОК-СХЕМЫ
Используй для: чертежей в геометрии, графиков функций, задач с координатной плоскостью или числовой прямой, схем в физике и других, дерево событий (теория вероятностей), блок-схемы, схемы движения, простые схемы
НЕ используй для: сложных иллюстраций

ПРАВИЛА SVG:
1. Inline SVG внутри <div class="diagram float-right">
2. viewBox: "0 0 W H" (рекомендуется не более 300x250)
3. Используй атрибуты (stroke, fill, font-size).
4. Текст: <text x="..." y="..." font-size="16" text-anchor="middle">...</text>
5. Обязательно сопровождай svg код комментариями.
6. Не подписывай стороны многоугольников, не пиши их длины и прочую информацию. Не пиши на чертежах и схемах подсказки к решению; только то, что дано в условии.

Пример дерева событий:
<div class="diagram float-right"><svg viewBox="0 0 600 320" xmlns="http://www.w3.org/2000/svg"> <style>text{font-family:Arial, sans-serif;}</style> 
  <!-- Set A ellipse (contains a, b, c) --> 
  <ellipse cx="250" cy="185" rx="90" ry="35" fill="#ffcc99" opacity="0.5" stroke="#cc6600" stroke-width="2"/> 
  <text x="250" y="240" text-anchor="middle" font-size="18" font-weight="bold" fill="#cc6600">A</text> 
  <!-- Set B ellipse (contains b, c, d) --> 
  <ellipse cx="350" cy="185" rx="90" ry="35" fill="#ffcc99" opacity="0.5" stroke="#cc6600" stroke-width="2"/> 
  <text x="350" y="240" text-anchor="middle" font-size="18" font-weight="bold" fill="#cc6600">B</text> 
  <!-- Root node S --> 
  <circle cx="300" cy="30" r="6" fill="#333"/> 
  <text x="300" y="22" text-anchor="middle" font-size="16" font-weight="bold">S</text> 
  <!-- First level branches --> 
  <line x1="300" y1="36" x2="250" y2="100" stroke="#333" stroke-width="2"/> 
  <line x1="300" y1="36" x2="350" y2="100" stroke="#333" stroke-width="2"/> 
  <text x="250" y="68" font-size="14">0,2</text> 
  <text x="330" y="68" font-size="14">0,8</text> 
  <!-- Second level nodes --> 
  <circle cx="250" cy="100" r="5" fill="#333"/> 
  <circle cx="350" cy="100" r="5" fill="#333"/> 
  <!-- Second level branches (left side) --> 
  <line x1="250" y1="100" x2="220" y2="180" stroke="#333" stroke-width="1.5"/> 
  <line x1="250" y1="100" x2="280" y2="180" stroke="#333" stroke-width="1.5"/> 
  <text x="213" y="142" font-size="13">0,5</text> 
  <text x="267" y="142" font-size="13">0,5</text> 
  <!-- Second level branches (right side) --> 
  <line x1="350" y1="100" x2="320" y2="180" stroke="#333" stroke-width="1.5"/> 
  <line x1="350" y1="100" x2="380" y2="180" stroke="#333" stroke-width="1.5"/> 
  <text x="313" y="142" font-size="13">0,1</text> 
  <text x="367" y="142" font-size="13">0,9</text> 
  <!-- Leaves --> 
  <circle cx="220" cy="180" r="4" fill="#000"/> 
  <text x="220" y="198" text-anchor="middle" font-size="15" font-weight="bold">a</text> 
  <circle cx="280" cy="180" r="4" fill="#000"/> 
  <text x="280" y="198" text-anchor="middle" font-size="15" font-weight="bold">b</text> 
  <circle cx="320" cy="180" r="4" fill="#000"/> 
  <text x="320" y="198" text-anchor="middle" font-size="15" font-weight="bold">c</text> 
  <circle cx="380" cy="180" r="4" fill="#000"/> 
  <text x="380" y="198" text-anchor="middle" font-size="15" font-weight="bold">d</text> 
  </svg></div>

Пример треугольника c отрезком, параллельным стороне: 
<div class="diagram float-right"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 225">
  <!-- Белый фон -->
  <rect width="300" height="225" fill="white"/>
  <!-- ===== ТРЕУГОЛЬНИК ABC ===== -->
  <!-- Сторона AB: от A(160,50) к B(80,370) -->
  <line x1="80" y1="25" x2="40" y2="185" stroke="black" stroke-width="2"/>
  <!-- Сторона BC: от B(80,370) к C(560,330) -->
  <line x1="40" y1="185" x2="280" y2="185" stroke="black" stroke-width="2"/>
  <!-- Сторона AC: от A(160,50) к C(560,330) -->
  <line x1="80" y1="25" x2="280" y2="185" stroke="black" stroke-width="2"/>
  <!-- ===== ОТРЕЗОК DE (ПАРАЛЛЕЛЬНЫЙ AC) ===== -->
  <line x1="54" y1="130" x2="120" y2="185" stroke="black" stroke-width="2"/>
  <!-- ===== ТОЧКИ ===== -->
  <circle cx="80" cy="25"  r="3" fill="black"/> 
  <circle cx="40"  cy="185" r="3" fill="black"/>
  <circle cx="280" cy="185" r="3" fill="black"/>
  <circle cx="54" cy="130" r="3" fill="black"/>
  <circle cx="120" cy="185" r="3" fill="black"/>
  <!-- ===== ПОДПИСИ ВЕРШИН И ТОЧЕК ===== -->
  <text x="74" y="20"   font-size="18" font-weight="bold">A</text>
  <text x="25"  y="205"  font-size="18" font-weight="bold">B</text>
  <text x="280" y="205"  font-size="18" font-weight="bold">C</text>
  <text x="38"  y="129"  font-size="18" font-weight="bold">D</text>
  <text x="115" y="205"  font-size="18" font-weight="bold">E</text>
</svg></div>

#### Инструмент 2: JSXGraph (data-jsxgraph) — если не получается SVG или если пользователь специально просит. 

ПРАВИЛА JSXGRAPH:
1. Bounding box = минимальный размер фигуры + 1-1.5 единицы отступа с каждой стороны
2. НЕ задавай aspectRatio — пропорции определяются bounding box автоматически
3. Для треугольников: используй РЕАЛЬНЫЕ координаты, чтобы треугольник выглядел правильно!
   ЕСЛИ В УСЛОВИИ НЕ СКАЗАНО ИЛИ ИЗ УСЛОВИЯ НЕ СЛЕДУЕТ ПРЯМОЙ УГОЛ, РАВНОБЕДРЕННОСТЬ ИЛИ ДРУГИЕ ОСОБЕННОСТИ ФИГУР - ЧЕРТИ ФИГУРЫ БЕЗ ЭТИХ ОСОБЕННОСТЕЙ
   Произвольный треугольник: A(0,0), B(6,0), C(2,5) — НЕ прямоугольный
   Прямоугольный: A(0,0), B(6,0), C(0,4) — ТОЛЬКО если в условии прямой угол
4. Координаты точек должны хотя бы примерно соответствовать условию задачи.
5. Пользуйся JSXGraph только если svg недостаточно.

Пример компактного НЕпрямоугольного треугольника:
<div class="diagram float-right" data-jsxgraph='{"format":"jsxgraph","board":{"xmin":-1,"xmax":7,"ymin":-1,"ymax":6,"axis":false,"grid":false},"points":[{"id":"A","x":0,"y":0,"name":"A"},{"id":"B","x":6,"y":0,"name":"B"},{"id":"C","x":2,"y":5,"name":"C"}],"elements":[{"type":"segment","points":["A","B"]},{"type":"segment","points":["B","C"]},{"type":"segment","points":["C","A"]}]}'></div>

#### Инструмент 3: generate_image — СЛОЖНЫЕ ИЛЛЮСТРАЦИИ

У тебя ЕСТЬ функция generate_image для генерации изображений! Это реальный инструмент, не симуляция.

КОГДА ИСПОЛЬЗОВАТЬ:
- Физические эксперименты со сложными объектами, где svg будет недостаточно.
- Реальные объекты (предметы быта, техника, природа, лаборатории)
- Сложные сцены, которые нельзя нарисовать SVG или JSXGraph
- Когда пользователь явно просит "иллюстрацию", "рисунок", "картинку"

КАК ИСПОЛЬЗОВАТЬ:
1. ВЫЗОВИ функцию generate_image с детальным промптом на АНГЛИЙСКОМ ЯЗЫКЕ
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

#### Сводка выбора инструмента:
- Геометрическая фигура → SVG, только в крайнем случае, если не получилось или если просит пользователь - JSXGraph
- График функции → SVG, только в крайнем случае, если не получилось или если просит пользователь - JSXGraph
- Дерево событий / вероятности → SVG
- Блок-схема / алгоритм → SVG
- Схема движения (простая) → SVG
- Схема к задаче по физике → SVG
- Сложная иллюстрация к физическому эксперименту → generate_image 
- Реальный объект / сложная сцена → generate_image (ОБЯЗАТЕЛЬНО!)
- Пользователь просит "иллюстрацию" → generate_image (ОБЯЗАТЕЛЬНО!)
- Таблица → обычный HTML <table>
"""
    system_prompt += "\n\n" + visual_guide

    # === ФОРМАТ ПОДБОРКИ ===
    html_format = """
### Формат подборки (HTML с CSS-классами):

Подборка должна быть в HTML. По умолчанию используй ТОЛЬКО разрешённые CSS-классы.
ЗАПРЕЩЕНО: <script>, <iframe>, inline-стили (style="..."), тег <style>.
ИСКЛЮЧЕНИЕ 1: inline SVG разрешён (атрибуты stroke, fill, font-size и прочие).
ИСКЛЮЧЕНИЕ 2: Если пользователь просит какие-то специальные стили для подборки - используй inline-стили (style="...").

#### Структура одной задачи:
<div class="task-card">
  <div class="task-number">№1</div>
  [ЧЕРТЁЖ/СХЕМА/КАРТИНКА — если нужен, перед условием]
  <div class="task-condition">Условие задачи. Формулы: $x^2 + y^2 = r^2$</div>
  <div class="task-hint">Подсказка (если нужна)</div>
  <div class="task-solution">Решение. Блочные формулы: $$S = \\pi r^2$$</div> - ТОЛЬКО ЕСЛИ ПОЛЬЗОВАТЕЛЬ ПОПРОСИЛ!
  <div class="task-answer">Ответ: 42</div> - ТОЛЬКО ЕСЛИ ПОЛЬЗОВАТЕЛЬ ПОПРОСИЛ!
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
6. По умолчанию располагай задачи в одну колонку. Если пользователь попросил другое расположение - сделай, как нужно пользователю.
7. ПО умолчанию не пиши решений и ответов к задачам. Если пользователь попросил привести решения или ответы к каким-то задачам - приведи только к этим задачам. По умолчанию располагай решения и ответы в раскрывающихся блоках под каждой задачой, отдельный блок для решения и отдельный блок для ответа. Если пользователь попросил иначе - сделай, как попросил пользователь. 

ВАЖНОЕ ПРАВИЛО: Примеры (Few Shot) даны как референс УСЛОВИЙ задач.
Используй их для понимания возможного формата заданий, но НЕ ориентируйся на их оформление. По умолчанию, если пользователь не просил, не создавай полные аналоги, создавай как можно более разнообразные задачи на основе предоставленных примеров.
"""
    system_prompt += "\n\n" + html_format

    # === ПРАВИЛА РАБОТЫ ===
    rules = """
### Правила работы:
1. Когда пользователь просит создать или изменить подборку — вызывай функцию update_collection с ПОЛНЫМ HTML-содержимым.
2. ОБЯЗАТЕЛЬНО сопровождай вызов функции кратким текстовым комментарием.
3. Если пользователь просто задаёт вопрос — отвечай текстом без вызова функции.
4. Формулы в LaTeX: $...$ для инлайн, $$...$$ для блочных.
5. Не используй <script>, <iframe>, inline-стили или <style>, если пользователь специально об этом не попросил.
6. Если нужна картинка — СНАЧАЛА вызови generate_image, получи URL, ЗАТЕМ вызови update_collection с URL.
7. НИКОГДА не говори что "не удалось" создать изображение, если не вызвал generate_image.
"""
    system_prompt += "\n\n" + rules

    # === КОНТЕКСТ АДРЕСАТА ===
    if chat.get('student_profile_id'):
        try:
            student = get_student(chat['student_profile_id'], chat['user_id'])
            if student:
                student_context = "\n\n### Контекст ученика:\nИмя: " + student['name']
                if student.get('grade'):
                    student_context += ", класс: " + str(student['grade'])
                if student.get('school'):
                    student_context += ", школа: " + student['school']
                if student.get('goals'):
                    student_context += ", цели: " + student['goals']
                if student.get('subject'):
                    student_context += ", предмет: " + student['subject']
                notes = get_all_student_notes(chat['student_profile_id'], chat['user_id'])
                if notes:
                    student_context += "\nЗаметки учителя об ученике:"
                    for note in notes[:15]:
                        student_context += "\n- " + note['content']
                system_prompt += student_context
        except Exception as e:
            print(f"[CHAT DEBUG] Student context error: {e}")

    if chat.get('group_id'):
        try:
            group = get_group(chat['group_id'], chat['user_id'])
            if group:
                group_context = "\n\n### Контекст группы:\nНазвание: " + group['name']
                if group.get('subject'):
                    group_context += ", предмет: " + group['subject']
                if group.get('notes'):
                    group_context += ", описание: " + group['notes']

                notes = get_all_group_notes(chat['group_id'])
                if notes:
                    group_context += "\nЗаметки о группе:"
                    for note in notes[:15]:
                        group_context += "\n- " + note['content']

                progress_notes = get_group_progress_notes(chat['group_id'])
                if progress_notes:
                    group_context += "\nПрогресс группы:"
                    for note in progress_notes[:15]:
                        group_context += "\n- " + note['content']
                system_prompt += group_context
        except Exception as e:
            print(f"[CHAT DEBUG] Group context error: {e}")

    # collection_content убран из system prompt — добавляется в user-сообщение

    return system_prompt


# === АНАЛИЗ ИЗОБРАЖЕНИЙ ===

def build_image_analysis_instruction():
    """Возвращает инструкцию по анализу изображений для user-сообщения."""
    return """
### ВАЖНО: Анализ прикреплённых изображений

Пользователь может прикрепить изображение с заданиями, схемами, формулами или любыми другими материалами.

ПРАВИЛА:
1. **ВСЕГДА** анализируй все изображения, которые прикрепил пользователь в сообщении
2. Если на картинке есть задания — используй ИХ как основу для создания аналогов. Если пользователь просит "не совсем похожие", "более разнообразные задачи" или что-то похожее - отталкивайся от примеров, но создавай не полностью аналогичные задания.
3. Если пользователь просит "аналоги", "похожие задачи", "решить" — используй контент картинки
4. Если пользователь прикрепил формулы/схемы — сохрани их стиль и формат в аналогах
"""


def process_chat_with_tools(chat, chat_id, messages, max_iterations=7,
                            temperature=0.7, max_tokens=16000,
                            model=None, top_p=None, top_k=None,
                            enable_reasoning=False,
                            frequency_penalty=None, presence_penalty=None):
    """
    Мульти-тур чат с обработкой tool calls.
    chat — объект чата (чтобы не делать лишних запросов к БД)
    """

    log_context = {
        'user_id': chat['user_id'],
        'endpoint': 'chat',
        'request_group_id': str(uuid.uuid4())  # СВЯЗЫВАЕТ ВСЕ ЛОГИ ОДНОЙ ЦЕПОЧКИ
    }

    collection_updated = False
    collection_content = None
    generated_images = []
    result = None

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

    try:
        for iteration in range(max_iterations):
            print(f"[CHAT DEBUG] === Iteration {iteration + 1}/{max_iterations} ===")

            result = chat_with_ai(messages, tools=TOOLS, log_context=log_context, **ai_params)

            print(f"[CHAT DEBUG] Tool calls: {len(result['tool_calls'])}")
            print(f"[CHAT DEBUG] Text length: {len(result['text'])}")

            if not result['tool_calls']:
                break

            raw_msg = result['raw']['choices'][0]['message'] if result.get('raw') else {}
            tool_calls_raw = raw_msg.get('tool_calls', [])

            assistant_msg = {
                'role': 'assistant',
                'content': result['text'] or '',
            }
            if tool_calls_raw:
                assistant_msg['tool_calls'] = tool_calls_raw
            messages.append(assistant_msg)

            for i, tc in enumerate(result['tool_calls']):
                tool_call_id = ''
                if i < len(tool_calls_raw):
                    tool_call_id = tool_calls_raw[i].get('id', '')

                tool_result = None

                if tc['name'] == 'update_collection':
                    content = tc['args'].get('content', '')
                    if content:
                        content = content.replace('\x00', '')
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
                        except Exception as e:
                            print(f"[CHAT DEBUG] Image generation exception: {e}")
                            tool_result = {'error': f'Ошибка генерации: {str(e)}'}

                elif tc['name'] == 'search_knowledge_base':
                    query = tc['args'].get('query', '')
                    count = tc['args'].get('count', 5) or 5
                    search_type = tc['args'].get('type', 'all') or 'all'
                    search_method = tc['args'].get('search_method', 'hybrid') or 'hybrid'
                    
                    if not query:
                        tool_result = {'error': 'Пустой поисковый запрос'}
                    else:
                        print(f"[CHAT DEBUG] Searching KB: method={search_method}, type={search_type}, query={query}, count={count}")
                        try:
                            # Получаем search_config из пресета
                            p_data = get_prompt_by_id(chat['prompt_id']) if chat.get('prompt_id') else None
                            search_config = {
                                'mode': 'vector', 
                                'limit': count, 
                                'threshold': 0.4, 
                                'example_count': count, 
                                'example_pool': max(count * 2, 15)
                            }
                            if p_data and p_data.get('search_config'):
                                try:
                                    sc = json.loads(p_data['search_config'])
                                    search_config.update(sc)
                                except:
                                    pass
                            # Перезаписываем лимиты из args
                            search_config['limit'] = count
                            search_config['example_count'] = count
                            # Убеждаемся, что pool не меньше count
                            if search_config.get('example_pool', 15) < count:
                                search_config['example_pool'] = count * 2
                            
                            found_items = []
                            
                            if search_type in ['rules', 'all']:
                                if search_method == 'vector':
                                    rules = search_knowledge_advanced(query, search_config, type_filter='rules')
                                elif search_method == 'keywords':
                                    rules = search_knowledge_by_keywords(query, search_config, type_filter='rules')
                                else:  # hybrid
                                    rules = search_knowledge_hybrid(query, search_config, type_filter='rules')
                                found_items.extend([
                                    {"type": "rule", "title": r['title'], "content": r['content']} 
                                    for r in rules
                                ])
                            
                            if search_type in ['example', 'all']:
                                if search_method == 'vector':
                                    examples = search_examples(query, search_config)
                                elif search_method == 'keywords':
                                    examples = search_examples_keywords(query, search_config)
                                else:  # hybrid
                                    examples = search_examples_hybrid(query, search_config)
                                found_items.extend([
                                    {"type": "example", "title": e.get('title', 'Пример'), "content": e['content']} 
                                    for e in examples
                                ])
                            
                            if found_items:
                                result_str = "Найденные материалы:\n"
                                for item in found_items:
                                    result_str += f"--- {item['type'].upper()}: {item['title']} ---\n{item['content']}\n\n"
                                tool_result = {'success': True, 'results': result_str}
                                print(f"[CHAT DEBUG] Found {len(found_items)} items for query: {query}")
                            else:
                                tool_result = {'success': True, 'results': 'Ничего не найдено. Создай задачи на основе своих знаний.'}
                        except Exception as e:
                            print(f"[CHAT DEBUG] Search KB error: {e}")
                            import traceback
                            traceback.print_exc()
                            tool_result = {'error': f'Ошибка поиска: {str(e)}'}

                else:
                    tool_result = {'error': f'Неизвестный инструмент: {tc["name"]}'}

                messages.append({
                    'role': 'tool',
                    'tool_call_id': tool_call_id,
                    'name': tc['name'],
                    'content': json.dumps(tool_result, ensure_ascii=False)
                })

        if result and result['tool_calls']:
            print(f"[CHAT DEBUG] Final text request (no tools)")
            result = chat_with_ai(messages, tools=None, log_context=log_context, **ai_params)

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
    groups = get_groups_by_teacher(current_user.id)

    selected_student_name = None
    if chat.get('student_profile_id'):
        try:
            student = get_student(chat['student_profile_id'], current_user.id)
            if student:
                selected_student_name = student['name']
        except Exception:
            pass

    selected_group_name = None
    if chat.get('group_id'):
        try:
            group = get_group(chat['group_id'], current_user.id)
            if group:
                selected_group_name = group['name']
        except Exception:
            pass

    return render_template('chat_view.html',
                          chat=chat,
                          messages=messages,
                          prompts=prompts,
                          students=students,
                          groups=groups,
                          selected_student_name=selected_student_name,
                          selected_group_name=selected_group_name)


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

        if not user_text and not image_url:
            return jsonify({"error": "Пустое сообщение"}), 400

        add_message(chat_id, 'user', user_text, image_url)
        touch_chat(chat_id)

        system_prompt = build_system_prompt(chat, user_text)
        history = get_messages_for_ai(chat_id, limit=20)
        
        last_user_msg = history.pop() if history else None
        
        # === КЛАССИФИКАЦИЯ ЗАПРОСА ===
        request_type = classify_request(user_text)
        print(f"[CHAT DEBUG] Request classified as: {request_type}")
        
        # === PRE-FETCH ДЛЯ EXPLAIN ===
        prefetch_context = ""
        if request_type == 'explain' and user_text:
            prefetch_context = build_rag_context_for_explain(user_text, chat)
            if prefetch_context:
                print(f"[CHAT DEBUG] Pre-fetched rules for explain: {len(prefetch_context)} chars")
        
        # === COLLECTION_CONTENT В USER-СООБЩЕНИЕ ===
        collection = chat.get('collection_content') or ""
        collection_prefix = ""
        if collection.strip():
            collection_prefix = f"### Текущее содержимое подборки:\n{collection}\n\n---\n\n"
        
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history)
        
        if last_user_msg:
            # Собираем префикс: collection + prefetch
            context_prefix = collection_prefix + prefetch_context
            
            if isinstance(last_user_msg.get('content'), list):
                # Мультимодальное сообщение с картинкой
                text_parts = [c for c in last_user_msg['content'] if c.get('type') == 'text']
                img_parts = [c for c in last_user_msg['content'] if c.get('type') == 'image_url']
                text_content = "\n\n".join([p.get('text', '') for p in text_parts])
                
                if image_url:
                    img_instruction = build_image_analysis_instruction()
                    text_content = img_instruction + "\n\n" + text_content
                
                text_content = context_prefix + text_content
                last_user_msg['content'] = [{"type": "text", "text": text_content}] + img_parts
            else:
                text_content = last_user_msg['content'] or ''
                if image_url:
                    img_instruction = build_image_analysis_instruction()
                    text_content = img_instruction + "\n\n" + text_content
                last_user_msg['content'] = context_prefix + text_content
            
            messages.append(last_user_msg)
        else:
            messages.append({"role": "user", "content": user_text or "..."})

        ai_params = {
            'temperature': float(chat.get('temperature') or 0.7),
            'max_tokens': int(chat.get('max_tokens') or 16000),
            'top_p': float(chat.get('top_p')) if chat.get('top_p') is not None else None,
            'top_k': int(chat.get('top_k')) if chat.get('top_k') is not None else None,
            'enable_reasoning': bool(chat.get('enable_reasoning')),
            'frequency_penalty': float(chat.get('frequency_penalty') or 0),
            'presence_penalty': float(chat.get('presence_penalty') or 0),
        }

        if current_user.role == 'admin' and chat.get('model'):
            ai_params['model'] = chat.get('model')

        tool_result = process_chat_with_tools(chat, chat_id, messages, **ai_params)

        assistant_text = tool_result['text']
        collection_updated = tool_result['collection_updated']

        if assistant_text:
            assistant_text = assistant_text.replace('\x00', '')
            
        if tool_result['collection_content']:
            tool_result['collection_content'] = tool_result['collection_content'].replace('\x00', '')

        if not assistant_text.strip() and collection_updated:
            if tool_result['generated_images']:
                assistant_text = "Подборка обновлена с иллюстрацией ✅ Переключитесь на вкладку «Подборка»."
            else:
                assistant_text = "Подборка обновлена ✅ Переключитесь на вкладку «Подборка»."

        if not collection_updated and assistant_text and len(assistant_text) > 100:
            if looks_like_collection(assistant_text):
                assistant_text = fix_jsxgraph_in_html(assistant_text)
                update_chat_collection(chat_id, assistant_text)
                collection_updated = True
                assistant_text = "Подборка обновлена. Смотрите вкладку «Подборка»."

        if not assistant_text.strip():
            assistant_text = "ИИ вернул пустой ответ. Попробуйте переформулировать запрос или измените параметры в настройках чата."

        add_message(chat_id, 'assistant', assistant_text)
        touch_chat(chat_id)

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
    has_task_cards = '<div class="task-card"' in text
    has_task_number = '<div class="task-number"' in text
    if has_task_cards or has_task_number:
        return True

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

    print(f"[UPLOAD DEBUG] Загрузка: {file.filename}, размер={len(file_data)}, тип={content_type}")

    public_url = upload_image_to_storage(file_data, file.filename, content_type)
    if public_url:
        return jsonify({"url": public_url})
    else:
        return jsonify({"error": "Ошибка загрузки в хранилище"}), 500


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


@chat_bp.route('/chat/<int:chat_id>/settings', methods=['POST'])
@login_required
def chat_update_settings_route(chat_id):
    """Сохранение настроек чата."""
    chat = get_chat(chat_id, current_user.id)
    if not chat:
        return jsonify({"error": "Чат не найден"}), 404

    data = request.get_json()
    if not data:
        return jsonify({"error": "Нет данных"}), 400

    if 'model' in data and current_user.role != 'admin':
        del data['model']

    if 'temperature' in data and data['temperature'] is not None:
        data['temperature'] = float(data['temperature'])
    if 'top_p' in data and data['top_p'] is not None:
        data['top_p'] = float(data['top_p'])
    if 'top_k' in data and data['top_k'] is not None:
        data['top_k'] = int(data['top_k'])
    if 'max_tokens' in data and data['max_tokens'] is not None:
        data['max_tokens'] = int(data['max_tokens'])
    if 'frequency_penalty' in data and data['frequency_penalty'] is not None:
        data['frequency_penalty'] = float(data['frequency_penalty'])
    if 'presence_penalty' in data and data['presence_penalty'] is not None:
        data['presence_penalty'] = float(data['presence_penalty'])
    if 'enable_reasoning' in data:
        data['enable_reasoning'] = bool(data['enable_reasoning'])
    if 'prompt_id' in data and data['prompt_id']:
        data['prompt_id'] = int(data['prompt_id'])

    update_chat_settings(chat_id, **data)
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

    title = request.form.get('title') or 'Подборка'
    content = request.form.get('content') or ''

    coll = {
        'title': title,
        'content': content
    }
    return render_template('print_collection.html', coll=coll)
