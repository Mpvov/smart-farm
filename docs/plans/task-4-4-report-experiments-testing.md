# Phiếu giao việc — `4.4` Viết Chương Thực nghiệm, Kiểm thử và Đánh giá (LaTeX)

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `Cả nhóm` (Follow/Duyệt: `Cả nhóm`) |
| Phụ thuộc | [2.6](task-2-6-report-audit-export.md) (`N`), [3.5](task-3-5-e2e-hardware-verification.md) (`P`) — cần ảnh chụp ứng dụng thật, ảnh phần cứng và bảng đo kiểm E2E |
| Lịch dự kiến | `2027-01-02` → `2027-01-03` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-04` |
| Nơi làm | Nhánh `docs/report-experiments` (`report/section/`, `report/main.tex`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Viết hoàn chỉnh Chương Thực nghiệm, Kiểm thử và Đánh giá gồm ảnh lắp ráp phần cứng thật, ảnh giao diện ứng dụng thật (Desktop & Mobile), kết quả đo kiểm so với `NFR-01`..`NFR-06`, đối soát 9 tiêu chí G1–G9, hạn chế và hướng phát triển.
- **Đầu ra:**
  - File chương mới trong `report/section/` đã gắn vào `report/main.tex`, đầy đủ hình ảnh rõ nét và bảng số liệu đo kiểm thật từ `3.5` và test tự động.
  - Link PR (`scripts/check.ps1` xanh).

## Tài liệu tham khảo

- `docs/REQUIREMENTS.md`, `docs/USE_CASES.md`, kết quả đo kiểm từ `3.5`, kết quả CI/pytest
- Mã liên quan: `NFR-01`, `NFR-02`, `NFR-03`, `NFR-04`, `NFR-05`, `NFR-06`

## Cần làm

- [ ] Tổng hợp ảnh thực tế mô hình phần cứng Yolo:Bit/cảm biến/Relay và ảnh chụp các màn hình chính (Desktop & Mobile) chạy dữ liệu thật.
- [ ] Lập bảng kết quả kiểm thử chức năng, test contract/API/RBAC và bảng đo kiểm hiệu năng/chịu lỗi đối chiếu trực tiếp với `NFR-01`..`NFR-06` và G1–G9.
- [ ] Viết mục Đánh giá trung thực (kết quả đạt được, hạn chế hiện tại như quy mô PoC 1 Zone / mạng phòng lab, và hướng mở rộng LoRa/RS485, multi-tenant thương mại).

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Chụp ảnh giao diện ở độ phân giải cao, cắt gọn thanh trình duyệt dư thừa và dùng dữ liệu seed hợp lý (vd Khu A Dâu tây có đường biểu đồ đẹp). Với số liệu đo kiểm ở `3.5`, ghi rõ điều kiện đo (Wi-Fi/4G, số lần lặp).
- **Ranh giới / Hỏi lại trước khi:** Bịa hoặc làm đẹp số liệu chưa đo thật; để lọt mật khẩu/token trong ảnh chụp màn hình hoặc console; sửa `docs/sources/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), mọi con số và ảnh trong chương đều truy ngược được tới kết quả thật của `3.5` và CI.
- [ ] Đã mở PR sạch để người follow nắm.
