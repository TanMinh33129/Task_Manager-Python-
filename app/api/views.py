"""REST API JSON (/api/v1). Xác thực bằng phiên đăng nhập; thao tác ghi cần header X-CSRFToken."""
from datetime import datetime

from flask import current_app, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import func, or_

from ..access import get_accessible_task_or_404, require_member
from ..boards import next_position, task_stats
from ..extensions import db
from ..models import PRIORITY_KEYS, STATUS_KEYS, Project, Task
from ..services.weather import fetch_weather
from ..timeutil import to_naive_utc
from . import api


def bad_request(message):
    return jsonify(message=message), 400


def parse_deadline(value):
    if value in (None, ''):
        return None
    try:
        return to_naive_utc(datetime.fromisoformat(str(value).replace('Z', '+00:00')))
    except ValueError:
        raise ValueError('deadline không hợp lệ (cần định dạng ISO 8601)')


def clean_task_payload(data, creating=False):
    """Kiểm tra dữ liệu JSON; ném ValueError kèm thông báo nếu sai."""
    clean = {}
    if 'title' in data:
        title = str(data['title']).strip()
        if not 1 <= len(title) <= 200:
            raise ValueError('title phải dài từ 1 đến 200 ký tự')
        clean['title'] = title
    elif creating:
        raise ValueError('Thiếu title')
    if 'description' in data:
        clean['description'] = str(data['description'] or '')[:2000]
    if 'status' in data:
        if data['status'] not in STATUS_KEYS:
            raise ValueError('status phải là một trong: ' + ', '.join(STATUS_KEYS))
        clean['status'] = data['status']
    if 'priority' in data:
        if data['priority'] not in PRIORITY_KEYS:
            raise ValueError('priority phải là một trong: ' + ', '.join(PRIORITY_KEYS))
        clean['priority'] = data['priority']
    if 'deadline' in data:
        clean['deadline'] = parse_deadline(data['deadline'])
    return clean


# ------------------------------------------------------------------ Tasks
@api.get('/tasks')
@login_required
def list_tasks():
    """Không truyền ?project= -> task cá nhân. Có ?project=<id> -> task của dự án (cần là thành viên)."""
    project_id = request.args.get('project', type=int)
    stmt = db.select(Task).order_by(Task.position, Task.id)
    if project_id:
        require_member(project_id, current_user)
        stmt = stmt.where(Task.project_id == project_id)
    else:
        stmt = stmt.where(Task.user_id == current_user.id, Task.project_id.is_(None))
    status = request.args.get('status')
    if status:
        if status not in STATUS_KEYS:
            return bad_request('status không hợp lệ')
        stmt = stmt.where(Task.status == status)
    q = request.args.get('q', '').strip()
    if q:
        like = f'%{q}%'
        stmt = stmt.where(or_(Task.title.ilike(like), Task.description.ilike(like)))
    per_page = min(max(request.args.get('per_page', 50, type=int), 1), 200)
    page = db.paginate(stmt, page=request.args.get('page', 1, type=int), per_page=per_page, error_out=False)
    resp = jsonify([t.to_dict() for t in page.items])
    resp.headers['X-Total-Count'] = str(page.total)
    resp.headers['X-Page'] = str(page.page)
    resp.headers['X-Pages'] = str(page.pages)
    return resp


@api.post('/tasks')
@login_required
def create_task():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return bad_request('Cần gửi JSON object')
    try:
        clean = clean_task_payload(data, creating=True)
    except ValueError as e:
        return bad_request(str(e))
    project = None
    if data.get('project_id'):
        require_member(int(data['project_id']), current_user)
        project = db.get_or_404(Project, int(data['project_id']))
    task = Task(user_id=current_user.id, project_id=project.id if project else None,
                position=next_position(current_user, project), **clean)
    db.session.add(task)
    db.session.commit()
    return jsonify(task.to_dict()), 201


# Phải khai báo TRƯỚC "/tasks/<int:task_id>" cho dễ đọc (không xung đột vì <int:>)
@api.post('/tasks/reorder')
@login_required
def reorder_tasks():
    """Kéo thả Kanban: nhận {"status": "...", "ids": [...]} = thứ tự mới của một cột."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return bad_request('Cần gửi JSON object')
    status, ids = data.get('status'), data.get('ids')
    if status not in STATUS_KEYS:
        return bad_request('status không hợp lệ')
    if not isinstance(ids, list) or not ids or not all(isinstance(i, int) for i in ids):
        return bad_request('ids phải là danh sách số nguyên, không rỗng')
    ids = list(dict.fromkeys(ids))        # bỏ trùng, giữ thứ tự
    tasks = [get_accessible_task_or_404(i, current_user) for i in ids]
    if len({t.project_id for t in tasks}) > 1:
        return bad_request('Không được trộn task cá nhân và task dự án')
    for position, task in enumerate(tasks, start=1):
        task.status = status
        task.position = position
    db.session.commit()
    return jsonify(ok=True, count=len(tasks))


@api.get('/tasks/<int:task_id>')
@login_required
def get_task(task_id):
    return jsonify(get_accessible_task_or_404(task_id, current_user).to_dict())


@api.patch('/tasks/<int:task_id>')
@login_required
def update_task(task_id):
    task = get_accessible_task_or_404(task_id, current_user)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return bad_request('Cần gửi JSON object')
    try:
        clean = clean_task_payload(data)
    except ValueError as e:
        return bad_request(str(e))
    if 'deadline' in clean and clean['deadline'] != task.deadline:
        task.reminder_sent = False
    for field, value in clean.items():
        setattr(task, field, value)
    db.session.commit()
    return jsonify(task.to_dict())


@api.delete('/tasks/<int:task_id>')
@login_required
def delete_task(task_id):
    task = get_accessible_task_or_404(task_id, current_user)
    db.session.delete(task)
    db.session.commit()
    return jsonify(message='Đã xóa task')


# ------------------------------------------------------------------ Thống kê, thời tiết
@api.get('/stats')
@login_required
def stats():
    project_id = request.args.get('project', type=int)
    stmt = db.select(Task)
    if project_id:
        require_member(project_id, current_user)
        stmt = stmt.where(Task.project_id == project_id)
    else:
        stmt = stmt.where(Task.user_id == current_user.id, Task.project_id.is_(None))
    return jsonify(task_stats(db.session.scalars(stmt).all()))


@api.get('/weather')
@login_required
def weather():
    """Gọi API ngoài (Open-Meteo) bằng urllib; lỗi mạng -> 503 để giao diện ẩn widget."""
    data = fetch_weather(current_app.config['WEATHER_LAT'], current_app.config['WEATHER_LON'])
    if data is None:
        return jsonify(message='Không lấy được dữ liệu thời tiết'), 503
    data['city'] = current_app.config['WEATHER_CITY']
    return jsonify(data)
