import json
import re
from flask import Blueprint, render_template, redirect, request, jsonify
from flask_login import login_required, current_user
from app.auth import admin_required
from app.models.trainings import (
    get_all_series, get_series, create_series, update_series, delete_series,
    get_trainings_by_series, get_training, create_training, update_training, delete_training,
    get_published_trainings_for_user, get_training_response, save_training_response,
    update_response_ai_check, request_admin_review, get_responses_for_admin,
    update_response_admin_check, get_user_responses, get_response_by_id,
    subscribe_to_series, unsubscribe_from_series, get_series_with_subscription_status,
    get_user_subscriptions
)
from app.models.storage import upload_image_to_storage, allowed_file
from app.ai import ask_ai_chat, chat_with_ai, filter_reasoning_from_content
from app.db import get_db
from datetime import datetime

trainings_bp = Blueprint('trainings', __name__)

# === КАТАЛОГ ===
@trainings_bp.route('/trainings/catalog')
@login_required
def trainings_catalog():
    series = get_series_with_subscription_status(current_user.id)
    return render_template('trainings_catalog.html', series=series)

@trainings_bp.route('/trainings/subscribe/<int:series_id>', methods=['POST'])
@login_required
def subscribe(series_id):
    subscribe_to_series(current_user.id, series_id)
    return jsonify({'success': True})

@trainings_bp.route('/trainings/unsubscribe/<int:series_id>', methods=['POST'])
@login_required
def unsubscribe(series_id):
    unsubscribe_from_series(current_user.id, series_id)
    return jsonify({'success': True})

# === МОИ ТРЕНИРОВКИ ===
@trainings_bp.route('/my/trainings')
@login_required
def my_trainings():
    trainings = get_published_trainings_for_user(current_user.id)
    return render_template('my_trainings.html', trainings=trainings)

@trainings_bp.route('/my/trainings/<int:training_id>')
@login_required
def training_view(training_id):
    training = get_training(training_id)
    if not training:
        return "Не найдено", 404
    response = get_training_response(training_id, current_user.id)
    return render_template('training_view.html', training=training, response=response)

@trainings_bp.route('/my/trainings/<int:training_id>/upload-image', methods=['POST'])
@login_required
def upload_training_image(training_id):
    if 'file' not in request.files:
        return jsonify({'error': 'Нет файла'}), 400
    file = request.files['file']
    if not file.filename:
        return jsonify({'error': 'Файл не выбран'}), 400
    if not allowed_file(file.filename):
        return jsonify({'error': 'Недопустимый формат'}), 400
    content_type = file.content_type or 'image/png'
    file_data = file.read()
    public_url = upload_image_to_storage(file_data, file.filename, content_type)
    if public_url:
        return jsonify({'url': public_url})
    return jsonify({'error': 'Ошибка загрузки'}), 500

@trainings_bp.route('/my/trainings/<int:training_id>/submit', methods=['POST'])
@login_required
def submit_training(training_id):
    training = get_training(training_id)
    if not training:
        return jsonify({'error': 'Тренировка не найдена'}), 404

    data = request.get_json()
    task_answers = data.get('task-answers', [])
    task_images = data.get('task-images', [])
    interactive_answers = data.get('interactive_answers', {})
    notes = data.get('notes', '')

    # Формируем единый текстовый ответ
    full_answer = ""
    for i, ans in enumerate(task_answers):
        full_answer += f"--- Задание {i+1} ---\n{ans}\n\n"
    if notes:
        full_answer += f"--- Дополнительные заметки ---\n{notes}\n\n"

    # Формируем JSON-строку со списком URL изображений
    image_urls_json = json.dumps(task_images)

    # Сохраняем ответ
    save_training_response(training_id, current_user.id, full_answer, image_urls_json, interactive_answers)

    # ИИ-проверка
    html_text = training['content']
    text_content = re.sub(r'<[^>]+>', ' ', html_text)
    text_content = re.sub(r'\s+', ' ', text_content).strip()[:3000]

    system_prompt = "Ты опытный педагог. Проверь ответ ученика на тренировку. Оцени ответ от 0 до 10. Верни результат в формате JSON: {\"score\": \"оценка\", \"comment\": \"комментарий\"}."
    user_text = f"### Текст тренировки:\n{text_content}\n\n### Ответ ученика:\n{full_answer}"

    log_context = {
        'user_id': current_user.id,
        'endpoint': 'training_check'
    }

    messages = [{"role": "system", "content": system_prompt}]
    
    # Формируем мультимодальный запрос если есть картинки
    user_content = [{"type": "text", "text": user_text}]
    for img_url in task_images:
        user_content.append({"type": "image_url", "image_url": {"url": img_url}})
    
    if len(user_content) > 1:
        messages.append({"role": "user", "content": user_content})
    else:
        messages.append({"role": "user", "content": user_text})

    result = chat_with_ai(messages, log_context=log_context)
    ai_text = result['text']
    
    ai_score = None
    ai_comment = ai_text
    
    try:
        json_str = ai_text
        if "```json" in json_str:
            json_str = json_str.split("```json")[1].split("```")[0]
        parsed = json.loads(json_str.strip())
        ai_score = str(parsed.get('score', ''))
        ai_comment = parsed.get('comment', '')
    except Exception as e:
        print(f"[AI CHECK ERROR] {e}")

    response = get_training_response(training_id, current_user.id)
    if response and ai_score is not None:
        update_response_ai_check(response['id'], ai_score, ai_comment)

    return jsonify({
        'success': True,
        'ai_score': ai_score,
        'ai_comment': ai_comment
    })

