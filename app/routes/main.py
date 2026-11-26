import json
from flask import Blueprint, render_template, redirect, url_for, request, session
from flask_login import login_required, current_user
from app.models.students import get_students_by_teacher, get_all_student_notes
from app.models.groups import get_group, get_all_group_notes, get_groups_by_teacher
from app.models.catalog import get_generation_prompts, get_prompt_by_id
from app.models.knowledge import search_knowledge_advanced
from app.ai import ask_ai_chat
from app.db import get_db

from app.models.collections import get_user_collections
from app.models.variants import get_user_variants, get_user_templates
from app.models.quiz import get_user_quiz_variants
from app.models.students import get_students_by_teacher
from app.models.groups import get_groups_by_teacher

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
@login_required
def dashboard():
    """Новая главная страница — дашборд"""

    # Последние материалы (ИИ-генерации)
    collections = get_user_collections(current_user.id)
    recent_collections = collections[:5] if collections else []

    # Последние подборки (варианты)
    variants = get_user_variants(current_user.id)
    recent_variants = variants[:5] if variants else []

    # Последние тесты
    quizzes = get_user_quiz_variants(current_user.id)
    recent_quizzes = quizzes[:5] if quizzes else []

    # Ученики и группы
    students = get_students_by_teacher(current_user.id)
    groups = get_groups_by_teacher(current_user.id)

    # Тренировки
    from app.models.trainings import (
        get_published_trainings_for_user,
        get_user_responses,
        get_user_subscriptions,
        get_responses_for_admin
    )
    training_count = 0
    check_count = 0
    subscription_count = 0
    pending_checks_count = 0

    if current_user.current_mode == 'student':
        trainings = get_published_trainings_for_user(current_user.id)
        training_count = len(trainings)
        
        responses = get_user_responses(current_user.id)
        check_count = sum(1 for r in responses if r['status'] in ['submitted', 'admin_requested'])
        
        subscription_count = len(get_user_subscriptions(current_user.id))
        
    if current_user.role == 'admin':
        pending_responses = get_responses_for_admin('admin_requested')
        pending_checks_count = len(pending_responses)

    return render_template('dashboard.html',
                          recent_collections=recent_collections,
                          recent_variants=recent_variants,
                          recent_quizzes=recent_quizzes,
                          student_count=len(students),
                          group_count=len(groups),
                          training_count=training_count,
                          check_count=check_count,
                          subscription_count=subscription_count,
                          pending_checks_count=pending_checks_count)

@main_bp.route('/generate')
@login_required
def generate():
    return redirect('/chat')

@main_bp.route('/switch_mode/<mode>')
@login_required
def switch_mode(mode):
    if mode not in ['teacher', 'student']:
        return "Неверный режим", 400
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET current_mode = %s WHERE id = %s", (mode, current_user.id))
    conn.commit()
    conn.close()
    referrer = request.referrer
    if referrer:
        return redirect(referrer)
    return redirect('/')

@main_bp.route('/generate-from-query')
@login_required
def generate_from_query():
    query = request.args.get('query', '')
    return redirect(url_for('main.generate', request_text=query))

@main_bp.route('/save_current_query', methods=['POST'])
@login_required
def save_current_query():
    from app.models.catalog import add_user_prompt
    content = request.form.get('content')
    if not content:
        return {"success": False, "message": "Пустой запрос"}, 400
    add_user_prompt(current_user.id, content, "")
    return {"success": True}

@main_bp.route('/api/students')
@login_required
def api_students():
    students = get_students_by_teacher(current_user.id)
    result = []
    for s in students:
        result.append({'id': s['id'], 'name': s['name'], 'grade': s['grade']})
    return {'students': result}

@main_bp.route('/my/assign-modal-data')
@login_required
def assign_modal_data():
    groups = get_groups_by_teacher(current_user.id)
    students_result = []
    for s in get_students_by_teacher(current_user.id):
        students_result.append({'id': s['id'], 'name': s['name'], 'grade': s['grade']})
    groups_result = []
    for g in groups:
        groups_result.append({'id': g['id'], 'name': g['name'], 'student_count': g['student_count']})
    return {'students': students_result, 'groups': groups_result}

