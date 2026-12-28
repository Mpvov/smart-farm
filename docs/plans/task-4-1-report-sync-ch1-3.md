# Phiếu giao việc — `4.1` Rà soát và đồng bộ lại Chương 1–3 báo cáo LaTeX

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `P` (Follow: `Cả nhóm`) |
| Phụ thuộc | [3.1](task-3-1-iot-architecture-adr.md) (`Q`) — cần chốt thiết bị và Broker thực tế |
| Lịch dự kiến | `2026-12-28` → `2026-12-29` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2026-12-30` |
| Nơi làm | Nhánh `docs/report-ch1-3` (`report/section/Introduction.tex`, `UserRequirement.tex`, `Device.tex`, `UseCase.tex`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Đồng bộ toàn bộ Chương 1–3 của báo cáo LaTeX khớp 100% với bản cuối kỳ (danh mục phần cứng thực tế, 8 UR, 13 UC, 10 màn hình Responsive Web và 2 vai trò `Admin`/`Operator`).
- **Đầu ra:**
  - Cập nhật 4 file `.tex` Chương 1–3 trong `report/section/` sạch lỗi cú pháp và khớp toàn bộ ID với `docs/USE_CASES.md` và `docs/REQUIREMENTS.md`.
  - Link PR (`scripts/check.ps1` xanh).

## Tài liệu tham khảo

- `AGENTS.md`, `docs/KNOWLEDGE.md`, `docs/USE_CASES.md`, `docs/REQUIREMENTS.md`, `report/main.tex`
- Mã liên quan: `UC-01`, `UC-13`, `UR-01`, `UR-08`, `SCR-01`, `SCR-10`

## Cần làm

- [ ] Đối chiếu danh sách thiết bị, giới hạn phạm vi và mục tiêu trong `Introduction.tex` và `Device.tex` với phần cứng/kiến trúc đã chốt ở `3.1`.
- [ ] Cập nhật `UserRequirement.tex` và `UseCase.tex` khớp đúng 8 UR, 13 UC, 10 màn hình (`SCR-01`..`SCR-10`), mô hình phân quyền `Admin`/`Operator`, cùng các điều chỉnh đã chốt ở `FR-FW-01` (3 cảm biến thật, bỏ cảm biến khoảng cách), `FR-FE-04` (nút ON/OFF), `NFR-01` (tách độ trễ và chu kỳ lấy mẫu), `SCR-01` và `SCR-09`.
- [ ] Bổ sung bảng phân công công việc & đóng góp của 4 thành viên vào báo cáo để đáp ứng tiêu chí làm việc nhóm (`L.O.4` trong `docs/sources/de-cuong.pdf`).
- [ ] Rà lỗi chính tả, thuật ngữ thống nhất và chạy `scripts/check.ps1` xác nhận không còn ID sai hoặc chưa định nghĩa trong `*.tex`.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Nên đọc nhanh bảng ánh xạ ở `docs/USE_CASES.md` trước khi sửa để chỉ cập nhật chỗ lệch giữa bản giữa kỳ và cuối kỳ thay vì viết lại từ đầu.
- **Ranh giới / Hỏi lại trước khi:** Chỉ sửa `report/` khi đã xác nhận bắt đầu đợt viết báo cáo cuối kỳ (Luật 5 `AGENTS.md`); tuyệt đối không tự đặt mã ID mới ngoài `docs/USE_CASES.md` / `docs/REQUIREMENTS.md` (vì `scripts/check.ps1` quét cả `report/*.tex`); không sửa `docs/sources/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), không còn mô tả thiết bị/UC/vai trò lỗi thời của bản giữa kỳ.
- [ ] Đã mở PR sạch để người follow nắm.
