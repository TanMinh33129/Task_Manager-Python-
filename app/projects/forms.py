from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional


class ProjectForm(FlaskForm):
    name = StringField('Tên dự án', validators=[DataRequired(), Length(1, 100)])
    description = TextAreaField('Mô tả', validators=[Optional(), Length(max=1000)])
    submit = SubmitField('Tạo dự án')


class InviteForm(FlaskForm):
    user_id = SelectField('Mời thành viên', coerce=int, choices=[])
    submit = SubmitField('Gửi lời mời')
