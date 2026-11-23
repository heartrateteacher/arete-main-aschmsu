from flask import Blueprint, render_template, redirect, request, jsonify
from flask_login import login_required, current_user
from app.models.students import (get_student_profile_by_user, get_teachers_by_student,
                                 add_teacher_note, get_teacher_notes, update_teacher_note, delete_teacher_note,
                                 get_teacher_card_for_student, remove_teacher_student)
from app.models.groups import get_groups_by_student, get_group_for_student, get_student_group_notes, add_student_group_note, delete_student_group_note, get_group_assignments
from app.models.collections import get_assigned_to_student_by_teacher, mark_assigned_viewed
from app.models.assignments import get_field_visibility
from app.db import get_db

student_bp = Blueprint('student', __name__)

def get_or_create_profile_id():
    """Безопасно получает profile_id. Если профиля нет — возвращает None."""
    profile = get_student_profile_by_user(current_user.id)
    return profile['id'] if profile else None

@student_bp.route('/my/teachers')
@login_required
def my_teachers():
    from app.models.users import get_pending_requests_to_user
    profile_id = get_or_create_profile_id()
    teachers = get_teachers_by_student(profile_id) if profile_id else []
    all_requests = get_pending_requests_to_user(current_user.id)
    # Оставляем только заявки от учителей к ученику
    requests = [r for r in all_requests if r['request_type'] == 'teacher_to_student']
    return render_template('my_teachers.html', teachers=teachers, requests=requests)

@student_bp.route('/my/teachers/<int:teacher_id>/remove-connection', methods=['POST'])
@login_required
def remove_teacher_connection(teacher_id):
    """Удаление связи с учителем."""
    profile = get_student_profile_by_user(current_user.id)
    if profile:
        remove_teacher_student(teacher_id, profile['id'])
    return redirect('/my/teachers')

@student_bp.route('/my/teachers/<int:teacher_id>')
@login_required
def view_teacher_card(teacher_id):
    from app.models.assignments import get_assigned_variants_by_student, get_assigned_quizzes_by_student
    profile_id = get_or_create_profile_id()
    if not profile_id:
        return redirect('/my/teachers')
        
    teacher = get_teacher_card_for_student(teacher_id, profile_id)
    if not teacher: return "Учитель не найден", 404
    
    teachers = get_teachers_by_student(profile_id)
    is_linked = any(t['id'] == teacher_id for t in teachers)
    if not is_linked: return "Нет доступа к этому учителю", 403
    
    notes = get_teacher_notes(teacher_id, profile_id)
    assignments = get_assigned_to_student_by_teacher(profile_id, teacher_id)
    variant_assignments = get_assigned_variants_by_student(profile_id, teacher_id)
    quiz_assignments = get_assigned_quizzes_by_student(profile_id, teacher_id)
    
    return render_template('teacher_card.html', teacher=teacher, notes=notes, assignments=assignments,
                           variant_assignments=variant_assignments,
                           quiz_assignments=quiz_assignments)

@student_bp.route('/my/teachers/<int:teacher_id>/notes/add', methods=['POST'])
@login_required
def add_teacher_note_route(teacher_id):
    profile_id = get_or_create_profile_id()
    if profile_id:
        content = request.form.get('content')
        if content and content.strip(): add_teacher_note(teacher_id, profile_id, content.strip())
    return redirect(f'/my/teachers/{teacher_id}')

@student_bp.route('/my/teachers/<int:teacher_id>/notes/<int:note_id>/delete', methods=['POST'])
@login_required
def delete_teacher_note_route(teacher_id, note_id):
    profile_id = get_or_create_profile_id()
    if profile_id: delete_teacher_note(note_id, profile_id)
    return redirect(f'/my/teachers/{teacher_id}')

@student_bp.route('/my/teachers/<int:teacher_id>/notes/<int:note_id>/edit', methods=['POST'])
@login_required
def edit_teacher_note_route(teacher_id, note_id):
    profile_id = get_or_create_profile_id()
    if profile_id:
        content = request.form.get('content')
        if content and content.strip(): update_teacher_note(note_id, profile_id, content.strip())
    return redirect(f'/my/teachers/{teacher_id}')

