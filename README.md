# Personal Task Manager — bản Flask

Ứng dụng quản lý công việc (Kanban kéo thả, danh mục/tag, dự án nhóm có lời mời, email nhắc deadline) viết bằng **Flask** theo cấu trúc Chương 7 (application factory + blueprint).

## Chạy theo thứ tự
## Mở terminal
```bash
python -m venv .venv 
.venv\Scripts\activate      
pip install -r requirements-dev.txt
copy .env.example .env                               
flask --app taskmanager run --debug                  # App chạy với địa chỉ http://127.0.0.1:5000
python -m pytest                                     # chạy test
```
Dev tự tạo SQLite (`AUTO_CREATE_DB`). Dùng migration: `flask --app taskmanager db init && db migrate && db upgrade`.



