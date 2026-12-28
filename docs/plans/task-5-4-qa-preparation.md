# Phiếu giao việc — `5.4` Chuẩn bị bộ câu hỏi phản biện Q&A & phân vai trả lời

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `Cả nhóm` (Follow/Duyệt: `Cả nhóm`) |
| Phụ thuộc | [4.4](task-4-4-report-experiments-testing.md) (`Cả nhóm`), [5.3](task-5-3-final-slides.md) (`Cả nhóm`) — bám sát số liệu thực nghiệm, hạn chế hệ thống và nội dung slide |
| Lịch dự kiến | `2027-01-03` → `2027-01-04` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-05` |
| Nơi làm | Nhánh `docs/qa-prep` (`docs/plans/` hoặc tài liệu chia sẻ nhóm) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Tổng hợp bộ câu hỏi phản biện trọng tâm kèm ý trả lời ngắn gọn có dẫn chứng kỹ thuật và phân vai rõ cho 3 mảng (Phần cứng/IoT, Phần mềm/CSDL/HTTT, Phân tích/Báo cáo) để cả nhóm trả lời mạch lạc, không đùn đẩy.
- **Đầu ra:**
  - Tài liệu Q&A (câu hỏi, hướng trả lời ngắn, bằng chứng/số liệu/ADR dẫn chứng, người trả lời chính & người bổ sung).
  - Link PR hoặc tài liệu nhóm để cả nhóm (`P`, `N`, `Q`, `H`) bổ sung phần kỹ thuật sâu của mảng mình phụ trách.

## Tài liệu tham khảo

- `docs/ARCHITECTURE.md`, `docs/decisions/`, `docs/REQUIREMENTS.md`, báo cáo `4.4`, slide `5.3`
- Mã liên quan: `NFR-01`, `NFR-02`, `NFR-03`, `NFR-04`, `NFR-05`

## Cần làm

- [ ] Liệt kê các câu hỏi dễ bị xoáy nhất ở từng mảng (kiến trúc, chọn công nghệ, chịu lỗi mất mạng, bảo mật/RBAC, bất biến Audit Log, trọng tâm HTTT, khả năng mở rộng thực tế).
- [ ] Soạn ý trả lời ngắn gọn gắn đúng số liệu đo kiểm (`3.5`/`4.4`) và lý do quyết định trong `docs/decisions/`.
- [ ] Phân vai người trả lời chính + dự phòng cho từng nhóm câu hỏi và chốt lại cùng cả nhóm.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Gợi ý một số câu kinh điển nên có sẵn: *(1) Vì sao chọn PostgreSQL + Broker hiện tại thay vì giải pháp khác? (2) Mất Internet hoặc treo máy bơm có bị ngập không? (3) Chứng minh Audit Log không phải log IoT server và không sửa/xóa được thế nào? (4) Báo cáo động HTTT khác gì dashboard thường? (5) Đem ra đồng ruộng thật dùng Wi-Fi có ổn không?*
- **Ranh giới / Hỏi lại trước khi:** Trả lời thiếu nhất quán với ADR/code thật hoặc phóng đại tính năng ngoài phạm vi đã triển khai; sửa `docs/sources/` hoặc `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: cả 4 thành viên (`P`, `N`, `Q`, `H`) nắm rõ mảng câu hỏi mình phụ trách và thống nhất số liệu dẫn chứng.
- [ ] Đã sẵn sàng dùng cho vòng hỏi đáp diễn tập ở `5.5`.
