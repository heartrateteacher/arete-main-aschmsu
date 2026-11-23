from flask import Blueprint, render_template, redirect, request
from flask import Response
import urllib.parse
from flask_login import login_required, current_user
from app.models.collections import get_user_collections, save_collection, get_collection, update_collection, delete_collection
from app.models.groups import get_groups_by_teacher, assign_to_group
from app.models.students import get_students_by_teacher
from app.models.collections import assign_collection_to_students

coll_bp = Blueprint('coll', __name__)

@coll_bp.route('/my/collections')
@login_required
def my_collections():
    colls = get_user_collections(current_user.id)
    return render_template('my_collections.html', colls=colls)

@coll_bp.route('/my/collections/save', methods=['POST'])
@login_required
def save_coll_route():
    title = request.form.get('title')
    query = request.form.get('query')
    content = request.form.get('content')
    if title and content:
        collection_id = save_collection(current_user.id, title, query, content)
        return {"success": True, "collection_id": collection_id}
    return {"success": False, "message": "Пустой запрос"}, 400

@coll_bp.route('/my/collections/<int:coll_id>', methods=['GET', 'POST'])
@login_required
def view_collection(coll_id):
    coll = get_collection(coll_id)
    if not coll or coll['user_id'] != current_user.id:
        return "Нет доступа", 403
    if request.method == 'POST':
        new_title = request.form.get('title')
        new_content = request.form.get('content')
        update_collection(coll_id, new_title, new_content)
        coll = get_collection(coll_id)
    return render_template('view_collection.html', coll=coll)

@coll_bp.route('/my/collections/delete/<int:coll_id>')
@login_required
def delete_coll_route(coll_id):
    delete_collection(coll_id)
    return redirect('/my/collections')

@coll_bp.route('/my/collections/<int:coll_id>/export/<format>')
@login_required
def export_collection(coll_id, format):
    """Экспорт сохранённой подборки в MD или HTML."""
    coll = get_collection(coll_id)
    if not coll or coll['user_id'] != current_user.id:
        return "Нет доступа", 403
    
    content = coll['content'] or ''
    title = (coll['title'] or 'Подборка').replace('/', '_').replace('\\', '_')
    
    if format == 'md':
        md_content = f"# {coll['title'] or 'Подборка'}\n\n{content}\n"
        
        # Кодируем имя файла для HTTP-заголовка
        encoded_filename = urllib.parse.quote(title + '.md')
        
        response = Response(md_content, mimetype='text/markdown; charset=utf-8')
        response.headers['Content-Disposition'] = f"attachment; filename*=UTF-8''{encoded_filename}"
        return response
    
    elif format == 'html':
        html_content = r'''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>{coll['title'] or 'Подборка'}</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/jsxgraph@1.8.0/distrib/jsxgraph.css">
<script src="https://cdn.jsdelivr.net/npm/jsxgraph@1.8.0/distrib/jsxgraphcore.js"></script>
<script>
window.MathJax = {{
    tex: {{
        inlineMath: [['$', '$'], ['\\\$$', '\\\$$']],
        displayMath: [['$$', '$$'], ['\\\$$', '\\\$$']]
    }}
}};
</script>
<script id="MathJax-script" async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg-full.js"></script>
<style>
body {{ font-family: "Times New Roman", serif; font-size: 12pt; line-height: 1.5; max-width: 800px; margin: 2cm auto; color: #333; }}
.task-card {{ border: 1px solid #ccc; border-radius: 8px; padding: 20px; margin-bottom: 20px; page-break-inside: avoid; }}
.task-number {{ font-weight: bold; font-size: 1.1em; color: #2c5f2d; margin-bottom: 10px; }}
.task-answer {{ font-weight: bold; margin-top: 10px; padding-top: 10px; border-top: 1px dashed #ccc; }}
.task-hint {{ background: #fff8e1; padding: 10px 15px; border-left: 3px solid #ffc107; margin: 10px 0; }}
.diagram {{ margin: 15px 0; max-width: 100%; }}
.diagram.float-right {{ float: right; margin: 0 0 15px 15px; max-width: 40%; }}
.diagram.float-left {{ float: left; margin: 0 15px 15px 0; max-width: 40%; }}
img {{ max-width: 100%; height: auto; }}
svg {{ max-width: 100%; height: auto; }}
.two-columns {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
</style>
</head>
<body>
<h1 style="text-align:center;">{coll['title'] or 'Подборка'}</h1>
{content}
<script>
window.addEventListener('load', function() {{
    setTimeout(function() {{
        document.querySelectorAll('[data-jsxgraph]').forEach(function(block) {{
            try {{
                var jsonStr = block.getAttribute('data-jsxgraph');
                jsonStr = jsonStr.replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>');
                var config = JSON.parse(jsonStr);
                if (config.format !== 'jsxgraph') return;
                
                var id = 'jsx-' + Math.random().toString(36).substr(2, 9);
                block.id = id;
                block.className = 'jsxgraph-container';
                block.style.minHeight = config.height || '300px';
                block.innerHTML = '';
                
                var board = JXG.JSXGraph.initBoard(id, {{
                    boundingbox: [config.board.xmin, config.board.ymax, config.board.xmax, config.board.ymin],
                    axis: config.board.axis || false,
                    grid: config.board.grid || false,
                    showNavigation: false,
                    showCopyright: false,
                    pan: {{x: false, y: false}},
                    zoom: {{wheel: false}}
                }});
                
                var elements = {{}};
                if (config.points) {{
                    config.points.forEach(function(p) {{
                        elements[p.id] = board.create('point', [p.x, p.y], {{
                            name: p.name || p.id,
                            size: p.size || 3,
                            fixed: p.fixed !== false,
                            strokeColor: p.color || '#4a7c59',
                            fillColor: p.color || '#4a7c59',
                            withLabel: p.withLabel !== false
                        }});
                    }});
                }}
                if (config.elements) {{
                    config.elements.forEach(function(el) {{
                        try {{
                            var pts = el.points ? el.points.map(function(id) {{ return elements[id]; }}) : [];
                            switch(el.type) {{
                                case 'segment': if (pts.length >= 2) board.create('segment', [pts[0], pts[1]], el.style || {{}}); break;
                                case 'line': if (pts.length >= 2) board.create('line', [pts[0], pts[1]], el.style || {{}}); break;
                                case 'circle':
                                    var center = elements[el.center] || pts[0];
                                    if (center) {{
                                        if (el.radius !== undefined) board.create('circle', [center, el.radius], el.style || {{}});
                                        else if (pts.length >= 2) board.create('circle', [center, pts[1]], el.style || {{}});
                                    }}
                                    break;
                                case 'polygon': if (pts.length >= 3) board.create('polygon', pts, el.style || {{}}); break;
                                case 'arc': if (pts.length >= 3) board.create('arc', [pts[0], pts[1], pts[2]], el.style || {{}}); break;
                                case 'angle': if (pts.length >= 3) board.create('angle', [pts[0], pts[1], pts[2]], {{radius: el.radius || 0.5, fillColor: 'yellow', fillOpacity: 0.3, withLabel: true}}); break;
                            }}
                        }} catch(e) {{ console.error('Element error:', e); }}
                    }});
                }}
            }} catch(e) {{
                console.error('JSXGraph error:', e);
            }}
        }});
    }}, 500);
}});
</script>
</body>
</html>'''
        
        # Кодируем имя файла для HTTP-заголовка
        encoded_filename = urllib.parse.quote(title + '.html')
        
        response = Response(html_content, mimetype='text/html; charset=utf-8')
        response.headers['Content-Disposition'] = f"attachment; filename*=UTF-8''{encoded_filename}"
        return response
    
    return "Неподдерживаемый формат", 400


