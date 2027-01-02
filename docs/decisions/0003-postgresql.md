# 0003. Chuyển CSDL sang PostgreSQL và ERD chuẩn hóa

* Trạng thái: Đề xuất (chờ P duyệt)
* Ngày: 2026-12-28
* Người quyết định: N, P

## Bối cảnh

`docs/decisions/0001-tech-stack.md` chọn SQLite tạm thời cho prototype. Khi deploy, file SQLite nằm trên ổ đĩa tạm của container nên telemetry và Audit Log có thể mất sau mỗi lần khởi động lại, không đạt NFR-02. Schema cũ còn thiếu:

- quan hệ người dùng và Farm, quản lý phiên đăng nhập (FR-BE-09, NFR-04);
- giá trị cũ, giá trị mới và cơ chế chống sửa xóa Audit Log (FR-BE-07, NFR-02);
- khoảng trễ chống dao động (FR-BE-05) và mốc nhận dữ liệu cuối của thiết bị (FR-BE-03);
- lịch sử bật/tắt thiết bị để tính thời gian chạy bơm trong báo cáo (FR-FE-06);
- khóa ngoại cho `alerts.device_id`.

## Quyết định

1. **CSDL:** PostgreSQL 16 cho cả local, CI và deploy, thay SQLite. Không giữ nhánh SQLite song song.
2. **Truy cập dữ liệu:** driver `psycopg` 3 và SQL thuần, không dùng ORM. Code hiện tại đã viết SQL thuần nên cách này ít phải sửa nhất.
3. **Vận hành:**
   - Local: Docker `postgres:16`.
   - CI: service container `postgres:16` trong GitHub Actions.
   - Deploy: Neon Free, vì PostgreSQL miễn phí của Render hết hạn sau 30 ngày.
   - Kết nối qua biến môi trường `DATABASE_URL`; `.env.example` chỉ ghi tên biến.
4. **Khởi tạo schema:** một file SQL chạy lại nhiều lần không lỗi, không dùng công cụ migration.

## ERD

```mermaid
erDiagram
  users ||--o{ sessions : "đăng nhập"
  users ||--o{ user_farms : "được gán"
  farms ||--o{ user_farms : "có người phụ trách"
  farms ||--o{ zones : "gồm"
  zones ||--o{ devices : "lắp đặt"
  zones ||--o{ thresholds : "có ngưỡng"
  zones ||--o{ telemetry : "đo tại"
  zones ||--o{ alerts : "phát sinh"
  zones ||--o{ actuator_events : "diễn ra tại"
  devices ||--o{ telemetry : "gửi số đo"
  devices ||--o| actuator_states : "trạng thái hiện tại"
  devices ||--o{ actuator_events : "lịch sử bật tắt"
  devices ||--o{ schedules : "chạy theo lịch"
  devices |o--o{ alerts : "liên quan"

  users {
    int id PK
    text email UK
    text password_hash
    text full_name
    text role
    boolean is_active
    timestamptz created_at
  }
  sessions {
    uuid id PK
    int user_id FK
    timestamptz created_at
    timestamptz expires_at
    timestamptz revoked_at
  }
  farms {
    int id PK
    text name
    text location
    float8 total_area
    boolean is_active
    timestamptz created_at
  }
  user_farms {
    int user_id PK, FK
    int farm_id PK, FK
    timestamptz assigned_at
  }
  zones {
    int id PK
    int farm_id FK
    text name
    text crop_type
    float8 area_m2
    text description
    boolean is_active
    timestamptz created_at
  }
  devices {
    int id PK
    text hardware_uid UK
    text name
    text type
    jsonb metrics
    int zone_id FK
    text status
    timestamptz last_seen_at
    boolean is_simulated
    boolean is_active
    timestamptz created_at
  }
  actuator_states {
    int device_id PK, FK
    text state
    text mode
    timestamptz last_action_at
  }
  actuator_events {
    bigint id PK
    int device_id FK
    int zone_id FK
    text state
    text source
    timestamptz changed_at
  }
  telemetry {
    bigint id PK
    int zone_id FK
    int device_id FK
    text metric
    float8 value
    timestamptz recorded_at
  }
  thresholds {
    int id PK
    int zone_id FK
    text metric
    float8 warning_min
    float8 warning_max
    float8 danger_min
    float8 danger_max
    float8 hysteresis
    int cooldown_seconds
    jsonb auto_actions
  }
  schedules {
    int id PK
    int device_id FK
    time start_time
    int duration_minutes
    jsonb days_of_week
    boolean is_active
  }
  alerts {
    bigint id PK
    int zone_id FK
    int device_id FK
    text kind
    text metric
    text severity
    text message
    text status
    text note
    timestamptz created_at
    timestamptz resolved_at
  }
  audit_logs {
    bigint id PK
    timestamptz timestamp
    int user_id
    text user_name
    text role
    text event_type
    int farm_id
    int zone_id
    int device_id
    text farm_name
    text zone_name
    text device_name
    text action
    text details
    jsonb old_value
    jsonb new_value
    text ip_address
  }
```

