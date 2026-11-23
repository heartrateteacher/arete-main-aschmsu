from flask import Blueprint, render_template, redirect, request
from flask_login import login_required, current_user
from app.models.students import (get_students_by_teacher, get_student, update_teacher_student_link,
                                 delete_student, get_student_balance, add_student_note,
                                 get_student_notes, delete_student_note, add_progress_note, update_progress_note,
                                 delete_progress_note, get_all_student_notes, get_progress_notes, remove_teacher_student)
from app.models.lessons import (create_lesson, get_lesson, update_lesson, add_transaction,
                                get_transactions, update_transaction, get_recent_lessons)
from app.models.collections import get_assigned_by_student_and_teacher
from app.models.variants import get_assigned_variants_for_student
from app.models.quiz import get_assigned_quizzes_for_student, get_quiz_variant#, get_quiz_results_for_assigned
from app.db import get_db

students_bp = Blueprint('students', __name__)

@students_bp.route('/my/students')
@login_required
def my_students():
    from app.models.users import get_pending_requests_to_user
    students = get_students_by_teacher(current_user.id)
    all_requests = get_pending_requests_to_user(current_user.id)
    # Оставляем только заявки от учеников к учителю
    requests = [r for r in all_requests if r['request_type'] == 'student_to_teacher']
    return render_template('my_students.html', students=students, requests=requests)

"""
@students_bp.route('/my/students/add', methods=['GET', 'POST'])
@login_required
def add_student_route():
    if request.method == 'POST':
        name = request.form.get('name')
        if not name or not name.strip():
            return "Ошибка: имя ученика обязательно", 400
        name = name.strip()
        grade = request.form.get('grade')
        school = request.form.get('school')
        parent_contact = request.form.get('parent_contact')
        student_contact = request.form.get('student_contact')
        goals = request.form.get('goals')
        subject = request.form.get('subject')
        hourly_rate = request.form.get('hourly_rate')
        if hourly_rate and hourly_rate.strip():
            try: hourly_rate = int(hourly_rate)
            except: hourly_rate = None
        else: hourly_rate = None
        try:
            create_student(teacher_id=current_user.id, name=name, grade=grade, school=school,
                           parent_contact=parent_contact, student_contact=student_contact,
                           goals=goals, subject=subject, hourly_rate=hourly_rate)
        except Exception as e:
            return f"Ошибка при создании: {e}", 500
        return redirect('/my/students')
    return render_template('add_student.html')
"""

@students_bp.route('/my/students/<int:student_id>')
@login_required
def view_student(student_id):
    from app.models.assignments import (get_assigned_variants_by_student, get_assigned_quizzes_by_student,
                                         get_assigned_materials_by_student)
    student = get_student(student_id, current_user.id)
    if not student:
        return "Ученик не найден", 404
    lessons = get_recent_lessons(student_id)
    balance = get_student_balance(student_id, current_user.id)
    transactions = get_transactions(student_id, current_user.id)
    notes = get_student_notes(student_id, current_user.id, limit=10)
    progress_notes = get_progress_notes(student_id, current_user.id, limit=20)
    assignments = get_assigned_by_student_and_teacher(student_id, current_user.id)
    variant_assignments = get_assigned_variants_by_student(student_id, current_user.id)
    quiz_assignments = get_assigned_quizzes_by_student(student_id, current_user.id)
    material_assignments = get_assigned_materials_by_student(student_id, current_user.id)
    active_tab = request.args.get('tab', 'lessons')
    return render_template('student_card.html', student=student, lessons=lessons, balance=balance,
                           transactions=transactions, notes=notes, progress_notes=progress_notes,
                           assignments=assignments,
                           variant_assignments=variant_assignments,
                           quiz_assignments=quiz_assignments,
                           material_assignments=material_assignments,
                           active_tab=active_tab)


