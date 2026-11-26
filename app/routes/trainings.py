from flask import Blueprint, render_template, redirect, url_for, request, jsonify
from flask_login import login_required, current_user
from app.auth import admin_required
from app.models.trainings import (
    get_training_series, get_training_series_trainings, get_training,
    get_user_subscriptions, get_published_trainings_for_user,
    save_training_response, update_response_ai_check,
    get_user_responses, get_responses_for_admin,
    save_training_subscription, get_all_training_series,
    save_training, update_training, save_training_series, update_training_series
)
from app.db import get_db
from app.ai import ask_ai_chat
import re
import random
import json

trainings_bp = Blueprint('trainings', __name__)

def convert_mq_to_interactive(html):
    """Конвертирует стандартные списки в интерактивные MCQ блоки с LaTeX."""
    # Сначала конвертируем списки в MCQ блоки
    pattern = r'<ul>(.*?)</ul>'
    
    def replace_ul(match):
        ul_content = match.group(1)
        li_count = len(re.findall(r'<li[^>]*>', ul_content))
        
        if li_count >= 2 and li_count <= 6:
            correct_index = str(random.randint(0, li_count - 1))
            
            # Добавляем data-index и класс mcq-options
            converted = re.sub(
                r'<li([^>]*)>(.*?)</li>',
                r'<li data-index="\g<1>">\g<2></li>',
                ul_content
            )
            
            return f'''
<div class="interactive-task" data-type="mcq" data-correct="{correct_index}">
  <ul class="mcq-options">
    {converted}
  </ul>
  <button class="btn btn-sm btn-success" onclick="checkMCQ(this)">Проверить</button>
  <div class="mcq-result"></div>
</div>
            '''
        return match.group(0)
    
    return re.sub(pattern, replace_ul, html, flags=re.DOTALL)


@trainings_bp.route('/admin/trainings')
@login_required
@admin_required
def admin_trainings():
    return render_template('admin_trainings.html')

@trainings_bp.route('/admin/trainings/series')
@login_required
@admin_required
def admin_trainings_series():
    series_list = get_all_training_series()
    return render_template('admin_trainings_series.html', series_list=series_list)

