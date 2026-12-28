# Phiếu giao việc — `3.4` Hoàn thiện Python Gateway

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `H` (Follow/Duyệt: `P`) |
| Phụ thuộc | [3.1](task-3-1-iot-architecture-adr.md) (`Q`), [3.2](task-3-2-config-sync-design.md) (`Q`) — cần ADR Broker và cơ chế đồng bộ biên |
| Lịch dự kiến | `2026-12-30` → `2026-12-31` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-01` |
| Nơi làm | Nhánh `feat/gateway-resilience` (`gateway/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Hoàn thiện Python Gateway kết nối đúng Broker MQTT đã chốt ở `3.1`, có bộ đệm cục bộ chịu mất mạng tối thiểu `1.000` bản ghi kèm tự đồng bộ bù (`NFR-03`) và tự ngắt thiết bị chấp hành an toàn tại biên (`FR-GW-04`).
- **Đầu ra:**
  - Cập nhật mã nguồn Gateway và test tự động trong `gateway/` (`gateway/test_gateway.py` bao phủ lọc nhiễu UART, offline queue, đồng bộ bù và tự ngắt an toàn).
  - Link PR (CI và `scripts/check.ps1` xanh).

## Tài liệu tham khảo

- `AGENTS.md`, `gateway/AGENTS.md`, `contracts/uart.md`, `contracts/mqtt.md`, `gateway/main.py`, `gateway/offline_queue.py`, `gateway/uart_codec.py`, `gateway/adafruit_adapter.py`, `gateway/test_gateway.py`
- Mã liên quan: `UC-06`, `UC-07`, `UC-08`, `FR-GW-02`, `FR-GW-03`, `FR-GW-04`, `NFR-01`, `NFR-03`

## Cần làm

- [ ] Cập nhật adapter MQTT trong `gateway/` khớp hoàn toàn với Broker và cấu trúc topic đã chốt ở `3.1` (cấu hình qua biến môi trường), đồng thời đồng bộ `TELEMETRY_INTERVAL_SEC` theo Broker/chu kỳ đã chốt ở `3.1` (không giữ mặc định `15s` nếu đã chuyển sang HiveMQ/Mosquitto).
- [ ] Hoàn thiện hàng đợi ngoại tuyến (lưu bền `>= 1.000` mẫu khi mất mạng, tự gửi bù không mất dữ liệu khi khôi phục kết nối) và cơ chế tự ngắt an toàn tại biên.
- [ ] Chuyển tiếp đầy đủ gói tin ACK từ Firmware lên Broker; viết test mô phỏng rớt mạng/timeout và pass `scripts/check.ps1`.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Tái sử dụng trực tiếp `gateway/offline_queue.py` và `gateway/uart_codec.py` đã có; cân nhắc giữ giao diện adapter để dễ hoán đổi giữa Adafruit IO và Mosquitto/HiveMQ khi cần. Lưu offline queue xuống file JSON/SQLite cục bộ để không mất dữ liệu nếu script Gateway khởi động lại lúc đang mất mạng.
- **Ranh giới / Hỏi lại trước khi:** Import chéo module từ `backend/` (bị `scripts/check.ps1` chặn); đổi format gói tin ngoài `contracts/uart.md` / `contracts/mqtt.md`; commit `.env` hoặc key MQTT thật.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), test `gateway/test_gateway.py` pass cả kịch bản đệm `1.000` mẫu, đồng bộ bù và tự ngắt an toàn quá giờ.
- [ ] Đã cập nhật hướng dẫn/biến môi trường mẫu (nếu có) và mở PR sạch để người follow nắm.
