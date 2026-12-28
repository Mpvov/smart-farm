# Phiếu giao việc — `4.3` Viết Chương Hiện thực hệ thống (LaTeX)

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `Cả nhóm` (Follow/Duyệt: `Cả nhóm`) |
| Phụ thuộc | [1.7](task-1-7-anomaly-detection.md) (`Q`), [2.6](task-2-6-report-audit-export.md) (`N`), [3.3](task-3-3-firmware-yolobit.md) (`H`), [3.4](task-3-4-python-gateway.md) (`H`) — cần 4 tầng mã nguồn hoàn chỉnh |
| Lịch dự kiến | `2027-01-01` → `2027-01-02` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-03` |
| Nơi làm | Nhánh `docs/report-implementation` (`report/section/`, `report/main.tex`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Viết hoàn chỉnh Chương Hiện thực hệ thống phủ đủ 4 tầng (`Firmware`, `Gateway`, `Backend`, `Frontend`) và làm nổi bật phân hệ Báo cáo động HTTT (câu hỏi → Metric → Chart → Story → Export).
- **Đầu ra:**
  - File chương mới trong `report/section/` đã gắn vào `report/main.tex`, mô tả đúng cấu trúc mô-đun, thuật toán/cơ chế cốt lõi và môi trường triển khai thật.
  - Link PR (`scripts/check.ps1` xanh).

## Tài liệu tham khảo

- `docs/ARCHITECTURE.md`, `docs/plans/phase-4-deploy.md`, `firmware/`, `gateway/`, `backend/`, `frontend/`, tài liệu `2.1`–`2.4`
- Mã liên quan: `FR-FW-01`, `FR-GW-02`, `FR-GW-03`, `FR-GW-04`, `FR-BE-05`, `FR-BE-08`, `FR-FE-06`, `FR-FE-07`

## Cần làm

- [ ] Viết phần hiện thực Firmware Yolo:Bit (`3.3`) và Python Gateway chịu lỗi biên (`3.4`).
- [ ] Viết phần hiện thực Backend FastAPI + PostgreSQL + RBAC/Audit Log/Automation/Anomaly (`1.2`–`1.7`) và triển khai Render + DB cloud.
- [ ] Viết phần hiện thực Frontend React + ECharts và nhấn mạnh phân hệ Báo cáo động HTTT (`2.1`–`2.6`).

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Mỗi người viết nháp đúng mảng mình làm (`H`: Firmware & Gateway, `N`: PostgreSQL & HTTT, `Q`: Automation & Anomaly, `P`: Auth/RBAC/Audit & Deploy) rồi ghép chung; chỉ trích dẫn đoạn thuật toán/pseudocode ngắn minh họa logic trọng tâm (hysteresis, offline queue, RBAC, tính KPI) thay vì dán dài mã nguồn thô.
- **Ranh giới / Hỏi lại trước khi:** Đưa thông tin nhạy cảm (API key, mật khẩu DB, chuỗi kết nối thật) vào báo cáo; viết khác với mã nguồn thực tế; sửa `docs/sources/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), chương biên dịch LaTeX sạch lỗi và mô tả khớp đúng code đang chạy.
- [ ] Đã mở PR sạch để người follow nắm.
