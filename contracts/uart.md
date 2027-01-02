# UART Serial Contract

Quy chuẩn giao tiếp UART Serial giữa Mạch vi điều khiển (Yolo:bit / Micro:bit) và IoT Gateway (Python script).

---

## 1. Cấu hình phần cứng (Hardware Spec)
* **Baudrate:** `115200`
* **Data bits:** `8`
* **Stop bits:** `1`
* **Parity:** `None`

---

## 2. Định dạng gói tin (Packet Format)

Mọi gói tin UART bắt đầu bằng ký tự `!` và kết thúc bằng ký tự `#`.

```text
!<ZONE_ID>:<KEY>:<VALUE>#
```

* `<ZONE_ID>`: Số nguyên định danh khu vực / mảnh vườn canh tác (Zone 1, Zone 2...). Hiện tại cố định là `1`.
* `<KEY>`: Tên định danh cảm biến hoặc cơ cấu chấp hành (In hoa):
  * `TEMP`: Nhiệt độ không khí (°C)
  * `HUMI`: Độ ẩm không khí (%)
  * `SOIL`: Độ ẩm đất (%)
  * `LIGHT`: Cường độ ánh sáng (% hoặc Lux)
  * `PUMP`: Relay máy bơm nước
  * `LED`: Đèn cảnh báo / chiếu sáng
  * `ALERT`: Còi / LED cảnh báo tại chỗ khi vượt ngưỡng nguy hiểm (`UR-04`)
* `<VALUE>`: Giá trị tương ứng:
  * Số thực hoặc số nguyên cho cảm biến (ví dụ: `28`, `65.5`, `42`, `80`).
  * Trạng thái cho cơ cấu chấp hành và cảnh báo tại chỗ: `ON` hoặc `OFF`.

---

## 3. Các gói tin chuẩn (Standard Packets)

### 3.1. Dữ liệu cảm biến (Microcontroller -> Gateway)
* Nhiệt độ: `!1:TEMP:28#`
* Độ ẩm không khí: `!1:HUMI:65#`
* Độ ẩm đất: `!1:SOIL:42#`
* Ánh sáng: `!1:LIGHT:80#`

### 3.2. Lệnh điều khiển & Phản hồi xác nhận ACK (Gateway <-> Microcontroller)
* Bật bơm: `!1:PUMP:ON#`
* Tắt bơm: `!1:PUMP:OFF#`
* Bật đèn: `!1:LED:ON#`
* Tắt đèn: `!1:LED:OFF#`
* Bật cảnh báo tại chỗ (còi/LED): `!1:ALERT:ON#`
* Tắt cảnh báo tại chỗ: `!1:ALERT:OFF#`

### 3.3. Quy tắc phản hồi xác nhận thật (Hardware ACK — `FR-GW-04`)
1. Khi vi điều khiển nhận khung lệnh đầy đủ `!1:<KEY>:<ON|OFF>#` từ Gateway (qua bộ đệm ghép khung `! ... #`), vi điều khiển thực thi đóng/ngắt phần cứng tương ứng rồi **gửi trả ngay chính khung `!1:<KEY>:<ON|OFF>#` lên UART** làm tín hiệu ACK thật.
2. Gateway phân biệt ACK lệnh với thao tác nút vật lý tại chỗ (`LOCAL`) dựa trên bảng lệnh đang chờ xác nhận (`pending_uart_ack`, quá hạn mặc định `3` giây) trước khi publish lên `smartfarm/zones/<zone_id>/ack/<actuator>` trong `contracts/mqtt.md`.
3. Chu kỳ gửi nhóm 4 khung cảm biến (`TEMP`, `HUMI`, `SOIL`, `LIGHT`) đồng bộ ở mức **`5` giây/lần** theo `docs/decisions/0004-iot-architecture.md`.
