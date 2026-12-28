# Phiếu giao việc — `2.6` Xuất báo cáo (Excel, CSV, PDF) & lọc/xuất Nhật ký hoạt động

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `N` (Follow/Duyệt: `P`) |
| Phụ thuộc | [1.4](task-1-4-audit-log.md) (`P`), [2.5](task-2-5-dynamic-reports-kpi.md) (`N`) — cần Audit Log chuẩn hóa và dữ liệu báo cáo động thật |
| Lịch dự kiến | `2027-01-01` → `2027-01-02` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-03` |
| Nơi làm | Nhánh `feat/report-export` (`backend/`, `frontend/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Hoàn thiện xuất báo cáo đúng theo bộ lọc đang chọn ra **Excel (`.xlsx`), CSV và PDF** trên `SCR-06` (`< 3.0s`, `NFR-05`), đồng thời hoàn thiện lọc đa chiều và xuất file Nhật ký hoạt động trên `SCR-07` không lỗi font tiếng Việt.
- **Đầu ra:**
  - Chức năng xuất `.xlsx`/`.csv`/`.pdf` cho `SCR-06` và lọc/xuất dữ liệu cho `SCR-07`, kèm test API kiểm tra content-type/dữ liệu xuất đúng bộ lọc.
  - Link PR (CI xanh) + 1 ảnh chụp nhanh file PDF/Excel đã mở kiểm tra hiển thị tiếng Việt.

## Tài liệu tham khảo

- `AGENTS.md`, `backend/AGENTS.md`, `frontend/AGENTS.md`, `contracts/api.md`, `backend/requirements.txt`
- Mã liên quan: `UC-05`, `UC-12`, `UR-07`, `UR-08`, `SCR-06`, `SCR-07`, `FR-BE-08`, `FR-FE-05`, `NFR-05`

## Cần làm

- [ ] Hoàn thiện xuất `.xlsx` (tận dụng `openpyxl` sẵn có) và `.csv` (UTF-8 BOM để mở Excel không lỗi dấu) khớp 100% bộ lọc hiện tại trên `SCR-06`.
- [ ] Hiện thực xuất báo cáo PDF tổng hợp (`SCR-06`) đẹp, đầy đủ tiêu đề/bộ lọc/KPI/bảng và không lỗi font tiếng Việt.
- [ ] Hoàn thiện lọc đa chiều (`thời gian`, `Farm`, `Zone`, `user`, `event_type`, `device`, từ khóa) và xuất file cho `SCR-07`; đo tốc độ xuất `< 3.0s` (`NFR-05`) và pass `scripts/check.ps1`.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Tự chọn xuất PDF phía backend (như `reportlab`/`fpdf2` kèm font Unicode) hoặc phía frontend (`@media print` / `window.print()`). Cân nhắc tránh gói quá nặng (như Chromium/WeasyPrint full dependencies) làm chậm build và phình Docker image trên Render Free.
- **Ranh giới / Hỏi lại trước khi:** Thêm thư viện nặng khi chưa có ADR (Luật 4 `AGENTS.md`); sửa `contracts/api.md` khi chưa chốt nhóm; commit file `.xlsx` mẫu thật vào repo (bị `scripts/check.ps1` chặn); đụng `docs/sources/`, `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), cả 3 định dạng `.xlsx`/`.csv`/`.pdf` mở sạch không vỡ font tiếng Việt, xuất hoàn tất `< 3.0s`.
- [ ] Đã mở PR sạch để người follow nắm.
