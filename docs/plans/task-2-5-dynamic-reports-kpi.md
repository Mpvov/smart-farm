# Phiếu giao việc — `2.5` Hiện thực số liệu thật, bộ lọc động và tùy biến hiển thị báo cáo

| Mục | Nội dung |
| :--- | :--- |
| Trạng thái | Chưa làm |
| PIC | `N` (Follow/Duyệt: `P`) |
| Phụ thuộc | [1.2](task-1-2-postgresql.md) (`N`), [2.3](task-2-3-chart-selection.md) (`N`), [2.4](task-2-4-data-story.md) (`N`) — cần PostgreSQL thật và đặc tả Metric/Chart/Story |
| Lịch dự kiến | `2026-12-31` → `2027-01-01` *(Bắt đầu → Mục tiêu xong)* |
| Buffer / Deadline | `+1 ngày` — Chốt cứng: `2027-01-02` |
| Nơi làm | Nhánh `feat/httt-dynamic-reports` (`backend/`, `frontend/`) |

## Mục tiêu & Đầu ra

- **Mục tiêu:** Thay toàn bộ số liệu tĩnh/mock trên `SCR-06` bằng KPI và biểu đồ tính **thật** từ PostgreSQL theo bộ lọc động (`Farm`, `Zone`, loại cây trồng, khoảng thời gian, chỉ số), hỗ trợ tùy biến hiển thị và đáp ứng hiệu năng `< 2.0s` cho `10.000` bản ghi (`NFR-05`).
- **Đầu ra:**
  - API tổng hợp báo cáo động trên `backend/` và giao diện `SCR-06` nối dữ liệu thật + tùy biến ẩn/hiện cột, chọn dạng biểu đồ trên `frontend/`, kèm test KPI và đo thời gian truy vấn.
  - Link PR (CI xanh) + 1 ảnh chụp `SCR-06` chạy số liệu thật để `P` duyệt khớp Metric/Chart/Story.

## Tài liệu tham khảo

- `AGENTS.md`, `backend/AGENTS.md`, `frontend/AGENTS.md`, `contracts/api.md`, `docs/decisions/0001-tech-stack.md`, tài liệu `2.2`–`2.4`
- Mã liên quan: `UC-12`, `UR-07`, `SCR-06`, `FR-FE-06`, `FR-FE-07`, `NFR-05`, `NFR-06`

## Cần làm

- [ ] Hiện thực truy vấn tổng hợp KPI/chuỗi thời gian từ PostgreSQL theo bộ lọc đa chiều (kiểm tra đúng với dữ liệu thật và rỗng).
- [ ] Nối dữ liệu thật lên `SCR-06`, đồng bộ trạng thái bộ lọc động và thêm tùy biến hiển thị (ẩn/hiện cột, bật/tắt chuỗi, đổi loại biểu đồ).
- [ ] Đo thử thời gian tổng hợp với tập dữ liệu `10.000` bản ghi (`< 2.0s`, `NFR-05`), kiểm hiển thị trên Desktop & Mobile (`360px`) và pass `scripts/check.ps1`.

## Lưu ý

- **Gợi ý & Option tham khảo (PIC tự quyết):** Tự chọn tối ưu truy vấn bằng SQL aggregation/index hoặc materialized view nếu cần; lưu bộ lọc bằng `useSearchParams` của React Router (đã chốt tránh `nuqs` ở `0001-tech-stack.md`); giữ chuẩn UI `frontend/AGENTS.md` (dùng `Select.tsx`/`Tooltip.tsx` tùy biến, chỉ dùng Apache ECharts).
- **Ranh giới / Hỏi lại trước khi:** Thêm màn hình ngoài `SCR-01`..`SCR-10`, thêm thư viện chart thứ hai, sửa `contracts/api.md` khi chưa chốt nhóm, hoặc đụng `docs/sources/`, `report/`.

## Xong khi nào

- [ ] Hoàn thành đủ mục **Cần làm** và **Đầu ra**.
- [ ] Đạt tiêu chí kiểm chứng: `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` trả về `OK` (exit `0`), KPI khớp SQL đối chiếu, tổng hợp `10.000` bản ghi `< 2.0s`, build frontend sạch lỗi.
- [ ] Đã mở PR sạch để người follow nắm.
