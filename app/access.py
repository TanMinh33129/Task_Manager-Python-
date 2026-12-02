"""Kiểm tra quyền truy cập dùng chung."""
from functools import wraps

from flask import abort
from flask_login import current_user, login_required

from .extensions import db
from .models import ProjectMember, Task


def mask_email(email):
    local, _, domain = email.partition('@')
    return f'{local[:2]}***@{domain}' if domain else email


def get_membership(project_id, user_id, status=None):
    stmt = db.select(ProjectMember).where(
        ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
    if status:
        stmt = stmt.where(ProjectMember.status == status)
    return db.session.scalar(stmt)


def require_member(project_id, user):
    """Chỉ thành viên đã chấp nhận mới vào được; người ngoài nhận 404 (không lộ dự án tồn tại)."""
    membership = get_membership(project_id, user.id, 'accepted')
    if membership is None:
        abort(404)
    return membership


def get_accessible_task_or_404(task_id, user):
    """Task cá nhân: chỉ chủ task. Task dự án: mọi thành viên đã chấp nhận."""
    task = db.session.get(Task, task_id)
    if task is None:
        abort(404)
    if task.project_id is None:
        if task.user_id != user.id:
            abort(404)
    elif get_membership(task.project_id, user.id, 'accepted') is None:
        abort(404)
    return task


def admin_required(view):
    """Chỉ quản trị viên; người dùng thường nhận 403."""
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapped
