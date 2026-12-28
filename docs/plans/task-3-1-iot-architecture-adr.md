# Phiếu giao việc — `3.1` Chốt kiến trúc IoT & viết ADR

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `Q` (Follow/Duyệt: `H`) |
| Phụ thuộc | Không |
| Lịch dự kiến | `2026-12-28` → `2026-12-28` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2026-12-29` |
| Nơi làm | Nhánh `docs/iot-adr` (`docs/decisions/`, `docs/ARCHITECTURE.md`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Chốt dứt điểm 4 quyết định mở ở Phần III `docs/ARCHITECTURE.md` (MQTT Broker chính thức, kiểu kết nối thiết bị, cơ chế đăng ký thiết bị, giao thức realtime Backend ↔ Web) và ghi chính thức thành ADR trong `docs/decisions/` để mở khóa `3.2`, `3.4`, `1.6`.
- **Đầu ra:**
  - File ADR mới trong `docs/decisions/` (đặt tên `NNNN-ten-ngan.md`, nối tiếp số lớn nhất hiện có) và cập nhật tương ứng ở `docs/ARCHITECTURE.md`.
  - Link PR (`scripts/check.ps1` xanh) để `H` duyệt và cả nhóm thống nhất trước khi code Gateway/Firmware/Backend.

## Tài liệu tham khảo

- `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/REQUIREMENTS.md`, `docs/USE_CASES.md`, `docs/README.md`, `contracts/mqtt.md`, `contracts/uart.md`
- Mã liên quan: `UR-01`, `FR-GW-02`, `FR-GW-03`, `FR-BE-11`, `NFR-01`

## Cần làm

- [ ] Họp ngắn cả nhóm kỹ thuật chốt 4 lựa chọn: Broker MQTT, mô hình kết nối Yolo:Bit ↔ Gateway ↔ Cloud, cách đăng ký thiết bị (`hardware_uid`), và giao thức realtime (`SSE` hay `WebSocket`).
- [ ] Chốt chu kỳ lấy mẫu cảm biến khớp Broker đã chọn và đồng bộ `NFR-01` / `UR-01` (nếu chuyển HiveMQ/Mosquitto có thể đặt `2–5s`; nếu giữ Adafruit IO phải đặt `>= 10–15s` để tránh trần 30 điểm/phút và cập nhật rõ `UR-01` nếu vượt `10s`).
- [ ] Ghi rõ lý do chọn, đánh đổi và hệ quả vào file ADR `docs/decisions/NNNN-ten-ngan.md`.
- [ ] Cập nhật `docs/ARCHITECTURE.md` (xóa đánh dấu chờ chốt cho 4 mục đã xong) và chạy `scripts/check.ps1` xanh.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết cùng nhóm):** Bảng phân tích ưu/nhược đã có sẵn ở Phần II `docs/ARCHITECTURE.md` (vd Adafruit IO bị trần 10 feeds và 30 điểm/phút; HiveMQ Cloud Free / tự host Mosquitto mở rộng topic linh hoạt; khai báo trước `hardware_uid` ở `SCR-10` gọn và an toàn hơn auto-discovery).
- **Ranh giới / Hỏi lại trước khi:** Tự ý đổi Broker làm thay đổi `contracts/mqtt.md` mà chưa có đồng thuận cả nhóm và chưa cập nhật `contracts/samples/` + `contracts/test_contracts.py` (Luật 1 `AGENTS.md`); sửa `docs/sources/` hoặc `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), file ADR đúng định dạng tên và `H` duyệt và cả nhóm thống nhất phương án.
- [ ] Đã mở PR sạch để người follow nắm.