@students_bp.route('/my/students/<int:student_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_student_route(student_id):
    student = get_student(student_id, current_user.id)
    if not student: return "Ученик не найден", 404
    if request.method == 'POST':
        # Преобразуем пустые строки в None для числовых полей
        grade = request.form.get('grade')
        if grade and grade.strip():
            grade = int(grade)
        else:
            grade = None
            
        hourly_rate = request.form.get('hourly_rate')
        if hourly_rate and hourly_rate.strip():
            hourly_rate = int(hourly_rate)
        else:
            hourly_rate = None
            
        update_teacher_student_link(teacher_id=current_user.id, student_id=student_id,
            display_name=request.form.get('name'), 
            grade=grade,
            school=request.form.get('school') or None,
            parent_contact=request.form.get('parent_contact') or None,
            student_contact=request.form.get('student_contact') or None,
            goals=request.form.get('goals') or None,
            subject=request.form.get('subject') or None,
            hourly_rate=hourly_rate)
        return redirect(f'/my/students/{student_id}')
    return render_template('edit_student.html', student=student)

@students_bp.route('/my/students/<int:student_id>/delete', methods=['POST'])
@login_required
def delete_student_route(student_id):
    delete_student(student_id, current_user.id)
    return redirect('/my/students')

@students_bp.route('/my/lessons/add', methods=['GET', 'POST'])
@login_required
def add_lesson_route():
    students = get_students_by_teacher(current_user.id)
    preselected_student = request.args.get('student_id')
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        date = request.form.get('date')
        time = request.form.get('time')
        duration = request.form.get('duration')
        topic = request.form.get('topic')
        content = request.form.get('content')
        price = request.form.get('price')
        if not student_id or not date: return "Ошибка: ученик и дата обязательны", 400
        if duration and duration.strip():
            try: duration = int(duration)
            except: duration = 60
        else: duration = 60
        if price and price.strip():
            try: price = int(price)
            except: price = None
        else: price = None
        if topic and not topic.strip(): topic = None
        if content and not content.strip(): content = None
        try:
            create_lesson(teacher_id=current_user.id, student_id=student_id, date=date,
                          time=time if time and time.strip() else None, duration=duration,
                          topic=topic, content=content, price=price)
            return redirect(f'/my/students/{student_id}')
        except Exception as e:
            return f"Ошибка при сохранении: {e}", 500
    return render_template('add_lesson.html', students=students, preselected_student=preselected_student)

@students_bp.route('/my/lessons/<int:lesson_id>', methods=['GET', 'POST'])
@login_required
def edit_lesson_route(lesson_id):
    lesson = get_lesson(lesson_id, current_user.id)
    if not lesson: return "Занятие не найдено", 404
    students = get_students_by_teacher(current_user.id)
    if request.method == 'POST':
        date = request.form.get('date')
        time = request.form.get('time')
        duration = request.form.get('duration', 60)
        topic = request.form.get('topic')
        content = request.form.get('content')
        price = request.form.get('price')
        paid = request.form.get('paid', 0)
        if time: datetime_str = f"{date} {time}"
        else: datetime_str = date
        update_lesson(lesson_id, current_user.id, date=datetime_str,
                      duration=int(duration) if duration else 60, topic=topic, content=content,
                      price=int(price) if price else None, paid=int(paid) if paid else 0)
        return redirect(f'/my/lessons/{lesson_id}')
    return render_template('edit_lesson.html', lesson=lesson, students=students)

@students_bp.route('/my/transactions/add', methods=['GET', 'POST'])
@login_required
def add_transaction_route():
    student_id = request.args.get('student_id') or request.form.get('student_id')
    if not student_id: return "Не указан ученик", 400
    student = get_student(int(student_id), current_user.id)
    if not student: return "Ученик не найден", 404
    balance = get_student_balance(int(student_id), current_user.id)
    if request.method == 'POST':
        trans_type = request.form.get('trans_type')
        amount = int(request.form.get('amount'))
        description = request.form.get('description')
        if trans_type == 'payment': final_amount = abs(amount)
        elif trans_type == 'lesson': final_amount = -abs(amount)
        else: final_amount = amount
        add_transaction(int(student_id), current_user.id, final_amount, trans_type, description)
        return redirect(f'/my/students/{student_id}?tab=balance')
    return render_template('add_transaction.html', student=student, balance=balance)

@students_bp.route('/my/transactions/<int:trans_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_transaction_route(trans_id):
    if request.method == 'POST':
        new_date = request.form.get('date')
        new_amount = request.form.get('amount')
        new_description = request.form.get('description')
        student_id = request.form.get('student_id')
        update_transaction(trans_id, new_date if new_date else None,
                          int(new_amount) if new_amount else None, new_description)
        return redirect(f'/my/students/{student_id}?tab=balance')
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM transactions WHERE id = %s', (trans_id,))
    trans = cursor.fetchone()
    conn.close()
    if not trans: return "Транзакция не найдена", 404
    return render_template('edit_transaction.html', trans=trans)

# --- Заметки ---
@students_bp.route('/my/students/<int:student_id>/notes/add', methods=['POST'])
@login_required
def add_note_route(student_id):
    content = request.form.get('content')
    if content and content.strip(): add_student_note(student_id, current_user.id, content.strip())
    return redirect(f'/my/students/{student_id}?tab=context')

@students_bp.route('/my/students/<int:student_id>/notes/<int:note_id>/delete', methods=['POST'])
@login_required
def delete_note_route(student_id, note_id):
    delete_student_note(note_id, current_user.id)
    return redirect(f'/my/students/{student_id}')

@students_bp.route('/my/students/<int:student_id>/progress/add', methods=['POST'])
@login_required
def add_progress_note_route(student_id):
    content = request.form.get('content')
    if content and content.strip(): add_progress_note(student_id, current_user.id, content.strip())
    return redirect(f'/my/students/{student_id}?tab=progress')

@students_bp.route('/my/students/<int:student_id>/progress/<int:note_id>/delete', methods=['POST'])
@login_required
def delete_progress_note_route(student_id, note_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM student_progress_notes WHERE id = %s AND teacher_user_id = %s', (note_id, current_user.id))
    conn.commit()
    conn.close()
    return redirect(f'/my/students/{student_id}?tab=progress')

@students_bp.route('/my/students/<int:student_id>/progress/<int:note_id>/edit', methods=['POST'])
@login_required
def edit_progress_note_route(student_id, note_id):
    content = request.form.get('content')
    if content and content.strip(): update_progress_note(note_id, current_user.id, content.strip())
    return redirect(f'/my/students/{student_id}?tab=progress')

@students_bp.route('/api/progress-note/<int:note_id>')
@login_required
def api_get_progress_note(note_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, content, created_at FROM student_progress_notes WHERE id = %s AND teacher_user_id = %s', (note_id, current_user.id))
    row = cursor.fetchone()
    conn.close()
    if not row: return {"error": "Not found"}, 404
    return {"id": row['id'], "content": row['content'], "created_at": row['created_at']}

@students_bp.route('/api/context-note/<int:note_id>')
@login_required
def api_get_context_note(note_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, content, created_at FROM student_notes WHERE id = %s AND teacher_user_id = %s', (note_id, current_user.id))
    row = cursor.fetchone()
    conn.close()
    if not row: return {"error": "Not found"}, 404
    return {"id": row['id'], "content": row['content'], "created_at": row['created_at']}

@students_bp.route('/my/students/<int:student_id>/notes/<int:note_id>/edit', methods=['POST'])
@login_required
def edit_context_note_route(student_id, note_id):
    content = request.form.get('content')
    if content and content.strip():
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('UPDATE student_notes SET content = %s WHERE id = %s AND teacher_user_id = %s', (content.strip(), note_id, current_user.id))
        conn.commit()
        conn.close()
    return redirect(f'/my/students/{student_id}?tab=context')

@students_bp.route('/api/student-context/<int:student_id>')
@login_required
def api_get_student_context(student_id):
    from app.models.students import get_student
    student = get_student(student_id, current_user.id)
    if not student: return {'error': 'Not found'}, 404
    notes = get_all_student_notes(student_id, current_user.id)
    context_lines = [note['content'] for note in notes] if notes else []
    return {'name': student['name'], 'context': '\n'.join(context_lines)}

"""
@students_bp.route('/my/students/<int:student_id>/assignments')
@login_required
def student_assignments(student_id):
    student = get_student(student_id, current_user.id)
    if not student: return "Ученик не найден", 404
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.id, am.collection_id, am.title, am.assigned_date, am.status, sc.content, sc.query_text FROM assigned_materials am JOIN saved_collections sc ON am.collection_id = sc.id WHERE am.student_profile_id = %s AND am.teacher_user_id = %s ORDER BY am.assigned_date DESC''', (student_id, current_user.id))
    assignments = cursor.fetchall()
    conn.close()
    return render_template('student_assignments.html', student=student, assignments=assignments)
"""

@students_bp.route('/my/assignments/<int:assignment_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_assignment(assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.*, sc.content, sc.query_text FROM assigned_materials am JOIN saved_collections sc ON am.collection_id = sc.id WHERE am.id = %s AND am.teacher_user_id = %s''', (assignment_id, current_user.id))
    assignment = cursor.fetchone()
    if not assignment: conn.close(); return "Не найдено", 404
    if request.method == 'POST':
        new_title = request.form.get('title')
        new_content = request.form.get('content')
        new_status = request.form.get('status')
        cursor.execute('UPDATE assigned_materials SET title = %s, status = %s WHERE id = %s', (new_title, new_status, assignment_id))
        cursor.execute('UPDATE saved_collections SET content = %s WHERE id = %s', (new_content, assignment['collection_id']))
        conn.commit()
        conn.close()
        return redirect(f"/my/students/{assignment['student_profile_id']}/assignments")
    conn.close()
    return render_template('edit_assignment.html', assignment=assignment)

"""
@students_bp.route('/my/students/find', methods=['GET', 'POST'])
@login_required
def find_student():
    found_student = None
    already_linked = False
    students = get_students_by_teacher(current_user.id)
    if request.method == 'POST':
        email = request.form.get('student_email', '').strip().lower()
        from app.models.users import find_user_by_email
        user = find_user_by_email(email)
        if user:
            profile = get_student_profile_by_user(user['id'])
            if profile:
                for s in students:
                    if s['id'] == profile['id']: already_linked = True; break
                found_student = {'id': profile['id'], 'name': profile['name'], 'email': user['email'], 'user_id': user['id']}
            else:
                found_student = {'id': None, 'name': user['email'].split('@')[0], 'email': user['email'], 'user_id': user['id'], 'new': True}
    return render_template('find_student.html', students=students, found_student=found_student, already_linked=already_linked)

@students_bp.route('/my/students/link', methods=['POST'])
@login_required
def link_existing_student():
    student_profile_id = request.form.get('student_id')
    subject = request.form.get('subject')
    link_teacher_student(current_user.id, student_profile_id, subject)
    return redirect('/my/students')

@students_bp.route('/my/students/create-from-user', methods=['POST'])
@login_required
def create_student_from_user():
    user_id = request.form.get('user_id')
    name = request.form.get('name')
    subject = request.form.get('subject')
    profile_id = create_student_profile_from_user(user_id, name)
    link_teacher_student(current_user.id, profile_id, subject)
    return redirect('/my/students')
"""

@students_bp.route('/my/students/<int:student_id>/assignments')
@login_required
def student_assignments(student_id):
    student = get_student(student_id, current_user.id)
    if not student: return "Ученик не найден", 404
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT am.id, am.collection_id, am.title, am.assigned_date, am.status, sc.content, sc.query_text FROM assigned_materials am JOIN saved_collections sc ON am.collection_id = sc.id WHERE am.student_profile_id = %s AND am.teacher_user_id = %s ORDER BY am.assigned_date DESC''', (student_id, current_user.id))
    assignments = cursor.fetchall()
    conn.close()
    return render_template('student_assignments.html', student=student, assignments=assignments)

# === НОВЫЕ РОУТЫ: Удаление назначений ===

@students_bp.route('/my/students/<int:student_id>/assigned-variant/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_assigned_variant_route(student_id, assignment_id):
    from app.models.variants import delete_assigned_variant
    delete_assigned_variant(assignment_id, current_user.id)
    return redirect(f'/my/students/{student_id}?tab=assigned')

@students_bp.route('/my/students/<int:student_id>/assigned-quiz/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_assigned_quiz_route(student_id, assignment_id):
    from app.models.quiz import delete_assigned_quiz
    delete_assigned_quiz(assignment_id, current_user.id)
    return redirect(f'/my/students/{student_id}?tab=assigned')

@students_bp.route('/my/students/<int:student_id>/assigned-material/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_assigned_material_route(student_id, assignment_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''DELETE FROM assigned_materials WHERE id = %s AND teacher_user_id = %s''', (assignment_id, current_user.id))
    conn.commit()
    conn.close()
    return redirect(f'/my/students/{student_id}?tab=assigned')

# === Результаты тестов ===
"""
@students_bp.route('/my/students/<int:student_id>/assigned-quiz/<int:assignment_id>/results')
@login_required
def assigned_quiz_results(student_id, assignment_id):
    #from app.models.quiz import get_quiz_results_for_assigned, get_assigned_quizzes_for_student
    student = get_student(student_id, current_user.id)
    if not student: return "Ученик не найден", 404

    # Найти назначение
    quiz_assignments = get_assigned_quizzes_for_student(student_id, current_user.id)
    assignment = None
    for qa in quiz_assignments:
        if qa['id'] == assignment_id:
            assignment = qa
            break
    if not assignment:
        return "Назначение не найдено", 404

    results = get_quiz_results_for_assigned(assignment_id)
    variant = get_quiz_variant(assignment['quiz_variant_id'])

    return render_template('assigned_quiz_results.html', student=student, assignment=assignment,
                           variant=variant, results=results)


@students_bp.route('/my/students/<int:student_id>/assigned-quiz/<int:assignment_id>/result/<int:result_id>')
@login_required
def assigned_quiz_result_detail(student_id, assignment_id, result_id):
    from app.models.quiz import get_quiz_result_detail, get_quiz_variant
    student = get_student(student_id, current_user.id)
    if not student: return "Ученик не найден", 404

    result = get_quiz_result_detail(result_id)
    if not result: return "Результат не найден", 404

    import json
    variant = get_quiz_variant(result['variant_id'])
    answers = json.loads(result['answers']) if isinstance(result['answers'], str) else result['answers']

    return render_template('assigned_quiz_result_detail.html', student=student, assignment_id=assignment_id,
                           variant=variant, result=result, answers=answers)
"""

@students_bp.route('/my/students/<int:student_id>/assigned-variant/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_assigned_variant_from_student(student_id, assignment_id):
    from app.models.assignments import delete_assigned_variant
    delete_assigned_variant(assignment_id, current_user.id)
    return redirect(f'/my/students/{student_id}?tab=assigned')

@students_bp.route('/my/students/<int:student_id>/assigned-quiz/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_assigned_quiz_from_student(student_id, assignment_id):
    from app.models.assignments import delete_assigned_quiz
    delete_assigned_quiz(assignment_id, current_user.id)
    return redirect(f'/my/students/{student_id}?tab=assigned')

@students_bp.route('/my/students/<int:student_id>/assigned-material/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_assigned_material_from_student(student_id, assignment_id):
    from app.models.assignments import delete_assigned_material
    delete_assigned_material(assignment_id, current_user.id)
    return redirect(f'/my/students/{student_id}?tab=assigned')

@students_bp.route('/my/students/<int:student_id>/assigned-quiz/<int:assignment_id>/results')
@login_required
def view_student_quiz_results(student_id, assignment_id):
    from app.models.assignments import get_assigned_quiz, get_quiz_results_for_assignment
    from app.models.students import get_student
    from app.models.quiz import get_quiz_variant

    student = get_student(student_id, current_user.id)
    if not student:
        return "Ученик не найден", 404

    assignment = get_assigned_quiz(assignment_id)
    if not assignment:
        return "Назначение не найдено", 404

    variant = get_quiz_variant(assignment['quiz_variant_id'])
    results = get_quiz_results_for_assignment(assignment_id, assignment_type='individual')

    return render_template('assigned_quiz_results.html',
                           student=student,
                           group=None,
                           assignment=assignment,
                           variant=variant,
                           results=results,
                           assignment_id=assignment_id)

@students_bp.route('/my/students/<int:student_id>/assigned-quiz/<int:assignment_id>/result/<int:result_id>')
@login_required
def view_student_quiz_result_detail(student_id, assignment_id, result_id):
    import json
    from app.models.assignments import get_assigned_quiz, get_quiz_result
    from app.models.students import get_student
    from app.models.quiz import get_quiz_variant

    student = get_student(student_id, current_user.id)
    if not student:
        return "Ученик не найден", 404

    assignment = get_assigned_quiz(assignment_id)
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
                           student=student,
                           group=None,
                           assignment=assignment,
                           assignment_id=assignment_id,
                           variant=variant,
                           result=result,
                           answers=answers,
                           question_results=question_results)

@students_bp.route('/my/students/<int:student_id>/remove-connection', methods=['POST'])
@login_required
def remove_student_connection(student_id):
    """Удаление связи с учеником."""
    remove_teacher_student(current_user.id, student_id)
    return redirect('/my/students')
