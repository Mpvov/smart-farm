# Phiếu giao việc — `4.2` Viết Chương Thiết kế hệ thống (LaTeX)

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `Cả nhóm` (Follow/Duyệt: `Cả nhóm`) |
| Phụ thuộc | [1.1](task-1-1-database-erd.md) (`N`), [3.1](task-3-1-iot-architecture-adr.md) (`Q`), [3.2](task-3-2-config-sync-design.md) (`Q`) — cần ERD chuẩn hóa và kiến trúc IoT đã chốt |
| Lịch dự kiến | `2026-12-31` → `2027-01-01` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-02` |
| Nơi làm | Nhánh `docs/report-system-design` (`report/section/`, `report/main.tex`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Viết hoàn chỉnh Chương Thiết kế hệ thống trong báo cáo LaTeX gồm kiến trúc tổng thể 4 tầng, ERD chuẩn hóa & đặc tả bảng PostgreSQL, giao thức giao tiếp (UART/MQTT/REST/Realtime) và thiết kế giao diện `SCR-01`..`SCR-10`.
- **Đầu ra:**
  - File chương mới trong `report/section/` đã gắn vào `report/main.tex`, kèm sơ đồ rõ nét (kiến trúc, luồng dữ liệu, ERD, wireframe/giao diện).
  - Link PR (`scripts/check.ps1` xanh).

## Tài liệu tham khảo

- `docs/ARCHITECTURE.md`, `docs/decisions/`, `contracts/uart.md`, `contracts/mqtt.md`, `contracts/api.md`, `docs/USE_CASES.md`
- Mã liên quan: `SCR-01`, `SCR-02`, `SCR-06`, `SCR-07`, `FR-BE-01`, `FR-BE-06`, `FR-BE-09`, `NFR-02`, `NFR-04`

## Cần làm

- [ ] Trình bày kiến trúc tổng thể 4 tầng, lý do chọn công nghệ/Broker/PostgreSQL (dẫn lại từ `docs/decisions/`) và các luồng dữ liệu chính.
- [ ] Đưa sơ đồ ERD chuẩn hóa và bảng mô tả thực thể/ràng buộc/index chính từ `1.1`.
- [ ] Mô tả thiết kế giao thức giao tiếp (`UART`, `MQTT`, `REST API`, `Realtime`) và thiết kế giao diện Responsive Web (`SCR-01`..`SCR-10`), kèm bản vẽ wireframe/sketch giao diện sơ lược (bổ sung vào `frontend/mockups/` hoặc đưa hình phác thảo vào chương này để đáp ứng yêu cầu Tuần 43 trong `docs/sources/timeline.pdf`) và ảnh tiến hóa sang UI thật.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Tự chọn công cụ xuất sơ đồ sắc nét (PNG độ phân giải cao hoặc SVG/PDF vector từ Mermaid/draw.io); tái sử dụng trực tiếp sơ đồ ở `docs/ARCHITECTURE.md` và ADR `1.1`/`3.1` để đỡ vẽ lại và tránh lệch thông tin.
- **Ranh giới / Hỏi lại trước khi:** Chỉnh sửa lệch so với thiết kế đã chốt ở `contracts/` hoặc `docs/decisions/`; nhắc ID chưa định nghĩa trong file `.tex` (bị `scripts/check.ps1` bắt); sửa `docs/sources/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), chương biên dịch LaTeX sạch lỗi hình/bảng/tham chiếu.
- [ ] Đã mở PR sạch để người follow nắm.
