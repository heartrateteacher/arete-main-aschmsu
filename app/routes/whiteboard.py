import json
import time
from flask import Blueprint, render_template, redirect, request, jsonify
from flask import Response
from flask_login import login_required, current_user
from app.models.whiteboard import (
    create_whiteboard, get_whiteboard, update_whiteboard, delete_whiteboard,
    get_user_whiteboards, can_user_access,
    get_permissions, set_user_permission, remove_user_permission,
    set_group_permission, remove_group_permission,
    add_stroke, get_strokes, delete_stroke, clear_whiteboard
)
from app.models.students import get_students_by_teacher
from app.models.groups import get_groups_by_teacher

whiteboard_bp = Blueprint('whiteboard', __name__)


@whiteboard_bp.route('/whiteboards')
@login_required
def whiteboards_list():
    only_owned = request.args.get('filter') == 'mine'
    boards = get_user_whiteboards(current_user.id, only_owned=only_owned)
    return render_template('whiteboards_list.html', boards=boards, only_owned=only_owned)


@whiteboard_bp.route('/whiteboards/create', methods=['GET', 'POST'])
@login_required
def create_whiteboard_route():
    if request.method == 'POST':
        title = request.form.get('title', 'Новая доска').strip() or 'Новая доска'
        bg_color = request.form.get('bg_color', '#ffffff').strip() or '#ffffff'
        wb_id = create_whiteboard(current_user.id, title, bg_color)
        return redirect(f'/whiteboards/{wb_id}')
    return render_template('whiteboard_create.html')


@whiteboard_bp.route('/whiteboards/<int:wb_id>')
@login_required
def view_whiteboard(wb_id):
    access = can_user_access(wb_id, current_user.id)
    if not access:
        return "Доступ запрещён", 403
    wb = get_whiteboard(wb_id)
    if not wb:
        return "Доска не найдена", 404
    
    strokes = get_strokes(wb_id)
    # Сериализуем вручную, чтобы избежать ошибки datetime в tojson
    strokes_data = []
    for s in strokes:
        strokes_data.append({
            'id': s['id'],
            'stroke': s['stroke_data'] if isinstance(s['stroke_data'], dict) else json.loads(s['stroke_data'])
        })
    
    can_draw = access in ('owner', 'draw')
    is_owner = access == 'owner'
    return render_template('whiteboard.html', wb=wb, strokes=strokes_data,
                           can_draw=can_draw, is_owner=is_owner)


@whiteboard_bp.route('/whiteboards/<int:wb_id>/settings', methods=['GET', 'POST'])
@login_required
def whiteboard_settings(wb_id):
    access = can_user_access(wb_id, current_user.id)
    if access != 'owner':
        return "Только владелец может менять настройки", 403
    wb = get_whiteboard(wb_id)
    if not wb:
        return "Доска не найдена", 404
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        bg_color = request.form.get('bg_color', '').strip()
        if title:
            update_whiteboard(wb_id, title=title)
        if bg_color:
            update_whiteboard(wb_id, bg_color=bg_color)
        return redirect(f'/whiteboards/{wb_id}/settings')
    perms = get_permissions(wb_id)
    students = get_students_by_teacher(current_user.id)
    groups = get_groups_by_teacher(current_user.id)
    # Получаем user_id для каждого ученика
    from app.db import get_db
    conn = get_db()
    cursor = conn.cursor()
    student_user_ids = {}
    for s in students:
        cursor.execute('SELECT user_id FROM student_profiles WHERE id = %s', (s['id'],))
        row = cursor.fetchone()
        student_user_ids[s['id']] = row['user_id'] if row else None
    conn.close()
    return render_template('whiteboard_settings.html', wb=wb, perms=perms,
                           students=students, groups=groups, student_user_ids=student_user_ids)


@whiteboard_bp.route('/whiteboards/<int:wb_id>/delete', methods=['POST'])
@login_required
def delete_whiteboard_route(wb_id):
    access = can_user_access(wb_id, current_user.id)
    if access != 'owner':
        return "Доступ запрещён", 403
    delete_whiteboard(wb_id, current_user.id)
    return redirect('/whiteboards')


# === API: ШТРИХИ ===

@whiteboard_bp.route('/api/whiteboards/<int:wb_id>/strokes', methods=['POST'])
@login_required
def api_add_stroke(wb_id):
    access = can_user_access(wb_id, current_user.id)
    if access not in ('owner', 'draw'):
        return jsonify({'error': 'Нет прав на рисование'}), 403
    data = request.get_json()
    if not data or 'stroke' not in data:
        return jsonify({'error': 'Нет данных штриха'}), 400
    stroke_id = add_stroke(wb_id, current_user.id, data['stroke'])
    return jsonify({'id': stroke_id})


