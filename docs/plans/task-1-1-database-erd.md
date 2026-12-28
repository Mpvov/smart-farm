# Phiếu giao việc — `1.1` Chuẩn hóa thiết kế Database (ERD chuẩn hóa + chốt ADR)

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `N` (Follow/Duyệt: `P`) |
| Phụ thuộc | Không |
| Lịch dự kiến | `2026-12-28` → `2026-12-28` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2026-12-29` |
| Nơi làm | Nhánh `docs/db-erd-adr` (`docs/decisions/`, `docs/ARCHITECTURE.md`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Chốt sơ đồ ERD chuẩn hóa đáp ứng đủ nhu cầu Backend (`1.3`–`1.7`, `2.5`–`2.6`) và ban hành ADR chuyển sang PostgreSQL để mở khóa hợp lệ cho [1.2](task-1-2-postgresql.md) theo Luật 4 `AGENTS.md`.
- **Đầu ra:**
  - File ADR mới trong `docs/decisions/` (định dạng `0003-ten-ngan.md`) chốt chuyển từ SQLite ở `0001-tech-stack.md` sang PostgreSQL và nguyên tắc vận hành Dev/CI/Deploy.
  - Sơ đồ ERD chuẩn hóa (bảng, khóa chính/ngoại, kiểu dữ liệu PostgreSQL, nhóm index chính) cập nhật trong `docs/ARCHITECTURE.md` hoặc ngay trong file ADR để `1.2` hiện thực và `4.2` tái sử dụng.
  - Link PR (`scripts/check.ps1` xanh) để `P` duyệt và thống nhất trước khi bắt tay code `1.2`.

## Tài liệu tham khảo

- `AGENTS.md`, `backend/AGENTS.md`, `docs/README.md`, `docs/decisions/0001-tech-stack.md`, `backend/database.py`, `contracts/api.md`, `docs/USE_CASES.md`
- Mã liên quan: `FR-BE-01`, `FR-BE-03`, `FR-BE-04`, `FR-BE-06`, `FR-BE-07`, `FR-BE-09`, `FR-BE-10`, `FR-BE-11`, `NFR-02`, `NFR-04`, `NFR-05`

## Cần làm

- [ ] Rà schema SQLite hiện tại (`backend/database.py`) theo yêu cầu `1.3`–`1.7` và `2.5`–`2.6` để chốt các bảng/cột cần bổ sung hoặc chuẩn hóa.
- [ ] Thiết kế ERD chuẩn hóa và chốt kiểu dữ liệu PostgreSQL, khóa ngoại, ràng buộc toàn vẹn cùng các index trọng yếu (`telemetry`, `audit_logs`, `thresholds`).
- [ ] Viết ADR `docs/decisions/0003-*.md` chốt chuyển sang PostgreSQL (thay phần SQLite tạm ở `0001-tech-stack.md`).
- [ ] Đối chiếu không làm vỡ `contracts/api.md`, chạy `scripts/check.ps1` xanh và chốt nhanh với `P` để mở khóa `1.2`.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):**
  - *Các khoảng trống đang có ở `backend/database.py` cần cân nhắc:* chưa có quan hệ User ↔ Farm cho RBAC theo Farm (`1.3`), chưa có bảng/cơ chế quản lý phiên đăng xuất (`1.3`), `alerts.device_id` thiếu FK, `audit_logs` chưa có giá trị cũ/mới & cơ chế bất biến (`1.4`), chưa có cột hỗ trợ hysteresis (`1.6`) và `last_seen_at` phát hiện OFFLINE (`1.7`).
  - *Chuẩn hóa 3NF vs `JSONB`:* Tự quyết phần nào tách bảng 3NF (vd phân quyền User–Farm, danh mục thiết bị) và phần nào giữ `JSONB` (vd `auto_actions`, `days_of_week`), miễn truy vấn báo cáo KPI (`NFR-05`) đủ nhanh và ERD rõ ràng khi đưa vào Chương Thiết kế (`4.2`).
- **Ranh giới / Hỏi lại trước khi:** Tự tạo file mới ở `docs/` ngoài bảng `docs/README.md` (sẽ làm `scripts/check.ps1` FAIL); đổi cấu trúc response trong `contracts/api.md` làm vỡ Frontend; sửa code `backend/` (thuộc `1.2`), `docs/sources/` hoặc `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), file ADR đúng chuẩn tên `NNNN-ten-ngan.md`, và `P` duyệt thống nhất ERD + ADR để triển khai `1.2`.
- [ ] Đã mở PR sạch để `P` duyệt/nắm và đồng bộ trạng thái phiếu.
