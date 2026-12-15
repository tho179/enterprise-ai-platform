# Mô hình mối đe doạ (STRIDE + OWASP Top 10 for LLM Applications 2025)

Phạm vi: các container trong `architecture.md` §2. Cập nhật 2026-12-12.
Mỗi mối đe doạ có kiểm soát hiện có và rủi ro còn lại; rủi ro còn lại có chủ sở hữu
đề xuất và được theo dõi ở §4.

## 1. Ranh giới tin cậy

1. Trình duyệt ↔ backend (Internet/LAN, JWT).
2. backend ↔ ai-service (localhost, `X-Internal-Token`).
3. ai-service ↔ nhà cung cấp LLM (Internet, khoá API).
4. Nội dung tài liệu tải lên và câu hỏi người dùng: **dữ liệu không tin cậy** đi qua mọi ranh giới trên.

## 2. STRIDE theo thành phần

| Thành phần | Mối đe doạ | Kiểm soát hiện có | Rủi ro còn lại |
|---|---|---|---|
| backend API | **S**poofing: giả danh người dùng | JWT ký bằng `JWT_SECRET`; tài khoản bị khoá bị từ chối dù token hợp lệ (test `SecurityConfigTest`) | Token lưu ở `localStorage` → bị lộ nếu có XSS; chưa có refresh/thu hồi token |
| backend API | **T**ampering: tự cấp vai trò, giả lịch sử hội thoại | backend tự đặt `user_roles`; bỏ trường lạ; ngữ cảnh dựng lại từ DB (ADR 0005) | — |
| backend API | **R**epudiation | `ai_audit_logs` mọi lời gọi AI; người duyệt, thời điểm, lý do được ghi cho duyệt tài liệu và đề xuất | Audit chưa chống sửa (không ký/append-only) |
| backend API | **I**nformation disclosure: đọc tài liệu/hội thoại của người khác | lọc theo vai trò; tài liệu/hội thoại không được phép trả 404 | — |
| backend API | **D**enial of service | rate limit 30/phút/người; giới hạn độ dài; tệp ≤ 25 MB, giải nén ≤ 200 MB | Chưa giới hạn theo IP cho đăng nhập |
| backend API | **E**levation of privilege | ma trận quyền trong `SecurityConfig` có test; duyệt 4 mắt | — |
| ai-service | Spoofing: gọi thẳng bỏ qua backend | chỉ lắng nghe 127.0.0.1; token nội bộ | Token nội bộ tĩnh, chưa xoay vòng |
| work-service | Information disclosure: xem công việc, giờ làm, điểm của người khác | phạm vi theo quản lý trực tiếp và trưởng phòng áp dụng trong mọi truy vấn (`TeamScope`); người ngoài phạm vi nhận 403/404 (có test trên PostgreSQL thật) | Quản trị hệ thống đọc được database |
| work-service | Tampering: sửa giờ sau khi được xác nhận, sửa kỳ đã đóng | giờ đã xác nhận và kỳ đã đóng chỉ đọc; mỗi thay đổi công việc có lịch sử | — |
| Tệp tải lên | Tampering/Elevation: tệp độc hại | kiểm tra byte đầu theo đuôi; OOXML từ chối DOCTYPE; HTML gốc chỉ xem trong khung sandbox, CSP `sandbox`, `nosniff`, tải về dạng attachment (ADR 0006) | Chưa quét mã độc (antivirus) tệp tải lên |
| Qdrant / Neo4j / PostgreSQL / Redis | Information disclosure | chỉ mở trên 127.0.0.1; Qdrant có API key; Neo4j có mật khẩu | Kết nối nội bộ chưa mã hoá; 152 điểm Qdrant mồ côi `DOC-001` (bản sao gỡ lỗi Điều lệ) không gắn tài liệu trong PostgreSQL |
| Frontend ↔ backend | Information disclosure trên đường truyền | — | Compose phục vụ HTTP; cần TLS ở reverse proxy khi triển khai thật |

## 3. OWASP Top 10 for LLM Applications 2025

