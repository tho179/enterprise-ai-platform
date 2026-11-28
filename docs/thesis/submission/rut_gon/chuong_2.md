# CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG EAKWP THEO KIẾN TRÚC MICROSERVICE

## 2.1. Vấn đề đặt ra và phạm vi giải quyết

EAKWP (Enterprise AI Knowledge Workspace Platform) là trợ lý tri thức nội bộ: nhân viên hỏi bằng tiếng Việt, hệ thống trả lời từ tài liệu của công ty và chỉ ra đúng đoạn, đúng trang làm căn cứ. Chương này thiết kế hệ thống đó và trả lời sáu câu hỏi:

| Mã | Vấn đề | Mục giải quyết |
| :--- | :--- | :--- |
| P1 | Chia hệ thống thành những dịch vụ nào để phần nghiệp vụ (Java) và phần AI (Python) phát triển, triển khai độc lập? | 2.3 |
| P2 | Ai dùng hệ thống, mỗi vai trò làm được gì, chức năng thuộc module nào? | 2.2, 2.4–2.6 |
| P3 | Luồng chuẩn và luồng ngoại lệ của từng chức năng chính? | 2.7 |
| P4 | Các lớp và dịch vụ gọi nhau theo trình tự nào; xử lý tác vụ chạy lâu ra sao? | 2.8–2.10 |
| P5 | Dữ liệu nghiệp vụ, vector, đồ thị lưu ở đâu; giữ nhất quán giữa các kho bằng cách nào? | 2.11 |
| P6 | Mỗi dịch vụ công bố API nào, ai được gọi, lỗi trả về theo quy ước nào? | 2.12 |

*Bảng 2.1. Sáu vấn đề thiết kế của chương.*

Mọi biểu đồ được vẽ bằng Visual Paradigm (`assets/vp/EAKWP_chuong_2.vpp`) và bám mã nguồn đang chạy; thuộc tính và phương thức trong biểu đồ lớp được đọc thẳng từ mã (`tools/vp_gen/code_model.py`). Ba phân hệ Nghỉ phép, Phê duyệt và Yêu cầu IT (bảng `leave_requests`, `approvals`, `it_tickets`, migration V4–V6) có trong sản phẩm nhưng nằm ngoài trọng tâm của đồ án là trợ lý tri thức, nên không được thiết kế ở đây.

## 2.2. Yêu cầu hệ thống

### 2.2.1. Tác nhân

| Tác nhân | Vai trò | Quyền chính |
| :--- | :--- | :--- |
| Người dùng | `EMPLOYEE`, `MANAGER`, `IT_SUPPORT` | Đăng nhập, xem tài liệu được phép, hỏi đáp có trích dẫn, tìm kiếm, xem PDF, xem lịch sử hội thoại của mình. `MANAGER` còn duyệt tài liệu và duyệt đề xuất câu hỏi |
| Quản trị viên | `ADMIN`, kế thừa Người dùng | Quản lý người dùng, tải lên và quản lý phiên bản tài liệu, gắn nhãn, ngừng hiệu lực tài liệu, giám sát AI, quản trị cơ sở tri thức; thấy mọi tài liệu |
| Dịch vụ AI | `ai-service` | Trích xuất, phân đoạn, nhúng, lưu vector và đồ thị; truy xuất và trả lời |
| Mô hình ngôn ngữ (LLM) | Hệ thống ngoài (Groq, Gemini, OpenRouter, DeepSeek, Anthropic; Ollama cục bộ) | Viết câu trả lời từ các đoạn trích đã được chọn |

*Bảng 2.2. Các tác nhân của hệ thống EAKWP.*

Ba vai trò người dùng khác nhau chủ yếu ở **quyền đọc tài liệu**: mỗi tài liệu có cột `allowed_roles` (ví dụ `EMPLOYEE,MANAGER` hoặc `*`), người dùng chỉ thấy tài liệu có vai trò của mình (`DocumentService.canRead`). Quy tắc này áp dụng cả ở danh sách tài liệu lẫn ngay trong truy vấn Qdrant và Neo4j khi hỏi đáp.

### 2.2.2. Yêu cầu chức năng

Yêu cầu chức năng gom thành năm module (chi tiết ở Bảng 2.5 và 2.6):

1. **M1. Xác thực và người dùng:** đăng nhập, hồ sơ cá nhân và đổi mật khẩu; quản trị viên cấp và quản lý tài khoản (hệ thống nội bộ không có tự đăng ký).
2. **M2. Quản lý tài liệu:** xem, lọc, tải lên, tạo phiên bản, đặt hiện hành, xóa, xem tệp gốc và đoạn trích; gắn nhãn, duyệt, ngừng hiệu lực.
3. **M3. Nạp và xử lý tài liệu:** đưa tệp qua 5 bước để thành tri thức truy xuất được; theo dõi, thử lại, nạp lại.
4. **M4. Hỏi đáp và tìm kiếm:** hỏi đáp có trích dẫn theo tab, tìm kiếm ngữ nghĩa, xem bằng chứng trên PDF, xem vết xử lý của tác tử, lịch sử và đánh giá câu trả lời.
5. **M5. Giám sát và tri thức:** trạng thái dịch vụ AI, nhật ký và giám sát AI, quản trị cơ sở tri thức đồ thị, đánh giá truy xuất, duyệt đề xuất câu hỏi kiểm thử.

### 2.2.3. Yêu cầu phi chức năng

| Nhóm | Yêu cầu | Cách đáp ứng |
| :--- | :--- | :--- |
| Bảo mật | Chỉ người đã xác thực được gọi API; mật khẩu không lưu dạng rõ; không có tài khoản tự tạo | JWT ký HMAC, hạn 1 giờ; BCrypt; API quản trị yêu cầu vai trò (`SecurityConfig`); tự đăng ký tắt mặc định; mật khẩu tạm phải đổi ở lần đăng nhập đầu; đổi mật khẩu kết thúc các phiên cũ |
| Bảo mật | Dịch vụ AI không bị gọi trực tiếp từ ngoài | `ai-service` chỉ mở `127.0.0.1` và kiểm tra `X-Internal-Token` |
| Phân quyền dữ liệu | Không lộ tài liệu ngoài quyền, kể cả qua câu trả lời AI | Backend tự gắn `user_roles` từ JWT; Qdrant và Neo4j lọc theo `allowed_roles` trong truy vấn |
| An toàn AI | Chống chèn lệnh; tài liệu mật không rời công ty | Đoạn trích được rào trong thẻ `<tai_lieu>`; nhà cung cấp LLM chọn theo độ mật tài liệu (Chương 5) |
| Đáp ứng | Tải lên không làm treo giao diện | Trả `202 Accepted` kèm `taskId`; nạp chạy bất đồng bộ (`@Async`) |
| Chống lạm dụng | Một người không chiếm hết tài nguyên AI | 30 yêu cầu/phút/người qua Redis (`AiRateLimiter`), vượt ngưỡng trả `429` |
| Tin cậy | Lỗi một bước không làm hỏng dữ liệu | Phiên bản lỗi chuyển `FAILED` kèm lý do; có thử lại; PDF lỗi trích xuất ở ai-service thì backend dùng PDFBox |
| Truy vết | Biết ai hỏi gì, câu trả lời dựa vào đâu | `ai_audit_logs` (đã che dữ liệu cá nhân); mỗi câu trả lời lưu kèm trích dẫn và `agent_trace` |
| Giới hạn đầu vào | Tránh tệp và câu hỏi bất thường | PDF, DOCX, XLSX, Markdown, HTML, TXT, tối đa 25 MB, kiểm tra byte đầu tệp; câu hỏi tối đa 2.000 ký tự |
| Triển khai | Dựng lại được trên máy khác | `docker compose up -d`; lược đồ CSDL do Flyway quản lý (`ddl-auto=validate`) |

*Bảng 2.3. Yêu cầu phi chức năng và cách đáp ứng.*

## 2.3. Kiến trúc microservice

### 2.3.1. Nguyên tắc phân rã

1. **Nghiệp vụ (Java) tách khỏi AI (Python).** Xác thực, phân quyền, quản lý tài liệu cần giao dịch và kiểu dữ liệu chặt, hợp với Spring Boot; OCR, nhúng, đồ thị, tác tử cần thư viện học máy của Python. Hai phần có nhịp phát triển và tài nguyên (CPU, RAM cho mô hình) khác nhau.
2. **Mỗi kho dữ liệu có đúng một dịch vụ sở hữu.** PostgreSQL, Redis và kho tệp thuộc backend; Qdrant và Neo4j thuộc ai-service. Muốn dữ liệu của dịch vụ khác thì gọi API.
3. **Backend là cổng duy nhất của người dùng (API Gateway).** Backend xác thực, giới hạn tần suất, gắn quyền, ghi nhật ký rồi mới chuyển yêu cầu sang ai-service.
4. **PostgreSQL là nguồn sự thật.** Qdrant và Neo4j là chỉ mục dẫn xuất, dựng lại được từ `document_chunks` và tệp gốc.

Giao tiếp giữa các dịch vụ là REST đồng bộ; tác vụ dài (nạp tài liệu) chạy bất đồng bộ trong backend, tiến trình ghi vào bảng `ingestion_tasks`.

### 2.3.2. Các dịch vụ

![Kiến trúc microservice của EAKWP](assets/vp/H2_1_kien_truc_microservice.png)

*Hình 2.1. Kiến trúc microservice: tám container và giao thức kết nối.*

Tám container trong `docker-compose.yml` là frontend, backend, ai-service, PostgreSQL, Redis, Qdrant, Neo4j và Ollama (tùy chọn). Chỉ frontend (cổng 3000) và backend (8080) mở ra ngoài; ai-service và các kho dữ liệu chỉ gắn vào `127.0.0.1`.

| Dịch vụ | Công nghệ | Cổng | Dữ liệu sở hữu | Giao tiếp |
| :--- | :--- | :--- | :--- | :--- |
| `frontend` | React 19, TypeScript, Nginx | 3000 | Bản sao lịch sử chat trong trình duyệt | REST `/api/*` tới backend |
| `backend` | Spring Boot, Java 17 | 8080 | PostgreSQL, Redis, kho tệp (`backend_uploads`) | REST `/api/v1/*` tới ai-service |
| `ai-service` | FastAPI, Python 3.11 | 8001 (nội bộ) | Qdrant, Neo4j, mô hình nhúng và reranker | HTTPS tới LLM |
| `postgres` | PostgreSQL 15 | 5432 (nội bộ) | 14 bảng (mục 2.11) | — |
| `redis` | Redis 7 | 6379 (nội bộ) | Bộ đếm tần suất, bộ đệm câu trả lời | — |
| `qdrant` | Qdrant 1.19 | 6333 (nội bộ) | Collection `enterprise_documents`, vector 384 chiều | — |
| `neo4j` | Neo4j 5.26 Community | 7687 (nội bộ) | Đồ thị tri thức KB1, KB2, KB (Chương 4) | — |
| `ollama` | Ollama 0.12 | 11434 (nội bộ) | Mô hình chạy cục bộ cho tài liệu mật | — |

