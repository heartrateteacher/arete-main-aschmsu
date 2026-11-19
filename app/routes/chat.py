import json
import re
from flask import Blueprint, render_template, redirect, request, jsonify
from flask_login import login_required, current_user
from app.models.chat import (create_chat, get_chat, get_user_chats, update_chat_title,
                             update_chat_collection, delete_chat, add_message,
                             get_messages, get_messages_for_ai, touch_chat)
from app.models.storage import upload_image_to_storage, allowed_file, delete_image_from_storage
from app.models.catalog import get_generation_prompts, get_prompt_by_id
from app.models.knowledge import search_knowledge_advanced, search_examples
from app.models.students import get_students_by_teacher, get_student, get_all_student_notes
from app.models.collections import save_collection
from app.ai import chat_with_ai

chat_bp = Blueprint('chat', __name__)

# Инструмент для function calling — обновление подборки
UPDATE_COLLECTION_TOOL = [{
    "type": "function",
    "function": {
        "name": "update_collection",
        "description": "Обновить содержимое подборки задач. Вызывай когда пользователь просит создать или изменить подборку.",
        "parameters": {
            "type": "object",
            "properties": {
                "content": {
                    "type": "string",
                    "description": "Полное новое содержимое подборки в Markdown. Включай все задачи, не только новые."
                }
            },
            "required": ["content"]
        }
    }
}]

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
        from app.models.knowledge import search_examples
        found_examples = search_examples(user_message, search_config)
        if found_examples:
            system_prompt += "\n\n### Примеры заданий (референс УСЛОВИЙ, не оформления):"
            for i, example in enumerate(found_examples, 1):
                system_prompt += f"\n--- Пример {i}"
                if example.get('title'):
                    system_prompt += f" ({example['title']})"
                system_prompt += " ---\n" + example['content'] + "\n"

    # Инструкция по HTML-формату (используем тройные кавычки во избежание ошибок экранирования)
    html_format = """
### Формат подборки (HTML с CSS-классами):

Подборка должна быть в HTML. Используй ТОЛЬКО разрешённые CSS-классы.
НЕ используй <script>, <iframe>, inline-стили (style="...") или тег <style>.

#### Структура одной задачи:
<div class="task-card">
  <div class="task-number">№1</div>
  <div class="task-condition">Условие задачи. Формулы внутри текста: $x^2 + y^2 = r^2$</div>
  <div class="task-hint">Подсказка (если нужна)</div>
  <div class="task-solution">Решение. Блочные формулы: $$S = \\pi r^2$$</div>
  <div class="task-answer">Ответ: 42</div>
</div>

#### Чертежи (JSXGraph через data-jsxgraph):
<div class="diagram float-right" data-jsxgraph='{"format":"jsxgraph","board":{"xmin":-5,"xmax":5,"ymin":-5,"ymax":5,"axis":false,"grid":false},"points":[{"id":"A","x":0,"y":0},{"id":"B","x":3,"y":0},{"id":"C","x":0,"y":4}],"elements":[{"type":"segment","points":["A","B"]},{"type":"segment","points":["B","C"]},{"type":"segment","points":["A","C"]}]}'></div>

#### Классы для чертежей:
- float-right — справа с обтеканием текстом (по умолчанию 300px)
- float-left — слева с обтеканием текстом
- small — 220px
- medium — 320px
- large — на всю ширину

#### Доступные CSS-классы:
- task-card — карточка задачи (рамка, отступы, тень)
- task-number — номер задачи (зелёный, жирный, с подчёркиванием)
- task-condition — условие задачи
- task-hint — подсказка (жёлтый фон, левая полоса)
- task-solution — решение
- task-answer — ответ (жирный, с разделителем)
- diagram — контейнер чертежа
- two-columns — сетка из двух колонок
- task-grid — адаптивная сетка задач

#### Правила:
1. Каждая задача — в отдельном task-card
2. Чертежи ставь ВНУТЬ task-card, перед task-condition
3. Для простых чертежей используй float-right (текст обтекает слева)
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
"""
    system_prompt += rules

    return system_prompt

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

    # Вызываем AI
    result = chat_with_ai(messages, tools=UPDATE_COLLECTION_TOOL, temperature=0.7)

    assistant_text = result['text']
    collection_updated = False
    new_collection = None

    print(f"[CHAT DEBUG] Assistant text length: {len(assistant_text)}")
    print(f"[CHAT DEBUG] Tool calls: {result['tool_calls']}")

    # Обрабатываем tool_calls
    for tc in result['tool_calls']:
        if tc['name'] == 'update_collection':
            new_collection = tc['args'].get('content', '')
            if new_collection:
                update_chat_collection(chat_id, new_collection)
                collection_updated = True
              
    # Если ИИ вернул tool_call без текста — добавляем заглушку
    if not assistant_text.strip() and collection_updated:
        assistant_text = "Подборка обновлена ✅ Переключитесь на вкладку «Подборка»."

    # Fallback: если tool_calls не было, но текст содержит Markdown-подборку
    # (ИИ мог просто вернуть Markdown без вызова функции)
    if not collection_updated and assistant_text and len(assistant_text) > 100:
        # Проверяем, похож ли ответ на подборку (есть нумерованные задачи)
        if looks_like_collection(assistant_text):
            update_chat_collection(chat_id, assistant_text)
            collection_updated = True
            # Оставляем краткое пояснение вместо полного дублирования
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


def looks_like_collection(text):
    """Проверяет, похож ли текст на подборку задач."""
    # Есть нумерованные задачи (1. 2. 3. или Задача 1 и т.д.)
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
