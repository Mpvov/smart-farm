# Smart Farm Device Management System

**Môn học:** Thực tập Đồ án môn học Đa ngành (CO3111) - Trường ĐH Bách Khoa ĐHQG TP.HCM  
**Chuyên ngành:** Hệ Thống Thông Tin (HTTT)  
**Nhóm:** 4

---

## 1. Phân công nhiệm vụ (Team Assignment)

| Thành viên | Vai trò chính trong dự án |
| :---: | :--- |
| **H** | Phụ trách System Requirement & Use Case |
| **P** | Nhóm trưởng: User Requirement, Architecture, Frontend & Backend |
| **N** | IoT Server (Adafruit IO) & Gateway Python |
| **Q** | IoT Gateway Python & Kiểm thử thiết bị |

---

## 2. Cấu trúc Repository

```text
DADN/
├── AGENTS.md                 # Luật cho AI Agent (nguồn chuẩn duy nhất)
├── CLAUDE.md                 # @AGENTS.md
├── scripts/check.ps1         # Script kiểm tra hợp lệ toàn repo (exit 0)
├── contracts/                # Format UART, MQTT, API và samples test
├── docs/                     # Kiến trúc, Use Cases, Tri thức, Tiến độ
├── report/                   # Báo cáo LaTeX chính thức (Khoa CSE)
├── frontend/                 # UI Mockups & Giao diện người dùng
├── backend/                  # API, CSDL, Audit Log, phân quyền (FastAPI + PostgreSQL)
└── gateway/                  # Code Python kết nối UART Serial ↔ Adafruit IO
```

---

## 3. Chạy backend trên máy

Cần Docker Desktop đang mở. Lần đầu chạy:

```powershell
docker compose up -d --wait
pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --reload
```

Backend tự tạo bảng và nạp dữ liệu mẫu khi CSDL trống. API: <http://127.0.0.1:8000/docs>.

- Tắt CSDL, giữ dữ liệu: `docker compose stop`
- Xóa sạch để nạp lại dữ liệu mẫu: `docker compose down -v`
- Dùng CSDL khác: đặt `DATABASE_URL` trong file `.env`

Khi deploy trên Render: đặt biến môi trường `DATABASE_URL` là chuỗi kết nối trực tiếp của Neon (tắt **Connection pooling**, tên máy chủ không có `-pooler`).

---

## 4. Lệnh kiểm tra nhanh (Validation Command)

Trước khi commit hoặc báo xong việc, mở CSDL (`docker compose up -d --wait`) rồi chạy:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/check.ps1
```
