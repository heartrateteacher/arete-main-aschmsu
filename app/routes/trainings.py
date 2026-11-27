import json
import re
import random
from flask import Blueprint, render_template, redirect, request, jsonify
from flask_login import login_required, current_user
from app.auth import admin_required
from app.models.trainings import *
from app.ai import ask_ai_chat, chat_with_ai

trainings_bp = Blueprint('trainings', __name__)

# === КАТАЛОГ СЕРИЙ (для всех авторизованных) ===

@trainings_bp.route('/trainings/catalog')
@login_required
def trainings_catalog():
    series = get_series_with_subscription_status(current_user.id)
    return render_template('trainings_catalog.html', series=series)

@trainings_bp.route('/trainings/subscribe/<int:series_id>', methods=['POST'])
@login_required
def subscribe(series_id):
    subscribe_to_series(current_user.id, series_id)
    return redirect('/trainings/catalog')

@trainings_bp.route('/trainings/unsubscribe/<int:series_id>', methods=['POST'])
@login_required
def unsubscribe(series_id):
    unsubscribe_from_series(current_user.id, series_id)
    return redirect('/trainings/catalog')

@trainings_bp.route('/api/trainings/series/<int:series_id>/recent')
@login_required
def get_recent_trainings(series_id):
    """Возвращает последние 3 опубликованные тренировки серии (превью)."""
    import re as re_module
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT id, content, publish_date 
                      FROM trainings 
                      WHERE series_id = %s AND publish_date IS NOT NULL 
                      AND publish_date <= CURRENT_TIMESTAMP
                      ORDER BY publish_date DESC 
                      LIMIT 3''', (series_id,))
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for r in rows:
        # Извлекаем текст из HTML для превью
        text = re_module.sub(r'<[^>]+>', ' ', r['content'] or '')
        text = re_module.sub(r'\s+', ' ', text).strip()
        # Обрезаем до 250 символов
        preview = text[:250] + '…' if len(text) > 250 else text
        result.append({
            'id': r['id'],
            'preview': preview,
            'publish_date': r['publish_date'].strftime('%d.%m.%Y') if r['publish_date'] else '',
            'content': r['content']  # <--- Добавляем контент для рендеринга
        })
    return jsonify(result)

# === МОИ ТРЕНИРОВКИ ===

@trainings_bp.route('/my/trainings')
@login_required
def my_trainings():
    trainings = get_published_trainings_for_user(current_user.id)
    return render_template('my_trainings.html', trainings=trainings)

@trainings_bp.route('/my/trainings/<int:training_id>')
@login_required
def view_training(training_id):
    training = get_training(training_id)
    if not training:
        return "Тренировка не найдена", 404

    subs = get_user_subscriptions(current_user.id)
    if training['series_id'] not in subs:
        return "Вы не подписаны на эту серию", 403

    response = get_training_response(training_id, current_user.id)
    return render_template('training_view.html', training=training, response=response)


@trainings_bp.route('/my/trainings/<int:training_id>/submit', methods=['POST'])
@login_required
def submit_training(training_id):
    training = get_training(training_id)
    if not training:
        return "Тренировка не найдена", 404

    subs = get_user_subscriptions(current_user.id)
    if training['series_id'] not in subs:
        return "Вы не подписаны на эту серию", 403

    answer = request.form.get('answer', '')
    if answer:
        answer = answer.replace('\x00', '')

    image_url = request.form.get('image_url')
    if image_url:
        image_url = image_url.replace('\x00', '')

    # Парсим ответы интерактивных заданий
    interactive_answers = None
    ia_str = request.form.get('interactive_answers', '')
    if ia_str:
        try:
            interactive_answers = json.loads(ia_str)
        except:
            interactive_answers = None

    response_id = save_training_response(training_id, current_user.id, answer, image_url, interactive_answers)

    # === ИИ-ПРОВЕРКА ===
    training_text = re.sub('<[^>]+>', ' ', training['content'])
    training_text = training_text[:3000]

    # Контекст интерактивных заданий
    interactive_context = ""
    if interactive_answers:
        interactive_context = "\n\nРезультаты интерактивных заданий:\n"
        for i, ans in enumerate(interactive_answers):
            status = "верно" if ans.get('correct') else "неверно"
            interactive_context += f"Задание {i+1} ({ans.get('type','')}): {status} — ответ: {ans.get('answer', 'нет')}\n"

    system_prompt = f"""Ты строгий учитель. Проверь ответ ученика на тренировку.
Тренировка:
{training_text}

Ответ ученика:
{answer if answer else 'Текст отсутствует' + (' (прикреплено изображение)' if image_url else '')}
{interactive_context}

Оцени ответ по 10-балльной шкале и дай краткий комментарий с разбором ошибок. 
Верни результат строго в формате:
ОЦЕНКА: X/10
КОММЕНТАРИЙ: Твой комментарий..."""

    # Vision API если есть изображение
    if image_url:
        user_content = [
            {"type": "text", "text": f"Проверь ответ ученика на тренировку.\n\nОтвет: {answer if answer else 'Текст отсутствует, решение на изображении.'}"},
            {"type": "image_url", "image_url": {"url": image_url}}
        ]
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]
        result = chat_with_ai(messages, temperature=0.3, max_tokens=4000)
        ai_response = result.get('text', 'Ошибка: нет ответа от ИИ.')
    else:
        ai_response = ask_ai_chat("Проверь ответ", system_prompt)

    ai_score = "Ошибка"
    ai_comment = ai_response
    if "ОЦЕНКА:" in ai_response and "КОММЕНТАРИЙ:" in ai_response:
        try:
            parts = ai_response.split("КОММЕНТАРИЙ:")
            ai_score = parts[0].replace("ОЦЕНКА:", "").strip()
            ai_comment = parts[1].strip() if len(parts) > 1 else ""
        except:
            pass

    update_response_ai_check(response_id, ai_score, ai_comment)
    return redirect(f'/my/trainings/{training_id}')
    
# === МОИ ПРОВЕРКИ ===

@trainings_bp.route('/my/checks')
@login_required
def my_checks():
    responses = get_user_responses(current_user.id)
    return render_template('my_checks.html', responses=responses)

@trainings_bp.route('/my/checks/<int:response_id>/request-admin', methods=['POST'])
@login_required
def request_admin_check(response_id):
    response = get_response_by_id(response_id)
    if not response or response['user_id'] != current_user.id:
        return "Ответ не найден", 404
    request_admin_review(response_id)
    return redirect('/my/checks')

# === АДМИНКА: СЕРИИ ===

@trainings_bp.route('/admin/trainings')
@login_required
@admin_required
def admin_trainings():
    series = get_all_series()
    return render_template('admin_trainings.html', series=series)

@trainings_bp.route('/admin/trainings/series/add', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_add_series():
    if request.method == 'POST':
        name = request.form.get('name')
        short_name = request.form.get('short_name')
        description = request.form.get('description')
        context = request.form.get('context', '').replace('\x00', '')
        if name:
            create_series(name, short_name, description, context)
        return redirect('/admin/trainings')
    return render_template('admin_training_series_edit.html', series=None)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_edit_series(series_id):
    series = get_series(series_id)
    if not series:
        return "Серия не найдена", 404
    if request.method == 'POST':
        name = request.form.get('name')
        short_name = request.form.get('short_name')
        description = request.form.get('description')
        context = request.form.get('context', '').replace('\x00', '')
        update_series(series_id, name, short_name, description, context)
        return redirect('/admin/trainings')
    return render_template('admin_training_series_edit.html', series=series)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_delete_series(series_id):
    delete_series(series_id)
    return redirect('/admin/trainings')

@trainings_bp.route('/admin/trainings/series/<int:series_id>')
@login_required
@admin_required
def admin_view_series(series_id):
    series = get_series(series_id)
    if not series:
        return "Серия не найдена", 404
    trainings = get_trainings_by_series(series_id)
    return render_template('admin_training_series_view.html', series=series, trainings=trainings)

# === АДМИНКА: ТРЕНИРОВКИ ===

@trainings_bp.route('/admin/trainings/series/<int:series_id>/training/add', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_add_training(series_id):
    series = get_series(series_id)
    if not series:
        return "Серия не найдена", 404
    if request.method == 'POST':
        content = request.form.get('content', '').replace('\x00', '')
        publish_date = request.form.get('publish_date') or None
        create_training(series_id, content, publish_date)
        return redirect(f'/admin/trainings/series/{series_id}')
    return render_template('admin_training_edit.html', series=series, training=None)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/training/<int:training_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_edit_training(series_id, training_id):
    series = get_series(series_id)
    if not series:
        return "Серия не найдена", 404
    training = get_training(training_id)
    if not training or training['series_id'] != series_id:
        return "Тренировка не найдена", 404
    if request.method == 'POST':
        content = request.form.get('content', '').replace('\x00', '')
        publish_date = request.form.get('publish_date') or None
        update_training(training_id, content, publish_date)
        return redirect(f'/admin/trainings/series/{series_id}')
    return render_template('admin_training_edit.html', series=series, training=training)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/training/<int:training_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_delete_training(series_id, training_id):
    delete_training(training_id)
    return redirect(f'/admin/trainings/series/{series_id}')

# === АДМИНКА: ПРОВЕРКИ ===

@trainings_bp.route('/admin/trainings/checks')
@login_required
@admin_required
def admin_checks():
    status = request.args.get('status', 'admin_requested')
    responses = get_responses_for_admin(status)
    return render_template('admin_training_checks.html', responses=responses, current_status=status)

@trainings_bp.route('/admin/trainings/checks/<int:response_id>/submit', methods=['POST'])
@login_required
@admin_required
def admin_submit_check(response_id):
    admin_score = request.form.get('admin_score', '').replace('\x00', '')
    admin_comment = request.form.get('admin_comment', '').replace('\x00', '')
    update_response_admin_check(response_id, admin_score, admin_comment)
    return redirect('/admin/trainings/checks')

# === ИИ-ГЕНЕРАЦИЯ ===

@trainings_bp.route('/admin/trainings/generate', methods=['POST'])
@login_required
@admin_required
def admin_generate_training():
    prompt = request.json.get('prompt')
    series_id = request.json.get('series_id')
    
    if not prompt:
        return jsonify({'error': 'Пустой запрос'}), 400
    
    # Получаем контекст серии
    series_context = ""
    if series_id:
        series = get_series(series_id)
        if series and series.get('context'):
            series_context = f"\n\nКОНТЕКСТ СЕРИИ (учитывай эти особенности при генерации):\n{series['context']}\n"
    
    system_prompt = f"""Ты помощник для создания учебных тренировок по математике. Создай HTML-код тренировки на основе запроса.

{series_context}

ТРЕБОВАНИЯ К ФОРМАТУ:
1. ВСЕ математические формулы в LaTeX:
   - Inline: $\\sin x = \\frac{{1}}{{2}}$
   - Display: $$x = \\frac{{\\pi}}{{6}} + \\pi k$$

2. Каждый вопрос должен быть оформлен как отдельный блок с номером:
   <div class="task-card">
     <div class="task-number">1.</div>
     <div class="task-condition">Текст задачи с формулами $x^2 + y^2 = R^2$...</div>
   </div>

3. ЧЕРТЕЖИ И ГРАФИКИ:

3.1. Для геометрических чертежей (фигуры, треугольники, окружности, схемы) используй inline SVG:
   - Геометрические фигуры: треугольники, четырёхугольники, окружности, многоугольники
   - Схемы и диаграммы
   - Статичные рисунки с подписями
   - SVG должен иметь viewBox и max-width для адаптивности

   Пример SVG чертежа (треугольник с высотой):
   <svg viewBox="0 0 300 200" style="max-width: 350px; margin: 15px auto; display: block;">
     <!-- Треугольник ABC -->
     <polygon points="150,20 280,170 20,170" fill="none" stroke="#333" stroke-width="2"/>
     <!-- Высота BH -->
     <line x1="150" y1="20" x2="150" y2="170" stroke="#1565c0" stroke-width="1.5" stroke-dasharray="5,3"/>
     <!-- Прямой угол -->
     <rect x="145" y="160" width="10" height="10" fill="none" stroke="#1565c0" stroke-width="1"/>
     <!-- Подписи вершин -->
     <text x="146" y="15" font-size="16" font-family="serif" font-style="italic">A</text>
     <text x="285" y="175" font-size="16" font-family="serif" font-style="italic">B</text>
     <text x="8" y="175" font-size="16" font-family="serif" font-style="italic">C</text>
     <text x="155" y="15" font-size="16" font-family="serif" font-style="italic">H</text>
     <!-- Подписи сторон -->
     <text x="220" y="100" font-size="13" font-family="serif" font-style="italic">10</text>
     <text x="75" y="100" font-size="13" font-family="serif" font-style="italic">8</text>
   </svg>

   Пример SVG окружности с касательной:
   <svg viewBox="0 0 300 200" style="max-width: 350px; margin: 15px auto; display: block;">
     <circle cx="150" cy="100" r="50" fill="none" stroke="#333" stroke-width="2"/>
     <line x1="100" y1="150" x2="250" y2="0" stroke="#c62828" stroke-width="2"/>
     <circle cx="180" cy="80" r="2" fill="#333"/>
     <text x="185" y="75" font-size="14" font-family="serif" font-style="italic">M</text>
     <text x="135" y="105" font-size="14" font-family="serif" font-style="italic">O</text>
   </svg>

3.2. Для графиков функций и координатных плоскостей используй JSXGraph в JSON-формате:
   - Графики функций: параболы, гиперболы, синусоиды и т.д.
   - Координатные плоскости с осями
   - Графики с несколькими функциями

   Пример JSXGraph (график функции y = x²):
   <div class="jsxgraph-container" data-jsxgraph='{{"format":"jsxgraph","board":{{"xmin":-5,"xmax":5,"ymin":-3,"ymax":10,"axis":true,"grid":true}},"elements":[{{"type":"functiongraph","expr":"x*x","style":{{"strokeColor":"#1565c0","strokeWidth":2}}}}]}}'></div>

   Пример JSXGraph (две функции — синус и косинус):
   <div class="jsxgraph-container" data-jsxgraph='{{"format":"jsxgraph","board":{{"xmin":-7,"xmax":7,"ymin":-2,"ymax":2,"axis":true,"grid":true}},"elements":[{{"type":"functiongraph","expr":"Math.sin(x)","style":{{"strokeColor":"#1565c0","strokeWidth":2}}}},{{"type":"functiongraph","expr":"Math.cos(x)","style":{{"strokeColor":"#c62828","strokeWidth":2,"dash":2}}}}]}}'></div>

   Пример JSXGraph (окружность и точка на ней):
   <div class="jsxgraph-container" data-jsxgraph='{{"format":"jsxgraph","board":{{"xmin":-6,"xmax":6,"ymin":-6,"ymax":6,"axis":true,"grid":true}},"points":[{{"id":"O","x":0,"y":0,"color":"#333"}},{{"id":"A","x":3,"y":4,"color":"#c62828"}}],"elements":[{{"type":"circle","center":"O","radius":5,"style":{{"strokeColor":"#1565c0","strokeWidth":2}}}},{{"type":"segment","points":["O","A"],"style":{{"strokeColor":"#666","strokeWidth":1,"dash":2}}}}]}}'></div>

4. Отвечай ТОЛЬКО HTML-кодом, без markdown и пояснений.

ВАЖНО: 
- НЕ пиши полные решения задач. Только условие.
- НЕ используй атрибуты onclick.
- НЕ создавай интерактивные задания с выбором ответа.
- Ответы и решения должны быть только у ученика."""

    html_content = ask_ai_chat(prompt, system_prompt)

    if html_content.startswith("Ошибка"):
        return jsonify({'error': html_content}), 500

    # Очистка от markdown
    if html_content.strip().startswith('```html'):
        html_content = html_content.strip()[7:]
    if html_content.strip().startswith('```'):
        html_content = html_content.strip()[3:]
    if html_content.strip().endswith('```'):
        html_content = html_content.strip()[:-3]
    html_content = html_content.strip()

    return jsonify({'html': html_content})


# === ЗАГРУЗКА ИЗОБРАЖЕНИЙ ===

@trainings_bp.route('/my/trainings/<int:training_id>/upload-image', methods=['POST'])
@login_required
def upload_training_image(training_id):
    import uuid
    from app.models.storage import allowed_file, upload_image_to_storage
    
    if 'file' not in request.files:
        return jsonify({'error': 'Нет файла'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Файл не выбран'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Недопустимый формат'}), 400
    
    # Генерируем уникальное имя файла
    ext = file.filename.rsplit('.', 1)[1] if '.' in file.filename else 'png'
    filename = f"training-{uuid.uuid4().hex[:8]}.{ext}"
    
    # upload_image_to_storage ожидает (bytes, filename, content_type)
    url = upload_image_to_storage(file.read(), filename, file.content_type or 'image/png')
    
    if url:
        return jsonify({'url': url})
    else:
        return jsonify({'error': 'Не удалось загрузить файл'}), 500
