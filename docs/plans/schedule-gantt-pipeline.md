# Lịch thực thi, Pipeline DAG & Calendar Gantt Chart (`2026-12-28` → `2027-01-05`)

> Đồng bộ trực tiếp từ 29 phiếu giao việc trong `docs/plans/task-*.md`. Quỹ lịch **9 ngày liên tục (không nghỉ `01/01`)**.

## 1. Tổng quan & Đường găng (Critical Path)

- **Tổng khối lượng:** `29` phiếu (`N`: `8`, `P`: `5`, `Q`: `4`, `H`: `2`, `Cả nhóm`: `10`).
- **2 nhánh đường găng song song quyết định hạn `2027-01-05`:**
  1. **Nhánh CSDL & HTTT:** `1.1 → 1.2 → 2.5 → 2.6 → 4.4 → 4.5 → 5.5`
  2. **Nhánh IoT & Phần cứng:** `3.1 → 3.2 → 1.6 / 3.4 → 3.5 → 4.4 / 5.2 → 4.5 / 5.3 → 5.5`

## 2. Pipeline phụ thuộc (DAG)

```mermaid
flowchart LR
  subgraph G1["Nhóm 1: Backend & CSDL"]
    t11["1.1 DB ERD & ADR (N)"]
    t12["1.2 PostgreSQL (N)"]
    t13["1.3 Auth & RBAC (P)"]
    t14["1.4 Audit Log (P)"]
    t15["1.5 Admin CRUD (P)"]
    t16["1.6 Auto/Sched/RT (Q)"]
    t17["1.7 Anomaly (Q)"]
  end

  subgraph G2["Nhóm 2: Trọng tâm HTTT"]
    t21["2.1 Câu hỏi NV (N)"]
    t22["2.2 Metric/KPI (N)"]
    t23["2.3 Chọn Chart (N)"]
    t24["2.4 Data Story (N)"]
    t25["2.5 KPI thật (N)"]
    t26["2.6 Export & Log (N)"]
  end

  subgraph G3["Nhóm 3: IoT & Phần cứng"]
    t31["3.1 IoT ADR (Q)"]
    t32["3.2 Sync BE-GW (Q)"]
    t33["3.3 Firmware (H)"]
    t34["3.4 Gateway (H)"]
    t35["3.5 E2E HW (P)"]
  end

  subgraph G4["Nhóm 4: Báo cáo LaTeX"]
    t41["4.1 Ch 1-3 (P)"]
    t42["4.2 Thiết kế (Cả nhóm)"]
    t43["4.3 Hiện thực (Cả nhóm)"]
    t44["4.4 Thực nghiệm (Cả nhóm)"]
    t45["4.5 TLTK & PDF (Cả nhóm)"]
    t46["4.6 PROGRESS (Cả nhóm)"]
  end

  subgraph G5["Nhóm 5: Slide & Demo"]
    t51["5.1 Kịch bản Demo (Cả nhóm)"]
    t52["5.2 Video dự phòng (Cả nhóm)"]
    t53["5.3 Slide (Cả nhóm)"]
    t54["5.4 Q&A (Cả nhóm)"]
    t55["5.5 Tổng duyệt (Cả nhóm)"]
  end

  t11 --> t12
  t12 --> t13
  t13 --> t14
  t13 --> t15
  t12 --> t16
  t32 --> t16
  t16 --> t17

  t21 --> t22
  t22 --> t23
  t23 --> t24
  t12 --> t25
  t23 --> t25
  t24 --> t25
  t14 --> t26
  t25 --> t26

  t31 --> t32
  t32 --> t33
  t31 --> t34
  t32 --> t34
  t16 --> t35
  t33 --> t35
  t34 --> t35

  t31 --> t41
  t11 --> t42
  t31 --> t42
  t32 --> t42
  t17 --> t43
  t26 --> t43
  t33 --> t43
  t34 --> t43
  t26 --> t44
  t35 --> t44
  t41 --> t45
  t42 --> t45
  t43 --> t45
  t44 --> t45
  t35 --> t46
  t45 --> t46

  t24 --> t51
  t35 --> t51
  t26 --> t52
  t35 --> t52
  t51 --> t52
  t44 --> t53
  t51 --> t53
  t44 --> t54
  t53 --> t54
  t45 --> t55
  t52 --> t55
  t53 --> t55
  t54 --> t55
```

## 3. Calendar Gantt Matrix (`█` = lịch dự kiến · `░` = buffer `+1 ngày` · `★` = đường găng)

