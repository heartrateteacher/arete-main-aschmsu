import os
import json
from flask import Flask
from flask_login import LoginManager
from app.config import Config
from app.db import init_db
from app.auth import User
from app.models.users import get_user_by_id
from flask import send_from_directory


login_manager = LoginManager()

def create_app():
    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    app.secret_key = Config.SECRET_KEY

    # Инициализируем Flask-Login
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    # Создаём таблицы в БД при первом запуске
    init_db()

    # === РЕГИСТРАЦИЯ БЛЮПРИНТОВ ===
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.admin import admin_bp
    from app.routes.collections import coll_bp
    from app.routes.students import students_bp
    from app.routes.groups import groups_bp
    from app.routes.student_mode import student_bp
    from app.routes.catalog import catalog_bp
    from app.routes.constructor import constructor_bp
    from app.routes.quiz import quiz_bp
    from app.routes.chat import chat_bp
    from app.routes.trainings import trainings_bp
    from app.routes.trainings import trainings_bp
    from app.routes.whiteboard import whiteboard_bp


    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(coll_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(groups_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(catalog_bp)
    app.register_blueprint(constructor_bp)
    app.register_blueprint(quiz_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(trainings_bp)
    app.register_blueprint(whiteboard_bp)          

    # === МАРШРУТ ДЛЯ ЗАГРУЖЕННЫХ ИЗОБРАЖЕНИЙ ===
    @app.route('/uploads/images/<path:filename>')
    def serve_image(filename):
        upload_folder = os.path.abspath(os.path.join(app.root_path, '..', 'static', 'uploads', 'images'))
        return send_from_directory(upload_folder, filename)

    # === Кастомный фильтр fromjson для Jinja2 ===
    @app.template_filter('fromjson')
    def fromjson_filter(value):
        """Парсит JSON-строку и возвращает Python-объект."""
        if not value:
            return []
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError, ValueError):
            return []

    # Контекстный процессор для подсказок
    from app.utils import load_tooltips
    @app.context_processor
    def inject_tooltips():
        return dict(tooltips=load_tooltips())

    # Контекстный процессор для режима (учитель/ученик)
    @app.context_processor
    def inject_mode():
        from flask_login import current_user
        mode = getattr(current_user, 'current_mode', 'teacher') if current_user.is_authenticated else 'teacher'
        return dict(current_mode=mode)

    return app

@login_manager.user_loader
def load_user(user_id):
    user_data = get_user_by_id(user_id)
    if not user_data:
        return None
    current_mode = user_data.get('current_mode') or 'teacher'
    return User(
        id=user_data['id'],
        email=user_data['email'],
        role=user_data['role'],
        current_mode=current_mode
    )
