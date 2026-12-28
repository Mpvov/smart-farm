# Phiếu giao việc — `2.4` Xây dựng Story thường ngày cần kể từ dữ liệu

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `N` (Follow/Duyệt: `P`) |
| Phụ thuộc | [2.3](task-2-3-chart-selection.md) (`N`) — cần đủ bộ câu hỏi, Metric và Chart để nối mạch kể chuyện |
| Lịch dự kiến | `2026-12-31` → `2026-12-31` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-01` |
| Nơi làm | Nhánh `docs/httt-analytics` (`docs/plans/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Xây dựng 2–3 mạch kể chuyện dữ liệu thường ngày (Data Story) nối liền từ tín hiệu bất thường trên `SCR-06` → đối chiếu nguyên nhân ở `SCR-05`/`SCR-07` → quyết định chỉnh ngưỡng/lịch ở `SCR-04`, dùng trực tiếp cho bố cục báo cáo và kịch bản Demo G9.
- **Đầu ra:**
  - Tài liệu 2–3 Data Story ngắn gọn (bối cảnh, chuỗi thao tác lọc, điều phát hiện trên biểu đồ, bằng chứng Audit Log, hành động cải thiện đề xuất) đặt trong `docs/plans/`.
  - Link PR (`scripts/check.ps1` xanh) để `P` nắm trước khi triển khai `2.5` và `5.1`.

## Tài liệu tham khảo

- `docs/USE_CASES.md`, `docs/KNOWLEDGE.md`, tài liệu `2.1`–`2.3`
- Mã liên quan: `UC-12`, `UR-07`, `SCR-06`

## Cần làm

- [ ] Chọn 2–3 tình huống vận hành thực tế dễ xảy ra ở nông trại ngoài trời theo `Farm → Zone → Crop`.
- [ ] Nối mỗi Story xuyên suốt qua đúng bộ lọc, Metric và Chart đã chốt ở `2.2`–`2.3`.
- [ ] Chốt hành động ra quyết định cụ thể (câu trả lời *So what?*) và dữ liệu mẫu tối thiểu cần seed để tái hiện mượt khi Demo ở `5.1`.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Ví dụ 1 mạch gọn và dễ hiểu: *Buổi sáng `Admin` mở `SCR-06` lọc Khu A (Dâu tây) 7 ngày qua → thấy độ ẩm đất tụt lặp lại lúc 14h dù lịch bơm vẫn chạy → đối chiếu `SCR-07` phát hiện `Operator` chuyển sang `MANUAL` tắt bơm → quyết định chỉnh lại lịch & siết ngưỡng cảnh báo sớm*. Có thể chọn 1 story cho `Admin` (tối ưu tuần) và 1 story cho `Operator` (xử lý trong ca).
- **Ranh giới / Hỏi lại trước khi:** Đưa vào Story các tính năng hoặc dữ liệu không tồn tại trong hệ thống; tạo file ngoài `docs/plans/`; sửa `docs/sources/` hoặc `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), mỗi Story tái hiện được thật trên dữ liệu hệ thống trong `< 2 phút`.
- [ ] Đã mở PR sạch để người follow nắm.
