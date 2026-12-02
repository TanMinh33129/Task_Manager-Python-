import os

from flask import Flask, flash, has_request_context, jsonify, redirect, request, url_for
from flask_login import current_user
from sqlalchemy import func

from config import config
from .access import mask_email
from .extensions import csrf, db, login_manager, mail, migrate
from .models import STATUSES, ProjectMember
from .timeutil import vn_dt


@login_manager.unauthorized_handler
def unauthorized():
    """API trả JSON 401; trang web chuyển tới trang đăng nhập (kèm ?next=)."""
    if request.path.startswith('/api/'):
        return jsonify(message='Chưa đăng nhập'), 401
    flash(login_manager.login_message, login_manager.login_message_category)
    return redirect(url_for(login_manager.login_view, next=request.path))


def create_app(config_name=None):
    """Application factory (Chương 7)."""
    config_name = config_name or os.getenv('FLASK_CONFIG') or 'default'
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)

    from .main import main as main_blueprint
    from .auth import auth as auth_blueprint
    from .projects import projects as projects_blueprint
    from .api import api as api_blueprint
    app.register_blueprint(main_blueprint)
    app.register_blueprint(auth_blueprint, url_prefix='/auth')
    app.register_blueprint(projects_blueprint, url_prefix='/projects')
    from .admin import admin as admin_blueprint
    app.register_blueprint(api_blueprint, url_prefix='/api/v1')
    app.register_blueprint(admin_blueprint, url_prefix='/admin')

    app.add_template_filter(vn_dt, 'vn_dt')
    app.add_template_filter(mask_email, 'mask_email')

    @app.context_processor
    def inject_globals():
        pending = 0
        if has_request_context() and current_user.is_authenticated:
            pending = db.session.scalar(
                db.select(func.count()).select_from(ProjectMember).where(
                    ProjectMember.user_id == current_user.id, ProjectMember.status == 'pending')) or 0
        return dict(pending_invites=pending, STATUSES=STATUSES)

    from .cli import register_cli
    register_cli(app)

    if app.config.get('AUTO_CREATE_DB'):
        with app.app_context():
            db.create_all()

    return app