*Bảng 2.4. Các dịch vụ, dữ liệu sở hữu và giao tiếp.*

![Biểu đồ triển khai](assets/vp/TK_trien_khai.png)

*Hình 2.2. Biểu đồ triển khai trên một máy chủ Docker.*

Mỗi kho nằm dưới dịch vụ sở hữu nó và có volume riêng (`postgres_data`, `redis_data`, `qdrant_data`, `neo4j_data`), nên tạo lại container không mất dữ liệu.

### 2.3.3. Lý do không chọn kiến trúc nguyên khối

Một ứng dụng nguyên khối dễ triển khai hơn nhưng có ba bất lợi: mô hình nhúng và reranker chiếm hàng GB RAM, sửa một API quản trị cũng phải nạp lại mô hình; dịch vụ AI khó tách khỏi Internet và dữ liệu người dùng; hai nhóm (nghiệp vụ, AI) khó làm song song. Cái giá của microservice là thêm một bước gọi mạng và phải giữ nhất quán giữa các kho (mục 2.11.6).

## 2.4. Phân rã module và chức năng

![Sơ đồ phân rã chức năng](assets/vp/H2_2_phan_ra_chuc_nang.png)

*Hình 2.3. Phân rã hệ thống thành 5 module và 28 chức năng lõi.*

| Module | Mã | Chức năng | Dịch vụ | Tác nhân |
| :--- | :--- | :--- | :--- | :--- |
| M1 | CN1.1–CN1.2 | Đăng nhập; hồ sơ cá nhân và đổi mật khẩu | backend | Người dùng |
| | CN1.3–CN1.6 | Xem danh sách; tạo tài khoản (mật khẩu tạm); sửa thông tin và đổi vai trò; khóa/mở khóa và đặt lại mật khẩu | backend | Quản trị viên |
| M2 | CN2.1–CN2.4 | Xem và lọc tài liệu; chi tiết và phiên bản; đoạn trích; tệp gốc | backend | Người dùng |
| | CN2.5–CN2.6 | Tải lên tài liệu mới; tải phiên bản mới | backend, ai-service | Quản trị viên |
| | CN2.7–CN2.8 | Đặt phiên bản hiện hành; xóa tài liệu | backend (+ ai-service khi xóa) | Quản trị viên |
| M3 | CN3.1–CN3.3 | Trích xuất và OCR; phân đoạn theo cấu trúc; nhúng, ghi Qdrant và Neo4j | ai-service | Dịch vụ AI |
| | CN3.4–CN3.6 | Theo dõi tiến trình; thử lại; nạp lại | backend | Quản trị viên |
| M4 | CN4.1–CN4.2 | Hỏi đáp có trích dẫn; tìm kiếm ngữ nghĩa | backend, ai-service, LLM | Người dùng |
| | CN4.3–CN4.4 | Xem trích dẫn trên PDF (tô vàng); xem vết xử lý tác tử | backend; frontend | Người dùng |
| M5 | CN5.1–CN5.2 | Nhật ký truy vấn AI; trạng thái dịch vụ AI | backend, ai-service | Quản trị viên; Người dùng |
| | CN5.3–CN5.4 | Quản trị cơ sở tri thức đồ thị; đánh giá cấu hình truy xuất | ai-service | Quản trị viên |

*Bảng 2.5. Phân rã 28 chức năng lõi.*

Đợt hoàn thiện cuối bổ sung chín chức năng cho quản trị tài liệu và vận hành AI. Chúng dùng lại các lớp và kho đã thiết kế, nên được mô tả cùng thiết kế ở Chương 5 thay vì vẽ thêm biểu đồ use case:

| Mã | Chức năng | Tác nhân | Thiết kế |
| :--- | :--- | :--- | :--- |
| CN2.9 | Gắn nhãn tài liệu: mức ràng buộc, lĩnh vực, độ mật | Quản trị viên | Mục 5.4.1 |
| CN2.10 | Duyệt / từ chối phiên bản (người duyệt khác người tải lên) | Quản lý, Quản trị viên | Mục 5.4.1 |
| CN2.11 | Ngừng hiệu lực / khôi phục tài liệu | Quản trị viên | Mục 5.4.1 |
| CN3.7 | Đọc DOCX, XLSX, Markdown, HTML, TXT | Dịch vụ AI | Mục 5.4.2 |
| CN4.5 | Hỏi đáp theo 6 tab (Chung, Quy chế, Nhân sự, IT, Marketing, Tham khảo) | Người dùng | Mục 5.4.3 |
| CN4.6 | Lịch sử hội thoại phía máy chủ, đánh giá 👍/👎 | Người dùng | Mục 5.4.4 |
| CN4.7 | Trả lời câu hỏi lặp lại từ bộ đệm | Hệ thống | Mục 5.4.4 |
| CN5.5 | Giám sát AI: từ chối, độ trễ, cảnh báo, đánh giá | Quản trị viên | Mục 5.4.4 |
| CN5.6 | Duyệt đề xuất câu hỏi kiểm thử từ câu trả lời được 👍 | Quản lý, Quản trị viên | Mục 5.4.4 |

*Bảng 2.6. Chín chức năng bổ sung và nơi thiết kế.*

## 2.5. Biểu đồ use case tổng quan

![Use case tổng quan](assets/vp/H2_3_use_case_tong_quan.png)

*Hình 2.4. Biểu đồ use case tổng quan của hệ thống EAKWP.*

28 chức năng lõi gom thành 9 use case mức cao: bốn cho Người dùng, năm cho Quản trị viên; Quản trị viên kế thừa use case của Người dùng. Dịch vụ AI tham gia nạp tài liệu, hỏi đáp, tìm kiếm và quản trị đồ thị; LLM chỉ tham gia hỏi đáp và có thể vắng mặt (khi đó hệ thống trả lời bằng trích đoạn nguyên văn).

## 2.6. Use case chi tiết theo module

### 2.6.1. M1. Xác thực và quản lý người dùng

![Use case M1](assets/vp/H2_4_uc_xac_thuc_nguoi_dung.png)

*Hình 2.5. Use case của module Xác thực và quản lý người dùng.*

| Use case | Mô tả |
| :--- | :--- |
| Đăng nhập | Kiểm tra email, mật khẩu BCrypt, tài khoản còn hoạt động; cấp JWT có vai trò. Không có tự đăng ký: `POST /api/auth/register` trả `403` trừ khi bật `app.self-registration` (ADR 0012) |
| Đổi mật khẩu | «extend» Đăng nhập: tài khoản còn mật khẩu tạm bị chặn mọi API trừ `/api/me` cho đến khi đổi; cần mật khẩu hiện tại, mật khẩu mới ≥ 8 ký tự có chữ và số; trả JWT mới, các JWT cấp trước đó hết hiệu lực |
| Xem, sửa hồ sơ cá nhân | Xem họ tên, email, chức vụ, phòng ban, quản lý trực tiếp; chỉ tự sửa số điện thoại (họ tên, chức vụ, phòng ban là dữ liệu nhân sự do quản trị viên giữ) |
| Quản lý tài khoản | Quản trị viên xem danh sách (20 dòng/trang), tạo tài khoản với mật khẩu tạm, sửa họ tên, chức vụ, phòng ban, đổi vai trò, khóa/mở khóa, đặt lại mật khẩu (mật khẩu tạm 10 ký tự hiện một lần); mọi API ghi yêu cầu `ADMIN` |

*Bảng 2.7. Use case module M1.*

### 2.6.2. M2. Quản lý tài liệu

![Use case M2](assets/vp/H2_5_uc_quan_ly_tai_lieu.png)

*Hình 2.6. Use case của module Quản lý tài liệu.*

| Use case | Mô tả |
| :--- | :--- |
| Xem danh sách, chi tiết, đoạn trích, tệp gốc | Chỉ tài liệu người dùng được đọc; lọc theo từ khóa, danh mục, trạng thái; đoạn trích có trang và đường dẫn mục (Chương/Điều) |
| Tải lên tài liệu mới | Nhập mã, tiêu đề, danh mục, vai trò được đọc, nhãn; kiểm tra tệp và khởi chạy nạp |
| Tải lên phiên bản mới | Bị chặn khi phiên bản trước đang nạp |
| Đặt phiên bản hiện hành | Chỉ phiên bản đã nạp xong và đã duyệt |
| Xóa tài liệu | Xóa vector ở ai-service trước, dữ liệu quan hệ sau |

*Bảng 2.8. Use case module M2.*

### 2.6.3. M3. Nạp và xử lý tài liệu

![Use case M3](assets/vp/H2_6_uc_nap_tai_lieu.png)

*Hình 2.7. Use case của module Nạp và xử lý tài liệu.*

| Use case | Mô tả |
| :--- | :--- |
| Nạp tài liệu (5 bước) | Bất đồng bộ: (1) đọc và OCR, (2) chia đoạn, (3) lưu `document_chunks`, (4) nhúng và ghi kho vector, (5) đánh dấu `INGESTED` |
| Trích xuất, phân đoạn, nhúng | ai-service đọc lớp văn bản hoặc OCR trang quét, chia theo Chương/Điều (không có cấu trúc thì theo trang), nhúng bằng E5-Small 384 chiều, ghi Qdrant và cùng `chunk_id` vào Neo4j |
| Theo dõi, thử lại, nạp lại | Giao diện hỏi trạng thái theo `taskId`; thử lại phiên bản `FAILED`; nạp lại phiên bản hiện hành sau khi đổi bộ chia đoạn |

*Bảng 2.9. Use case module M3.*

### 2.6.4. M4. Hỏi đáp và tìm kiếm

![Use case M4](assets/vp/H2_7_uc_hoi_dap_tim_kiem.png)

*Hình 2.8. Use case của module Hỏi đáp và tìm kiếm.*

| Use case | Mô tả |
| :--- | :--- |
| Hỏi đáp có trích dẫn | Câu trả lời có số [n] trỏ tới đoạn và trang cụ thể; «include» giới hạn tần suất, lọc quyền, ghi nhật ký; «extend» sinh bằng LLM, xem trích dẫn trên PDF, xem vết tác tử |
| Tìm kiếm ngữ nghĩa | Danh sách đoạn gần nghĩa nhất kèm điểm; dùng chung giới hạn tần suất, lọc quyền, nhật ký |

