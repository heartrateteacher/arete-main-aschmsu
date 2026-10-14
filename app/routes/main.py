import json
from flask import Blueprint, render_template, redirect, url_for, request, session
from flask_login import login_required, current_user
from app.models.students import get_students_by_teacher, get_all_student_notes
from app.models.groups import get_group, get_all_group_notes, get_groups_by_teacher
from app.models.catalog import get_generation_prompts, get_prompt_by_id
from app.models.knowledge import search_knowledge_advanced
#from app.models.users import get_student_profile_by_user, create_student_profile_from_user
from app.ai import ask_ai_chat
from app.db import get_db

from app.models.collections import get_user_collections
from app.models.variants import get_user_variants, get_user_templates
from app.models.quiz import get_user_quiz_variants
from app.models.students import get_students_by_teacher
from app.models.groups import get_groups_by_teacher

#from app.models.collections import get_user_collections
#from app.models.variants import get_user_variants
#from app.models.quiz import get_user_quiz_variants

main_bp = Blueprint('main', __name__)



@main_bp.route('/')
@login_required
def dashboard():
    """Новая главная страница — дашборд"""
#    from app.models.collections import get_user_collections
#    from app.models.variants import get_user_variants, get_user_templates
#    from app.models.quiz import get_user_quiz_variants
#    from app.models.students import get_students_by_teacher
#    from app.models.groups import get_groups_by_teacher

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

    return render_template('dashboard.html',
                          recent_collections=recent_collections,
                          recent_variants=recent_variants,
                          recent_quizzes=recent_quizzes,
                          student_count=len(students),
                          group_count=len(groups))

# Старая главная страница теперь доступна по /generate
"""
@main_bp.route('/generate', methods=['GET', 'POST'])
@login_required
def generate():
    ai_response = None
    user_text = request.form.get('user_request', '') if request.method == 'POST' else request.args.get('request_text', '')

    prompts_list = get_generation_prompts()

    default_id = "1"
    for p in prompts_list:
        if p['key'] == 'general':
            default_id = str(p['id'])
            break

    selected_id = default_id
    selected_student_id = None
    student_context_text = ""
    selected_student_name = ""

    students = get_students_by_teacher(current_user.id)

    if request.method == 'POST':
        user_text = request.form.get('user_request', '')
        selected_id = request.form.get('prompt_profile', default_id)
        selected_student_id = request.form.get('student_id')

        p_data = get_prompt_by_id(selected_id)
        system_prompt = "Ты опытный педагог. Отвечай на русском. Формулы в LaTeX ($...$)."
        search_config = {}

        if p_data:
            system_prompt = p_data['text'] if p_data['text'] else system_prompt
            raw_config = p_data['search_config'] if 'search_config' in p_data.keys() and p_data['search_config'] else None
            if raw_config:
                try:
                    search_config = json.loads(raw_config)
                except json.JSONDecodeError:
                    search_config = {}

        if not search_config:
            search_config = {'mode': 'vector', 'limit': 3, 'threshold': 0.5}

        found_knowledge = []
        if user_text.strip():
            found_knowledge = search_knowledge_advanced(user_text, search_config)

        if found_knowledge:
            context_str = "\n\n### Важная информация из Базы Знаний:\n"
            for article in found_knowledge:
                context_str += f"--- Статья: {article['title']} ---\n{article['content']}\n\n"
            system_prompt = system_prompt + context_str

        selected_student_id = request.form.get('student_id', '')
        selected_student_name = None
        selected_group_id = None
        selected_group_name = None

        if selected_student_id:
            if selected_student_id.startswith('group_'):
                try:
                    selected_group_id = int(selected_student_id.replace('group_', ''))
                    group = get_group(selected_group_id, current_user.id)
                    if group:
                        selected_group_name = group['name']
                except (ValueError, TypeError):
                    selected_group_id = None
            else:
                try:
                    sid = int(selected_student_id)
                    from app.models.students import get_student
                    student = get_student(sid, current_user.id)
                    if student:
                        selected_student_name = student['name']
                        notes = get_all_student_notes(sid, current_user.id)
                        if notes:
                            student_context_text = "\n\n### Информация об ученике:\n"
                            for note in notes:
                                student_context_text += f"- {note['content']}\n"
                            system_prompt = system_prompt + student_context_text
                except (ValueError, TypeError):
                    selected_student_id = None

        if selected_group_id:
            notes = get_all_group_notes(selected_group_id)
            if notes:
                group_context_text = "\n\n### Информация о группе:\n"
                for note in notes:
                    group_context_text += f"- {note['content']}\n"
                system_prompt = system_prompt + group_context_text

        ai_response = ask_ai_chat(f"Составь задачи: {user_text}", system_prompt)

    return render_template('index.html',
                          ai_response=ai_response,
                          user_text=user_text,
                          prompts=prompts_list,
                          selected_id=selected_id,
                          students=students,
                          selected_student_id=selected_student_id,
                          selected_student_name=selected_student_name)


@main_bp.route('/', methods=['GET', 'POST'])
@login_required
def home():
    ai_response = None
    user_text = request.form.get('user_request', '') if request.method == 'POST' else request.args.get('request_text', '')

    prompts_list = get_generation_prompts()

    default_id = "1"
    for p in prompts_list:
        if p['key'] == 'general':
            default_id = str(p['id'])
            break

    selected_id = default_id
    selected_student_id = None
    student_context_text = ""
    selected_student_name = ""

    students = get_students_by_teacher(current_user.id)

    if request.method == 'POST':
        user_text = request.form.get('user_request', '')
        selected_id = request.form.get('prompt_profile', default_id)
        selected_student_id = request.form.get('student_id')

        p_data = get_prompt_by_id(selected_id)
        system_prompt = "Ты опытный педагог. Отвечай на русском. Формулы в LaTeX ($...$)."
        search_config = {}

        if p_data:
            system_prompt = p_data['text'] if p_data['text'] else system_prompt
            raw_config = p_data['search_config'] if 'search_config' in p_data.keys() and p_data['search_config'] else None
            if raw_config:
                try:
                    search_config = json.loads(raw_config)
                except json.JSONDecodeError:
                    search_config = {}

        if not search_config:
            search_config = {'mode': 'vector', 'limit': 3, 'threshold': 0.5}

        found_knowledge = []
        if user_text.strip():
            found_knowledge = search_knowledge_advanced(user_text, search_config)

        if found_knowledge:
            context_str = "\n\n### Важная информация из Базы Знаний:\n"
            for article in found_knowledge:
                context_str += f"--- Статья: {article['title']} ---\n{article['content']}\n\n"
            system_prompt = system_prompt + context_str

        selected_student_id = request.form.get('student_id', '')
        selected_student_name = None
        selected_group_id = None
        selected_group_name = None

        if selected_student_id:
            if selected_student_id.startswith('group_'):
                try:
                    selected_group_id = int(selected_student_id.replace('group_', ''))
                    group = get_group(selected_group_id, current_user.id)
                    if group:
                        selected_group_name = group['name']
                except (ValueError, TypeError):
                    selected_group_id = None
            else:
                try:
                    sid = int(selected_student_id)
                    from app.models.students import get_student
                    student = get_student(sid, current_user.id)
                    if student:
                        selected_student_name = student['name']
                        notes = get_all_student_notes(sid, current_user.id)
                        if notes:
                            student_context_text = "\n\n### Информация об ученике:\n"
                            for note in notes:
                                student_context_text += f"- {note['content']}\n"
                            system_prompt = system_prompt + student_context_text
                except (ValueError, TypeError):
                    selected_student_id = None

        if selected_group_id:
            notes = get_all_group_notes(selected_group_id)
            if notes:
                group_context_text = "\n\n### Информация о группе:\n"
                for note in notes:
                    group_context_text += f"- {note['content']}\n"
                system_prompt = system_prompt + group_context_text

        ai_response = ask_ai_chat(f"Составь задачи: {user_text}", system_prompt)

    return render_template('index.html',
                          ai_response=ai_response,
                          user_text=user_text,
                          prompts=prompts_list,
                          selected_id=selected_id,
                          students=students,
                          selected_student_id=selected_student_id,
                          selected_student_name=selected_student_name)
"""
@main_bp.route('/generate')
@login_required
def generate():
    return redirect('/chat/new')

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

