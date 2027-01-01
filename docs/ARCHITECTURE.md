# KIẾN TRÚC HỆ THỐNG & LUỒNG DỮ LIỆU IOT (ARCHITECTURE)

> **Trạng thái hiện tại:** Đã chốt 4 quyết định kiến trúc IoT cốt lõi trong `docs/decisions/0004-iot-architecture.md` (EMQX Cloud Serverless TLS `8883`, USB-UART + Python Gateway, khai báo trước `hardware_uid` ở `SCR-10`, và SSE realtime) cùng đặc tả đồng bộ ngưỡng/lịch trình, luồng ACK thật và tự ngắt an toàn tại biên (`contracts/mqtt.md`, `contracts/uart.md`). Các nội dung mở rộng Production ở Phần II giữ vai trò tham chiếu báo cáo.
> **Tài liệu liên quan:** `docs/KNOWLEDGE.md`, `docs/REQUIREMENTS.md`, `docs/USE_CASES.md`, `docs/decisions/0001-tech-stack.md`, `docs/decisions/0002-ui-overview-defaults.md`, `docs/decisions/0003-postgresql.md`, `docs/decisions/0004-iot-architecture.md`, `contracts/uart.md`, `contracts/mqtt.md`, `contracts/api.md`.

---

## Phần I — Kiến trúc PoC Hiện hành (Đang áp dụng, bám `contracts/`)

### 1.1. Bối cảnh & 5 Module Bắt buộc (CO3111)

Hệ thống đáp ứng đầy đủ 5 module cốt lõi theo `docs/sources/de-bai.pdf`:

1. **Module 1:** Nhận dữ liệu cảm biến đầu vào (`FR-FW-01`, `FR-GW-02`, `FR-FE-01`).
2. **Module 2:** Kiểm tra ngưỡng & phát hiện bất thường (`FR-BE-01`, `FR-BE-02`, `FR-BE-03`).
3. **Module 3:** Điều khiển thiết bị đầu ra tự động & thủ công (`FR-GW-03`, `FR-GW-04`, `FR-BE-04`, `FR-BE-05`, `FR-FE-04`).
4. **Module 4:** Ghi nhận nhật ký hoạt động độc lập (`FR-BE-06`, `FR-BE-07`, `FR-FE-05`).
5. **Module 5:** Data Dashboard trực quan hóa trạng thái, lịch sử và báo cáo động đa chiều HTTT (`FR-BE-08`, `FR-FE-06`, `FR-FE-07`).

### 1.2. Nguyên lý 4 tầng tách biệt (`docs/sources/guides/giao-trinh-iot-python.pdf`)

```mermaid
flowchart LR
  HW["Cảm biến / Relay<br/>(Zone PoC hiện trường)"] <-- "I2C / ADC / GPIO" --> MCU["Vi điều khiển Yolo:Bit<br/>(UART 115200 bps)"]
  MCU <-- "Khung !ZONE:KEY:VAL#" --> GW["Python Gateway<br/>(pyserial + paho-mqtt)"]
  GW <-- "MQTT Outbound<br/>Port 8883 (TLS)" --> BRK["MQTT Broker<br/>(EMQX Cloud Serverless)"]
  BRK <-- "MQTT Worker<br/>+ Rule Engine" --> BE["FastAPI Backend + DB<br/>(backend/main.py)"]
  BE <-- "HTTPS REST + JWT<br/>& SSE" --> WEB["Responsive Web App<br/>(SCR-01..SCR-10)"]
```

1. **Vi điều khiển (Yolo:Bit + Cảm biến/Relay):** Đọc cảm biến định kỳ (`5` giây/lần), đóng gói bản tin dạng `!1:TEMP:28#` qua **USB Serial (UART 115200 bps)** (`contracts/uart.md`); lắng nghe lệnh `!1:PUMP:ON#` để đóng/ngắt Relay bơm, quạt, đèn (`FR-FW-01`).
2. **IoT Gateway (Python `pyserial` + `paho-mqtt`):** Đọc và cắt khung `! ... #` từ cổng COM, lọc dữ liệu nhiễu rồi Publish lên MQTT Broker (`FR-GW-02`); đồng thời Subscribe topic lệnh để đẩy ngược xuống cổng COM (`FR-GW-03`).
3. **MQTT Broker:** Đóng vai trò trung gian Publish/Subscribe theo Topic; chốt chính thức dùng **EMQX Cloud Serverless (Forever Free, TLS `8883`)** theo `docs/decisions/0004-iot-architecture.md` và bộ topic tách biệt `telemetry` / `cmd` / `ack` / `status` trong `contracts/mqtt.md`.
4. **FastAPI Backend + Web App:** Lưu dữ liệu `telemetry` vào PostgreSQL (`docs/decisions/0003-postgresql.md`), chạy Rule Engine kiểm tra ngưỡng, quản lý lịch trình, ghi Audit Log độc lập và đẩy số liệu realtime qua **SSE** lên giao diện `SCR-01`..`SCR-10`.

