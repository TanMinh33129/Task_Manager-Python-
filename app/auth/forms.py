from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError

from ..extensions import db
from ..models import User


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email(), Length(1, 255)])
    password = PasswordField('Mật khẩu', validators=[DataRequired()])
    remember = BooleanField('Ghi nhớ đăng nhập')
    submit = SubmitField('Đăng nhập')


class RegisterForm(FlaskForm):
    name = StringField('Họ tên', validators=[DataRequired(), Length(1, 100)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(1, 255)])
    password = PasswordField('Mật khẩu', validators=[
        DataRequired(), Length(6, 128, message='Mật khẩu phải từ 6 đến 128 ký tự')])
    password2 = PasswordField('Nhập lại mật khẩu', validators=[
        DataRequired(), EqualTo('password', message='Hai mật khẩu phải giống nhau')])
    submit = SubmitField('Đăng ký')

    def validate_email(self, field):   # validator tùy biến: email chưa được dùng
        email = field.data.strip().lower()
        if db.session.scalar(db.select(User).where(User.email == email)):
            raise ValidationError('Email này đã được sử dụng.')