@student_bp.route('/api/teacher-note/<int:note_id>')
@login_required
def api_get_teacher_note(note_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, content, created_at FROM teacher_notes WHERE id = %s', (note_id,))
    row = cursor.fetchone()
    conn.close()
    if not row: return {"error": "Not found"}, 404
    return {"id": row['id'], "content": row['content'], "created_at": row['created_at']}

@student_bp.route('/my/teachers/<int:teacher_id>/assignments/<int:assignment_id>')
@login_required
def view_teacher_assignment(teacher_id, assignment_id):
    profile_id = get_or_create_profile_id()
    if not profile_id: return "Профиль не найден", 404
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.*, sc.content, sc.query_text FROM assigned_materials am JOIN saved_collections sc ON am.collection_id = sc.id WHERE am.id = %s AND am.student_profile_id = %s AND am.teacher_user_id = %s''', (assignment_id, profile_id, teacher_id))
    assignment = cursor.fetchone()
    conn.close()
    if not assignment: return "Подборка не найдена", 404
    mark_assigned_viewed(assignment_id, profile_id)
    return render_template('view_teacher_assignment.html', assignment=assignment, teacher_id=teacher_id)

# === ИНДИВИДУАЛЬНЫЕ НАЗНАЧЕНИЯ ===

@student_bp.route('/my/student/assigned')
@login_required
def student_assigned():
    from app.models.assignments import get_all_assigned_to_student
    profile_id = get_or_create_profile_id()
    if not profile_id:
        return render_template('student_assigned.html', material_assignments=[], variant_assignments=[], quiz_assignments=[], active_tab='materials')

    materials, variants, quizzes = get_all_assigned_to_student(profile_id)
    active_tab = request.args.get('tab', 'materials')
    return render_template('student_assigned.html',
                           material_assignments=materials,
                           variant_assignments=variants,
                           quiz_assignments=quizzes,
                           active_tab=active_tab)

@student_bp.route('/my/student/assigned/variant/<int:assignment_id>')
@login_required
def student_view_assigned_variant(assignment_id):
    from app.models.assignments import get_assigned_variant, mark_variant_viewed
    from app.models.variants import get_variant

    profile_id = get_or_create_profile_id()
    if not profile_id: return "Профиль не найден", 404

    assignment = get_assigned_variant(assignment_id)
    if not assignment or assignment['student_profile_id'] != profile_id:
        return "Подборка не найдена", 404

    mark_variant_viewed(assignment_id, profile_id)
    variant = get_variant(assignment['variant_id'])
    if not variant: return "Подборка не найдена", 404

    visibility = get_field_visibility('assigned_variant', assignment_id)
    return render_template('student_view_variant.html', assignment=assignment, variant=variant, visibility=visibility)

@student_bp.route('/my/student/assigned/quiz/<int:assignment_id>')
@login_required
def student_view_assigned_quiz(assignment_id):
    from app.models.assignments import get_assigned_quiz, mark_quiz_viewed
    from app.models.quiz import get_quiz_variant

    profile_id = get_or_create_profile_id()
    if not profile_id: return "Профиль не найден", 404

    assignment = get_assigned_quiz(assignment_id)
    if not assignment or assignment['student_profile_id'] != profile_id:
        return "Тест не найден", 404

    mark_quiz_viewed(assignment_id, profile_id)
    variant = get_quiz_variant(assignment['quiz_variant_id'])
    if not variant: return "Тест не найден", 404

    visibility = get_field_visibility('assigned_quiz', assignment_id)
    return render_template('student_take_quiz.html', assignment=assignment, variant=variant, result=None, answers={}, question_results={}, visibility=visibility)

@student_bp.route('/my/student/assigned/quiz/<int:assignment_id>/submit', methods=['POST'])
@login_required
def student_submit_assigned_quiz(assignment_id):
    from app.models.assignments import get_assigned_quiz, save_quiz_result_detailed, get_quiz_result, get_field_visibility
    from app.models.quiz import get_quiz_variant

    profile_id = get_or_create_profile_id()
    if not profile_id: return "Профиль не найден", 404

    assignment = get_assigned_quiz(assignment_id)
    if not assignment or assignment['student_profile_id'] != profile_id:
        return "Тест не найден", 404

    variant = get_quiz_variant(assignment['quiz_variant_id'])
    if not variant: return "Тест не найден", 404

    visibility = get_field_visibility('assigned_quiz', assignment_id)
    answers, score, question_results = {}, 0, {}

    for q in variant['questions']:
        qid = str(q['question_id'])
        is_correct = False
        if q['type'] == 'multiple_choice':
            if q.get('allow_multiple'):
                selected = request.form.getlist('question_' + qid)
                selected_indices = [int(s) for s in selected]
                answers[qid] = selected_indices
                if sorted(selected_indices) == sorted(q.get('correct_indices', [])): is_correct = True
            else:
                answer = request.form.get('question_' + qid)
                if answer is not None and answer != '':
                    selected = int(answer)
                    answers[qid] = selected
                    if selected in q.get('correct_indices', []): is_correct = True
                else: answers[qid] = None
        elif q['type'] == 'string_check':
            answer = request.form.get('question_' + qid, '').strip()
            answers[qid] = answer
            if answer:
                correct_answer = q.get('correct_answer', '')
                if q.get('case_sensitive', 0):
                    if answer == correct_answer: is_correct = True
                else:
                    if answer.lower() == correct_answer.lower(): is_correct = True
                if not is_correct and q.get('acceptable_answers'):
                    for acc in q['acceptable_answers']:
                        if q.get('case_sensitive', 0):
                            if answer == acc.strip(): is_correct = True; break
                        else:
                            if answer.lower() == acc.strip().lower(): is_correct = True; break
        if is_correct: score += 1
        question_results[qid] = is_correct

    result_id = save_quiz_result_detailed(
        variant_id=assignment['quiz_variant_id'], user_id=current_user.id, student_profile_id=profile_id,
        answers=answers, score=score, total=len(variant['questions']),
        assigned_quiz_id=assignment_id, assignment_type='individual'
    )
    result = get_quiz_result(result_id)
    return render_template('student_take_quiz.html', assignment=assignment, variant=variant, result=result, answers=answers, question_results=question_results, visibility=visibility)

# === ГРУППОВЫЕ НАЗНАЧЕНИЯ ===

@student_bp.route('/my/student/groups')
@login_required
def student_groups():
    profile_id = get_or_create_profile_id()
    groups = get_groups_by_student(profile_id) if profile_id else []
    return render_template('student_groups.html', groups=groups)

@student_bp.route('/my/student/groups/<int:group_id>')
@login_required
def student_view_group(group_id):
    from app.models.assignments import get_all_assigned_to_group
    profile_id = get_or_create_profile_id()
    if not profile_id: return "Профиль не найден", 404
    
    group = get_group_for_student(group_id, profile_id)
    if not group: return "Нет доступа к этой группе", 403
    
    notes = get_student_group_notes(group_id, profile_id)
    assignments = get_group_assignments(group_id)
    group_materials, group_variants, group_quizzes = get_all_assigned_to_group(group_id)
    
    return render_template('student_group_card.html', group=group, notes=notes, assignments=assignments,
                           material_assignments=group_materials, variant_assignments=group_variants, quiz_assignments=group_quizzes)

@student_bp.route('/my/student/groups/<int:group_id>/notes/add', methods=['POST'])
@login_required
def student_add_group_note(group_id):
    profile_id = get_or_create_profile_id()
    if profile_id:
        content = request.form.get('content')
        if content and content.strip(): add_student_group_note(group_id, profile_id, content.strip())
    return redirect(f'/my/student/groups/{group_id}')

@student_bp.route('/my/student/groups/<int:group_id>/notes/<int:note_id>/delete', methods=['POST'])
@login_required
def student_delete_group_note(group_id, note_id):
    profile_id = get_or_create_profile_id()
    if profile_id: delete_student_group_note(note_id, profile_id)
    return redirect(f'/my/student/groups/{group_id}')

@student_bp.route('/my/student/groups/<int:group_id>/assignments/<int:assignment_id>')
@login_required
def student_view_group_assignment(group_id, assignment_id):
    profile_id = get_or_create_profile_id()
    if not profile_id: return "Профиль не найден", 404
    
    group = get_group_for_student(group_id, profile_id)
    if not group: return "Нет доступа", 403
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT agm.*, sc.content FROM assigned_group_materials agm JOIN saved_collections sc ON agm.collection_id = sc.id WHERE agm.id = %s AND agm.group_id = %s''', (assignment_id, group_id))
    assignment = cursor.fetchone()
    conn.close()
    if not assignment: return "Подборка не найдена", 404
    return render_template('student_group_assignment.html', assignment=assignment, group=group)

