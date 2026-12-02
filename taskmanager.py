"""Script khởi chạy:  flask --app taskmanager run --debug"""
import os

from app import create_app, db
from app.models import Category, Project, ProjectMember, Tag, Task, User

app = create_app(os.getenv('FLASK_CONFIG') or 'default')


@app.shell_context_processor
def make_shell_context():
    return dict(db=db, User=User, Task=Task, Category=Category, Tag=Tag,
                Project=Project, ProjectMember=ProjectMember)


if __name__ == '__main__':
    app.run(debug=True)
