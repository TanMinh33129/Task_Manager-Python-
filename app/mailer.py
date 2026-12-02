"""Gửi email với Flask-Mail (Chương 6): template .txt + .html, gửi bất đồng bộ bằng thread."""
from threading import Thread

from flask import current_app, render_template
from flask_mail import Message

from .extensions import mail


def _send_async(app, msg):
    with app.app_context():
        try:
            mail.send(msg)
        except Exception: 
            app.logger.exception('Gửi email thất bại')


def send_email(to, subject, template, sync=False, **kwargs):
    app = current_app._get_current_object()
    if not app.config['MAIL_ENABLED']:
        return None
    msg = Message(app.config['TASKMANAGER_MAIL_SUBJECT_PREFIX'] + ' ' + subject,
                  sender=app.config['TASKMANAGER_MAIL_SENDER'], recipients=[to])
    msg.body = render_template(template + '.txt', **kwargs)
    msg.html = render_template(template + '.html', **kwargs)
    if sync or not app.config['MAIL_ASYNC']:
        mail.send(msg)
        return True
    thr = Thread(target=_send_async, args=[app, msg])
    thr.start()
    return thr