### 1.3. Luồng A · Telemetry Uplink 7 chặng & Điểm tích hợp Simulator

Điểm mấu chốt giúp hệ thống hoạt động qua mạng Wi-Fi / 4G thông thường mà **không cần IP tĩnh hay mở port Router** là cả **Python Gateway** lẫn **FastAPI Backend** đều chủ động mở kết nối **Outbound TCP/TLS** ra MQTT Broker.

```mermaid
sequenceDiagram
  autonumber
  participant S as Cảm biến + Yolo:Bit (Farm)
  participant GW as Python Gateway (PC / Pi tại Farm)
  participant NET as Wi-Fi / 4G Nhà vườn (NAT Outbound)
  participant BRK as MQTT Broker (EMQX Cloud TLS 8883)
  participant BE as Backend FastAPI + DB
  participant UI as Web App SCR-02 (Trình duyệt)

  Note over S,GW: Cắm cáp USB-C (UART 115200 bps)
  S->>GW: Gửi khung chuỗi "!1:SOIL:42.5#" (mỗi 5s)
  GW->>GW: Ghép buffer !...#, lọc nhiễu (mất mạng -> lưu local queue)
  GW->>NET: MQTT PUBLISH QoS 1 (Outbound TLS 8883)
  NET->>BRK: Chuyển tiếp qua Internet tới Broker
  BRK-->>BE: Broker đẩy gói tin tới Worker đang Subscribe
  BE->>BE: Lưu telemetry -> Chạy Rule Engine (thresholds) -> Sinh alert / auto-action
  BE-->>UI: Đẩy realtime qua subscribeZoneTelemetry (SSE)
  UI->>UI: Cập nhật số 42.5%, đổi màu Cảnh báo, nối điểm ECharts
```

1. **Cảm biến → Yolo:Bit:** DHT20 giao tiếp I2C đo nhiệt độ/ẩm không khí; cảm biến ẩm đất và ánh sáng xuất áp analog qua ADC để firmware quy đổi ra `%` và `Lux`.
2. **Yolo:Bit → Python Gateway (`contracts/uart.md`):** Gửi chuỗi `!1:SOIL:42.5#` qua USB Serial `115200 bps` để chống cắt nửa gói.
3. **Xử lý biên tại Python Gateway:** `pyserial` gom đệm theo `! ... #`, loại giá trị lỗi (`FR-GW-02`). Nếu mất mạng, lưu hàng đợi cục bộ kèm timestamp (`NFR-03`); khi có mạng, `paho-mqtt` Publish QoS 1 lên Broker.
4. **Wi-Fi/4G Farm → MQTT Broker:** Router NAT kết nối outbound tới Broker (`8883` TLS hoặc `1883`), Broker kiểm tra credential/ACL và chuyển tiếp bản tin.
5. **MQTT Broker → FastAPI Backend:** Worker nền trong `lifespan` của `backend/main.py` subscribe dữ liệu, cập nhật trạng thái thiết bị `ONLINE`, lưu bảng `telemetry`, đối chiếu `thresholds` (`FR-BE-02`, `FR-BE-05`) để ghi `alerts` hoặc phát lệnh sang Luồng B, rồi đẩy sự kiện qua pub/sub nội bộ.
6. **Backend → Trình duyệt:** `subscribeZoneTelemetry()` trong `frontend/src/lib/api.ts` (giao thức **SSE** đã chốt theo `docs/decisions/0004-iot-architecture.md`) nhận gói mới theo từng `zone_id`.
7. **Hiển thị trên `SCR-02` (< 1–2s):** Cập nhật thẻ số, trạng thái ngữ nghĩa, mô tả đời thường và nối điểm mới trên ECharts.

