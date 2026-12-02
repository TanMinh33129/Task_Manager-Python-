import os

from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))

DEFAULT_SECRET = 'dev-only-secret-change-me'


def env_bool(name, default='false'):
    return os.environ.get(name, default).strip().lower() in ('1', 'true', 'on', 'yes')


def database_url(name, default):
    url = os.environ.get(name) or default
    # Render/Heroku trả postgres:// hoặc postgresql://; ép dùng driver psycopg (v3)
    for prefix in ('postgres://', 'postgresql://'):
        if url.startswith(prefix):
            url = 'postgresql+psycopg://' + url[len(prefix):]
            break
    return url


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or DEFAULT_SECRET
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Flask-Mail
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.googlemail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', '587'))
    MAIL_USE_TLS = env_bool('MAIL_USE_TLS', 'true')
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_ENABLED = env_bool('MAIL_ENABLED')      # tắt thì send_email() không làm gì
    MAIL_ASYNC = True                            # gửi bằng thread để không chặn request
    TASKMANAGER_MAIL_SUBJECT_PREFIX = '[Task Manager]'
    TASKMANAGER_MAIL_SENDER = os.environ.get('MAIL_SENDER') or 'Task Manager <noreply@example.com>'
    REMINDER_HOURS = int(os.environ.get('REMINDER_HOURS', '24'))
    BASE_URL = os.environ.get('BASE_URL', 'http://127.0.0.1:5000')

    # API bên ngoài (Open-Meteo)
    WEATHER_CITY = os.environ.get('WEATHER_CITY', 'Hà Nội')
    WEATHER_LAT = float(os.environ.get('WEATHER_LAT', '21.0285'))
    WEATHER_LON = float(os.environ.get('WEATHER_LON', '105.8542'))

    AUTO_CREATE_DB = False

    @staticmethod
    def init_app(app):
        pass


class DevelopmentConfig(Config):
    DEBUG = True
    AUTO_CREATE_DB = True  # tự tạo bảng khi chạy dev; dùng "flask db upgrade" cho môi trường thật
    SQLALCHEMY_DATABASE_URI = database_url(
        'DEV_DATABASE_URL', 'sqlite:///' + os.path.join(basedir, 'data-dev.sqlite'))


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite://'        # CSDL trong bộ nhớ
    WTF_CSRF_ENABLED = False
    MAIL_ENABLED = True
    MAIL_ASYNC = False                           # gửi đồng bộ để test kiểm tra được ngay
    SECRET_KEY = 'test-secret-key'


class ProductionConfig(Config):
    SQLALCHEMY_DATABASE_URI = database_url(
        'DATABASE_URL', 'sqlite:///' + os.path.join(basedir, 'data.sqlite'))

    @classmethod
    def init_app(cls, app):
        if app.config['SECRET_KEY'] == DEFAULT_SECRET:
            raise RuntimeError('Hãy đặt biến môi trường SECRET_KEY khi chạy production.')


config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}