@student_bp.route('/my/student/groups/<int:group_id>/assigned/variant/<int:assignment_id>')
@login_required
def student_view_group_assigned_variant(group_id, assignment_id):
    from app.models.assignments import get_assigned_group_variant, mark_group_variant_viewed
    from app.models.variants import get_variant

    profile_id = get_or_create_profile_id()
    if not profile_id: return "Профиль не найден", 404

    group = get_group_for_student(group_id, profile_id)
    if not group: return "Нет доступа к этой группе", 403

    assignment = get_assigned_group_variant(assignment_id)
    if not assignment or assignment['group_id'] != group_id: return "Подборка не найдена", 404

    mark_group_variant_viewed(assignment_id)
    variant = get_variant(assignment['variant_id'])
    if not variant: return "Подборка не найдена", 404

    visibility = get_field_visibility('assigned_group_variant', assignment_id)
    return render_template('student_view_variant.html', assignment=assignment, variant=variant, visibility=visibility, group_id=group_id)

@student_bp.route('/my/student/groups/<int:group_id>/assigned/quiz/<int:assignment_id>')
@login_required
def student_view_group_assigned_quiz(group_id, assignment_id):
    from app.models.assignments import get_assigned_group_quiz, mark_group_quiz_viewed
    from app.models.quiz import get_quiz_variant

    profile_id = get_or_create_profile_id()
    if not profile_id: return "Профиль не найден", 404

    group = get_group_for_student(group_id, profile_id)
    if not group: return "Нет доступа к этой группе", 403

    assignment = get_assigned_group_quiz(assignment_id)
    if not assignment or assignment['group_id'] != group_id: return "Тест не найден", 404

    mark_group_quiz_viewed(assignment_id)
    variant = get_quiz_variant(assignment['quiz_variant_id'])
    if not variant: return "Тест не найден", 404

    visibility = get_field_visibility('assigned_group_quiz', assignment_id)
    return render_template('student_take_quiz.html', assignment=assignment, variant=variant, result=None, answers={}, question_results={}, visibility=visibility, group_id=group_id)

