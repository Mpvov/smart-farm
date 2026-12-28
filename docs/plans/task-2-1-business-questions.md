# Phiếu giao việc — `2.1` Xác định câu hỏi nghiệp vụ cần trả lời

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `N` (Follow/Duyệt: `P`) |
| Phụ thuộc | Không |
| Lịch dự kiến | `2026-12-30` → `2026-12-30` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2026-12-31` |
| Nơi làm | Nhánh `docs/httt-analytics` (`docs/plans/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Chốt tập câu hỏi nghiệp vụ cốt lõi mà `Admin` và `Operator` cần trả lời hằng ngày, tuần và vụ mùa trên báo cáo động `SCR-06`, bám sát trọng tâm HTTT (tiêu chí G9) và cấu trúc `Farm → Zone → Crop`.
- **Đầu ra:**
  - Danh sách câu hỏi nghiệp vụ đã phân nhóm theo vai trò và tần suất ra quyết định (đặt trong `docs/plans/` để làm đầu vào trực tiếp cho `2.2`–`2.4`).
  - Link PR (`scripts/check.ps1` xanh) để `P` nắm và chốt trước khi đi vào Metric.

## Tài liệu tham khảo

- `docs/README.md`, `docs/KNOWLEDGE.md`, `docs/USE_CASES.md`, `docs/REQUIREMENTS.md`
- Mã liên quan: `UC-12`, `UR-07`, `SCR-06`

## Cần làm

- [ ] Rà yêu cầu G9 và nhu cầu thực tế của 2 vai trò (`Admin`, `Operator`) theo `Farm → Zone → Crop`.
- [ ] Soạn tập câu hỏi nghiệp vụ rõ ràng (mỗi câu gắn vai trò hỏi, mục đích ra quyết định và chu kỳ xem).
- [ ] Rà lại cùng `P` đảm bảo mọi câu đều có thể trả lời được từ dữ liệu cảm biến, thiết bị, cảnh báo và nhật ký của hệ thống.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Gợi ý chia 3–4 nhóm dễ đọc (sức khỏe môi trường theo loại cây trồng, hiệu quả vận hành bơm/đèn, tần suất cảnh báo/sự cố, truy vết can thiệp thủ công); nên giữ gọn 6–10 câu sắc bén thay vì liệt kê lan man.
- **Ranh giới / Hỏi lại trước khi:** Tự tạo file mới trong `docs/` ngoài bảng `docs/README.md` (sẽ làm `scripts/check.ps1` FAIL — đặt trong `docs/plans/` là hợp lệ); sửa `docs/sources/` hoặc `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), mỗi câu hỏi đều nêu rõ *ai hỏi* và *dùng để quyết định gì*.
- [ ] Đã mở PR sạch để người follow nắm.
