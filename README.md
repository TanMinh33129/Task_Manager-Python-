# Personal Task Manager (Flask)

Ứng dụng quản lý công việc viết bằng **Flask**: bảng Kanban kéo thả, danh mục và tag, dự án nhóm có lời mời thành viên, email nhắc deadline, thống kê có biểu đồ, xuất Excel/JSON/PDF và khu vực quản trị.

## Cài đặt và chạy (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
flask --app taskmanager run --debug
```

Mở http://127.0.0.1:5000. Khi chạy lần đầu, ứng dụng tự tạo CSDL SQLite.

Trên Linux/macOS: dùng `source .venv/bin/activate` thay cho dòng `activate` và `cp .env.example .env` thay cho `copy`.

## Dữ liệu mẫu

```powershell
flask --app taskmanager seed
```

Tạo 4 tài khoản (mật khẩu `Demo@1234`): `admin@demo.com` (quản trị viên), `minhtan@demo.com`, `lan@demo.com`, `nam@demo.com`, kèm 10 task cá nhân và 1 dự án nhóm.

## Tạo quản trị viên

Đăng ký tài khoản bình thường, sau đó:

```powershell
flask --app taskmanager make-admin email-cua-ban@gmail.com
```

## Kiểm thử

```powershell
python -m pytest
```

## Migration (dùng khi triển khai với CSDL thật)

```powershell
flask --app taskmanager db init
flask --app taskmanager db migrate -m "Tao bang ban dau"
flask --app taskmanager db upgrade
```

## Nhắc deadline qua email

Bật `MAIL_ENABLED=true` và điền `MAIL_USERNAME`, `MAIL_PASSWORD` trong `.env`, rồi đặt lịch chạy hằng ngày:

```powershell
flask --app taskmanager send-reminders --hours 24
```

## Triển khai (Render)

- Build Command: `pip install -r requirements.txt`
- Start Command: `flask --app taskmanager init-db && gunicorn "taskmanager:app"`
- Biến môi trường: `FLASK_CONFIG=production`, `SECRET_KEY`, `DATABASE_URL` (PostgreSQL)



