from datetime import timedelta

from app.extensions import db, mail
from app.models import Task, User
from app.reminders import send_reminders
from app.timeutil import utcnow
from tests.conftest import register


def test_reminder_sends_once(app, user_client):
    with app.app_context():
        uid = db.session.scalar(db.select(User)).id
        db.session.add_all([
            Task(title='Sắp hạn', user_id=uid, deadline=utcnow() + timedelta(hours=3)),
            Task(title='Còn xa', user_id=uid, deadline=utcnow() + timedelta(days=10)),
        ])
        db.session.commit()
        with mail.record_messages() as outbox:
            assert send_reminders() == 1
            assert send_reminders() == 0
        assert len(outbox) == 1
        assert 'Sắp hạn' in outbox[0].body and 'Còn xa' not in outbox[0].body


def test_changing_deadline_rearms_reminder(app, user_client):
    user_client.post('/tasks/new', data={'title': 'a', 'priority': 'low', 'category': 0})
    with app.app_context():
        db.session.get(Task, 1).reminder_sent = True
        db.session.commit()
    user_client.post('/tasks/1/edit', data={'title': 'a', 'description': '', 'status': 'todo',
                                            'priority': 'low', 'category': 0, 'deadline': '2030-01-01T10:00'})
    with app.app_context():
        assert db.session.get(Task, 1).reminder_sent is False
