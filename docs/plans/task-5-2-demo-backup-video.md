# Phiếu giao việc — `5.2` Chuẩn bị phương án dự phòng rủi ro & quay video demo

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `Cả nhóm` (Follow/Duyệt: `Cả nhóm`) |
| Phụ thuộc | [2.6](task-2-6-report-audit-export.md) (`N`), [3.5](task-3-5-e2e-hardware-verification.md) (`P`), [5.1](task-5-1-live-demo-script.md) (`Cả nhóm`) — cần hệ thống hoàn chỉnh và kịch bản demo để quay đúng luồng |
| Lịch dự kiến | `2027-01-02` → `2027-01-03` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-04` |
| Nơi làm | Video lưu Drive + bản offline máy trình chiếu; checklist ngắn trong `docs/plans/` |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Quay sẵn video demo hoàn chỉnh theo kịch bản `5.1` (quay đồng thời Web + mạch Yolo:Bit thật) và kiểm thử xong phương án dự phòng khi Wi-Fi hội trường yếu, Render ngủ hoặc phần cứng gặp sự cố.
- **Đầu ra:**
  - Link video dự phòng (chạy trơn tru đủ 5 Module, có âm thanh/phụ đề rõ ràng) + bản lưu offline trên laptop demo.
  - Checklist dự phòng rủi ro ngắn gọn kèm xác nhận đã thử nghiệm thực tế chuyển đổi dự phòng thành công.

## Tài liệu tham khảo

- `docs/USE_CASES.md`, `docs/ARCHITECTURE.md`, kịch bản `5.1`
- Mã liên quan: `UC-06`, `UC-08`, `UC-11`, `UC-12`, `NFR-01`, `NFR-03`

## Cần làm

- [ ] Quay hoàn chỉnh 1 lượt Live Demo mượt mà bám sát kịch bản `5.1` (ưu tiên thấy rõ cả thao tác Web lẫn phản hồi Relay/LCD trên mạch thật).
- [ ] Kiểm thử phương án mạng dự phòng (hotspot 4G), đánh thức Render trước giờ demo và phương án chạy local simulator nếu mạch lỗi.
- [ ] Chép sẵn video bản offline + bộ cài local lên laptop trình chiếu và báo link video cho cả nhóm.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Gợi ý mô hình dự phòng 3 lớp: (1) dùng 4G riêng + ping URL Render trước 10–15 phút để tránh độ trễ cold-start, (2) bật local simulator nếu cáp/mạch lỗi đột ngột, (3) chiếu video offline nếu mất hẳn Internet. Có thể quay màn hình kết hợp camera điện thoại rồi ghép song song cho dễ xem.
- **Ranh giới / Hỏi lại trước khi:** Commit file video dung lượng lớn vào Git repo (chỉ lưu link Drive và file offline); để lộ API key/mật khẩu trong khung hình quay.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: cả nhóm xem được video rõ nét, khớp `5.1`, và đã test thực tế ít nhất 1 lần thao tác chuyển nóng sang dự phòng trong `< 30 giây`.
- [ ] Đã cập nhật checklist/link video để phục vụ tổng duyệt `5.5`.