@whiteboard_bp.route('/api/whiteboards/<int:wb_id>/strokes')
@login_required
def api_get_strokes(wb_id):
    access = can_user_access(wb_id, current_user.id)
    if not access:
        return jsonify({'error': 'Доступ запрещён'}), 403
    # Возвращаем все активные штрихи (для синхронизации удалений)
    strokes = get_strokes(wb_id)
    result = []
    for s in strokes:
        result.append({
            'id': s['id'],
            'stroke': s['stroke_data'] if isinstance(s['stroke_data'], dict) else json.loads(s['stroke_data'])
        })
    return jsonify({'strokes': result})


@whiteboard_bp.route('/api/whiteboards/<int:wb_id>/strokes/<int:stroke_id>', methods=['DELETE'])
@login_required
def api_delete_stroke(wb_id, stroke_id):
    access = can_user_access(wb_id, current_user.id)
    if access not in ('owner', 'draw'):
        return jsonify({'error': 'Доступ запрещён'}), 403
    delete_stroke(wb_id, stroke_id)
    return jsonify({'ok': True})


@whiteboard_bp.route('/api/whiteboards/<int:wb_id>/clear', methods=['POST'])
@login_required
def api_clear_whiteboard(wb_id):
    access = can_user_access(wb_id, current_user.id)
    if access not in ('owner', 'draw'):
        return jsonify({'error': 'Доступ запрещён'}), 403
    clear_whiteboard(wb_id)
    return jsonify({'ok': True})


# === API: ПРАВА ===

@whiteboard_bp.route('/api/whiteboards/<int:wb_id>/permissions/user', methods=['POST'])
@login_required
def api_set_user_perm(wb_id):
    access = can_user_access(wb_id, current_user.id)
    if access != 'owner':
        return jsonify({'error': 'Только владелец'}), 403
    data = request.get_json()
    if not data or 'user_id' not in data:
        return jsonify({'error': 'Нет user_id'}), 400
    can_draw = bool(data.get('can_draw', False))
    set_user_permission(wb_id, data['user_id'], can_draw)
    return jsonify({'ok': True})


@whiteboard_bp.route('/api/whiteboards/<int:wb_id>/permissions/user/<int:user_id>', methods=['DELETE'])
@login_required
def api_remove_user_perm(wb_id, user_id):
    access = can_user_access(wb_id, current_user.id)
    if access != 'owner':
        return jsonify({'error': 'Только владелец'}), 403
    remove_user_permission(wb_id, user_id)
    return jsonify({'ok': True})


@whiteboard_bp.route('/api/whiteboards/<int:wb_id>/permissions/group', methods=['POST'])
@login_required
def api_set_group_perm(wb_id):
    access = can_user_access(wb_id, current_user.id)
    if access != 'owner':
        return jsonify({'error': 'Только владелец'}), 403
    data = request.get_json()
    if not data or 'group_id' not in data:
        return jsonify({'error': 'Нет group_id'}), 400
    can_draw = bool(data.get('can_draw', False))
    set_group_permission(wb_id, data['group_id'], can_draw)
    return jsonify({'ok': True})


@whiteboard_bp.route('/api/whiteboards/<int:wb_id>/permissions/group/<int:group_id>', methods=['DELETE'])
@login_required
def api_remove_group_perm(wb_id, group_id):
    access = can_user_access(wb_id, current_user.id)
    if access != 'owner':
        return jsonify({'error': 'Только владелец'}), 403
    remove_group_permission(wb_id, group_id)
    return jsonify({'ok': True})


@whiteboard_bp.route('/api/whiteboards/<int:wb_id>/stream')
@login_required
def api_stream_strokes(wb_id):
    access = can_user_access(wb_id, current_user.id)
    if not access:
        return "Доступ запрещён", 403
    
    def generate():
        conn = get_db()
        cursor = conn.cursor()
        
        # Получаем последний ID штриха
        cursor.execute('SELECT MAX(id) as max_id FROM whiteboard_strokes WHERE whiteboard_id = %s AND deleted = false', (wb_id,))
        last_id = cursor.fetchone()['max_id'] or 0
        
        while True:
            cursor.execute('''
                SELECT id, user_id, stroke_data
                FROM whiteboard_strokes
                WHERE whiteboard_id = %s AND id > %s AND deleted = false
                ORDER BY id ASC
            ''', (wb_id, last_id))
            rows = cursor.fetchall()
            
            if rows:
                for row in rows:
                    stroke_data = row['stroke_data'] if isinstance(row['stroke_data'], dict) else json.loads(row['stroke_data'])
                    yield 'data: ' + json.dumps({
                        'type': 'stroke',
                        'id': row['id'],
                        'stroke': stroke_data
                    }) + '\n\n'
                    last_id = row['id']
            
            conn.commit()
            time.sleep(0.1)
    
    return Response(generate(), mimetype='text/event-stream')
