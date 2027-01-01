# 0004. Kiến trúc IoT, MQTT Broker (EMQX Cloud Serverless) và giao thức Realtime

* Trạng thái: Đề xuất (chờ H duyệt)
* Ngày: 2027-01-01
* Người quyết định: Q, H, P, N

## Bối cảnh

Phần III `docs/ARCHITECTURE.md` để mở 4 quyết định kiến trúc IoT (`OQ-Broker`, `OQ-Link`, `OQ-Provisioning`, `OQ-Realtime`) cần chốt trước khi thiết kế đồng bộ cấu hình/ACK (`3.2`) và triển khai Firmware (`3.3`), Gateway (`3.4`), Tự động hóa & Realtime (`1.6`).

Giai đoạn giữa kỳ dùng **Adafruit IO Free** làm cấu hình PoC mặc định trong `contracts/mqtt.md` (`15` giây/lần, `6` feeds). Khi bước vào nghiệm thu cuối kỳ, Adafruit IO Free bộc lộ các giới hạn trực tiếp đụng chỉ tiêu đề tài:

- **Trần 30 điểm dữ liệu/phút** (dùng chung REST và MQTT; vượt ngưỡng phát `/throttle`, burst vượt mức quá 20 bản tin/5 giây bị khóa tạm kết nối): với 4 cảm biến (`TEMP`, `HUMI`, `SOIL`, `LIGHT`), chu kỳ `10` giây theo `UR-01` đã chiếm `24` điểm/phút (gần như không còn biên cho lệnh/ACK), buộc phải nới lên `15` giây.
- **Tắc nghẽn đồng bộ bù offline (`NFR-03`):** xả `1.000` bản ghi đệm cục bộ ở trần `30` điểm/phút mất hơn `33` phút và dễ bị khóa kết nối nếu không bóp băng thông chặt.
- **Trần 10 feeds và topic phẳng (`<username>/feeds/<key>`):** hiện đã dùng `6/10` feeds; việc tách topic lệnh (`cmd`), phản hồi xác nhận thật (`ack`) và trạng thái thiết bị (`LWT`) khó mở rộng cho nhiều thiết bị động (`FR-BE-11`).

Đồng thời, rà soát tài liệu chính thức cho hai phương án thay thế từng nêu trong `docs/ARCHITECTURE.md` cho thấy:

- **HiveMQ Cloud Serverless (Free và PAYG)** đã chính thức ngừng hoạt động (**End-of-Life ngày `2026-12-31`**), không còn cho tạo cluster mới và các cluster cũ bị xóa sau hạn EOL.
- **Tự host Eclipse Mosquitto (Docker):** hạ tầng deploy hiện hành trên **Render Free Web Service** (`render.yaml`) chỉ mở cổng HTTP/HTTPS/WebSockets, không hỗ trợ raw TCP `1883`/`8883`; triển khai công khai đòi hỏi thêm VPS riêng, tên miền và quản trị chứng chỉ TLS.

## Quyết định

1. **MQTT Broker (`OQ-Broker`) & Chu kỳ lấy mẫu:**
   - Chọn **EMQX Cloud Serverless (gói Forever Free, đặt Spend Limit = 0 USD)** làm MQTT Broker chính thức cho toàn hệ thống (Local Dev, Demo và Deploy trên Render), kết nối **MQTT over TLS (port `8883`)** (hỗ trợ TLS 1.2/1.3, tối đa `1.000` kết nối đồng thời, `1` triệu session-minutes/tháng, `1` GB traffic/tháng, không yêu cầu thẻ tín dụng).
   - Hỗ trợ đầy đủ topic phân cấp động, QoS 1, cờ `Retain` và Last Will and Testament (`LWT`), đáp ứng trọn vẹn nhu cầu tách `telemetry` / `cmd` / `ack` / `status` ở phiếu `3.2`.
   - **Chu kỳ gửi cảm biến (`TELEMETRY_INTERVAL_SEC`):** chốt **`5` giây/lần** — thỏa `UR-01` (không quá `10` giây/lần) mà không cần nới yêu cầu, đồng thời giữ độ trễ cập nhật giao diện `< 3.0` giây (`NFR-01`).
   - Toàn bộ thông số kết nối (`MQTT_HOST`, `MQTT_PORT`, `MQTT_USERNAME`, `MQTT_PASSWORD`, đường dẫn CA nếu cần) nạp qua biến môi trường `.env`; `.env.example` chỉ khai báo tên biến (Luật 2 `AGENTS.md`).

2. **Kiểu kết nối phần cứng (`OQ-Link`):**
   - Chốt mô hình **Yolo:Bit ↔ USB-UART (`115200 bps`, khung `!ZONE:KEY:VAL#` theo `contracts/uart.md`) ↔ Python Gateway (`pyserial` + `paho-mqtt`) ↔ EMQX Cloud Serverless (`8883` TLS)**.
   - Không chuyển sang bắn MQTT trực tiếp bằng Wi-Fi trên ESP32 trong phạm vi đồ án để tận dụng nguồn cấp ổn định, bộ đệm offline SQLite tối thiểu `1.000` bản ghi (`NFR-03`) và cơ chế tự ngắt an toàn tại Gateway (`FR-GW-04`).