| Phiếu | PIC | Duyệt/Follow | T2 28/12 | T3 29/12 | T4 30/12 | T5 31/12 | T6 01/01 | T7 02/01 | CN 03/01 | T2 04/01 | T3 05/01 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| [1.1](task-1-1-database-erd.md) ★ | `N` | `P` | █ | ░ | | | | | | | |
| [1.2](task-1-2-postgresql.md) ★ | `N` | `P` | █ | █ | ░ | | | | | | |
| [1.3](task-1-3-auth-rbac.md) | `P` | `Q` | | █ | █ | ░ | | | | | |
| [1.4](task-1-4-audit-log.md) | `P` | `Q` | | | █ | ░ | | | | | |
| [1.5](task-1-5-admin-crud.md) | `P` | `Q` | | | █ | █ | ░ | | | | |
| [1.6](task-1-6-automation-scheduler-realtime.md) ★ | `Q` | `P` / `H` | | | █ | █ | ░ | | | | |
| [1.7](task-1-7-anomaly-detection.md) | `Q` | `P` / `H` | | | | █ | █ | ░ | | | |
| [2.1](task-2-1-business-questions.md) | `N` | `P` | | | █ | ░ | | | | | |
| [2.2](task-2-2-kpi-metrics.md) | `N` | `P` | | | █ | ░ | | | | | |
| [2.3](task-2-3-chart-selection.md) | `N` | `P` | | | █ | █ | ░ | | | | |
| [2.4](task-2-4-data-story.md) | `N` | `P` | | | | █ | ░ | | | | |
| [2.5](task-2-5-dynamic-reports-kpi.md) ★ | `N` | `P` | | | | █ | █ | ░ | | | |
| [2.6](task-2-6-report-audit-export.md) ★ | `N` | `P` | | | | | █ | █ | ░ | | |
| [3.1](task-3-1-iot-architecture-adr.md) ★ | `Q` | `H` | █ | ░ | | | | | | | |
| [3.2](task-3-2-config-sync-design.md) ★ | `Q` | `H` | █ | █ | ░ | | | | | | |
| [3.3](task-3-3-firmware-yolobit.md) | `H` | `P` | | █ | █ | ░ | | | | | |
| [3.4](task-3-4-python-gateway.md) ★ | `H` | `P` | | | █ | █ | ░ | | | | |
| [3.5](task-3-5-e2e-hardware-verification.md) ★ | `P` | `Cả nhóm` | | | | | █ | █ | ░ | | |
| [4.1](task-4-1-report-sync-ch1-3.md) | `P` | `Cả nhóm` | █ | █ | ░ | | | | | | |
| [4.2](task-4-2-report-system-design.md) | `Cả nhóm` | `Cả nhóm` | | | | █ | █ | ░ | | | |
| [4.3](task-4-3-report-implementation.md) | `Cả nhóm` | `Cả nhóm` | | | | | █ | █ | ░ | | |
| [4.4](task-4-4-report-experiments-testing.md) ★ | `Cả nhóm` | `Cả nhóm` | | | | | | █ | █ | ░ | |
| [4.5](task-4-5-report-references-pdf.md) ★ | `Cả nhóm` | `Cả nhóm` | | | | | | | █ | █ | ░ |
| [4.6](task-4-6-update-progress.md) | `Cả nhóm` | `Cả nhóm` | | | | | | | | █ | ░ |
| [5.1](task-5-1-live-demo-script.md) | `Cả nhóm` | `Cả nhóm` | | | | | | █ | ░ | | |
| [5.2](task-5-2-demo-backup-video.md) ★ | `Cả nhóm` | `Cả nhóm` | | | | | | █ | █ | ░ | |
| [5.3](task-5-3-final-slides.md) ★ | `Cả nhóm` | `Cả nhóm` | | | | | | | █ | █ | ░ |
| [5.4](task-5-4-qa-preparation.md) | `Cả nhóm` | `Cả nhóm` | | | | | | | █ | █ | ░ |
| [5.5](task-5-5-full-rehearsal.md) ★ | `Cả nhóm` | `Cả nhóm` | | | | | | | | █ | ░ |

## 3b. Calendar Gantt theo người

### `N` — 8 phiếu (DB & HTTT)

| Phiếu | Duyệt/Follow | T2 28/12 | T3 29/12 | T4 30/12 | T5 31/12 | T6 01/01 | T7 02/01 | CN 03/01 | T2 04/01 | T3 05/01 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| [1.1](task-1-1-database-erd.md) ★ | `P` | █ | ░ | | | | | | | |
| [1.2](task-1-2-postgresql.md) ★ | `P` | █ | █ | ░ | | | | | | |
| [2.1](task-2-1-business-questions.md) | `P` | | | █ | ░ | | | | | |
| [2.2](task-2-2-kpi-metrics.md) | `P` | | | █ | ░ | | | | | |
| [2.3](task-2-3-chart-selection.md) | `P` | | | █ | █ | ░ | | | | |
| [2.4](task-2-4-data-story.md) | `P` | | | | █ | ░ | | | | |
| [2.5](task-2-5-dynamic-reports-kpi.md) ★ | `P` | | | | █ | █ | ░ | | | |
| [2.6](task-2-6-report-audit-export.md) ★ | `P` | | | | | █ | █ | ░ | | |

### `P` — 5 phiếu (Auth/Audit/CRUD, E2E & Ch 1–3)