*Bảng 2.10. Use case module M4.*

### 2.6.5. M5. Giám sát và quản trị tri thức

![Use case M5](assets/vp/H2_8_uc_giam_sat_tri_thuc.png)

*Hình 2.9. Use case của module Giám sát và quản trị tri thức.*

| Use case | Mô tả |
| :--- | :--- |
| Trạng thái dịch vụ AI | Thanh trạng thái: ổn định hay không, độ trễ, số vector |
| Nhật ký truy vấn AI | Tối đa 200 lời gọi gần nhất: người hỏi, vai trò, trạng thái, mô hình, độ trễ |
| Quản trị KB đồ thị | Nạp PDF vào KB1, trang web vào KB2, gộp thành KB, bảo trì trùng lặp và mâu thuẫn (Chương 4) |
| Đánh giá truy xuất | Chạy bộ câu hỏi chuẩn với `flat_rag`, `graph_rag`, `hybrid_rag`, `agent` |

*Bảng 2.11. Use case module M5.*

## 2.7. Kịch bản use case

Mỗi kịch bản gồm tác nhân, điều kiện trước, điều kiện sau, luồng chuẩn và ngoại lệ. Thông báo lỗi lấy nguyên văn từ backend; mọi lỗi có dạng `{"message": "..."}`.

### 2.7.1. Kịch bản Đăng nhập

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng |
| Trước / sau | Có tài khoản do quản trị viên cấp, chưa đăng nhập / Trình duyệt giữ JWT hạn 1 giờ, mở trang mặc định theo vai trò |
| Luồng chuẩn | 1. Nhập email, mật khẩu. 2. `POST /api/auth/login`. 3. `AuthService` tìm người dùng theo email. 4. So khớp BCrypt. 5. Kiểm tra tài khoản còn hoạt động. 6. `JwtService` sinh JWT. 7. Trả `token`, `role`, `fullName`, `mustChangePassword`. 8. Lưu phiên, chuyển trang. |
| Ngoại lệ | 3a/4a. Sai email hoặc mật khẩu: `401` "Email hoặc mật khẩu không đúng." (một thông báo chung để không lộ email nào tồn tại). 5a. Tài khoản bị khóa: `403` "Tài khoản đã bị khóa." 8a. `mustChangePassword = true` (mật khẩu tạm): chuyển tới `/change-password`; mọi API khác trả `403 PASSWORD_CHANGE_REQUIRED` đến khi đổi xong. 8b. JWT hết hạn, hoặc cấp trước lần đổi/đặt lại mật khẩu gần nhất: `401`, về trang đăng nhập. |

*Bảng 2.12. Kịch bản Đăng nhập.*

### 2.7.2. Kịch bản Quản lý người dùng

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên |
| Trước / sau | Đăng nhập `ADMIN` / Tài khoản được tạo hoặc cập nhật; đổi vai trò, khóa và đặt lại mật khẩu có hiệu lực từ yêu cầu kế tiếp của người đó |
| Luồng chuẩn | 1. Mở trang Người dùng, tải danh sách phân trang. 2. Thêm người dùng: họ tên, email, chức vụ, phòng ban, mật khẩu tạm, vai trò. 3. Kiểm tra email chưa có, kiểm tra mật khẩu theo `PasswordPolicy`, băm mật khẩu, lưu `active = true`, `must_change_password = true`. 4. Nút "Quản lý" mở ngăn quản lý tài khoản: sửa thông tin `PATCH /api/users/{id}`; đổi vai trò `PATCH /api/users/{id}/role`. 5. Đặt lại mật khẩu: `POST /api/users/{id}/reset-password` trả mật khẩu tạm một lần, đặt `password_changed_at` (phiên cũ hết hiệu lực). 6. Khóa: `PATCH /api/users/{id}/status`. |
| Ngoại lệ | 3a. Email đã có: `409` "Email đã tồn tại." 3b. Mật khẩu yếu: `400` "Mật khẩu phải có cả chữ và số." 3c/4a. Vai trò ngoài bốn vai trò: `400` "Vai trò không hợp lệ." *. Người gọi không phải `ADMIN`: `403`. |

*Bảng 2.13. Kịch bản Quản lý người dùng.*

### 2.7.3. Kịch bản Tải lên tài liệu mới

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên; Quản lý (duyệt); Dịch vụ AI |
| Trước / sau | Đăng nhập `ADMIN`, có tệp / Có tài liệu, phiên bản 1 và nhiệm vụ nạp; nạp xong thì phiên bản `INGESTED` ở trạng thái chờ duyệt, chỉ vào trợ lý sau khi một người khác người tải lên duyệt |
| Luồng chuẩn | 1. Nhập mã, tiêu đề, danh mục, vai trò được đọc (trống là `*`), nhãn, chọn tệp. 2. `POST /api/documents/upload` (multipart). 3. Kiểm tra mã chưa tồn tại. 4. Kiểm tra tệp: có tệp, đuôi được hỗ trợ, byte đầu khớp đuôi (`%PDF-`, ZIP cho DOCX/XLSX, không có byte NUL cho văn bản), không quá 25 MB; lưu tên UUID kèm đuôi gốc, tính SHA-256. 5. Lưu `documents`, `document_versions` (số 1, `PROCESSING`, chờ duyệt), `ingestion_tasks`. 6. Gọi `IngestionService.process` bất đồng bộ, trả ngay `202` kèm `taskId`. 7. Giao diện hiển thị bước 1–5. 8. Người duyệt bấm Duyệt: phiên bản được nạp vào Qdrant và Neo4j. |
| Ngoại lệ | 3a. `409` "Mã tài liệu đã tồn tại." 4a. `400` "Vui lòng chọn tệp tài liệu." 4b. `400` "Chỉ hỗ trợ tệp PDF, Word (.docx), Excel (.xlsx), Markdown, HTML hoặc văn bản (.txt)." 4c. `400` "Nội dung tệp không khớp với định dạng .pdf." 4d. `413` "Tệp vượt quá 25 MB." 5a. Lỗi khi lưu: xóa tệp vừa ghi. 7a. Lỗi pipeline: `FAILED` kèm lý do. 8a. Tự duyệt: được phép sau khi xác nhận, ghi chú "Tự duyệt" (ADR 0013); khi `app.documents.allow-self-review=false`: `403`. |

*Bảng 2.14. Kịch bản Tải lên tài liệu mới.*

### 2.7.4. Kịch bản Tải lên phiên bản mới và đặt hiện hành

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên |
| Trước / sau | Tài liệu đã có, không phiên bản nào đang `PROCESSING` / Phiên bản mới được nạp và trở thành hiện hành; vector bản cũ bị xóa khỏi Qdrant, bản ghi bản cũ được giữ |
| Luồng chuẩn | 1. Mở chi tiết tài liệu, chọn Tải phiên bản mới. 2. Kiểm tra không có phiên bản đang nạp, lưu tệp, tạo phiên bản `PROCESSING`. 3. Pipeline như 2.7.3. 4. Khi `INGESTED` và đã duyệt, đặt hiện hành, xóa vector các phiên bản khác (`dropSupersededVectors`). 5. Quay về bản cũ: chọn phiên bản, bấm Đặt hiện hành (`PATCH /api/documents/versions/{id}/current`). |
| Ngoại lệ | 2a. `409` "Vui lòng đợi phiên bản trước nạp xong." 5a. Phiên bản chưa nạp xong hoặc chưa duyệt: `409`. 5b. Không ghi lại được vector: `502`, cờ hiện hành giữ nguyên. |

*Bảng 2.15. Kịch bản Tải lên phiên bản mới và đặt hiện hành.*

### 2.7.5. Kịch bản Thử lại và nạp lại

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên |
| Trước / sau | Thử lại: phiên bản `FAILED`. Nạp lại: phiên bản hiện hành `INGESTED` / Phiên bản được nạp lại từ tệp gốc, chunk và vector cũ được thay |
| Luồng chuẩn | 1. Bấm Thử lại (`POST /api/documents/versions/{id}/retry`) hoặc Nạp lại (`.../reindex`). 2. Kiểm tra trạng thái và tệp gốc. 3. Thử lại: xóa chunk cũ rồi về `PROCESSING`. Nạp lại: về `PROCESSING`, giữ chunk cũ tới khi có bản mới. 4. Chạy pipeline; nạp lại dùng cờ `replaceExisting`. |
| Ngoại lệ | 2a. `409` "Chỉ có thể nạp lại phiên bản đang lỗi." 2b. `409` "Chỉ nạp lại được phiên bản hiện hành đã nạp xong." 2c. `400` "Tệp gốc không còn trên máy chủ, vui lòng tải phiên bản mới." |

*Bảng 2.16. Kịch bản Thử lại và nạp lại.*

### 2.7.6. Kịch bản Hỏi đáp có trích dẫn

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng; Dịch vụ AI; LLM |
| Trước / sau | Đăng nhập, có tài liệu đã duyệt mà người dùng được đọc / Câu trả lời có trích dẫn hoặc lời từ chối; câu hỏi, câu trả lời và trích dẫn được lưu vào lịch sử; một dòng `ai_audit_logs` |
| Luồng chuẩn | 1. Chọn tab (Chung, Quy chế, Nhân sự, IT, Marketing, Tham khảo), nhập câu hỏi (tối đa 2.000 ký tự). 2. `POST /api/ai/chat`. 3. Backend tăng bộ đếm Redis. 4. Đổi tab thành bộ lọc tài liệu; gắn vai trò từ JWT; dựng ngữ cảnh từ hai lượt hỏi–đáp gần nhất đã lưu (bỏ lịch sử trình duyệt gửi). 5. Câu hỏi độc lập đã có trong bộ đệm: trả ngay. 6. ai-service giao tác tử: nhận thức câu hỏi, chọn luật, chọn công cụ. 7. Truy xuất Qdrant và Neo4j có lọc quyền và tab, chấm lại bằng cross-encoder, chọn bằng chứng. 8. LLM được phép theo độ mật tài liệu viết câu trả lời có [n]; bộ kiểm định đối chiếu với đoạn trích. 9. Backend lưu lịch sử và nhật ký. 10. Giao diện hiển thị câu trả lời, trích dẫn, vết tác tử; bấm trích dẫn để mở PDF tại đoạn tô vàng. |
| Ngoại lệ | 3a. `429` "Bạn gửi quá nhiều yêu cầu, vui lòng thử lại sau một phút." (nhật ký `RATE_LIMITED`). 7a. Không đủ bằng chứng: từ chối, không gọi LLM. 8a. Không có LLM hoặc LLM lỗi: trả trích đoạn nguyên văn. 8b. Câu hỏi có dấu hiệu chèn lệnh: gắn cờ, ghi nhật ký, không lưu bộ đệm. 6a. ai-service không phản hồi: `502` (nhật ký `ERROR`). |

