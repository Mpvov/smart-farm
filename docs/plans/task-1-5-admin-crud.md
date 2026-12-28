# Phiếu giao việc — `1.5` Hoàn thiện CRUD quản trị còn thiếu

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `P` (Follow/Duyệt: `Q`) |
| Phụ thuộc | [1.3](task-1-3-auth-rbac.md) (`P`) — cần RBAC bảo vệ endpoint quản trị |
| Lịch dự kiến | `2026-12-30` → `2026-12-31` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-01` |
| Nơi làm | Nhánh `feat/admin-crud` (`backend/`, `frontend/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Hoàn thiện đầy đủ các thao tác Sửa/Xóa/Khóa còn thiếu cho `User`, `Farm`, `Zone`, `Device`, `Schedule` kèm kiểm tra toàn vẹn dữ liệu, phân quyền `Admin` và ghi Audit Log, đồng bộ cả API backend lẫn nút thao tác trên giao diện quản trị (`SCR-04`, `SCR-08`, `SCR-09`, `SCR-10`).
- **Đầu ra:**
  - Các API CRUD còn thiếu trong `backend/` (kèm nối đủ nút Sửa/Xóa/Khóa/Chuyển Zone trên `SCR-04`, `SCR-08`, `SCR-09`, `SCR-10`) và bộ test happy path + lỗi `403`/`404`/`409`.
  - Link PR (CI chạy test xanh).

## Tài liệu tham khảo

- `AGENTS.md`, `backend/AGENTS.md`, `frontend/AGENTS.md`, `contracts/api.md`, `docs/USE_CASES.md`
- Mã liên quan: `UC-02`, `UC-04`, `UC-09`, `UC-13`, `SCR-04`, `SCR-08`, `SCR-09`, `SCR-10`, `FR-BE-04`, `FR-BE-09`, `FR-BE-10`, `FR-BE-11`

## Cần làm

- [ ] Đối chiếu `contracts/api.md` và `backend/main.py` để liệt kê chính xác thao tác Sửa/Xóa/Khóa đang thiếu ở 5 đối tượng.
- [ ] Hiện thực các endpoint còn thiếu kèm xử lý ràng buộc toàn vẹn (khi Farm/Zone còn thiết bị hoặc lịch trình) và ghi Audit Log.
- [ ] Bổ sung và nối nút Sửa/Xóa/Khóa/Chuyển Zone trên Frontend (`SCR-04`, `SCR-08`, `SCR-09`, `SCR-10`) vì các màn quản trị hiện mới có `GET`/`POST`.
- [ ] Viết test bao phủ luồng thành công và các mã lỗi `403`, `404`, `409`; chạy `scripts/check.ps1` xanh.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Tự quyết dùng soft-delete (`is_active`) hay chặn xóa `409` / cascade theo từng đối tượng (thường `User` ưu tiên khóa `is_active`, còn `Farm`/`Zone` giữ lịch sử telemetry nên tránh xóa cứng mất dữ liệu báo cáo).
- **Ranh giới / Hỏi lại trước khi:** Thêm màn hình ngoài `SCR-01`..`SCR-10`, sửa `contracts/api.md` khi chưa chốt nhóm, đụng `.env` thật, `docs/sources/` hoặc `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), cả 5 nhóm CRUD hoạt động đủ, không để dữ liệu mồ côi và thao tác được trực tiếp trên giao diện web (không chỉ qua API).
- [ ] Đã cập nhật tài liệu liên quan (nếu đổi hành vi) và mở PR sạch để người follow nắm.