"""
@main_bp.route('/assign-variant', methods=['POST'])
@login_required
def assign_variant():
    from app.models.variants import assign_variant_to_student, assign_variant_to_group
    variant_id = request.form.get('variant_id')
    title = request.form.get('title')
    student_ids = request.form.getlist('student_ids')
    group_ids = request.form.getlist('group_ids')

    if not variant_id:
        return {'success': False, 'message': 'Не указана подборка'}, 400
    if not student_ids and not group_ids:
        return {'success': False, 'message': 'Не выбраны получатели'}, 400

    for sid in student_ids:
        try:
            assign_variant_to_student(int(variant_id), current_user.id, int(sid), title)
        except Exception as e:
            print(f"[ERROR] assign_variant_to_student: {e}")

    for gid in group_ids:
        try:
            assign_variant_to_group(int(variant_id), current_user.id, int(gid), title)
        except Exception as e:
            print(f"[ERROR] assign_variant_to_group: {e}")

    return {'success': True}


@main_bp.route('/assign-quiz', methods=['POST'])
@login_required
def assign_quiz():
    from app.models.quiz import assign_quiz_to_student, assign_quiz_to_group
    quiz_variant_id = request.form.get('quiz_variant_id')
    title = request.form.get('title')
    student_ids = request.form.getlist('student_ids')
    group_ids = request.form.getlist('group_ids')

    if not quiz_variant_id:
        return {'success': False, 'message': 'Не указан тест'}, 400
    if not student_ids and not group_ids:
        return {'success': False, 'message': 'Не выбраны получатели'}, 400

    for sid in student_ids:
        try:
            assign_quiz_to_student(int(quiz_variant_id), current_user.id, int(sid), title)
        except Exception as e:
            print(f"[ERROR] assign_quiz_to_student: {e}")

    for gid in group_ids:
        try:
            assign_quiz_to_group(int(quiz_variant_id), current_user.id, int(gid), title)
        except Exception as e:
            print(f"[ERROR] assign_quiz_to_group: {e}")

    return {'success': True}
"""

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
