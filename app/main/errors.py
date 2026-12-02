from flask import jsonify, render_template, request
from flask_wtf.csrf import CSRFError

from . import main


def wants_json():
    return request.path.startswith('/api/')


@main.app_errorhandler(CSRFError)
def csrf_error(e):
    if wants_json():
        return jsonify(message='Thiếu hoặc sai CSRF token'), 400
    return render_template('errors/400.html', reason=e.description), 400


@main.app_errorhandler(403)
def forbidden(e):
    if wants_json():
        return jsonify(message='Bạn không có quyền thực hiện thao tác này'), 403
    return render_template('errors/403.html'), 403


@main.app_errorhandler(404)
def page_not_found(e):
    if wants_json():
        return jsonify(message='Không tìm thấy'), 404
    return render_template('errors/404.html'), 404


@main.app_errorhandler(500)
def internal_server_error(e):
    if wants_json():
        return jsonify(message='Lỗi máy chủ'), 500
    return render_template('errors/500.html'), 500
