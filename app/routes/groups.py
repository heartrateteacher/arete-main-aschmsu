import json
from flask import Blueprint, render_template, redirect, request, session
from flask_login import login_required, current_user
from app.models.variants import (create_variant, add_task_to_variant, get_variant, get_user_variants,
                                 delete_variant, remove_task_from_variant, update_variant_title,
                                 create_template, add_block_to_template, get_user_templates,
                                 get_template, delete_template)
from app.models.tasks import search_tasks_by_keywords, get_task_keywords, get_favorite_task_ids
from app.db import get_db

from app.models.quiz import get_user_quiz_templates

constructor_bp = Blueprint('constructor', __name__)

@constructor_bp.route('/constructor')
@login_required
def constructor():
    templates = get_user_templates(current_user.id)
    return render_template('constructor.html', templates=templates)

@constructor_bp.route('/constructor/generate', methods=['POST'])
@login_required
def constructor_generate():
    try:
        data = request.get_json()
        blocks = data.get('blocks', []) if data else []
        if not blocks: return {'error': 'Нет блоков'}, 400
        all_tasks = []
        warnings = []
        position = 1
        used_task_ids = set()
        for block in blocks:
            count = int(block.get('count', 1))
            keywords = block.get('keywords', '')
            if not keywords: continue
            tasks = search_tasks_by_keywords(keywords, exclude_ids=list(used_task_ids), limit=count)
            if len(tasks) < count:
                warnings.append({'keywords': keywords, 'requested': count, 'found': len(tasks)})
            for task in tasks[:count]:
                all_tasks.append({'id': task['id'], 'position': position, 'keywords': keywords})
                used_task_ids.add(task['id'])
                position += 1
        session['preview_task_ids'] = [t['id'] for t in all_tasks]
        session['preview_keywords'] = {t['id']: t['keywords'] for t in all_tasks}
        session['preview_warnings'] = warnings
        return {'success': True, 'task_count': len(all_tasks), 'warnings': warnings}
    except Exception as e:
        return {'error': str(e)}, 500

@constructor_bp.route('/constructor/preview')
@login_required
def constructor_preview():
    task_ids = session.get('preview_task_ids', [])
    keywords_map = session.get('preview_keywords', {})
    warnings = session.get('preview_warnings', [])
    if not task_ids: return redirect('/constructor')
    conn = get_db()
    cursor = conn.cursor()
    placeholders = ','.join(['%s' for _ in task_ids])
    cursor.execute(f'SELECT id, condition, hint, solution, answer, keywords FROM tasks WHERE id IN ({placeholders})', task_ids)
    rows = cursor.fetchall()
    conn.close()
    tasks = []
    for task_id in task_ids:
        for row in rows:
            if row['id'] == task_id:
                tasks.append({'id': row['id'], 'condition': row['condition'], 'hint': row['hint'], 'solution': row['solution'], 'answer': row['answer'], 'keywords': keywords_map.get(task_id, row['keywords'])})
                break
    all_keywords = get_task_keywords()
    favorite_ids = get_favorite_task_ids(current_user.id)
    return render_template('constructor_preview.html', tasks=tasks, warnings=warnings, all_keywords_json=json.dumps(all_keywords), favorite_ids_json=json.dumps(favorite_ids))

@constructor_bp.route('/constructor/save', methods=['POST'])
@login_required
def constructor_save():
    title = request.form.get('title', 'Вариант без названия')
    task_ids = session.get('preview_task_ids', [])
    keywords_map = session.get('preview_keywords', {})
    if not task_ids: return redirect('/constructor')
    variant_id = create_variant(current_user.id, title)
    for position, task_id in enumerate(task_ids, 1):
        keywords = keywords_map.get(task_id, '')
        add_task_to_variant(variant_id, task_id, position, keywords)
    session.pop('preview_task_ids', None)
    session.pop('preview_keywords', None)
    session.pop('preview_warnings', None)
    return redirect(f'/my/variants/{variant_id}')

@constructor_bp.route('/constructor/remove-task', methods=['POST'])
@login_required
def constructor_remove_task():
    try:
        data = request.get_json()
        index = data.get('index', 0)
        task_ids = session.get('preview_task_ids', [])
        keywords_map = session.get('preview_keywords', {})
        if index < len(task_ids):
            task_id = task_ids[index]
            task_ids.pop(index)
            if task_id in keywords_map: del keywords_map[task_id]
            session['preview_task_ids'] = task_ids
            session['preview_keywords'] = keywords_map
        return {'success': True}
    except Exception as e:
        return {'error': str(e)}, 500

@constructor_bp.route('/constructor/replace-task', methods=['POST'])
@login_required
def constructor_replace_task():
    try:
        data = request.get_json()
        index = data.get('index', 0)
        task_ids = session.get('preview_task_ids', [])
        keywords_map = session.get('preview_keywords', {})
        if index >= len(task_ids): return {'error': 'Индекс вне диапазона'}, 400
        task_id = task_ids[index]
        keywords = keywords_map.get(task_id, '')
        tasks = search_tasks_by_keywords(keywords, exclude_ids=task_ids, limit=1)
        if not tasks: return {'error': 'Нет других задач с такими ключевыми словами'}, 400
        new_task = tasks[0]
        task_ids[index] = new_task['id']
        keywords_map[new_task['id']] = keywords
        session['preview_task_ids'] = task_ids
        session['preview_keywords'] = keywords_map
        return {'success': True}
    except Exception as e:
        return {'error': str(e)}, 500

