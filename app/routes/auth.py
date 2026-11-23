from flask import Blueprint, render_template, redirect, url_for, request
from flask_login import login_user, logout_user, current_user
from werkzeug.security import check_password_hash
from app.models.users import get_user_by_email, create_user, add_login_history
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
                error = "Такой email уже зарегистрирован"
    
    return render_template('register.html', error=error)

@auth_bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

from app.models.users import (
    send_connection_request, get_pending_requests_to_user,
    accept_connection_request, get_connections_for_user,
    get_user_by_username
)

@auth_bp.route('/search-user/<username>')
@login_required
def search_user(username):
    """Поиск пользователя по нику."""
    user = get_user_by_username(username)
    if user:
        return {
            'found': True,
            'user': {
                'id': user['id'],
                'email': user['email'],
                'username': user['username'],
                'role': user['role']
            }
        }
    return {'found': False}


@auth_bp.route('/send-request', methods=['POST'])
@login_required
def send_request_route():
    """Отправка заявки на связь."""
    to_username = request.form.get('to_username')
    request_type = request.form.get('request_type')  # 'teacher_to_student' или 'student_to_teacher'
    
    if not to_username or not request_type:
        return {'success': False, 'message': 'Не указаны получатель и тип'}, 400
    
    to_user = get_user_by_username(to_username)
    if not to_user:
        return {'success': False, 'message': 'Пользователь не найден'}, 404
    
    if to_user['id'] == current_user.id:
        return {'success': False, 'message': 'Нельзя отправить заявку самому себе'}, 400
    
    request_id = send_connection_request(current_user.id, to_user['id'], request_type)
    
    if request_id:
        return {'success': True, 'message': 'Заявка отправлена'}
    return {'success': False, 'message': 'Ошибка отправки'}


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
        return redirect('/my/requests')
    return "Не удалось принять заявку", 400


@auth_bp.route('/my/connections')
@login_required
def my_connections():
    """Мои связи (ученики/учителя)."""
    connections = get_connections_for_user(current_user.id)
    return render_template('my_connections.html', connections=connections)