| Mục | Mối đe doạ trong hệ thống | Kiểm soát | Còn lại |
|---|---|---|---|
| LLM01 Prompt Injection | Câu hỏi hoặc **nội dung tài liệu** ra lệnh cho mô hình | rào `<tai_lieu>`; prompt coi đoạn trích là dữ liệu; cờ mẫu chèn lệnh; kiểm chứng câu trả lời; gợi ý điền biểu mẫu chỉ nhận giá trị trong danh sách và câu trích có thật (ADR 0022); không đệm câu bị cờ (ADR 0002, 0007) | Phát hiện bằng mẫu chỉ là chuông báo |
| LLM02 Sensitive Information Disclosure | Tài liệu mật gửi ra nhà cung cấp; PII trong log | chính sách nhà cung cấp theo độ mật (ADR 0004); che PII ở audit/đề xuất và trong ticket gửi AI ngoài (ADR 0017) và trong phần đầu tệp tải lên; người tải phải chọn mức nhạy cảm trước khi chọn tệp (ADR 0022) | `PiiMasker` không nhận diện tên người |
| LLM03 Supply Chain | Gói/mô hình/image bị thay | lock file, revision mô hình ghim hash, image ghim digest (ADR 0002) | Chưa quét lỗ hổng phụ thuộc trong CI (đề xuất: `pip-audit`, `npm audit`, OWASP Dependency-Check) |
| LLM04 Data and Model Poisoning | Tài liệu sai/độc được đưa vào; câu trả lời AI quay vào KB | duyệt 4 mắt trước khi vào trợ lý (ADR 0003); câu trả lời AI **không bao giờ** vào KB (ADR 0008) | Người duyệt có thể duyệt nhầm |
| LLM05 Improper Output Handling | Câu trả lời chứa HTML/script hoặc liên kết độc | câu trả lời render bằng `react-markdown` không bật `rehype-raw` (HTML thô không được render; `urlTransform` mặc định chặn `javascript:`); không có `dangerouslySetInnerHTML` | Liên kết `https` do mô hình viết vẫn bấm được |
| LLM06 Excessive Agency | Agent tự hành động | agent chỉ chọn chế độ truy xuất; không có công cụ ghi/gửi | — |
| LLM07 System Prompt Leakage | Hỏi để lộ prompt | mẫu `reveal_prompt` bị gắn cờ; prompt không chứa bí mật | — |
| LLM08 Vector and Embedding Weaknesses | Truy xuất vượt quyền; dữ liệu mồ côi | lọc vai trò/lĩnh vực/hiệu lực ngay trong truy vấn vector và Cypher | Điểm mồ côi `DOC-001` (xem §4) |
| LLM09 Misinformation | Trả lời sai nhưng nghe hợp lý | chính sách bằng chứng + cổng điểm; từ chối khi thiếu căn cứ; trích dẫn tới đoạn; cổng chất lượng | 3/15 câu ngoài phạm vi vẫn được trả lời trong benchmark |
| LLM10 Unbounded Consumption | Spam câu hỏi tốn chi phí LLM | rate limit; giới hạn độ dài; bộ đệm câu lặp | Chưa có hạn mức chi phí theo ngày |

## 4. Rủi ro còn lại và hành động đề xuất

| # | Rủi ro | Mức | Hành động | Chủ sở hữu đề xuất |
|---|---|---|---|---|
| R1 | 152 điểm Qdrant mồ côi `DOC-001` | Trung bình | Snapshot Qdrant rồi xoá theo bộ lọc `document_id = DOC-001` (lệnh trong báo cáo bàn giao) | Quản trị hệ thống |
| R2 | HTTP không mã hoá khi triển khai thật | Cao (khi lên môi trường thật) | Reverse proxy TLS trước frontend/backend | Hạ tầng |
| R3 | JWT trong `localStorage` | Trung bình | Cookie `HttpOnly` + `SameSite`, thời hạn ngắn + refresh | Backend |
| R4 | Không quét mã độc tệp tải lên | Trung bình | ClamAV trước khi lưu | Hạ tầng |
| R5 | Không quét lỗ hổng phụ thuộc | Trung bình | Thêm bước quét vào CI | DevOps |
| R6 | Audit có thể bị sửa | Thấp | Bảng append-only / xuất định kỳ sang kho WORM | Bảo mật |
| R7 | Token nội bộ tĩnh | Thấp | Xoay vòng định kỳ qua Docker secrets | DevOps |
