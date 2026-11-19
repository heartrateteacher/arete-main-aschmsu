from functools import wraps
from flask import redirect, url_for
from flask_login import UserMixin, current_user

class User(UserMixin):
    def __init__(self, id, email, role, current_mode='teacher'):
        self.id = id
        self.email = email
        self.role = role
        self.current_mode = current_mode

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            return redirect(url_for('main.home'))
        return f(*args, **kwargs)
    return decorated_function

def tester_required(f):
    """Допускает только тестеров и админов к скрытым разделам."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in ['admin', 'tester']:
            return redirect(url_for('main.home'))
        return f(*args, **kwargs)
    return decorated_function
