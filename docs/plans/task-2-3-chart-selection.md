# Phiếu giao việc — `2.3` Chọn Chart đại diện cho từng Metric

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `N` (Follow/Duyệt: `P`) |
| Phụ thuộc | [2.2](task-2-2-kpi-metrics.md) (`N`) — cần công thức và chiều phân tích từng Metric |
| Lịch dự kiến | `2026-12-30` → `2026-12-31` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-01` |
| Nơi làm | Nhánh `docs/httt-analytics` (`docs/plans/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Chốt loại biểu đồ đại diện cho từng Metric trên `SCR-06` kèm lý do chọn, trục dữ liệu, màu ngữ nghĩa và tùy chọn bật/tắt hiển thị, tương thích gọn với **Apache ECharts** và màn hình Mobile/Desktop.
- **Đầu ra:**
  - Bảng ánh xạ `Metric → Chart` (loại biểu đồ ECharts, trục X/Y, đường ngưỡng tham chiếu, màu ngữ nghĩa, tùy biến hiển thị/cột, hành vi khi màn hình hẹp `360px`).
  - Link PR (`scripts/check.ps1` xanh) để `P` nắm trước khi triển khai `2.5`.

## Tài liệu tham khảo

- `docs/USE_CASES.md`, `docs/decisions/0001-tech-stack.md`, `frontend/AGENTS.md`, tài liệu `2.2`
- Mã liên quan: `UC-12`, `SCR-06`, `FR-FE-06`, `NFR-06`

## Cần làm

- [ ] Gán đúng loại biểu đồ theo bản chất dữ liệu của từng Metric ở `2.2` (xu hướng, so sánh, tỷ trọng, phân bố, chi tiết).
- [ ] Ghi rõ bộ lọc/tùy biến mà người dùng được bật tắt trên `SCR-06` (loại chart, ẩn/hiện cột, chuỗi so sánh).
- [ ] Kiểm tra khả năng đáp ứng trên cả Desktop lẫn Mobile (`NFR-06`) và độ tương phản màu ngữ nghĩa (an toàn/cảnh báo/nguy hiểm).

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Gợi ý dùng KPI Card cho số tổng hợp, Line/Area đa trục cho chuỗi thời gian kèm dải ngưỡng an toàn, Bar/Stacked Bar cho thời lượng chạy thiết bị hoặc số cảnh báo theo Zone/ngày, và bảng phân trang cho dữ liệu chi tiết. Có thể phác thảo nhanh wireframe bố cục `SCR-06` nếu giúp `2.5` code nhanh hơn.
- **Ranh giới / Hỏi lại trước khi:** Chọn thư viện biểu đồ khác ngoài Apache ECharts đã chốt ở `docs/decisions/0001-tech-stack.md`; thêm màn hình ngoài `SCR-01`..`SCR-10`; sửa `docs/sources/` hoặc `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), 100% Metric ở `2.2` có biểu đồ phù hợp và khả thi trên ECharts.
- [ ] Đã mở PR sạch để người follow nắm.
