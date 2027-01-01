# Phiếu giao việc — `1.3` Bảo mật xác thực & phân quyền RBAC theo Farm

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `P` (Follow/Duyệt: `Q`) |
| Phụ thuộc | [1.2](task-1-2-postgresql.md) (`N`) — cần schema PostgreSQL có phân quyền User–Farm và quản lý phiên |
| Lịch dự kiến | `2026-12-29` → `2026-12-30` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2026-12-31` |
| Nơi làm | Nhánh `feat/auth-rbac` (`backend/`, `frontend/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Bảo mật xác thực (băm mật khẩu an toàn, hạn phiên tối đa 24h, hồ sơ cá nhân, hủy phiên khi đăng xuất), thực thi phân quyền RBAC `Admin`/`Operator` theo từng Farm trên toàn bộ API backend và nối đủ luồng đăng xuất/hồ sơ/gán Farm trên Frontend (`SCR-01`, `SCR-08`).
- **Đầu ra:**
  - Cập nhật cơ chế xác thực, hủy phiên khi logout và kiểm tra quyền RBAC theo Farm trên toàn bộ endpoint trong `backend/`, kèm test phân quyền đủ trường hợp được phép / bị chặn (`401`, `403`).
  - Nối Frontend: `SCR-01` gọi `POST /auth/logout` và xóa token, UI cập nhật hồ sơ cá nhân và UI gán Farm cho `Operator` trên `SCR-08`.
  - Link PR (CI chạy test trên PostgreSQL xanh).

## Tài liệu tham khảo

- `AGENTS.md`, `backend/AGENTS.md`, `frontend/AGENTS.md`, `contracts/api.md`, `docs/USE_CASES.md`, `backend/main.py`, `backend/database.py`
- Mã liên quan: `UC-01`, `UC-02`, `UC-03`, `SCR-01`, `SCR-08`, `FR-BE-09`, `NFR-04`

## Cần làm

- [x] Khóa hành vi xác thực hiện có bằng test trước khi sửa đổi.
- [x] Thay băm SHA256 trần ở `backend/database.py` bằng băm mật khẩu chuẩn an toàn, giới hạn phiên tối đa 24h và hỗ trợ hủy phiên khi đăng xuất.
- [x] Hoàn thiện cập nhật hồ sơ cá nhân và gắn kiểm tra RBAC `Admin`/`Operator` theo Farm cho toàn bộ API.
- [x] Nối Frontend cho đăng xuất hủy phiên, cập nhật hồ sơ cá nhân và gán Farm cho `Operator` trên `SCR-08`.
- [x] Viết test phân quyền theo vai trò và Farm (cấm truy cập chéo Farm trái phép) và pass `scripts/check.ps1`.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Tự chọn thuật toán băm (`bcrypt`, `argon2`, `scrypt` sẵn trong stdlib) và cơ chế phiên (JWT kèm blacklist / bảng `sessions` trên PostgreSQL); cân nhắc tránh thêm thư viện nặng khi stdlib hoặc gói nhẹ đã đủ dùng.
- **Ranh giới / Hỏi lại trước khi:** Đổi cấu trúc response trong `contracts/api.md`, thêm thư viện lớn khi chưa có quyết định trong `docs/decisions/`, hoặc đụng `.env`/secret thật, `docs/sources/`, `report/`.

## Xong khi nào

- [x] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [x] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), test chặn đúng `401`/`403` cho cả phiên hết hạn, phiên đã đăng xuất và truy cập chéo Farm.
- [x] Đã cập nhật tài liệu liên quan (nếu đổi hành vi) và mở PR sạch để người follow nắm.