*Bảng 2.17. Kịch bản Hỏi đáp có trích dẫn.*

### 2.7.7. Kịch bản Tìm kiếm ngữ nghĩa

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng; Dịch vụ AI |
| Trước / sau | Đăng nhập / Danh sách đoạn xếp theo độ liên quan; nhật ký `SEARCH` |
| Luồng chuẩn | 1. Nhập từ khóa hoặc câu hỏi, có thể chọn tài liệu và số kết quả. 2. Backend áp dụng giới hạn tần suất và quyền như 2.7.6. 3. ai-service nhúng truy vấn, tìm Qdrant có lọc quyền, trả đoạn kèm điểm, trang, đường dẫn mục. 4. Giao diện tô đậm từ khớp, cho mở đoạn trên PDF. |
| Ngoại lệ | 2a. Như 3a của 2.7.6. 3a. Không đoạn nào đạt ngưỡng: danh sách rỗng, gợi ý từ khóa khác. |

*Bảng 2.18. Kịch bản Tìm kiếm ngữ nghĩa.*

### 2.7.8. Kịch bản Xóa tài liệu

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên; Dịch vụ AI |
| Trước / sau | Đăng nhập `ADMIN`, đã chọn tài liệu / Vector, chunk, phiên bản, nhiệm vụ, tài liệu và tệp gốc bị xóa |
| Luồng chuẩn | 1. Chọn tài liệu, bấm Xóa, xác nhận. 2. Kiểm tra không tài liệu nào đang nạp. 3. Gọi ai-service xóa vector và nút đồ thị theo `document_id`. 4. Xóa tệp của mọi phiên bản. 5. Xóa dữ liệu quan hệ trong một giao dịch. 6. Trả số tài liệu đã xóa. |
| Ngoại lệ | 1a. `400` "Vui lòng chọn tài liệu cần xóa." 2a. `409` "Không thể xóa ... khi đang nạp." 3a. ai-service lỗi: `502`, **không xóa gì trong PostgreSQL** để không để lại vector mồ côi. |

*Bảng 2.19. Kịch bản Xóa tài liệu.*

## 2.8. Biểu đồ tuần tự

Các biểu đồ dùng ký hiệu Boundary – Control – Entity: trang giao diện là «boundary», controller và service là «control», repository là «entity», hệ thống ngoài là lifeline thường; thông điệp trả về nét đứt, nhánh lỗi trong khối `alt`.

### 2.8.1. Đăng nhập

![Tuần tự đăng nhập](assets/vp/H2_9_tuan_tu_dang_nhap.png)

*Hình 2.10. Biểu đồ tuần tự chức năng Đăng nhập.*

Kiểm tra mật khẩu và trạng thái hoạt động nằm cùng `AuthService.login`; chỉ nhánh hợp lệ mới gọi `generateToken`, nên tài khoản bị khóa không thể nhận token. Token vẫn được cấp cho tài khoản còn mật khẩu tạm, nhưng `JwtAuthenticationFilter` chỉ cho token đó gọi `/api/me` (xem và đổi mật khẩu); token có thời điểm cấp (`iat`) trước `password_changed_at` bị từ chối.

### 2.8.2. Quản lý người dùng

![Tuần tự quản lý người dùng](assets/vp/SQ_quan_ly_nguoi_dung.png)

*Hình 2.11. Biểu đồ tuần tự chức năng Quản lý người dùng (tạo và khóa tài khoản).*

Kiểm tra `ADMIN` diễn ra ở `SecurityConfig` trước Controller. JWT chỉ mang email; mỗi yêu cầu, `JwtAuthenticationFilter` đọc lại người dùng để lấy vai trò hiện tại, nên đổi vai trò hay khóa tài khoản có hiệu lực ngay từ yêu cầu kế tiếp.

### 2.8.3. Tải lên và nạp tài liệu

![Tuần tự tải lên và nạp](assets/vp/H2_10_tuan_tu_tai_len_nap.png)

*Hình 2.12. Biểu đồ tuần tự chức năng Tải lên và nạp tài liệu.*

`process(taskId)` (thông điệp 7) là lời gọi bất đồng bộ nên `202 ACCEPTED` (thông điệp 9) trả về trước khi pipeline chạy. Các thông điệp 10–14 chạy trên luồng `@Async`, chunk được gửi sang ai-service theo lô (khối `loop`); mỗi bước cập nhật `ingestion_tasks`, giao diện đọc qua `GET /api/ai/status/{taskId}`. Một PDF 40 trang có OCR vì vậy không giữ kết nối HTTP hàng phút.

### 2.8.4. Tải phiên bản mới và đặt hiện hành

![Tuần tự phiên bản mới](assets/vp/SQ_phien_ban_moi.png)

*Hình 2.13. Biểu đồ tuần tự chức năng Tải phiên bản mới và đặt hiện hành.*

Còn phiên bản `PROCESSING` thì trả `409`, vì hai pipeline song song sẽ tranh cờ hiện hành. Khi đặt lại một bản cũ, backend ghi lại chunk của bản đó vào Qdrant (thông điệp 17–19) **trước** khi đổi `is_current` và xóa vector các bản khác (20–22); ai-service lỗi thì trả `502` và giữ nguyên bản hiện hành, nên hỏi đáp không bao giờ trỏ vào phiên bản không có vector.

### 2.8.5. Thử lại nạp

![Tuần tự thử lại](assets/vp/SQ_thu_lai_nap_lai.png)

*Hình 2.14. Biểu đồ tuần tự chức năng Thử lại nạp tài liệu.*

Ba nhánh `alt` khớp ba ngoại lệ của kịch bản 2.7.5. Chunk cũ bị xóa trước khi chuyển trạng thái để lần nạp mới không trộn với kết quả dở dang. Nạp lại có cùng cấu trúc, điều kiện là bản hiện hành `INGESTED`, gọi `process(taskId, true)`.

### 2.8.6. Hỏi đáp có trích dẫn

![Tuần tự hỏi đáp](assets/vp/H2_11_tuan_tu_hoi_dap.png)

*Hình 2.15. Biểu đồ tuần tự chức năng Hỏi đáp có trích dẫn.*

`AiGatewayService` là điểm duy nhất áp dụng ba chính sách cắt ngang: giới hạn tần suất (thông điệp 4–7, khóa Redis `ai:rate:{email}:{phút}`), gắn quyền (10) và kiểm toán (8, 13); cả yêu cầu bị chặn `429` cũng được ghi. Bên trong ai-service, tác tử chọn công cụ (Chương 5), truy xuất lai trình bày ở Chương 4.

### 2.8.7. Tìm kiếm ngữ nghĩa

![Tuần tự tìm kiếm](assets/vp/SQ_tim_kiem.png)

*Hình 2.16. Biểu đồ tuần tự chức năng Tìm kiếm ngữ nghĩa.*

Tìm kiếm đi qua cùng `AiGatewayService` nên dùng chung giới hạn tần suất, quyền và nhật ký; ai-service chỉ truy xuất và chấm lại, không gọi tác tử và LLM.

### 2.8.8. Xóa tài liệu

![Tuần tự xóa tài liệu](assets/vp/SQ_xoa_tai_lieu.png)

*Hình 2.17. Biểu đồ tuần tự chức năng Xóa tài liệu.*

`DocumentService.delete` đi qua danh sách ba lần: kiểm tra (có tài liệu đang nạp thì `409`), xóa vector ở ai-service (lỗi thì `502`, không xóa dòng nào), rồi mới xóa tệp và các bảng. Không có bản ghi nào bị xóa khi vector còn trong Qdrant.

## 2.9. Biểu đồ hoạt động

Mỗi biểu đồ chia làn theo bên thực hiện (người dùng, frontend, backend, ai-service), cho thấy bước nào chạy ở đâu và nhánh lỗi dừng ở tầng nào.

### 2.9.1. Đăng nhập

![Hoạt động đăng nhập](assets/vp/HD_dang_nhap.png)

*Hình 2.18. Biểu đồ hoạt động chức năng Đăng nhập.*

Ba nút quyết định ở làn Backend ứng với ba kiểm tra trong `AuthService.login`.

### 2.9.2. Quản lý người dùng

![Hoạt động quản lý người dùng](assets/vp/HD_quan_ly_nguoi_dung.png)

*Hình 2.19. Biểu đồ hoạt động chức năng Quản lý người dùng.*

### 2.9.3. Tải lên và nạp tài liệu

![Hoạt động tải lên và nạp](assets/vp/HD_tai_len_nap.png)

*Hình 2.20. Biểu đồ hoạt động chức năng Tải lên và nạp tài liệu.*

Sau khi tạo nhiệm vụ, luồng tách hai nhánh song song: một nhánh trả `202` để giao diện hỏi trạng thái mỗi 1,4 giây, nhánh kia chạy pipeline. ai-service không trích xuất được một PDF thì backend dùng PDFBox thay thế.

### 2.9.4. Hỏi đáp có trích dẫn

![Hoạt động hỏi đáp](assets/vp/HD_hoi_dap.png)

*Hình 2.21. Biểu đồ hoạt động chức năng Hỏi đáp có trích dẫn.*

Cả nhánh có câu trả lời và nhánh từ chối đều quay về backend để ghi nhật ký.

### 2.9.5. Tìm kiếm ngữ nghĩa

![Hoạt động tìm kiếm](assets/vp/HD_tim_kiem.png)

*Hình 2.22. Biểu đồ hoạt động chức năng Tìm kiếm ngữ nghĩa.*

### 2.9.6. Xóa tài liệu

![Hoạt động xóa tài liệu](assets/vp/HD_xoa_tai_lieu.png)

*Hình 2.23. Biểu đồ hoạt động chức năng Xóa tài liệu.*

### 2.9.7. Vòng đời phiên bản tài liệu

![Vòng đời phiên bản](assets/vp/H2_12_hoat_dong_vong_doi_phien_ban.png)

*Hình 2.24. Biểu đồ hoạt động vòng đời của một phiên bản tài liệu.*

