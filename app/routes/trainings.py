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
    """Возвращает последние 3 опубликованные тренировки серии (ТОЛЬКО УСЛОВИЯ)."""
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
        # Извлекаем только условие (без task-answer-editor)
        content = r['content'] or ''
        
        # Удаляем task-answer-editor и связанные элементы
        content = re_module.sub(r'<textarea[^>]*>.*?</textarea>', '', content, flags=re.DOTALL)
        content = re_module.sub(r'<div[^>]*class="task-answer-wrapper"[^>]*>.*?</div>', '', content, flags=re.DOTALL)
        content = re_module.sub(r'<button[^>]*class="task-.*?btn".*?</button>', '', content, flags=re.DOTALL)
        
        # Извлекаем текст для превью
        text = re_module.sub(r'<[^>]+>', ' ', content)
        text = re_module.sub(r'\s+', ' ', text).strip()
        preview = text[:250] + '…' if len(text) > 250 else text
        
        result.append({
            'id': r['id'],
            'preview': preview,
            'publish_date': r['publish_date'].strftime('%d.%m.%Y') if r['publish_date'] else '',
            'content': content  # Очищенный контент без полей ответа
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

    # Собираем все ответы из task-answers
    task_answers_str = request.form.get('task-answers', '[]')
    try:
        task_answers = json.loads(task_answers_str)
    except:
        task_answers = []
    
    # Формируем общий ответ
    answer_parts = []
    for ans in task_answers:
        if ans.get('answer'):
            answer_parts.append(f"Задание {ans.get('task', '?')}: {ans['answer']}")
    
    answer = '\n\n'.join(answer_parts) if answer_parts else ''
    
    # Загружаем изображения
    image_url = None
    image_urls_str = request.form.get('image_urls', '[]')
    try:
        image_urls = json.loads(image_urls_str)
        if image_urls:
            # Берём первое изображение или объединяем
            image_url = image_urls.get(0, {}).get('url') if isinstance(image_urls, list) else None
    except:
        pass
    
    if answer:
        answer = answer.replace('\x00', '')

    response_id = save_training_response(training_id, current_user.id, answer, image_url)

    # === ИИ-ПРОВЕРКА ===
    training_text = re.sub('<[^>]+>', ' ', training['content'])
    training_text = training_text[:3000]

    system_prompt = f"""Ты строгий учитель. Проверь ответ ученика на тренировку.
Тренировка:
{training_text}

Ответ ученика:
{answer if answer else 'Текст отсутствует'}

Оцени ответ по 10-балльной шкале и дай краткий комментарий с разбором ошибок. 
Верни результат строго в формате:
ОЦЕНКА: X/10
КОММЕНТАРИЙ: Твой комментарий..."""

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

# === ЗАГРУЗКА НЕСКОЛЬКИХ ИЗОБРАЖЕНИЙ ===
@trainings_bp.route('/my/trainings/<int:training_id>/upload-images', methods=['POST'])
@login_required
def upload_training_images(training_id):
    import uuid
    from app.models.storage import allowed_file, upload_image_to_storage
    
    urls = []
    
    for key in request.files:
        if key.startswith('task_') and key.endswith('_image'):
            file = request.files[key]
            if file and file.filename != '':
                if not allowed_file(file.filename):
                    continue
                
                ext = file.filename.rsplit('.', 1)[1] if '.' in file.filename else 'png'
                filename = f"training-{uuid.uuid4().hex[:8]}.{ext}"
                url = upload_image_to_storage(file.read(), filename, file.content_type or 'image/png')
                if url:
                    urls.append({'url': url})
    
    return jsonify({'urls': urls})
    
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

ВАЖНЫЕ ПРАВИЛА:
1. НЕ пиши теги <html>, <head>, <body>, <style>. Генерируй ТОЛЬКО контент для body.
2. НЕ пиши никаких CSS-стилей. Используй только существующие классы проекта.
3. Отвечай ТОЛЬКО HTML-кодом, без markdown и пояснений.

СТРУКТУРА ТРЕНИРОВКИ:
Каждое задание оформляй как отдельный блок с полем для ответа.

Пример структуры одного задания:
<div class="task-card">
  <div class="task-number">1.</div>
  <div class="task-condition">
    Текст задачи с формулами $x^2 + y^2 = R^2$.
  </div>
  <div class="task-answer" style="margin-top: 15px; padding: 15px; background: #f9f9f9; border-radius: 8px; border: 1px solid #e0e0e0;">
    <div style="margin-bottom: 10px; font-weight: 600; color: #333;">Ответ:</div>
    <textarea class="task-answer-editor" rows="6" style="width: 100%; padding: 10px; border: 1px solid #ccc; border-radius: 6px; font-family: monospace;" placeholder="Введите ваше решение..."></textarea>
    <div style="margin-top: 8px; display: flex; gap: 10px; align-items: center;">
      <label style="display: flex; align-items: center; gap: 6px; cursor: pointer; font-size: 0.9em; color: #666;">
        <span>📎 Прикрепить изображение</span>
        <input type="file" accept="image/*" style="display: none;">
      </label>
    </div>
  </div>
</div>

ЧЕРТЕЖИ И ГРАФИКИ:

3.1. Для геометрических чертежей (треугольники, окружности, схемы) используй SVG:
<svg viewBox="0 0 300 200" style="max-width: 350px; margin: 15px auto; display: block;">
  <polygon points="150,20 280,170 20,170" fill="none" stroke="#333" stroke-width="2"/>
  <text x="146" y="15" font-size="16" font-family="serif" font-style="italic">A</text>
  <text x="285" y="175" font-size="16" font-family="serif" font-style="italic">B</text>
  <text x="8" y="175" font-size="16" font-family="serif" font-style="italic">C</text>
</svg>

3.2. Для графиков функций используй JSXGraph:
<div class="jsxgraph-container" data-jsxgraph='{{"format":"jsxgraph","board":{{"xmin":-5,"xmax":5,"ymin":-3,"ymax":10,"axis":true,"grid":true}},"elements":[{{"type":"functiongraph","expr":"x*x","style":{{"strokeColor":"#1565c0","strokeWidth":2}}}}]}}'></div>

ВАЖНО:
- Напиши 3-5 задач по запросу
- Каждая задача должна иметь поле для ответа с textarea и кнопкой загрузки изображения
- НЕ пиши решения задач
- НЕ используй атрибуты onclick
- Формулы в LaTeX: $...$ для inline, $$...$$ для display"""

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
