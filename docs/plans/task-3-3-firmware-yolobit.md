# Phiếu giao việc — `3.3` Hoàn thiện Firmware Yolo:Bit

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `H` (Follow/Duyệt: `P`) |
| Phụ thuộc | [3.2](task-3-2-config-sync-design.md) (`Q`) — cần chốt khung lệnh/ACK và hành vi cảnh báo tại chỗ khớp `contracts/uart.md` |
| Lịch dự kiến | `2026-12-29` → `2026-12-30` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2026-12-31` |
| Nơi làm | Nhánh `feat/firmware-ack-alert` (`firmware/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Hoàn thiện Firmware Yolo:Bit đọc cảm biến + hiển thị LCD 16x2 ổn định, phản hồi xác nhận **ACK thật** sau mỗi lệnh đóng/ngắt Relay và kích hoạt cảnh báo tại chỗ (còi/LED) khi vượt ngưỡng nguy hiểm.
- **Đầu ra:**
  - Mã nguồn Yolo:Bit cập nhật trong `firmware/` (`firmware/main.py` / `firmware/SmartFarm.json` và `firmware/README.md` nếu đổi chân cắm hoặc cách nạp).
  - Link PR (`scripts/check.ps1` xanh) + 1 ảnh Serial monitor hoặc clip ngắn mạch thật phản hồi ACK & cảnh báo tại chỗ (CI không tự test được phần cứng).

## Tài liệu tham khảo

- `AGENTS.md`, `firmware/AGENTS.md`, `firmware/README.md`, `firmware/main.py`, `contracts/uart.md`
- Mã liên quan: `UC-06`, `UC-07`, `UC-08`, `UR-01`, `UR-04`, `UR-06`, `FR-FW-01`, `FR-GW-04`, `NFR-01`

## Cần làm

- [ ] Kiểm tra đọc cảm biến (DHT20, độ ẩm đất, ánh sáng) và hiển thị ổn định lên LCD 16x2 theo đúng khung `contracts/uart.md`; đồng bộ chu kỳ gửi cảm biến theo quyết định ở `3.1`.
- [ ] Ghép bộ đệm khung `!ZONE:KEY:VAL#` khi đọc Serial (không so khớp chuỗi thô dễ mất lệnh khi gói tin bị cắt đoạn) và gửi `print` ACK thật sau mỗi lệnh đóng/ngắt Relay/LED nhận từ UART.
- [ ] Hiện thực cảnh báo tại chỗ (còi/LED) khi vượt ngưỡng nguy hiểm và thử nghiệm trực tiếp trên kit Yolo:Bit thật.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Ưu tiên thiết kế vòng lặp không chặn (dùng bộ đếm thời gian thay vì `sleep` dài) để lệnh điều khiển từ UART được phản hồi nhanh dưới `0.5s`, góp phần đạt chỉ tiêu tổng `< 2.0s` (`NFR-01`).
- **Ranh giới / Hỏi lại trước khi:** Tự ý đổi format khung `!ZONE:KEY:VAL#` ngoài `contracts/uart.md` mà chưa đồng bộ `contracts/samples/` và test contract; sửa code ngoài `firmware/`; đụng `docs/sources/`, `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), mạch thật nhận lệnh đóng/ngắt Relay đúng, trả ACK chuẩn định dạng và phát cảnh báo tại chỗ khi test vượt ngưỡng.
- [ ] Đã mở PR sạch để người follow nắm.