| Bước | Trạng thái nhiệm vụ | Thông điệp hiển thị (rút gọn) |
| ---: | :--- | :--- |
| 1 | `PROCESSING` | Đang đọc tệp tài liệu (OCR nếu là PDF scan) |
| 2 | `PROCESSING` | Đã trích xuất N trang (OCR k trang), đang chia đoạn |
| 3 | `PROCESSING` | Đã tạo M đoạn trích, đang tạo embedding |
| 4 | `PROCESSING` | Đang ghi kho vector |
| 5 | `INGESTED` | Đã đưa tài liệu vào kho (hoặc: chờ duyệt) |
| giữ nguyên | `FAILED` | Lý do lỗi |

*Bảng 2.20. Các bước của nhiệm vụ nạp (`IngestionService`).*

Ở bước 5, phiên bản được lưu `INGESTED` trước rồi mới đánh dấu hiện hành và xóa vector bản cũ; làm ngược lại thì luồng bất đồng bộ có thể ghi đè cờ hiện hành bằng bản sao cũ của thực thể.

### 2.9.8. Biểu đồ trạng thái

![Trạng thái phiên bản](assets/vp/TT_phien_ban.png)

*Hình 2.25. Biểu đồ trạng thái của một phiên bản tài liệu.*

`INGESTED` được tách theo cờ `is_current` vì hai trạng thái cho phép thao tác khác nhau: chỉ bản hiện hành được nạp lại, bản không hiện hành chỉ có thể được đặt hiện hành trở lại. `FAILED` không tự chuyển; phải bấm Thử lại.

![Trạng thái nhiệm vụ nạp](assets/vp/TT_nhiem_vu_nap.png)

*Hình 2.26. Biểu đồ trạng thái của nhiệm vụ nạp (`ingestion_tasks`).*

Lỗi ở bước nào thì nhiệm vụ về `FAILED` và giữ số bước đó, nên giao diện biết pipeline dừng ở đâu.

## 2.10. Từ phân tích đến thiết kế lớp

Thiết kế đi theo năm bước: (1) từ use case rút ra **lớp phân tích** Boundary – Control – Entity; (2) xếp trách nhiệm vào **kiến trúc phân tầng**; (3) chi tiết từng tầng thành **biểu đồ lớp** có thuộc tính, phương thức, stereotype; (4) lập **ma trận truy vết** từ use case tới API và kho; (5) ghi **quyết định thiết kế** cùng phương án bị loại.

### 2.10.1. Lớp phân tích (Boundary – Control – Entity)

Tác nhân chỉ nói chuyện với Boundary, Boundary không chạm Entity, mọi truy cập dữ liệu đi qua Control (quy tắc robustness). Ba use case nhiều quyết định nhất được phân tích:

![Lớp phân tích của use case Hỏi đáp có trích dẫn](assets/vp/PT_1_bce_hoi_dap.png)

*Hình 2.27. Lớp phân tích BCE của use case Hỏi đáp có trích dẫn.*

*Kiểm soát quyền và tần suất* đọc *Người dùng và vai trò*, ghi *Nhật ký kiểm toán*. *Điều phối hỏi đáp* chọn chiến lược theo *Luật tác tử* rồi giao cho ba lớp con: *Truy xuất bằng chứng* (đọc *Đoạn tài liệu*, *Thực thể và quan hệ*), *Tra giá trị thuộc tính* (đọc *Dữ kiện đã giải quyết mâu thuẫn*), *Kiểm định và sinh câu trả lời* (lớp duy nhất qua Boundary *Giao tiếp mô hình ngôn ngữ*). Tách điều phối khỏi truy xuất là gốc của tác tử dựa trên luật ở Chương 5.

![Lớp phân tích của use case Nạp tài liệu](assets/vp/PT_2_bce_nap_tai_lieu.png)

*Hình 2.28. Lớp phân tích BCE của use case Tải lên và nạp tài liệu.*

*Kiểm tra và lưu tệp* chạy khi người dùng chờ và tạo *Tài liệu*, *Phiên bản*; *Điều phối nạp bất đồng bộ* chạy sau khi trả mã nhiệm vụ và gọi *Trích xuất và chia đoạn*, *Lập chỉ mục vector*, *Đồng bộ đồ thị tri thức*. Ranh giới giữa hai lớp là ranh giới giữa lời gọi đồng bộ và `@Async` ở Hình 2.32.

![Lớp phân tích của use case Quản trị cơ sở tri thức](assets/vp/PT_3_bce_quan_tri_kb.png)

*Hình 2.29. Lớp phân tích BCE của use case Quản trị cơ sở tri thức.*

*Xây dựng KB từ nguồn* đọc trang web qua Boundary *Giao tiếp trang web*; *Suy diễn và bảo trì KB* điều phối hợp nhất thực thể, phát hiện trùng lặp và phiên bản, giải quyết mâu thuẫn. Cả ba đọc cùng Entity *Bản thể và luật*: ngay từ phân tích, luật đã là **dữ liệu** chứ không phải mã, và thiết kế giữ nguyên điều đó (node `Rule` trong Neo4j, Chương 4).

### 2.10.2. Kiến trúc phân tầng

![Kiến trúc phân tầng](assets/vp/TK2_1_kien_truc_phan_tang.png)

*Hình 2.30. Kiến trúc phân tầng của EAKWP và các lớp thuộc mỗi tầng.*

Ba quy tắc phụ thuộc: mỗi tầng chỉ gọi tầng ngay dưới; backend và ai-service chỉ gặp nhau ở các lớp Client tầng 4 của backend (`AiParseClient`, `AiIngestClient`, `AiGatewayClient`) gọi tầng API của ai-service kèm `X-Internal-Token`; frontend chỉ gọi backend.

| Tầng | Lớp (backend / ai-service) | Phương thức chính | Phụ thuộc được phép |
| :--- | :--- | :--- | :--- |
| 1. Trình bày | `LoginPage`, `ChatPage`, `SearchPage`, `DocumentsPage`, `UploadPage`, `UsersPage` (React) | `chatApi.ask`, `documentsApi.*` | Chỉ REST của backend |
| 2. API | `AuthController`, `UserController`, `DocumentController`, `IngestionController`, `AiGatewayController` / router `chat`, `search`, `extract`, `ingest`, `knowledge_graph` | `login`, `upload`, `setCurrent`, `chat` / `ask_document_question`, `ingest_chunks` | Tầng 3; quyền qua `SecurityConfig`, `X-Internal-Token` |
| 3. Nghiệp vụ | `AuthService`, `UserService`, `DocumentService`, `IngestionService`, `AiGatewayService` / `RuleBasedAgent`, `RAGService`, `answer_policy`, `pipeline` | `DocumentService.upload`, `IngestionService.process` (`@Async`), `AiGatewayService.chat` / `RuleBasedAgent.ask`, `RAGService.retrieve_hits`, `select_evidence` | Tầng 4; gọi ngang khi chuyển sang luồng bất đồng bộ hoặc chuyển giao chiến lược |
| 4. Truy cập dữ liệu, tích hợp | `*Repository`, `AiParseClient`, `AiIngestClient`, `AiGatewayClient`, `AiRateLimiter`, `PdfProcessor` / `VectorRetriever`, `EmbeddingService`, `RerankerService`, `QdrantService`, `Neo4jStore`, `llm_client` | `parse`, `ingest`, `allow` / `search`, `rerank`, `graph_candidates`, `chat_completion` | Tầng 5; `Neo4jStore` chỉ chạy truy vấn có tên trong tệp `.cypher` |
| 5. Lưu trữ | PostgreSQL, Redis, kho tệp / Qdrant, Neo4j, API LLM | JPA, `INCR` / HTTP Qdrant, Bolt + Cypher, HTTPS | Không phụ thuộc ngược |

*Bảng 2.21. Tầng, lớp, phương thức chính và phụ thuộc được phép.*

Bảng 2.21 xếp lớp theo tầng; Bảng 2.22 và 2.23 xếp cùng các lớp đó theo **gói mã nguồn**, tức là nơi tìm thấy chúng trong kho mã. Mỗi gói Java là một thư mục dưới `backend/src/main/java/com/tho/enterpriseai/`, mỗi gói Python một thư mục dưới `ai-service/app/`; tầng Controller/router chỉ gọi tầng Service của cùng gói hoặc gói `ai`.

| Dịch vụ | Gói | Lớp chính | Phương thức tiêu biểu | Chương trình bày mã |
| :--- | :--- | :--- | :--- | :--- |
| backend | `auth`, `security` | `AuthController`, `AuthService`, `JwtService`, `JwtAuthenticationFilter`, `CurrentUser` | `login`, `generateToken`, `doFilterInternal` | 2.8.1 |
| backend | `user` | `UserController`, `UserService`, `UserRepository`, `User` | `createUser`, `updateRole`, `setActive` | 2.8.2 |
| backend | `document` | `DocumentController`, `DocumentService`, `IngestionService`, `DocumentReviewService`, `AiParseClient`, `AiIngestClient`, `DocumentFormats`, `DocumentLabels`, 3 Entity + 4 Repository | `upload`, `process` (`@Async`), `setCurrent`, `approve`, `retire`, `ingest` | 2.8.3–2.8.5, 5.2.3, 5.4.1 |
| backend | `ai` | `AiGatewayController`, `AiGatewayService`, `AiGatewayClient`, `AiRateLimiter`, `AiAnswerCache`, `ChatScope`, `AiMonitoringService`, `PiiMasker` | `chat`, `forward`, `sanitize`, `allow`, `key`, `invalidateAll` | 2.8.6, 5.2.2, 5.4.3–5.4.4 |
| backend | `chat` | `ChatHistoryController`, `ChatHistoryService`, `QaSuggestionController`, `QaSuggestionService`, 4 Entity | `ask`, `feedback`, `onFeedback`, `review`, `exportAccepted` | 5.4.4 |
| backend | `config` | `SecurityConfig`, `AsyncConfig`, `ApiExceptionHandler`, `DemoDataInitializer` | `securityFilterChain`, `passwordEncoder` | 5.3.1 |

*Bảng 2.22. Gói mã nguồn của backend: lớp, phương thức và nơi trình bày mã.*

