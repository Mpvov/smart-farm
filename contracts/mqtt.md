# MQTT Contract (EMQX Cloud Serverless)

Quy chuẩn giao tiếp MQTT giữa IoT Gateway (Python), MQTT Broker (**EMQX Cloud Serverless**, theo `docs/decisions/0004-iot-architecture.md`) và Hệ thống ứng dụng (FastAPI Backend).

---

## 1. Thông tin kết nối (Broker Connection)

* **Broker Host:** `MQTT_HOST` (lấy từ `.env`, ví dụ `<deployment>.ala.ap-southeast-1.emqxsl.com`)
* **Port:** `MQTT_PORT` = `8883` (bắt buộc MQTT over TLS 1.2/1.3)
* **Authentication:**
  * Username: `MQTT_USERNAME` (lấy từ `.env`)
  * Password: `MQTT_PASSWORD` (lấy từ `.env`)
  * CA Certificate (tùy chọn nếu OS chưa cài CA mặc định): `MQTT_CA_CERT`
* **QoS mặc định:** `QoS 1` (At least once) cho toàn bộ bản tin `telemetry`, `cmd`, `ack` và `status`.

---

## 2. Cấu trúc Topic phân cấp

Toàn bộ topic dùng tiền tố `smartfarm/zones/<zone_id>/...` (Zone PoC hiện tại có `<zone_id> = 1`). Tách riêng topic lệnh (`cmd/*`) và xác nhận/trạng thái (`ack/*`) để triệt tiêu hoàn toàn echo loop.

| Topic | Chiều | QoS / Retain | Ý nghĩa |
| :--- | :---: | :---: | :--- |
| `smartfarm/zones/<zone_id>/telemetry` | Gateway → Backend | QoS 1 / `false` | Dữ liệu cảm biến định kỳ (`5s`) và dữ liệu xả bù từ offline queue (`NFR-03`) |
| `smartfarm/zones/<zone_id>/cmd/<actuator>` | Backend → Gateway | QoS 1 / `false` | Lệnh điều khiển từ Web (`MANUAL`), Rule Engine (`AUTO`), Lịch (`SCHEDULE`) hoặc cảnh báo (`ALERT`) |
| `smartfarm/zones/<zone_id>/ack/<actuator>` | Gateway → Backend | QoS 1 / `false` | Xác nhận ACK thật từ phần cứng sau khi thực thi lệnh, nút bấm tại chỗ (`LOCAL`) hoặc tự ngắt an toàn (`SAFETY_TIMEOUT`) |
| `smartfarm/zones/<zone_id>/status` | Gateway → Backend | QoS 1 / `true` | Trạng thái kết nối Gateway (`ONLINE` / `OFFLINE`), gắn làm bản tin **LWT** (Last Will and Testament) |

* Giá trị `<actuator>` hợp lệ (chữ thường): `pump`, `led`, `alert`.
* Giá trị `metric` hợp lệ (chữ hoa): `TEMP` (`-10.0`..`60.0` °C), `HUMI` (`0.0`..`100.0` %), `SOIL` (`0.0`..`100.0` %), `LIGHT` (`0.0`..`100.0` % hoặc `Lux`).

---

## 3. Đặc tả JSON Payload

### 3.1. Telemetry (`smartfarm/zones/<zone_id>/telemetry`)

```json
{
  "zone_id": 1,
  "metric": "TEMP",
  "value": 28.5,
  "ts": "2027-01-01T06:00:00Z"
}
```

* `ts`: Chuỗi thời gian chuẩn ISO-8601 (UTC). Khi xả bù từ hàng đợi mất mạng (`gateway/offline_queue.py`), Gateway **giữ nguyên `ts` tại thời điểm đo gốc**.
* Chu kỳ gửi định kỳ từ Gateway: **`5` giây/lần** (đáp ứng `UR-01` ≤ `10` giây và `NFR-01` < `3.0` giây).

### 3.2. Lệnh điều khiển (`smartfarm/zones/<zone_id>/cmd/<actuator>`)

