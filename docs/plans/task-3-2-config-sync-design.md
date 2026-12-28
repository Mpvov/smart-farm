# Phiếu giao việc — `3.2` Chốt cơ chế đồng bộ ngưỡng và lịch trình giữa Backend và Gateway

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `Q` (Follow: `H`) |
| Phụ thuộc | [3.1](task-3-1-iot-architecture-adr.md) (`Q`) — cần Broker và cấu trúc Topic đã chốt |
| Lịch dự kiến | `2026-12-28` → `2026-12-29` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2026-12-30` |
| Nơi làm | Nhánh `docs/config-sync-design` (`docs/ARCHITECTURE.md`, `contracts/` nếu có cập nhật) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Chốt rõ phân vai chạy tự động hóa/lịch trình giữa Backend và Gateway (chạy tập trung hay đồng bộ xuống biên), cơ chế tự ngắt an toàn khi mất mạng và định dạng bản tin đồng bộ/ACK để `1.6`, `3.3`, `3.4` làm khớp nhau ngay lần đầu.
- **Đầu ra:**
  - Mục đặc tả luồng đồng bộ ngưỡng/lịch trình + ACK + timeout an toàn trong `docs/ARCHITECTURE.md` (và cập nhật `contracts/mqtt.md`, `contracts/uart.md`, `contracts/samples/` + test nếu thêm bản tin mới).
  - Link PR (`scripts/check.ps1` xanh) để `H` nắm và cả nhóm thống nhất trước khi code.

## Tài liệu tham khảo

- `AGENTS.md`, `gateway/AGENTS.md`, `docs/ARCHITECTURE.md`, `contracts/mqtt.md`, `contracts/uart.md`
- Mã liên quan: `UC-09`, `UC-10`, `FR-GW-04`, `FR-BE-01`, `FR-BE-04`, `FR-BE-05`, `NFR-03`

## Cần làm

- [ ] Thống nhất giữa `Q`, `H`, `P` nơi thực thi Rule ngưỡng & Scheduler lịch trình và hành vi mong đợi khi đứt Internet.
- [ ] Chốt định dạng gói tin lệnh, chuỗi trạng thái `Pending` → ACK thật / Timeout xuyên suốt `Backend ↔ Gateway ↔ Firmware ↔ SCR-03` (chấm dứt trả cứng `SUCCESS` trước khi phần cứng phản hồi) và tham số thời gian chạy tối đa (`max_duration`) chống tràn/quá nhiệt.
- [ ] Đồng bộ `docs/ARCHITECTURE.md` (và `contracts/` + test nếu có thay đổi format); chạy `scripts/check.ps1` xanh.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết cùng nhóm):** 2 hướng thực tế để cân nhắc:
  - *Hướng gọn (phù hợp quỹ 10 ngày):* Backend chạy Rule/Scheduler tập trung rồi gửi lệnh kèm thời lượng tối đa xuống Gateway; Gateway chỉ giữ trách nhiệm tự ngắt an toàn khi quá giờ/mất mạng.
  - *Hướng tự trị biên:* Đồng bộ bản snapshot ngưỡng/lịch xuống Gateway bằng cờ `Retain = true` để Gateway tự chạy lịch kể cả khi mất Internet hoàn toàn.
- **Ranh giới / Hỏi lại trước khi:** Đổi format trong `contracts/` mà không sửa đồng thời `contracts/samples/` và test contract (Luật 1 `AGENTS.md`); sửa code `backend/`/`gateway/`/`firmware/` trong phiếu thiết kế này; đụng `docs/sources/`, `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), cả `Q`, `H`, `P` đều rõ cách xử lý khi bấm Apply, khi mất mạng và khi trả ACK.
- [ ] Đã mở PR sạch để người follow nắm.
