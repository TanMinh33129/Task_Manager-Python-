from flask_wtf import FlaskForm
from wtforms import (DateTimeLocalField, PasswordField, SelectField, SelectMultipleField,
                     StringField, SubmitField, TextAreaField)
from wtforms.validators import DataRequired, EqualTo, Length, Optional, Regexp

from ..models import PRIORITIES, STATUSES

DT_FORMATS = ['%Y-%m-%dT%H:%M', '%Y-%m-%dT%H:%M:%S']


class QuickTaskForm(FlaskForm):
    """Form thêm nhanh ở đầu bảng Kanban."""
    title = StringField('Công việc mới', validators=[
        DataRequired(message='Hãy nhập tiêu đề'), Length(1, 200)])
    priority = SelectField('Ưu tiên', choices=PRIORITIES, default='medium')
    category = SelectField('Danh mục', coerce=int, choices=[(0, '— Không —')], default=0)
    deadline = DateTimeLocalField('Hạn chót (giờ VN)', format=DT_FORMATS, validators=[Optional()])
    submit = SubmitField('Thêm')


class TaskForm(FlaskForm):
    """Form sửa đầy đủ một task."""
    title = StringField('Tiêu đề', validators=[DataRequired(message='Hãy nhập tiêu đề'), Length(1, 200)])
    description = TextAreaField('Mô tả', validators=[Optional(), Length(max=2000)])
    status = SelectField('Trạng thái', choices=STATUSES)
    priority = SelectField('Ưu tiên', choices=PRIORITIES)
    deadline = DateTimeLocalField('Hạn chót (giờ VN)', format=DT_FORMATS, validators=[Optional()])
    category = SelectField('Danh mục', coerce=int, choices=[(0, '— Không —')], default=0)
    tags = SelectMultipleField('Tag', coerce=int, choices=[])
    submit = SubmitField('Lưu thay đổi')


class CategoryForm(FlaskForm):
    name = StringField('Tên danh mục', validators=[DataRequired(), Length(1, 50)])
    color = StringField('Màu', default='#6366f1', validators=[
        Regexp(r'^#[0-9a-fA-F]{6}$', message='Màu phải có dạng #rrggbb')])
    submit = SubmitField('Thêm danh mục')


class TagForm(FlaskForm):
    tag_name = StringField('Tên tag', validators=[DataRequired(), Length(1, 50)])
    tag_submit = SubmitField('Thêm tag')


class ProfileForm(FlaskForm):
    name = StringField('Họ tên', validators=[DataRequired(), Length(1, 100)])
    current_password = PasswordField('Mật khẩu hiện tại')
    new_password = PasswordField('Mật khẩu mới (bỏ trống nếu không đổi)', validators=[
        Optional(), Length(6, 128, message='Mật khẩu mới phải từ 6 đến 128 ký tự')])
    new_password2 = PasswordField('Nhập lại mật khẩu mới', validators=[
        EqualTo('new_password', message='Hai mật khẩu phải giống nhau')])
    submit = SubmitField('Lưu')
