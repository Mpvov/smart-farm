# Phiếu giao việc — `1.2` Chuyển Database sang PostgreSQL

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm *(bị chặn bởi 1.1)* |
| PIC | `N` (Follow/Duyệt: `P`) |
| Phụ thuộc | [1.1](task-1-1-database-erd.md) (`N` — tự làm, `P` duyệt) — cần ERD chuẩn hóa và ADR chọn PostgreSQL (`docs/decisions/0003-*.md`) |
| Lịch dự kiến | `2026-12-28` → `2026-12-29` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2026-12-30` |
| Nơi làm | Nhánh `feat/db-postgresql` (chủ yếu `backend/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Thay hoàn toàn SQLite bằng **PostgreSQL thật** trên cả Local Dev, CI và môi trường Deploy/Demo theo ERD `1.1`, đảm bảo dữ liệu telemetry và Audit Log bền vững (không mất khi container ngủ/restart) và không còn nhánh SQLite song song.
- **Đầu ra:**
  - Backend chạy hoàn toàn trên PostgreSQL thật (kèm cấu hình chạy local/CI và biến môi trường mẫu trong `.env.example`).
  - Link PR (CI chạy test trên PostgreSQL xanh) + 1 ảnh hoặc ghi chú ngắn xác nhận bản deploy nối PostgreSQL thật và giữ nguyên dữ liệu sau restart.

## Tài liệu tham khảo

- `AGENTS.md`, `backend/AGENTS.md`, `contracts/api.md`, `docs/plans/phase-4-deploy.md`
- `docs/decisions/0001-tech-stack.md` và ADR PostgreSQL từ mục `1.1`
- Mã liên quan: `FR-BE-06`, `FR-BE-10`, `FR-BE-11`, `NFR-02`, `NFR-05`

## Cần làm

- [ ] Chạy test hiện có để khóa hành vi cũ trước khi thay tầng DB.
- [ ] Chuyển tầng dữ liệu Backend sang PostgreSQL theo ERD `1.1` (khởi tạo schema, index, seed dữ liệu mẫu chạy lại không lỗi).
- [ ] Đưa test backend & API contract (local + CI) chạy trực tiếp trên PostgreSQL thật và pass `scripts/check.ps1`.
- [ ] Nối DB PostgreSQL thật cho môi trường deploy/demo và kiểm chứng dữ liệu còn nguyên sau khi restart.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết cách làm):**
  - *Thư viện & Dev local:* Tự chọn driver/ORM (`psycopg`, `SQLAlchemy`, ...) và cách chạy DB local (Docker `postgres:16`, Postgres cài máy, hay DB cloud dev).
  - *Hosting DB cho bản deploy:* Không bắt buộc đổi khỏi Render — có thể nối **Neon Free** (có sẵn IPv4/SSL, không hết hạn 30 ngày) hoặc **Supabase Free** (lưu ý bẫy: Render gọi IPv4 nên phải dùng **Supavisor IPv4 Pooler**, không dùng Direct IPv6, và Supabase tự pause sau 7 ngày). Tránh Render Free Postgres nếu muốn giữ quá 30 ngày. Nếu thấy đổi nền tảng deploy tiện hơn vẫn có thể đề xuất.
- **Ranh giới / Hỏi lại trước khi:** Chưa có ADR `0003` trong `docs/decisions/` (Luật 4 `AGENTS.md`); đổi schema lệch ERD `1.1` hoặc đổi `contracts/api.md`; đụng `.env` thật, `docs/sources/`, `report/`; đổi nền tảng deploy khác hoặc chọn gói DB phát sinh chi phí.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**; không còn phụ thuộc `sqlite3` / `smartfarm.db`.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), CI chạy trên PostgreSQL xanh, và bản deploy giữ nguyên dữ liệu sau restart.
- [ ] Đã cập nhật `.env.example`, hướng dẫn chạy local và mở PR sạch để `P` nắm.
