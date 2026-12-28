# Phiếu giao việc — `5.1` Xây dựng kịch bản Live Demo Cuối kỳ

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `Cả nhóm` (Follow/Duyệt: `Cả nhóm`) |
| Phụ thuộc | [2.4](task-2-4-data-story.md) (`N`), [3.5](task-3-5-e2e-hardware-verification.md) (`P`) — cần Data Story HTTT và luồng phần cứng thật đã chạy ổn định |
| Lịch dự kiến | `2027-01-02` → `2027-01-02` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-03` |
| Nơi làm | Nhánh `docs/demo-script` (`docs/plans/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Viết kịch bản Live Demo liền mạch có phân mốc thời gian và phân vai thao tác, phủ đủ **5 Module**, **9 tiêu chí đề tài (G1–G9)** và chuyển đổi thật giữa **2 vai trò `Admin`/`Operator`**.
- **Đầu ra:**
  - Kịch bản Live Demo chi tiết (theo phút, ai điều khiển Web / ai thao tác mạch Yolo:Bit, màn hình đi qua, dữ liệu mẫu cần mở sẵn, checklist đối soát G1–G9) trong `docs/plans/`.
  - Link PR (`scripts/check.ps1` xanh) để cả nhóm dùng khi quay `5.2` và tổng duyệt `5.5`.

## Tài liệu tham khảo

- `docs/USE_CASES.md`, `docs/KNOWLEDGE.md`, `docs/plans/final-roadmap.md`, tài liệu `2.4`
- Mã liên quan: `UC-01`, `UC-05`, `UC-06`, `UC-08`, `UC-10`, `UC-11`, `UC-12`, `SCR-01`, `SCR-06`, `SCR-07`, `SCR-08`

## Cần làm

- [ ] Lên luồng trình diễn tự nhiên theo trình tự vận hành (đăng nhập `Operator` → giám sát & điều khiển thật trên Yolo:Bit → cảnh báo → chuyển `Admin` chỉnh ngưỡng/lịch, xem Audit Log & kể Data Story trên `SCR-06`).
- [ ] Đối chiếu bảng checklist đảm bảo chạm đủ 5 Module và 9 tiêu chí G1–G9 trong khung thời gian bảo vệ.
- [ ] Ghi rõ tài khoản mẫu, kịch bản kích hoạt cảnh báo thật (vd che ánh sáng/làm khô cảm biến) và phân vai từng thành viên.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Đặt Data Story từ `2.4` làm đoạn kết của Live Demo để nhấn mạnh trọng tâm HTTT thay vì chỉ bật/tắt bơm. Chuẩn bị sẵn 2 cửa sổ trình duyệt (1 `Admin`, 1 `Operator`) để đỡ tốn thời gian đăng nhập lại giữa chừng.
- **Ranh giới / Hỏi lại trước khi:** Đưa vào kịch bản các thao tác/tính năng chưa chạy ổn định ở `3.5` hoặc `2.6`; ghi mật khẩu thật vào file commit lên Git; sửa `docs/sources/` hoặc `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), kịch bản phủ đủ 5 Module, 9 tiêu chí G1–G9 và 2 vai trò trong đúng quỹ thời gian.
- [ ] Đã mở PR sạch để cả nhóm nắm và chuẩn bị `5.2`.