@main_bp.route('/assign-collection', methods=['POST'])
@login_required
def assign_collection():
    from app.models.collections import assign_collection_to_students
    from app.models.groups import assign_to_group

    collection_id = request.form.get('collection_id')
    title = request.form.get('title')
    student_ids = request.form.getlist('student_ids')
    group_ids = request.form.getlist('group_ids')

    if not collection_id:
        return {'success': False, 'message': 'Не указана подборка'}
    if not student_ids and not group_ids:
        return {'success': False, 'message': 'Не выбраны получатели'}

    conn = get_db()
    cursor = conn.cursor()

    for sid in student_ids:
        try:
            student_id = int(sid)
            cursor.execute('''INSERT INTO assigned_materials (collection_id, teacher_user_id, student_profile_id, title, status) VALUES (%s, %s, %s, %s, 'assigned')''', (collection_id, current_user.id, student_id, title))
        except Exception:
            conn.rollback()
            continue

    for gid in group_ids:
        try:
            group_id = int(gid)
            cursor.execute('''INSERT INTO assigned_group_materials (collection_id, teacher_user_id, group_id, title, status) VALUES (%s, %s, %s, %s, 'assigned')''', (collection_id, current_user.id, group_id, title))
        except Exception:
            conn.rollback()
            continue

    conn.commit()
    conn.close()
    return {'success': True}

@main_bp.route('/assign-variant', methods=['POST'])
@login_required
def assign_variant():
    import json as _json
    from app.models.assignments import assign_variant_to_student, assign_variant_to_group, save_field_visibility
    from app.models.variants import get_variant

    variant_id = request.form.get('variant_id')
    title = request.form.get('title')
    student_ids = request.form.getlist('student_ids')
    group_ids = request.form.getlist('group_ids')
    visibility_json = request.form.get('visibility', '[]')

    if not variant_id:
        return {'success': False, 'message': 'Не указана подборка'}, 400
    if not student_ids and not group_ids:
        return {'success': False, 'message': 'Не выбраны получатели'}, 400

    # Парсим настройки видимости
    try:
        visibility_settings = _json.loads(visibility_json)
    except:
        visibility_settings = []

    # Получаем данные варианта для определения количества задач
    variant = get_variant(int(variant_id))
    task_count = len(variant['tasks']) if variant else 0

    for sid in student_ids:
        try:
            assignment_id = assign_variant_to_student(variant_id, current_user.id, int(sid), title)
            # Сохраняем видимость для индивидуального назначения
            if visibility_settings and assignment_id:
                save_field_visibility('assigned_variant', assignment_id, visibility_settings)
        except Exception as e:
            print(f"Error assigning variant to student {sid}: {e}")

    for gid in group_ids:
        try:
            assignment_id = assign_variant_to_group(variant_id, current_user.id, int(gid), title)
            # Сохраняем видимость для группового назначения
            if visibility_settings and assignment_id:
                save_field_visibility('assigned_group_variant', assignment_id, visibility_settings)
        except Exception as e:
            print(f"Error assigning variant to group {gid}: {e}")

    return {'success': True}

@main_bp.route('/assign-quiz', methods=['POST'])
@login_required
def assign_quiz():
    import json as _json
    from app.models.assignments import assign_quiz_to_student, assign_quiz_to_group, save_field_visibility
    from app.models.quiz import get_quiz_variant

    quiz_variant_id = request.form.get('quiz_variant_id')
    title = request.form.get('title')
    student_ids = request.form.getlist('student_ids')
    group_ids = request.form.getlist('group_ids')
    visibility_json = request.form.get('visibility', '[]')

    if not quiz_variant_id:
        return {'success': False, 'message': 'Не указан тест'}, 400
    if not student_ids and not group_ids:
        return {'success': False, 'message': 'Не выбраны получатели'}, 400

    # Парсим настройки видимости
    try:
        visibility_settings = _json.loads(visibility_json)
    except:
        visibility_settings = []

    # Получаем данные теста для определения количества вопросов
    variant = get_quiz_variant(int(quiz_variant_id))
    question_count = len(variant['questions']) if variant else 0

    for sid in student_ids:
        try:
            assignment_id = assign_quiz_to_student(quiz_variant_id, current_user.id, int(sid), title)
            if visibility_settings and assignment_id:
                save_field_visibility('assigned_quiz', assignment_id, visibility_settings)
        except Exception as e:
            print(f"Error assigning quiz to student {sid}: {e}")

    for gid in group_ids:
        try:
            assignment_id = assign_quiz_to_group(quiz_variant_id, current_user.id, int(gid), title)
            if visibility_settings and assignment_id:
                save_field_visibility('assigned_group_quiz', assignment_id, visibility_settings)
        except Exception as e:
            print(f"Error assigning quiz to group {gid}: {e}")

    return {'success': True}
