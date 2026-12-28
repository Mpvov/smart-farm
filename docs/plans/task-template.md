# Phiếu giao việc — `<Mã>` `<Tên việc>`

> Nhân bản thành `task-<mã>-<ten-ngan>.md`, điền các chỗ `<...>` rồi gắn link phụ thuộc tới file task trước (nếu có).

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | `<Chưa làm / Đang làm / Đang chờ / Xong>` |
| PIC | `<Tên / @handle>` (Follow/Duyệt: `<Tên / @handle>`) |
| Phụ thuộc | `<[Mã](<file-task.md>) (@owner) — cần đầu ra gì; hoặc Không>` |
| Lịch dự kiến | `<YYYY-MM-DD>` → `<YYYY-MM-DD>` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+<N> ngày` — Chốt cứng: `<YYYY-MM-DD>` |
| Nơi làm | `<Nhánh Git, thư mục hoặc link tài liệu>` |

## Mục tiêu & Đầu ra

- **Mục tiêu:** `<1 câu ngắn gọn, đo được: làm xong thì hệ thống/sản phẩm đạt gì>`
- **Đầu ra:**
  - `<Sản phẩm / thay đổi chính cần đạt>`
  - `<Link PR/commit (và 1 ảnh/ghi chú ngắn chỉ cho phần CI không tự check được: deploy thật, phần cứng, PDF/video)>`

## Tài liệu tham khảo

- `<Spec, thiết kế, contract API/giao thức hoặc tài liệu cần xem>`
- Mã liên quan *(nếu có)*: `<#issue>`, `UC-NN`, `FR-XX-NN`

## Cần làm

- [ ] `<Mốc chính 1 — nêu đích đến, để PIC tự quyết cách triển khai>`
- [ ] `<Mốc chính 2>`
- [ ] `<Mốc chính 3>`

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** `<Liệt kê ngắn các hướng làm khả thi và bẫy kỹ thuật đã biết để PIC cân nhắc, không ép cách làm>`
- **Ranh giới / Hỏi lại trước khi:** `<Phần cần giữ nguyên hoặc quyết định lớn cần thống nhất trước — vd: đổi contract chung/CSDL/kiến trúc, đụng secret, phát sinh chi phí>`

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `<vd: pass test/check repo, đo độ trễ đạt chỉ tiêu, hoặc tài liệu/slide sạch lỗi>`.
- [ ] Đã cập nhật tài liệu liên quan (nếu đổi hành vi/giao tiếp) và mở PR/commit sạch để người follow nắm.
