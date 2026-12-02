import io
import json

from app.extensions import db
from app.models import User
from tests.conftest import register


def add_task(c, title='Học Flask'):
    c.post('/tasks/new', data={'title': title, 'priority': 'high', 'category': 0})


def make_admin(app, email):
    with app.app_context():
        db.session.scalar(db.select(User).where(User.email == email)).role = 'admin'
        db.session.commit()


def test_users_page_masks_email(app, user_client):
    html = user_client.get('/users').get_data(as_text=True)
    assert 'us***@test.com' in html and 'user@test.com' not in html


def test_stats_and_exports(user_client):
    add_task(user_client)
    assert 'Thống kê' in user_client.get('/stats').get_data(as_text=True)
    data = json.loads(user_client.get('/stats/export/json').data)
    assert data['count'] == 1 and data['tasks'][0]['title'] == 'Học Flask'
    x = user_client.get('/stats/export/xlsx')
    assert x.data[:2] == b'PK' and 'attachment' in x.headers['Content-Disposition']
    assert user_client.get('/stats/export/pdf').data[:4] == b'%PDF'
    assert user_client.get('/stats/export/csv').status_code == 404


def test_export_only_contains_own_data(app, user_client):
    add_task(user_client, 'Của tôi')
    other = app.test_client()
    register(other, name='B', email='b@test.com')
    add_task(other, 'Của B')
    data = json.loads(other.get('/stats/export/json').data)
    assert [t['title'] for t in data['tasks']] == ['Của B']


def test_admin_area_forbidden_for_normal_user(user_client):
    assert user_client.get('/admin/').status_code == 403
    assert user_client.get('/admin/users/1').status_code == 403
    assert user_client.post('/admin/users/1/role', data={'role': 'admin'}).status_code == 403


def test_admin_views_tasks_and_changes_role(app, user_client):
    other = app.test_client()
    register(other, name='B', email='b@test.com')
    add_task(other, 'Việc của B')
    make_admin(app, 'user@test.com')
    assert 'Việc của B' in user_client.get('/admin/users/2').get_data(as_text=True)
    assert user_client.get('/admin/users/2/export/pdf').data[:4] == b'%PDF'
    user_client.post('/admin/users/2/role', data={'role': 'admin'})
    assert other.get('/admin/').status_code == 200
    # không tự hạ quyền mình, không nhận role lạ
    user_client.post('/admin/users/1/role', data={'role': 'user'})
    assert user_client.get('/admin/').status_code == 200
    assert user_client.post('/admin/users/2/role', data={'role': 'root'}).status_code == 400


def test_admin_email_config_does_not_grant_admin(app):
    app.config['ADMIN_EMAIL'] = 'boss@test.com'
    c = app.test_client()
    register(c, name='Boss', email='boss@test.com')
    assert c.get('/admin/').status_code in (403, 404)


def test_users_list_is_paginated(app):
    c = app.test_client()
    register(c, name='A', email='a@test.com')
    with app.app_context():
        for i in range(14):
            u = User(name=f'U{i}', email=f'u{i}@test.com')
            u.set_password('Password123')
            db.session.add(u)
        db.session.commit()
    assert 'page=2' in c.get('/users').get_data(as_text=True)
    assert c.get('/users?page=2').status_code == 200