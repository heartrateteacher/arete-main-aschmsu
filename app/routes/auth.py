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
        if not email or not password:
            error = "Заполните все поля"
        else:
            user_id = create_user(email, password, 'teacher')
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