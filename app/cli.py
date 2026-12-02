import click

from .extensions import db
from .reminders import send_reminders


def register_cli(app):
    @app.cli.command('init-db')
    def init_db():
        """Tạo các bảng (dùng cho thử nghiệm nhanh; môi trường thật nên dùng flask db upgrade)."""
        db.create_all()
        click.echo('Đã tạo các bảng.')

    @app.cli.command('send-reminders')
    @click.option('--hours', type=int, default=None, help='Nhắc các task có hạn trong N giờ tới.')
    def send_reminders_command(hours):
        """Gửi email nhắc deadline (chạy hằng ngày bằng cron / Task Scheduler)."""
        if not app.config['MAIL_ENABLED']:
            click.echo('MAIL_ENABLED=false: chưa bật gửi email, không có gì được gửi.')
            return
        click.echo(f'Đã gửi {send_reminders(hours)} email nhắc nhở.')

    @app.cli.command('make-admin')
    @click.argument('email')
    def make_admin(email):
        """Cấp quyền quản trị viên: flask make-admin email@example.com"""
        from .models import User
        user = db.session.scalar(db.select(User).where(User.email == email.strip().lower()))
        if user is None:
            click.echo('Không tìm thấy người dùng.')
            return
        user.role = 'admin'
        db.session.commit()
        click.echo(f'{user.email} đã là quản trị viên.')

    @app.cli.command('seed')
    def seed_command():
        """Nạp dữ liệu mẫu (4 người dùng, 10 task cá nhân, 1 dự án nhóm)."""
        from .seed import DEMO_PASSWORD, seed
        db.create_all()
        if seed():
            click.echo(f'Đã tạo dữ liệu mẫu. Đăng nhập: minhtan@demo.com hoặc admin@demo.com / {DEMO_PASSWORD}')
        else:
            click.echo('Dữ liệu mẫu đã có sẵn, không ghi đè.')

    @app.cli.command('test')
    def test():
        """Chạy unit test."""
        import sys
        import pytest
        sys.exit(pytest.main(['-q']))