@trainings_bp.route('/admin/trainings/series/add', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_trainings_series_add():
    if request.method == 'POST':
        name = request.form.get('name')
        short_name = request.form.get('short_name')
        description = request.form.get('description')
        if name:
            save_training_series(name, short_name, description)
            return redirect('/admin/trainings/series')
    return render_template('admin_trainings_series_edit.html', series=None)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_trainings_series_edit(series_id):
    series = get_training_series(series_id)
    if not series:
        return "Серия не найдена", 404
    
    if request.method == 'POST':
        name = request.form.get('name')
        short_name = request.form.get('short_name')
        description = request.form.get('description')
        update_training_series(series_id, name, short_name, description)
        return redirect('/admin/trainings/series')
    
    return render_template('admin_trainings_series_edit.html', series=series)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/trainings')
@login_required
@admin_required
def admin_trainings_series_trainings(series_id):
    series = get_training_series(series_id)
    if not series:
        return "Серия не найдена", 404
    
    trainings_list = get_training_series_trainings(series_id)
    return render_template('admin_trainings_list.html', series=series, trainings_list=trainings_list)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/trainings/add', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_trainings_add(series_id):
    series = get_training_series(series_id)
    if not series:
        return "Серия не найдена", 404
    
    if request.method == 'POST':
        content = request.form.get('content')
        publish_date = request.form.get('publish_date')
        if content:
            save_training(series_id, content, publish_date)
            return redirect('/admin/trainings/series/' + str(series_id) + '/trainings')
    
    return render_template('admin_training_edit.html', series=series, training=None)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/trainings/<int:training_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_trainings_edit(series_id, training_id):
    series = get_training_series(series_id)
    if not series:
        return "Серия не найдена", 404
    
    training = get_training(training_id)
    if not training or training['series_id'] != series_id:
        return "Тренировка не найдена", 404
    
    if request.method == 'POST':
        content = request.form.get('content')
        publish_date = request.form.get('publish_date')
        update_training(training_id, content, publish_date)
        return redirect('/admin/trainings/series/' + str(series_id) + '/trainings')
    
    return render_template('admin_training_edit.html', series=series, training=training)

@trainings_bp.route('/admin/trainings/generate', methods=['POST'])
@login_required
@admin_required
def admin_generate_training():
    """Генерация тренировки с помощью ИИ"""
    prompt = request.json.get('prompt')
    if not prompt:
        return jsonify({'error': 'Пустой запрос'}), 400
    
    system_prompt = """Ты помощник для создания учебных тренировок по математике. Создай HTML-код тренировки на основе запроса.

ТРЕБОВАНИЯ К ФОРМАТУ:
1. ВСЕ математические формулы пиши в LaTeX:
   - Inline формулы: $sin x = 1/2$
   - Display формулы: $$x = \\frac{\\pi}{6} + \\pi k$$
   - Множества: $\\mathbb{Z}$, $\\mathbb{R}$, $\\mathbb{N}$
   - Греческие буквы: $\\pi$, $\\alpha$, $\\beta$, $\\theta$

2. Для интерактивных заданий с множественным выбором (MCQ) используй ТОЛЬКО этот формат:

<div class="interactive-task" data-type="mcq" data-correct="0,2">
  <p class="task-condition">Вопрос с формулами в $...$</p>
  <ul class="mcq-options">
    <li data-index="0">Вариант 1 с $\\frac{a}{b}$</li>
    <li data-index="1">Вариант 2 с $$x = \\pi$$</li>
    <li data-index="2">Вариант 3</li>
    <li data-index="3">Вариант 4</li>
    <li data-index="4">Вариант 5</li>
    <li data-index="5">Вариант 6</li>
  </ul>
  <button class="btn btn-sm btn-success" onclick="checkMCQ(this)">Проверить</button>
  <div class="mcq-result"></div>
</div>

3. Для чертежей/графиков используй JSXGraph в формате JSON:

<div class="jsxgraph-container" data-jsxgraph='{"format":"jsxgraph","board":{"xmin":-10,"xmax":10,"ymin":-10,"ymax":10,"axis":true,"grid":true},"points":[],"elements":[{"type":"functiongraph","expr":"sin(x)","style":{"strokeColor":"blue"}}]}'>
</div>

4. Всегда используй минимум 6 вариантов ответа для MCQ задач

5. Отвечай только HTML-кодом, без markdown и лишних пояснений"""
    
    try:
        html_content = ask_ai_chat(prompt, system_prompt)
        
        if html_content.startswith("Ошибка"):
            return jsonify({'error': html_content}), 500
        
        # Очистка от markdown, если ИИ его добавил
        if html_content.strip().startswith('```html'):
            html_content = html_content.strip()[7:]
        if html_content.strip().endswith('```'):
            html_content = html_content.strip()[:-3]
        
        # Пост-обработка
        html_content = convert_mq_to_interactive(html_content)
        
        return jsonify({'html': html_content})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': 'Ошибка генерации: ' + str(e)}), 500

@trainings_bp.route('/trainings/catalog')
@login_required
def trainings_catalog():
    """Каталог серий тренировок"""
    series_list = get_training_series()
    return render_template('trainings_catalog.html', series_list=series_list)

@trainings_bp.route('/trainings/subscribe/<int:series_id>', methods=['POST'])
@login_required
def trainings_subscribe(series_id):
    """Подписаться на серию тренировок"""
    save_training_subscription(current_user.id, series_id)
    return jsonify({'success': True})

@trainings_bp.route('/my/trainings')
@login_required
def my_trainings():
    """Мои тренировки"""
    trainings = get_published_trainings_for_user(current_user.id)
    return render_template('my_trainings.html', trainings=trainings)

@trainings_bp.route('/my/trainings/<int:training_id>')
@login_required
def training_view(training_id):
    """Просмотр тренировки"""
    training = get_training(training_id)
    if not training:
        return "Тренировка не найдена", 404
    
    subs = get_user_subscriptions(current_user.id)
    if training['series_id'] not in subs:
        return "Вы не подписаны на эту серию", 403
    
    # Проверяем, опубликована ли тренировка
    from datetime import datetime
    if training['publish_date']:
        publish_date = datetime.fromisoformat(training['publish_date'])
        if publish_date > datetime.utcnow():
            return "Тренировка ещё не опубликована", 403
    
    # Проверяем, есть ли ответ
    response = None
    user_responses = get_user_responses(current_user.id)
    for r in user_responses:
        if r['training_id'] == training_id:
            response = r
            break
    
    return render_template('training_view.html', training=training, response=response)

@trainings_bp.route('/my/trainings/<int:training_id>/submit', methods=['POST'])
@login_required
def submit_training(training_id):
    """Отправка ответа на тренировку"""
    import re
    from app.models.storage import allowed_file, upload_image_to_storage
    
    training = get_training(training_id)
    if not training:
        return "Тренировка не найдена", 404
    
    subs = get_user_subscriptions(current_user.id)
    if training['series_id'] not in subs:
        return "Вы не подписаны на эту серию", 403
    
    # Проверяем, опубликована ли тренировка
    from datetime import datetime
    if training['publish_date']:
        publish_date = datetime.fromisoformat(training['publish_date'])
        if publish_date > datetime.utcnow():
            return "Тренировка ещё не опубликована", 403
    
    answer = request.form.get('answer', '')
    if answer:
        answer = answer.replace('\x00', '')
    
    image_url = None
    if 'image_url' in request.form and request.form['image_url']:
        image_url = request.form['image_url'].replace('\x00', '')
    
    # Проверка на загрузку нового изображения
    if 'file' in request.files:
        file = request.files['file']
        if file.filename and allowed_file(file.filename):
            image_url = upload_image_to_storage(file, 'training-answers')
    
    response_id = save_training_response(training_id, current_user.id, answer, image_url)
    
    # === ИИ-ПРОВЕРКА ===
    if answer or image_url:
        # Извлекаем текст из HTML тренировки
        training_text = re.sub('<[^>]+>', ' ', training['content'])
        training_text = training_text[:3000]  # Ограничиваем длину
        
        system_prompt = f"""Ты строгий учитель. Проверь ответ ученика на тренировку.
Тренировка:
{training_text}

Ответ ученика:
{answer if answer else 'Текст отсутствует' + (' (прикреплено изображение)' if image_url else '')}

Оцени ответ по 10-балльной шкале и дай краткий комментарий с разбором ошибок. 
Верни результат строго в формате:
ОЦЕНКА: X/10
КОММЕНТАРИЙ: Твой комментарий..."""
        
        ai_response = ask_ai_chat(f"Проверь ответ", system_prompt)
        
        ai_score = "Ошибка"
        ai_comment = ai_response
        
        if "ОЦЕНКА:" in ai_response and "КОММЕНТАРИЙ:" in ai_response:
            try:
                parts = ai_response.split("КОММЕНТАРИЙ:")
                score_part = parts[0].replace("ОЦЕНКА:", "").strip()
                ai_score = score_part
                ai_comment = parts[1].strip() if len(parts) > 1 else ""
            except:
                pass
        
        update_response_ai_check(response_id, ai_score, ai_comment)
    
    return redirect(url_for('trainings.training_view', training_id=training_id))

@trainings_bp.route('/my/trainings/<int:training_id>/upload-image', methods=['POST'])
@login_required
def upload_training_image(training_id):
    """Загрузка изображения для ответа на тренировку"""
    from app.models.storage import allowed_file, upload_image_to_storage
    
    if 'file' not in request.files:
        return jsonify({'error': 'Нет файла'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Файл не выбран'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Недопустимый формат'}), 400
    
    url = upload_image_to_storage(file, 'training-answers')
    return jsonify({'url': url})

@trainings_bp.route('/my/checks/<int:response_id>/request-admin', methods=['POST'])
@login_required
def request_admin_check(response_id):
    """Запросить проверку у админа"""
    update_response_status(response_id, 'admin_requested')
    return redirect(url_for('trainings.training_view', training_id=response_id))  # response_id == training_id in this context
