from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from ..access import get_accessible_task_or_404
from ..boards import (board_columns, category_choices, create_quick_task, flash_form_errors,
                      task_stats)
from ..extensions import db
from ..models import Category, Tag, Task
from ..reminders import send_reminders
from ..timeutil import utc_to_vn, vn_to_utc
from . import main
from .forms import CategoryForm, ProfileForm, QuickTaskForm, TagForm, TaskForm


def _user_categories():
    return db.session.scalars(
        db.select(Category).where(Category.user_id == current_user.id).order_by(Category.id)).all()


def _user_tags():
    return db.session.scalars(
        db.select(Tag).where(Tag.user_id == current_user.id).order_by(Tag.name)).all()


# ------------------------------------------------------------------ Bảng công việc cá nhân
@main.route('/')
@login_required
def index():
    q = request.args.get('q', '').strip()
    category_id = request.args.get('category', type=int)
    stmt = (db.select(Task)
            .where(Task.user_id == current_user.id, Task.project_id.is_(None))
            .order_by(Task.position, Task.id))
    if q:
        like = f'%{q}%'
        stmt = stmt.where(or_(Task.title.ilike(like), Task.description.ilike(like)))
    if category_id:
        stmt = stmt.where(Task.category_id == category_id)
    tasks = db.session.scalars(stmt).all()

    form = QuickTaskForm()
    form.category.choices = category_choices(current_user)
    return render_template('tasks/board.html', form=form, columns=board_columns(tasks),
                           stats=task_stats(tasks), categories=_user_categories(),
                           q=q, category_id=category_id)


@main.route('/tasks/new', methods=['POST'])
@login_required
def create_task():
    form = QuickTaskForm()
    form.category.choices = category_choices(current_user)
    if form.validate_on_submit():
        create_quick_task(form, current_user)
        flash('Đã thêm công việc.', 'success')
    else:
        flash_form_errors(form)
    return redirect(url_for('main.index'))


def _task_form_data(task):
    return {
        'title': task.title,
        'description': task.description,
        'status': task.status,
        'priority': task.priority,
        'deadline': utc_to_vn(task.deadline),
        'category': task.category_id or 0,
        'tags': [t.id for t in task.tags],
    }


