from flask import Blueprint, render_template, redirect, request, jsonify
from flask_login import login_required, current_user
from app.auth import admin_required
from app.models.trainings import *

trainings_bp = Blueprint('trainings', __name__)

# === КАТАЛОГ СЕРИЙ (для всех авторизованных) ===

@trainings_bp.route('/trainings/catalog')
@login_required
def trainings_catalog():
    series = get_series_with_subscription_status(current_user.id)
    return render_template('trainings_catalog.html', series=series)

@trainings_bp.route('/trainings/subscribe/<int:series_id>', methods=['POST'])
@login_required
def subscribe(series_id):
    subscribe_to_series(current_user.id, series_id)
    return redirect('/trainings/catalog')

@trainings_bp.route('/trainings/unsubscribe/<int:series_id>', methods=['POST'])
@login_required
def unsubscribe(series_id):
    unsubscribe_from_series(current_user.id, series_id)
    return redirect('/trainings/catalog')

# === МОИ ТРЕНИРОВКИ ===

@trainings_bp.route('/my/trainings')
@login_required
def my_trainings():
    trainings = get_published_trainings_for_user(current_user.id)
    return render_template('my_trainings.html', trainings=trainings)

@trainings_bp.route('/my/trainings/<int:training_id>')
@login_required
def view_training(training_id):
    training = get_training(training_id)
    if not training:
        return "Тренировка не найдена", 404

    subs = get_user_subscriptions(current_user.id)
    if training['series_id'] not in subs:
        return "Вы не подписаны на эту серию", 403

    response = get_training_response(training_id, current_user.id)
    return render_template('training_view.html', training=training, response=response)

@trainings_bp.route('/my/trainings/<int:training_id>/submit', methods=['POST'])
@login_required
def submit_training(training_id):
    training = get_training(training_id)
    if not training:
        return "Тренировка не найдена", 404

    subs = get_user_subscriptions(current_user.id)
    if training['series_id'] not in subs:
        return "Вы не подписаны на эту серию", 403

    answer = request.form.get('answer', '')
    if answer:
        answer = answer.replace('\x00', '')

    image_url = request.form.get('image_url')
    if image_url:
        image_url = image_url.replace('\x00', '')

    save_training_response(training_id, current_user.id, answer, image_url)

    # TODO: Здесь позже будет вызов ИИ для проверки

    return redirect(f'/my/trainings/{training_id}')

# === МОИ ПРОВЕРКИ ===

@trainings_bp.route('/my/checks')
@login_required
def my_checks():
    responses = get_user_responses(current_user.id)
    return render_template('my_checks.html', responses=responses)

@trainings_bp.route('/my/checks/<int:response_id>/request-admin', methods=['POST'])
@login_required
def request_admin_check(response_id):
    response = get_response_by_id(response_id)
    if not response or response['user_id'] != current_user.id:
        return "Ответ не найден", 404
    request_admin_review(response_id)
    return redirect('/my/checks')

# === АДМИНКА: СЕРИИ ===

@trainings_bp.route('/admin/trainings')
@login_required
@admin_required
def admin_trainings():
    series = get_all_series()
    return render_template('admin_trainings.html', series=series)

@trainings_bp.route('/admin/trainings/series/add', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_add_series():
    if request.method == 'POST':
        name = request.form.get('name')
        short_name = request.form.get('short_name')
        description = request.form.get('description')
        if name:
            create_series(name, short_name, description)
        return redirect('/admin/trainings')
    return render_template('admin_training_series_edit.html', series=None)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_edit_series(series_id):
    series = get_series(series_id)
    if not series:
        return "Серия не найдена", 404
    if request.method == 'POST':
        name = request.form.get('name')
        short_name = request.form.get('short_name')
        description = request.form.get('description')
        update_series(series_id, name, short_name, description)
        return redirect('/admin/trainings')
    return render_template('admin_training_series_edit.html', series=series)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_delete_series(series_id):
    delete_series(series_id)
    return redirect('/admin/trainings')

@trainings_bp.route('/admin/trainings/series/<int:series_id>')
@login_required
@admin_required
def admin_view_series(series_id):
    series = get_series(series_id)
    if not series:
        return "Серия не найдена", 404
    trainings = get_trainings_by_series(series_id)
    return render_template('admin_training_series_view.html', series=series, trainings=trainings)

# === АДМИНКА: ТРЕНИРОВКИ ===

@trainings_bp.route('/admin/trainings/series/<int:series_id>/training/add', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_add_training(series_id):
    series = get_series(series_id)
    if not series:
        return "Серия не найдена", 404
    if request.method == 'POST':
        content = request.form.get('content', '').replace('\x00', '')
        publish_date = request.form.get('publish_date') or None
        create_training(series_id, content, publish_date)
        return redirect(f'/admin/trainings/series/{series_id}')
    return render_template('admin_training_edit.html', series=series, training=None)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/training/<int:training_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_edit_training(series_id, training_id):
    series = get_series(series_id)
    if not series:
        return "Серия не найдена", 404
    training = get_training(training_id)
    if not training or training['series_id'] != series_id:
        return "Тренировка не найдена", 404
    if request.method == 'POST':
        content = request.form.get('content', '').replace('\x00', '')
        publish_date = request.form.get('publish_date') or None
        update_training(training_id, content, publish_date)
        return redirect(f'/admin/trainings/series/{series_id}')
    return render_template('admin_training_edit.html', series=series, training=training)

@trainings_bp.route('/admin/trainings/series/<int:series_id>/training/<int:training_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_delete_training(series_id, training_id):
    delete_training(training_id)
    return redirect(f'/admin/trainings/series/{series_id}')

# === АДМИНКА: ПРОВЕРКИ ===

@trainings_bp.route('/admin/trainings/checks')
@login_required
@admin_required
def admin_checks():
    status = request.args.get('status', 'admin_requested')
    responses = get_responses_for_admin(status)
    return render_template('admin_training_checks.html', responses=responses, current_status=status)

@trainings_bp.route('/admin/trainings/checks/<int:response_id>/submit', methods=['POST'])
@login_required
@admin_required
def admin_submit_check(response_id):
    admin_score = request.form.get('admin_score', '').replace('\x00', '')
    admin_comment = request.form.get('admin_comment', '').replace('\x00', '')
    update_response_admin_check(response_id, admin_score, admin_comment)
    return redirect('/admin/trainings/checks')
