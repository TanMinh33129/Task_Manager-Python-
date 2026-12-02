# Thiết kế giao diện — Personal Task Manager (Flask)

## 1. Sơ đồ luồng màn hình chính
![Sơ đồ luồng màn hình](screen_flow.png)

Nguồn Mermaid: `screen_flow.mmd`. Người dùng chưa đăng nhập chỉ thấy *Đăng nhập/Đăng ký*; mọi route khác dùng `@login_required` và tự chuyển về đăng nhập (kèm `?next=`).

## 2. Cấu trúc kế thừa template Jinja2
![Kế thừa template](template_inheritance.png)

| Template | Vai trò |
|---|---|
| `base.html` | Khung chung: navbar, flash message, `{% block title %}`, `{% block content %}`, `{% block scripts %}`; nhúng meta `csrf-token` cho fetch |
| `_macros.html` | Macro dùng lại: `field` (render field + lỗi), `csrf`, `task_card`, `board`, `stats_bar` |
| `_stats_panel.html` | Macro `panel` (thống kê) dùng cho `stats.html` và `admin/user_tasks.html` |
| `auth/*`, `tasks/*`, `projects/*`, `admin/*`, `organize.html`, `stats.html`, `users.html`, `profile.html`, `errors/*` | Trang con, `{% extends 'base.html' %}` |
| `mail/*.txt`, `mail/*.html` | Nội dung email (Flask-Mail), không kế thừa `base.html` |

Filter tùy biến: `vn_dt` (UTC → giờ Việt Nam), `mask_email`.

## 3. Wireframe 3 màn hình quan trọng
![Wireframe](wireframes.png)

1. **Đăng nhập** — form Flask-WTF, hiển thị lỗi từng field.
2. **Bảng Kanban cá nhân** — thống kê, form thêm nhanh, tìm/lọc, 3 cột kéo thả, widget thời tiết (API ngoài).
3. **Chi tiết dự án nhóm** — bảng Kanban dùng chung, danh sách thành viên, mời/thu hồi/gỡ.

## 4. Cơ sở dữ liệu
`users` 1–n `tasks`, `categories`, `tags`; `tasks` n–n `tags` qua `task_tags`; `projects` 1–n `tasks`;
`projects` n–n `users` qua `project_members` (role owner|member, status pending|accepted, invited_by_id).
Giờ lưu UTC (naive), hiển thị/nhập theo giờ Việt Nam (UTC+7).
