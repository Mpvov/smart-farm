# Backend — Luật cho Agent

- **Phạm vi:** API, CSDL, Audit Log, phân quyền và báo cáo HTTT (FastAPI + PostgreSQL theo `docs/decisions/0003-postgresql.md`; chưa chốt mô hình 1 hay nhiều chủ nông trại).
- **Input / Output:** Input từ broker/gateway và request theo `contracts/api.md`; Output là dữ liệu theo contract và bản ghi Audit Log.
- **CSDL:** Schema chỉ khai báo ở `backend/schema.sql`. Truy vấn bằng `with transaction() as conn:` trong `backend/database.py`, tham số dùng `%s`, không ghép chuỗi. Test chạy trên PostgreSQL thật, mỗi test một schema tạm.
- **Viết test song song:** `scripts/check.ps1` chạy `pytest -n 4` (khi có `pytest-xdist`). Mỗi test đã cô lập DB bằng schema tạm `test_<uuid>`, nhưng không ghi file tạm tên cố định (vd `out.xlsx`) để tránh các luồng ghi đè nhau — luôn dùng `tmp_path` của pytest hoặc xử lý trên RAM (`io.BytesIO`).
- **File được sửa:** Chỉ sửa các file bên trong `backend/`. Không tự chọn CSDL hay framework khi chưa có quyết định trong `docs/decisions/`.
