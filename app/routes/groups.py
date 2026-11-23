from flask import Blueprint, render_template, redirect, request
from flask_login import login_required, current_user
from app.models.groups import (create_group, get_groups_by_teacher, get_group, update_group, delete_group,
                               add_student_to_group, remove_student_from_group, get_group_students,
                               update_student_group_rate, create_group_lesson, get_group_lessons,
                               get_group_lesson, get_lesson_attendance, update_attendance,
                               add_group_note, get_group_notes, delete_group_note,
                               add_group_progress_note, get_group_progress_notes, delete_group_progress_note,
                               get_group_assignments)
from app.models.students import get_students_by_teacher
from app.db import get_db

from app.models.variants import get_assigned_group_variants
from app.models.quiz import get_assigned_group_quizzes, get_quiz_variant#, get_quiz_results_for_assigned, get_quiz_result_detail

groups_bp = Blueprint('groups', __name__)

@groups_bp.route('/my/groups')
@login_required
def my_groups():
    groups = get_groups_by_teacher(current_user.id)
    return render_template('my_groups.html', groups=groups)

@groups_bp.route('/my/groups/add', methods=['GET', 'POST'])
@login_required
def add_group():
    if request.method == 'POST':
        name = request.form.get('name')
        subject = request.form.get('subject')
        hourly_rate = request.form.get('hourly_rate')
        notes = request.form.get('notes')
        if hourly_rate: hourly_rate = int(hourly_rate)
        if name:
            group_id = create_group(current_user.id, name, subject, hourly_rate, notes)
            return redirect(f'/my/groups/{group_id}')
        return "Ошибка: название обязательно", 400
    return render_template('add_group.html')

@groups_bp.route('/my/groups/<int:group_id>')
@login_required
def view_group(group_id):
    from app.models.assignments import (get_assigned_variants_by_group, get_assigned_quizzes_by_group,
                                         get_assigned_materials_by_group)
    group = get_group(group_id, current_user.id)
    if not group:
        return "Группа не найдена", 404
    students = get_group_students(group_id, current_user.id)
    all_students = get_students_by_teacher(current_user.id)
    lessons = get_group_lessons(group_id)
    notes = get_group_notes(group_id)
    progress_notes = get_group_progress_notes(group_id)
    assignments = get_group_assignments(group_id)
    variant_assignments = get_assigned_variants_by_group(group_id)
    quiz_assignments = get_assigned_quizzes_by_group(group_id)
    material_assignments = get_assigned_materials_by_group(group_id)
    active_tab = request.args.get('tab', 'info')
    return render_template('group_card.html', group=group, students=students, all_students=all_students,
                           lessons=lessons, notes=notes, progress_notes=progress_notes,
                           assignments=assignments,
                           variant_assignments=variant_assignments,
                           quiz_assignments=quiz_assignments,
                           material_assignments=material_assignments,
                           active_tab=active_tab)

