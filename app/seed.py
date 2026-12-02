"""Dữ liệu mẫu (seed) để chạy thử và chụp ảnh minh họa: flask --app taskmanager seed"""
from datetime import timedelta

from .extensions import db
from .models import DEFAULT_CATEGORIES, Category, Project, ProjectMember, Tag, Task, User
from .timeutil import utcnow

DEMO_PASSWORD = 'Demo@1234'
DEMO_USERS = [  # (tên, email, vai trò)
    ('Quản trị viên', 'admin@demo.com', 'admin'),
    ('Tạ Minh Tân', 'minhtan@demo.com', 'user'),
    ('Nguyễn Thu Lan', 'lan@demo.com', 'user'),
    ('Trần Văn Nam', 'nam@demo.com', 'user'),
]
# (tiêu đề, mô tả, trạng thái, ưu tiên, hạn (giờ so với hiện tại), danh mục, tag)
PERSONAL_TASKS = [
    ('Nộp báo cáo Python nâng cao', 'Hoàn thiện báo cáo và slide', 'in-progress', 'high', 20, 'Học tập', ['gấp']),
    ('Ôn tập chương Flask-WTF', 'Làm lại bài thực hành form', 'todo', 'medium', 72, 'Học tập', ['ôn thi']),
    ('Viết unit test cho API', '', 'done', 'medium', -48, 'Học tập', []),
    ('Họp nhóm đồ án', 'Chia việc tuần này', 'todo', 'high', 5, 'Công việc', ['gấp']),
    ('Sửa lỗi hiển thị giờ Việt Nam', 'UTC sang UTC+7', 'done', 'high', -24, 'Công việc', []),
    ('Đi khám sức khỏe định kỳ', '', 'todo', 'low', 240, 'Sức khỏe', []),
    ('Chạy bộ 30 phút', 'Mỗi sáng', 'in-progress', 'low', 12, 'Sức khỏe', []),
    ('Trả tiền điện nước', 'Quá hạn hôm qua', 'todo', 'high', -20, 'Cá nhân', ['gấp']),
    ('Mua quà sinh nhật bạn', '', 'todo', 'medium', 96, 'Cá nhân', []),
    ('Cập nhật README trên GitHub', 'Thêm hướng dẫn cài đặt', 'done', 'low', -72, 'Công việc', []),
]
PROJECT_TASKS = [  # (tiêu đề, trạng thái, ưu tiên, hạn giờ, người tạo: chỉ số trong DEMO_USERS)
    ('Thiết kế cơ sở dữ liệu (ERD)', 'done', 'high', -96, 1),
    ('Làm giao diện đăng nhập, đăng ký', 'in-progress', 'medium', 30, 2),
    ('Viết API kéo thả Kanban', 'in-progress', 'high', 48, 1),
    ('Soạn báo cáo chương 3', 'todo', 'medium', 120, 2),
    ('Chuẩn bị slide thuyết trình', 'todo', 'high', 150, 1),
]


def seed():
    """Tạo dữ liệu mẫu; trả về True nếu đã tạo, False nếu đã có sẵn (không ghi đè)."""
    if db.session.scalar(db.select(User).where(User.email == DEMO_USERS[0][1])):
        return False
    now = utcnow()
    users = []
    for name, email, role in DEMO_USERS:
        u = User(name=name, email=email, role=role)
        u.set_password(DEMO_PASSWORD)
        u.categories = [Category(name=n, color=c) for n, c in DEFAULT_CATEGORIES]
        users.append(u)
    db.session.add_all(users)
    db.session.flush()

    me = users[1]
    cats = {c.name: c for c in me.categories}
    tags = {n: Tag(name=n, user_id=me.id) for n in ('gấp', 'ôn thi')}
    db.session.add_all(tags.values())
    positions = {}
    for title, desc, status, prio, hours, cat, tag_names in PERSONAL_TASKS:
        pos = positions[status] = positions.get(status, -1) + 1
        db.session.add(Task(title=title, description=desc, status=status, priority=prio,
                            deadline=now + timedelta(hours=hours), position=pos,
                            user_id=me.id, category_id=cats[cat].id,
                            tags=[tags[n] for n in tag_names]))

    project = Project(name='Đồ án Python nhóm 1', description='Xây dựng ứng dụng quản lý công việc bằng Flask',
                      owner_id=me.id)
    db.session.add(project)
    db.session.flush()
    db.session.add_all([
        ProjectMember(project_id=project.id, user_id=me.id, role='owner', status='accepted'),
        ProjectMember(project_id=project.id, user_id=users[2].id, role='member', status='accepted',
                      invited_by_id=me.id),
        ProjectMember(project_id=project.id, user_id=users[3].id, role='member', status='pending',
                      invited_by_id=me.id),   # lời mời chưa trả lời
    ])
    positions = {}
    for title, status, prio, hours, creator in PROJECT_TASKS:
        pos = positions[status] = positions.get(status, -1) + 1
        db.session.add(Task(title=title, status=status, priority=prio, position=pos,
                            deadline=now + timedelta(hours=hours),
                            user_id=users[creator].id, project_id=project.id))
    db.session.commit()
    return True