> **Điểm tích hợp gọn với mã nguồn hiện tại:** `backend/simulator.py` đang mô phỏng đúng Chặng 1–4. Khi đấu nối Yolo:Bit thật cho Zone PoC, toàn bộ Frontend (`SCR-01`..`SCR-10`) và REST API giữ nguyên — chỉ bổ sung thêm 1 MQTT Subscriber Worker (~60 dòng `paho-mqtt`) tại `backend/main.py` cho Zone gắn phần cứng thật.

### 1.4. Luồng B (Command & ACK Thật) & Luồng C (Đồng bộ Ngưỡng/Lịch & Chịu lỗi Biên)

#### Phân vai thực thi Ngưỡng & Lịch trình (Centralized Backend + Edge Safety Cutoff)

Để giữ một nguồn chân lý duy nhất trên PostgreSQL (`docs/decisions/0003-postgresql.md`), đồng bộ ngay khi bấm **Apply** (`UC-09`, `UC-10`) và tránh nhân bản logic lịch trình phức tạp xuống thiết bị biên, hệ thống phân vai rạch ròi giữa Backend và Gateway:

| Tầng | Trách nhiệm chính | Hành vi khi mất kết nối Internet |
| :--- | :--- | :--- |
| **Backend (`1.6`)** | Chạy **Rule Engine** so khớp ngưỡng (`FR-BE-01`, `FR-BE-02`, `FR-BE-05`, có `hysteresis` và `cooldown_seconds`), chạy **Scheduler** lịch trình (`FR-BE-04`), tôn trọng ưu tiên chế độ `MANUAL`/`AUTO`, quản lý hàng đợi chờ ACK trong bộ nhớ (`pending_commands`) và ghi `audit_logs` (`FR-BE-06`, `FR-BE-07`). | Ngừng nhận telemetry từ Zone thật; sau quá hạn heartbeat hoặc nhận LWT `OFFLINE` trên `smartfarm/zones/{zone_id}/status` sẽ đánh dấu thiết bị `OFFLINE` và sinh cảnh báo (`FR-BE-03`). |
| **Gateway (`3.4`)** | Không tự chạy Rule/Scheduler; chịu trách nhiệm: (1) chuyển tiếp lệnh `cmd` ↔ UART và trả xác nhận `ack` thật từ phần cứng; (2) **tự ngắt an toàn tại biên** theo `max_duration_sec` hoặc quá hạn mất mạng (`FR-GW-04`); (3) đệm tối thiểu `1.000` mẫu cảm biến kèm `ts` vào SQLite cục bộ và xả bù FIFO khi có mạng lại (`NFR-03`). | Mọi cơ cấu đang `ON` tiếp tục đếm ngược theo `max_duration_sec` và tự gửi `!1:<KEY>:OFF#` khi hết giờ hoặc quá `MAX_OFFLINE_ACTUATOR_SEC` (mặc định `900s`) để chống tràn nước/quá nhiệt. |
| **Firmware Yolo:Bit (`3.3`)** | Đọc cảm biến mỗi `5s` (`FR-FW-01`), ghép đệm khung `! ... #` đầy đủ khi đọc UART, thực thi đóng/ngắt Relay/LED/ALERT rồi gửi lại đúng khung xác nhận qua UART; phát còi/LED cảnh báo tại chỗ khi nhận `!1:ALERT:ON#` (`UR-04`). | Tiếp tục hiển thị LCD 16x2 tại chỗ và cho phép thao tác bật/tắt khẩn cấp bằng nút vật lý A/B trên mạch. |

> **Ghi chú về `pending_commands`:** Khớp với hệ quả đã nêu ở `docs/decisions/0003-postgresql.md`, trạng thái chờ ACK chỉ tồn tại ngắn hạn (`5s`) nên lưu **in-memory** trong `backend/mqtt_bridge.py`, không tạo thêm bảng PostgreSQL mới; mọi kết quả `CONFIRMED` hoặc `TIMEOUT` đều được ghi bền vào `audit_logs`.

