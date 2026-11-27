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
    system_prompt = """Ты помощник для создания учебных тренировок по математике. Создай HTML-код тренировки на основе запроса.

ТРЕБОВАНИЯ К ФОРМАТУ:
1. ВСЕ математические формулы в LaTeX:
   - Inline: $\\sin x = \\frac{1}{2}$
   - Display: $$x = \\frac{\\pi}{6} + \\pi k$$

2. Интерактивные задания — каждый тип в формате data-task (JSON в одинарных кавычках):

ТИП 1 — Множественный выбор (MCQ):
<div class="interactive-task" data-task='{"type":"mcq","correct":["0","2"],"multiple":true}'>
  <p class="task-condition">Вопрос с формулами $x^2$</p>
  <ul class="task-options">
    <li data-index="0">Вариант 1</li>
    <li data-index="1">Вариант 2</li>
    <li data-index="2">Вариант 3</li>
    <li data-index="3">Вариант 4</li>
    <li data-index="4">Вариант 5</li>
    <li data-index="5">Вариант 6</li>
  </ul>
  <button class="task-check-btn">Проверить</button>
  <div class="task-result"></div>
</div>
—"correct" — массив индексов правильных ответов (строки)
—"multiple":true — множественный выбор, false — одиночный
—Минимум 4 варианта (лучше 6)

ТИП 2 — Ввод текста (fill):
<div class="interactive-task" data-task='{"type":"fill","acceptable":["ответ","Ответ","ОТВЕТ"],"caseSensitive":false}'>
  <p class="task-condition">Вставьте ответ: ___</p>
  <input type="text" class="task-input" placeholder="Ваш ответ">
  <button class="task-check-btn">Проверить</button>
  <div class="task-result"></div>
</div>
—"acceptable" — массив приемлемых ответов
—"caseSensitive":false — не учитывать регистр

ТИП 3 — Числовой ввод (numeric):
<div class="interactive-task" data-task='{"type":"numeric","correct":3.14,"tolerance":0.01}'>
  <p class="task-condition">Вычислите значение $\\pi$</p>
  <input type="number" class="task-input" step="any" placeholder="Число">
  <button class="task-check-btn">Проверить</button>
  <div class="task-result"></div>
</div>
—"correct" — правильное число
—"tolerance" — допустимая погрешность

ТИП 4 — Сопоставление (match):
<div class="interactive-task" data-task='{"type":"match","pairs":[["$x^2$","2"],["$x^3$","3"],["$x^4$","4"]]}'>
  <p class="task-condition">Сопоставьте функции и их степени</p>
  <div class="match-rows">
    <div class="match-row">
      <span class="match-left">$x^2$</span>
      <select class="match-select"><option value="">— выберите —</option><option value="2">2</option><option value="3">3</option><option value="4">4</option></select>
    </div>
    <div class="match-row">
      <span class="match-left">$x^3$</span>
      <select class="match-select"><option value="">— выберите —</option><option value="2">2</option><option value="3">3</option><option value="4">4</option></select>
    </div>
    <div class="match-row">
      <span class="match-left">$x^4$</span>
      <select class="match-select"><option value="">— выберите —</option><option value="2">2</option><option value="3">3</option><option value="4">4</option></select>
    </div>
  </div>
  <button class="task-check-btn">Проверить</button>
  <div class="task-result"></div>
</div>
—"pairs" — массив пар [левое_значение, правое_значение]
—Левые элементы идут по порядку, в каждом select все правые варианты

ТИП 5 — Упорядочивание (order):
<div class="interactive-task" data-task='{"type":"order","correct":["1. Найти ОДЗ","2. Решить уравнение","3. Проверить корни","4. Записать ответ"]}'>
  <p class="task-condition">Расположите шаги решения в правильном порядке</p>
  <ul class="order-list">
    <li class="order-item" data-value="3. Проверить корни">
      <span class="order-text">3. Проверить корни</span>
      <button class="order-up">▲</button>
      <button class="order-down">▼</button>
    </li>
    <li class="order-item" data-value="1. Найти ОДЗ">
      <span class="order-text">1. Найти ОДЗ</span>
      <button class="order-up">▲</button>
      <button class="order-down">▼</button>
    </li>
    <li class="order-item" data-value="2. Решить уравнение">
      <span class="order-text">2. Решить уравнение</span>
      <button class="order-up">▲</button>
      <button class="order-down">▼</button>
    </li>
    <li class="order-item" data-value="4. Записать ответ">
      <span class="order-text">4. Записать ответ</span>
      <button class="order-up">▲</button>
      <button class="order-down">▼</button>
    </li>
  </ul>
  <button class="task-check-btn">Проверить</button>
  <div class="task-result"></div>
</div>
—"correct" — правильный порядок значений
—Элементы перемешиваются при загрузке автоматически

ТИП 6 — Распределение по категориям (categorize):
<div class="interactive-task" data-task='{"type":"categorize","categories":["Чётное","Нечётное"],"items":{"2":"Чётное","3":"Нечётное","4":"Чётное","5":"Нечётное"}}'>
  <p class="task-condition">Распределите числа по категориям</p>
  <div class="categorize-container">
    <div class="category-pool">
      <div class="category-item" data-value="2">2</div>
      <div class="category-item" data-value="3">3</div>
      <div class="category-item" data-value="4">4</div>
      <div class="category-item" data-value="5">5</div>
    </div>
    <div class="category-boxes">
      <div class="category-box" data-category="Чётное">
        <h4>Чётное</h4>
        <div class="category-drop"></div>
      </div>
      <div class="category-box" data-category="Нечётное">
        <h4>Нечётное</h4>
        <div class="category-drop"></div>
      </div>
    </div>
  </div>
  <button class="task-check-btn">Проверить</button>
  <div class="task-result"></div>
</div>
—"categories" — массив названий категорий
—"items" — объект {значение: правильная_категория}
—Ученик кликает по элементу, затем по категории

3а. Для чертежей — SVG:
<div class="diagram float-right"><svg viewBox="0 0 230 215" xmlns="http://www.w3.org/2000/svg">
    <line x1="45" y1="170" x2="135" y2="170" stroke="#333" stroke-width="2"/>
    <line x1="45" y1="170" x2="117" y2="45" stroke="#333" stroke-width="2"/>
    <line x1="135" y1="170" x2="117" y2="45" stroke="#333" stroke-width="2"/>
    <path d="M 77 170 A 32 32 0 0 0 61 142" fill="none" stroke="#555" stroke-width="1.5"/>
    <circle cx="45" cy="170" r="2.5" fill="#333"/>
    <circle cx="135" cy="170" r="2.5" fill="#333"/>
    <circle cx="117" cy="45" r="2.5" fill="#333"/>
    <text x="34" y="187" font-size="14" text-anchor="middle">A</text>
    <text x="142" y="187" font-size="14" text-anchor="middle">B</text>
    <text x="119" y="35" font-size="14" text-anchor="middle">C</text>
    <text x="90" y="194" font-size="13" text-anchor="middle">5</text>
    <text x="65" y="98" font-size="13" text-anchor="middle">8</text>
    <text x="83" y="151" font-size="12" text-anchor="middle">60°</text>
  </svg></div>

3б. Для графиков — JSXGraph:
<div class="jsxgraph-container" data-jsxgraph='{"format":"jsxgraph","board":{"xmin":-10,"xmax":10,"ymin":-10,"ymax":10,"axis":true,"grid":true},"elements":[{"type":"functiongraph","expr":"sin(x)","style":{"strokeColor":"blue"}}]}'></div>

4. Смешивай типы заданий в одной тренировке.
5. НЕ используй атрибуты onclick в HTML. Все обработчики кликов будут добавлены через JavaScript делегирование.
6. Отвечай ТОЛЬКО HTML-кодом, без markdown и пояснений."""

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