## Quy tắc thiết kế

**Chuẩn hóa**

- Bỏ `alerts.farm_id` và `schedules.zone_id` vì suy ra được từ `zones` và `devices`. API vẫn trả hai trường này bằng `JOIN`.
- `telemetry.zone_id` và `actuator_events.zone_id` giữ lại có chủ đích: thiết bị có thể chuyển Zone, còn dữ liệu cũ phải thuộc Zone tại thời điểm đo.
- `audit_logs` lưu tên và mã tại thời điểm xảy ra, không đặt khóa ngoại, để bản ghi không đổi khi đối tượng gốc bị sửa hoặc xóa. Vì vậy bảng này không có đường nối trong ERD.
- Dùng `JSONB` cho danh sách nhỏ luôn đọc cả cụm: `devices.metrics`, `thresholds.auto_actions`, `schedules.days_of_week`, `audit_logs.old_value`, `audit_logs.new_value`.

**Ràng buộc**

- `CHECK` cho các cột có tập giá trị cố định (`role`, `status`, `state`, `mode`, `severity`, `kind`, `source`).
- `sessions`: hạn phiên không quá 24 giờ. Đăng xuất thì ghi `revoked_at`.
- `thresholds`: duy nhất theo `(zone_id, metric)`; `danger_min <= warning_min < warning_max <= danger_max`. `hysteresis` và `cooldown_seconds` mặc định 0, tức chưa bật chống dao động.
- `audit_logs`: trigger chặn `UPDATE`, `DELETE` và `TRUNCATE`.
- Người dùng, Farm, Zone, thiết bị: ngừng dùng bằng `is_active = false`. Khóa ngoại chặn xóa cứng khi còn dữ liệu liên quan.

**Index chính**

| Bảng | Index | Phục vụ |
| :--- | :--- | :--- |
| `telemetry` | `(zone_id, metric, recorded_at DESC)`, `(zone_id, recorded_at DESC)` | Số đo mới nhất, biểu đồ, báo cáo đa chỉ số |
| `thresholds` | `UNIQUE (zone_id, metric)` | So khớp ngưỡng mỗi khi có số đo |
| `audit_logs` | `(timestamp DESC)`, `(farm_id, timestamp DESC)`, `(user_id, timestamp DESC)` | Tra cứu và lọc nhật ký |
| `alerts` | `(zone_id, status, created_at DESC)` | Danh sách cảnh báo chưa xử lý |
| `actuator_events` | `(zone_id, changed_at)`, `(device_id, changed_at)` | Tính thời gian chạy thiết bị |

## Hệ quả

- Dữ liệu còn nguyên khi container khởi động lại; quy tắc quan trọng được chặn ngay ở tầng CSDL.
- Local và CI phải có PostgreSQL mới chạy được test.
- Neon Free tạm dừng khi không có truy cập, nên truy vấn đầu tiên sau đó chậm hơn. Cần mở ứng dụng trước giờ demo.
- `contracts/api.md` không đổi. Backend phải liệt kê cột tường minh thay cho `SELECT *` ở Audit Log, và giữ nguyên định dạng thời gian, `start_time` dạng `HH:MM` khi trả JSON.
- Trạng thái chờ ACK của lệnh điều khiển chưa có trong ERD này. Nếu phiếu 3.2 cần lưu, bổ sung bảng riêng bằng ADR sau.
