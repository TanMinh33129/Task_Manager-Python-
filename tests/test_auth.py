from app.extensions import db
from app.models import Category, User
from tests.conftest import login, register

def test_register_creates_user_and_default_categories(app, client):
    r = register(client)
    assert r.status_code == 200 and 'Đăng ký thành công' in r.get_data(as_text=True)
    with app.app_context():
        u = db.session.scalar(db.select(User))
        assert u.email == 'user@test.com' and u.password_hash != 'secret123'
        assert db.session.scalar(db.select(db.func.count()).select_from(Category)) == 4


def test_duplicate_email_rejected(client):
    register(client)
    client.post('/auth/logout')
    r = register(client, email='USER@test.com')
    assert 'đã được sử dụng' in r.get_data(as_text=True)


def test_password_mismatch_and_short(client):
    r = client.post('/auth/register', data={'name': 'A', 'email': 'a@b.com', 'password': '123',
                                            'password2': '124'})
    html = r.get_data(as_text=True)
    assert 'từ 6 đến 128' in html and 'giống nhau' in html


def test_login_logout_flow(client):
    register(client)
    client.post('/auth/logout')
    assert login(client, password='wrong').status_code == 200
    r = client.get('/')
    assert r.status_code == 302 and '/auth/login' in r.headers['Location']
    login(client)
    assert client.get('/').status_code == 200


def test_login_next_is_local_only(client):
    register(client)
    client.post('/auth/logout')
    r = client.post('/auth/login?next=//evil.com', data={'email': 'user@test.com', 'password': 'secret123'})
    assert r.headers['Location'] == '/'
    client.post('/auth/logout')
    r = client.post('/auth/login?next=/projects/', data={'email': 'user@test.com', 'password': 'secret123'})
    assert r.headers['Location'] == '/projects/'


def test_logout_requires_post(client):
    register(client)
    assert client.get('/auth/logout').status_code == 405