#### Luồng B · Chuỗi trạng thái `PENDING` → `CONFIRMED` / `TIMEOUT` (`SCR-03` ↔ Yolo:Bit)

```mermaid
sequenceDiagram
  autonumber
  participant UI as Web App SCR-03
  participant BE as Backend FastAPI (mqtt_bridge)
  participant BRK as EMQX Cloud (TLS 8883)
  participant GW as Python Gateway
  participant MCU as Yolo:Bit (UART 115200)

  UI->>BE: POST /api/v1/devices/{id}/control {action: "ON", duration_minutes: 15}
  BE->>BE: Kiem tra RBAC, tao cmd_id, luu pending_commands (timeout 5s)
  BE->>BRK: PUBLISH smartfarm/zones/1/cmd/pump {cmd_id, action: "ON", max_duration_sec: 900, source: "MANUAL"}
  BE-->>UI: HTTP 200 {ack_status: "PENDING", cmd_id} (khong tra cung SUCCESS)
  BRK-->>GW: Chuyen lenh tu topic cmd/pump
  GW->>GW: Bat timer tu ngat max_duration_sec & cho UART ACK (3s)
  GW->>MCU: Gui UART "!1:PUMP:ON#"
  alt Mach phan hoi trong han (< 2s)
    MCU->>MCU: Dong Relay bom
    MCU->>GW: Tra khung xac nhan UART "!1:PUMP:ON#"
    GW->>BRK: PUBLISH smartfarm/zones/1/ack/pump {cmd_id, state: "ON", status: "CONFIRMED", ts}
    BRK-->>BE: Nhan ACK tu topic ack/pump
    BE->>BE: Xoa pending_commands, cap nhat actuator_states + actuator_events + audit_logs
    BE-->>UI: SSE event: actuator_state {ack_status: "CONFIRMED", state: "ON"}
  else Rut cap / mat phan hoi (qua 3s tai GW hoac 5s tai BE)
    GW-->>BRK: (Neu GW con mang) PUBLISH ack/pump {cmd_id, state: "OFF", status: "TIMEOUT", ts}
    BE->>BE: Het han 5s -> xoa pending_commands, giu nguyen state cu, ghi audit_logs loi
    BE-->>UI: SSE event: actuator_state {ack_status: "TIMEOUT"}
  end
```

* **Thiết bị giả lập (`is_simulated = true`):** Không đi qua EMQX/Gateway, Backend phản hồi ngay `ack_status = "SUCCESS"` để các Zone mô phỏng giữ nguyên trải nghiệm tức thì.
* **Tách topic triệt tiêu echo loop:** Backend chỉ publish `cmd/*` và subscribe `ack/*`; Gateway chỉ subscribe `cmd/*` và publish `ack/*`. Thao tác nút vật lý trên Yolo:Bit đi qua `ack/*` với `cmd_id: null`, `status: "LOCAL"`; tự ngắt an toàn tại Gateway đi qua `ack/*` với `cmd_id: null`, `status: "SAFETY_TIMEOUT"`.
* **Cảnh báo nguy hiểm tại chỗ (`UR-04`, `3.3`):** Khi Backend phát sinh cảnh báo mức `CRITICAL`, ngoài việc đẩy SSE `event: alert` lên `SCR-05`, Backend gửi `action: "ON"` tới `smartfarm/zones/{zone_id}/cmd/alert` → Gateway đẩy `!1:ALERT:ON#` xuống Yolo:Bit bật còi/LED; khi cảnh báo được xử lý hoặc chỉ số về ngưỡng an toàn, Backend gửi `OFF` → `!1:ALERT:OFF#`.

#### Luồng C · Đồng bộ Ngưỡng/Lịch khi bấm Apply & Xả bù Offline (`SCR-04`, `NFR-03`)

* **Khi bấm Apply ở `SCR-04` (`UC-09`, `UC-10`):** Backend lưu cấu hình mới vào PostgreSQL (`thresholds` / `schedules`), ghi `audit_logs`, và đánh giá lại ngay số đo mới nhất của Zone để phát lệnh tức thì nếu trạng thái hiện tại đã vi phạm ngưỡng mới.
* **Khi đứt Internet và khôi phục (`NFR-03`):** Gateway lưu mọi gói cảm biến từ UART vào `gateway/offline_queue.py` (SQLite, tối thiểu `1.000` bản ghi kèm `ts`). Khi EMQX kết nối lại, Gateway phát `status = "ONLINE"` (`Retain = true`), đồng bộ trạng thái chấp hành sau ngắt an toàn (nếu có) và xả bù toàn bộ hàng đợi cảm biến theo thứ tự FIFO lên `smartfarm/zones/{zone_id}/telemetry` giữ nguyên `ts` đo gốc.

