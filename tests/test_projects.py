from app import mailer
from app.extensions import db
from app.models import Task
from tests.conftest import register


def setup3(app):
    cs = []
    for n, e in [('Alice', 'alice@test.com'), ('Bob', 'bob@test.com'), ('Carol', 'carol@test.com')]:
        c = app.test_client()
        register(c, name=n, email=e)
        cs.append(c)
    return cs


def make_project(a):
    a.post('/projects/', data={'name': 'Đồ án', 'description': 'x'})
    return 1


def join(a, b, pid=1, bob_id=2):
    a.post(f'/projects/{pid}/invite', data={'user_id': bob_id})
    b.post(f'/projects/{pid}/accept')


def test_invite_accept_and_shared_tasks(app):
    a, b, c = setup3(app)
    pid = make_project(a)
    a.post(f'/projects/{pid}/invite', data={'user_id': 2})
    assert b.get(f'/projects/{pid}').status_code == 404          # chưa chấp nhận
    assert 'Đồ án' in b.get('/projects/').get_data(as_text=True)  # thấy lời mời
    b.post(f'/projects/{pid}/accept')
    a.post(f'/projects/{pid}/tasks/new', data={'title': 'Viết chương 1', 'priority': 'high'})
    assert 'Viết chương 1' in b.get(f'/projects/{pid}').get_data(as_text=True)
    assert 'Viết chương 1' not in b.get('/').get_data(as_text=True)     # không lẫn vào bảng cá nhân
    assert b.patch('/api/v1/tasks/1', json={'status': 'done'}).status_code == 200
    assert c.get(f'/projects/{pid}').status_code == 404
    assert c.get('/api/v1/tasks/1').status_code == 404
    assert c.post(f'/projects/{pid}/tasks/new', data={'title': 'x'}).status_code == 404


def test_only_owner_invites_and_deletes(app):
    a, b, c = setup3(app)
    pid = make_project(a)
    join(a, b)
    assert b.post(f'/projects/{pid}/invite', data={'user_id': 3}).status_code == 403
    assert b.post(f'/projects/{pid}/delete').status_code == 403
    a.post(f'/projects/{pid}/tasks/new', data={'title': 't'})
    a.post(f'/projects/{pid}/delete')
    with app.app_context():
        assert db.session.get(Task, 1) is None


def test_decline_leave_remove(app):
    a, b, c = setup3(app)
    pid = make_project(a)
    a.post(f'/projects/{pid}/invite', data={'user_id': 2})
    b.post(f'/projects/{pid}/decline')
    assert b.post(f'/projects/{pid}/accept').status_code == 404
    join(a, b)
    assert a.post(f'/projects/{pid}/members/1/remove', follow_redirects=True).status_code == 200  # owner không rời được
    b.post(f'/projects/{pid}/members/2/remove')
    assert b.get(f'/projects/{pid}').status_code == 404


def test_invitation_sends_email(app, monkeypatch):
    a, b, c = setup3(app)
    pid = make_project(a)
    from app.extensions import mail
    with mail.record_messages() as outbox:
        a.post(f'/projects/{pid}/invite', data={'user_id': 2})
    assert len(outbox) == 1 and outbox[0].recipients == ['bob@test.com'] and 'Đồ án' in outbox[0].body
