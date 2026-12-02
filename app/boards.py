"""Hàm hỗ trợ bảng Kanban: gom cột, thống kê, tạo task nhanh."""
from flask import flash
from sqlalchemy import func

from .extensions import db
from .models import STATUSES, Category, Task
from .timeutil import utcnow, vn_to_utc


def board_columns(tasks):
    return [{'key': key, 'label': label, 'tasks': [t for t in tasks if t.status == key]}
            for key, label in STATUSES]


def task_stats(tasks):
    now = utcnow()
    return {
        'total': len(tasks),
        'todo': sum(1 for t in tasks if t.status == 'todo'),
        'in_progress': sum(1 for t in tasks if t.status == 'in-progress'),
        'done': sum(1 for t in tasks if t.status == 'done'),
        'overdue': sum(1 for t in tasks if t.deadline and t.status != 'done' and t.deadline < now),
    }


def category_choices(user):
    cats = db.session.scalars(
        db.select(Category).where(Category.user_id == user.id).order_by(Category.id)).all()
    return [(0, '— Không —')] + [(c.id, c.name) for c in cats]


def next_position(user, project=None):
    if project is not None:
        scope = Task.project_id == project.id
    else:
        scope = (Task.user_id == user.id) & Task.project_id.is_(None)
    current = db.session.scalar(db.select(func.max(Task.position)).where(scope)) or 0
    return current + 1


def create_quick_task(form, user, project=None):
    """Tạo task từ QuickTaskForm đã hợp lệ. Dự án nhóm không có danh mục/tag cá nhân."""
    category_field = getattr(form, 'category', None)
    task = Task(
        title=form.title.data.strip(),
        priority=form.priority.data,
        deadline=vn_to_utc(form.deadline.data),
        category_id=(category_field.data or None) if category_field is not None else None,
        user_id=user.id,
        project_id=project.id if project is not None else None,
        position=next_position(user, project),
    )
    db.session.add(task)
    db.session.commit()
    return task


def flash_form_errors(form):
    for name, errors in form.errors.items():
        field = getattr(form, name, None)
        label = field.label.text if field is not None and hasattr(field, 'label') else name
        for error in errors:
            flash(f'{label}: {error}', 'danger')
