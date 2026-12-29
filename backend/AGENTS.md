# Backend — Luật cho Agent

- **Phạm vi:** API, CSDL, Audit Log, phân quyền và báo cáo HTTT (FastAPI + PostgreSQL theo `docs/decisions/0003-postgresql.md`; chưa chốt mô hình 1 hay nhiều chủ nông trại).
- **Input / Output:** Input từ broker/gateway và request theo `contracts/api.md`; Output là dữ liệu theo contract và bản ghi Audit Log.
- **CSDL:** Schema chỉ khai báo ở `backend/schema.sql`. Truy vấn bằng `with transaction() as conn:` trong `backend/database.py`, tham số dùng `%s`, không ghép chuỗi. Test chạy trên PostgreSQL thật, mỗi test một schema tạm.
- **File được sửa:** Chỉ sửa các file bên trong `backend/`. Không tự chọn CSDL hay framework khi chưa có quyết định trong `docs/decisions/`.
