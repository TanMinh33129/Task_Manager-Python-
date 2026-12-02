from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager
from .timeutil import utcnow

STATUSES = [('todo', 'Cần làm'), ('in-progress', 'Đang làm'), ('done', 'Hoàn thành')]
PRIORITIES = [('low', 'Thấp'), ('medium', 'Trung bình'), ('high', 'Cao')]
ROLES = [('user', 'Người dùng'), ('admin', 'Quản trị viên')]
STATUS_KEYS = [k for k, _ in STATUSES]
PRIORITY_KEYS = [k for k, _ in PRIORITIES]
DEFAULT_CATEGORIES = [('Công việc', '#3b82f6'), ('Cá nhân', '#10b981'),
                      ('Học tập', '#f59e0b'), ('Sức khỏe', '#ef4444')]

task_tags = db.Table(
    'task_tags',
    db.Column('task_id', db.Integer, db.ForeignKey('tasks.id'), primary_key=True),
    db.Column('tag_id', db.Integer, db.ForeignKey('tags.id'), primary_key=True),
)


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(10), default='user', nullable=False)   # user | admin
    created_at = db.Column(db.DateTime, default=utcnow)

    tasks = db.relationship('Task', backref='user', cascade='all, delete-orphan')
    categories = db.relationship('Category', backref='user', cascade='all, delete-orphan')
    tags = db.relationship('Tag', backref='user', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def verify_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == 'admin'

    def __repr__(self):
        return '<User %r>' % self.email


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class Category(db.Model):
    __tablename__ = 'categories'
    __table_args__ = (db.UniqueConstraint('user_id', 'name'),)
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    color = db.Column(db.String(9), default='#6366f1')
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)

    # Xóa danh mục: 
    tasks = db.relationship('Task', backref='category')


class Tag(db.Model):
    __tablename__ = 'tags'
    __table_args__ = (db.UniqueConstraint('user_id', 'name'),)
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)

    tasks = db.relationship('Task', secondary=task_tags, back_populates='tags')


class Task(db.Model):
    __tablename__ = 'tasks'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    status = db.Column(db.String(12), default='todo', index=True)
    priority = db.Column(db.String(8), default='medium')
    deadline = db.Column(db.DateTime, nullable=True)           #
    reminder_sent = db.Column(db.Boolean, default=False)
    position = db.Column(db.Integer, default=0)                
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)

    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)  
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=True, index=True)

    tags = db.relationship('Tag', secondary=task_tags, back_populates='tasks')

    @property
    def is_overdue(self):
        return self.deadline is not None and self.status != 'done' and self.deadline < utcnow()

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description or '',
            'status': self.status,
            'priority': self.priority,
            'deadline': self.deadline.isoformat() + 'Z' if self.deadline else None,
            'position': self.position,
            'project_id': self.project_id,
            'category_id': self.category_id,
            'tags': [t.name for t in self.tags],
            'user_id': self.user_id,
            'overdue': self.is_overdue,
        }

    def __repr__(self):
        return '<Task %r>' % self.title


class Project(db.Model):
    __tablename__ = 'projects'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default='')
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    owner = db.relationship('User', foreign_keys=[owner_id])
    members = db.relationship('ProjectMember', backref='project', cascade='all, delete-orphan')
    tasks = db.relationship('Task', backref='project', cascade='all, delete-orphan')


class ProjectMember(db.Model):
    """Thành viên / lời mời. status: pending (đã mời) | accepted. role: owner | member."""
    __tablename__ = 'project_members'
    __table_args__ = (db.UniqueConstraint('project_id', 'user_id'),)
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    role = db.Column(db.String(10), default='member')
    status = db.Column(db.String(10), default='pending')
    invited_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    user = db.relationship('User', foreign_keys=[user_id], backref='memberships')
    invited_by = db.relationship('User', foreign_keys=[invited_by_id])
