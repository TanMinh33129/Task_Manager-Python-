from flask import abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func, or_

from ..access import get_membership, mask_email, require_member
from ..boards import board_columns, create_quick_task, flash_form_errors, task_stats
from ..extensions import db
from ..mailer import send_email
from ..main.forms import QuickTaskForm
from ..models import Project, ProjectMember, Task, User
from . import projects
from .forms import InviteForm, ProjectForm


def _invitable_choices(project):
    taken = db.select(ProjectMember.user_id).where(ProjectMember.project_id == project.id)
    users = db.session.scalars(
        db.select(User).where(User.id.not_in(taken)).order_by(User.name, User.id)).all()
    return [(u.id, f'{u.name} ({mask_email(u.email)})') for u in users]


@projects.route('/', methods=['GET', 'POST'])
@login_required
def index():
    form = ProjectForm()
    if form.validate_on_submit():
        project = Project(name=form.name.data.strip(), description=(form.description.data or '').strip(),
                          owner_id=current_user.id)
        project.members = [ProjectMember(user_id=current_user.id, role='owner', status='accepted')]
        db.session.add(project)
        db.session.commit()
        flash('Đã tạo dự án.', 'success')
        return redirect(url_for('projects.detail', project_id=project.id))

    rows = db.session.execute(
        db.select(Project, ProjectMember.role)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == current_user.id, ProjectMember.status == 'accepted')
        .order_by(Project.id)).all()
    counts = dict(db.session.execute(
        db.select(ProjectMember.project_id, func.count())
        .where(ProjectMember.project_id.in_([p.id for p, _ in rows]), ProjectMember.status == 'accepted')
        .group_by(ProjectMember.project_id)).all()) if rows else {}
    invitations = db.session.scalars(
        db.select(ProjectMember)
        .where(ProjectMember.user_id == current_user.id, ProjectMember.status == 'pending')
        .order_by(ProjectMember.id.desc())).all()
    return render_template('projects/list.html', form=form, rows=rows, counts=counts,
                           invitations=invitations)


@projects.route('/<int:project_id>')
@login_required
def detail(project_id):
    me = require_member(project_id, current_user)
    project = db.get_or_404(Project, project_id)

    q = request.args.get('q', '').strip()
    stmt = db.select(Task).where(Task.project_id == project_id).order_by(Task.position, Task.id)
    if q:
        like = f'%{q}%'
        stmt = stmt.where(or_(Task.title.ilike(like), Task.description.ilike(like)))
    tasks = db.session.scalars(stmt).all()

    members = db.session.scalars(
        db.select(ProjectMember).where(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.id)).all()

    form = QuickTaskForm()
    del form.category              # task dự án không dùng danh mục cá nhân
    invite_form = None
    if me.role == 'owner':
        invite_form = InviteForm()
        invite_form.user_id.choices = _invitable_choices(project)

    return render_template('projects/detail.html', project=project, my_role=me.role, members=members,
                           form=form, invite_form=invite_form, columns=board_columns(tasks),
                           stats=task_stats(tasks), q=q)


@projects.route('/<int:project_id>/tasks/new', methods=['POST'])
@login_required
def create_task(project_id):
    require_member(project_id, current_user)
    project = db.get_or_404(Project, project_id)
    form = QuickTaskForm()
    del form.category
    if form.validate_on_submit():
        create_quick_task(form, current_user, project)
        flash('Đã thêm công việc vào dự án.', 'success')
    else:
        flash_form_errors(form)
    return redirect(url_for('projects.detail', project_id=project_id))


@projects.route('/<int:project_id>/invite', methods=['POST'])
@login_required
def invite(project_id):
    me = require_member(project_id, current_user)
    if me.role != 'owner':
        abort(403)
    project = db.get_or_404(Project, project_id)
    form = InviteForm()
    form.user_id.choices = _invitable_choices(project)
    if form.validate_on_submit():
        target = db.session.get(User, form.user_id.data)
        db.session.add(ProjectMember(project_id=project_id, user_id=target.id, role='member',
                                     status='pending', invited_by_id=current_user.id))
        db.session.commit()
        send_email(target.email, f'Lời mời tham gia dự án "{project.name}"', 'mail/invitation',
                   user=target, project=project, inviter=current_user,
                   base_url=current_app.config['BASE_URL'])
        flash(f'Đã gửi lời mời tới {target.name}.', 'success')
    else:
        flash('Không thể mời người này (đã là thành viên, đã được mời, hoặc không tồn tại).', 'warning')
    return redirect(url_for('projects.detail', project_id=project_id))


@projects.route('/<int:project_id>/accept', methods=['POST'])
@login_required
def accept(project_id):
    membership = get_membership(project_id, current_user.id, 'pending')
    if membership is None:
        abort(404)
    membership.status = 'accepted'
    db.session.commit()
    flash('Bạn đã tham gia dự án.', 'success')
    return redirect(url_for('projects.detail', project_id=project_id))


@projects.route('/<int:project_id>/decline', methods=['POST'])
@login_required
def decline(project_id):
    membership = get_membership(project_id, current_user.id, 'pending')
    if membership is None:
        abort(404)
    db.session.delete(membership)
    db.session.commit()
    flash('Đã từ chối lời mời.', 'info')
    return redirect(url_for('projects.index'))


@projects.route('/<int:project_id>/members/<int:user_id>/remove', methods=['POST'])
@login_required
def remove_member(project_id, user_id):
    """Tự rời dự án, hoặc chủ dự án gỡ thành viên / thu hồi lời mời."""
    me = require_member(project_id, current_user)
    if user_id == current_user.id:
        if me.role == 'owner':
            flash('Chủ dự án không thể rời đi; hãy xóa dự án nếu không cần nữa.', 'danger')
            return redirect(url_for('projects.detail', project_id=project_id))
        db.session.delete(me)
        db.session.commit()
        flash('Bạn đã rời dự án.', 'info')
        return redirect(url_for('projects.index'))
    if me.role != 'owner':
        abort(403)
    target = get_membership(project_id, user_id)
    if target is None:
        abort(404)
    db.session.delete(target)
    db.session.commit()
    flash('Đã cập nhật danh sách thành viên.', 'info')
    return redirect(url_for('projects.detail', project_id=project_id))


@projects.route('/<int:project_id>/delete', methods=['POST'])
@login_required
def delete(project_id):
    me = require_member(project_id, current_user)
    if me.role != 'owner':
        abort(403)
    db.session.delete(db.get_or_404(Project, project_id))   # kéo theo thành viên và task
    db.session.commit()
    flash('Đã xóa dự án.', 'info')
    return redirect(url_for('projects.index'))
