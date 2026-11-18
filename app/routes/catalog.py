import json
import random
from urllib.parse import quote
from flask import Blueprint, render_template, redirect, request
from flask_login import login_required, current_user
from app.models.catalog import (get_public_prompts, get_public_prompt_by_id, add_user_prompt,
                                get_user_prompts, get_user_prompt_by_id, update_user_prompt, delete_user_prompt,
                                get_catalog_templates, get_catalog_template_by_id)
from app.models.tasks import get_task_keywords, get_favorite_task_ids, get_user_favorite_tasks, search_favorite_tasks, is_task_in_favorites, add_task_to_favorites, remove_task_from_favorites

catalog_bp = Blueprint('catalog', __name__)

@catalog_bp.route('/catalog')
@login_required
def catalog():
    prompts = get_public_prompts()
    prompts_list = list(prompts)
    random.shuffle(prompts_list)
    all_prompts_kw = set()
    for p in prompts_list:
        if p['keywords']: all_prompts_kw.update([k.strip().lower() for k in p['keywords'].split(',') if k.strip()])
    unique_prompts_kw = list(all_prompts_kw)
    random.shuffle(unique_prompts_kw)
    tags_prompts = unique_prompts_kw[:5]
    templates = get_catalog_templates()
    templates_list = list(templates)
    all_templates_kw = set()
    for t in templates_list:
        if t['keywords']: all_templates_kw.update([k.strip().lower() for k in t['keywords'].split(',') if k.strip()])
    unique_templates_kw = list(all_templates_kw)
    random.shuffle(unique_templates_kw)
    tags_templates = unique_templates_kw[:5]
    return render_template('catalog.html', prompts=prompts_list, tags_prompts=tags_prompts,
                          all_prompts_keywords_json=json.dumps(unique_prompts_kw), templates=templates_list,
                          tags_templates=tags_templates, all_templates_keywords_json=json.dumps(unique_templates_kw))

@catalog_bp.route('/catalog/generate/<int:p_id>')
@login_required
def catalog_generate(p_id):
    prompt = get_public_prompt_by_id(p_id)
    if not prompt: return "Не найдено", 404
    return redirect(f'/?request_text={quote(prompt["content"])}')

@catalog_bp.route('/catalog/favorite/<int:p_id>', methods=['POST'])
@login_required
def add_to_favorites(p_id):
    prompt = get_public_prompt_by_id(p_id)
    if not prompt: return {"success": False}, 404
    add_user_prompt(current_user.id, prompt['content'], prompt['keywords'])
    return {"success": True}

@catalog_bp.route('/my/favorites')
@login_required
def my_favorites():
    prompts = get_user_prompts(current_user.id)
    return render_template('favorites.html', prompts=prompts)

@catalog_bp.route('/my/favorites/add', methods=['GET', 'POST'])
@login_required
def add_favorite_route():
    if request.method == 'POST':
        content = request.form.get('content')
        keywords = request.form.get('keywords')
        add_user_prompt(current_user.id, content, keywords)
        return redirect('/my/favorites')
    return render_template('edit_favorite.html', prompt=None)

@catalog_bp.route('/my/favorites/edit/<int:p_id>', methods=['GET', 'POST'])
@login_required
def edit_favorite_route(p_id):
    prompt = get_user_prompt_by_id(p_id, current_user.id)
    if not prompt: return "Нет доступа", 403
    if request.method == 'POST':
        content = request.form.get('content')
        keywords = request.form.get('keywords')
        update_user_prompt(p_id, current_user.id, content, keywords)
        return redirect('/my/favorites')
    return render_template('edit_favorite.html', prompt=prompt)

@catalog_bp.route('/my/favorites/delete/<int:p_id>')
@login_required
def delete_favorite_route(p_id):
    delete_user_prompt(p_id, current_user.id)
    return redirect('/my/favorites')

@catalog_bp.route('/my/favorites/generate/<int:p_id>')
@login_required
def favorites_generate(p_id):
    prompt = get_user_prompt_by_id(p_id, current_user.id)
    if not prompt: return "Запрос не найден", 404
    return redirect(f'/?request_text={prompt["content"]}')

@catalog_bp.route('/my/favorites-tasks')
@login_required
def my_favorites_tasks():
    page = request.args.get('page', 1, type=int)
    query = request.args.get('q', '')
    if query: tasks = search_favorite_tasks(current_user.id, query); total = len(tasks)
    else: tasks, total = get_user_favorite_tasks(current_user.id)
    return render_template('my_favorites_tasks.html', tasks=tasks, total=total, query=query)

@catalog_bp.route('/favorites/toggle/<int:task_id>', methods=['POST'])
@login_required
def toggle_favorite(task_id):
    try:
        if is_task_in_favorites(current_user.id, task_id):
            remove_task_from_favorites(current_user.id, task_id)
            return {'status': 'removed', 'in_favorites': False}
        else:
            add_task_to_favorites(current_user.id, task_id)
            return {'status': 'added', 'in_favorites': True}
    except Exception as e:
        return {'error': str(e)}, 500

@catalog_bp.route('/favorites/batch-status', methods=['POST'])
@login_required
def batch_favorite_status():
    try:
        data = request.get_json()
        if not data: return {'favorites': []}
        task_ids = data.get('task_ids', [])
        fav_ids = get_favorite_task_ids(current_user.id)
        return {'favorites': [tid for tid in task_ids if tid in fav_ids]}
    except Exception as e:
        return {'favorites': []}

@catalog_bp.route('/favorites/status/<int:task_id>')
@login_required
def favorite_status(task_id):
    in_fav = is_task_in_favorites(current_user.id, task_id)
    return {'in_favorites': in_fav}

@catalog_bp.route('/api/task_keywords')
@login_required
def api_task_keywords():
    query = request.args.get('q', '').lower().strip()
    keywords_list = get_task_keywords()
    if query: filtered = [kw for kw in keywords_list if query in kw]
    else: filtered = keywords_list
    return {'keywords': filtered[:50]}

@catalog_bp.route('/catalog/template/<int:template_id>/use')
@login_required
def catalog_template_use(template_id):
    template = get_catalog_template_by_id(template_id)
    if not template: return "Шаблон не найден", 404
    from app.models.variants import get_user_templates
    return render_template('constructor.html', templates=get_user_templates(current_user.id),
                          template_id=template_id, template_title=template['title'],
                          template_blocks=template['blocks'])

@catalog_bp.route('/catalog/template/<int:template_id>/save', methods=['POST'])
@login_required
def catalog_template_save(template_id):
    template = get_catalog_template_by_id(template_id)
    if not template: return {"success": False}, 404
    from app.models.variants import create_template, add_block_to_template
    new_id = create_template(current_user.id, template['title'])
    try:
        blocks = json.loads(template['blocks'])
        for pos, block in enumerate(blocks, 1):
            add_block_to_template(new_id, pos, block.get('count', 1), block.get('keywords', ''))
    except: pass
    return {"success": True, "template_id": new_id}

@catalog_bp.route('/api/catalog_template_keywords')
@login_required
def api_catalog_template_keywords():
    from app.models.catalog import get_catalog_template_keywords
    query = request.args.get('q', '').lower()
    keywords_list = get_catalog_template_keywords()
    if query: filtered = [kw for kw in keywords_list if query in kw]
    else: filtered = keywords_list
    return {'keywords': sorted(filtered)}
