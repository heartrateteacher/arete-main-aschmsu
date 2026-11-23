from flask import Blueprint, render_template, redirect, url_for, request, jsonify
from flask_login import login_user, logout_user, current_user, login_required
from werkzeug.security import check_password_hash
from app.models.users import (get_user_by_email, create_user, add_login_history, 
                              send_connection_request, get_pending_requests_to_user,
                              accept_connection_request, reject_connection_request,
                              get_connections_for_user, get_user_by_username)
from app.auth import User

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    error = None
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user_data = get_user_by_email(email)
        if user_data and check_password_hash(user_data['password_hash'], password):
            user_obj = User(id=user_data['id'], email=user_data['email'], role=user_data['role'])
            login_user(user_obj)
            add_login_history(user_data['id'], request.remote_addr)
            if user_data['role'] == 'admin':
                return redirect(url_for('admin.admin_dashboard'))
            return redirect(url_for('main.dashboard'))
        else:
            error = "Неверный email или пароль"
    return render_template('login.html', error=error)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    error = None
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        username = request.form.get('username', '').strip()
        
        if not email or not password:
            error = "Заполните все поля"
        else:
            user_id = create_user(email, password, 'teacher', username)
            if user_id:
                user_obj = User(id=user_id, email=email, role='teacher')
                login_user(user_obj)
                return redirect(url_for('main.dashboard'))
            else:
                error = "Такой email или ник уже зарегистрирован"
    
    return render_template('register.html', error=error)

@auth_bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

# === ПОИСК И СВЯЗИ ===

@auth_bp.route('/search-user')
@login_required
def search_user_page():
    """Страница поиска пользователя."""
    return render_template('search_user.html')

@auth_bp.route('/api/search-user/<username>')
@login_required
def search_user_api(username):
    """API поиска пользователя по нику."""
    user = get_user_by_username(username)
    if user and user['id'] != current_user.id:
        return jsonify({
            'found': True,
            'user': {
                'id': user['id'],
                'email': user['email'],
                'username': user['username'],
                'role': user['role']
            }
        })
    return jsonify({'found': False})

@auth_bp.route('/send-request', methods=['POST'])
@login_required
def send_request_route():
    """Отправка заявки на связь."""
    to_username = request.form.get('to_username')
    request_type = request.form.get('request_type')
    
    if not to_username or not request_type:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': 'Не указаны получатель и тип'}), 400
        return redirect(url_for('auth.search_user_page'), code=303)
    
    to_user = get_user_by_username(to_username)
    if not to_user:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': 'Пользователь не найден'}), 404
        return redirect(url_for('auth.search_user_page'), code=303)
    
    if to_user['id'] == current_user.id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': 'Нельзя отправить заявку самому себе'}), 400
        return redirect(url_for('auth.search_user_page'), code=303)
    
    success = send_connection_request(current_user.id, to_user['id'], request_type)
    
    if success:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': True, 'message': 'Заявка отправлена'})
        return redirect(url_for('auth.search_user_page'), code=303)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': False, 'message': 'Заявка уже отправлена или произошла ошибка'}), 400
    return redirect(url_for('auth.search_user_page'), code=303)

@auth_bp.route('/my/requests')
@login_required
def my_requests():
    """Мои заявки."""
    requests = get_pending_requests_to_user(current_user.id)
    return render_template('my_requests.html', requests=requests)

@auth_bp.route('/my/requests/<int:request_id>/accept', methods=['POST'])
@login_required
def accept_request_route(request_id):
    """Принятие заявки."""
    if accept_connection_request(request_id, current_user.id):
        # Возвращаем на предыдущую страницу (откуда пришла форма)
        return redirect(request.referrer or url_for('main.dashboard'))
    return "Не удалось принять заявку", 400

@auth_bp.route('/my/requests/<int:request_id>/reject', methods=['POST'])
@login_required
def reject_request_route(request_id):
    """Отклонение заявки."""
    reject_connection_request(request_id, current_user.id)
    # Возвращаем на предыдущую страницу
    return redirect(request.referrer or url_for('main.dashboard'))

@auth_bp.route('/my/connections')
@login_required
def my_connections():
    """Мои связи (ученики/учителя)."""
    connections = get_connections_for_user(current_user.id)
    return render_template('my_connections.html', connections=connections)