---

## Phần II — Cơ sở Kỹ thuật, Định hướng Production & Đối chiếu `dadn.pdf`

> **Phạm vi:** Phần này tổng hợp phân tích kỹ thuật phục vụ viết báo cáo và mở rộng sản phẩm thương mại; chưa bắt buộc cài đặt toàn bộ cơ chế (như SoftAP, Claim Code QR, LoRa, Device Shadow đầy đủ) trong phạm vi đồ án PoC nếu chưa được chốt ở Phần III.

### 2.1. Giới hạn Adafruit IO Free Tier & Lý do Bỏ Node-RED

* **Trần cứng của Adafruit IO Free Tier (theo tài liệu chính thức):**
  1. Tối đa **10 Feeds / tài khoản**: 1 Zone dùng 6 đại lượng/chấp hành (`TEMP`, `HUMI`, `SOIL`, `LIGHT`, `PUMP`, `LED`) đã chiếm 6/10 feeds, không thể mở rộng động `1..N` thiết bị cho nhiều Farm/Zone.
  2. Tối đa **30 điểm dữ liệu / phút** (gộp toàn tài khoản): nhiều cảm biến gửi chu kỳ ngắn sẽ chạm ngưỡng `/throttle` và bị khóa tạm kết nối.
  3. Phải gọi REST API tạo Feed trước khi gửi dữ liệu cho thiết bị mới.
* **Phương án thay thế đã chốt (EMQX Cloud Serverless Free + FastAPI):**
  * Không giới hạn cấu trúc Topic phân cấp (ví dụ `smartfarm/zones/{zone_id}/telemetry`), không dính trần 30 điểm/phút: **EMQX Cloud Serverless Forever Free** cung cấp `1` triệu session-minutes/tháng, `1` GB traffic/tháng, tối đa `1.000` kết nối đồng thời qua TLS `8883` (đặt Spend Limit = `0`). Lưu ý: **HiveMQ Cloud Serverless** đã ngừng hoạt động (EOL `2026-12-31`), và tự host Mosquitto đòi hỏi VPS mở raw TCP `1883`/`8883` ngoài phạm vi Render Free (xem `docs/decisions/0004-iot-architecture.md`).
  * Topic sinh động khi Publish/Subscribe nên không cần gọi API tạo Feed lúc đăng ký thiết bị tại `SCR-10`.
* **Lý do không dùng Node-RED:** FastAPI Backend đã đảm nhiệm REST API, Rule Engine, Scheduler, CSDL và Audit Log độc lập. Đưa Node-RED vào giữa Broker và Backend sẽ tạo thêm tầng trùng lặp logic và gây khó đồng bộ trạng thái.

### 2.2. Quy trình Onboarding Khách hàng Môi trường Production (Tham chiếu)

Để khách hàng ngoài đồng tự lắp thiết bị trong ~3 phút mà **không gõ code hay sửa `.env`**:

1. **Tại xưởng (1 lần):** Nạp sẵn firmware cố định + **`Hardware UID` duy nhất** (ví dụ `SF_GW_1024`) + **`Claim Code` ngẫu nhiên** vào Flash; không nạp sẵn Wi-Fi hay mật khẩu MQTT dùng chung; lưu bản ghi `UNCLAIMED` (`uid`, `claim_code_hash`) ở Backend và dán tem QR lên vỏ hộp.
2. **Tại nông trại (3 bước khách hàng thao tác):**
   * *Bước 1 (Cấp mạng):* Cắm nguồn → bắt Wi-Fi cấu hình tạm (SoftAP/BLE Provisioning) nhập Wi-Fi nhà vườn hoặc dùng SIM 4G công nghiệp.
   * *Bước 2 (Ghép Farm/Zone):* Quét QR / nhập `UID + Claim Code` trên `SCR-10` để gắn thiết bị vào Farm/Zone (`SCR-09`).
   * *Bước 3 (Cấp định danh MQTT riêng):* Backend xác thực Claim Code, cấp MQTT credential / chứng chỉ mTLS riêng kèm luật **Broker ACL** khóa chặt phạm vi topic của thiết bị; thiết bị kết nối **MQTT over TLS (port 8883)** kèm gói **LWT** (`OFFLINE`) và bật cờ `Retain = true` cho bản tin **Device Shadow (`desired` / `reported`)** trên topic config.