3. **Cơ chế đăng ký thiết bị (`OQ-Provisioning`):**
   - Chốt **khai báo trước `hardware_uid` trên `SCR-10`** (`FR-BE-11`), ánh xạ thiết bị vào `Farm → Zone` bằng PostgreSQL (`docs/decisions/0003-postgresql.md`).
   - Không cài đặt SoftAP/Claim Code QR hay auto-discovery trong phạm vi đồ án để tránh rủi ro Device Hijacking và giữ gọn phạm vi (quy trình Claim Code giữ ở Phần II `docs/ARCHITECTURE.md` như định hướng sản phẩm thương mại).

4. **Giao thức Realtime Backend ↔ Web (`OQ-Realtime`):**
   - Chốt **SSE (Server-Sent Events)** thông qua endpoint `GET /api/v1/zones/{zone_id}/telemetry/stream` và hàm `subscribeZoneTelemetry()` trong `frontend/src/lib/api.ts`, không chuyển sang WebSocket.
   - Luồng đẩy số liệu, cảnh báo và trạng thái chấp hành mang tính một chiều từ Backend lên trình duyệt (lệnh điều khiển đi qua REST `POST`), hoạt động ổn định qua reverse proxy của Render Free và sẽ được mở rộng thêm sự kiện `alert`, `actuator_state` ở phiếu `1.6`.

## So sánh phương án Broker đã cân nhắc

| Phương án | Hạn mức miễn phí & giao thức | Đáp ứng `UR-01` / `NFR-01` / `NFR-03` | Phù hợp Render Free | Kết luận |
| :--- | :--- | :--- | :---: | :---: |
| **EMQX Cloud Serverless** | 1M session-min/tháng, 1 GB/tháng, 1.000 kết nối, TLS `8883`, topic tự do | Đạt trọn vẹn (`5s`, xả `1.000` mẫu trong vài giây, tách `cmd`/`ack`) | Có (outbound `8883`) | **Chọn** |
| **Adafruit IO Free** | 10 feeds, 30 điểm/phút toàn tài khoản, topic phẳng | Kém (ép `>= 15s`, xả `1.000` mẫu > 33 phút, nguy cơ bị ban) | Có (outbound `8883`) | Loại (chỉ là PoC cũ) |
| **HiveMQ Cloud Serverless** | Đã ngừng cung cấp (**EOL `2026-12-31`**) | Không khả dụng | Không | Loại (EOL) |
| **Mosquitto tự host (Docker)** | Không giới hạn nếu tự vận hành VPS | Đạt nếu có VPS + TLS riêng | Không (Render chỉ mở HTTP/WS) | Loại (tốn VPS & ops) |

## Hệ quả

- Đáp ứng trực tiếp `UR-01` (`5s` <= `10s`), `NFR-01` (lệnh `< 2.0s`, cập nhật cảm biến `< 3.0s`) và `NFR-03` (xả `1.000` bản ghi offline nhanh mà không dính giới hạn tốc độ).
- Mở đường thiết kế bộ topic tách biệt (`telemetry`, `cmd`, `ack`, `status` LWT) ở phiếu `3.2`, triệt tiêu nhập nhằng echo loop khi xác nhận ACK thật từ phần cứng (`FR-GW-04`).
- `firmware/` và `frontend/` **không phải sửa** vì đổi Broker; chỉ cập nhật lớp adapter `paho-mqtt` ở `gateway/` (phiếu `3.4`, PIC `H`) và `backend/mqtt_bridge.py` (phiếu `1.6`, PIC `Q`).
- **Đồng bộ contract:** `contracts/mqtt.md`, `contracts/uart.md`, `contracts/samples/` và `contracts/test_contracts.py` đã được cập nhật đồng bộ theo đặc tả phân vai đồng bộ/ACK của phiếu `3.2` (Luật 1 `AGENTS.md`).
- Nhóm tạo 1 deployment EMQX Cloud Serverless chung (đặt Spend Limit = `0` để không phát sinh phí), chia sẻ thông tin kết nối qua kênh riêng ngoài Git.

## Tài liệu tham khảo chính thức

- EMQX Cloud Serverless Console & Docs: https://cloud.emqx.com/ và https://docs.emqx.com/en/cloud/latest/
- HiveMQ Cloud Serverless End-of-Life (`2026-12-31`): https://docs.hivemq.com/hivemq-cloud/serverless-end-of-life.html
- Adafruit IO MQTT API & Rate Limits: https://io.adafruit.com/api/docs/mqtt.html
- Eclipse Mosquitto TLS Configuration: https://mosquitto.org/man/mosquitto-conf-5.html
- Render Web Services Networking: https://render.com/docs/web-services
