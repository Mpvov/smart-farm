# Phiếu giao việc — `4.5` Hoàn thiện Tài liệu tham khảo, rà soát trình bày và biên dịch PDF nộp

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `Cả nhóm` (Follow/Duyệt: `Cả nhóm`) |
| Phụ thuộc | [4.1](task-4-1-report-sync-ch1-3.md) (`P`), [4.2](task-4-2-report-system-design.md) (`Cả nhóm`), [4.3](task-4-3-report-implementation.md) (`Cả nhóm`), [4.4](task-4-4-report-experiments-testing.md) (`Cả nhóm`) — cần đủ toàn bộ chương trước khi rà soát và xuất PDF |
| Lịch dự kiến | `2027-01-03` → `2027-01-04` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-05` |
| Nơi làm | Nhánh `docs/report-final-pdf` (`report/main.tex`, `report/citations.bib`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Hoàn thiện Tài liệu tham khảo (`citations.bib`), bật trích dẫn trong toàn bài, rà sạch lỗi trình bày (mục lục, danh mục hình/bảng, tham chiếu chéo) và biên dịch file **PDF chính thức** sẵn sàng nộp cuối kỳ.
- **Đầu ra:**
  - `report/citations.bib` và `report/main.tex` hoàn chỉnh, không còn cảnh báo thiếu trích dẫn/tham chiếu (`??`), kèm file PDF nộp cuối kỳ.
  - Link PR (`scripts/check.ps1` xanh) + file/link PDF đã biên dịch để cả nhóm rà nhanh toàn bộ trang trước khi nộp (CI không tự biên dịch LaTeX).

## Tài liệu tham khảo

- `report/main.tex`, `report/citations.bib`, `docs/sources/`
- Mã liên quan: `UC-01`, `UC-13`, `NFR-01`, `NFR-06`

## Cần làm

- [ ] Bổ sung nguồn trích dẫn chuẩn (giáo trình, tài liệu chính thức FastAPI/PostgreSQL/MQTT/Yolo:Bit/ECharts) vào `report/citations.bib` và bật `\cite{...}` đúng chỗ.
- [ ] Biên dịch PDF, rà từng trang kiểm mục lục, danh mục hình/bảng, wireframe/UI Chương Thiết kế (`4.2`), bảng phân công đóng góp 4 thành viên (`L.O.4`), bảng tràn lề, hình mờ, lỗi đánh số và dấu `??`.
- [ ] Chạy `scripts/check.ps1` xanh và chốt bản PDF chính thức sẵn sàng nộp.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Tự chọn biên dịch trên Overleaf hoặc TeX Live local (`pdflatex`/`xelatex` + `bibtex`/`biber`); lưu ý giữ chuẩn trích dẫn đồng nhất (vd IEEE) cho toàn bộ mục trong `citations.bib`.
- **Ranh giới / Hỏi lại trước khi:** Thay đổi nội dung kỹ thuật cốt lõi trong các chương đã chốt ở `4.1`–`4.4` (chỉ chỉnh trình bày/chính tả/trích dẫn); commit các file tạm LaTeX (`.aux`, `.log`, `.bbl`, `.synctex.gz`); sửa `docs/sources/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), file PDF mở sạch không lỗi font tiếng Việt, không còn `??` và đủ Tài liệu tham khảo.
- [ ] Đã mở PR sạch kèm link/file PDF để người follow nắm.