| Dịch vụ | Gói | Lớp chính | Phương thức tiêu biểu | Chương trình bày mã |
| :--- | :--- | :--- | :--- | :--- |
| ai-service | `api.v1` | router `chat`, `search`, `extract`, `ingest`, `knowledge_graph`, `evaluation` | `ask_document_question`, `ingest_chunks`, `scope_counts` | 5.2.4 |
| ai-service | `agent` | `RuleBasedAgent`, `perception`, `rules`, `tools` (`RetrieveTool`, `KBAttributeTool`) | `ask`, `perceive`, `match` | 5.5 |
| ai-service | gốc `app` (truy xuất, trả lời) | `RAGService`, `answer_policy`, `VectorRetriever`, `EmbeddingService`, `RerankerService`, `QdrantService`, `llm_client`, `llm_policy`, `guardrails`, `document_scope`, `chat_scopes` | `retrieve_hits`, `select_evidence`, `embed_query`, `rerank`, `chat_completion`, `restrict` | 3.3, 4.4, 4.8 |
| ai-service | gốc `app` (xử lý tài liệu) | `document_parser`, `office_parser`, `ocr_correction`, `adaptive_chunker` | `extract_text_from_pdf`, `ocr_page`, `parse_document`, `correct_text`, `chunk_nodes` | 4.3, 5.4.2 |
| ai-service | `knowledge_graph` | `Neo4jStore`, `pipeline`, `extract`, `consistency`, `ontology`, `cypher_loader`, `service` | `apply_record`, `maintain`, `graph_search`, `pages_to_nodes`, `measure_overlaps` | 4.6–4.8 |
| ai-service | `knowledge_graph/cypher` | 10 tệp `00_ontology` … `09_inference` | các truy vấn có tên `// :name …` | 4.6 |

*Bảng 2.23. Gói mã nguồn của ai-service: lớp, phương thức và nơi trình bày mã.*

### 2.10.3. Biểu đồ lớp thiết kế theo module

Stereotype lấy từ annotation Spring (`«RestController»`, `«Service»`, `«Repository»`, `«Entity»`) hoặc vai trò trong Python (`«module»`, `«router»`, `«Cypher»`); `-` là private, `+` là public; mũi tên nét đứt là phụ thuộc.

![Lớp backend: quản lý tài liệu](assets/vp/TK2_2_lop_backend_tai_lieu.png)

*Hình 2.31. Biểu đồ lớp module tài liệu của backend: truy vấn, phiên bản và PDF.*

`DocumentService` là lớp nghiệp vụ duy nhất mà hai Controller gọi; mỗi Repository đứng trên Entity nó quản lý. Quan hệ `DocumentEntity 1 : 1..* DocumentVersionEntity 1 : 0..* DocumentChunkEntity` chính là vòng đời phiên bản ở Hình 2.24; `current` cùng `setCurrent` hiện thực ràng buộc "mỗi tài liệu đúng một phiên bản hiện hành".

![Lớp backend: nạp tài liệu](assets/vp/TK2_3_lop_backend_nap_tai_lieu.png)

*Hình 2.32. Biểu đồ lớp luồng nạp tài liệu: từ backend sang API nội bộ của ai-service.*

`DocumentService.upload` lưu tệp, tạo phiên bản và nhiệm vụ, giao `IngestionService.process` chạy `@Async`. `IngestionService` gọi `AiParseClient.parse` (`POST /api/v1/extract`), `AiIngestClient.ingest` (`POST /api/v1/ingest`) và dùng `PdfProcessor` làm đường dự phòng; hai router ở đáy hình là điểm duy nhất hai dịch vụ nối nhau trong luồng nạp.

![Lớp backend: AI Gateway](assets/vp/TK2_4_lop_backend_ai_gateway.png)

*Hình 2.33. Biểu đồ lớp module AI Gateway của backend.*

`AiGatewayService` giao bốn trách nhiệm cho bốn lớp: giới hạn tần suất (`AiRateLimiter`, `INCR` Redis cửa sổ 1 phút), người dùng hiện tại (`CurrentUser`), chuyển tiếp (`AiGatewayClient`), kiểm toán (`AiAuditLogRepository`). Đây là thiết kế của lớp phân tích *Kiểm soát quyền và tần suất* (Hình 2.27).

![Lớp backend: xác thực và người dùng](assets/vp/TK2_5_lop_backend_xac_thuc.png)

*Hình 2.34. Biểu đồ lớp module xác thực và người dùng.*

`JwtAuthenticationFilter` đứng cùng tầng Controller vì chặn mọi yêu cầu trước Controller; nó dùng `JwtService` kiểm tra token và `UserRepository` xác nhận tài khoản còn hoạt động.

![Lớp ai-service: hỏi đáp](assets/vp/TK2_6_lop_ai_hoi_dap.png)

*Hình 2.35. Biểu đồ lớp luồng hỏi đáp của ai-service: tác tử, RAG và truy cập kho.*

`RuleBasedAgent.ask` nhận `Observation` từ `perception.perceive` rồi gọi `rules.match` (chạy `SELECT_AGENT_RULE` trên các node `AgentRule`). Theo luật được chọn, tác tử gọi `RetrieveTool` → `RAGService` hoặc `KBAttributeTool` → `Neo4jStore.attribute_values`. `RAGService.retrieve_hits` gọi song song `VectorRetriever.search` (Qdrant) và `graph_search` (Neo4j), trộn bằng `_fuse_hits` (RRF), lọc bằng `answer_policy.select_evidence`, cuối cùng `llm_client.chat_completion`. Đường đi của một câu hỏi thật qua các lớp này, kèm tham số Cypher và hàng Neo4j trả về, có trong `data/eval/results/trace/trace_question.md`.

![Lớp ai-service: cơ sở tri thức](assets/vp/TK2_7_lop_ai_tri_thuc.png)

*Hình 2.36. Biểu đồ lớp phần cơ sở tri thức của ai-service và các tệp Cypher.*

Nguyên tắc **Python đo, Cypher quyết định**: `extract` và `consistency` chỉ đọc văn bản và đo; hợp nhất, trùng lặp, chuỗi phiên bản, giải quyết mâu thuẫn và chọn luật tác tử là các truy vấn trong `09_inference.cypher`, đọc bản thể ở `00_ontology.cypher` và luật ở `08_rules.cypher`. `Neo4jStore` không chứa câu Cypher nào; nó chạy các khối có tên do `cypher_loader` đọc từ tệp.

### 2.10.4. Ma trận truy vết

| Use case | Lớp phân tích (B / C / E) | Lớp thiết kế | API | PostgreSQL / Qdrant / Neo4j |
| :--- | :--- | :--- | :--- | :--- |
| Đăng nhập (M1) | Màn hình đăng nhập / Xác thực / Người dùng | `AuthController.login`, `AuthService.login`, `JwtService.generateToken`, `UserRepository.findByEmail` | `POST /api/auth/login` | `users` |
| Hồ sơ, đổi mật khẩu (M1) | Màn hình hồ sơ, đổi mật khẩu / Hồ sơ / Người dùng | `MeController`, `ProfileService.update`, `changePassword`, `PasswordPolicy.check`, `JwtAuthenticationFilter` | `GET`, `PATCH /api/me`; `PATCH /api/me/password` | `users` |
| Quản lý người dùng (M1) | Màn hình người dùng / Quản lý tài khoản / Người dùng | `UserController`, `UserService.createUser`, `updateDetails`, `resetPassword`, `updateRole`, `setActive` | `/api/users`, `/{id}`, `/{id}/reset-password`, `/{id}/role`, `/{id}/status` | `users` |
| Tải lên tài liệu (M2) | Màn hình tải lên / Kiểm tra và lưu tệp, Điều phối nạp / Tài liệu, Phiên bản, Nhiệm vụ | `DocumentController.upload`, `DocumentService.upload`, `DocumentFormats.checkHeader`, `IngestionService.process` | `POST /api/documents/upload` | `documents`, `document_versions`, `ingestion_tasks` |
| Nạp 5 bước (M3) | Trích xuất và chia đoạn, Lập chỉ mục, Đồng bộ đồ thị / Đoạn, Vector, Thực thể | `AiParseClient.parse`, `AiIngestClient.ingest`; `extract_pdf`, `ingest_chunks`, `QdrantService.upsert_chunks`, `Neo4jStore.upsert_record` | `POST /api/v1/extract`, `/api/v1/ingest` | `document_chunks`; `enterprise_documents`; `Document`, `Chunk`, `Entity` |
| Theo dõi nạp (M3) | Màn hình tải lên / Điều phối nạp / Nhiệm vụ | `IngestionController.status` | `GET /api/ai/status/{taskId}` | `ingestion_tasks` |
| Đặt hiện hành (M2) | Chi tiết tài liệu / Quản lý phiên bản / Phiên bản | `DocumentService.setCurrent`, `IngestionService.dropSupersededVectors` | `PATCH /api/documents/versions/{id}/current` | `document_versions.is_current`; điểm Qdrant |
| Xóa tài liệu (M2) | Danh sách / Xóa / Tài liệu, Đoạn, Vector | `DocumentService.delete`, `AiIngestClient.deleteDocumentVectors`, `Neo4jStore.delete_document` | `DELETE /api/documents` | 4 bảng tài liệu; Qdrant; `DELETE_DOCUMENT_CHUNKS` |
| Hỏi đáp (M4) | Màn hình hỏi đáp / Kiểm soát quyền, Điều phối, Truy xuất, Tra thuộc tính, Kiểm định và sinh / Người dùng, Nhật ký, Đoạn, Thực thể, Dữ kiện, Luật tác tử | `ChatHistoryService.ask`, `AiGatewayService.chat`, `AiRateLimiter.allow`; `RuleBasedAgent.ask`, `rules.match`, `RAGService.retrieve_hits`, `select_evidence`, `chat_completion` | `POST /api/ai/chat` → `/api/v1/chat/ask` | `chat_*`, `ai_audit_logs`; Qdrant; `AgentRule`, `Chunk`, `Claim` |
| Tìm kiếm (M4) | Màn hình tìm kiếm / Kiểm soát quyền, Truy xuất / Đoạn | `AiGatewayService.search`, `VectorRetriever.search` | `POST /api/ai/search` | `ai_audit_logs`; Qdrant |
| Xem trích dẫn trên PDF (M4) | Màn hình hỏi đáp / Hiển thị bằng chứng / Đoạn | `DocumentService.renderChunkPdf`, `PdfProcessor.renderPdfWithHighlight` | `GET /api/documents/{id}/chunks/{chunkId}/highlighted` | `document_chunks.highlight_json` |
| Nhật ký AI (M5) | Tổng quan / Kiểm toán / Nhật ký | `AiGatewayService.recentAudit`, `AiMonitoringService.summary` | `GET /api/ai/audit`, `/api/ai/monitoring` | `ai_audit_logs`, `chat_messages` |
| Quản trị KB (M5) | Quản trị KB / Xây dựng KB, Suy diễn và bảo trì / Tài liệu, Thực thể, Bản thể và luật, Dữ kiện | router `knowledge_graph`, `pipeline.load_pdf_folder`, `load_links`, `merge`, `maintain`; `Neo4jStore.seed_knowledge` | `/api/v1/knowledge-graph/*` | `KnowledgeBase`, `Concept`, `Alias`, `Rule`, `AgentRule`, `Claim` |
| Đánh giá truy xuất (M5) | Quản trị / Đánh giá / Bộ câu hỏi chuẩn | `scripts/25_eval_by_group.py`, `26_quality_gate.py`, `30_eval_scopes.py` | `/api/v1/eval/*` | Qdrant, Neo4j; `data/eval/results` |