@coll_bp.route('/my/collections/<int:coll_id>/print')
@login_required
def print_collection_page(coll_id):
    """Открывает подборку в отдельной странице с автопечатью в PDF."""
    coll = get_collection(coll_id)
    if not coll or coll['user_id'] != current_user.id:
        return "Нет доступа", 403
    return render_template('print_collection.html', coll=coll)


@coll_bp.route('/my/assign-modal-data')
@login_required
def assign_modal_data():
    """Возвращает список учеников и групп для модального окна отправки."""
    students = get_students_by_teacher(current_user.id)
    groups = get_groups_by_teacher(current_user.id)
    return {
        'students': [
            {'id': s['id'], 'name': s['name'], 'grade': s.get('grade')}
            for s in students
        ],
        'groups': [
            {'id': g['id'], 'name': g['name'], 'student_count': g['student_count']}
            for g in groups
        ]
    }


@coll_bp.route('/assign-collection', methods=['POST'])
@login_required
def assign_collection_route():
    """Назначает подборку ученикам и/или группам."""
    collection_id = request.form.get('collection_id')
    title = request.form.get('title')
    student_ids = request.form.getlist('student_ids')
    group_ids = request.form.getlist('group_ids')

    if not collection_id:
        return {'success': False, 'message': 'Не указана подборка'}, 400

    # Проверяем, что подборка принадлежит учителю
    coll = get_collection(collection_id)
    if not coll or coll['user_id'] != current_user.id:
        return {'success': False, 'message': 'Нет доступа к подборке'}, 403

    assigned_count = 0

    # Индивидуальным ученикам
    if student_ids:
        assign_collection_to_students(current_user.id, collection_id, student_ids, title)
        assigned_count += len(student_ids)

    # Группам
    if group_ids:
        for gid in group_ids:
            assign_to_group(collection_id, current_user.id, gid, title)
            assigned_count += 1

    if assigned_count == 0:
        return {'success': False, 'message': 'Не выбрано получателей'}, 400

    return {'success': True, 'count': assigned_count}