@constructor_bp.route('/constructor/save-template', methods=['POST'])
@login_required
def constructor_save_template():
    blocks_data = request.form.get('blocks')
    title = request.form.get('title', 'Шаблон без названия')
    try:
        blocks = json.loads(blocks_data) if blocks_data else []
    except json.JSONDecodeError:
        return {'error': 'Ошибка данных'}, 400
    template_id = create_template(current_user.id, title)
    for pos, block in enumerate(blocks, 1):
        add_block_to_template(template_id, pos, block.get('count', 1), block.get('keywords', ''))
    return {'success': True, 'template_id': template_id}

@constructor_bp.route('/my/variants')
@login_required
def my_variants():
    variants = get_user_variants(current_user.id)
    return render_template('my_variants.html', variants=variants)

@constructor_bp.route('/my/variants/<int:variant_id>')
@login_required
def view_variant(variant_id):
    variant = get_variant(variant_id)
    if not variant: return "Вариант не найден", 404
    if variant['user_id'] != current_user.id: return "Нет доступа", 403
    all_keywords = get_task_keywords()
    favorite_ids = get_favorite_task_ids(current_user.id)
    return render_template('view_variant.html', variant=variant, all_keywords_json=json.dumps(all_keywords), favorite_ids=favorite_ids)

@constructor_bp.route('/my/variants/<int:variant_id>/delete', methods=['POST'])
@login_required
def delete_variant_route(variant_id):
    if delete_variant(variant_id, current_user.id): return redirect('/my/variants')
    return "Нет доступа", 403

@constructor_bp.route('/my/variants/<int:variant_id>/remove-task/<int:vt_id>', methods=['POST'])
@login_required
def variant_remove_task(variant_id, vt_id):
    remove_task_from_variant(variant_id, vt_id)
    return redirect(f'/my/variants/{variant_id}')

@constructor_bp.route('/my/variants/<int:variant_id>/replace-task/<int:vt_id>', methods=['POST'])
@login_required
def variant_replace_task(variant_id, vt_id):
    variant = get_variant(variant_id)
    if not variant or variant['user_id'] != current_user.id: return "Нет доступа", 403
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT keywords FROM exam_variant_tasks WHERE id = %s", (vt_id,))
    row = cursor.fetchone()
    conn.close()
    if not row: return redirect(f'/my/variants/{variant_id}')
    keywords = row['keywords']
    used_ids = [t['task_id'] for t in variant['tasks']]
    new_tasks = search_tasks_by_keywords(keywords, exclude_ids=used_ids, limit=1)
    if new_tasks:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE exam_variant_tasks SET task_id = %s WHERE id = %s", (new_tasks[0]['id'], vt_id))
        conn.commit()
        conn.close()
    return redirect(f'/my/variants/{variant_id}')

@constructor_bp.route('/my/variants/<int:variant_id>/title', methods=['POST'])
@login_required
def variant_update_title(variant_id):
    title = request.form.get('title', 'Вариант без названия')
    update_variant_title(variant_id, title)
    return redirect(f'/my/variants/{variant_id}')

@constructor_bp.route('/my/templates')
@login_required
def my_templates():
    from app.models.quiz import get_user_quiz_templates
    variant_templates = get_user_templates(current_user.id)
    quiz_templates = get_user_quiz_templates(current_user.id)
    active_tab = request.args.get('tab', 'variants')
    return render_template('my_templates.html',
                          variant_templates=variant_templates,
                          quiz_templates=quiz_templates,
                          active_tab=active_tab)

@constructor_bp.route('/my/templates/<int:template_id>/delete', methods=['POST'])
@login_required
def delete_template_route(template_id):
    if delete_template(template_id, current_user.id): return redirect('/my/templates')
    return "Нет доступа", 403

@constructor_bp.route('/my/templates/<int:template_id>/use')
@login_required
def use_template(template_id):
    template = get_template(template_id)
    if not template or template['user_id'] != current_user.id: return "Шаблон не найден", 404
    blocks = [{'count': b['count'], 'keywords': b['keywords']} for b in template['blocks']]
    return render_template('constructor.html', templates=get_user_templates(current_user.id),
                          template_id=template_id, template_title=template['title'], template_blocks=json.dumps(blocks))

@constructor_bp.route('/my/templates/<int:template_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_my_template(template_id):
    template = get_template(template_id)
    if not template or template['user_id'] != current_user.id: return "Нет доступа", 403
    if request.method == 'POST':
        title = request.form.get('title')
        blocks_json = request.form.get('blocks')
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE exam_templates SET title=%s WHERE id=%s", (title, template_id))
        cursor.execute("DELETE FROM exam_template_blocks WHERE template_id=%s", (template_id,))
        try:
            blocks = json.loads(blocks_json)
            for pos, block in enumerate(blocks, 1):
                cursor.execute("INSERT INTO exam_template_blocks (template_id, position, count, keywords) VALUES (%s, %s, %s, %s)", (template_id, pos, block.get('count', 1), block.get('keywords', '')))
        except Exception as e: pass
        conn.commit()
        conn.close()
        return redirect('/my/templates')
    blocks_json = json.dumps(template['blocks'])
    return render_template('edit_my_template.html', template=template, blocks_json=blocks_json)

@constructor_bp.route('/api/search-tasks')
@login_required
def api_search_tasks():
    keywords = request.args.get('q', '')
    limit = int(request.args.get('limit', 20))
    exclude = request.args.get('exclude', '')
    exclude_ids = [int(x) for x in exclude.split(',') if x.strip().isdigit()] if exclude else []
    tasks = search_tasks_by_keywords(keywords, exclude_ids=exclude_ids, limit=limit)
    return {'tasks': [{'id': t['id'], 'condition': t['condition'][:200] + ('...' if len(t['condition']) > 200 else ''), 'keywords': t.get('keywords', '')} for t in tasks]}

@constructor_bp.route('/test-tooltips')
def test_tooltips():
    return render_template('test_tooltips.html')
