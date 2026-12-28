# Phiếu giao việc — `2.2` Xác định Metric đại diện cho từng câu hỏi nghiệp vụ

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `N` (Follow/Duyệt: `P`) |
| Phụ thuộc | [2.1](task-2-1-business-questions.md) (`N`) — cần bộ câu hỏi nghiệp vụ đã chốt |
| Lịch dự kiến | `2026-12-30` → `2026-12-30` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2026-12-31` |
| Nơi làm | Nhánh `docs/httt-analytics` (`docs/plans/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Ánh xạ từng câu hỏi nghiệp vụ ở `2.1` sang các Metric/KPI tính được **thật** từ CSDL (`telemetry`, `alerts`, `audit_logs`, `actuator_states`), đủ công thức, đơn vị và chiều lọc để `2.5` hiện thực không phải đoán.
- **Đầu ra:**
  - Bảng định nghĩa Metric (câu hỏi tương ứng, tên Metric, công thức, nguồn bảng/cột DB, đơn vị, chiều lọc `Farm`/`Zone`/`Crop`/thời gian, ngưỡng tốt–xấu).
  - Link PR (`scripts/check.ps1` xanh) để `P` duyệt và chốt trước khi triển khai `2.5`.

## Tài liệu tham khảo

- `docs/USE_CASES.md`, `docs/REQUIREMENTS.md`, `backend/database.py`, tài liệu `2.1`
- Mã liên quan: `UC-12`, `UR-07`, `SCR-06`, `FR-FE-06`, `FR-FE-07`, `NFR-05`

## Cần làm

- [ ] Đối chiếu từng câu hỏi ở `2.1` với schema dữ liệu thực tế hiện có (và bản chuẩn hóa `1.1`).
- [ ] Chốt công thức tính, đơn vị, chiều gom nhóm và cách xử lý thiếu dữ liệu (null/mất mạng) cho mỗi Metric.
- [ ] Đảm bảo bộ Metric cân bằng giữa vận hành tức thời và tổng hợp dài hạn, tính khả thi trong `< 2.0s` cho `10.000` bản ghi (`NFR-05`).

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Tham khảo các KPI thực dụng như tỷ lệ thời gian trong ngưỡng an toàn (`%`), tổng thời lượng chạy bơm/đèn (phút/giờ), số lần vượt ngưỡng theo mức độ, thời gian trung bình xác nhận cảnh báo, tần suất can thiệp `MANUAL`. Tránh đưa chỉ số không có cảm biến đo thật (vd chi phí điện kWh thực tế).
- **Ranh giới / Hỏi lại trước khi:** Đề xuất Metric đòi hỏi thêm cảm biến hoặc bảng dữ liệu mới ngoài phạm vi `1.1`; tạo file trong `docs/` ngoài `docs/plans/`; sửa `docs/sources/` hoặc `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), 100% câu hỏi ở `2.1` đều có Metric tính được thật từ CSDL.
- [ ] Đã mở PR sạch để người follow nắm.
