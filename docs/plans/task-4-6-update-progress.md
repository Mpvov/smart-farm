# Phiếu giao việc — `4.6` Cập nhật tiến độ tổng kết dự án

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `Cả nhóm` (Follow/Duyệt: `Cả nhóm`) |
| Phụ thuộc | [3.5](task-3-5-e2e-hardware-verification.md) (`P`), [4.5](task-4-5-report-references-pdf.md) (`Cả nhóm`) — cần trạng thái nghiệm thu thật của kỹ thuật và báo cáo |
| Lịch dự kiến | `2027-01-04` → `2027-01-04` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-05` |
| Nơi làm | Nhánh `docs/update-final-progress` (`docs/PROGRESS.md`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Đồng bộ trạng thái hoàn thành thực tế của toàn bộ giai đoạn, đầu việc nhóm và quyết định kiến trúc mới vào `docs/PROGRESS.md` để hồ sơ repo khớp 100% với sản phẩm nộp cuối kỳ.
- **Đầu ra:**
  - `docs/PROGRESS.md` được cập nhật sạch tại chỗ (đúng Luật 7 `docs/README.md`).
  - Link PR (`scripts/check.ps1` xanh).

## Tài liệu tham khảo

- `docs/PROGRESS.md`, `docs/README.md`, `docs/plans/final-roadmap.md`, `docs/decisions/`
- Mã liên quan: `UC-01`, `UC-13`, `SCR-01`, `SCR-10`

## Cần làm

- [ ] Đối chiếu thực tế các đầu việc `1.1` → `5.4` và đánh dấu đúng trạng thái hoàn thành (hoặc ghi rõ hạng mục chưa xong nếu còn tồn đọng).
- [ ] Cập nhật đường dẫn các ADR mới trong `docs/decisions/` vào bảng tổng hợp tiến độ.
- [ ] Cập nhật phần phân công thực tế theo ký hiệu viết tắt (`P`, `N`, `Q`, `H`) khớp bảng đóng góp trong báo cáo (tên đầy đủ chỉ ghi trong `report/`, giữ nguyên nguyên tắc ẩn tên thật ở các file quản trị repo).
- [ ] Chạy `scripts/check.ps1` xanh để đảm bảo không lỗi format hay ID.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Giữ bảng tiến độ ngắn gọn, sửa thẳng trạng thái tại chỗ thay vì chép thêm bản cũ/bản mới cạnh nhau.
- **Ranh giới / Hỏi lại trước khi:** Ghi tên thật vào các file agent/luật nếu repo đang dùng ký hiệu viết tắt (`P`, `N`, `Q`, `H`); đánh dấu hoàn thành những mục thực tế chưa nghiệm thu; sửa `docs/sources/` hoặc `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), `docs/PROGRESS.md` phản ánh trung thực trạng thái cuối kỳ.
- [ ] Đã mở PR sạch để người follow nắm.