*Bảng 2.24. Ma trận truy vết từ use case đến lớp, API và kho dữ liệu.*

Mọi lớp trong Hình 2.31–2.36 thuộc ít nhất một use case. Hỏi đáp là use case duy nhất chạm cả ba kho, nên Chương 4 và 5 tập trung vào luồng này.

### 2.10.5. Quyết định thiết kế

| Quyết định | Phương án đã xét | Lý do chọn |
| :--- | :--- | :--- |
| Tách backend (Java) và ai-service (Python) | Nguyên khối Python hoặc Java | Thư viện OCR, nhúng, LLM ở Python; giao dịch và phân quyền thuận hơn với Spring; ai-service tốn CPU/RAM nên mở rộng riêng; lỗi mô hình không làm sập phần tài liệu |
| Đa kho: PostgreSQL, Qdrant, Neo4j, Redis | Chỉ PostgreSQL + pgvector; chỉ Neo4j | Mỗi loại truy vấn dùng kho hợp nhất: giao dịch – PostgreSQL; láng giềng gần có lọc quyền – Qdrant; nhiều bước nhảy và suy diễn – Neo4j; bộ đếm có hạn – Redis. Cái giá: giữ nhất quán qua `chunk_id` chung |
| KB trên Neo4j viết bằng Cypher (bản thể, luật, suy diễn) | Luật trong mã Python; RDF/OWL | Sửa luật không cần sửa mã; truy vết được; Cypher đủ diễn đạt luật cần dùng |
| Tác tử dựa trên luật chọn chiến lược | Luôn một chiến lược; để LLM tự chọn công cụ | Giải thích được (`agent_trace`), không tốn thêm lời gọi LLM, bảng luật là dữ liệu trong KB |
| Truy xuất lai vector + đồ thị (RRF) rồi cổng bằng chứng | Chỉ vector; chỉ đồ thị | Đường đồ thị là cách duy nhất để KB1/KB2 vào câu trả lời; cổng chặn đoạn nhiễu trước khi gọi LLM |
| HTTP đồng bộ giữa dịch vụ, nạp bằng `@Async` | Hàng đợi (RabbitMQ, Kafka) | Tải hiện tại nhỏ; `ingestion_tasks` đủ để theo dõi và thử lại. Hạn chế: nhiệm vụ đang chạy mất khi backend khởi động lại |

*Bảng 2.25. Các quyết định thiết kế chính.*

## 2.11. Thiết kế cơ sở dữ liệu

### 2.11.1. Lựa chọn SQL và NoSQL

| Kho | Loại | Mô hình | Dữ liệu | Lý do chọn |
| :--- | :--- | :--- | :--- | :--- |
| PostgreSQL 15 | SQL | Bảng, khóa chính, khóa ngoại, `UNIQUE`, `CHECK` | Người dùng, tài liệu, phiên bản, chunk, nhiệm vụ, nhật ký AI, lịch sử hội thoại | Cần giao dịch ACID (đổi hiện hành, xóa nhiều bảng), ràng buộc duy nhất, lọc và phân trang |
| Qdrant | NoSQL – vector | Điểm = vector 384 chiều + payload JSON | Vector của từng chunk kèm quyền và nhãn | Tìm k láng giềng gần theo cosine trên HNSW, lọc payload ngay trong truy vấn |
| Neo4j 5 | NoSQL – đồ thị | Nút, cạnh có nhãn và thuộc tính | Tài liệu, chunk, thực thể, khẳng định, bản thể, luật (Chương 4) | Truy vấn nhiều bước nhảy và suy diễn bằng Cypher |
| Redis 7 | NoSQL – key-value | Khóa → giá trị, có TTL | `ai:rate:{email}:{phút}`; `ai:answers:<sha256>`, `ai:answers:version` | `INCR` nguyên tử, tự hết hạn, dưới mili giây |

*Bảng 2.26. Lựa chọn SQL và NoSQL cho từng loại dữ liệu.*

**PostgreSQL là nguồn sự thật**, ba kho NoSQL là dữ liệu dẫn xuất hoặc tạm thời: mất Qdrant hoặc Neo4j thì dựng lại từ PostgreSQL và tệp gốc; mất Redis chỉ làm bộ đếm và bộ đệm trống (backend cho qua khi Redis lỗi). Một `chunk_id` sinh ở backend đi xuyên qua ba kho (point id Qdrant = UUIDv5(`chunk_id`), `Chunk.chunk_id` trong Neo4j), nên một đoạn tìm thấy ở đâu cũng mở được đúng phiên bản và đúng trang để tô vàng.

### 2.11.2. Sơ đồ thực thể – quan hệ

![ERD PostgreSQL](assets/vp/H2_14_erd_postgresql.png)

*Hình 2.37. Sơ đồ thực thể – quan hệ của cơ sở dữ liệu PostgreSQL (nhóm bảng tài liệu và nhật ký).*

Lược đồ do Flyway quản lý (V1–V11), Hibernate chạy chế độ `validate`. Năm quan hệ một – nhiều của nhóm tài liệu (`documents` → `document_versions`, `document_chunks`, `ingestion_tasks`; `document_versions` → `document_chunks`, `ingestion_tasks`) có khóa ngoại vật lý `ON DELETE CASCADE` từ V3. `ai_audit_logs` cố ý không trỏ tới `users` hay `documents`: mỗi dòng là ảnh chụp lúc hỏi, xóa tài liệu hay người dùng không làm mất nhật ký.

### 2.11.3. Từ điển dữ liệu

| Bảng | Cột chính (kiểu) | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `users` | `id` uuid, `email`, `full_name`, `password`, `role`, `active`, `manager_id`, `position`, `department`, `phone`, `must_change_password`, `password_changed_at`, `created_at`, `updated_at` | PK; `email` UNIQUE; `must_change_password` NOT NULL DEFAULT false | `password` là băm BCrypt; `role` ∈ {EMPLOYEE, MANAGER, IT_SUPPORT, ADMIN}; `active=false` là bị khóa; `position`, `department` do quản trị viên giữ, `phone` người dùng tự sửa (V11); `must_change_password` bật khi mật khẩu do quản trị viên đặt; JWT cấp trước `password_changed_at` bị từ chối |
| `documents` | `id` uuid, `document_code`, `title`, `category`, `allowed_roles`, `authority`, `domain`, `sensitivity`, `owner_email`, `lifecycle_status`, `next_review_date` | PK; `document_code` UNIQUE; `CHECK` trên ba nhãn và vòng đời | `id` cũng là `document_id` ở Qdrant, Neo4j; nhãn ở mục 5.4.1 |
| `document_versions` | `id`, `document_id`, `version_number`, `status`, `is_current`, `page_count`, `chunk_count`, `file_hash`, `file_name`, `storage_path`, `error_message`, `review_status`, `reviewed_by`, `reviewed_at`, `review_note` | PK; FK → `documents`; index (`document_id`, `is_current`) | `status` ∈ {PROCESSING, INGESTED, FAILED}; `review_status` ∈ {PENDING_REVIEW, APPROVED, REJECTED}; `file_hash` SHA-256 |

*Bảng 2.27. Từ điển dữ liệu: người dùng, tài liệu và phiên bản (V1, V3, V7).*

| Bảng | Cột chính (kiểu) | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `document_chunks` | `id`, `document_id`, `version_id`, `chunk_id`, `chunk_index`, `vector_id`, `page_start`, `page_end`, `heading_level`, `section_path`, `content`, `highlight_json` | PK; `chunk_id` UNIQUE; FK → phiên bản, tài liệu | `section_path` ví dụ "Chương IV > Điều 16"; `highlight_json` tọa độ tô vàng |
| `ingestion_tasks` | `id` (taskId), `document_id`, `version_id`, `status`, `step`, `chunk_count`, `message`, `updated_at` | PK; FK → phiên bản, tài liệu | Tiến trình 5 bước của Bảng 2.20 |

*Bảng 2.28. Từ điển dữ liệu: đoạn tài liệu và nhiệm vụ nạp (V1, V3).*

| Bảng | Cột chính (kiểu) | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `ai_audit_logs` | `id`, `user_email`, `user_role`, `action`, `query_text`, `document_id`, `status`, `model_used`, `result_count`, `latency_ms`, `guardrail_flags`, `created_at` | PK; index `created_at` giảm dần | `action` ∈ {CHAT, SEARCH}; `status` ∈ {OK, ERROR, RATE_LIMITED}; câu hỏi đã che dữ liệu cá nhân; `model_used = cache:<mô hình>` khi trả từ bộ đệm |
| `chat_sessions` | `id`, `user_email`, `title`, `scope`, `created_at`, `updated_at` | PK; index (`user_email`, `updated_at`) | Một cuộc hội thoại, gắn một tab (V8, V10) |
| `chat_messages` | `id`, `session_id`, `question`, `answer`, `status`, `model_used`, `verified`, `latency_ms`, `guardrail_flags`, `feedback`, `feedback_note`, `created_at` | PK; FK → `chat_sessions` CASCADE; `CHECK` trạng thái và `feedback` ∈ {−1, 1} | `status` ∈ {ANSWERED, REFUSED} |
| `chat_citations` | `id`, `message_id`, `citation_index`, `chunk_id`, `document_id`, `document_version_id`, `title`, `pages`, `section_path`, `snippet`, `source_type`, `source_uri`, `authority` | PK; FK → `chat_messages` CASCADE | Đoạn được trích như lúc trả lời, mở lại được dù tài liệu đã có phiên bản mới |
| `qa_suggestions` | `id`, `message_id`, `question`, `answer`, `chunk_ids`, `document_titles`, `status`, `reviewed_by`, `reviewed_at`, `review_note`, `created_at` | PK; `message_id` UNIQUE, FK CASCADE; `CHECK status` | Câu trả lời được 👍 chờ duyệt thành câu kiểm thử (V9) |

*Bảng 2.29. Từ điển dữ liệu: nhật ký AI, hội thoại và đề xuất (V2, V8–V10).*

### 2.11.4. Cấu trúc dữ liệu trong Qdrant, Redis và Neo4j

