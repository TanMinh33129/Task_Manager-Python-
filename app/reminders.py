"""Nhắc deadline qua email: mỗi người dùng nhận 1 email gộp các task sắp/đã quá hạn."""
from collections import defaultdict
from datetime import timedelta

from flask import current_app
from sqlalchemy.orm import joinedload

from .extensions import db
from .mailer import send_email
from .models import Task
from .timeutil import utcnow


def send_reminders(hours_ahead=None, user=None, include_sent=False):
    """Trả về số email đã gửi. include_sent=True: gửi cả task đã nhắc trước đó (không đánh dấu lại)."""
    hours = hours_ahead if hours_ahead is not None else current_app.config['REMINDER_HOURS']
    stmt = (
        db.select(Task)
        .where(Task.status != 'done', Task.deadline.is_not(None),
               Task.deadline <= utcnow() + timedelta(hours=hours))
        .options(joinedload(Task.user))
        .order_by(Task.deadline)
    )
    if not include_sent:
        stmt = stmt.where(Task.reminder_sent.is_(False))
    if user is not None:
        stmt = stmt.where(Task.user_id == user.id)

    by_user = defaultdict(list)
    for task in db.session.scalars(stmt).all():
        by_user[task.user].append(task)

    sent = 0
    for owner, items in by_user.items():
        try:
            result = send_email(owner.email, 'Nhắc nhở deadline', 'mail/reminder', sync=True,
                                user=owner, tasks=items, base_url=current_app.config['BASE_URL'])
        except Exception:
            current_app.logger.exception('Gửi nhắc nhở thất bại cho %s', owner.email)
            continue
        if result is None:      # email đang tắt
            continue
        if not include_sent:
            for task in items:
                task.reminder_sent = True
            db.session.commit()
        sent += 1
    return sent