@groups_bp.route('/my/groups/<int:group_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_group(group_id):
    group = get_group(group_id, current_user.id)
    if not group: return "Группа не найдена", 404
    if request.method == 'POST':
        name = request.form.get('name')
        subject = request.form.get('subject')
        hourly_rate = request.form.get('hourly_rate')
        notes = request.form.get('notes')
        if hourly_rate: hourly_rate = int(hourly_rate)
        update_group(group_id, current_user.id, name=name, subject=subject, hourly_rate=hourly_rate, notes=notes)
        return redirect(f'/my/groups/{group_id}')
    return render_template('edit_group.html', group=group)

@groups_bp.route('/my/groups/<int:group_id>/delete', methods=['POST'])
@login_required
def delete_group_route(group_id):
    delete_group(group_id, current_user.id)
    return redirect('/my/groups')

@groups_bp.route('/my/groups/<int:group_id>/students/add', methods=['POST'])
@login_required
def add_student_to_group_route(group_id):
    from app.models.students import get_student_profile_by_user
    group = get_group(group_id, current_user.id)
    if not group: 
        return "Группа не найдена", 404
    
    # Получаем user_id из формы (хотя поле называется student_id)
    user_id = request.form.get('student_id')
    hourly_rate = request.form.get('hourly_rate')
    
    if not hourly_rate or not hourly_rate.strip(): 
        hourly_rate = group['hourly_rate']
    else: 
        hourly_rate = int(hourly_rate)
    
    if user_id:
        # Находим профиль ученика по user_id
        profile = get_student_profile_by_user(user_id)
        if profile:
            # Добавляем в группу по student_profile_id
            add_student_to_group(group_id, profile['id'], hourly_rate)
    
    return redirect(f'/my/groups/{group_id}?tab=students')

@groups_bp.route('/my/groups/<int:group_id>/students/<int:student_id>/remove', methods=['POST'])
@login_required
def remove_student_from_group_route(group_id, student_id):
    group = get_group(group_id, current_user.id)
    if not group: return "Группа не найдена", 404
    remove_student_from_group(group_id, student_id)
    return redirect(f'/my/groups/{group_id}?tab=students')

@groups_bp.route('/my/groups/<int:group_id>/students/<int:student_id>/rate', methods=['POST'])
@login_required
def update_student_group_rate_route(group_id, student_id):
    group = get_group(group_id, current_user.id)
    if not group: return "Группа не найдена", 404
    hourly_rate = request.form.get('hourly_rate')
    if hourly_rate: update_student_group_rate(group_id, student_id, int(hourly_rate))
    return redirect(f'/my/groups/{group_id}?tab=students')

@groups_bp.route('/my/groups/<int:group_id>/lessons/add', methods=['GET', 'POST'])
@login_required
def add_group_lesson(group_id):
    group = get_group(group_id, current_user.id)
    if not group: return "Группа не найдена", 404
    students = get_group_students(group_id)
    if request.method == 'POST':
        date = request.form.get('date')
        time = request.form.get('time')
        duration = request.form.get('duration', 60)
        topic = request.form.get('topic')
        content = request.form.get('content')
        if duration: duration = int(duration)
        else: duration = 60
        create_group_lesson(group_id, current_user.id, date, time, duration, topic, content)
        return redirect(f'/my/groups/{group_id}?tab=lessons')
    return render_template('add_group_lesson.html', group=group, students=students)

@groups_bp.route('/my/groups/lessons/<int:lesson_id>')
@login_required
def view_group_lesson(lesson_id):
    lesson = get_group_lesson(lesson_id, current_user.id)
    if not lesson: return "Занятие не найдено", 404
    attendance = get_lesson_attendance(lesson_id)
    return render_template('view_group_lesson.html', lesson=lesson, attendance=attendance)

@groups_bp.route('/my/groups/<int:group_id>/notes/add', methods=['POST'])
@login_required
def add_group_note_route(group_id):
    content = request.form.get('content')
    if content and content.strip(): add_group_note(group_id, current_user.id, content.strip())
    return redirect(f'/my/groups/{group_id}?tab=context')

@groups_bp.route('/my/groups/<int:group_id>/notes/<int:note_id>/delete', methods=['POST'])
@login_required
def delete_group_note_route(group_id, note_id):
    delete_group_note(note_id, current_user.id)
    return redirect(f'/my/groups/{group_id}?tab=context')

@groups_bp.route('/my/groups/<int:group_id>/progress/add', methods=['POST'])
@login_required
def add_group_progress_route(group_id):
    content = request.form.get('content')
    if content and content.strip(): add_group_progress_note(group_id, current_user.id, content.strip())
    return redirect(f'/my/groups/{group_id}?tab=progress')

@groups_bp.route('/my/groups/<int:group_id>/progress/<int:note_id>/delete', methods=['POST'])
@login_required
def delete_group_progress_route(group_id, note_id):
    delete_group_progress_note(note_id, current_user.id)
    return redirect(f'/my/groups/{group_id}?tab=progress')

@groups_bp.route('/my/groups/<int:group_id>/assignments')
@login_required
def group_assignments(group_id):
    group = get_group(group_id, current_user.id)
    if not group: return "Группа не найдена", 404
    assignments = get_group_assignments(group_id)
    return render_template('group_assignments.html', group=group, assignments=assignments)

@groups_bp.route('/my/groups/assignments/<int:assignment_id>')
@login_required
def view_group_assignment(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT agm.*, sc.content, g.name as group_name, g.id as group_id FROM assigned_group_materials agm JOIN saved_collections sc ON agm.collection_id = sc.id JOIN groups g ON agm.group_id = g.id WHERE agm.id = %s AND agm.teacher_user_id = %s''', (assignment_id, current_user.id))
    assignment = cursor.fetchone()
    conn.close()
    if not assignment: return "Подборка не найдена", 404
    return render_template('view_group_assignment.html', assignment=assignment)

@groups_bp.route('/api/groups')
@login_required
def api_groups():
    groups = get_groups_by_teacher(current_user.id)
    result = [{'id': g['id'], 'name': g['name'], 'subject': g['subject'], 'student_count': g['student_count']} for g in groups]
    return {'groups': result}

# === Удаление назначений для групп ===

@groups_bp.route('/my/groups/<int:group_id>/assigned-variant/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_group_assigned_variant_route(group_id, assignment_id):
    from app.models.variants import delete_assigned_group_variant
    delete_assigned_group_variant(assignment_id, current_user.id)
    return redirect(f'/my/groups/{group_id}?tab=assigned')

@groups_bp.route('/my/groups/<int:group_id>/assigned-quiz/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_group_assigned_quiz_route(group_id, assignment_id):
    from app.models.quiz import delete_assigned_group_quiz
    delete_assigned_group_quiz(assignment_id, current_user.id)
    return redirect(f'/my/groups/{group_id}?tab=assigned')

@groups_bp.route('/my/groups/<int:group_id>/assigned-material/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_group_assigned_material_route(group_id, assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM assigned_group_materials WHERE id = %s AND teacher_user_id = %s''', (assignment_id, current_user.id))
    conn.commit()
    conn.close()
    return redirect(f'/my/groups/{group_id}?tab=assigned')

# === Результаты тестов для групп ===
"""
@groups_bp.route('/my/groups/<int:group_id>/assigned-quiz/<int:assignment_id>/results')
@login_required
def group_assigned_quiz_results(group_id, assignment_id):
    group = get_group(group_id, current_user.id)
    if not group: return "Группа не найдена", 404

    quiz_assignments = get_assigned_group_quizzes(group_id, current_user.id)
    assignment = None
    for qa in quiz_assignments:
        if qa['id'] == assignment_id:
            assignment = qa
            break
    if not assignment:
        return "Назначение не найдено", 404

    results = get_quiz_results_for_assigned(assignment_id)
    variant = get_quiz_variant(assignment['quiz_variant_id'])

    return render_template('assigned_quiz_results.html', group=group, assignment=assignment,
                           variant=variant, results=results)


@groups_bp.route('/my/groups/<int:group_id>/assigned-quiz/<int:assignment_id>/result/<int:result_id>')
@login_required
def group_assigned_quiz_result_detail(group_id, assignment_id, result_id):
    import json
    from app.models.assignments import get_assigned_group_quiz, get_quiz_result
    from app.models.quiz import get_quiz_variant

    group = get_group(group_id, current_user.id)
    if not group:
        return "Группа не найдена", 404

    assignment = get_assigned_group_quiz(assignment_id)
    if not assignment:
        return "Назначение не найдено", 404

    result = get_quiz_result(result_id)
    if not result:
        return "Результат не найден", 404

    variant = get_quiz_variant(assignment['quiz_variant_id'])

    answers = {}
    if result['answers']:
        try:
            answers = json.loads(result['answers'])
        except:
            answers = {}

    question_results = {}
    for q in variant['questions']:
        qid = str(q['question_id'])
        user_answer = answers.get(qid)
        is_correct = False

        if q['type'] == 'multiple_choice':
            if q.get('allow_multiple'):
                correct_indices = q.get('correct_indices', [])
                if user_answer is not None and sorted(user_answer) == sorted(correct_indices):
                    is_correct = True
            else:
                correct_indices = q.get('correct_indices', [])
                if user_answer is not None and user_answer in correct_indices:
                    is_correct = True

        elif q['type'] == 'string_check':
            if user_answer is not None and user_answer != '':
                correct_answer = q.get('correct_answer', '')
                case_sensitive = q.get('case_sensitive', 0)
                if case_sensitive:
                    if user_answer == correct_answer:
                        is_correct = True
                else:
                    if user_answer.lower() == correct_answer.lower():
                        is_correct = True
                if not is_correct and q.get('acceptable_answers'):
                    for acc in q['acceptable_answers']:
                        acc_stripped = acc.strip()
                        if case_sensitive:
                            if user_answer == acc_stripped:
                                is_correct = True
                                break
                        else:
                            if user_answer.lower() == acc_stripped.lower():
                                is_correct = True
                                break

        question_results[qid] = is_correct

    return render_template('assigned_quiz_result_detail.html',
                           student=None,
                           group=group,
                           assignment=assignment,
                           assignment_id=assignment_id,
                           variant=variant,
                           result=result,
                           answers=answers,
                           question_results=question_results)
"""

@groups_bp.route('/my/groups/<int:group_id>/assigned-variant/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_assigned_variant_from_group(group_id, assignment_id):
    from app.models.assignments import delete_assigned_group_variant
    delete_assigned_group_variant(assignment_id, current_user.id)
    return redirect(f'/my/groups/{group_id}?tab=assigned')

@groups_bp.route('/my/groups/<int:group_id>/assigned-quiz/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_assigned_quiz_from_group(group_id, assignment_id):
    from app.models.assignments import delete_assigned_group_quiz
    delete_assigned_group_quiz(assignment_id, current_user.id)
    return redirect(f'/my/groups/{group_id}?tab=assigned')

@groups_bp.route('/my/groups/<int:group_id>/assigned-material/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_assigned_material_from_group(group_id, assignment_id):
    from app.models.assignments import delete_assigned_group_material
    delete_assigned_group_material(assignment_id, current_user.id)
    return redirect(f'/my/groups/{group_id}?tab=assigned')

@groups_bp.route('/my/groups/<int:group_id>/assigned-quiz/<int:assignment_id>/results')
@login_required
def view_group_quiz_results(group_id, assignment_id):
    from app.models.assignments import get_assigned_group_quiz, get_quiz_results_for_assignment
    from app.models.groups import get_group
    from app.models.quiz import get_quiz_variant

    group = get_group(group_id, current_user.id)
    if not group:
        return "Группа не найдена", 404

    assignment = get_assigned_group_quiz(assignment_id)
    if not assignment:
        return "Назначение не найдено", 404

    variant = get_quiz_variant(assignment['quiz_variant_id'])
    results = get_quiz_results_for_assignment(assignment_id, assignment_type='group')

    return render_template('assigned_quiz_results.html',
                           student=None,
                           group=group,
                           assignment=assignment,
                           variant=variant,
                           results=results,
                           assignment_id=assignment_id)

@groups_bp.route('/my/groups/<int:group_id>/assigned-quiz/<int:assignment_id>/result/<int:result_id>')
@login_required
def view_group_quiz_result_detail(group_id, assignment_id, result_id):
    import json
    from app.models.assignments import get_assigned_group_quiz, get_quiz_result
    from app.models.groups import get_group
    from app.models.quiz import get_quiz_variant

    group = get_group(group_id, current_user.id)
    if not group:
        return "Группа не найдена", 404

    assignment = get_assigned_group_quiz(assignment_id)
    if not assignment:
        return "Назначение не найдено", 404

    result = get_quiz_result(result_id)
    if not result:
        return "Результат не найден", 404

    variant = get_quiz_variant(assignment['quiz_variant_id'])

    answers = {}
    if result['answers']:
        try:
            answers = json.loads(result['answers'])
        except:
            answers = {}

    # Вычисляем правильность каждого ответа
    question_results = {}
    for q in variant['questions']:
        qid = str(q['question_id'])
        user_answer = answers.get(qid)
        is_correct = False

        if q['type'] == 'multiple_choice':
            if q.get('allow_multiple'):
                correct_indices = q.get('correct_indices', [])
                if user_answer is not None and sorted(user_answer) == sorted(correct_indices):
                    is_correct = True
            else:
                correct_indices = q.get('correct_indices', [])
                if user_answer is not None and user_answer in correct_indices:
                    is_correct = True

        elif q['type'] == 'string_check':
            if user_answer is not None and user_answer != '':
                correct_answer = q.get('correct_answer', '')
                case_sensitive = q.get('case_sensitive', 0)
                if case_sensitive:
                    if user_answer == correct_answer:
                        is_correct = True
                else:
                    if user_answer.lower() == correct_answer.lower():
                        is_correct = True
                if not is_correct and q.get('acceptable_answers'):
                    for acc in q['acceptable_answers']:
                        acc_stripped = acc.strip()
                        if case_sensitive:
                            if user_answer == acc_stripped:
                                is_correct = True
                                break
                        else:
                            if user_answer.lower() == acc_stripped.lower():
                                is_correct = True
                                break

        question_results[qid] = is_correct

    return render_template('assigned_quiz_result_detail.html',
                           student=None,
                           group=group,
                           assignment=assignment,
                           assignment_id=assignment_id,
                           variant=variant,
                           result=result,
                           answers=answers,
                           question_results=question_results)
