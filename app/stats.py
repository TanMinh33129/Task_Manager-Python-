"""Gom dữ liệu task của một người dùng để thống kê và xuất file."""
from collections import Counter

from sqlalchemy import or_
from sqlalchemy.orm import joinedload

from .extensions import db
from .models import PRIORITIES, STATUSES, ProjectMember, Task
from .timeutil import vn_dt


def tasks_of(user):
    """Task cá nhân của user + mọi task trong các dự án user đã tham gia."""
    projects = db.select(ProjectMember.project_id).where(
        ProjectMember.user_id == user.id, ProjectMember.status == 'accepted')
    stmt = (db.select(Task)
            .where(or_((Task.user_id == user.id) & Task.project_id.is_(None),
                       Task.project_id.in_(projects)))
            .options(joinedload(Task.category), joinedload(Task.project), joinedload(Task.user))
            .order_by(Task.id))
    return db.session.scalars(stmt).unique().all()


def to_rows(tasks):
    """Danh sách dict thuần (dùng chung cho Excel/JSON/PDF)."""
    status = dict(STATUSES)
    priority = dict(PRIORITIES)
    return [{
        'id': t.id,
        'title': t.title,
        'description': t.description or '',
        'project': t.project.name if t.project else 'Cá nhân',
        'status': status.get(t.status, t.status),
        'priority': priority.get(t.priority, t.priority),
        'category': t.category.name if t.category else '',
        'tags': ', '.join(tag.name for tag in t.tags),
        'deadline': vn_dt(t.deadline) if t.deadline else '',
        'overdue': 'Có' if t.is_overdue else '',
        'creator': t.user.name if t.user else '',
    } for t in tasks]


def summarize(tasks):
    status = Counter(t.status for t in tasks)
    prio = Counter(t.priority for t in tasks)
    total = len(tasks)
    done = status.get('done', 0)
    return {
        'total': total,
        'overdue': sum(1 for t in tasks if t.is_overdue),
        'done_percent': round(done * 100 / total) if total else 0,
        'by_status': [(label, status.get(k, 0)) for k, label in STATUSES],
        'by_priority': [(label, prio.get(k, 0)) for k, label in PRIORITIES],
        'by_project': sorted(Counter(t.project.name if t.project else 'Cá nhân' for t in tasks).items()),
        'by_category': sorted(Counter(t.category.name for t in tasks if t.category).items()),
    }
