# Phiếu giao việc — `1.4` Chuẩn hóa Audit Log đúng tác nhân & bất biến

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `P` (Follow/Duyệt: `Q`) |
| Phụ thuộc | [1.3](task-1-3-auth-rbac.md) (`P`) — cần context tác nhân đã xác thực (user, role) trên mọi API |
| Lịch dự kiến | `2026-12-30` → `2026-12-30` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2026-12-31` |
| Nơi làm | Nhánh `feat/audit-log` (`backend/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Chuẩn hóa toàn bộ sự kiện đăng nhập, điều khiển, đổi cấu hình và xử lý cảnh báo ghi Audit Log đúng tác nhân (`Admin`/`Operator`/`System`), đủ ngữ cảnh (`Farm`, `Zone`, `Device`, `IP`), lưu giá trị cũ → mới và bảo đảm bất biến Append-only.
- **Đầu ra:**
  - Cơ chế ghi Audit Log thống nhất + chặn tuyệt đối sửa/xóa bản ghi qua API (và test chứng minh).
  - Link PR (CI chạy test trên PostgreSQL xanh).

## Tài liệu tham khảo

- `AGENTS.md`, `backend/AGENTS.md`, `contracts/api.md`, `backend/database.py`, `backend/main.py`
- Mã liên quan: `UC-05`, `UR-08`, `SCR-07`, `FR-BE-06`, `FR-BE-07`, `NFR-02`

## Cần làm

- [x] Rà toàn bộ điểm phát sinh sự kiện trong `backend/main.py` và các tác vụ nền đang ghi thiếu tác nhân hoặc giá trị cũ → mới.
- [x] Chuẩn hóa dữ liệu Audit Log đủ ngữ cảnh (`user`, `role`, `farm`, `zone`, `device`, `event_type`, giá trị cũ → mới, `ip_address`).
- [x] Đảm bảo bảng Audit Log bất biến (chặn `UPDATE`/`DELETE` từ API và tầng DB nếu phù hợp) và viết test kiểm chứng.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Tự chọn ghi Audit Log qua helper dùng chung, dependency/middleware, hay gắn thêm trigger PostgreSQL chặn `UPDATE`/`DELETE` trên bảng `audit_logs` để chứng minh rõ ràng `NFR-02` khi bảo vệ.
- **Ranh giới / Hỏi lại trước khi:** Đổi định dạng response ở `contracts/api.md` (nếu cần bổ sung field hiển thị cho `SCR-07` thì chốt trước với nhóm), sửa `docs/sources/` hoặc `report/`.

## Xong khi nào

- [x] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [x] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), test chứng minh ghi đúng tác nhân (không hardcode Admin) và không sửa/xóa được Audit Log.
- [x] Đã cập nhật tài liệu liên quan (nếu đổi hành vi) và mở PR sạch để người follow nắm.
