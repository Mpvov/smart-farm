# Phiếu giao việc — `1.7` Phát hiện bất thường thiết bị

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `Q` (Duyệt: `P`, Follow: `H`) |
| Phụ thuộc | [1.6](task-1-6-automation-scheduler-realtime.md) (`Q`) — dùng chung vòng kiểm tra nền và kênh đẩy cảnh báo realtime |
| Lịch dự kiến | `2026-12-31` → `2027-01-01` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-02` |
| Nơi làm | Nhánh `feat/anomaly-detection` (`backend/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Tự động phát hiện và cảnh báo 2 loại bất thường: thiết bị mất kết nối (`OFFLINE`) và cơ cấu chấp hành đang chạy (`ON`) nhưng chỉ số cảm biến mục tiêu không đổi trong cửa sổ quan sát.
- **Đầu ra:**
  - Logic phát hiện bất thường tích hợp vào vòng nền backend kèm chống spam alert trùng lặp và unit test tái hiện cả 2 kịch bản.
  - Link PR (CI chạy test xanh).

## Tài liệu tham khảo

- `AGENTS.md`, `backend/AGENTS.md`, `docs/REQUIREMENTS.md`, `docs/USE_CASES.md`, `backend/main.py`
- Mã liên quan: `UC-07`, `UC-11`, `UR-04`, `UR-05`, `SCR-02`, `SCR-03`, `SCR-05`, `FR-BE-02`, `FR-BE-03`

## Cần làm

- [ ] Tự động chuyển trạng thái `OFFLINE` và sinh cảnh báo khi thiết bị quá hạn không gửi telemetry/heartbeat; tự khôi phục `ONLINE` khi có dữ liệu lại.
- [ ] Phát hiện bất thường khi thiết bị chấp hành bật (`ON`) nhưng cảm biến liên kết không biến thiên đủ sau khoảng thời gian quan sát (vd bơm hỏng, hết nước).
- [ ] Chống tạo alert trùng lặp liên tục khi sự cố chưa được xử lý và viết test kiểm chứng cả 2 kịch bản + luồng hồi phục.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Cho phép cấu hình timeout OFFLINE và cửa sổ quan sát qua biến môi trường để dễ rút ngắn lúc Live Demo (vd 30–60 giây thay vì chờ 5 phút); phân tách rõ mã loại sự cố để `SCR-05` hiển thị dễ hiểu.
- **Ranh giới / Hỏi lại trước khi:** Đổi format alert trong `contracts/api.md` khi chưa chốt nhóm; sửa `frontend/` ngoài phạm vi cần thiết, `docs/sources/`, hoặc `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), test pass đủ OFFLINE, thiết bị kẹt không đổi cảm biến, chống spam alert và khôi phục `ONLINE`.
- [ ] Đã cập nhật tài liệu liên quan (nếu đổi hành vi) và mở PR sạch để người follow nắm.
