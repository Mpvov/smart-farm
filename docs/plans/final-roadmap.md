1. Hoàn thiện Backend: chuẩn hóa CSDL, tự động hóa theo ngưỡng, chạy lịch trình nền, phát hiện bất thường thiết bị và thực thi phân quyền RBAC + Audit Log đúng tác nhân.
   - 1.1. Chuẩn hóa thiết kế Database (ERD chuẩn hóa + chốt ADR).
   - 1.2. Chuyển Database sang PostgreSQL (giữ khả năng chạy test/CI ổn định).
   - 1.3. Bảo mật xác thực (mật khẩu, hạn phiên, hồ sơ cá nhân, hủy phiên khi đăng xuất) và thực thi phân quyền RBAC (Admin/Operator theo Farm) trên toàn bộ API.
   - 1.4. Chuẩn hóa Audit Log ghi đúng tác nhân thao tác, đầy đủ ngữ cảnh, giá trị thay đổi và đảm bảo bất biến.
   - 1.5. Hoàn thiện CRUD quản trị còn thiếu (Sửa/Xóa/Khóa cho User, Farm, Zone, Device, Schedule).
   - 1.6. Tự động hóa theo ngưỡng (chống dao động), chuyển đổi chế độ AUTO/MANUAL, chạy Scheduler lịch trình nền và đẩy cảnh báo + trạng thái thiết bị realtime lên giao diện.
   - 1.7. Phát hiện bất thường thiết bị (cảnh báo mất kết nối OFFLINE và thiết bị chạy nhưng cảm biến không đổi).
2. Hoàn thiện trọng tâm HTTT: báo cáo động đa chiều tính KPI thật từ CSDL, tùy biến bộ lọc/hiển thị và xuất file Excel (.xlsx), CSV, PDF.
   - 2.1. Xác định câu hỏi nghiệp vụ cần trả lời.
   - 2.2. Xác định Metric đại diện cho từng câu hỏi.
   - 2.3. Chọn Chart đại diện cho từng Metric.
   - 2.4. Xây dựng Story thường ngày cần kể từ dữ liệu.
   - 2.5. Hiện thực số liệu thật, bộ lọc động và tùy biến hiển thị báo cáo.
   - 2.6. Hiện thực tải, xuất báo cáo (Excel .xlsx, CSV, PDF) và lọc/xuất Nhật ký hoạt động.
3. Chốt kiến trúc IoT (ADR Broker/CSDL/Realtime, chốt cơ chế đồng bộ ngưỡng/lịch xuống Gateway) và nghiệm thu End-to-End phần cứng thật Yolo:Bit ↔ Gateway ↔ MQTT ↔ Web (độ trễ < 2s, chịu lỗi mất mạng).
   - 3.1. Chốt các quyết định kiến trúc IoT và viết ADR (Broker, kiểu kết nối thiết bị, cơ chế đăng ký thiết bị, giao thức realtime).
   - 3.2. Chốt cơ chế đồng bộ ngưỡng và lịch trình giữa Backend và Gateway (chạy tập trung hay đồng bộ xuống biên).
   - 3.3. Hoàn thiện Firmware Yolo:Bit (phản hồi xác nhận ACK sau lệnh điều khiển và cảnh báo tại chỗ khi vượt ngưỡng).
   - 3.4. Hoàn thiện Python Gateway (đồng bộ theo Broker đã chốt, bộ đệm mất mạng và tự ngắt an toàn tại biên).
   - 3.5. Kiểm thử End-to-End phần cứng thật và đo kiểm chỉ tiêu (điều khiển 2 chiều Web ↔ Yolo:Bit, đo độ trễ phản hồi và kịch bản mất mạng/khôi phục).
4. Viết hoàn chỉnh Báo cáo Cuối kỳ LaTeX (bổ sung chương Thiết kế hệ thống, Hiện thực 4 tầng, Thực nghiệm & Kiểm thử, Tài liệu tham khảo) và cập nhật tiến độ.
   - 4.1. Rà soát và đồng bộ lại Chương 1–3 (cập nhật thiết bị, yêu cầu và Use Case khớp bản cuối kỳ).
   - 4.2. Viết Chương Thiết kế hệ thống (kiến trúc tổng thể, ERD chuẩn hóa, giao thức giao tiếp và thiết kế giao diện).
   - 4.3. Viết Chương Hiện thực hệ thống (Firmware, Gateway, Backend, Frontend và phân hệ Báo cáo động HTTT).
   - 4.4. Viết Chương Thực nghiệm, Kiểm thử và Đánh giá (ảnh thực tế phần cứng, ảnh ứng dụng, kết quả đo kiểm, hạn chế và hướng phát triển).
   - 4.5. Hoàn thiện Tài liệu tham khảo, rà soát trình bày và biên dịch PDF nộp (bật trích dẫn, kiểm mục lục/hình/bảng và xuất PDF chính thức).
   - 4.6. Cập nhật tiến độ tổng kết dự án (đồng bộ trạng thái hoàn thành trong `docs/PROGRESS.md`).
5. Chuẩn bị Slide, quay video dự phòng và diễn tập kịch bản Demo Cuối kỳ phủ đủ 5 Module cùng 9 tiêu chí nghiệm thu.
   - 5.1. Xây dựng kịch bản Live Demo Cuối kỳ (luồng trình diễn phủ đủ 5 Module, 9 tiêu chí đề tài và 2 vai trò Admin/Operator).
   - 5.2. Chuẩn bị phương án dự phòng rủi ro (quay sẵn video demo hoàn chỉnh và kiểm thử phương án chạy dự phòng khi mạng/phần cứng lỗi).
   - 5.3. Thiết kế Slide báo cáo Cuối kỳ (bám mục tiêu đề tài, kiến trúc, trọng tâm HTTT và kết quả thực nghiệm).
   - 5.4. Chuẩn bị bộ câu hỏi phản biện Q&A và phân vai trả lời (phân công theo phần cứng, phần mềm/HTTT và phân tích/báo cáo).
   - 5.5. Tổng duyệt và diễn tập bấm giờ toàn nhóm (chạy thử trọn vẹn thuyết trình, Live Demo và Q&A trước buổi bảo vệ).
