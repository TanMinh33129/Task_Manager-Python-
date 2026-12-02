from datetime import timedelta

from app.extensions import db
from app.models import Task
from app.timeutil import utcnow
from tests.conftest import register


def add(client, title='Học Flask', **extra):
    data = {'title': title, 'priority': 'high', 'category': 0}
    data.update(extra)
    return client.post('/tasks/new', data=data, follow_redirects=True)


def test_create_and_show_task(user_client):
    r = add(user_client)
    assert 'Đã thêm công việc' in r.get_data(as_text=True) and 'Học Flask' in r.get_data(as_text=True)


def test_empty_title_rejected(app, user_client):
    r = add(user_client, title='')
    assert 'Hãy nhập tiêu đề' in r.get_data(as_text=True)
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count()).select_from(Task)) == 0


def test_deadline_stored_as_utc(app, user_client):
    add(user_client, deadline='2030-01-01T07:00')
    with app.app_context():
        t = db.session.scalar(db.select(Task))
        assert t.deadline.hour == 0 and t.deadline.day == 1   # 07:00 VN = 00:00 UTC


def test_edit_and_delete(app, user_client):
    add(user_client)
    r = user_client.post('/tasks/1/edit', data={'title': 'Đã đổi', 'description': '', 'status': 'done',
                                                 'priority': 'low', 'category': 0}, follow_redirects=True)
    assert 'Đã lưu thay đổi' in r.get_data(as_text=True)
    with app.app_context():
        t = db.session.get(Task, 1)
        assert t.title == 'Đã đổi' and t.status == 'done'
    user_client.post('/tasks/1/delete')
    with app.app_context():
        assert db.session.get(Task, 1) is None


def test_users_isolated(app, user_client):
    add(user_client)
    other = app.test_client()
    register(other, name='B', email='b@test.com')
    assert 'Học Flask' not in other.get('/').get_data(as_text=True)
    assert other.get('/tasks/1/edit').status_code == 404
    assert other.post('/tasks/1/delete').status_code == 404


def test_search(user_client):
    add(user_client, 'Học Docker')
    add(user_client, 'Nấu ăn')
    html = user_client.get('/?q=Docker').get_data(as_text=True)
    assert 'Học Docker' in html and 'Nấu ăn' not in html


def test_categories_and_tags(app, user_client):
    user_client.post('/categories', data={'name': 'Game', 'color': '#123456'})
    user_client.post('/tags', data={'tag_name': 'urgent'})
    html = user_client.get('/organize').get_data(as_text=True)
    assert 'Game' in html and '#urgent' in html
    user_client.post('/tags', data={'tag_name': 'urgent'}, follow_redirects=True)
    user_client.post('/categories/1/delete')


def test_profile_change_password(app, user_client):
    r = user_client.post('/profile', data={'name': 'Tân', 'current_password': 'nope',
                                           'new_password': 'newpass1', 'new_password2': 'newpass1'})
    assert 'không đúng' in r.get_data(as_text=True)
    user_client.post('/profile', data={'name': 'Tân', 'current_password': 'secret123',
                                       'new_password': 'newpass1', 'new_password2': 'newpass1'})
    user_client.post('/auth/logout')
    r = user_client.post('/auth/login', data={'email': 'user@test.com', 'password': 'newpass1'})
    assert r.status_code == 302