@main.route('/tasks/<int:task_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_task(task_id):
    task = get_accessible_task_or_404(task_id, current_user)
    personal = task.project_id is None
    form = TaskForm(data=_task_form_data(task))
    if personal:
        form.category.choices = category_choices(current_user)
        form.tags.choices = [(t.id, t.name) for t in _user_tags()]
    else:  # task dự án nhóm không dùng danh mục/tag cá nhân
        del form.category
        del form.tags

    if form.validate_on_submit():
        new_deadline = vn_to_utc(form.deadline.data)
        if new_deadline != task.deadline:
            task.reminder_sent = False        # đổi hạn thì cho phép nhắc lại
        task.title = form.title.data.strip()
        task.description = (form.description.data or '').strip()
        task.status = form.status.data
        task.priority = form.priority.data
        task.deadline = new_deadline
        if personal:
            task.category_id = form.category.data or None
            ids = form.tags.data or []
            task.tags = db.session.scalars(
                db.select(Tag).where(Tag.user_id == current_user.id, Tag.id.in_(ids))).all() if ids else []
        db.session.commit()
        flash('Đã lưu thay đổi.', 'success')
        return _back_to_board(task)
    return render_template('tasks/edit.html', form=form, task=task, personal=personal)


@main.route('/tasks/<int:task_id>/delete', methods=['POST'])
@login_required
def delete_task(task_id):
    task = get_accessible_task_or_404(task_id, current_user)
    db.session.delete(task)
    db.session.commit()
    flash('Đã xóa công việc.', 'info')
    return _back_to_board(task)


def _back_to_board(task):
    if task.project_id is not None:
        return redirect(url_for('projects.detail', project_id=task.project_id))
    return redirect(url_for('main.index'))


# ------------------------------------------------------------------ Danh mục và Tag
@main.route('/organize')
@login_required
def organize():
    return render_template('organize.html', category_form=CategoryForm(), tag_form=TagForm(),
                           categories=_user_categories(), tags=_user_tags())


@main.route('/categories', methods=['POST'])
@login_required
def add_category():
    form = CategoryForm()
    if form.validate_on_submit():
        name = form.name.data.strip()
        exists = db.session.scalar(db.select(Category).where(
            Category.user_id == current_user.id, Category.name == name))
        if exists:
            flash('Danh mục đã tồn tại.', 'warning')
        else:
            db.session.add(Category(name=name, color=form.color.data, user_id=current_user.id))
            db.session.commit()
            flash('Đã thêm danh mục.', 'success')
    else:
        flash_form_errors(form)
    return redirect(url_for('main.organize'))


@main.route('/categories/<int:category_id>/delete', methods=['POST'])
@login_required
def delete_category(category_id):
    category = db.session.get(Category, category_id)
    if category is None or category.user_id != current_user.id:
        abort(404)
    db.session.delete(category)      # task thuộc danh mục được giữ lại, category -> NULL
    db.session.commit()
    flash('Đã xóa danh mục.', 'info')
    return redirect(url_for('main.organize'))


@main.route('/tags', methods=['POST'])
@login_required
def add_tag():
    form = TagForm()
    if form.validate_on_submit():
        name = form.tag_name.data.strip()
        exists = db.session.scalar(db.select(Tag).where(
            Tag.user_id == current_user.id, Tag.name == name))
        if exists:
            flash('Tag đã tồn tại.', 'warning')
        else:
            db.session.add(Tag(name=name, user_id=current_user.id))
            db.session.commit()
            flash('Đã thêm tag.', 'success')
    else:
        flash_form_errors(form)
    return redirect(url_for('main.organize'))


@main.route('/tags/<int:tag_id>/delete', methods=['POST'])
@login_required
def delete_tag(tag_id):
    tag = db.session.get(Tag, tag_id)
    if tag is None or tag.user_id != current_user.id:
        abort(404)
    db.session.delete(tag)
    db.session.commit()
    flash('Đã xóa tag.', 'info')
    return redirect(url_for('main.organize'))


# ------------------------------------------------------------------ Hồ sơ
@main.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm(data={'name': current_user.name})
    if form.validate_on_submit():
        if form.new_password.data:
            if not current_user.verify_password(form.current_password.data or ''):
                form.current_password.errors.append('Mật khẩu hiện tại không đúng')
                return render_template('profile.html', form=form)
            current_user.set_password(form.new_password.data)
        current_user.name = form.name.data.strip()
        db.session.commit()
        flash('Đã cập nhật hồ sơ.', 'success')
        return redirect(url_for('main.profile'))
    return render_template('profile.html', form=form)


@main.route('/profile/reminders', methods=['POST'])
@login_required
def send_my_reminders():
    """Gửi ngay email nhắc deadline cho chính mình (để thử cấu hình email)."""
    from flask import current_app
    if not current_app.config['MAIL_ENABLED']:
        flash('Chưa bật gửi email (MAIL_ENABLED=false trong .env).', 'warning')
    else:
        count = send_reminders(user=current_user, include_sent=True)
        if count:
            flash('Đã gửi email nhắc nhở. Hãy kiểm tra hộp thư.', 'success')
        else:
            flash('Không có công việc nào sắp đến hạn để nhắc.', 'info')
    return redirect(url_for('main.profile'))


# ------------------------------------------------------------------ Danh sách người dùng
@main.route('/users')
@login_required
def users():
    """Bảng người dùng của hệ thống (email được che bớt)."""
    from sqlalchemy import func
    from ..models import ProjectMember, User
    q = request.args.get('q', '').strip()
    stmt = db.select(User).order_by(User.id)
    if q:
        stmt = stmt.where(or_(User.name.ilike(f'%{q}%'), User.email.ilike(f'%{q}%')))
    page = db.paginate(stmt, page=request.args.get('page', 1, type=int), per_page=10, error_out=False)
    people = page.items
    counts = dict(db.session.execute(
        db.select(ProjectMember.user_id, func.count()).where(ProjectMember.status == 'accepted')
        .group_by(ProjectMember.user_id)).all())
    return render_template('users.html', people=people, pagination=page, project_counts=counts, q=q)


# ------------------------------------------------------------------ Thống kê và xuất dữ liệu
@main.route('/stats')
@login_required
def stats():
    from ..stats import summarize, tasks_of
    return render_template('stats.html', s=summarize(tasks_of(current_user)), export_base='main.export_my_tasks')


@main.route('/stats/export/<fmt>')
@login_required
def export_my_tasks(fmt):
    from ..stats import tasks_of
    from .exporting import export_response
    return export_response(fmt, tasks_of(current_user), current_user.name)
