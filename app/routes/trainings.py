import re
import random
from flask import Blueprint, render_template, redirect, request, jsonify
from flask_login import login_required, current_user
from app.auth import admin_required
from app.models.trainings import *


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
    import re
    from app.ai import ask_ai_chat
    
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

    response_id = save_training_response(training_id, current_user.id, answer, image_url)

    # === ИИ-ПРОВЕРКА ===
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
        if name:
            create_series(name, short_name, description)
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
        update_series(series_id, name, short_name, description)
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

@trainings_bp.route('/admin/trainings/generate', methods=['POST'])
@login_required
@admin_required
def admin_generate_training():
    import re
    import random
    from app.ai import ask_ai_chat
    
    prompt = request.json.get('prompt')
    if not prompt:
        return {'error': 'Пустой запрос'}, 400
    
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

<div class="interactive-task" data-type="jsxgraph">
  <p class="task-condition">Постройте график функции $y = sin(x)$</p>
  <div class="jsxgraph-container" data-jsxgraph='{"format":"jsxgraph","board":{"xmin":-10,"xmax":10,"ymin":-10,"ymax":10,"axis":true,"grid":true},"points":[],"elements":[{"type":"functiongraph","expr":"sin(x)","style":{"strokeColor":"blue"}}]}'>
  </div>
</div>

4. Всегда используй минимум 6 вариантов ответа для MCQ задач

5. Отвечай только HTML-кодом, без markdown и лишних пояснений"""
    
    html_content = ask_ai_chat(prompt, system_prompt)
    
    if html_content.startswith("Ошибка"):
        return {'error': html_content}, 500
    
    # Очистка от markdown, если ИИ его добавил
    if html_content.strip().startswith('```html'):
        html_content = html_content.strip()[7:]
    if html_content.strip().endswith('```'):
        html_content = html_content.strip()[:-3]
    
    # Пост-обработка: конвертируем стандартные списки в интерактивные
    html_content = convert_mq_to_interactive(html_content)
    
    return {'html': html_content}


def convert_mq_to_interactive(html):
    """Конвертирует стандартные списки в интерактивные MCQ блоки."""
    # Ищем списки с вариантами ответов (обычно 3-4 элемента)
    pattern = r'<ul>(.*?)</ul>'
    
    def replace_ul(match):
        ul_content = match.group(1)
        # Считаем количество li элементов
        li_count = len(re.findall(r'<li[^>]*>', ul_content))
        
        if li_count >= 2 and li_count <= 6:
            # Это похоже на MCQ - конвертируем
            # Генерируем случайный правильный индекс
            correct_index = str(random.randint(0, li_count - 1))
            
            # Преобразуем li элементы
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

@trainings_bp.route('/my/trainings/<int:training_id>/upload-image', methods=['POST'])
@login_required
def upload_training_image(training_id):
    from app.models.storage import allowed_file, upload_image_to_storage
    
    if 'file' not in request.files:
        return {'error': 'Нет файла'}, 400
    
    file = request.files['file']
    if file.filename == '':
        return {'error': 'Файл не выбран'}, 400
    
    if not allowed_file(file.filename):
        return {'error': 'Недопустимый формат'}, 400
    
    url = upload_image_to_storage(file, 'training-answers')
    return {'url': url}

def convert_mq_to_interactive(html):
    """Конвертирует стандартные списки в интерактивные MCQ блоки с LaTeX."""
    import re
    import random
    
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
