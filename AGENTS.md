# Smart Farm — Luật cho Agent

Đọc file này trước. Làm trong thư mục nào thì đọc thêm `AGENTS.md` của thư mục đó.

## Layout

| Path | Chứa gì | Phụ trách |
| :--- | :--- | :--- |
| `frontend/` | UI + wireframe (`frontend/mockups/`). Gọi API theo `contracts/api.md` | P |
| `backend/` | API, CSDL, Audit Log, phân quyền | P |
| `gateway/` | UART Serial ↔ MQTT Adafruit IO | N, Q |
| `firmware/` | Code nạp vi điều khiển (đọc cảm biến, LCD, giao tiếp UART theo `contracts/uart.md`) | N, Q |
| `contracts/` | Format dữ liệu dùng chung: `contracts/uart.md`, `contracts/mqtt.md`, `contracts/api.md`, mẫu trong `contracts/samples/`, test | Cả nhóm duyệt |
| `docs/` | Use case, kiến trúc, quyết định, tiến độ | P |
| `scripts/` | `scripts/check.ps1`, `scripts/setup.ps1`, `scripts/worktree.ps1` | P |
| `report/` | Báo cáo LaTeX chính thức | P |

## Lệnh

- Lần đầu sau khi clone (bật Git hooks `.githooks/` và gắn junction Claude Code):
  `powershell -ExecutionPolicy Bypass -File scripts/setup.ps1`
- Kiểm trước khi báo xong (phải ra OK, exit 0):
  `powershell -ExecutionPolicy Bypass -File scripts/check.ps1`
- Quy trình git, worktree, hook: `CONTRIBUTING.md`
- Lỗi do môi trường (thiếu tool, quyền, port): báo lỗi và dừng, không tự đổi cấu hình máy.

## Luật cứng

1. Doc đi cùng code, trong cùng một commit:
   - Đổi format UART / MQTT / API: sửa `contracts/` + `contracts/samples/` + test.
   - Đổi hành vi (tính năng mới, sửa logic): sửa `docs/REQUIREMENTS.md`; commit message ghi ID, ví dụ `feat(gateway): FR-XX-NN đọc độ ẩm đất`.
   Vì: doc sửa "sau" thì không bao giờ được sửa; gateway và backend do người khác nhau viết, chỉ khớp nhau qua doc.
2. Không commit `.env` hay key thật. `.env.example` chỉ chứa tên biến, không chứa giá trị thật.
   Vì: có AIO key là điều khiển được thiết bị thật.
3. Chỉ làm màn hình và use case có trong `docs/USE_CASES.md`.
   Vì: phạm vi bám barem môn học; màn ngoài danh sách không được điểm và tốn thời gian.
4. Không đổi CSDL, thêm thư viện lớn hay chốt giao thức realtime khi chưa có file trong `docs/decisions/` (chưa có = prototype tạm thời, phải tách qua adapter). Chỉ đọc `docs/decisions/` khi đụng các phần này — không đọc khi sửa cục bộ.
   Vì: tránh đổi nền tảng giữa chừng, tránh hiểu nhầm prototype là chính thức, và không tốn context đọc quyết định không liên quan.
5. Không sửa `report/` khi chưa được yêu cầu.
   Vì: report là bản nộp chính thức.
6. Mỗi việc một branch từ `origin/main` (chưa có remote thì từ `main`); rebase, không merge `main` vào branch; không commit thẳng lên `main` (hook chặn). Chi tiết: `CONTRIBUTING.md`.
   Vì: nhiều người và nhiều agent cùng sửa một repo; lịch sử thẳng thì dễ đọc và dễ hoàn tác.
7. Thư mục mới ở gốc repo: thêm một dòng vào bảng Layout, tạo `<thư mục>/AGENTS.md` và `<thư mục>/CLAUDE.md` (chỉ chứa `@AGENTS.md`). Ngoại lệ: `docs/`, `scripts/`, `report/`.
   Vì: agent chỉ biết luật của thư mục khi file đó tồn tại; check.ps1 kiểm luật này.
8. Không làm hỏng phần khác:
   - Sửa bug: viết test tái hiện bug trước (thấy đỏ), rồi mới sửa code.
   - Sửa code chưa có test: viết test giữ hành vi cũ trước khi sửa.
   - Chỉ sửa assert khi FR đổi; commit ghi ID FR và lý do.
   - Không xoá test. Không skip. xfail chỉ dùng dạng strict=True, reason="BUG FR-..." hoặc "CHUA LAM FR-...".
   - Test đỏ ngoài phạm vi việc của bạn: dừng, báo người.
   Vì: phần khác do người khác viết; test của họ là cách duy nhất biết mình làm hỏng gì.

## Khi nào hỏi, khi nào tự làm

- Phải hỏi trước: đổi contract, đổi CSDL, thêm màn hình hay use case, đụng secret, sửa file ngoài thư mục được giao.
- Tự quyết: tên biến, cách tổ chức code bên trong module, nội dung test.
- Phải kiểm tài liệu chính thức (web) trước khi dùng: API Adafruit IO, thư viện ngoài, phiên bản tool. Ghi link nguồn trong câu trả lời.

## Làm việc theo phiếu (`docs/plans/`)

Khi được giao một phiếu trong `docs/plans/`:
1. **Trước khi làm:** đọc phiếu và `docs/plans/status.json`. Nếu mục ở dòng `Phụ thuộc` chưa nằm trong `done`, dừng lại báo rõ đang bị chặn bởi phiếu/PIC nào và hỏi trước khi làm.
2. **Khi làm:** tạo nhánh từ `origin/main` đúng tên ở mục `Nơi làm`, giữ đúng phạm vi trong mục `Lưu ý`.
3. **Trước khi mở PR:** thêm mã phiếu (vd `"1.2"`) và `updated_at` vào `docs/plans/status.json` trong cùng PR (để khi người duyệt bấm Squash and merge, trang tiến độ tự cập nhật) rồi chạy `scripts/check.ps1` ra `OK`.
4. **Khi báo xong:** tự tìm ngược tên file phiếu hiện tại trong `docs/plans/` để xác định các phiếu phụ thuộc vào nó, rồi in sẵn mẫu tin nhắn 2 dòng để người làm copy gửi nhóm:
   `Xong <mã> (<tên ngắn>) — PR #<số> (check.ps1 OK). Nhờ <Người duyệt/Follow> duyệt & merge. Sau merge mở khóa: <mã> (<PIC>), ...`

## Tài liệu

Bản đồ tài liệu: `docs/README.md`. Mỗi loại thông tin chỉ ở một file trong bảng đó. Tra bảng trước khi ghi gì vào docs.
