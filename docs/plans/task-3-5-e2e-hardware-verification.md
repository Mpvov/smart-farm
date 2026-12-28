# Phiếu giao việc — `3.5` Kiểm thử End-to-End phần cứng thật & đo kiểm chỉ tiêu

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `P` (Follow: `Cả nhóm`) |
| Phụ thuộc | [1.6](task-1-6-automation-scheduler-realtime.md) (`Q`), [3.3](task-3-3-firmware-yolobit.md) (`H`), [3.4](task-3-4-python-gateway.md) (`H`) — cần đủ 4 tầng Firmware, Gateway, Backend, Web chạy thật |
| Lịch dự kiến | `2027-01-01` → `2027-01-02` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-03` |
| Nơi làm | Nhánh `test/e2e-hardware` (biên bản đo kiểm ở `docs/plans/`, sửa bug nhỏ đúng module nếu có) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Nghiệm thu End-to-End thực tế chuỗi `Yolo:Bit ↔ Gateway ↔ MQTT ↔ Backend ↔ Web` trên mạch thật, chứng minh điều khiển 2 chiều phản hồi `< 2.0s`, cập nhật cảm biến `< 3.0s` (`NFR-01`) và chịu lỗi mất mạng/khôi phục (`NFR-03`).
- **Đầu ra:**
  - Biên bản đo kiểm (bảng số liệu độ trễ Min/Avg/Max, kết quả thử rút mạng/cắm lại, kiểm ACK thật, tự ngắt an toàn) + ảnh chụp thực tế phần cứng & màn hình Web để `4.4` đưa thẳng vào báo cáo.
  - Link PR (kèm ảnh/clip đo kiểm thực tế vì CI không có phần cứng).

## Tài liệu tham khảo

- `docs/ARCHITECTURE.md`, `docs/REQUIREMENTS.md`, `contracts/uart.md`, `contracts/mqtt.md`
- Mã liên quan: `UC-06`, `UC-07`, `UC-08`, `UC-10`, `UC-11`, `UR-01`, `UR-04`, `UR-06`, `NFR-01`, `NFR-03`

## Cần làm

- [ ] Đấu nối đầy đủ Yolo:Bit + cảm biến + Relay + Gateway + Backend + Web trên Zone PoC.
- [ ] Đo độ trễ điều khiển 2 chiều (bấm Web → Relay đóng → ACK về UI) và chu kỳ cập nhật cảm biến lên `SCR-02` lặp lại nhiều lần.
- [ ] Thử nghiệm kịch bản rút mạng Internet (kiểm đệm dữ liệu tại Gateway & tự ngắt an toàn) rồi cắm mạng lại (kiểm đồng bộ bù, đối chiếu tỷ lệ mất mát `< 0.1%`).
- [ ] Ghi lại bảng số liệu, ảnh chụp lắp ráp thực tế và các lỗi phát sinh (nếu có) để bàn giao sang `4.4` và `5.2`.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Nên đo lặp `10–20` lần mỗi kịch bản để lấy Min/Avg/Max đáng tin cậy cho Chương Thực nghiệm (`4.4`). Gắn log timestamp ở từng chặng (Web → Backend → Gateway → ACK) giúp khoanh vùng ngay chặng chậm nhất nếu vượt `2.0s`.
- **Ranh giới / Hỏi lại trước khi:** Tự sửa chéo nhiều module khi gặp bug lớn (nếu có lỗi vượt phạm vi chỉnh nhỏ thì báo lại người phụ trách module đó và viết test tái hiện lỗi trước theo Luật 8 `AGENTS.md`); đụng `.env` thật, `docs/sources/`, `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), có số liệu đo thật đạt `NFR-01` & `NFR-03` (hoặc ghi rõ nguyên nhân + hướng xử lý nếu chặng nào chưa đạt).
- [ ] Đã mở PR sạch kèm ảnh/số liệu để cả nhóm dùng tiếp cho `4.4` và `5.2`.