```json
{
  "cmd_id": "cmd-001",
  "action": "ON",
  "max_duration_sec": 900,
  "source": "MANUAL"
}
```

* `cmd_id`: Chuỗi định danh duy nhất do Backend sinh ra để đối chiếu ACK.
* `action`: `"ON"` hoặc `"OFF"`.
* `max_duration_sec`: Số nguyên dương (giây) giới hạn thời gian chạy tối đa tại biên để chống tràn/quá nhiệt (`FR-GW-04`); bắt buộc `> 0` khi `action = "ON"` (mặc định `900` nếu không truyền thời lượng cụ thể), đặt `0` hoặc `null` khi `action = "OFF"`.
* `source`: Một trong các giá trị `"MANUAL"`, `"AUTO"`, `"SCHEDULE"`, `"ALERT"`.

### 3.3. Phản hồi xác nhận & Trạng thái thật (`smartfarm/zones/<zone_id>/ack/<actuator>`)

```json
{
  "cmd_id": "cmd-001",
  "state": "ON",
  "status": "CONFIRMED",
  "ts": "2027-01-01T06:00:01Z"
}
```

* `cmd_id`: Khớp `cmd_id` của lệnh đã nhận từ `cmd/<actuator>`, hoặc `null` khi sự kiện phát sinh tự chủ tại hiện trường (`LOCAL`, `SAFETY_TIMEOUT`).
* `state`: Trạng thái thực tế sau thao tác (`"ON"` hoặc `"OFF"`).
* `status`:
  * `"CONFIRMED"`: Yolo:Bit đã thực thi và gửi lại khung UART xác nhận (`!1:PUMP:ON#`).
  * `"TIMEOUT"`: Quá hạn chờ phản hồi UART tại Gateway (mặc định `3` giây) mà mạch không trả ACK.
  * `"LOCAL"`: Người vận hành bấm nút vật lý trực tiếp trên Yolo:Bit.
  * `"SAFETY_TIMEOUT"`: Gateway tự động gửi lệnh `OFF` khi vượt `max_duration_sec` hoặc quá thời gian mất mạng an toàn (`FR-GW-04`).
* `ts`: Chuỗi thời gian ISO-8601 (UTC).

### 3.4. Trạng thái Gateway & LWT (`smartfarm/zones/<zone_id>/status`)

```json
{
  "zone_id": 1,
  "status": "ONLINE",
  "ts": "2027-01-01T06:00:00Z"
}
```

* `status`: `"ONLINE"` (Gateway publish với `Retain = true` ngay khi kết nối) hoặc `"OFFLINE"` (đăng ký làm **LWT** với `Retain = true` trước khi kết nối để EMQX tự phát khi Gateway rớt mạng đột ngột).

---

## 4. Quy tắc Publish & Subscribe

1. **Gateway (`gateway/`):**
   * **Subscribe:** `smartfarm/zones/<zone_id>/cmd/+` (QoS 1).
   * **Publish:** `telemetry`, `ack/<actuator>`, `status` (QoS 1; `status` bật `Retain = true` kèm LWT `OFFLINE`).
   * Khi nhận lệnh `action = "ON"` trên `cmd/pump` → bật timer đếm ngược `max_duration_sec` và gửi `!1:PUMP:ON#` xuống UART; nhận lại `!1:PUMP:ON#` từ UART → publish `status = "CONFIRMED"` lên `ack/pump`.
2. **Backend (`backend/mqtt_bridge.py`):**
   * **Subscribe:** `smartfarm/zones/+/telemetry`, `smartfarm/zones/+/ack/+`, `smartfarm/zones/+/status` (QoS 1).
   * **Publish:** `smartfarm/zones/<zone_id>/cmd/<actuator>` (QoS 1).
   * Lưu lệnh chờ ACK in-memory (`ACK_TIMEOUT_SEC = 5`); chỉ cập nhật `actuator_states` và đẩy SSE `CONFIRMED` khi nhận `ack/<actuator>` hợp lệ, hoặc đẩy SSE `TIMEOUT` khi hết hạn.