| Phiếu | Duyệt/Follow | T2 28/12 | T3 29/12 | T4 30/12 | T5 31/12 | T6 01/01 | T7 02/01 | CN 03/01 | T2 04/01 | T3 05/01 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| [4.1](task-4-1-report-sync-ch1-3.md) | `Cả nhóm` | █ | █ | ░ | | | | | | |
| [1.3](task-1-3-auth-rbac.md) | `Q` | | █ | █ | ░ | | | | | |
| [1.4](task-1-4-audit-log.md) | `Q` | | | █ | ░ | | | | | |
| [1.5](task-1-5-admin-crud.md) | `Q` | | | █ | █ | ░ | | | | |
| [3.5](task-3-5-e2e-hardware-verification.md) ★ | `Cả nhóm` | | | | | █ | █ | ░ | | |

### `Q` — 4 phiếu (IoT ADR, Sync & Automation)

| Phiếu | Duyệt/Follow | T2 28/12 | T3 29/12 | T4 30/12 | T5 31/12 | T6 01/01 | T7 02/01 | CN 03/01 | T2 04/01 | T3 05/01 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| [3.1](task-3-1-iot-architecture-adr.md) ★ | `H` | █ | ░ | | | | | | | |
| [3.2](task-3-2-config-sync-design.md) ★ | `H` | █ | █ | ░ | | | | | | |
| [1.6](task-1-6-automation-scheduler-realtime.md) ★ | `P` / `H` | | | █ | █ | ░ | | | | |
| [1.7](task-1-7-anomaly-detection.md) | `P` / `H` | | | | █ | █ | ░ | | | |

### `H` — 2 phiếu (Firmware & Gateway)

| Phiếu | Duyệt/Follow | T2 28/12 | T3 29/12 | T4 30/12 | T5 31/12 | T6 01/01 | T7 02/01 | CN 03/01 | T2 04/01 | T3 05/01 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| [3.3](task-3-3-firmware-yolobit.md) | `P` | | █ | █ | ░ | | | | | |
| [3.4](task-3-4-python-gateway.md) ★ | `P` | | | █ | █ | ░ | | | | |

### `Cả nhóm` — 10 phiếu (Báo cáo LaTeX, Slide & Demo)

| Phiếu | Duyệt/Follow | T2 28/12 | T3 29/12 | T4 30/12 | T5 31/12 | T6 01/01 | T7 02/01 | CN 03/01 | T2 04/01 | T3 05/01 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| [4.2](task-4-2-report-system-design.md) | `Cả nhóm` | | | | █ | █ | ░ | | | |
| [4.3](task-4-3-report-implementation.md) | `Cả nhóm` | | | | | █ | █ | ░ | | |
| [4.4](task-4-4-report-experiments-testing.md) ★ | `Cả nhóm` | | | | | | █ | █ | ░ | |
| [5.1](task-5-1-live-demo-script.md) | `Cả nhóm` | | | | | | █ | ░ | | |
| [5.2](task-5-2-demo-backup-video.md) ★ | `Cả nhóm` | | | | | | █ | █ | ░ | |
| [4.5](task-4-5-report-references-pdf.md) ★ | `Cả nhóm` | | | | | | | █ | █ | ░ |
| [5.3](task-5-3-final-slides.md) ★ | `Cả nhóm` | | | | | | | █ | █ | ░ |
| [5.4](task-5-4-qa-preparation.md) | `Cả nhóm` | | | | | | | █ | █ | ░ |
| [4.6](task-4-6-update-progress.md) | `Cả nhóm` | | | | | | | | █ | ░ |
| [5.5](task-5-5-full-rehearsal.md) ★ | `Cả nhóm` | | | | | | | | █ | ░ |

## 4. Tải công việc theo ngày (`PIC × Ngày`, chỉ tính `Lịch dự kiến`)

| PIC | T2 28/12 | T3 29/12 | T4 30/12 | T5 31/12 | T6 01/01 | T7 02/01 | CN 03/01 | T2 04/01 | T3 05/01 | Tổng phiếu |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`N`** | 2 | 1 | **3** | **3** | 2 | 1 | 0 | 0 | 0 | `8` |
| **`P`** | 1 | 2 | **3** | 1 | 1 | 1 | 0 | 0 | 0 | `5` |
| **`Q`** | 2 | 1 | 1 | 2 | 1 | 0 | 0 | 0 | 0 | `4` |
| **`H`** | 0 | 1 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | `2` |
| **`Cả nhóm`** | 0 | 0 | 0 | 1 | 2 | **4** | **5** | **5** | 0 | `10` |

### Điểm điều phối cần canh sát
1. **Ngày `30/12`–`31/12` là đỉnh tải cá nhân (`N`: `3` việc/ngày, `P`: `3` việc ngày `30/12`):** `N` phải khóa xong `1.1–1.2` trước rồi mới chạy dồn `2.1–2.4` để không chặn `P` (`1.3–1.5`) và `Q` (`1.6–1.7`).
2. **Ngày `02/01`–`04/01` dồn sang nhóm `Cả nhóm` (`4–5` phiếu/ngày):** Chốt 1 người gom cuối cho từng file trọng yếu (`4.5` PDF, `5.2` video, `5.3` slide) chậm nhất sáng `02/01`.
3. **Ngày `05/01` là buffer cuối:** Không xếp thêm việc mới, chỉ dùng xử lý lỗi phát sinh từ tổng duyệt `5.5`.
