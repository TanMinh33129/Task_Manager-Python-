from app.extensions import db
from app.models import Task
from tests.conftest import register


def post(c, url, payload):
    return c.post(url, json=payload)


def test_api_requires_login(client):
    r = client.get('/api/v1/tasks')
    assert r.status_code == 401 and 'message' in r.get_json()


def test_task_crud(user_client):
    r = post(user_client, '/api/v1/tasks', {'title': 'A', 'priority': 'high'})
    assert r.status_code == 201
    tid = r.get_json()['id']
    r = user_client.patch(f'/api/v1/tasks/{tid}', json={'status': 'done'})
    assert r.get_json()['status'] == 'done'
    assert len(user_client.get('/api/v1/tasks?status=done').get_json()) == 1
    assert user_client.delete(f'/api/v1/tasks/{tid}').status_code == 200
    assert user_client.get(f'/api/v1/tasks/{tid}').status_code == 404


def test_validation(user_client):
    assert post(user_client, '/api/v1/tasks', {}).status_code == 400
    assert post(user_client, '/api/v1/tasks', {'title': 'x', 'status': 'bogus'}).status_code == 400
    assert post(user_client, '/api/v1/tasks', {'title': 'x', 'deadline': 'abc'}).status_code == 400
    assert user_client.get('/api/v1/tasks?status=bogus').status_code == 400


def test_reorder_moves_between_columns(app, user_client):
    ids = [post(user_client, '/api/v1/tasks', {'title': t}).get_json()['id'] for t in 'abc']
    r = post(user_client, '/api/v1/tasks/reorder', {'status': 'in-progress', 'ids': [ids[2], ids[0]]})
    assert r.get_json()['count'] == 2
    with app.app_context():
        assert db.session.get(Task, ids[2]).position == 1
        assert db.session.get(Task, ids[0]).status == 'in-progress'
        assert db.session.get(Task, ids[1]).status == 'todo'
    assert post(user_client, '/api/v1/tasks/reorder', {'status': 'todo', 'ids': []}).status_code == 400


def test_cannot_touch_other_users_tasks(app, user_client):
    tid = post(user_client, '/api/v1/tasks', {'title': 'secret'}).get_json()['id']
    other = app.test_client()
    register(other, name='B', email='b@test.com')
    assert other.get('/api/v1/tasks').get_json() == []
    assert other.patch(f'/api/v1/tasks/{tid}', json={'title': 'hack'}).status_code == 404
    assert post(other, '/api/v1/tasks/reorder', {'status': 'done', 'ids': [tid]}).status_code == 404


def test_stats(user_client):
    post(user_client, '/api/v1/tasks', {'title': 'a'})
    post(user_client, '/api/v1/tasks', {'title': 'b', 'status': 'done'})
    s = user_client.get('/api/v1/stats').get_json()
    assert s['total'] == 2 and s['done'] == 1 and s['todo'] == 1


def test_weather_proxy(user_client, monkeypatch):
    from app.api import views
    monkeypatch.setattr(views, 'fetch_weather', lambda lat, lon: {'temperature': 30, 'description': 'Nắng', 'code': 0})
    assert user_client.get('/api/v1/weather').get_json()['city']
    monkeypatch.setattr(views, 'fetch_weather', lambda lat, lon: None)
    assert user_client.get('/api/v1/weather').status_code == 503