### 2.3. Hạ tầng Ngoài trời (Outside Farm), `BROKER_HOST` & Phản biện Cơ chế Claim

* **Kết nối hiện trường Outside Farm:** Wi-Fi 2.4 GHz trên ESP32/Yolo:Bit chỉ phù hợp demo trong phòng hoặc gần nhà điều hành (30–50 m, suy hao mạnh qua mưa/tán cây và tốn pin). Chuẩn Production ngoài trời dùng **LoRa / LoRaWAN** (2–10 km) hoặc **RS-485 có dây chống nhiễu** cho tầng *Cảm biến → Gateway*, và **4G/LTE** cho tầng *Gateway → Internet*.
* **Bắn thẳng Cloud Broker vs. Qua Gateway cục bộ:** PoC 1 kit Yolo:Bit cắm USB vào máy tính chạy Python Gateway gửi thẳng qua Python Gateway lên Cloud Broker (không cần cài thêm Local Mosquitto). Chỉ dựng Local Broker tại Gateway khi có nhiều mạch con dùng Wi-Fi LAN nội bộ hoặc cần chạy tự trị ngoài đồng khi đứt Internet.
* **Phản biện ý tưởng "thiết bị tự bắn `sf/{tenant}/{uid}/telemetry` để Server dò topic rồi popup Claim":** Không nên dùng vì gặp 2 lỗ hổng: (1) thiếu `{tenant}` khi thiết bị chưa từng gắn khách hàng (vấn đề con gà – quả trứng), và (2) nguy cơ giả mạo UID spam popup hoặc Claim nhầm thiết bị giữa các khách hàng (*Device Hijacking*). Trong phạm vi đồ án, phương án gọn và an toàn là **tạo trước `hardware_uid` ở `SCR-10`** để Backend chỉ nhận gói tin khớp danh sách đã đăng ký.
* **`BROKER_HOST` và nơi đặt Broker:** Phải cấu hình bằng **Tên miền (Domain)** (ví dụ `mqtt.smartfarm.vn` hoặc `*.hivemq.cloud`), tuyệt đối không hardcode IP để tránh phải nạp lại firmware khi đổi VPS và để cấp được chứng chỉ TLS 8883. Có thể tự host Mosquitto/EMQX bằng Docker trên VPS riêng (độ trễ gần 0ms, toàn quyền ACL) hoặc dùng HiveMQ/EMQX Cloud Free (tiện khi deploy Backend lên PaaS như Render/Railway).

### 2.4. Đối chiếu & Rút kinh nghiệm từ Báo cáo Mẫu (`docs/sources/past-reports/dadn.pdf`)

| Hạng mục | Thực tế trong `docs/sources/past-reports/dadn.pdf` | Khuyến nghị áp dụng cho Smart Farm |
| :--- | :--- | :--- |
| **Điểm nên học** | Kiến trúc Edge–Fog–Cloud chịu lỗi mất mạng (trang 27–30); tự ngắt bơm theo timeout (mục UC08 trong báo cáo mẫu); Hysteresis chống đóng/ngắt Relay liên tục; gửi Config `Retain=true`, hiển thị `Pending Sync` và đợi **ACK thật** mới cập nhật UI. | Áp dụng Hysteresis, timeout chống tràn, ACK thật và Retained Config vào thiết kế Gateway và phần giải pháp kỹ thuật trong báo cáo. |
| **Điểm không sao chép** | Stack quá nặng (Local Broker + Node-RED + Cloud Broker + Spring WebFlux + Redis Cluster + MongoDB Replica Set + AI — nhiều mục như 3.5, 3.6, 4.3 còn bỏ trống); mô hình `Greenhouse → Zone → Row` dư tầng với ngoài trời; thiếu RBAC Admin/Operator, Audit Log toàn hệ thống và Báo cáo động HTTT. | Giữ gọn theo hướng Ponytail Ultra: **Python Gateway → 1 MQTT Broker → FastAPI + SQLite/PostgreSQL → React**, giữ cấu trúc `Farm → Zone → Device` và bám trọng tâm HTTT. |
| **Điểm cải tiến** | Mã hóa cứng `z_{zone_id}/r_{row_id}` vào MQTT Topic nên khi chuyển vị trí thiết bị phải cấu hình lại mạch. | Topic gắn theo **`device_uid`** (`sf/{tenant}/{device_uid}/telemetry`), ánh xạ thiết bị vào Zone bằng CSDL Backend để đổi Zone 1 chạm tại `SCR-10`. |