# === МОИ ПРОВЕРКИ ===
@trainings_bp.route('/my/checks')
@login_required
def my_checks():
    responses = get_user_responses(current_user.id)
    return render_template('my_checks.html', responses=responses)

@trainings_bp.route('/my/checks/<int:response_id>/request-admin', methods=['POST'])
@login_required
def request_admin(response_id):
    request_admin_review(response_id)
    return jsonify({'success': True})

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
def admin_series_add():
    if request.method == 'POST':
        name = request.form.get('name')
        short_name = request.form.get('short_name')
        description = request.form.get('description')
        create_series(name, short_name, description)
        return redirect('/admin/trainings')
    return render_template('admin_training_series_edit.html', series=None)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_series_edit(series_id):
    series = get_series(series_id)
    if not series:
        return "Не найдено", 404
    if request.method == 'POST':
        name = request.form.get('name')
        short_name = request.form.get('short_name')
        description = request.form.get('description')
        update_series(series_id, name, short_name, description)
        return redirect('/admin/trainings')
    return render_template('admin_training_series_edit.html', series=series)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_series_delete(series_id):
    delete_series(series_id)
    return redirect('/admin/trainings')

@trainings_bp.route('/admin/trainings/series/<int:series_id>')
@login_required
@admin_required
def admin_series_view(series_id):
    series = get_series(series_id)
    trainings = get_trainings_by_series(series_id)
    return render_template('admin_training_series_view.html', series=series, trainings=trainings)

# === АДМИНКА: ТРЕНИРОВКИ ===
@trainings_bp.route('/admin/trainings/series/<int:series_id>/training/add', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_training_add(series_id):
    if request.method == 'POST':
        content = request.form.get('content')
        publish_date_str = request.form.get('publish_date')
        publish_date = None
        if publish_date_str:
            try:
                publish_date = datetime.strptime(publish_date_str, '%Y-%m-%dT%H:%M')
            except ValueError:
                pass
        create_training(series_id, content, publish_date)
        return redirect(f'/admin/trainings/series/{series_id}')
    return render_template('admin_training_edit.html', training=None, series_id=series_id)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/training/<int:training_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_training_edit(series_id, training_id):
    training = get_training(training_id)
    if not training:
        return "Не найдено", 404
    if request.method == 'POST':
        content = request.form.get('content')
        publish_date_str = request.form.get('publish_date')
        publish_date = None
        if publish_date_str:
            try:
                publish_date = datetime.strptime(publish_date_str, '%Y-%m-%dT%H:%M')
            except ValueError:
                pass
        update_training(training_id, content, publish_date)
        return redirect(f'/admin/trainings/series/{series_id}')
    return render_template('admin_training_edit.html', training=training, series_id=series_id)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/training/<int:training_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_training_delete(series_id, training_id):
    delete_training(training_id)
    return redirect(f'/admin/trainings/series/{series_id}')

# === АДМИНКА: ИИ-ГЕНЕРАЦИЯ ===
@trainings_bp.route('/admin/trainings/generate', methods=['POST'])
@login_required
@admin_required
def admin_training_generate():
    data = request.get_json()
    query = data.get('query', '')
    
    system_prompt = """Ты генератор тренировок. Создай HTML-код тренировки по запросу. 
Используй классы: task-card, task-number, task-condition. 
Поддерживай LaTeX ($...$ и $$...$$) и JSXGraph (через data-jsxgraph).
Сгенерируй только условия задач (карточки .task-card), без полей ответа.
Верни чистый HTML-код."""
    
    log_context = {
        'user_id': current_user.id,
        'endpoint': 'training_generation'
    }
    
    result = ask_ai_chat(query, system_prompt, log_context=log_context)
    
    # Очистка от markdown-обёрток
    if "```html" in result:
        result = result.split("```html")[1].split("```")[0]
    elif "```" in result:
        result = result.split("```")[1].split("```")[0]
        
    return jsonify({'html': result.strip()})

# === АДМИНКА: ПРОВЕРКИ ===
@trainings_bp.route('/admin/trainings/checks')
@login_required
@admin_required
def admin_trainings_checks():
    status = request.args.get('status', 'admin_requested')
    responses = get_responses_for_admin(status)
    return render_template('admin_training_checks.html', responses=responses, current_status=status)

@trainings_bp.route('/admin/trainings/checks/<int:response_id>/submit', methods=['POST'])
@login_required
@admin_required
def admin_trainings_checks_submit(response_id):
    data = request.get_json()
    score = data.get('score')
    comment = data.get('comment')
    update_response_admin_check(response_id, score, comment)
    return jsonify({'success': True})
