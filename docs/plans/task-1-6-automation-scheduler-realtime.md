# Phiếu giao việc — `1.6` Tự động hóa theo ngưỡng, AUTO/MANUAL, Scheduler nền & đẩy realtime

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `Q` (Duyệt: `P`, Follow: `H`) |
| Phụ thuộc | [1.2](task-1-2-postgresql.md) (`N`), [3.2](task-3-2-config-sync-design.md) (`Q`) — cần DB PostgreSQL và thiết kế đồng bộ ngưỡng/lịch với Gateway |
| Lịch dự kiến | `2026-12-30` → `2026-12-31` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-01` |
| Nơi làm | Nhánh `feat/automation-scheduler` (`backend/`, `frontend/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Tự động hóa theo ngưỡng có chống dao động (hysteresis/cooldown), tôn trọng chuyển chế độ `AUTO`/`MANUAL`, chạy Scheduler lịch trình nền, xác nhận ACK thật (`Pending` → ACK/Timeout, không trả cứng `SUCCESS`) và nối đủ sự kiện realtime lên giao diện (`SCR-03`, `SCR-05`).
- **Đầu ra:**
  - Rule Engine ngưỡng, Scheduler lịch trình nền, luồng chờ ACK thật và kênh phát sự kiện realtime trong `backend/` + nối Frontend (`SCR-03` nút chuyển `MANUAL ↔ AUTO` và trạng thái chờ ACK thật, `frontend/src/lib/api.ts` nghe thêm sự kiện `alert` và `actuator_state`) kèm test các kịch bản biên.
  - Link PR (CI chạy test xanh) + 1 ảnh/ghi chú ngắn xác nhận UI tự cập nhật khi ngưỡng/lịch kích hoạt.

## Tài liệu tham khảo

- `AGENTS.md`, `backend/AGENTS.md`, `frontend/AGENTS.md`, `frontend/src/lib/api.ts`, `docs/ARCHITECTURE.md`, `contracts/api.md`, `contracts/mqtt.md`, `backend/main.py`, `backend/mqtt_bridge.py`
- Mã liên quan: `UC-07`, `UC-08`, `UC-09`, `UC-10`, `UC-11`, `SCR-02`, `SCR-03`, `SCR-04`, `SCR-05`, `FR-BE-01`, `FR-BE-02`, `FR-BE-04`, `FR-BE-05`, `NFR-01`

## Cần làm

- [ ] Hiện thực Rule Engine so khớp ngưỡng theo `Zone` có chống dao động (khoảng trễ hysteresis / thời gian chờ cooldown) để tránh bật/tắt Relay liên tục.
- [ ] Xử lý rõ quyền ưu tiên `MANUAL` so với `AUTO` để lệnh thủ công không bị tự động hóa ghi đè ngay lập tức.
- [ ] Chạy Scheduler lịch trình nền theo khung giờ, ngày trong tuần và thời lượng chạy; đẩy cảnh báo và trạng thái thiết bị mới lên UI realtime.
- [ ] Nối Frontend: nút chuyển chế độ `MANUAL ↔ AUTO` trên `SCR-03`, giữ trạng thái `Pending` đến khi nhận ACK thật hoặc timeout (bỏ trả cứng `SUCCESS` ở `backend/main.py`), và mở rộng kênh realtime `frontend/src/lib/api.ts` lắng nghe thêm `alert` và `actuator_state` cho `SCR-03`/`SCR-05`.
- [ ] Viết test kiểm chứng hysteresis, chế độ `MANUAL` và kích hoạt lịch trình đúng khung giờ; pass `scripts/check.ps1`.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Tự chọn chạy vòng nền bằng `asyncio` task trong `lifespan` của FastAPI hay thư viện nhẹ như `APScheduler`; dùng lại khung đồng bộ ngưỡng/lịch đã chốt ở `3.2`.
- **Ranh giới / Hỏi lại trước khi:** Đổi giao thức realtime khác adapter hiện tại khi chưa có ADR ở `3.1` (Luật 4 `AGENTS.md`); sửa `contracts/api.md` hoặc `contracts/mqtt.md` khi chưa chốt nhóm; đụng `docs/sources/`, `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), test pass đủ kịch bản hysteresis, `AUTO`/`MANUAL` và Scheduler, độ trễ đẩy sự kiện lên UI đạt `NFR-01` (`< 3.0s`) và rút cáp mạch thật không còn báo `SUCCESS` giả.
- [ ] Đã cập nhật tài liệu liên quan (nếu đổi hành vi) và mở PR sạch để người follow nắm.