---

## Phần III — Quyết định Kiến trúc IoT đã chốt & Bàn giao Triển khai

### 3.1. Trạng thái 4 Open Questions (đã chốt trong `docs/decisions/0004-iot-architecture.md`)

- [x] **OQ-Broker:** Chốt chuyển sang **EMQX Cloud Serverless (Forever Free, Spend Limit = 0 USD, TLS `8883`)**, chu kỳ gửi cảm biến **`5` giây/lần** (đáp ứng `UR-01` <= `10` giây và `NFR-01` < `3.0` giây; loại HiveMQ Serverless do EOL `2026-12-31` và Mosquitto tự host do Render Free không hỗ trợ raw TCP). Topic và payload EMQX đã cập nhật đồng bộ trong `contracts/mqtt.md`.
- [x] **OQ-Link:** Chốt giữ **Yolo:Bit ↔ USB-UART (`115200 bps`, `contracts/uart.md`) ↔ Python Gateway** để tận dụng nguồn ổn định, bộ đệm offline `>= 1.000` mẫu (`NFR-03`) và tự ngắt an toàn tại biên (`FR-GW-04`).
- [x] **OQ-Provisioning:** Chốt giữ **khai báo trước `hardware_uid` ở `SCR-10`** (`FR-BE-11`), ánh xạ Zone bằng PostgreSQL; không triển khai Claim Code/SoftAP trong phạm vi đồ án.
- [x] **OQ-Realtime:** Chốt **SSE (Server-Sent Events)** trên `GET /api/v1/zones/{zone_id}/telemetry/stream` và `subscribeZoneTelemetry()` của `frontend/src/lib/api.ts`; mở rộng thêm sự kiện `alert`, `actuator_state` ở phiếu `1.6`.

### 3.2. Checklist Bàn giao Session Triển khai Phần cứng & Gateway

1. **Đọc trước khi code:** `docs/ARCHITECTURE.md` (file này), `docs/REQUIREMENTS.md` (`FR-FW-01`, `FR-GW-02`, `FR-GW-03`, `FR-GW-04`, `NFR-03`), `contracts/uart.md`, `contracts/mqtt.md`, `backend/main.py`, `backend/simulator.py`.
2. **Chốt Open Questions:** Cập nhật `docs/decisions/` (theo quy tắc đặt tên `NNNN-ten-ngan.md`) và sửa `contracts/mqtt.md` + `contracts/samples/` + test trong cùng commit nếu thay đổi topic hoặc payload.
3. **Thứ tự triển khai code:**
   1. `firmware/`: Đọc DHT20, độ ẩm đất, ánh sáng, LCD 16x2 (`FR-FW-01`), giao tiếp đúng khung `!1:KEY:VALUE#` ở `115200 bps`.
   2. `gateway/`: Python Gateway (`pyserial` + `paho-mqtt`) cấu hình Broker qua `.env`, bộ đệm offline ≥ 1.000 mẫu (`NFR-03`), gửi ACK và tự ngắt bơm theo timeout (`FR-GW-04`).
   3. `backend/`: Bổ sung MQTT Subscriber Worker trong `lifespan` của `backend/main.py` nhận telemetry thật vào DB, chạy Rule Engine và đẩy qua luồng realtime lên `SCR-02`.
4. **Kiểm chứng cuối:** Chạy `powershell -ExecutionPolicy Bypass -File scripts/check.ps1` và test End-to-End từ Yolo:Bit → `SCR-02` và `SCR-03` → Relay thật + Audit Log (`SCR-07`).