| Trường payload | Nguồn | Dùng để |
| :--- | :--- | :--- |
| `chunk_id`, `content` | `document_chunks` | Trả về đoạn, nối lại PostgreSQL |
| `document_id`, `document_code`, `title`, `document_type` | `documents` | Lọc theo tài liệu, hiển thị nguồn; thiếu `document_code` thì không được dùng làm bằng chứng |
| `version_id`, `version_number` | `document_versions` | Xóa vector của một phiên bản |
| `allowed_roles`, `authority`, `domain`, `sensitivity` | `documents` | Lọc quyền, lọc tab, chọn nhà cung cấp LLM |
| `page_start`, `page_end`, `chunk_index`, `section_path`, `file_format` | `document_chunks`, `document_versions` | Trích dẫn trang hoặc mục |

*Bảng 2.30. Payload của một điểm trong Qdrant.*

![Cấu trúc Qdrant và Redis](assets/vp/CSDL_qdrant_redis.png)

*Hình 2.38. Cấu trúc dữ liệu NoSQL: collection Qdrant và khóa Redis.*

![Lược đồ Neo4j](assets/vp/CSDL_neo4j.png)

*Hình 2.39. Lược đồ đồ thị Neo4j: các loại nút và quan hệ chính.*

Trong Neo4j, `Document.doc_id` bằng `documents.id` và `Chunk.chunk_id` bằng `document_chunks.chunk_id`, nên kết quả truy xuất đồ thị vẫn mở được đúng trang. Thuộc tính và cách xây dựng đồ thị ở Chương 4.

### 2.11.5. Nhất quán giữa các kho

Không dùng giao dịch phân tán; nhất quán được giữ bằng bốn quy tắc:

1. **Ghi idempotent:** point id = UUIDv5(`chunk_id`), nạp lại ghi đè chứ không nhân bản.
2. **Thứ tự xóa an toàn:** xóa vector và nút đồ thị trước; ai-service xác nhận mới xóa dữ liệu quan hệ (kịch bản 2.7.8).
3. **Bản cũ rời chỉ mục khi bản mới sẵn sàng:** vector bản cũ chỉ bị xóa sau khi bản mới `INGESTED` và đã duyệt; quay về bản cũ thì ghi lại vector trước rồi mới đổi cờ.
4. **Dựng lại được:** nạp lại (CN3.6) hoặc các script ở Chương 4 dựng lại Qdrant, Neo4j từ PostgreSQL và tệp gốc.

## 2.12. Thiết kế giao diện lập trình (API)

| Nhóm | Phương thức và đường dẫn | Quyền | Chức năng |
| :--- | :--- | :--- | :--- |
| Xác thực | `POST /api/auth/login` (`/register` trả `403`, tắt mặc định) | Công khai | CN1.1 |
| Tài khoản của tôi | `GET`, `PATCH /api/me`; `PATCH /api/me/password` | Đăng nhập (cả khi còn mật khẩu tạm) | CN1.2 |
| Người dùng | `GET`, `POST /api/users`; `PATCH /api/users/{id}`, `/{id}/role`, `/status`; `POST /api/users/{id}/reset-password` | ADMIN | CN1.3–1.6 |
| Tài liệu | `GET /api/documents`, `/{id}`, `/{id}/versions`, `/{id}/chunks`, `/{id}/file` | Đăng nhập, lọc `allowed_roles` | CN2.1–2.4 |
| | `GET /api/documents/{id}/chunks/{chunkId}/preview`, `.../highlighted` | Đăng nhập (chỉ PDF) | CN4.3 |
| | `POST /api/documents/upload`, `/{id}/versions`; `/versions/{id}/retry`, `/reindex` | ADMIN, trả `202` | CN2.5–2.6, CN3.5–3.6 |
| | `PATCH /api/documents/versions/{id}/current`; `DELETE /api/documents` | ADMIN | CN2.7–2.8 |
| Quản trị tài liệu | `GET /api/documents/reviews/pending`; `POST /versions/{id}/approve`, `/reject` | MANAGER, ADMIN | CN2.10 |
| | `PATCH /api/documents/{id}/labels`; `POST /{id}/retire`, `/restore` | ADMIN | CN2.9, CN2.11 |
| AI | `POST /api/ai/chat`, `/api/ai/search`; `GET /api/ai/scopes` | Đăng nhập, 30 lần/phút | CN4.1–4.2, CN4.5 |
| | `GET /api/ai/status/{taskId}`, `/api/ai/health` | Đăng nhập | CN3.4, CN5.2 |
| | `GET /api/ai/audit`, `/api/ai/monitoring` | ADMIN | CN5.1, CN5.5 |
| Lịch sử | `GET`, `DELETE /api/chat/sessions[/{id}]`; `POST /api/chat/messages/{id}/feedback` | Chủ hội thoại | CN4.6 |
| Đề xuất | `GET /api/knowledge/suggestions`; `POST /{id}/accept`, `/reject`; `GET /export` | MANAGER, ADMIN | CN5.6 |

*Bảng 2.31. API công khai của backend.*

| Phương thức và đường dẫn | Bên gọi | Chức năng |
| :--- | :--- | :--- |
| `POST /api/v1/extract` | `AiParseClient` | Đọc tệp (PDF có OCR; DOCX, XLSX, MD, HTML, TXT), chia đoạn, tọa độ tô vàng |
| `POST /api/v1/ingest`; `DELETE /api/v1/ingest/documents/{id}?version_id=` | `AiIngestClient` | Nhúng, ghi Qdrant và Neo4j; xóa vector, nút đồ thị |
| `POST /api/v1/chat/ask`; `GET /api/v1/chat/scopes`, `/agent/rules` | `AiGatewayService`; quản trị | Hỏi đáp qua tác tử; số tài liệu theo nhãn; bảng luật |
| `POST /api/v1/search`, `GET /api/v1/search/stats` | `AiGatewayService` | Tìm kiếm, thống kê |
| `/api/v1/knowledge-graph/*`, `/api/v1/eval/*` | Quản trị | Lược đồ, nạp KB1/KB2, gộp, thống kê; đánh giá |
| `GET /health`, `/health/dependencies`, `/api/v1/metrics/latency` | Docker, vận hành | Sức khỏe, phụ thuộc, độ trễ từng bước |

*Bảng 2.32. API nội bộ của ai-service (trừ `/health`, mọi endpoint yêu cầu `X-Internal-Token`).*

Quy ước chung: JSON UTF-8, tải tệp `multipart/form-data`; xác thực `Authorization: Bearer <JWT>` (trừ `/api/auth/**`); lỗi dạng `{"message": "..."}` với mã `400` đầu vào, `401` chưa xác thực, `403` không đủ quyền, `404` không tìm thấy (kể cả tài liệu hay hội thoại không được phép xem), `409` xung đột trạng thái, `413` tệp quá lớn, `415` định dạng không hỗ trợ tính năng, `429` quá tần suất, `502` dịch vụ AI lỗi; tác vụ dài trả `202` kèm `taskId`.

## 2.13. Thiết kế giao diện

Giao diện là ứng dụng trang đơn (React): thanh điều hướng bên trái theo vai trò, thanh tiêu đề, vùng nội dung và thanh trạng thái dịch vụ AI.

![Bố cục chung](assets/ui/06_tong_quan.png)

*Hình 2.40. Bố cục chung của giao diện, minh họa bằng trang Tổng quan.*

| Màn hình | Đường dẫn | Vai trò | Chức năng |
| :--- | :--- | :--- | :--- |
| Đăng nhập; Tổng quan | `/login`; `/dashboard` | Công khai; đăng nhập | CN1.1; số liệu kho, trạng thái |
| Đổi mật khẩu lần đầu; Hồ sơ cá nhân | `/change-password`; `/profile` | Đăng nhập | CN1.2 |
| Trợ lý AI | `/chat` | Đăng nhập | CN4.1, 4.3–4.7 |
| Tìm kiếm tri thức | `/search` | Đăng nhập | CN4.2 |
| Kho tài liệu; chi tiết | `/documents`, `/documents/:id` | Đăng nhập | CN2.1–2.8, 3.5–3.6 |
| Tải tài liệu | `/documents/upload` | ADMIN | CN2.5, 3.4 |
| Duyệt tài liệu | `/documents/reviews` | MANAGER, ADMIN | CN2.10 |
| Giám sát AI; Đề xuất từ người dùng | `/ai/monitoring`; `/ai/suggestions` | ADMIN; MANAGER, ADMIN | CN5.5; CN5.6 |
| Người dùng | `/users` | ADMIN | CN1.3–1.6 |

*Bảng 2.33. Các màn hình chính và chức năng.*

Màn hình theo vai trò được chặn hai lớp: frontend ẩn mục menu và chuyển `/forbidden` (`RequireRole`), backend vẫn kiểm tra vai trò ở mỗi yêu cầu. Ảnh chạy thật ở Chương 6.

## 2.14. KẾT LUẬN

- **P1:** tám container theo microservice; backend Spring Boot là cổng duy nhất và sở hữu PostgreSQL, Redis; ai-service FastAPI sở hữu Qdrant, Neo4j và không mở ra ngoài.
- **P2:** bốn tác nhân, năm module, 28 chức năng lõi và 9 chức năng bổ sung; một biểu đồ use case tổng quan, năm biểu đồ theo module.
- **P3:** tám kịch bản chuẩn và ngoại lệ, thông điệp lỗi trùng mã nguồn.
- **P4:** tám biểu đồ tuần tự, bảy biểu đồ hoạt động, hai biểu đồ trạng thái, biểu đồ triển khai, ba biểu đồ lớp phân tích, kiến trúc năm tầng và sáu biểu đồ lớp thiết kế; ma trận truy vết nối use case với lớp, API và kho.
- **P5:** PostgreSQL là nguồn sự thật (14 bảng, khóa ngoại vật lý), Qdrant, Neo4j, Redis là dữ liệu dẫn xuất; một `chunk_id` xuyên ba kho và bốn quy tắc nhất quán.
- **P6:** API công khai và nội bộ với một quy ước lỗi thống nhất.

Hạn chế còn lại: nạp tài liệu chạy `@Async` trong một tiến trình, chưa có hàng đợi nên chưa mở rộng ngang; biểu đồ use case và ERD vẽ cho phần lõi, chín chức năng bổ sung được thiết kế bằng bảng ở Chương 5. Chương 3 chọn mô hình nhúng, Chương 4 xây dựng cơ sở tri thức đồ thị, Chương 5 nối các module bằng mã nguồn và tác tử hỏi đáp.

<!-- PAGEBREAK -->
