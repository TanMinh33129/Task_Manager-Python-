"""Khu vực quản trị: xem task của từng người dùng và phân quyền."""
from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func

from ..access import admin_required
from ..extensions import db
from ..main.exporting import export_response
from ..models import ROLES, STATUSES, Task, User
from ..stats import summarize, tasks_of, to_rows
from . import admin


@admin.route('/')
@admin_required
def users():
    q = request.args.get('q', '').strip()
    stmt = db.select(User).order_by(User.id)
    if q:
        stmt = stmt.where(User.name.ilike(f'%{q}%') | User.email.ilike(f'%{q}%'))
    page = db.paginate(stmt, page=request.args.get('page', 1, type=int), per_page=10, error_out=False)
    people = page.items
    counts = dict(db.session.execute(db.select(Task.user_id, func.count()).group_by(Task.user_id)).all())

    # Số liệu toàn hệ thống cho biểu đồ
    by_status = dict(db.session.execute(db.select(Task.status, func.count()).group_by(Task.status)).all())
    by_role = dict(db.session.execute(db.select(User.role, func.count()).group_by(User.role)).all())
    top = db.session.execute(
        db.select(User.name, func.count(Task.id)).join(Task, Task.user_id == User.id)
        .group_by(User.id, User.name).order_by(func.count(Task.id).desc()).limit(5)).all()
    overview = {
        'status': [(label, by_status.get(k, 0)) for k, label in STATUSES],
        'role': [(label, by_role.get(k, 0)) for k, label in ROLES],
        'top': [(name, n) for name, n in top],
        'total_users': sum(by_role.values()),
        'total_tasks': sum(by_status.values()),
    }
    return render_template('admin/users.html', people=people, pagination=page, task_counts=counts,
                           roles=ROLES, q=q, overview=overview)


@admin.route('/users/<int:user_id>')
@admin_required
def user_tasks(user_id):
    person = db.get_or_404(User, user_id)
    tasks = tasks_of(person)
    return render_template('admin/user_tasks.html', person=person, rows=to_rows(tasks), s=summarize(tasks))


@admin.route('/users/<int:user_id>/export/<fmt>')
@admin_required
def export_user_tasks(user_id, fmt):
    person = db.get_or_404(User, user_id)
    return export_response(fmt, tasks_of(person), person.name)


@admin.route('/users/<int:user_id>/role', methods=['POST'])
@admin_required
def set_role(user_id):
    person = db.get_or_404(User, user_id)
    role = request.form.get('role')
    if role not in dict(ROLES):
        abort(400)
    if person.id == current_user.id and role != 'admin':
        flash('Bạn không thể tự hạ quyền của chính mình.', 'danger')
    else:
        person.role = role
        db.session.commit()
        flash(f'Đã đổi quyền của {person.name}.', 'success')
    return redirect(url_for('admin.users'))