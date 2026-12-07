import json
from app.models.catalog import get_generation_prompts, get_all_prompts, get_parse_prompts
from flask import Blueprint, render_template, redirect, request
from flask_login import login_required, current_user
from app.auth import admin_required
from flask import jsonify
from app.models.users import get_all_users, delete_user, update_user_role
from app.models.catalog import (get_all_prompts, get_prompt_by_id, add_prompt, update_prompt, delete_prompt,
                                get_public_prompts, get_public_prompt_by_id, add_public_prompt, update_public_prompt, delete_public_prompt,
                                get_catalog_templates, get_catalog_template_by_id, add_catalog_template, update_catalog_template, delete_catalog_template,
                                get_parse_prompts, add_user_prompt)
from app.models.knowledge import (get_all_knowledge, get_knowledge_by_id, add_knowledge, 
                                   update_knowledge, delete_knowledge, search_knowledge_advanced, vectorize_all_knowledge)
from app.models.tasks import get_all_tasks, get_task_by_id, create_task, update_task, delete_task, search_tasks, get_task_keywords
from app.models.knowledge import vectorize_all_knowledge
from app.models.ai_logs import get_ai_logs, get_ai_log_by_id, get_ai_logs_count, clear_ai_logs, get_unique_endpoints, get_unique_models, get_logs_by_group
from app.ai import ask_ai_chat
from app.db import get_db
import os
import uuid
from werkzeug.utils import secure_filename

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def build_search_config_from_form(form):
    """Собирает JSON search_config из отдельных полей формы."""
    config = {
        'mode': form.get('sc_mode', 'vector'),
        'limit': int(form.get('sc_limit', 3)),
        'threshold': float(form.get('sc_threshold', 0.5)),
        'example_count': int(form.get('sc_example_count', 5)),
        'example_pool': int(form.get('sc_example_pool', 15)),
        'tag_mode': form.get('sc_tag_mode', 'include'),  # 'include' или 'exclude'
    }
    sc_example_threshold = form.get('sc_example_threshold', '').strip()
    if sc_example_threshold:
        config['example_threshold'] = float(sc_example_threshold)
    tags = form.get('sc_tags', '').strip()
    if tags:
        config['tags'] = [t.strip() for t in tags.split(',') if t.strip()]
    return json.dumps(config)

@admin_bp.route('')
@login_required
@admin_required
def admin_dashboard():
    return render_template('admin_dashboard.html')

@admin_bp.route('/users')
@login_required
@admin_required
def admin_users():
    return render_template('admin_users.html', users=get_all_users())

@admin_bp.route('/users/delete/<int:user_id>')
@login_required
@admin_required
def delete_user_route(user_id):
    if user_id == current_user.id:
        return "Нельзя удалить самого себя", 403
    delete_user(user_id)
    return redirect(url_for('admin.admin_users'))

@admin_bp.route('/users/role/<int:user_id>/<role>')
@login_required
@admin_required
def change_role(user_id, role):
    update_user_role(user_id, role)
    return redirect(url_for('admin.admin_users'))

@admin_bp.route('/test-query', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_test_query():
    prompts = get_generation_prompts()
    results = None
    full_prompt = None
    selected_id = None
    user_text = None

    if request.method == 'POST':
        user_text = request.form.get('user_request', '')
        selected_id = request.form.get('prompt_profile')

        if user_text.strip() and selected_id:
            p_data = get_prompt_by_id(selected_id)
            if p_data:
                system_prompt = p_data['text']
                search_config = {}
                if p_data['search_config']:
                    try:
                        search_config = json.loads(p_data['search_config'])
                    except:
                        search_config = {}
                if not search_config:
                    search_config = {'mode': 'vector', 'limit': 3, 'threshold': 0.5}

                found_knowledge = search_knowledge_advanced(user_text, search_config)
                results = []
                for article in found_knowledge:
                    results.append({
                        'id': article['id'], 'title': article['title'],
                        'content': article['content'][:200] + '...' if len(article['content']) > 200 else article['content'],
                        'score': round(article['score'] * 100, 1),
                        'score_color': 'green' if article['score'] > 0.7 else ('orange' if article['score'] > 0.5 else 'red')
                    })

                if found_knowledge:
                    context_str = "\n\n### Важная информация из Базы Знаний:\n"
                    for article in found_knowledge:
                        context_str += f"--- Статья: {article['title']} ---\n{article['content']}\n\n"
                    full_prompt = system_prompt + context_str
                else:
                    full_prompt = system_prompt

                prompt_tokens = len(full_prompt.split())
                full_prompt = f"[Токенов: ~{prompt_tokens}]\n\n{full_prompt}"

    return render_template('admin_test_query.html', prompts=prompts, results=results, full_prompt=full_prompt, selected_id=selected_id, user_text=user_text)

# --- ПРОМПТЫ ---
@admin_bp.route('/prompts')
@login_required
@admin_required
def admin_prompts():
    return render_template('admin_prompts.html', prompts=get_all_prompts())

@admin_bp.route('/prompts/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_prompt_route():
    if request.method == 'POST':
        name = request.form.get('name')
        key = request.form.get('key')
        text = request.form.get('text')
        p_type = request.form.get('type')
        search_config = build_search_config_from_form(request.form)
        if add_prompt(name, key, text, p_type, search_config):
            return redirect('/admin/prompts')
        else:
            return "Ошибка: Ключ или название должны быть уникальными"
    return render_template('edit_prompt.html', prompt=None, sc={})


@admin_bp.route('/prompts/edit/<int:p_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_prompt_route(p_id):
    prompt = get_prompt_by_id(p_id)
    if not prompt:
        return "Не найдено", 404
    if request.method == 'POST':
        name = request.form.get('name')
        key = request.form.get('key')
        text = request.form.get('text')
        p_type = request.form.get('type')
        search_config = build_search_config_from_form(request.form)
        update_prompt(p_id, name, key, text, p_type, search_config)
        return redirect('/admin/prompts')

    # Парсим существующий search_config для подстановки в форму
    sc = {}
    if prompt.get('search_config'):
        try:
            sc = json.loads(prompt['search_config'])
        except (json.JSONDecodeError, TypeError):
            pass
    return render_template('edit_prompt.html', prompt=prompt, sc=sc)

@admin_bp.route('/prompts/delete/<int:p_id>')
@login_required
@admin_required
def delete_prompt_route(p_id):
    delete_prompt(p_id)
    return redirect('/admin/prompts')

# --- БАЗА ЗНАНИЙ ---
@admin_bp.route('/knowledge')
@login_required
@admin_required
def admin_knowledge():
    tag_filter = request.args.get('tag', '')
    type_filter = request.args.get('type', '')

    conn = get_db()
    cursor = conn.cursor()

    sql = "SELECT id, title, keywords, type, created_at FROM knowledge_base"
    conditions = []
    params = []

    if tag_filter:
        conditions.append("keywords ILIKE %s")
        params.append(f"%{tag_filter}%")
    if type_filter:
        conditions.append("type = %s")
        params.append(type_filter)

    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY created_at DESC"

    cursor.execute(sql, params)
    articles = cursor.fetchall()

    # Все уникальные теги
    cursor.execute("SELECT keywords FROM knowledge_base WHERE keywords IS NOT NULL AND keywords != ''")
    all_rows = cursor.fetchall()
    all_tags = set()
    for r in all_rows:
        if r['keywords']:
            parts = [t.strip() for t in r['keywords'].split(',') if t.strip()]
            all_tags.update(parts)

    conn.close()
    return render_template('admin_knowledge.html',
                         articles=articles,
                         all_tags=sorted(all_tags),
                         current_tag=tag_filter,
                         current_type=type_filter)


@admin_bp.route('/knowledge/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_knowledge_route():
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        keywords = request.form.get('keywords')
        k_type = request.form.get('type', 'rules')
        add_knowledge(title, content, keywords, k_type)
        return redirect('/admin/knowledge')
    return render_template('edit_knowledge.html', article=None)


@admin_bp.route('/knowledge/edit/<int:k_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_knowledge_route(k_id):
    article = get_knowledge_by_id(k_id)
    if not article:
        return "Не найдено", 404
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        keywords = request.form.get('keywords')
        k_type = request.form.get('type', 'rules')
        update_knowledge(k_id, title, content, keywords, k_type)
        return redirect('/admin/knowledge')
    return render_template('edit_knowledge.html', article=article)


@admin_bp.route('/knowledge/delete/<int:k_id>')
@login_required
@admin_required
def delete_knowledge_route(k_id):
    delete_knowledge(k_id)
    return redirect('/admin/knowledge')

@admin_bp.route('/knowledge/duplicate/<int:k_id>')
@login_required
@admin_required
def duplicate_knowledge_route(k_id):
    """Дублирует статью/пример и открывает копию в режиме редактирования."""
    article = get_knowledge_by_id(k_id)
    if not article:
        return "Не найдено", 404
    
    new_title = (article['title'] or 'Копия') + ' (копия)'
    new_id = add_knowledge(
        new_title, 
        article['content'], 
        article['keywords'], 
        article.get('type', 'rules')
    )
    return redirect(f'/admin/knowledge/edit/{new_id}')

@admin_bp.route('/api/knowledge_keywords')
@login_required
def api_knowledge_keywords():
    query = request.args.get('q', '').lower()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT keywords FROM knowledge_base WHERE keywords IS NOT NULL")
    rows = cursor.fetchall()
    all_keywords = set()
    for r in rows:
        if r['keywords']:
            parts = [k.strip().lower() for k in r['keywords'].split(',') if k.strip()]
            all_keywords.update(parts)
    conn.close()
    if query:
        filtered = [k for k in list(all_keywords) if query in k]
    else:
        filtered = list(all_keywords)
    return {"keywords": filtered}

@admin_bp.route('/vectorize')
@login_required
@admin_required
def admin_vectorize():
    result = vectorize_all_knowledge()
    return result

@admin_bp.route('/api/knowledge/<int:k_id>/content')
@login_required
@admin_required
def api_knowledge_content(k_id):
    """API: возвращает содержимое статьи/примера для модального просмотра."""
    article = get_knowledge_by_id(k_id)
    if not article:
        return jsonify({"error": "Не найдено"}), 404
    
    # Убираем NUL-байты из контента
    content = article.get('content', '') or ''
    content = content.replace('\x00', '')
    
    return jsonify({
        "id": article['id'],
        "title": article['title'],
        "content": content,
        "keywords": article.get('keywords') or '',
        "type": article.get('type', 'rules')
    })

# --- КАТАЛОГ ЗАПРОСОВ ---
@admin_bp.route('/catalog')
@login_required
@admin_required
def admin_catalog():
    prompts = get_public_prompts()
    return render_template('admin_catalog.html', prompts=prompts)

@admin_bp.route('/catalog/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_catalog_route():
    if request.method == 'POST':
        content = request.form.get('content')
        keywords = request.form.get('keywords')
        add_public_prompt(content, keywords)
        return redirect('/admin/catalog')
    return render_template('edit_catalog.html', prompt=None)

@admin_bp.route('/catalog/edit/<int:p_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_catalog_route(p_id):
    prompt = get_public_prompt_by_id(p_id)
    if not prompt: return "Не найдено", 404
    if request.method == 'POST':
        content = request.form.get('content')
        keywords = request.form.get('keywords')
        update_public_prompt(p_id, content, keywords)
        return redirect('/admin/catalog')
    return render_template('edit_catalog.html', prompt=prompt)

@admin_bp.route('/catalog/delete/<int:p_id>')
@login_required
@admin_required
def delete_catalog_route(p_id):
    delete_public_prompt(p_id)
    return redirect('/admin/catalog')

@admin_bp.route('/api/keywords')
@login_required
@admin_required
def api_keywords():
    query = request.args.get('q', '').lower()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT keywords FROM public_prompts WHERE keywords IS NOT NULL")
    rows = cursor.fetchall()
    all_keywords = set()
    for r in rows:
        if r['keywords']:
            parts = [k.strip().lower() for k in r['keywords'].split(',') if k.strip()]
            all_keywords.update(parts)
    conn.close()
    if query:
        filtered = [k for k in list(all_keywords) if k.startswith(query)]
    else:
        filtered = list(all_keywords)
    return {"keywords": filtered}

# --- КАТАЛОГ ШАБЛОНОВ ---
@admin_bp.route('/catalog/templates')
@login_required
@admin_required
def admin_catalog_templates():
    templates = get_catalog_templates()
    return render_template('admin_catalog_templates.html', templates=templates)

@admin_bp.route('/catalog/templates/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_catalog_template_route():
    if request.method == 'POST':
        title = request.form.get('title')
        keywords = request.form.get('keywords')
        blocks = request.form.get('blocks')
        add_catalog_template(title, keywords, blocks)
        return redirect('/admin/catalog/templates')
    return render_template('edit_catalog_template.html', template=None)

@admin_bp.route('/catalog/templates/edit/<int:t_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_catalog_template_route(t_id):
    template = get_catalog_template_by_id(t_id)
    if not template: return "Не найдено", 404
    if request.method == 'POST':
        title = request.form.get('title')
        keywords = request.form.get('keywords')
        blocks = request.form.get('blocks')
        update_catalog_template(t_id, title, keywords, blocks)
        return redirect('/admin/catalog/templates')
    return render_template('edit_catalog_template.html', template=template)

@admin_bp.route('/catalog/templates/delete/<int:t_id>')
@login_required
@admin_required
def delete_catalog_template_route(t_id):
    delete_catalog_template(t_id)
    return redirect('/admin/catalog/templates')

# --- БАНК ЗАДАЧ ---
@admin_bp.route('/tasks')
@login_required
@admin_required
def admin_tasks():
    page = request.args.get('page', 1, type=int)
    query = request.args.get('q', '')
    per_page = 20

    conn = get_db()
    cursor = conn.cursor()
    if query:
        count_sql = "SELECT COUNT(*) as cnt FROM tasks WHERE LOWER(condition) LIKE %s OR LOWER(keywords) LIKE %s"
        cursor.execute(count_sql, (f'%{query.lower()}%', f'%{query.lower()}%'))
    else:
        cursor.execute("SELECT COUNT(*) as cnt FROM tasks")
    total = cursor.fetchone()['cnt']

    offset = (page - 1) * per_page
    if query:
        sql = '''SELECT id, condition, hint, solution, answer, keywords, created_at FROM tasks WHERE LOWER(condition) LIKE %s OR LOWER(keywords) LIKE %s ORDER BY created_at DESC LIMIT %s OFFSET %s'''
        cursor.execute(sql, (f'%{query.lower()}%', f'%{query.lower()}%', per_page, offset))
    else:
        sql = '''SELECT id, condition, hint, solution, answer, keywords, created_at FROM tasks ORDER BY created_at DESC LIMIT %s OFFSET %s'''
        cursor.execute(sql, (per_page, offset))

    tasks = [dict(row) for row in cursor.fetchall()]
    conn.close()
    total_pages = (total + per_page - 1) // per_page

    return render_template('admin_tasks.html', tasks=tasks, total=total, page=page, total_pages=total_pages, query=query)

@admin_bp.route('/tasks/search')
@login_required
@admin_required
def admin_tasks_search():
    query = request.args.get('q', '')
    page = request.args.get('page', 1, type=int)
    per_page = 30
    if query:
        tasks = search_tasks(query, limit=per_page)
    else:
        tasks, _ = get_all_tasks(limit=per_page)
    return render_template('admin_tasks.html', tasks=tasks, query=query, page=page, total_pages=1, total=len(tasks))

@admin_bp.route('/tasks/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_task_route():
    if request.method == 'POST':
        condition = request.form.get('condition')
        hint = request.form.get('hint')
        solution = request.form.get('solution')
        answer = request.form.get('answer')
        keywords = request.form.get('keywords')
        if not condition: return "Ошибка: условие обязательно", 400
        if keywords:
            keywords = ', '.join([k.strip() for k in keywords.split(',') if k.strip()])
        create_task(condition=condition, hint=hint if hint else None, solution=solution if solution else None, answer=answer if answer else None, keywords=keywords if keywords else None, user_id=current_user.id)
        return redirect('/admin/tasks')
    return render_template('edit_task.html', task=None)

@admin_bp.route('/tasks/edit/<int:task_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_task_route(task_id):
    task = get_task_by_id(task_id)
    if not task: return "Задача не найдена", 404
    if request.method == 'POST':
        condition = request.form.get('condition')
        hint = request.form.get('hint')
        solution = request.form.get('solution')
        answer = request.form.get('answer')
        keywords = request.form.get('keywords')
        if not condition: return "Ошибка: условие обязательно", 400
        if keywords:
            keywords = ', '.join([k.strip() for k in keywords.split(',') if k.strip()])
        update_task(task_id=task_id, condition=condition, hint=hint if hint else None, solution=solution if solution else None, answer=answer if answer else None, keywords=keywords if keywords else None)
        return redirect('/admin/tasks')
    return render_template('edit_task.html', task=task)

@admin_bp.route('/tasks/delete/<int:task_id>', methods=['POST'])
@login_required
@admin_required
def delete_task_route(task_id):
    delete_task(task_id)
    return redirect('/admin/tasks')

# --- ПАРСЕР ЗАДАЧ ---
@admin_bp.route('/parse')
@login_required
@admin_required
def admin_parse():
    prompts = get_parse_prompts()
    default_id = "1"
    for p in prompts:
        if p['key'] and p['key'].startswith('parse'):
            default_id = str(p['id'])
            break
    return render_template('admin_parse.html', prompts=prompts, default_id=default_id)

@admin_bp.route('/parse', methods=['POST'])
@login_required
@admin_required
def admin_parse_process():
    raw_text = request.form.get('raw_text')
    selected_id = request.form.get('parse_profile')

    if not raw_text or not raw_text.strip():
        prompts = get_parse_prompts()
        return render_template('admin_parse.html', prompts=prompts, error="Введите текст для разбора", raw_text=raw_text or '')

    p_data = get_prompt_by_id(selected_id)
    system_prompt = "Ты помощник методиста. Разбей текст на отдельные задачи. Каждая задача должна содержать условие, подсказку (если есть), решение и ответ. Верни результат в формате JSON-массива: [{\"condition\": \"...\", \"hint\": \"...\", \"solution\": \"...\", \"answer\": \"...\"}]. Если подсказки нет, укажи null или пропусти поле."
    if p_data and p_data['text']:
        system_prompt = p_data['text']

    log_context = {
        'user_id': current_user.id,
        'endpoint': 'parse'
    }

    response = ask_ai_chat(f"Разбери текст на задачи:\n\n{raw_text}", system_prompt, log_context=log_context)

    if response.startswith("Ошибка"):
        prompts = get_parse_prompts()
        return render_template('admin_parse.html', prompts=prompts, error=response, raw_text=raw_text)

    try:
        json_text = response
        if "```json" in json_text:
            json_text = json_text.split("```json")[1].split("```")[0]
        elif "```" in json_text:
            parts = json_text.split("```")
            if len(parts) >= 2:
                json_text = parts[1]
        tasks = json.loads(json_text.strip())
        if isinstance(tasks, dict):
            tasks = [tasks]
        normalized_tasks = []
        for t in tasks:
            normalized_tasks.append({
                'condition': t.get('condition', t.get('условие', '')),
                'hint': t.get('hint', t.get('подсказка', None)),
                'solution': t.get('solution', t.get('решение', '')),
                'answer': t.get('answer', t.get('ответ', ''))
            })
        tasks = normalized_tasks
    except json.JSONDecodeError as e:
        prompts = get_parse_prompts()
        return render_template('admin_parse.html', prompts=prompts, error=f"Ошибка разбора JSON: {str(e)}", raw_text=raw_text)

    all_keywords = get_task_keywords()
    return render_template('parse_preview.html', tasks=tasks, all_keywords_json=json.dumps(all_keywords))

@admin_bp.route('/parse/confirm', methods=['POST'])
@login_required
@admin_required
def admin_parse_confirm():
    count = int(request.form.get('count', 0))
    saved_count = 0
    for i in range(count):
        if request.form.get(f'delete_{i}'):
            continue
        condition = request.form.get(f'condition_{i}')
        hint = request.form.get(f'hint_{i}')
        solution = request.form.get(f'solution_{i}')
        answer = request.form.get(f'answer_{i}')
        keywords = request.form.get(f'keywords_{i}')
        if not condition or not condition.strip():
            continue
        if keywords:
            keywords = ', '.join([k.strip() for k in keywords.split(',') if k.strip()])
        create_task(condition=condition.strip(), hint=hint.strip() if hint else None, solution=solution.strip() if solution else None, answer=answer.strip() if answer else None, keywords=keywords if keywords else None, user_id=current_user.id)
        saved_count += 1
    return redirect('/admin/tasks')

# === ЗАГРУЗКА ИЗОБРАЖЕНИЙ ===

import uuid
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'svg', 'webp'}

def get_upload_folder():
    """Получить абсолютный путь к папке загрузок"""
    from flask import current_app
    folder = os.path.join(current_app.root_path, '..', 'static', 'uploads', 'images')
    folder = os.path.abspath(folder)
    if not os.path.exists(folder):
        os.makedirs(folder, exist_ok=True)
    return folder

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@admin_bp.route('/upload-image', methods=['POST'])
@login_required
@admin_required
def upload_image():
    """Загрузка изображения администратором"""
    try:
        if 'file' not in request.files:
            return {'error': 'Нет файла'}, 400

        file = request.files['file']
        if file.filename == '':
            return {'error': 'Файл не выбран'}, 400

        if not allowed_file(file.filename):
            return {'error': 'Недопустимый формат. Разрешены: png, jpg, jpeg, gif, svg, webp'}, 400

        upload_folder = get_upload_folder()
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = uuid.uuid4().hex + '.' + ext
        filepath = os.path.join(upload_folder, filename)

        file.save(filepath)

        return {
            'success': True,
            'filename': filename,
            'url': '/uploads/images/' + filename
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {'error': 'Ошибка сервера: ' + str(e)}, 500


@admin_bp.route('/images')
@login_required
@admin_required
def list_images():
    """Список загруженных изображений"""
    try:
        upload_folder = get_upload_folder()
        images = []

        for filename in os.listdir(upload_folder):
            if allowed_file(filename):
                filepath = os.path.join(upload_folder, filename)
                images.append({
                    'filename': filename,
                    'url': '/uploads/images/' + filename,
                    'size': os.path.getsize(filepath)
                })

        # Сортируем по размеру имени (новые UUID в начале)
        images.sort(key=lambda x: x['filename'], reverse=True)

        return {'images': images[:50]}
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {'images': [], 'error': str(e)}


@admin_bp.route('/delete-image/<filename>', methods=['POST'])
@login_required
@admin_required
def delete_image(filename):
    """Удаление изображения"""
    try:
        upload_folder = get_upload_folder()
        safe_name = secure_filename(filename)
        filepath = os.path.join(upload_folder, safe_name)

        # Проверяем безопасность пути
        if not os.path.abspath(filepath).startswith(os.path.abspath(upload_folder)):
            return {'error': 'Недопустимый путь'}, 403

        if os.path.exists(filepath):
            os.remove(filepath)
            return {'success': True}
        else:
            return {'error': 'Файл не найден'}, 404
    except Exception as e:
        return {'error': str(e)}, 500


@admin_bp.route('/ai-logs')
@login_required
@admin_required
def admin_ai_logs():
    page = request.args.get('page', 1, type=int)
    per_page = 30
    endpoint = request.args.get('endpoint', '')
    status = request.args.get('status', '')
    model = request.args.get('model', '')
    
    logs = get_ai_logs(limit=per_page, offset=(page-1)*per_page, 
                       endpoint=endpoint if endpoint else None,
                       status=status if status else None,
                       model=model if model else None)
    total = get_ai_logs_count(endpoint=endpoint if endpoint else None,
                              status=status if status else None,
                              model=model if model else None)
    
    return render_template('admin_ai_logs.html', 
                          logs=logs, total=total, page=page,
                          per_page=per_page,
                          total_pages=(total + per_page - 1) // per_page,
                          current_endpoint=endpoint,
                          current_status=status,
                          current_model=model,
                          endpoints=get_unique_endpoints(),
                          models=get_unique_models())

@admin_bp.route('/ai-logs/<int:log_id>')
@login_required
@admin_required
def admin_ai_log_detail(log_id):
    log = get_ai_log_by_id(log_id)
    if not log:
        return "Не найдено", 404
    
    log_data = dict(log)
    if log_data.get('messages'):
        try:
            log_data['messages_parsed'] = json.loads(log_data['messages'])
        except:
            log_data['messages_parsed'] = []
    if log_data.get('tools'):
        try:
            log_data['tools_parsed'] = json.loads(log_data['tools'])
        except:
            log_data['tools_parsed'] = []
    if log_data.get('parameters'):
        try:
            log_data['parameters_parsed'] = json.loads(log_data['parameters'])
        except:
            log_data['parameters_parsed'] = {}
    if log_data.get('response_raw'):
        try:
            log_data['response_raw_parsed'] = json.loads(log_data['response_raw'])
        except:
            log_data['response_raw_parsed'] = {}
    if log_data.get('tool_calls'):
        try:
            log_data['tool_calls_parsed'] = json.loads(log_data['tool_calls'])
        except:
            log_data['tool_calls_parsed'] = []
    
    # Загружаем связанные логи из той же группы (цепочки tool calls)
    related_logs = []
    if log_data.get('request_group_id'):
        all_group_logs = get_logs_by_group(log_data['request_group_id'])
        for l in all_group_logs:
            tool_calls_count = 0
            if l.get('tool_calls'):
                try:
                    tool_calls_count = len(json.loads(l['tool_calls']))
                except:
                    pass
            related_logs.append({
                'id': l['id'], 
                'created_at': l['created_at'], 
                'finish_reason': l.get('finish_reason'),
                'tool_calls_count': tool_calls_count,
                'duration_ms': l.get('duration_ms'),
                'is_current': l['id'] == log_id
            })
    
    return render_template('admin_ai_log_detail.html', log=log_data, related_logs=related_logs)

@admin_bp.route('/ai-logs/clear', methods=['POST'])
@login_required
@admin_required
def admin_ai_logs_clear():
    clear_ai_logs()
    return redirect('/admin/ai-logs')