@student_bp.route('/my/student/groups/<int:group_id>/assigned/quiz/<int:assignment_id>/submit', methods=['POST'])
@login_required
def student_submit_group_assigned_quiz(group_id, assignment_id):
    from app.models.assignments import get_assigned_group_quiz, save_quiz_result_detailed, get_quiz_result, get_field_visibility
    from app.models.quiz import get_quiz_variant

    profile_id = get_or_create_profile_id()
    if not profile_id: return "Профиль не найден", 404

    group = get_group_for_student(group_id, profile_id)
    if not group: return "Нет доступа", 403

    assignment = get_assigned_group_quiz(assignment_id)
    if not assignment or assignment['group_id'] != group_id: return "Тест не найден", 404

    variant = get_quiz_variant(assignment['quiz_variant_id'])
    if not variant: return "Тест не найден", 404

    visibility = get_field_visibility('assigned_group_quiz', assignment_id)
    answers, score, question_results = {}, 0, {}

    for q in variant['questions']:
        qid = str(q['question_id'])
        is_correct = False
        if q['type'] == 'multiple_choice':
            if q.get('allow_multiple'):
                selected = request.form.getlist('question_' + qid)
                selected_indices = [int(s) for s in selected]
                answers[qid] = selected_indices
                if sorted(selected_indices) == sorted(q.get('correct_indices', [])): is_correct = True
            else:
                answer = request.form.get('question_' + qid)
                if answer is not None and answer != '':
                    selected = int(answer)
                    answers[qid] = selected
                    if selected in q.get('correct_indices', []): is_correct = True
                else: answers[qid] = None
        elif q['type'] == 'string_check':
            answer = request.form.get('question_' + qid, '').strip()
            answers[qid] = answer
            if answer:
                correct_answer = q.get('correct_answer', '')
                if q.get('case_sensitive', 0):
                    if answer == correct_answer: is_correct = True
                else:
                    if answer.lower() == correct_answer.lower(): is_correct = True
                if not is_correct and q.get('acceptable_answers'):
                    for acc in q['acceptable_answers']:
                        if q.get('case_sensitive', 0):
                            if answer == acc.strip(): is_correct = True; break
                        else:
                            if answer.lower() == acc.strip().lower(): is_correct = True; break
        if is_correct: score += 1
        question_results[qid] = is_correct

    result_id = save_quiz_result_detailed(
        variant_id=assignment['quiz_variant_id'], user_id=current_user.id, student_profile_id=profile_id,
        answers=answers, score=score, total=len(variant['questions']),
        assigned_quiz_id=assignment_id, assignment_type='group'
    )
    result = get_quiz_result(result_id)
    return render_template('student_take_quiz.html', assignment=assignment, variant=variant, result=result, answers=answers, question_results=question_results, visibility=visibility, group_id=group_id)
