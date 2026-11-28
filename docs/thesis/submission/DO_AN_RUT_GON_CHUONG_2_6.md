<style>
@page { size: A4 portrait; margin: 25mm 20mm 25mm 30mm; }
@page wide { size: A4 landscape; margin: 12mm; }
.landscape { page: wide; break-before: page; break-after: page; }
.landscape table { font-size: 7.5pt; width: 100%; border-collapse: collapse; }
.landscape th, .landscape td { padding: 2px 3px; }
table { border-collapse: collapse; }
th, td { border: 1px solid #555; padding: 3px 6px; }
pre { white-space: pre-wrap; font-size: 8.5pt; }
img { max-width: 100%; }
body { font-family: "Times New Roman", serif; font-size: 13pt; }
.pb { break-after: page; }
</style>

<div align="center">

**BỘ KHOA HỌC VÀ CÔNG NGHỆ**

**HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG**

**KHOA CÔNG NGHỆ THÔNG TIN 1**

<img src="assets/vp/logo_ptit.png" alt="Logo PTIT" width="190">

## ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC

HỆ THỐNG QUẢN LÝ TRI THỨC DOANH NGHIỆP VÀ XỬ LÝ YÊU CẦU NGHIỆP VỤ ỨNG DỤNG RAG VÀ AI TẠO SINH

**Bản rút gọn Chương 2–6 (28/11/2026)**

</div>

| | |
| :--- | :--- |
| **Giảng viên hướng dẫn** | PGS.TS Trần Đình Quế |
| **Sinh viên thực hiện** | Nguyễn Quý Thọ – B22DCCN836 |
| | Nguyễn Xuân Đạt – B22DCCN200 |
| | Hoàng Lê Đức – B22DCCN224 |
| **Niên khóa** | 2022–2027 |
| **Hệ** | Đại học chính quy |

<div align="center">

*Hà Nội – 2026*

</div>

<!-- PAGEBREAK -->
<div class="pb"></div>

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

Ba vai trò người dùng khác nhau chủ yếu ở quyền đọc tài liệu: mỗi tài liệu có cột `allowed_roles` (ví dụ `EMPLOYEE,MANAGER` hoặc `*`), người dùng chỉ thấy tài liệu có vai trò của mình (`DocumentService.canRead`). Quy tắc này áp dụng cả ở danh sách tài liệu lẫn ngay trong truy vấn Qdrant và Neo4j khi hỏi đáp.

### 2.2.2. Yêu cầu chức năng

Yêu cầu chức năng gom thành năm module (chi tiết ở Bảng 2.5 và 2.6):

1. M1. Xác thực và người dùng: đăng nhập, đăng ký, quản lý tài khoản và vai trò.
2. M2. Quản lý tài liệu: xem, lọc, tải lên, tạo phiên bản, đặt hiện hành, xóa, xem tệp gốc và đoạn trích; gắn nhãn, duyệt, ngừng hiệu lực.
3. M3. Nạp và xử lý tài liệu: đưa tệp qua 5 bước để thành tri thức truy xuất được; theo dõi, thử lại, nạp lại.
4. M4. Hỏi đáp và tìm kiếm: hỏi đáp có trích dẫn theo tab, tìm kiếm ngữ nghĩa, xem bằng chứng trên PDF, xem vết xử lý của tác tử, lịch sử và đánh giá câu trả lời.
5. M5. Giám sát và tri thức: trạng thái dịch vụ AI, nhật ký và giám sát AI, quản trị cơ sở tri thức đồ thị, đánh giá truy xuất, duyệt đề xuất câu hỏi kiểm thử.

### 2.2.3. Yêu cầu phi chức năng

| Nhóm | Yêu cầu | Cách đáp ứng |
| :--- | :--- | :--- |
| Bảo mật | Chỉ người đã xác thực được gọi API; mật khẩu không lưu dạng rõ | JWT ký HMAC, hạn 1 giờ; BCrypt; API quản trị yêu cầu vai trò (`SecurityConfig`) |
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

1. Nghiệp vụ (Java) tách khỏi AI (Python). Xác thực, phân quyền, quản lý tài liệu cần giao dịch và kiểu dữ liệu chặt, hợp với Spring Boot; OCR, nhúng, đồ thị, tác tử cần thư viện học máy của Python. Hai phần có nhịp phát triển và tài nguyên (CPU, RAM cho mô hình) khác nhau.
2. Mỗi kho dữ liệu có đúng một dịch vụ sở hữu. PostgreSQL, Redis và kho tệp thuộc backend; Qdrant và Neo4j thuộc ai-service. Muốn dữ liệu của dịch vụ khác thì gọi API.
3. Backend là cổng duy nhất của người dùng (API Gateway). Backend xác thực, giới hạn tần suất, gắn quyền, ghi nhật ký rồi mới chuyển yêu cầu sang ai-service.
4. PostgreSQL là nguồn sự thật. Qdrant và Neo4j là chỉ mục dẫn xuất, dựng lại được từ `document_chunks` và tệp gốc.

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
| M1 | CN1.1–CN1.2 | Đăng nhập; đăng ký | backend | Người dùng; Khách |
| | CN1.3–CN1.6 | Xem danh sách, tạo tài khoản, đổi vai trò, khóa/mở khóa | backend | Quản trị viên |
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
| Đăng nhập | Kiểm tra email, mật khẩu BCrypt, tài khoản còn hoạt động; cấp JWT có vai trò |
| Đăng ký | Khách tự đăng ký, luôn nhận vai trò `EMPLOYEE` |
| Quản lý tài khoản | Quản trị viên xem danh sách (20 dòng/trang), tạo tài khoản, đổi vai trò, khóa/mở khóa; mọi API ghi yêu cầu `ADMIN` |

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
| Trước / sau | Có tài khoản, chưa đăng nhập / Trình duyệt giữ JWT hạn 1 giờ, mở trang mặc định theo vai trò |
| Luồng chuẩn | 1. Nhập email, mật khẩu. 2. `POST /api/auth/login`. 3. `AuthService` tìm người dùng theo email. 4. So khớp BCrypt. 5. Kiểm tra tài khoản còn hoạt động. 6. `JwtService` sinh JWT. 7. Trả `token`, `role`, `fullName`. 8. Lưu phiên, chuyển trang. |
| Ngoại lệ | 3a/4a. Sai email hoặc mật khẩu: `401` "Email hoặc mật khẩu không đúng." (một thông báo chung để không lộ email nào tồn tại). 5a. Tài khoản bị khóa: `403` "Tài khoản đã bị khóa." 8a. JWT hết hạn ở lần gọi sau: `401`, về trang đăng nhập. |

*Bảng 2.12. Kịch bản Đăng nhập.*

### 2.7.2. Kịch bản Quản lý người dùng

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên |
| Trước / sau | Đăng nhập `ADMIN` / Tài khoản được tạo hoặc cập nhật; đổi vai trò và khóa có hiệu lực từ yêu cầu kế tiếp của người đó |
| Luồng chuẩn | 1. Mở trang Người dùng, tải danh sách phân trang. 2. Thêm người dùng: họ tên, email, mật khẩu, vai trò. 3. Kiểm tra email chưa có, băm mật khẩu, lưu `active = true`. 4. Đổi vai trò: `PATCH /api/users/{id}/role`. 5. Khóa: `PATCH /api/users/{id}/status`. |
| Ngoại lệ | 3a. Email đã có: `409` "Email đã tồn tại." 3b/4a. Vai trò ngoài bốn vai trò: `400` "Vai trò không hợp lệ." *. Người gọi không phải `ADMIN`: `403`. |

*Bảng 2.13. Kịch bản Quản lý người dùng.*

### 2.7.3. Kịch bản Tải lên tài liệu mới

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên; Quản lý (duyệt); Dịch vụ AI |
| Trước / sau | Đăng nhập `ADMIN`, có tệp / Có tài liệu, phiên bản 1 và nhiệm vụ nạp; nạp xong thì phiên bản `INGESTED` ở trạng thái chờ duyệt, chỉ vào trợ lý sau khi một người khác người tải lên duyệt |
| Luồng chuẩn | 1. Nhập mã, tiêu đề, danh mục, vai trò được đọc (trống là `*`), nhãn, chọn tệp. 2. `POST /api/documents/upload` (multipart). 3. Kiểm tra mã chưa tồn tại. 4. Kiểm tra tệp: có tệp, đuôi được hỗ trợ, byte đầu khớp đuôi (`%PDF-`, ZIP cho DOCX/XLSX, không có byte NUL cho văn bản), không quá 25 MB; lưu tên UUID kèm đuôi gốc, tính SHA-256. 5. Lưu `documents`, `document_versions` (số 1, `PROCESSING`, chờ duyệt), `ingestion_tasks`. 6. Gọi `IngestionService.process` bất đồng bộ, trả ngay `202` kèm `taskId`. 7. Giao diện hiển thị bước 1–5. 8. Người duyệt bấm Duyệt: phiên bản được nạp vào Qdrant và Neo4j. |
| Ngoại lệ | 3a. `409` "Mã tài liệu đã tồn tại." 4a. `400` "Vui lòng chọn tệp tài liệu." 4b. `400` "Chỉ hỗ trợ tệp PDF, Word (.docx), Excel (.xlsx), Markdown, HTML hoặc văn bản (.txt)." 4c. `400` "Nội dung tệp không khớp với định dạng .pdf." 4d. `413` "Tệp vượt quá 25 MB." 5a. Lỗi khi lưu: xóa tệp vừa ghi. 7a. Lỗi pipeline: `FAILED` kèm lý do. 8a. Người tải lên tự duyệt: `403`. |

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
| Ngoại lệ | 1a. `400` "Vui lòng chọn tài liệu cần xóa." 2a. `409` "Không thể xóa ... khi đang nạp." 3a. ai-service lỗi: `502`, không xóa gì trong PostgreSQL để không để lại vector mồ côi. |

*Bảng 2.19. Kịch bản Xóa tài liệu.*

## 2.8. Biểu đồ tuần tự

Các biểu đồ dùng ký hiệu Boundary – Control – Entity: trang giao diện là «boundary», controller và service là «control», repository là «entity», hệ thống ngoài là lifeline thường; thông điệp trả về nét đứt, nhánh lỗi trong khối `alt`.

### 2.8.1. Đăng nhập

![Tuần tự đăng nhập](assets/vp/H2_9_tuan_tu_dang_nhap.png)

*Hình 2.10. Biểu đồ tuần tự chức năng Đăng nhập.*

Kiểm tra mật khẩu và trạng thái hoạt động nằm cùng `AuthService.login`; chỉ nhánh hợp lệ mới gọi `generateToken`, nên tài khoản bị khóa không thể nhận token.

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

Còn phiên bản `PROCESSING` thì trả `409`, vì hai pipeline song song sẽ tranh cờ hiện hành. Khi đặt lại một bản cũ, backend ghi lại chunk của bản đó vào Qdrant (thông điệp 17–19) trước khi đổi `is_current` và xóa vector các bản khác (20–22); ai-service lỗi thì trả `502` và giữ nguyên bản hiện hành, nên hỏi đáp không bao giờ trỏ vào phiên bản không có vector.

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

Thiết kế đi theo năm bước: (1) từ use case rút ra lớp phân tích Boundary – Control – Entity; (2) xếp trách nhiệm vào kiến trúc phân tầng; (3) chi tiết từng tầng thành biểu đồ lớp có thuộc tính, phương thức, stereotype; (4) lập ma trận truy vết từ use case tới API và kho; (5) ghi quyết định thiết kế cùng phương án bị loại.

### 2.10.1. Lớp phân tích (Boundary – Control – Entity)

Tác nhân chỉ nói chuyện với Boundary, Boundary không chạm Entity, mọi truy cập dữ liệu đi qua Control (quy tắc robustness). Ba use case nhiều quyết định nhất được phân tích:

![Lớp phân tích của use case Hỏi đáp có trích dẫn](assets/vp/PT_1_bce_hoi_dap.png)

*Hình 2.27. Lớp phân tích BCE của use case Hỏi đáp có trích dẫn.*

Kiểm soát quyền và tần suất đọc Người dùng và vai trò, ghi Nhật ký kiểm toán. Điều phối hỏi đáp chọn chiến lược theo Luật tác tử rồi giao cho ba lớp con: Truy xuất bằng chứng (đọc Đoạn tài liệu, Thực thể và quan hệ), Tra giá trị thuộc tính (đọc Dữ kiện đã giải quyết mâu thuẫn), Kiểm định và sinh câu trả lời (lớp duy nhất qua Boundary Giao tiếp mô hình ngôn ngữ). Tách điều phối khỏi truy xuất là gốc của tác tử dựa trên luật ở Chương 5.

![Lớp phân tích của use case Nạp tài liệu](assets/vp/PT_2_bce_nap_tai_lieu.png)

*Hình 2.28. Lớp phân tích BCE của use case Tải lên và nạp tài liệu.*

Kiểm tra và lưu tệp chạy khi người dùng chờ và tạo Tài liệu, Phiên bản; Điều phối nạp bất đồng bộ chạy sau khi trả mã nhiệm vụ và gọi Trích xuất và chia đoạn, Lập chỉ mục vector, Đồng bộ đồ thị tri thức. Ranh giới giữa hai lớp là ranh giới giữa lời gọi đồng bộ và `@Async` ở Hình 2.32.

![Lớp phân tích của use case Quản trị cơ sở tri thức](assets/vp/PT_3_bce_quan_tri_kb.png)

*Hình 2.29. Lớp phân tích BCE của use case Quản trị cơ sở tri thức.*

Xây dựng KB từ nguồn đọc trang web qua Boundary Giao tiếp trang web; Suy diễn và bảo trì KB điều phối hợp nhất thực thể, phát hiện trùng lặp và phiên bản, giải quyết mâu thuẫn. Cả ba đọc cùng Entity Bản thể và luật: ngay từ phân tích, luật đã là dữ liệu chứ không phải mã, và thiết kế giữ nguyên điều đó (node `Rule` trong Neo4j, Chương 4).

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

Bảng 2.21 xếp lớp theo tầng; Bảng 2.22 và 2.23 xếp cùng các lớp đó theo gói mã nguồn, tức là nơi tìm thấy chúng trong kho mã. Mỗi gói Java là một thư mục dưới `backend/src/main/java/com/tho/enterpriseai/`, mỗi gói Python một thư mục dưới `ai-service/app/`; tầng Controller/router chỉ gọi tầng Service của cùng gói hoặc gói `ai`.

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

`AiGatewayService` giao bốn trách nhiệm cho bốn lớp: giới hạn tần suất (`AiRateLimiter`, `INCR` Redis cửa sổ 1 phút), người dùng hiện tại (`CurrentUser`), chuyển tiếp (`AiGatewayClient`), kiểm toán (`AiAuditLogRepository`). Đây là thiết kế của lớp phân tích Kiểm soát quyền và tần suất (Hình 2.27).

![Lớp backend: xác thực và người dùng](assets/vp/TK2_5_lop_backend_xac_thuc.png)

*Hình 2.34. Biểu đồ lớp module xác thực và người dùng.*

`JwtAuthenticationFilter` đứng cùng tầng Controller vì chặn mọi yêu cầu trước Controller; nó dùng `JwtService` kiểm tra token và `UserRepository` xác nhận tài khoản còn hoạt động.

![Lớp ai-service: hỏi đáp](assets/vp/TK2_6_lop_ai_hoi_dap.png)

*Hình 2.35. Biểu đồ lớp luồng hỏi đáp của ai-service: tác tử, RAG và truy cập kho.*

`RuleBasedAgent.ask` nhận `Observation` từ `perception.perceive` rồi gọi `rules.match` (chạy `SELECT_AGENT_RULE` trên các node `AgentRule`). Theo luật được chọn, tác tử gọi `RetrieveTool` → `RAGService` hoặc `KBAttributeTool` → `Neo4jStore.attribute_values`. `RAGService.retrieve_hits` gọi song song `VectorRetriever.search` (Qdrant) và `graph_search` (Neo4j), trộn bằng `_fuse_hits` (RRF), lọc bằng `answer_policy.select_evidence`, cuối cùng `llm_client.chat_completion`. Đường đi của một câu hỏi thật qua các lớp này, kèm tham số Cypher và hàng Neo4j trả về, có trong `data/eval/results/trace/trace_question.md`.

![Lớp ai-service: cơ sở tri thức](assets/vp/TK2_7_lop_ai_tri_thuc.png)

*Hình 2.36. Biểu đồ lớp phần cơ sở tri thức của ai-service và các tệp Cypher.*

Nguyên tắc Python đo, Cypher quyết định: `extract` và `consistency` chỉ đọc văn bản và đo; hợp nhất, trùng lặp, chuỗi phiên bản, giải quyết mâu thuẫn và chọn luật tác tử là các truy vấn trong `09_inference.cypher`, đọc bản thể ở `00_ontology.cypher` và luật ở `08_rules.cypher`. `Neo4jStore` không chứa câu Cypher nào; nó chạy các khối có tên do `cypher_loader` đọc từ tệp.

### 2.10.4. Ma trận truy vết

| Use case | Lớp phân tích (B / C / E) | Lớp thiết kế | API | PostgreSQL / Qdrant / Neo4j |
| :--- | :--- | :--- | :--- | :--- |
| Đăng nhập (M1) | Màn hình đăng nhập / Xác thực / Người dùng | `AuthController.login`, `AuthService.login`, `JwtService.generateToken`, `UserRepository.findByEmail` | `POST /api/auth/login` | `users` |
| Quản lý người dùng (M1) | Màn hình người dùng / Quản lý tài khoản / Người dùng | `UserController`, `UserService.createUser`, `updateRole`, `setActive` | `/api/users`, `/{id}/role`, `/{id}/status` | `users` |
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

PostgreSQL là nguồn sự thật, ba kho NoSQL là dữ liệu dẫn xuất hoặc tạm thời: mất Qdrant hoặc Neo4j thì dựng lại từ PostgreSQL và tệp gốc; mất Redis chỉ làm bộ đếm và bộ đệm trống (backend cho qua khi Redis lỗi). Một `chunk_id` sinh ở backend đi xuyên qua ba kho (point id Qdrant = UUIDv5(`chunk_id`), `Chunk.chunk_id` trong Neo4j), nên một đoạn tìm thấy ở đâu cũng mở được đúng phiên bản và đúng trang để tô vàng.

### 2.11.2. Sơ đồ thực thể – quan hệ

![ERD PostgreSQL](assets/vp/H2_14_erd_postgresql.png)

*Hình 2.37. Sơ đồ thực thể – quan hệ của cơ sở dữ liệu PostgreSQL (nhóm bảng tài liệu và nhật ký).*

Lược đồ do Flyway quản lý (V1–V10), Hibernate chạy chế độ `validate`. Năm quan hệ một – nhiều của nhóm tài liệu (`documents` → `document_versions`, `document_chunks`, `ingestion_tasks`; `document_versions` → `document_chunks`, `ingestion_tasks`) có khóa ngoại vật lý `ON DELETE CASCADE` từ V3. `ai_audit_logs` cố ý không trỏ tới `users` hay `documents`: mỗi dòng là ảnh chụp lúc hỏi, xóa tài liệu hay người dùng không làm mất nhật ký.

### 2.11.3. Từ điển dữ liệu

| Bảng | Cột chính (kiểu) | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `users` | `id` uuid, `email`, `full_name`, `password`, `role`, `active`, `manager_id`, `created_at` | PK; `email` UNIQUE | `password` là băm BCrypt; `role` ∈ {EMPLOYEE, MANAGER, IT_SUPPORT, ADMIN}; `active=false` là bị khóa |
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

1. Ghi idempotent: point id = UUIDv5(`chunk_id`), nạp lại ghi đè chứ không nhân bản.
2. Thứ tự xóa an toàn: xóa vector và nút đồ thị trước; ai-service xác nhận mới xóa dữ liệu quan hệ (kịch bản 2.7.8).
3. Bản cũ rời chỉ mục khi bản mới sẵn sàng: vector bản cũ chỉ bị xóa sau khi bản mới `INGESTED` và đã duyệt; quay về bản cũ thì ghi lại vector trước rồi mới đổi cờ.
4. Dựng lại được: nạp lại (CN3.6) hoặc các script ở Chương 4 dựng lại Qdrant, Neo4j từ PostgreSQL và tệp gốc.

## 2.12. Thiết kế giao diện lập trình (API)

| Nhóm | Phương thức và đường dẫn | Quyền | Chức năng |
| :--- | :--- | :--- | :--- |
| Xác thực | `POST /api/auth/register`, `/api/auth/login` | Công khai | CN1.1–1.2 |
| Người dùng | `GET`, `POST /api/users`; `PATCH /api/users/{id}/role`, `/status` | ADMIN | CN1.3–1.6 |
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

- P1: tám container theo microservice; backend Spring Boot là cổng duy nhất và sở hữu PostgreSQL, Redis; ai-service FastAPI sở hữu Qdrant, Neo4j và không mở ra ngoài.
- P2: bốn tác nhân, năm module, 28 chức năng lõi và 9 chức năng bổ sung; một biểu đồ use case tổng quan, năm biểu đồ theo module.
- P3: tám kịch bản chuẩn và ngoại lệ, thông điệp lỗi trùng mã nguồn.
- P4: tám biểu đồ tuần tự, bảy biểu đồ hoạt động, hai biểu đồ trạng thái, biểu đồ triển khai, ba biểu đồ lớp phân tích, kiến trúc năm tầng và sáu biểu đồ lớp thiết kế; ma trận truy vết nối use case với lớp, API và kho.
- P5: PostgreSQL là nguồn sự thật (14 bảng, khóa ngoại vật lý), Qdrant, Neo4j, Redis là dữ liệu dẫn xuất; một `chunk_id` xuyên ba kho và bốn quy tắc nhất quán.
- P6: API công khai và nội bộ với một quy ước lỗi thống nhất.

Hạn chế còn lại: nạp tài liệu chạy `@Async` trong một tiến trình, chưa có hàng đợi nên chưa mở rộng ngang; biểu đồ use case và ERD vẽ cho phần lõi, chín chức năng bổ sung được thiết kế bằng bảng ở Chương 5. Chương 3 chọn mô hình nhúng, Chương 4 xây dựng cơ sở tri thức đồ thị, Chương 5 nối các module bằng mã nguồn và tác tử hỏi đáp.

<!-- PAGEBREAK -->
# CHƯƠNG 3. HỌC SÂU CHO BIỂU DIỄN NGỮ NGHĨA VĂN BẢN TIẾNG VIỆT TRONG EAKWP

## 3.1. Vấn đề đặt ra và phạm vi giải quyết

EAKWP chỉ trả lời đúng khi tìm đúng đoạn chứa câu trả lời. Việc tìm này do hai mô hình học sâu đảm nhận: mô hình nhúng (bi-encoder, gọi là mô hình A) chọn ứng viên, mô hình chấm lại (cross-encoder, mô hình B) sắp xếp lại ứng viên. Chương giải quyết bốn vấn đề:

| Mã | Vấn đề | Cách giải quyết |
| :--- | :--- | :--- |
| V1 | Chọn mô hình nhúng nào cho tiếng Việt khi chỉ có CPU | So sánh bốn mô hình trên cùng 321 đoạn và 18 câu hỏi có nhãn (mục 3.5) |
| V2 | Một bi-encoder chưa đủ chính xác: đoạn nhiễu có cosine cao hơn đoạn đúng | Ghép thêm cross-encoder thành mô hình AB, đo trên cả bốn mô hình A (mục 3.5.2) |
| V3 | Văn bản quét mất dấu: nên bỏ dấu hay giữ dấu khi nhúng | Đo hai cách tiền xử lý (mục 3.5.3) |
| V4 | Tự huấn luyện hay dùng mô hình có sẵn | Không có đủ cặp câu hỏi – đoạn để tinh chỉnh; dùng trọng số có sẵn, chọn bằng thực nghiệm (mục 3.7) |

*Bảng 3.1. Bốn vấn đề của chương.*

## 3.2. Cơ sở lý thuyết

### 3.2.1. Từ vector thưa đến biểu diễn học được

TF-IDF hay túi từ biểu diễn văn bản bằng vector thưa, mỗi chiều là một từ: "nghỉ phép" và "số ngày nghỉ hằng năm" gần như trực giao dù cùng nghĩa. Học sâu ánh xạ văn bản vào vector đặc $f_\theta(x) \in \mathbb{R}^m$ sao cho câu cùng nghĩa nằm gần nhau. Một tầng mạng là $h^{(l)} = \sigma(W^{(l)} h^{(l-1)} + b^{(l)})$; tham số $\theta$ được học bằng cực tiểu hàm mất mát qua lan truyền ngược và bộ tối ưu Adam.

### 3.2.2. Transformer encoder

Transformer thay RNN bằng self-attention: mỗi token nhìn trực tiếp mọi token khác, tính song song.

> Công thức 3.1. $Q = XW_Q,\; K = XW_K,\; V = XW_V$, $\;\text{Attention}(Q,K,V) = \text{softmax}\!\left(\frac{QK^T}{\sqrt{d_k}}\right)V$

Multi-head attention chạy $h$ phép chú ý song song rồi nối lại; mỗi khối có thêm mạng truyền thẳng (FFN), kết nối tắt và LayerNorm:

> Công thức 3.2. $h' = \text{LN}(h + \text{MultiHead}(h))$, $\;h'' = \text{LN}(h' + \text{FFN}(h'))$

Độ phức tạp $O(n^2 d)$ theo số token $n$; vì vậy tài liệu được chia đoạn khoảng 1.200 ký tự (~300 token), trong giới hạn 512 token của các mô hình dùng ở đây. EAKWP dùng kiến trúc encoder-only cho nhúng và chấm lại, decoder-only (LLM qua API) cho viết câu trả lời.

### 3.2.3. Bi-encoder và học tương phản

Bi-encoder mã hóa độc lập câu hỏi và đoạn bằng cùng một encoder, $e_q = f_\theta(q)$, $e_d = f_\theta(d)$, rồi so sánh bằng cosine trên vector đã chuẩn hóa L2. Mọi đoạn được mã hóa trước và lưu trong Qdrant, nên chi phí trả lời một câu hỏi không phụ thuộc số tài liệu.

![Kiến trúc bi-encoder](assets/vp/H3_1_bi_encoder.png)

*Hình 3.1. Bi-encoder dùng chung encoder cho câu hỏi và đoạn văn, so sánh bằng cosine.*

Mô hình được huấn luyện bằng hàm mất mát tương phản InfoNCE: trong một lô $N$ cặp, đoạn đúng $d_i^+$ là lớp mục tiêu, các đoạn khác là mẫu âm:

> Công thức 3.3. $\mathcal{L} = -\frac{1}{N}\sum_{i=1}^{N}\log\frac{\exp(\cos(e_{q_i}, e_{d_i^+})/\tau)}{\sum_{j=1}^{N}\exp(\cos(e_{q_i}, e_{d_j})/\tau)}$

### 3.2.4. Cross-encoder

Cross-encoder nhận đồng thời câu hỏi và đoạn `[CLS] q [SEP] d`, cho ra một điểm liên quan $s(q,d) = W \cdot f_\theta([q; d]) + b$. Vì thấy tương tác từng từ nên chính xác hơn bi-encoder, nhưng phải chạy cho từng cặp và không tính trước được. Kiến trúc hai tầng chuẩn: bi-encoder lấy nhiều ứng viên (nhanh), cross-encoder chấm lại vài chục ứng viên đầu (chậm, chính xác).

## 3.3. Kiến trúc mô hình và các tầng xử lý trong EAKWP

![So sánh MRR và Recall@3 của ba mô hình trong thăm dò ban đầu](assets/dl_benchmark.png)

*Hình 3.2. Kết quả thăm dò ban đầu của ba mô hình nhúng trên 152 đoạn Điều lệ (5 câu hỏi), dùng để thu hẹp ứng viên trước thực nghiệm chính.*

Mô hình được chọn (mục 3.5) gồm các tầng sau; cấu hình lấy từ `config.json` của mô hình, phiên bản được ghim theo mã commit trong `PINNED_MODEL_REVISIONS` (`app/config.py`) để kết quả lặp lại được:

| Tầng | Mô hình nhúng `intfloat/multilingual-e5-small` | Mô hình chấm lại `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` |
| :--- | :--- | :--- |
| Đầu vào | `query: <câu hỏi>` hoặc `passage: <đoạn>`, tối đa 512 token | `[CLS] câu hỏi [SEP] đoạn (≤ 800 ký tự)` |
| Tách từ | SentencePiece của XLM-R, 250k từ vựng | SentencePiece đa ngữ |
| Nhúng token | 384 chiều + vị trí | 384 chiều + vị trí |
| Encoder | 12 khối Transformer, 12 đầu chú ý, FFN 1.536 | 12 khối, 12 đầu, FFN 1.536 |
| Gộp | Trung bình các token (mean pooling), chuẩn hóa L2 | Vector `[CLS]` |
| Đầu ra | Vector 384 chiều, so bằng cosine | Một số thực (logit liên quan) |
| Tham số | ~118 triệu | ~118 triệu |

*Bảng 3.2. Kiến trúc tầng của hai mô hình dùng trong EAKWP.*

Trong hệ thống, hai mô hình là hai lớp ở tầng truy cập dữ liệu của ai-service (Hình 2.30): `EmbeddingService` và `RerankerService`. `EmbeddingService` gắn tiền tố và giữ nguyên dấu trước khi nhúng (lý do ở mục 3.5.3):

```python
def _prepare(self, text: str, prefix: str) -> str:
    # Giữ dấu: bỏ dấu làm E5 mất phần lớn tín hiệu tiếng Việt.
    prepared = fold_text(text) if settings.EMBEDDING_FOLD_TEXT else " ".join(text.split())
    return f"{prefix}{prepared}" if prefix else prepared

def embed_query(self, query: str) -> List[float]:
    if not query or not query.strip():
        return [0.0] * self.vector_dim
    vector = self.model.encode(self._prepare(query, self.query_prefix), convert_to_numpy=True)
    return vector.tolist()
```

`RerankerService` chấm lại tối đa `RERANK_CANDIDATES = 10` đoạn, cắt mỗi đoạn còn `RERANK_PASSAGE_CHARS = 800` ký tự và nhớ điểm của các cặp đã chấm (bộ đệm LRU 4.096 cặp):

```python
def rerank(self, query: str, hits: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not self.enabled or not hits:
        return hits
    pairs = [(query, hit["content"][: settings.RERANK_PASSAGE_CHARS]) for hit in hits]
    for hit, score in zip(hits, self._predict(pairs)):
        hit["rerank_score"] = round(score, 4)
    return sorted(hits, key=lambda hit: hit["rerank_score"], reverse=True)
```

Điểm cross-encoder còn là cổng bằng chứng: đoạn có điểm dưới `RERANK_GATE = -1.5` không được dùng để trả lời (Chương 4, mục 4.4).

## 3.4. Thiết kế thực nghiệm

| Thành phần | Mô tả |
| :--- | :--- |
| Dữ liệu | 321 đoạn của 7 tài liệu thật đã tải lên (Điều lệ, Quy chế hoạt động HĐQT, Thỏa ước lao động tập thể, Chính sách an ninh thông tin, ...), qua cùng pipeline chia đoạn của Chương 4; có trang quét bằng OCR |
| Câu hỏi | 18 câu, mỗi câu được gán tay một hoặc nhiều đoạn chứa đáp án |
| Mô hình A | MiniLM-L12 đa ngữ (384 chiều), BKAI Vietnamese bi-encoder (768), Multilingual-E5-Small (384), Multilingual-E5-Base (768) |
| Mô hình B | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, chấm lại 20 đoạn đầu của A |
| Chỉ số | MRR, Recall@1, @3, @10, thời gian mỗi câu |
| Môi trường | Docker, CPU, cùng thư viện; chỉ đổi mô hình |
| Chạy lại | `scripts/21_benchmark_models_ab.py` → `data/eval/results/models_ab.json`; `scripts/17_benchmark_folding.py` → `embedding_folding.json` |

*Bảng 3.3. Thiết kế thực nghiệm chọn mô hình.*

> Công thức 3.4. $\text{Recall}@k = \frac{1}{|Q|}\sum_i \mathbb{1}[\text{rank}_i \le k]$, $\quad \text{MRR} = \frac{1}{|Q|}\sum_i \frac{1}{\text{rank}_i}$

MRR được ưu tiên vì LLM chỉ nhận vài đoạn đầu: đáp án ở hạng 1 được 1 điểm, hạng 2 được 0,5. Vòng đo dùng cùng một hàm cosine và cùng cách xác định hạng cho mọi mô hình:

```python
doc_vectors = model.encode([cfg["prefix_passage"] + c["content"] for c in chunks],
                           batch_size=32, convert_to_numpy=True)
for tc in TEST_CASES:
    query_vector = model.encode(cfg["prefix_query"] + tc["query"], convert_to_numpy=True)
    scores = compute_cosine_similarity(query_vector, doc_vectors)
    top = np.argsort(scores)[::-1]
    rank = next((r for r, i in enumerate(top, 1) if chunk_ids[i] in tc["ground_truth_chunks"]), None)
    mrr_scores.append(1.0 / rank if rank else 0.0)
```

## 3.5. Kết quả và phân tích

### 3.5.1. So sánh bốn mô hình nhúng (mô hình A)

| Mô hình A | Chiều | Tham số | MRR | Recall@1 | Recall@3 | Recall@10 | ms/câu | Nhúng 321 đoạn (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MiniLM-L12 (đa ngữ) | 384 | 118 M | 0,556 | 0,389 | 0,722 | 0,778 | 67 | 15,9 |
| BKAI Vietnamese bi-encoder | 768 | 135 M | 0,631 | 0,500 | 0,778 | 0,833 | 138 | 86,8 |
| Multilingual-E5-Small | 384 | 118 M | 0,806 | 0,722 | 0,889 | 1,000 | 59 | 38,0 |
| Multilingual-E5-Base | 768 | 278 M | 0,787 | 0,722 | 0,833 | 0,944 | 152 | 118,9 |

*Bảng 3.4. Bốn mô hình nhúng trên 321 đoạn, 18 câu hỏi.*

E5-Small dẫn đầu mọi chỉ số chất lượng và nhanh nhất khi truy vấn: Recall@10 = 1 nghĩa là đáp án luôn nằm trong 10 ứng viên đưa sang bước chấm lại. Mô hình chuyên tiếng Việt BKAI thua E5 ở cả MRR lẫn tốc độ; E5-Base gấp đôi tham số và số chiều nhưng không tốt hơn E5-Small. Với hệ thống chạy CPU, 384 chiều còn giảm một nửa dung lượng Qdrant so với 768.

### 3.5.2. Cải tiến A thành AB bằng cross-encoder

| Mô hình A | MRR (A → AB) | Recall@1 (A → AB) | Recall@3 (A → AB) | ms/câu (A → AB) |
| :--- | :---: | :---: | :---: | :---: |
| MiniLM-L12 | 0,556 → 0,713 | 0,389 → 0,611 | 0,722 → 0,778 | 67 → 1.995 |
| BKAI | 0,631 → 0,732 | 0,500 → 0,611 | 0,778 → 0,778 | 138 → 2.163 |
| E5-Small | 0,806 → 0,829 | 0,722 → 0,722 | 0,889 → 0,944 | 59 → 1.926 |
| E5-Base | 0,787 → 0,770 | 0,722 → 0,667 | 0,833 → 0,778 | 152 → 2.156 |

*Bảng 3.5. Mô hình A so với mô hình AB (thêm cross-encoder chấm lại 20 đoạn).*

B cải thiện mạnh các mô hình A yếu (MiniLM +0,157 MRR, BKAI +0,100) vì sửa được đoạn nhiễu bị xếp nhầm lên đầu. Với E5-Small, B thêm ít hơn nhưng vẫn đưa Recall@3 lên 0,944; AB với E5-Small là cấu hình tốt nhất và là cấu hình hệ thống dùng. Cái giá là khoảng 2 giây mỗi câu khi chấm 20 đoạn trên CPU; hệ thống chỉ chấm 10 đoạn, cắt 800 ký tự và nhớ điểm đã chấm. Với 18 câu, chênh lệch dưới ~0,03 MRR (một câu đổi hạng) chưa đủ để kết luận.

### 3.5.3. Bỏ dấu hay giữ dấu khi nhúng

| Tiền xử lý (E5-Small, 321 đoạn, 18 câu) | MRR | Recall@1 | Recall@3 | Recall@10 |
| :--- | ---: | ---: | ---: | ---: |
| Bỏ dấu trước khi nhúng (cách cũ) | 0,169 | 0,056 | 0,222 | 0,389 |
| Giữ dấu (hiện tại) | 0,806 | 0,722 | 0,889 | 1,000 |

*Bảng 3.6. Ảnh hưởng của việc bỏ dấu tiếng Việt.*

Giả thuyết ban đầu "OCR hay mất dấu nên bỏ dấu cho đồng đều" sai: bỏ dấu biến "Hội đồng" và "hội đông", "cổ phần" và "có phần" thành một chuỗi, còn E5 được huấn luyện trên văn bản có dấu nên mất gần hết tín hiệu. Hệ thống giữ dấu khi nhúng; nhiễu OCR được xử lý ở chỗ khác: tìm toàn văn có gấp dấu (Chương 4) và sửa lỗi dấu sau OCR (Chương 5, mục 5.4.2).

## 3.6. Tích hợp vào hệ thống

- Qdrant: vector 384 chiều trong collection `enterprise_documents`, cosine, chỉ mục HNSW; payload mang quyền đọc và nhãn để lọc ngay trong truy vấn (Bảng 2.30).
- Neo4j: cùng vector được ghi vào thuộc tính `Chunk.embedding` với chỉ mục vector `chunk_embedding` (384 chiều, cosine), nên tài liệu KB1, KB2 chỉ có trong đồ thị cũng tìm được theo nghĩa (Chương 4).
- Vận hành: mô hình chọn bằng biến `EMBEDDING_MODEL`, tải một lần vào volume `huggingface_cache`, khởi động nóng bằng một câu ngắn; phiên bản mô hình ghim theo commit.

## 3.7. Hạn chế và hướng phát triển

- Bộ 18 câu còn nhỏ; bộ đánh giá toàn hệ thống ở Chương 6 có 100 câu và 28 câu theo tab.
- Mô hình dùng nguyên trọng số có sẵn (zero-shot). Hướng tinh chỉnh: lấy các câu được người dùng 👍 và người duyệt chấp nhận (Chương 5, mục 5.4.4) làm cặp dương, đoạn bị chấm nhầm làm mẫu âm khó, huấn luyện InfoNCE với LR 2e-5, 3–5 epoch.
- E5-Small không bắc được cầu một số cặp đồng nghĩa chuyên ngành: hỏi "mật khẩu", tài liệu viết "bí mật chứng thực". Thử ghép đường dẫn mục vào đoạn trước khi nhúng không cải thiện (ADR 0010); hướng tiếp theo là mô hình nhúng lớn hơn hoặc mở rộng truy vấn bằng bí danh của bản thể (Chương 4).
- Lượng tử hóa và ONNX để giảm độ trễ cross-encoder trên CPU.

## 3.8. KẾT LUẬN

- V1: so sánh bốn mô hình nhúng trên 321 đoạn thật và 18 câu hỏi có nhãn; Multilingual-E5-Small tốt nhất (MRR 0,806, Recall@10 = 1, 59 ms/câu, 384 chiều).
- V2: ghép cross-encoder thành AB; với E5-Small, MRR 0,806 → 0,829, Recall@3 0,889 → 0,944.
- V3: giữ dấu khi nhúng (MRR 0,806 so với 0,169 khi bỏ dấu).
- V4: chọn mô hình có sẵn bằng thực nghiệm có thể chạy lại; tinh chỉnh là hướng phát triển.

Hai mô hình là hai lớp ở tầng truy cập dữ liệu của ai-service; Chương 4 tổ chức các vector này thành cơ sở tri thức đồ thị và luồng truy xuất lai.

<!-- PAGEBREAK -->
# CHƯƠNG 4. CƠ SỞ TRI THỨC ĐỒ THỊ VÀ GRAPHRAG CỦA EAKWP

## 4.1. Vấn đề đặt ra và phạm vi giải quyết

Chương 3 cho hệ thống khả năng biểu diễn văn bản bằng vector. Để hỏi đáp có căn cứ, tri thức trong 35 tệp PDF nội bộ, 10 trang web công khai và các tài liệu người dùng tải lên phải được tổ chức thành một cơ sở tri thức (KB) có cấu trúc, truy vết được nguồn, cập nhật được, và nối được vào luồng hỏi đáp (RAG). Chương trả lời bảy câu hỏi:

| Mã | Câu hỏi | Mục |
| :--- | :--- | :--- |
| T1 | Biến PDF quét, văn bản pháp quy Chương/Điều/Khoản thành đoạn có ngữ cảnh và trích dẫn được thế nào? | 4.3 |
| T2 | KB biểu diễn dưới dạng nào, tri thức miền và luật viết ở đâu, KB lưu ở đâu? | 4.5, 4.6 |
| T3 | KB khai thác từ đâu, gộp nhiều nguồn gặp vấn đề gì: trùng lặp, phiên bản, song ngữ, nhiễu OCR, tên gọi khác nhau, mâu thuẫn? | 4.5.3, 4.7 |
| T4 | Phép trích xuất nào đáng tin hơn; hai tên gần giống có phải một thực thể? | 4.7.4, 4.7.5 |
| T5 | KB nối với RAG thế nào, đoạn mã nào làm bước nào? | 4.4, 4.8 |
| T6 | Tài liệu thêm, sửa, xóa hoặc bộ trích xuất thay đổi thì KB cập nhật ra sao? | 4.9 |
| T7 | Đánh giá KB bằng chỉ số gì? | 4.10 |

*Bảng 4.1. Bảy câu hỏi của chương.*

Ngoài phạm vi: trích xuất quan hệ bằng LLM và bộ suy diễn OWL đầy đủ. Đồ án dùng trích xuất theo luật có độ tin cậy đo được; suy diễn là các truy vấn Cypher đọc luật lưu trong KB.

## 4.2. Đồ thị tri thức và GraphRAG

### 4.2.1. Từ dữ liệu đến tri thức

Một PDF là dữ liệu; bóc tách ra chuỗi ký tự, số trang, tọa độ dòng là thông tin; chỉ khi thông tin được tổ chức theo cấu trúc (Chương/Điều/trang), gắn ngữ nghĩa (đây là quyền hạn của ai) và truy vết (nguồn nào, phiên bản nào) mới thành tri thức. Ví dụ: "Chủ tịch HĐQT có quyền triệu tập họp HĐQT — Điều 39, Chương VII, trang 12, Điều lệ 2026, đang hiệu lực".

![Các lớp biểu diễn tri thức của EAKWP](assets/vp/H4_1_nam_lop_tri_thuc.png)

*Hình 4.1. Năm lớp biểu diễn tri thức, từ bản gốc đến tri thức thủ tục.*

| Lớp | Nội dung | Kho lưu |
| :--- | :--- | :--- |
| L0 Bản gốc | Tệp, hash, phiên bản | Kho tệp + PostgreSQL |
| L1 Cấu trúc | Chương, Điều, Khoản, trang | `section_path`, `page_start`, `page_end` |
| L2 Ngữ nghĩa | Đoạn + vector 384 chiều | Qdrant, `Chunk.embedding` trong Neo4j |
| L3 Quan hệ | Thực thể, quan hệ, dữ kiện, bản thể, luật | Neo4j (KB1, KB2, KB) |
| L4 Thủ tục | Chính sách chọn bằng chứng, trích dẫn, từ chối | `answer_policy`, tác tử (Chương 5) |

*Bảng 4.2. Năm lớp tri thức và nơi lưu.*

### 4.2.2. Vì sao RAG cần đồ thị

Kho vector trả lời tốt "đoạn nào nói về X", nhưng yếu ở bốn loại yêu cầu của văn bản quản trị: quan hệ giữa điều khoản ("Điều 27 dẫn chiếu điều nào"), thực thể xuyên tài liệu ("tài liệu nào quy định về Ủy ban Kiểm toán"), phiên bản ("vốn điều lệ hiện hành là bao nhiêu") và nguồn gốc ("thông tin từ văn bản chính thức hay trang web"). GraphRAG kết hợp hai đường: vector tìm đoạn giống câu hỏi, đồ thị tìm đoạn có cùng thực thể, cùng quan hệ và biết đoạn nào còn hiệu lực; cả hai đổ vào cùng một cổng bằng chứng trước khi gọi LLM.

## 4.3. Pipeline từ tài liệu đến đoạn trích dẫn được

![Pipeline xây dựng cơ sở tri thức](assets/vp/H4_2_pipeline_xay_kb.png)

*Hình 4.2. Pipeline sáu tầng: thu nhận, phân tích cấu trúc, phân đoạn, làm giàu metadata, nhúng vector, lập chỉ mục.*

| Tầng | Cơ chế chính | Mã nguồn |
| :--- | :--- | :--- |
| Thu nhận | PDF có lớp chữ đọc bằng PyMuPDF; trang quét render 300 DPI rồi Tesseract `vie`, lấy cả tọa độ từ để tô vàng; chuyển font TCVN3/VNI sang Unicode; sửa lỗi dấu theo cụm sau OCR. DOCX, XLSX, Markdown, HTML, TXT đọc theo cấu trúc có sẵn (Chương 5) | `document_parser.py`, `ocr_correction.py`, `office_parser.py` |
| Cấu trúc | Loại header/footer lặp ở ≥ max(2, 15% số trang); nối dòng bị ngắt; loại mục lục; nhận tiêu đề Phần/Chương/Mục/Điều, tiêu đề đánh số in hoa và mục con song ngữ "3. Mật khẩu/ Passwords"; dựng `section_path` bằng ngăn xếp theo cấp | `knowledge_graph/extract.py` (`pages_to_nodes`) |
| Phân đoạn | Gom theo `section_path`; quá 1.200 ký tự thì cắt theo đoạn văn, rồi theo câu, cuối cùng theo ký tự có chồng lấn 200; bỏ đoạn dưới 50 ký tự | `adaptive_chunker.py` |
| Metadata | `document_id`, `version_id`, trang, `section_path`, quyền đọc, nhãn quản trị, định dạng tệp | backend `AiIngestClient`, `extract.py` |
| Nhúng | E5-Small 384 chiều, giữ dấu (Chương 3) | `embedding_service.py` |
| Chỉ mục | Qdrant (point id = UUIDv5(`chunk_id`)); Neo4j `Chunk` cùng `chunk_id`, chỉ mục toàn văn `chunk_text` (gấp dấu) và chỉ mục vector `chunk_embedding` | `qdrant_service.py`, `02_ingest.cypher`, `01_schema.cypher` |

*Bảng 4.3. Các tầng của pipeline và cơ chế.*

Phân đoạn theo cấu trúc được so với cắt cố định trên cùng Điều lệ (152 đoạn):

| Phương pháp | Số đoạn | Đoạn trộn hai mục | Kết thúc giữa câu |
| :--- | ---: | ---: | ---: |
| Theo cấu trúc | 152 | 0 (0%) | 11 (7,2%) |
| Cố định 1.200/200 | 112 | 36 (32,1%) | 110 (98,2%) |
| Cố định 1.000/200 | 140 | 42 (30,0%) | 130 (92,9%) |
| Cố định 1.500/200 | 86 | 35 (40,7%) | 76 (88,4%) |

*Bảng 4.4. Phân đoạn theo cấu trúc so với cắt cố định.*

![So sánh chất lượng phân đoạn](assets/kb_chunking.png)

*Hình 4.3. Structure-aware giữ nguyên ranh giới section; fixed-size cắt giữa câu và trộn điều khoản.*

Cắt cố định cho ít đoạn hơn nhưng một phần ba đoạn trộn hai điều khoản, điều khiến LLM trích sai điều. Phân đoạn theo cấu trúc tốn thêm 36% vector để không đoạn nào trộn mục. Mỗi câu trả lời vì vậy truy ngược được qua chuỗi: trích dẫn → `chunk_id` → `document_chunks` (nội dung, tọa độ) → `document_versions` (hash, tệp) → trang PDF.

## 4.4. Truy xuất lai và chọn bằng chứng

![Pipeline truy xuất lai nhiều tầng](assets/vp/H4_4_truy_xuat_lai.png)

*Hình 4.4. Truy xuất lai: vector lo phần ngữ nghĩa, lexical/article boost giữ từ khóa chốt, cross-encoder và shape gate siết precision.*

Vector đơn thuần có ba điểm yếu với văn bản pháp quy: số Điều gần như không có tín hiệu ngữ nghĩa; từ khóa hiếm quyết định đáp án ("mật khẩu", "cổ tức") bị chìm; nhiễu OCR làm lệch vector. Luồng truy xuất của `RAGService` vì vậy gồm năm bước:

1. Ứng viên vector: Qdrant, có lọc quyền, nhãn và tab ngay trong truy vấn; mọi điểm phải có `document_code`, tức đã nạp qua backend (ADR 0010).
2. Ứng viên đồ thị: từ thực thể trong câu hỏi (`GRAPH_CANDIDATES`), tìm toàn văn có gấp dấu (`TEXT_CANDIDATES`), tìm vector trên `Chunk.embedding` (`VECTOR_CANDIDATES`), và mở rộng từ các đoạn vector tốt nhất theo cạnh dẫn chiếu, thực thể chung (`EXPAND_REFERENCES`, `EXPAND_SHARED_ENTITIES`). Nhờ bước này, PDF KB1 và trang web KB2, vốn chỉ có trong Neo4j, mới đến được câu trả lời.
3. Trộn hai danh sách bằng Reciprocal Rank Fusion, chấm lại 10 ứng viên đầu bằng cross-encoder.
4. Chọn bằng chứng (`answer_policy.select_evidence`): mỗi đoạn được cắt thành các cửa sổ 1–4 câu, cửa sổ bắt đầu tại mốc ngày được hỏi, cửa sổ bắt đầu tại đầu danh sách; mỗi cửa sổ phải đúng dạng thông tin câu hỏi cần (Bảng 4.5) và qua cổng điểm (Bảng 4.6).
5. Sinh và kiểm định: tối đa 5 đoạn được rào trong thẻ `<tai_lieu>` gửi cho LLM; một lời gọi thứ hai kiểm định câu trả lời với đoạn trích; chỉ giữ trích dẫn mà câu trả lời thực sự dùng. Không có LLM thì trả trích đoạn nguyên văn; không có bằng chứng thì từ chối.

| Dạng | Khi câu hỏi có | Cửa sổ phải có |
| :--- | :--- | :--- |
| `article` | "Điều N" | Đúng Điều N (đọc cả lỗi OCR "Điều l3") |
| `count` | "bao nhiêu" + danh từ, "mấy" + đơn vị | Số đứng ngay trước danh từ, hoặc "số lượng … là N" |
| `time` | "bao lâu", "khi nào", "thời hạn" | Số + đơn vị đúng câu hỏi ("bao nhiêu ngày" cần ngày) gần từ neo |
| `ratio` | "tỷ lệ", "%" | Con số % gần hành động liên quan |
| `yesno` | "có … không", "được phép" | Động từ quy phạm ("phải", "không được") gần chủ thể |
| `who` | "ai", "người nào" | Chức danh gần hành động (ký, quyết định, bổ nhiệm) |
| `anchor` | Mốc ngày "10/6/2015" | Đúng mốc đó |
| `heading` | Tên của một mục ("đáp ứng những chuẩn nào") | Mục có tiêu đề (vế tiếng Việt) chứa mọi từ của tiêu đề |
| `default` | Câu hỏi mở | Độ phủ từ ≥ 0,3 và có từ ≥ 4 chữ, hoặc trùng ≥ 2 cụm hai âm tiết |

*Bảng 4.5. Dạng câu trả lời được kiểm tra trước khi chấm điểm.*

| Cổng (điểm cross-encoder) | Áp dụng cho | Lý do |
| :--- | :--- | :--- |
| −1,5 (`RERANK_GATE`) | Mặc định | Đặt từ bộ câu dò ban đầu: câu hợp lệ −1,06…+9,86, câu ngoài phạm vi −1,68…−6,86 |
| −4,0 (`ANCHOR_GATE`) | Bằng chứng cấu trúc: đúng mốc ngày, đúng Điều được hỏi, đúng mục được nêu tên | Khớp cấu trúc là bằng chứng; cross-encoder chấm thấp cặp "mốc ngày – sự kiện" và danh sách tên chuẩn |
| −1,0 (`EXTERNAL_GATE`, tạm thời) | Câu trả lời chỉ dựa trên tài liệu tham khảo ngoài | Trả lời nhầm bằng nguồn ngoài dễ bị hiểu là quy định công ty |
| −5,0 (`LLM_RESCUE_GATE`) | Khi các cổng trên từ chối nhưng có LLM | Chỉ giữ câu trả lời nếu bộ kiểm định xác nhận |

*Bảng 4.6. Các cổng bằng chứng.*

Hai luật ưu tiên đi cùng: nội bộ trước (có đoạn nội bộ qua cổng trong ba ứng viên đầu thì đoạn tham khảo ngoài không được dùng) và phạm vi tài liệu ("Theo Quy chế X, …" chỉ tìm trong Quy chế X). Ví dụ câu "Công ty có bao nhiêu thành viên HĐQT?": đoạn "cổ đông sở hữu 10% … ủy quyền tối đa 03 người đại diện" có nhiều từ khóa nhưng không có số đứng trước "thành viên" nên bị loại; đoạn "HĐQT có từ 03 đến 11 thành viên" đúng dạng `count` và được chọn. Câu "cách làm bánh pizza" không có từ nào của câu hỏi trong ứng viên nên bị từ chối mà không gọi LLM.

## 4.5. Đồ thị tri thức Neo4j: KB1, KB2 và KB hợp nhất

### 4.5.1. Kiến trúc và nguồn khai thác

![Kiến trúc KB1, KB2 và KB hợp nhất](assets/vp/H4_2_kien_truc_kb.png)

*Hình 4.5. Hai đường nạp PDF/link vào KB1/KB2, tài liệu upload đồng bộ vào KB; KB1, KB2 gộp thành KB và nối vào RAG.*

- KB1 – tài liệu nghiệp vụ: 35 PDF (3 Điều lệ 2021/2025/2026, 22 phụ lục sửa đổi 2012–2024, 3 tài liệu nhân sự, 7 quy chế và quy trình; 395 trang, 112,2 MB), nạp bằng `scripts/10_build_neo4j_kb.py --pdf`.
- KB2 – nguồn công khai: 10 trang web chính thức của doanh nghiệp (giới thiệu, quan hệ cổ đông, công bố thông tin, báo cáo thường niên, tài chính, bền vững; danh sách ở `data/kb_sources/links.json`), nạp bằng `--links`.
- Tài liệu upload: tài liệu người dùng tải lên và được duyệt, đồng bộ vào KB khi nạp (`POST /api/v1/ingest`).
- KB – kho hợp nhất: gom tất cả dưới một nút `KnowledgeBase`; không sao chép dữ liệu, chỉ thêm cạnh `HAS_DOCUMENT`.

![Toàn cảnh KB1, KB2 và KB hợp nhất](assets/neo4j/neo4j_g1_kb_toan_canh.png)

*Hình 4.6. Toàn cảnh KB1, KB2 và KB hợp nhất trong Neo4j Browser: 3 nút KnowledgeBase, 52 nút Document, 99 cạnh.*

| Thành phần | Tài liệu | Đoạn | Ghi chú |
| :--- | ---: | ---: | :--- |
| KB1 (PDF nội bộ) | 35 | 1.313 | 28 bản đang dùng sau khi ẩn bản trùng và phiên bản cũ |
| KB2 (web) | 10 | 31 | |
| Upload | 15 | 651 | Quy chế, chính sách, hướng dẫn IT, tài liệu tham khảo marketing |
| KB hợp nhất | 60 | 1.995 | 52 tài liệu đang dùng; 396 thực thể; 2.723 nút, 10.188 cạnh |

*Bảng 4.7. Quy mô KB trong Neo4j, đo ngày 28/11/2026. Các ảnh Neo4j Browser trong chương chụp ngày 15–23/11, trước khi bổ sung tài liệu thí điểm.*

ID của Document, Chunk và Entity được băm từ nội dung (SHA-1), nên nạp lại không tạo nút mới và một tài liệu thuộc cả KB1 lẫn KB chỉ có một nút.

### 4.5.2. Mô hình đồ thị ba tầng

Mô hình là đồ thị thuộc tính có nhãn (LPG): cạnh mang được thuộc tính, nên lưu trực tiếp độ tin cậy của một phép trích xuất (`MENTIONS.confidence`) hay luật đã giải quyết một mâu thuẫn (`CONFLICTS_WITH.reason`). KB có ba tầng trong cùng một cơ sở dữ liệu:

| Tầng | Nhãn nút | Ý nghĩa |
| :--- | :--- | :--- |
| Dữ liệu (ABox) | `KnowledgeBase`, `Document`, `Chunk`, `Entity`, `Claim`, `IngestRun` | Kho, tài liệu (nguồn, hash, phiên bản, `is_current`, độ tin cậy, quyền, nhãn, ngày hiệu lực), đoạn, thực thể, dữ kiện số, nhật ký cập nhật |
| Bản thể (TBox) | `EntityType`, `Concept`, `Alias`, `Attribute`, `SourceType`, `ExtractionMethod`, `Lexicon` | Lớp thực thể, khái niệm chuẩn (50), tên gọi khác (144), thuộc tính đơn trị, loại nguồn, độ tin cậy phương pháp, danh sách từ |
| Luật | `Rule`, `AgentRule` | 9 luật suy diễn, 9 luật tác tử |

*Bảng 4.8. Ba tầng của KB.*

| Cạnh | Ý nghĩa |
| :--- | :--- |
| `HAS_DOCUMENT`, `HAS_CHUNK`, `MERGED_INTO` | Cấu trúc chứa; nguồn gốc của kho hợp nhất |
| `MENTIONS {confidence, method}`, `APPLIES_TO` | Đoạn nhắc thực thể kèm độ tin cậy; thực thể là chủ đề của mục |
| `REFERENCES`, `RELATES_TO {weight, confidence}` | Điều khoản dẫn chiếu điều khoản; hai thực thể cùng xuất hiện |
| `SAME_AS`, `POSSIBLY_SAME_AS {score, membership}` | Hợp nhất thực thể mờ |
| `NEW_VERSION_OF`, `DUPLICATE_OF`, `SIMILAR_TO {overlap}` | Phiên bản, trùng lặp, gần trùng |
| `ASSERTS`, `CONFLICTS_WITH {reason}` | Dữ kiện và mâu thuẫn; `reason` là `id` của luật đã quyết định |
| `ALIAS_OF`, `INSTANCE_OF`, `REALIZES`, `DESCRIBES`, `OF_ATTRIBUTE`, `FROM_SOURCE`, `UPDATED` | Nối dữ liệu với bản thể và nhật ký |

*Bảng 4.9. Các kiểu cạnh chính.*

![Lược đồ đồ thị trong Neo4j Browser](assets/neo4j/neo4j_schema_v3.png)

*Hình 4.7. Lược đồ cơ sở tri thức trong Neo4j Browser: 15 nhãn node, 20 kiểu quan hệ.*

Áp lên một tài liệu: Quy chế hoạt động HĐQT có các đoạn nối tới "Hội đồng Quản trị", "Đại hội đồng cổ đông", "Luật Doanh nghiệp" ở giữa đồ thị (nhiều đoạn cùng nhắc), các nút "Điều N" ở rìa.

![Đồ thị tài liệu Quy chế HĐQT](assets/neo4j/neo4j_g9_tai_lieu_hdqt.png)

*Hình 4.8. Document → Chunk → Entity của Quy chế hoạt động HĐQT: 54 nút, 122 cạnh.*

### 4.5.3. Lưu trữ cơ sở tri thức

| Thành phần | Nơi lưu | Tạo ra và khôi phục |
| :--- | :--- | :--- |
| Nút và cạnh của KB (dữ liệu, bản thể, luật) | Neo4j 5.26, database `neo4j`, thư mục `/data` của container, volume Docker `neo4j_data` | Pipeline nạp (mục 4.6.4) và `maintain` |
| KB1, KB2, KB | Ba nút `KnowledgeBase` trong cùng database | `MERGE_KBS`, `PROPAGATE_TO_MERGED` |
| Mã bản thể, luật, suy diễn | `ai-service/app/knowledge_graph/cypher/*.cypher` (git) | Nạp lại khi ai-service khởi động, trong một giao dịch |
| Bản xuất toàn KB | `ai-service/data/kb/kb_export.cypher` | `scripts/22_export_kb.py` (`apoc.export.cypher.all`) |
| Tài liệu nguồn | `ai-service/data/documents/` (35 PDF), `data/kb_sources/links.json` | Đầu vào KB1, KB2 |
| Vector đoạn | Qdrant `enterprise_documents` và `Chunk.embedding` | Chỉ mục phụ cho truy xuất |

*Bảng 4.10. Nơi lưu từng thành phần của KB.*

Bản xuất dựng lại được KB chỉ bằng `cypher-shell -f kb_export.cypher` trên một Neo4j trống (đã chạy thử: 45 giây, đúng số nút và cạnh của KB gốc), và chạy các truy vấn suy diễn trên bản dựng lại cho cùng kết luận.

## 4.6. Cơ sở tri thức viết bằng Cypher

Nguyên tắc Python đo, Cypher quyết định: tri thức miền, luật và phép suy diễn nằm trong các tệp `.cypher` và thành nút trong Neo4j; Python chỉ đọc văn bản (OCR, biểu thức chính quy, chia đoạn) và đo (chồng lấp shingle, số tiền). Đổi luật là sửa dữ liệu, không sửa mã.

### 4.6.1. Tổ chức tệp Cypher

| Tệp | Nội dung |
| :--- | :--- |
| `00_ontology.cypher` | Bản thể: 6 lớp thực thể, 50 khái niệm (quản trị, nhân sự, IT, marketing), 144 tên gọi khác, danh mục tên luật, 2 thuộc tính đơn trị, 4 loại nguồn, 12 phương pháp trích xuất, 3 danh sách từ |
| `01_schema.cypher` | Ràng buộc duy nhất; chỉ mục toàn văn `chunk_text` (gấp dấu); chỉ mục vector `chunk_embedding`, `entity_embedding` 384 chiều |
| `02_ingest.cypher` | Ghi Document, Chunk, Entity, MENTIONS, REFERENCES, APPLIES_TO; gắn loại nguồn; lan truyền sang KB đã gộp |
| `03_merge_and_resolve.cypher`, `04_update.cypher` | Gộp KB, tên đồng nghĩa, trọng số; bản hiện hành, thay thế, nối phiên bản, nhật ký, xóa, đồng bộ nhãn |
| `05_retrieval.cypher` | Truy xuất cho RAG, tra dữ kiện, đếm tài liệu theo tab |
| `06_quality.cypher`, `07_explore.cypher` | Chỉ số đánh giá KB; truy vấn minh họa cho Neo4j Browser |
| `08_rules.cypher` | 5 luật mâu thuẫn, hợp nhất mờ, trùng lặp, chuỗi phiên bản, độ tin cậy dữ kiện; 9 luật tác tử |
| `09_inference.cypher` | Suy diễn: độ tin cậy nguồn, trùng lặp, phiên bản, hợp nhất thực thể, dữ kiện và mâu thuẫn, chọn luật tác tử |

*Bảng 4.11. Các tệp Cypher trong `ai-service/app/knowledge_graph/cypher/`.*

Mỗi truy vấn mở đầu bằng dòng `// :name TEN` và kết thúc bằng `;`: cùng một tệp chạy được trong `cypher-shell` và được `cypher_loader` nạp theo tên. Tên trùng hoặc thiếu truy vấn bắt buộc làm dịch vụ dừng ngay khi khởi động.

### 4.6.2. Bản thể (TBox)

Mỗi khái niệm là một dòng dữ liệu; truy vấn tạo nút `Concept`, nối với lớp và với từng tên gọi:

```cypher
// 00_ontology.cypher (ONTOLOGY_CONCEPTS, rút gọn)
WITH [
  {name: 'Hội đồng Quản trị', type: 'chuc_danh', vi: ['Hội đồng Quản trị'], abbr: ['HĐQT'],
   en: ['Board of Directors'], excluded_after: []},
  {name: 'Cổ phần', type: 'chu_de', vi: ['cổ phần', 'cổ phiếu'], abbr: [],
   en: ['shares', 'share capital'], excluded_after: ['cong ty']},
  {name: 'Xác thực đa yếu tố', type: 'chu_de', vi: ['xác thực đa yếu tố'], abbr: ['MFA', '2FA'],
   en: ['multi-factor authentication'], excluded_after: []},
  ...
] AS rows
UNWIND range(0, size(rows) - 1) AS ord
WITH rows[ord] AS row, ord
MATCH (t:EntityType {name: row.type})
MERGE (c:Concept {name: row.name})
SET c.type = row.type, c.ord = ord, c.excluded_after = row.excluded_after
MERGE (c)-[:INSTANCE_OF]->(t)
FOREACH (i IN range(0, size(row.en) - 1) |
  MERGE (a:Alias {text: row.en[i], lang: 'en'}) SET a.kind = 'full'
  MERGE (a)-[:ALIAS_OF]->(c));
```

`excluded_after` ghi một hiểu biết miền: "Công ty Cổ phần" là loại hình doanh nghiệp, không phải chủ đề cổ phần. Bộ trích xuất không có từ điển nào trong mã: `ontology.get()` chạy `ONTOLOGY_READ` và dựng biểu thức chính quy từ các nút `Alias`; khi không có Neo4j, `ontology.from_files()` đọc thẳng tệp `.cypher`, một kiểm thử bảo đảm hai đường cho cùng bản thể.

![Bản thể lớp chức danh](assets/neo4j/neo4j_g10_ban_the.png)

*Hình 4.9. Bản thể lớp chức danh trong Neo4j Browser: tên gọi (Alias, hồng) → khái niệm (Concept, xanh lá) → lớp `chuc_danh`; thực thể trong tài liệu (Entity, nâu) → REALIZES: 63 nút, 62 cạnh.*

### 4.6.3. Luật là dữ liệu, suy diễn là truy vấn

```cypher
// 08_rules.cypher (RULES_CONFLICT)
UNWIND [
  {id: 'R1_ban_hien_hanh',        priority: 1, property: 'is_current',     decisive: true},
  {id: 'R2_hieu_luc_moi_hon',     priority: 2, property: 'effective_date', decisive: true},
  {id: 'R3_nguon_tin_cay_hon',    priority: 3, property: 'source_trust',   decisive: true},
  {id: 'R4_gia_tri_hop_ly_hon',   priority: 4, property: 'plausible',      decisive: true},
  {id: 'R5_do_tin_cay_trich_xuat', priority: 5, property: 'confidence',    decisive: false}
] AS row
MERGE (r:Rule {id: row.id})
SET r += row, r.kind = 'conflict';
```

![Các luật suy diễn trong KB](assets/neo4j/neo4j_luat_suy_dien.png)

*Hình 4.10. Chín node `Rule` trong Neo4j Browser: loại luật, thứ tự ưu tiên, thuộc tính được so sánh và mô tả.*

| Truy vấn (`09_inference.cypher`) | Đọc | Ghi |
| :--- | :--- | :--- |
| `INFER_SOURCE_TRUST` | `SourceType.trust`, `default_roles` | `Document.source_trust`, `allowed_roles` |
| `INFER_DUPLICATES` | Độ chồng lấp (Python đo); `Rule DUP_trung_lap` | `DUPLICATE_OF`, `SIMILAR_TO` |
| `INFER_SERIES` | Tiêu đề, ngày hiệu lực; `Rule VS_chuoi_phien_ban` | `NEW_VERSION_OF`, `is_current` |
| `INFER_ENTITY_RESOLUTION` | Tên thực thể; `Rule ER_hop_nhat_mo`, `Lexicon` | `SAME_AS`, `POSSIBLY_SAME_AS` |
| `INFER_CLAIM_FEATURES`, `INFER_CONFLICTS` | `ExtractionMethod`, `Rule {kind:'conflict'}` theo `priority` | `Claim.confidence`, `status`, `CONFLICTS_WITH {reason}` |
| `SELECT_AGENT_RULE` | `AgentRule`, quan sát của tác tử | (chỉ đọc) luật được kích hoạt |

*Bảng 4.12. Các truy vấn suy diễn.*

Các truy vấn không chứa ngưỡng hay thứ tự nào; chúng đọc từ nút `Rule`. Kiểm thử `test_changing_a_rule_in_the_kb_changes_the_decision` đổi ưu tiên R2 và R3 ngay trong KB, và kết luận về cùng một cặp dữ kiện đổi theo mà không sửa dòng mã nào. Toàn bộ suy diễn chạy bằng một hàm, chạy lại được, không đè quyết định của người duyệt:

```python
# knowledge_graph/pipeline.py (maintain)
store.infer_source_trust()
overlaps = consistency.measure_overlaps(store.document_texts())   # đo: shingle 5 từ
store.infer_duplicates(overlaps)                                  # quyết định: Cypher
store.infer_series()
store.infer_entity_resolution()
claims = [c for chunk in store.claim_source_chunks()
          for c in consistency.extract_claims(chunk, ontology.get().attributes)]  # đo: số tiền
store.infer_claims(claims)                                        # độ tin cậy + mâu thuẫn
```

### 4.6.4. Nạp PDF vào KB1, trang web vào KB2 và gộp

PDF và trang web đi qua cùng bộ phân đoạn và trích thực thể, chỉ khác bước lấy văn bản (`build_record_from_pages`, `build_link_record`), nên hai nguồn có cùng lược đồ đầu ra. Độ tin cậy và quyền đọc của tài liệu lấy từ nút `SourceType`, không do Python gán:

```cypher
// 02_ingest.cypher (UPSERT_DOCUMENT, rút gọn)
MERGE (kb:KnowledgeBase {kb_id: $kb_id})
MERGE (d:Document {doc_id: $doc.doc_id}) SET d += $doc
MERGE (kb)-[:HAS_DOCUMENT]->(d)
WITH d
OPTIONAL MATCH (st:SourceType {name: d.source_type})
SET d.source_trust = coalesce(st.trust, 0.5),
    d.allowed_roles = coalesce($doc.allowed_roles, st.default_roles, [])
WITH d UNWIND $chunks AS c
MERGE (ch:Chunk {chunk_id: c.chunk_id})
SET ch.text = c.text, ch.page_start = c.page_start, ch.section_path = c.section_path
MERGE (d)-[:HAS_CHUNK]->(ch);
```

Trang web của doanh nghiệp chặn thư viện `httpx` (HTTP 403), nên `fetch_html` dùng `requests` với bộ header trình duyệt; lần nạp đầu khai báo nén `br` mà `requests` không giải mã được, làm 267 đoạn KB2 thành nhị phân — lỗi được phát hiện nhờ đọc thử nội dung sau khi nạp. KB2 dùng chung thực thể với KB1 ("Cổ phần", "Cổ tức", "Hội đồng Quản trị") vì `entity_id` băm từ tên đã chuẩn hóa.

![KB2 từ trang web công khai](assets/neo4j/neo4j_g8_kb2_web.png)

*Hình 4.11. KB2 trong Neo4j Browser: trang web → chunk → thực thể dùng chung với KB1.*

```cypher
// 03_merge_and_resolve.cypher (MERGE_KBS)
MERGE (target:KnowledgeBase {kb_id: $target})
WITH target UNWIND $sources AS sid
MATCH (src:KnowledgeBase {kb_id: sid})
MERGE (src)-[:MERGED_INTO]->(target)
WITH DISTINCT target
MATCH (src:KnowledgeBase)-[:HAS_DOCUMENT]->(d:Document) WHERE src.kb_id IN $sources
MERGE (target)-[:HAS_DOCUMENT]->(d)
RETURN count(DISTINCT d) AS documents;
```

Sau khi gộp, tài liệu mới nạp vào KB1 hoặc KB2 tự xuất hiện trong KB nhờ `PROPAGATE_TO_MERGED` chạy cuối mỗi lần ghi.

![KB1, KB2 và KB trong Neo4j Browser](assets/neo4j/neo4j_kb_tong_quan.png)

*Hình 4.12. Số tài liệu và chunk của KB1, KB2 và KB hợp nhất (truy vấn trên Neo4j Browser).*

Phần "đồ thị" thực sự là quan hệ giữa thực thể: `RELATES_TO` nối hai thực thể cùng xuất hiện trong một đoạn (trọng số là số đoạn chung). Lọc trọng số ≥ 6 hiện rõ hai cụm quản trị công ty và lao động, nối nhau qua Tổng Giám đốc; "Hội đồng Quản trị" là thực thể trung tâm, và đường từ nó qua láng giềng về đoạn nguồn chính là đường `graph_search` đi khi mở rộng một câu hỏi. Cạnh `REFERENCES` nối đoạn "theo quy định tại Điều N" tới đoạn của Điều N trong cùng văn bản. Các truy vấn vẽ hình có trong `07_explore.cypher`.

![Mạng quan hệ thực thể](assets/neo4j/neo4j_g2_mang_thuc_the.png)

*Hình 4.13. Mạng quan hệ RELATES_TO giữa các thực thể có trọng số ≥ 6: 53 nút, 167 cạnh.*

![Thực thể trung tâm Hội đồng Quản trị](assets/neo4j/neo4j_g3_hub_hdqt.png)

*Hình 4.14. Thực thể "Hội đồng Quản trị", 25 láng giềng mạnh nhất và chunk, tài liệu nguồn: 86 nút, 122 cạnh.*

![Dẫn chiếu Điều N giữa các chunk](assets/neo4j/neo4j_g4_dan_chieu_dieu.png)

*Hình 4.15. Dẫn chiếu REFERENCES giữa các chunk của Điều lệ 2021 và 2025: 71 nút, 131 cạnh.*

## 4.7. Các vấn đề khi gộp nhiều nguồn và cách giải quyết

| Vấn đề | Ví dụ thật | Cơ chế | Tri thức trong KB | Kết quả (28/11) |
| :--- | :--- | :--- | :--- | :--- |
| Trùng lặp | "Dieu le cong ty 2021" (PDF) và "Điều lệ công ty - 2021" (upload) | Python đo shingle, Cypher quyết định theo hai ngưỡng | `DUP_trung_lap`, `INFER_DUPLICATES` | 7 bản trùng bị ẩn |
| Nhiều phiên bản | Điều lệ 2021, 2025, 2026 | Khóa chuỗi văn bản + ngày hiệu lực | `VS_chuoi_phien_ban`, `INFER_SERIES` | 2 cạnh `NEW_VERSION_OF` |
| Song ngữ | "Board of Directors", "employees" | Tên tiếng Anh là `Alias` của khái niệm tiếng Việt; mục con song ngữ thành mục riêng | `Alias {lang:'en'}` | Một nút thực thể cho cả hai ngôn ngữ |
| Nhiễu OCR | "cô đông" (1.100 lần, nhiều hơn "cổ đông" đúng), "ủy quyên" | Sửa dấu theo cụm (Chương 5); tìm toàn văn gấp dấu; khớp không dấu với độ tin cậy thấp | `ExtractionMethod alias_folded` | 3.284 từ được sửa trong 705 đoạn |
| Không chắc chắn | "TGĐ", tiêu đề rút từ mục lục | Độ tin cậy theo phương pháp | 12 nút `ExtractionMethod` | Mọi `MENTIONS` có `confidence` |
| Mờ | "Vẫn điều lệ, cổ phần…" và "Vôn điều lệ, cô phân…" | Hàm thuộc + ba luật rõ | `ER_hop_nhat_mo` | 6 cặp `SAME_AS`, 6 cặp chờ duyệt |
| Mâu thuẫn | Vốn điều lệ: 13 giá trị 2012–2026 | Trích dữ kiện + 5 luật ưu tiên | `R1`–`R5`, `INFER_CONFLICTS` | Chọn đúng Điều lệ 2026; 0 dữ kiện chưa phân định |

*Bảng 4.13. Bảy vấn đề tích hợp và cách xử lý.*

### 4.7.1. Trùng lặp tài liệu

Cùng văn bản vào KB hai lần (KB1 và upload) có `doc_id` khác nhau vì qua hai bộ phân tích. Mỗi tài liệu là tập shingle 5 từ sau khi bỏ dấu:

> Công thức 4.1. $\text{overlap}(A, B) = \dfrac{|S(A) \cap S(B)|}{\min(|S(A)|, |S(B)|)}$

$\text{overlap} \ge 0{,}95$ là trùng (`DUPLICATE_OF`, bản thừa bị ẩn khỏi truy xuất; giữ bản upload, rồi bản hiện hành, nguồn tin cậy hơn, bản dài hơn); $0{,}8 \le \text{overlap} < 0{,}95$ chỉ ghi `SIMILAR_TO`. Ngưỡng hai mức có sau một lần chạy sai: với ngưỡng đơn 0,8, Điều lệ 2025 (0,884) và 2026 (0,861) bị coi là bản trùng của Điều lệ 2021 và bị ẩn, làm mất vốn điều lệ 10.623 tỷ của bản 2025.

![Trùng lặp và phiên bản trong Neo4j Browser](assets/neo4j/neo4j_phien_ban_trung_lap.png)

*Hình 4.16. Các cạnh `DUPLICATE_OF` và `NEW_VERSION_OF` sau bước xử lý tích hợp.*

### 4.7.2. Nhiều phiên bản

Điều lệ 2021, 2025, 2026 là ba tệp khác nguồn. Khóa chuỗi văn bản là tên bỏ năm và dấu câu ("Dieu le cong ty 2025" → "dieu le cong ty"); cùng khóa thì sắp theo ngày hiệu lực, bản sau nối `NEW_VERSION_OF` tới bản trước, bản trước `is_current = false`. Ngày hiệu lực lấy từ năm trong tên; không có thì là ngày muộn nhất trong 5.000 ký tự đầu, vì phụ lục sửa đổi luôn mở đầu bằng danh sách các lần sửa trước ("ký ngày 23/4/2012, … điều chỉnh ngày 18/02/2013 … Hôm nay, ngày 22/4/2013"). Lấy ngày đầu tiên đã gán nhầm 23/4/2012 cho gần nửa số phụ lục.

![Trùng lặp và phiên bản trên toàn KB](assets/neo4j/neo4j_g5_phien_ban.png)

*Hình 4.17. KB hợp nhất với các cạnh DUPLICATE_OF, SIMILAR_TO, NEW_VERSION_OF: 53 nút, 71 cạnh.*

### 4.7.3. Song ngữ và biến thể tên gọi

Mỗi tên tiếng Anh là `Alias {lang:'en'}` trỏ về khái niệm tiếng Việt, nên "Board of Directors" và "Hội đồng Quản trị" dùng chung một nút. Alias khớp có ranh giới từ ("bond" không khớp trong "bonding"); viết tắt, số có số 0 đầu ("Điều 07" → "Điều 7"), ngày ("05/03/2020" → "5/3/2020") và tên luật dài theo danh mục được chuẩn hóa về một tên.

![Khái niệm và tên gọi khác](assets/neo4j/neo4j_ban_the_bang.png)

*Hình 4.18. Các khái niệm chủ đề và tên gọi tiếng Việt, viết tắt, tiếng Anh của chúng trong bản thể.*

### 4.7.4. Không chắc chắn: độ tin cậy theo phương pháp trích xuất

| Phương pháp | Ví dụ | Độ tin cậy | Precision đo được |
| :--- | :--- | ---: | ---: |
| `regex_article`, `regex_date`, `regex_decree` | "Điều 15", "22/4/2013", "Nghị định 155/2020/NĐ-CP" | 0,95 | 1,000 |
| `alias_full`, `gazetteer_law` | "Hội đồng Quản trị", "Luật Doanh nghiệp" | 0,90 | 1,000 |
| `alias_en` | "Board of Directors" | 0,85 | 1,000 |
| `alias_abbrev` | "HĐQT", "TGĐ" | 0,75 | 1,000 |
| `regex_law` | "Luật Lao động" ngoài danh mục | 0,70 | 0,667 (3 mẫu) |
| `alias_folded`, `heading` | "Vôn điều lệ"; tiêu đề mục | 0,60 | 1,000; 0,867 |

*Bảng 4.14. Độ tin cậy gán sẵn (nút `ExtractionMethod`) và precision đo trên mẫu phân tầng 127 lượt nhắc.*

Precision chung có trọng số theo số lượt nhắc là 0,976 (lần gán nhãn đầu 0,911; mười lỗi tìm được đã sửa rồi rút mẫu mới). Độ tin cậy được dùng khi truy xuất (bỏ cạnh dưới `GRAPH_MIN_MENTION_CONFIDENCE`) và khi chấm dữ kiện; quan hệ đồng xuất hiện có độ tin cậy Jaccard $|C(a) \cap C(b)| / |C(a) \cup C(b)|$.

### 4.7.5. Mờ: hợp nhất thực thể bằng hàm thuộc

Tiêu đề mục là văn bản tự do nên cùng khái niệm có nhiều dạng do OCR, cắt dòng, dấu câu. Độ giống $s$ trên tên đã bỏ dấu là giá trị lớn hơn giữa trung bình Dice–Levenshtein (APOC) và Jaccard từ; mức thuộc "cùng một thực thể":

> Công thức 4.2. $\mu(s) = \begin{cases} 0 & \text{nếu }s \le 0{,}76 \\ \dfrac{s - 0{,}76}{0{,}14} & \text{nếu }0{,}76 < s < 0{,}90 \\ 1 & \text{nếu }s \ge 0{,}90 \end{cases}$

$\mu = 1$ tạo `SAME_AS` (tên dùng thay nhau khi truy xuất); $0 < \mu < 1$ tạo `POSSIBLY_SAME_AS` chờ người duyệt. Ba luật rõ đi kèm: khác số thì khác thực thể ("Nghị định 155/2020" ≠ "156/2020"); thực thể đánh số không hợp nhất mờ ("Điều 7" và "Điều 17" không được so); khác nhau ở từ phủ định ("chưa xác định" / "đã xác định") thì hạ xuống chờ duyệt.

```cypher
// 09_inference.cypher (INFER_ENTITY_RESOLUTION, rút gọn)
WITH rule, pol, a, b, ea, eb,
     CASE WHEN a.f = b.f THEN 1.0
          WHEN a.nums <> b.nums THEN 0.0                                   // khác số
          ELSE round(CASE WHEN chars > jaccard THEN chars ELSE jaccard END, 4) END AS score
WITH rule, pol, ea, eb, a, b, score,
     CASE WHEN score <= rule.low THEN 0.0 WHEN score >= rule.high THEN 1.0
          ELSE round((score - rule.low) / (rule.high - rule.low), 4) END AS mu    // μ(s)
WHERE mu > 0
WITH rule, ea, eb, score, mu,
     any(t IN [x IN a.toks WHERE NOT x IN b.toks] + [x IN b.toks WHERE NOT x IN a.toks]
         WHERE t IN pol.words) AS polarity                                       // phủ định
```

| Quan hệ | $s$ | $\mu$ | Thực thể A | Thực thể B |
| :--- | ---: | ---: | :--- | :--- |
| `SAME_AS` | 0,954 | 1 | Vẫn điều lệ, cổ phần, các loại chứng khoán khác | Vôn điều lệ, cô phân, các loại chứng khoán khác |
| `SAME_AS` | 0,924 | 1 | Ngưửi nhụ trách quản trị Công ty và Thư ký Công ty | Người phụ trách quản trị Công ty và Thư ký Công ty |
| `POSSIBLY_SAME_AS` | 0,934 | 1 → chờ duyệt | Quy trình xử lý vụ việc chưa xác định người vi phạm | … đã xác định … |
| `POSSIBLY_SAME_AS` | 0,877 | 0,83 | Bộ luật Lao động | Luật Lao Động |
| `POSSIBLY_SAME_AS` | 0,821 | 0,44 | Quyền và nghĩa vụ của HĐQT | Quyền và nghĩa vụ của thành viên HĐQT |

*Bảng 4.15. Ví dụ hợp nhất mờ (đo 22/11, trước bước sửa dấu; sau khi sửa dấu nhiều cặp OCR trở thành cùng một tên).*

Mọi cặp `SAME_AS` đều đúng khi kiểm tra bằng mắt; vùng giữa có cả cặp nên gộp lẫn cặp nên bác bỏ, nên được giao cho người duyệt. Quyết định thủ công lưu với `method = 'manual'` và không bao giờ bị máy ghi đè.

![Hợp nhất mờ trong Neo4j Browser](assets/neo4j/neo4j_hop_nhat_mo.png)

*Hình 4.19. Mười lăm cạnh `SAME_AS` và `POSSIBLY_SAME_AS` với độ giống và mức thuộc.*

![Hợp nhất thực thể nối các nguồn](assets/neo4j/neo4j_g7_hop_nhat_thuc_the.png)

*Hình 4.20. Thực thể đã hợp nhất (SAME_AS, POSSIBLY_SAME_AS) cùng chunk và tài liệu nguồn: 93 nút, 133 cạnh.*

### 4.7.6. Mâu thuẫn dữ kiện

Kho có mười ba con số khác nhau về vốn điều lệ. `extract_claims` tìm câu chứa tên thuộc tính (khớp không dấu), lấy số tiền đứng sau trong 160 ký tự, tạo nút `Claim` nối về đoạn nguồn bằng `ASSERTS`. Nếu cùng đoạn có số cổ phần và mệnh giá thì kiểm tra vốn = số cổ phần × mệnh giá; phép kiểm tra bắt được một lỗi OCR thật ở phụ lục lần 5.1 (số cổ phần bị đọc sai chữ số đầu, cờ `lech_so_co_phan_x_menh_gia`). Các khẳng định được xếp theo năm luật R1–R5 bằng phép so sánh thứ tự từ điển; lý do loại là luật quyết định đầu tiên:

```cypher
// 09_inference.cypher (INFER_CONFLICTS)
MATCH (r:Rule {kind: 'conflict'}) WITH r ORDER BY r.priority
WITH collect(r) AS rules
MATCH (x:Claim)
WITH rules, x, [r IN rules | coalesce(x[r.property], '')] AS rank
ORDER BY x.attribute, rank DESC, x.claim_id
WITH rules, x.attribute AS attribute, collect(x) AS ranked
WITH rules, ranked, head(ranked) AS winner
UNWIND ranked AS x
WITH winner, x, head([r IN rules WHERE r.decisive
       AND coalesce(winner[r.property], '') > coalesce(x[r.property], '')]) AS decided_by
SET x.status = CASE WHEN x.value = winner.value THEN 'accepted'
                    WHEN decided_by IS NULL THEN 'unresolved' ELSE 'superseded' END
WITH winner, x, decided_by WHERE x.value <> winner.value
MERGE (x)-[c:CONFLICTS_WITH]->(winner)
SET c.reason = coalesce(decided_by.id, 'khong_phan_dinh_duoc')
```

| Ngày hiệu lực | Nguồn | Vốn điều lệ (đồng) | Trạng thái | Luật |
| :--- | :--- | ---: | :--- | :--- |
| (không có) | Trang web "Giới thiệu chung" | 28.500.000.000 | superseded | R2 |
| 12/06/2012 | Phụ lục lần 1.2 | 5.025.000.000.000 | superseded | R2 |
| 27/06/2014 | Phụ lục lần 6 | 5.313.263.220.000 | superseded | R2 |
| 28/08/2019 | Phụ lục lần 8.1 | 7.229.246.040.000 | superseded | R2 |
| 05/09/2024 | Phụ lục lần 5.1 | 7.355.531.790.000 | superseded | R2 (cờ lệch) |
| 2025 | Điều lệ 2025 | 10.623.648.220.000 | superseded | R1 |
| 2026 | Điều lệ 2026 | 13.074.049.490.000 | accepted | |

*Bảng 4.16. Một phần các khẳng định về vốn điều lệ và kết quả (đủ 14 khẳng định ở Hình 4.21).*

Giá trị được chọn kiểm tra chéo được: Điều lệ 2026 (trang 8) ghi 1.307.404.949 cổ phần × 10.000 đồng = 13.074.049.490.000 đồng. Dãy giá trị tăng đều theo ngày hiệu lực là bằng chứng độc lập rằng quy tắc ngày hiệu lực đúng. Vì lý do loại là `id` của một nút `Rule`, KB tự giải thích kết luận (Hình 4.22); câu "Vốn điều lệ hiện nay là bao nhiêu?" được tác tử trả lời từ `Claim` đã chấp nhận, kèm trích dẫn và các giá trị cũ (Chương 5).

![Mâu thuẫn vốn điều lệ trong Neo4j Browser](assets/neo4j/neo4j_von_dieu_le.png)

*Hình 4.21. Các khẳng định về vốn điều lệ: nguồn, ngày hiệu lực, giá trị, trạng thái, độ tin cậy và luật đã quyết định.*

![Vì sao các giá trị vốn điều lệ bị loại](assets/neo4j/neo4j_vi_sao_bi_loai.png)

*Hình 4.22. Giải thích kết luận: mỗi giá trị vốn điều lệ bị loại, nguồn, giá trị được chọn và luật đã loại nó.*

![Mâu thuẫn vốn điều lệ dạng đồ thị](assets/neo4j/neo4j_g6_khang_dinh_von.png)

*Hình 4.23. Khẳng định vốn điều lệ: Claim, chunk, tài liệu và cạnh CONFLICTS_WITH: 41 nút, 41 cạnh.*

## 4.8. Luồng RAG kết nối KB và mã nguồn tương ứng

![RAG kết nối KB: IN và OUT](assets/vp/H4_7_rag_noi_kb.png)

*Hình 4.24. Biểu đồ tuần tự RAG nối KB: truy xuất vector và đồ thị, trộn RRF, chấm lại, cổng bằng chứng.*

| Bước | Vị trí trong mã | Việc làm |
| ---: | :--- | :--- |
| 1 | `app/config.py` | Đọc `NEO4J_URI` (`bolt://neo4j:7687`), `NEO4J_USER`, `NEO4J_PASSWORD` (hoặc Docker secret) |
| 2 | `knowledge_graph/service.py` (`get_store`) | Tạo một `Neo4jStore` dùng chung, nạp lược đồ, bản thể, luật |
| 3 | `knowledge_graph/store.py` (`Neo4jStore._run`) | Mở driver Bolt; mọi truy vấn chạy trong một giao dịch |
| 4 | `knowledge_graph/schema.py` | Ánh xạ tên truy vấn sang câu Cypher đọc từ tệp `.cypher` |
| 5 | `rag_service.py` (`RAGService.retrieve_hits`) | Gọi Qdrant và đồ thị song song, trộn RRF, chấm lại |

*Bảng 4.17. Chuỗi kết nối từ cấu hình đến truy vấn Cypher.*

```python
# rag_service.py (retrieve_hits, rút gọn)
vector_hits = self.retriever.search(query=cleaned_query, top_k=candidate_k, document_id=document_id,
                                    query_vector=query_vector, allowed_roles=allowed_roles,
                                    domains=domains, authorities=authorities)
graph_hits = graph_search(cleaned_query, limit=max(settings.GRAPH_SEARCH_LIMIT, top_k * 4),
                          document_id=document_id, query_vector=query_vector,
                          seed_chunk_ids=[h["chunk_id"] for h in vector_hits[: settings.GRAPH_EXPAND_SEEDS]],
                          allowed_roles=allowed_roles, domains=domains, authorities=authorities)
hits = self._fuse_hits(vector_hits, graph_hits, graph_weight=graph_weight)   # RRF
head = reranker.rerank(cleaned_query, hits[: settings.RERANK_CANDIDATES])    # cross-encoder
```

`graph_search` gom tên thực thể từ bốn nguồn (bản thể, tên thực thể có trong KB, thực thể gần nghĩa theo vector, tên đồng nghĩa `SAME_AS`) rồi gọi `GRAPH_CANDIDATES`; truy vấn này áp dụng mọi kết quả xử lý tích hợp ngay trong điều kiện lọc:

```cypher
// 05_retrieval.cypher (GRAPH_CANDIDATES, rút gọn)
MATCH (seed:Entity) WHERE seed.name IN $names
MATCH (seed)-[:RELATES_TO*0..1]-(e:Entity)<-[m:MENTIONS]-(c:Chunk)<-[:HAS_CHUNK]-(d:Document)
MATCH (kb:KnowledgeBase)-[:HAS_DOCUMENT]->(d)
WHERE kb.kb_id IN $kb_ids
  AND coalesce(m.confidence, 1.0) >= $min_confidence             // không chắc chắn
  AND coalesce(d.is_current, true) AND d.duplicate_of IS NULL     // phiên bản, trùng lặp
  AND ($roles IS NULL OR any(role IN coalesce(d.allowed_roles, []) WHERE role IN $roles OR role = '*'))
  AND ($domains IS NULL OR coalesce(d.domain, 'chung') IN $domains)            // tab hỏi đáp
  AND ($authorities IS NULL OR coalesce(d.authority, 'noi_bo_bat_buoc') IN $authorities)
```

Mỗi trích dẫn mang `source_type` và `source_uri`: tài liệu upload mở bằng trình xem PDF có tô vàng, trang web KB2 mở bằng liên kết gốc, PDF của KB1 hiện tên tệp. Khi Neo4j không chạy hoặc câu hỏi không có thực thể, `graph_search` trả rỗng và RAG chạy bằng vector. Đoạn từ đồ thị phải qua cùng cổng bằng chứng như đoạn từ vector.

Truy vết một câu hỏi. `scripts/23_trace_question.py` chạy câu hỏi qua đúng các đối tượng của API với vai trò `EMPLOYEE` và ghi mọi truy vấn Cypher, tham số, hàng trả về (`data/eval/results/trace/trace_question.md`). Với câu "Ngày 10/6/2015 công ty đổi tên thành gì?" (đáp án chỉ có trên một trang KB2): luật `R7_mac_dinh_vector` → Qdrant không có đoạn qua cổng → `R8_thu_lai_mo_rong` → `GRAPH_CANDIDATES` với thực thể ngày `10/6/2015` trả 12 đoạn, đầu là trang "Giới thiệu chung" → trộn RRF (đoạn đúng hạng 61/72) → `select_evidence` giữ đoạn này vì khớp đúng mốc → `R2_tra_loi_xong`; câu trả lời "Ngày 10/6/2015, công ty đổi tên thành 'Công ty Cổ phần Hàng tiêu dùng Masan' [1]". Đóng góp của đồ thị ở câu này là đưa đoạn đúng vào tập ứng viên, không phải thứ hạng.

![Dạng KB output một trang](assets/vp/H4_6_kb_output_mot_trang.png)

*Hình 4.25. Bản ghi KB của một tài liệu dạng đối tượng: KnowledgeBase → Document → Chunk → Entity và các quan hệ.*

Bản ghi này là hợp đồng dữ liệu giữa tầng nạp và tầng RAG: mọi trường cho trích dẫn (`page_start`, `page_end`, `section_path`, `source_uri`) và kiểm soát chất lượng (`content_hash`, `version`, `is_current`, `confidence`) nằm trong cùng một bản ghi.

## 4.9. Cập nhật KB

| Tình huống | Phát hiện | Hành động | Mã nguồn |
| :--- | :--- | :--- | :--- |
| Nguồn mới | Không có `Document` hiện hành cùng `source_uri` | Ghi mới | `pipeline.apply_record` |
| Không đổi | Cùng `source_uri`, cùng `content_hash` | Bỏ qua | `plan_update` |
| Bị sửa | Cùng `source_uri`, khác `content_hash` | Bản cũ `is_current=false`; bản mới `version+1`, `NEW_VERSION_OF` | `SUPERSEDE_DOCUMENT`, `LINK_VERSION` |
| Bị xóa | Có trong KB, không còn trong nguồn | `is_current=false`, giữ lịch sử | `RETIRE_MISSING` |
| Bộ trích xuất đổi | Người vận hành chạy lại | Dựng lại thực thể và cạnh từ đoạn đã lưu, không OCR lại | `13_reindex_graph_entities.py` |
| Bản thể hoặc luật đổi | Sửa `00_ontology.cypher`, `08_rules.cypher` | Nạp lại trong một giao dịch khi khởi động; chạy lại suy diễn | `seed_knowledge`, `maintain` |
| Văn bản đã lưu cần sửa | Ví dụ sửa dấu sau OCR | Sửa `text` tại chỗ, giữ `chunk_id`, lưu bản gốc `text_raw`, nhúng lại đoạn đổi | `29_fix_ocr_text.py` |

*Bảng 4.18. Cơ chế cập nhật KB.*

Hash tính trên văn bản đã trích, nên quét lại một PDF mà nội dung không đổi không tạo phiên bản mới. Mỗi lần nạp ghi một nút `IngestRun` (thêm, bỏ qua, phiên bản mới, bị loại, lỗi). Bốn tình huống đầu đã chạy thật bằng `scripts/19_demo_kb_update.py` trên kho thử `KB_DEMO`: nạp phụ lục lần 2 → `insert`; nạp lại → `skip`; thay bằng phụ lục lần 5.1 → `new_version` (v2 hiện hành, cạnh v2 → v1, truy vấn "Vốn điều lệ" chỉ trả đoạn của v2); xóa tệp và chạy `--prune` → v2 bị loại, lịch sử còn nguyên; bốn nút `IngestRun` ghi đúng (1,0,0,0), (0,1,0,0), (0,0,1,0), (0,0,0,1).

## 4.10. Đánh giá cơ sở tri thức

KB là cấu trúc dữ liệu nên được đánh giá theo sáu nhóm, tính bằng truy vấn trong `06_quality.cypher` hoặc nhãn thủ công:

| Nhóm | Chỉ số | Kết quả |
| :--- | :--- | :--- |
| Quy mô | Số nút, cạnh theo nhãn | 2.723 nút, 10.188 cạnh (Bảng 4.7) |
| Độ phủ | Tỷ lệ đoạn có ít nhất một thực thể | KB1 81,7%, upload 84,4%, web 54,8% (đo 22/11) |
| Toàn vẹn | Đoạn mồ côi, tài liệu rỗng, dẫn chiếu chéo tài liệu, bản cũ vẫn hiện hành | Đều bằng 0 |
| Nhất quán | Bản trùng; cặp hợp nhất / chờ duyệt; dữ kiện chấp nhận / thay thế / chưa phân định | 7; 6 / 6; 18 / 12 / 0 |
| Độ chính xác | Precision trích xuất theo phương pháp | 0,976 (Bảng 4.14) |
| Hữu ích | Tỷ lệ trả lời đúng có và không có KB | Bảng 4.20 |

*Bảng 4.19. Khung và kết quả đánh giá KB (28/11/2026 trừ khi ghi khác).*

Ablation có/không có KB trên 100 câu. Bộ `eval_questions_kb.json` gồm 26 câu gốc và 74 câu sinh từ cấu trúc KB, đoạn đúng biết ngay khi sinh: 30 câu điều khoản của tài liệu upload, 20 câu điều khoản của PDF KB1 (chỉ có trong Neo4j), 15 câu mốc thời gian trên web KB2, 2 câu thuộc tính đơn trị, 15 câu ngoài phạm vi phải từ chối. Chạy không LLM để chỉ so truy xuất và chính sách bằng chứng (`scripts/25_eval_by_group.py`):

| Nhóm câu hỏi | Số câu | Không KB (`flat_rag`) | Chỉ KB (`graph_rag`) | Lai (`hybrid_rag`) | Tác tử |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 26 câu gốc (có đáp án) | 18 | 0,78 / 72% | 0,67 / 39% | 0,89 / 39% | 0,83 / 78% |
| Điều khoản, tài liệu upload | 30 | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% |
| Điều khoản, PDF của KB1 | 20 | 0,00 / 0% | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% |
| Mốc thời gian, web KB2 | 15 | 0,00 / 0% | 0,93 / 100% | 0,93 / 100% | 0,93 / 100% |
| Thuộc tính một giá trị | 2 | 0,50 / 50% | 1,00 / 50% | 0,50 / 50% | 0,00 / 100% |
| Ngoài phạm vi (phải từ chối) | 15 | – / 87% | – / 87% | – / 87% | – / 80% |
| Toàn bộ | 100 | 0,53 / 57% | 0,92 / 86% | 0,95 / 86% | 0,93 / 93% |

*Bảng 4.20. Ablation có/không có KB (28/11/2026). Mỗi ô: Recall@5 / tỷ lệ đạt; đạt là trích dẫn đúng đoạn và đủ dữ kiện, hoặc từ chối đúng câu ngoài phạm vi.*

- KB quyết định ở tri thức chỉ có trong KB: không có KB, 35 câu về PDF KB1 và web KB2 đều trượt; có KB, cả ba cấu hình dùng đồ thị đều đạt 100%. So với lần đo 23/11 (KB1 70%, KB2 0%), mức tăng đến từ chỉ mục toàn văn gấp dấu và chỉ mục vector trên chính các đoạn trong Neo4j, giúp tìm được đoạn không có thực thể nào khớp.
- Tác tử tốt nhất toàn cục (93%) vì chọn chiến lược theo câu hỏi: đọc thẳng dữ kiện đã phân định cho hai câu thuộc tính (cấu hình truy xuất văn bản chỉ đạt một câu).
- Còn lại: 3/15 câu ngoài phạm vi vẫn được trả lời từ đoạn gần chủ đề (từ chối đúng 80%); trong các tab hẹp tỷ lệ này là 100% (Chương 6).

Hạn chế: nhãn do nhóm tự gán, chưa có người gán thứ hai; 74 câu sinh theo mẫu dễ hơn câu tự nhiên; chưa đo độ bao phủ (recall) của trích xuất; bản upload cũ (Điều lệ 2021) chưa bị bản KB1 mới hơn thay thế vì luật chuỗi phiên bản chỉ xét nguồn `pdf` và `web`.

## 4.11. KẾT LUẬN

- T1: pipeline sáu tầng biến PDF quét và văn bản pháp quy thành đoạn có đường dẫn mục và trang; phân đoạn theo cấu trúc không trộn điều khoản (0% so với 32% khi cắt cố định).
- T2: KB là một cơ sở dữ liệu Neo4j ba tầng (dữ liệu, bản thể, luật), viết bằng Cypher trong 10 tệp `.cypher`; lưu ở volume `neo4j_data`, dựng lại được chỉ bằng `cypher-shell`.
- T3, T4: KB khai thác từ 35 PDF, 10 trang web và tài liệu upload; trùng lặp, phiên bản, song ngữ, nhiễu OCR, không chắc chắn, mờ và mâu thuẫn đều được xử lý bằng luật trong KB, mỗi kết luận ghi lại luật đã đưa ra nó.
- T5: RAG nối KB qua chuỗi `get_store` → `Neo4jStore` → truy vấn có tên; truy xuất lai cộng cổng bằng chứng đưa tỷ lệ đạt từ 57% (không KB) lên 93% (tác tử) trên 100 câu.
- T6: cập nhật theo hash nội dung với các tình huống thêm, sửa, xóa, trích xuất lại, sửa văn bản tại chỗ — đã chạy thật trên Neo4j.
- T7: mọi chỉ số toàn vẹn bằng 0, precision trích xuất 0,976.

Chương 5 trình bày cách tác tử khai thác KB và cách các module được nối với nhau bằng mã nguồn.

<!-- PAGEBREAK -->
# CHƯƠNG 5. TÍCH HỢP HỆ THỐNG VÀ TÁC TỬ HỎI ĐÁP CỦA EAKWP

## 5.1. Vấn đề đặt ra và phạm vi giải quyết

Chương 3 chọn mô hình, Chương 4 xây dựng cơ sở tri thức. Chương này ghép chúng thành hệ thống người dùng thật sử dụng được, và trả lời bảy câu hỏi:

| Mã | Vấn đề | Mục |
| :--- | :--- | :--- |
| K1 | React, Java, Python và bốn kho dữ liệu nối với nhau ở đâu, bằng đoạn mã nào? | 5.2 |
| K2 | Ai được hỏi, được xem tài liệu nào; dịch vụ AI không bị gọi trực tiếp từ ngoài thế nào; mở rộng ngang và cân bằng tải ra sao? | 5.3 |
| K3 | Tài liệu nào được phép làm căn cứ trả lời; tài liệu không phải PDF và PDF quét lỗi dấu xử lý thế nào; người dùng hỏi theo lĩnh vực ra sao; hệ thống học từ phản hồi thế nào? | 5.4 |
| K4 | Mỗi câu hỏi nên dùng vector, đồ thị, đọc thẳng dữ kiện trong KB hay từ chối? | 5.5 |
| K5 | Chính sách chọn chiến lược nên viết bằng luật hay học từ dữ liệu? | 5.6 |
| K6 | Chạy nhiều mô hình cùng lúc và thay mô hình không sửa mã | 5.7 |

*Bảng 5.1. Các vấn đề của chương.*

Đánh giá đầu–cuối trên bộ 100 câu và theo từng tab được trình bày ở Chương 6.

## 5.2. Kết nối các module qua mã nguồn

Tám dịch vụ, dữ liệu mỗi dịch vụ sở hữu và giao thức đã trình bày ở Bảng 2.4 và Hình 2.1; tầng, lớp và phương thức ở Bảng 2.21. Mục này chỉ ra đoạn mã thật ở từng mối nối.

### 5.2.1. Giao diện → cổng nghiệp vụ

```typescript
// frontend/src/api/chat.ts (chatApi.ask)
const { data } = await api.post<AskResponse>('/api/ai/chat', {
  query: input.question,
  top_k: 3,
  min_score: 0.25,
  history: input.history?.slice(-4) ?? [],
  ...(input.sessionId ? { session_id: input.sessionId } : {}),   // hội thoại lưu ở máy chủ
  ...(input.scope ? { scope: input.scope } : {}),                // tab hỏi đáp
}, { timeout: AI_TIMEOUT_MS })
```

`api` là thể hiện axios đã gắn JWT vào header `Authorization`. Giao diện không biết ai-service ở đâu và không gửi quyền; tab chỉ là một khóa (`it`, `quy_che`, …).

### 5.2.2. Cổng nghiệp vụ → dịch vụ AI

`AiGatewayController` (`POST /api/ai/chat`) gọi `AiGatewayService.chat`. Trước khi chuyển tiếp, `sanitize` chỉ giữ các trường cho phép và đổi khóa tab thành bộ lọc tài liệu (mục 5.4.3); `forward` áp dụng lần lượt giới hạn tần suất, bộ đệm, gắn quyền, kiểm toán:

```java
// backend/.../ai/AiGatewayService.java (forward, rút gọn)
if (!rateLimiter.allow(email)) {                                   // Redis INCR, cửa sổ 1 phút
    audit(email, role, action, query, documentId, "RATE_LIMITED", null, 0, started);
    throw new ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS, "...");
}
if (cached) {
    var hit = answerCache.get(role, request);                      // câu lặp lại (mục 5.4.4)
    if (hit.isPresent()) { ...; return response; }
}
Map<String, Object> body = new HashMap<>(request);
body.remove("user_roles");                                         // trình duyệt không tự khai quyền
if (!"ADMIN".equals(role)) {
    body.put("user_roles", List.of(role));                         // quyền lấy từ JWT
}
Map<String, Object> response = client.post(path, body);            // -> /api/v1/chat/ask
audit(email, role, action, query, documentId, "OK", model, citations, started, flags(response));
answerCache.put(role, request, response);
```

`client` là `AiGatewayClient`, một `RestClient` trỏ tới `app.ai-service-url` và gửi header `X-Internal-Token`. Mọi lời gọi, kể cả bị chặn hoặc lỗi, được ghi vào `ai_audit_logs` (email, số điện thoại, số CCCD trong câu hỏi bị che bởi `PiiMasker`).

### 5.2.3. Luồng nạp: từ tải lên đến hai chỉ mục

`IngestionService.process` (backend, `@Async`) gọi `AiParseClient` → `POST /api/v1/extract` để lấy văn bản, tọa độ và cấu trúc mục, lưu đoạn vào `document_chunks`, rồi gửi theo lô kèm metadata:

```java
// backend/.../document/AiIngestClient.java (rút gọn)
metadata.put("document_id", document.getId().toString());
metadata.put("version_id", version.getId().toString());
metadata.put("allowed_roles", document.allowedRoleList());
metadata.put("authority", document.getAuthority());       // nhãn quản trị (mục 5.4.1)
metadata.put("domain", document.getDomain());
metadata.put("sensitivity", document.getSensitivity());
metadata.put("file_format", fileFormat(version));         // pdf, docx, xlsx, md, html, txt
item.put("chunk_id", chunk.getChunkId());
client.post().uri("/api/v1/ingest").body(Map.of("chunks", payload)).retrieve().toBodilessEntity();
answerCache.invalidateAll();                              // câu trả lời cũ hết hiệu lực
```

```python
# ai-service/app/api/v1/ingest.py
embedded_chunks = embedder.embed_chunks(raw_chunks)        # E5-Small, 384 chiều (Chương 3)
upserted_count = qdrant.upsert_chunks(embedded_chunks)     # -> Qdrant
graph_synced_count = sync_ingest_chunks(raw_chunks)        # -> Neo4j, cùng chunk_id (Chương 4)
if graph_synced_count:
    enrich_new_entities(embedder)                          # vector cho thực thể mới
```

Đây là điểm nối Chương 3 và Chương 4: cùng một lô đoạn đi vào hai chỉ mục với cùng `chunk_id`, nên trích dẫn từ đồ thị vẫn mở đúng trang tệp gốc.

### 5.2.4. Dịch vụ AI → tác tử → kho dữ liệu

```python
# ai-service/app/api/v1/chat.py (ask_document_question)
answerer = get_agent() if settings.AGENT_ENABLED else rag_service
response = answerer.ask(query=cleaned_query, top_k=payload.top_k, document_id=payload.document_id,
                        min_score=payload.min_score, history=payload.history,
                        allowed_roles=payload.user_roles, domains=payload.domains,
                        authorities=payload.authorities, scope=payload.scope)
```

Tác tử có ba công cụ: `RetrieveTool` gọi `RAGService` (Qdrant + Neo4j + cross-encoder + LLM, mục 4.4 và 4.8), `KBAttributeTool` đọc nút `Claim` đã phân định, và từ chối. `AGENT_ENABLED=false` đưa hệ thống về đường RAG trực tiếp để so sánh.

### 5.2.5. Luồng hỏi đáp đầu–cuối

| Bước | Thành phần | Việc làm | Mã nguồn |
| ---: | :--- | :--- | :--- |
| 1 | Frontend | Gửi câu hỏi, phiên, tab | `api/chat.ts` |
| 2 | Backend | JWT; tab → bộ lọc; giới hạn tần suất; bộ đệm; gắn quyền; dựng ngữ cảnh hội thoại từ máy chủ | `AiGatewayService`, `ChatHistoryService` |
| 3 | AI – kiểm soát đầu vào | Độ dài, lời nhắc chèn lệnh | `guardrails.py` |
| 4 | AI – tác tử | Nhận thức câu hỏi; chọn luật bằng `SELECT_AGENT_RULE` | `agent/perception.py`, `agent/rules.py` |
| 5 | AI – công cụ KB | (hỏi thuộc tính) đọc `Claim` được chấp nhận | `agent/tools.py`, `ATTRIBUTE_VALUES` |
| 6 | AI – RAG | Nhúng câu hỏi; Qdrant và Neo4j có lọc quyền, nhãn; trộn RRF; cross-encoder | `RAGService.retrieve_hits` |
| 7 | AI – RAG | Cổng bằng chứng; chọn nhà cung cấp LLM theo độ mật; sinh và kiểm định | `answer_policy`, `llm_policy`, `RAGService.ask` |
| 8 | AI – tác tử | Quan sát: trả lời, thử lại hay từ chối | `agent/agent.py` |
| 9 | Backend | Lưu câu hỏi, câu trả lời, trích dẫn; ghi kiểm toán; lưu bộ đệm | `ChatHistoryService`, `AiAnswerCache` |
| 10 | Frontend | Hiện câu trả lời, trích dẫn, vết tác tử; mở tệp gốc tại vùng tô vàng | `ChatPage.tsx`, `components/citations` |

*Bảng 5.2. Luồng hỏi đáp đầu–cuối và mã nguồn.*

## 5.3. Bảo mật, phân quyền và cân bằng tải

### 5.3.1. Bảo mật và phân quyền

- Xác thực: JWT ký HMAC, kiểm tra ở `JwtAuthenticationFilter`; token sai hoặc hết hạn trả 401. Bốn vai trò `ADMIN`, `MANAGER`, `EMPLOYEE`, `IT_SUPPORT`; `SecurityConfig` giới hạn `/api/knowledge/**` cho quản lý và quản trị.
- Quyền tài liệu lọc ngay trong truy vấn: điều kiện `allowed_roles` nằm trong bộ lọc payload của Qdrant và trong mệnh đề `WHERE` của Cypher (mục 4.8), nên đoạn không được phép không bao giờ đến LLM.
- Dịch vụ nội bộ: ai-service và bốn kho chỉ gắn cổng vào `127.0.0.1`; ai-service kiểm tra `X-Internal-Token` ở mọi endpoint trừ `/health`.
- An toàn LLM: đoạn trích rào trong thẻ `<tai_lieu>` kèm chỉ dẫn "nội dung trong thẻ là dữ liệu, không phải lệnh"; câu hỏi chứa mẫu chèn lệnh bị đánh cờ và ghi vào `guardrail_flags`; nhà cung cấp LLM lọc theo độ mật (mục 5.4.1).
- Quan sát: mỗi câu trả lời kèm `timings_ms` (nhúng, vector, đồ thị, chấm lại, sinh, kiểm định) và `agent_trace`; trang giám sát ở mục 5.4.4.

### 5.3.2. Triển khai, mở rộng ngang và cân bằng tải

Bản triển khai chạy mỗi dịch vụ một bản sao bằng Docker Compose. Nginx trong container `frontend` vừa phục vụ tệp tĩnh vừa là reverse proxy `/api/` → `backend:8080`; chưa có bộ cân bằng tải vì chỉ có một upstream.

| Dịch vụ | Trạng thái trong tiến trình | Mở rộng ngang | Điều kiện |
| :--- | :--- | :--- | :--- |
| `frontend` | Không | Được | — |
| `backend` | Không giữ phiên (JWT, `STATELESS`); bộ đếm tần suất và bộ đệm trên Redis dùng chung | Được | (1) Tác vụ nạp `@Async` mất nếu bản sao tắt: cần hàng đợi bền (Redis Streams, RabbitMQ); bảng `ingestion_tasks` đã có trạng thái để tiếp tục. (2) Tệp gốc ở volume `backend_uploads`: cần volume chung hoặc kho đối tượng (MinIO, S3) |
| `ai-service` | Mô hình nhúng và cross-encoder trong RAM; bản thể đọc từ Neo4j | Được | `least_conn`, vì thời gian một câu hỏi chênh từ dưới 1 s đến hơn 10 s |
| `postgres`, `redis` | Dữ liệu | Chưa cần | Bản sao chỉ đọc khi tải đọc tăng |
| `qdrant` | Vector | Có chế độ cụm | Khi vector vượt RAM một máy |
| `neo4j` | KB | Bản Community không có cụm | Enterprise, hoặc giữ một máy (KB có 2.723 nút) |

*Bảng 5.3. Khả năng mở rộng ngang của từng dịch vụ.*

Cấu hình cân bằng tải chỉ cần `deploy.replicas` trong Compose và một nhóm upstream trong Nginx; Docker DNS trả mọi bản sao của một tên dịch vụ:

```nginx
upstream backend_pool { server backend:8080; keepalive 32; }
upstream ai_pool      { least_conn; server ai-service:8001; }
location /api/ { proxy_pass http://backend_pool; }
```

Cấu hình này chưa chạy với nhiều bản sao; hai điều kiện của backend là việc phải làm trước (mục 5.8).

## 5.4. Quản trị tài liệu và vận hành AI

Chín chức năng bổ sung ở Bảng 2.6 dùng lại các tầng và kho đã thiết kế. Mỗi chức năng được ghi bằng một ADR trong `docs/engineering/adr/`.

| Mục | Gói (backend / ai-service / frontend) | Lớp, tệp chính | Bảng, khóa | ADR |
| :--- | :--- | :--- | :--- | :--- |
| 5.4.1 | `document` / `llm_policy` / `pages` | `DocumentLabels`, `DocumentReviewService`, `DocumentReviewController`; `llm_policy.py`; `ReviewQueuePage` | `documents` (V7), `document_versions.review_status` | 0003, 0004, 0010 |
| 5.4.2 | `document` / `office_parser`, `ocr_correction` / `lib` | `DocumentFormats`; `office_parser.py`, `ocr_correction.py`, `29_fix_ocr_text.py`; `documentFormats.ts` | `Chunk.text_raw` | 0006 |
| 5.4.3 | `ai` / `chat_scopes` / `pages` | `ChatScope`, `AiGatewayService.sanitize`, `scopes`; `chat_scopes.py`, `SCOPE_COUNTS`; `ChatPage` | `chat_sessions.scope` (V10) | 0009 |
| 5.4.4 | `chat`, `ai` / — / `pages` | `ChatHistoryService`, `AiAnswerCache`, `AiMonitoringService`, `QaSuggestionService`; `SuggestionQueuePage`, `AiMonitoringPage` | `chat_sessions`, `chat_messages`, `chat_citations` (V8), `qa_suggestions` (V9); Redis `ai:answers:*` | 0005, 0007, 0008 |

*Bảng 5.4. Gói, lớp, bảng dữ liệu của các chức năng bổ sung.*

### 5.4.1. Nhãn, duyệt bốn mắt, vòng đời và chính sách LLM

Nhãn. Mỗi tài liệu mang ba nhãn (migration `V7__document_governance.sql`, ràng buộc `CHECK`), cùng đi theo đoạn sang Qdrant và Neo4j:

| Nhãn | Giá trị | Dùng để |
| :--- | :--- | :--- |
| `authority` (mức ràng buộc) | `noi_bo_bat_buoc` (quy chế, chính sách), `noi_bo_huong_dan` (hướng dẫn), `tham_khao_ngoai` (chuẩn, sổ tay, luật, trang công khai) | Luật nội bộ trước (mục 4.4); tab Quy chế, Tham khảo; cảnh báo "không phải quy định công ty" |
| `domain` (lĩnh vực) | `nhan_su`, `quan_tri`, `cong_nghe_thong_tin`, `kinh_doanh_marketing`, `tai_chinh_ke_toan`, `van_hanh`, `phap_che`, `chung` | Tab Nhân sự, IT, Marketing |
| `sensitivity` (độ mật) | `mat`, `noi_bo`, `cong_khai` | Nhà cung cấp LLM nào được đọc đoạn |

*Bảng 5.5. Ba nhãn quản trị tài liệu.*

Duyệt bốn mắt. Phiên bản mới được trích xuất và phân đoạn nhưng ở trạng thái `PENDING_REVIEW` và chưa vào Qdrant, Neo4j. Quản lý hoặc quản trị viên khác người tải lên duyệt thì mới nạp; từ chối phải ghi lý do:

```java
// backend/.../document/DocumentReviewService.java (approve, rút gọn)
requireReviewer();                                              // MANAGER hoặc ADMIN
DocumentVersionEntity version = pendingVersion(versionId);      // PENDING_REVIEW và đã xử lý xong
if (!allowSelfReview && currentUser.fullName().equals(version.getCreatedBy())) {
    throw new ResponseStatusException(HttpStatus.FORBIDDEN,
        "Người tải lên không tự duyệt được phiên bản của mình; cần một người duyệt khác.");
}
version.setReviewStatus(DocumentLabels.REVIEW_APPROVED);
version.setReviewedBy(currentUser.fullName());
IngestionTaskEntity task = createTask(document.getId(), version.getId(), "Đã duyệt, chờ đưa vào trợ lý AI.");
ingestionService.publish(task.getId());                         // bước 4: nhúng và lập chỉ mục
```

Phía truy xuất có thêm một chốt (ADR 0010): điểm Qdrant không có `document_code`, tức không nạp qua backend nên không qua duyệt, bị loại bằng điều kiện `must_not IsEmptyCondition("document_code")`. Chốt này phát hiện được nhờ một lần đo: 152 điểm mồ côi của một lần nạp thử cũ chiếm chỗ đoạn của tài liệu đã duyệt.

Vòng đời. Mỗi tài liệu có người phụ trách (`owner_email`) và ngày rà soát (`next_review_date`, mặc định 12 tháng). "Cho hết hiệu lực" (`retire`) xóa đoạn khỏi hai chỉ mục nhưng giữ bản ghi, phiên bản và lịch sử; "Khôi phục" nạp lại phiên bản đã duyệt.

Chính sách LLM theo độ mật (ADR 0004). Trước khi gửi đoạn cho LLM, `llm_policy` lấy nhãn nghiêm nhất trong các đoạn (đoạn thiếu nhãn tính là `noi_bo`) và chỉ giữ các mục của chuỗi LLM mà nhãn đó cho phép:

```text
LLM_ALLOWED_PROVIDERS = mat=local;noi_bo=local,groq,gemini,anthropic,openai;cong_khai=*
```

Tài liệu mật chỉ được mô hình cục bộ (Ollama) đọc; không có mô hình cục bộ thì trả trích đoạn nguyên văn, văn bản không rời máy chủ. Gói miễn phí có thể giữ lời nhắc (OpenRouter) và nhà cung cấp chưa đánh giá chuyển dữ liệu ra nước ngoài (DeepSeek) chỉ đọc tài liệu công khai.

![Hàng đợi duyệt tài liệu](assets/ui/15_hang_doi_duyet.png)

*Hình 5.1. Màn hình duyệt tài liệu: phiên bản chờ duyệt, nhãn, nội dung đã trích, người tải lên (ảnh chụp lúc hàng đợi trống).*

![Chi tiết tài liệu với nhãn và vòng đời](assets/ui/18_chi_tiet_tai_lieu.png)

*Hình 5.2. Chi tiết tài liệu: ba nhãn, người phụ trách, hạn rà soát, nút sửa nhãn và cho hết hiệu lực; danh sách đoạn đã nạp.*

### 5.4.2. Nhiều định dạng tệp và sửa lỗi dấu sau OCR

Định dạng. Ngoài PDF, hệ thống nhận DOCX, XLSX, Markdown, HTML và TXT. Backend kiểm tra cả phần mở rộng lẫn chữ ký đầu tệp (`DocumentFormats`); ai-service đọc theo cấu trúc sẵn có thay vì OCR:

| Định dạng | Cách đọc (`office_parser.py`) | "Trang" của trích dẫn |
| :--- | :--- | :--- |
| DOCX | XML trong gói zip; cấp tiêu đề lấy từ style `Heading N` hoặc đoạn ngắn in đậm; bảng thành dòng "cột: giá trị" | "Tệp DOCX" |
| XLSX | Mỗi sheet một trang; dòng đầu là tên cột | "Sheet N" |
| Markdown, HTML | Tiêu đề `#`, `<h1>`–`<h6>` thành mục; bỏ script, style | "Tệp MD/HTML" |
| TXT | Nhận UTF-8 và cp1258, chuẩn hóa NFC; từ chối tệp chứa byte nhị phân | "Tệp TXT" |

*Bảng 5.6. Đọc tài liệu không phải PDF.*

Tệp không phải PDF không có trình xem tô vàng: trích dẫn hiện đoạn văn và nút tải tệp gốc; tệp tải về được gửi dạng `attachment` với `Content-Security-Policy: sandbox` và `X-Content-Type-Options: nosniff`, nên HTML độc hại không chạy trong trình duyệt.

Sửa lỗi dấu sau OCR. Tesseract `vie` hay mất hoặc đổi dấu chồng; đo trên KB, dạng sai "cô đông" xuất hiện nhiều hơn dạng đúng "cổ đông". Sửa từng từ không được vì "cô", "quyên" là từ thật; `ocr_correction.py` sửa theo cụm (33 luật) mà dạng sai không xuất hiện trong văn bản doanh nghiệp, và chỉ đổi dấu:

```python
# ai-service/app/ocr_correction.py
PHRASES = (
    ("cô đông", "cổ đông"), ("cô phần", "cổ phần"), ("cô tức", "cổ tức"),
    ("tông giám đốc", "tổng giám đốc"), ("quyên và nghĩa vụ", "quyền và nghĩa vụ"),
    ("thâm quyên", "thẩm quyền"), ("ủy quyên", "ủy quyền"), ("điêu lệ", "điều lệ"), ...
)
```

Mỗi phép thay giữ nguyên số âm tiết và độ dài từng âm tiết, nên áp được lên cả hộp tọa độ từ của OCR và vùng tô vàng vẫn khớp; chữ hoa được chép theo từng chữ ("Cô Đông" → "Cổ Đông"). Áp dụng khi nạp mới (`document_parser.py`) và cho dữ liệu đã có bằng `scripts/29_fix_ocr_text.py`: 3.284 từ được sửa trong 705 đoạn Neo4j, bản gốc giữ ở `Chunk.text_raw`, đoạn đổi được nhúng lại.

### 5.4.3. Sáu tab hỏi đáp

Người dùng hỏi theo lĩnh vực: Chung, Quy chế – Quy định, Nhân sự, IT, Marketing – Kinh doanh, Tham khảo bên ngoài. Hai loại nhãn gặp nhau ở đây: tab Quy chế và Tham khảo chọn theo mức ràng buộc, ba tab còn lại theo lĩnh vực, nên một chính sách an ninh thông tin bắt buộc thấy được ở cả tab Quy chế lẫn IT. Định nghĩa tab nằm ở một chỗ duy nhất, phía backend; trình duyệt chỉ gửi khóa:

```java
// backend/.../ai/ChatScope.java
CHUNG("chung", "Chung", List.of(), List.of()),
QUY_CHE("quy_che", "Quy chế – Quy định", List.of(), List.of("noi_bo_bat_buoc")),
NHAN_SU("nhan_su", "Nhân sự", List.of("nhan_su"), List.of()),
IT("it", "IT", List.of("cong_nghe_thong_tin"), List.of()),
MARKETING("marketing", "Marketing – Kinh doanh", List.of("kinh_doanh_marketing"), List.of()),
THAM_KHAO("tham_khao", "Tham khảo bên ngoài", List.of(), List.of("tham_khao_ngoai"));
```

`AiGatewayService.sanitize` đổi khóa thành `domains`/`authorities`, ai-service đưa chúng vào bộ lọc Qdrant và `GRAPH_CANDIDATES`, nên câu trả lời ở tab IT không thể trích một quy chế nhân sự. Khóa tab còn chọn cách viết câu trả lời (`chat_scopes.py`): tab IT trình bày các bước đánh số đúng thứ tự tài liệu; tab Tham khảo bắt buộc mở đầu "Theo tài liệu tham khảo bên ngoài (không phải quy định của công ty)". Tab không có tài liệu nào người dùng được đọc bị ẩn (`GET /api/ai/scopes`, đếm bằng `SCOPE_COUNTS` trong Neo4j). Một cuộc trò chuyện giữ tab của nó (`chat_sessions.scope`, V10); đổi tab mở cuộc trò chuyện mới, để ngữ cảnh hội thoại không trộn phạm vi.

![Tab IT](assets/ui/13_tab_it.png)

*Hình 5.3. Tab IT: câu trả lời dạng các bước đánh số, trích từ hướng dẫn plugin ký số; nguồn là tài liệu tham khảo nên có cảnh báo.*

![Tab Tham khảo bên ngoài](assets/ui/14_tab_tham_khao.png)

*Hình 5.4. Tab Tham khảo bên ngoài (tài khoản nhân viên): câu trả lời từ Luật Bảo vệ quyền lợi người tiêu dùng 2023, cảnh báo ở đầu câu trả lời và ở khung nguồn; lịch sử hội thoại gắn nhãn tab.*

### 5.4.4. Lịch sử hội thoại, bộ đệm, giám sát và vòng phản hồi

Lịch sử phía máy chủ (ADR 0005, V8). Mỗi câu hỏi, câu trả lời và từng đoạn đã trích (kèm phiên bản tài liệu tại thời điểm trả lời) được lưu trong `chat_sessions`, `chat_messages`, `chat_citations`. Khi người dùng hỏi tiếp, `ChatHistoryService` dựng lại ngữ cảnh từ cơ sở dữ liệu thay vì tin lịch sử do trình duyệt gửi. Người dùng chỉ đọc, đánh giá, xóa hội thoại của chính mình.

Bộ đệm câu trả lời (ADR 0007). Chỉ phục vụ câu hỏi lặp lại đúng nguyên văn sau khi chuẩn hóa (chữ thường, NFC, khoảng trắng, dấu câu cuối), vì hai câu khác một từ ("nghỉ phép" / "nghỉ ốm") cần hai câu trả lời khác nhau. Khóa chứa mọi thứ câu trả lời phụ thuộc:

```java
// backend/.../ai/AiAnswerCache.java (key)
String version = Optional.ofNullable(redis.opsForValue().get(VERSION_KEY)).orElse("0");
String material = version + "\n" + role + "\n" + normalize(String.valueOf(request.get("query")))
        + "\n" + scope;                           // top_k, document_id, domains, authorities, scope
return PREFIX + sha256(material);                 // ai:answers:<sha256>
```

Mỗi lần nạp, xóa, cho hết hiệu lực tài liệu, `AiIngestClient` tăng `ai:answers:version` (`INCR`), nên mọi khóa cũ tự mất hiệu lực mà không phải quét Redis. Chỉ lưu câu hỏi đứng một mình (không có lượt trước), có trích dẫn, không bị đánh cờ; Redis lỗi chỉ làm tắt bộ đệm.

Giám sát (`GET /api/ai/monitoring`, quản trị viên). Số câu hỏi, tỷ lệ từ chối, độ trễ trung bình và p95, lượt trả từ bộ đệm, lỗi dịch vụ, lượt bị đánh cờ, số 👍/👎; danh sách câu chưa trả lời được (gợi ý tài liệu cần bổ sung) và tài liệu được trích nhiều nhất.

Vòng phản hồi có người duyệt (ADR 0008, V9). Câu trả lời được 👍 thành một đề xuất (câu hỏi và câu trả lời đã che dữ liệu cá nhân, các đoạn đã trích). Người duyệt — quản lý hoặc quản trị, không phải người hỏi — nhận đề xuất thành câu hỏi kiểm thử với đáp án vàng là các đoạn đó, hoặc loại. Câu đã nhận được xuất theo đúng định dạng bộ đánh giá (`GET /api/knowledge/suggestions/export`). Đề xuất chỉ dùng để kiểm thử trợ lý, không bao giờ được trích dẫn như tri thức, nên phản hồi sai không thể đầu độc KB.

![Hàng đợi đề xuất từ người dùng](assets/ui/16_hang_doi_goi_y.png)

*Hình 5.5. Đề xuất từ người dùng: câu trả lời được nhân viên đánh giá 👍 (Hình 5.4) chờ quản trị viên nhận làm câu hỏi kiểm thử.*

![Giám sát AI](assets/ui/17_giam_sat_ai.png)

*Hình 5.6. Giám sát AI trong 7 ngày: tỷ lệ từ chối, độ trễ, bộ đệm, lỗi, cờ an toàn, đánh giá, câu chưa trả lời được và tài liệu được trích nhiều nhất. p95 74 s của cửa sổ 7 ngày phần lớn đến từ 23–26/11, trước khi đổi thứ tự chuỗi LLM (p95 khi đó khoảng 180 s); riêng ngày 28/11: trung vị 3,6 s, p95 5,8 s (mục 6.3.4).*

## 5.5. Tác tử hỏi đáp dựa trên luật

### 5.5.1. Vì sao cần tác tử

Đường RAG ở Chương 4 chạy cùng một chuỗi bước cho mọi câu hỏi, nhưng câu hỏi khác nhau cần cách khác nhau: "Vốn điều lệ hiện nay là bao nhiêu?" có 13 giá trị trong kho và KB đã biết giá trị hiện hành (mục 4.7.6), nên nên đọc thẳng `Claim`; câu nêu "Điều N" cần đồ thị dẫn chiếu; khi vector bị cổng bằng chứng từ chối, thử lại bằng truy xuất lai có thể tìm được đoạn qua quan hệ đồ thị. Tác tử là thành phần nhận thức môi trường, chọn hành động theo chính sách và quan sát kết quả để quyết định bước tiếp [Russell & Norvig]; ở đây môi trường là câu hỏi và KB, hành động là công cụ truy xuất, chính sách là bảng luật.

### 5.5.2. Kiến trúc tác tử

| Thành phần | Tệp | Vai trò |
| :--- | :--- | :--- |
| Nhận thức | `agent/perception.py` | Câu hỏi → quan sát: dạng câu (đếm, thời gian, có/không, liệt kê, điều khoản), số Điều, thuộc tính một giá trị, thực thể KB |
| Chính sách | `08_rules.cypher` (`AgentRule`), `09_inference.cypher` (`SELECT_AGENT_RULE`), `agent/rules.py` | 9 luật IF–THEN có ưu tiên, lưu trong KB; Python gửi quan sát và nhận luật |
| Công cụ | `agent/tools.py` | `kb_attribute`, `retrieve:flat_rag`, `retrieve:hybrid_rag`, `refuse` |
| Vòng lặp | `agent/agent.py` | Nhận thức → chọn luật → hành động → quan sát, tối đa 4 bước, ghi `agent_trace` |

*Bảng 5.7. Thành phần của tác tử.*

![Kiến trúc tác tử hỏi đáp](assets/vp/H5_1_kien_truc_tac_tu.png)

*Hình 5.7. Kiến trúc tác tử: nhận thức, chính sách, vòng lặp và bốn công cụ.*

Nhận thức không dùng mô hình học máy mà dùng lại bộ trích thực thể và bản thể của KB, nên tác tử "nhìn" câu hỏi bằng cùng từ vựng với đồ thị:

```python
# ai-service/app/agent/perception.py (perceive, rút gọn)
for shape, pattern in _SHAPES:                               # đếm / thời gian / có-không / liệt kê
    if re.search(pattern, folded):
        observation.shape = shape
        break
article = re.search(r"\bdieu\s+(\d{1,3})\b", folded)          # "Điều 15" -> "15"
for attribute in ontology.get().attributes:                  # nút Attribute của bản thể
    if fold_text(attribute["phrase"]) in folded and any(cue in folded for cue in _VALUE_CUES):
        observation.attribute = attribute["name"]            # "vốn điều lệ ... bao nhiêu"
observation.entities = [e["name"] for e in extract_entities(question)
                        if e["type"] not in local_entity_types()]
```

### 5.5.3. Bảng luật trong KB

Luật là nút `AgentRule` viết trong `08_rules.cypher`; mỗi điều kiện là một thuộc tính, thuộc tính vắng nghĩa là không xét. Mỗi bước, tác tử gửi quan sát và trạng thái làm tham số; truy vấn trả luật có `priority` nhỏ nhất mà mọi điều kiện đều đúng:

```cypher
// 09_inference.cypher (SELECT_AGENT_RULE, rút gọn)
MATCH (r:AgentRule)
WHERE (r.max_content_words IS NULL OR $obs.content_words <= r.max_content_words)
  AND (r.needs_attribute IS NULL OR r.needs_attribute = ($obs.attribute IS NOT NULL))
  AND (r.needs_article IS NULL OR r.needs_article = ($obs.article IS NOT NULL))
  AND (r.needs_graph IS NULL OR r.needs_graph = $state.graph_available)
  AND (r.flag IS NULL OR r.flag IN $flags)
  AND (r.last_answered IS NULL OR r.last_answered = $state.last_answered)
  AND (r.not_tried IS NULL OR NOT r.not_tried IN $state.tried)
RETURN r.id AS id, r.priority AS priority, r.action AS action
ORDER BY r.priority LIMIT 1;
```

| Ưu tiên | Luật | NẾU | THÌ |
| ---: | :--- | :--- | :--- |
| 1 | R1_cau_hoi_rong | Dưới 2 từ có nghĩa | từ chối |
| 2 | R2_tra_loi_xong | Lần truy xuất trước đã qua cổng bằng chứng | trả lời |
| 3 | R3_thuoc_tinh_mot_gia_tri | Hỏi giá trị thuộc tính một giá trị, đồ thị khả dụng, chưa tra | `kb_attribute` |
| 4 | R4_thuoc_tinh_da_co | KB có giá trị được chấp nhận | trả lời |
| 5 | R5_dan_chieu_dieu_khoan | Câu nêu "Điều N", đồ thị khả dụng | `retrieve:hybrid_rag` |
| 6 | R6_co_thuc_the_trong_kb | Có thực thể KB, cờ `AGENT_ENTITY_HYBRID` bật (mặc định tắt, mục 5.6) | `retrieve:hybrid_rag` |
| 7 | R7_mac_dinh_vector | Chưa thử công cụ nào | `retrieve:flat_rag` |
| 8 | R8_thu_lai_mo_rong | Lần trước bị cổng từ chối, chưa thử truy xuất lai | `retrieve:hybrid_rag` |
| 9 | R9_tu_choi | Mọi trường hợp còn lại | từ chối |

*Bảng 5.8. Chính sách của tác tử (sinh từ KB qua `GET /api/v1/chat/agent/rules`).*

![Luật của tác tử trong Neo4j Browser](assets/neo4j/neo4j_luat_tac_tu.png)

*Hình 5.8. Chín nút `AgentRule` trong Neo4j Browser: ưu tiên, điều kiện IF và hành động THEN.*

Khi Neo4j không chạy, cùng bảng luật được đọc từ tệp `08_rules.cypher` và đánh giá bằng `holds()`, bản sao từng điều kiện của truy vấn; kiểm thử so hai đường trên 400 tổ hợp quan sát ngẫu nhiên và cả 400 cho cùng luật. Hai tính chất khác được kiểm thử tự động: bảng luật kết thúc bằng luật bắt-tất-cả nên tác tử luôn dừng; khi Neo4j không khả dụng, tác tử không chọn công cụ cần đồ thị.

### 5.5.4. Vòng lặp và ghi vết

![Vòng lặp của tác tử](assets/vp/H5_2_vong_lap_tac_tu.png)

*Hình 5.9. Vòng lặp nhận thức – chọn luật – hành động – quan sát.*

```python
# ai-service/app/agent/agent.py (vòng lặp chính, rút gọn)
while state.steps < MAX_STEPS:
    state.steps += 1
    rule = match(observation, state, store=rule_store)     # SELECT_AGENT_RULE trên KB
    if rule.action in ("respond", "refuse"):
        break
    if rule.action == "kb_attribute":
        response = self.kb_attribute(observation.attribute, query, kwargs.get("allowed_roles"))
        state.attribute_found = response is not None
    elif rule.action.startswith("retrieve:"):
        response = self.retrieve(query, rule.action.split(":", 1)[1], **kwargs)
        state.last_answered = bool(response.citations)       # quan sát kết quả
```

Mỗi bước được ghi vào `AskResponse.agent_trace` và hiện dưới câu trả lời ("Cách hệ thống xử lý"). Ba vết điển hình:

| Câu hỏi | Chuỗi luật | Diễn giải |
| :--- | :--- | :--- |
| "Vốn điều lệ hiện nay của công ty là bao nhiêu?" | `R3_thuoc_tinh_mot_gia_tri` → `R4_thuoc_tinh_da_co` | Không truy xuất văn bản; đọc `Claim` được chấp nhận: 13.074.049.490.000 đồng theo Điều lệ 2026, kèm giá trị cũ đã bị thay thế |
| "Ngày 10/6/2015 công ty đổi tên thành gì?" | `R7_mac_dinh_vector` → `R8_thu_lai_mo_rong` → `R2_tra_loi_xong` | Qdrant không có đoạn qua cổng; truy xuất lai tìm trang web KB2 qua thực thể ngày (mục 4.8) |
| "Giá vàng hôm nay là bao nhiêu?" | `R7_mac_dinh_vector` → `R8_thu_lai_mo_rong` → `R9_tu_choi` | Cả hai lần đều bị cổng từ chối; tác tử từ chối thay vì đoán |

*Bảng 5.9. Vết xử lý của ba câu hỏi.*

Trên bộ 100 câu của Chương 6 (chạy không LLM, 28/11/2026), tác tử đi theo các chuỗi luật:

| Chuỗi luật | Số câu | Nhóm câu hỏi chủ yếu |
| :--- | ---: | :--- |
| `R5_dan_chieu_dieu_khoan → R2_tra_loi_xong` | 51 | 50 câu điều khoản (upload, KB1) và 1 câu gốc |
| `R7_mac_dinh_vector → R2_tra_loi_xong` | 17 | 15 câu gốc; 2 câu ngoài phạm vi bị trả lời nhầm |
| `R7_mac_dinh_vector → R8_thu_lai_mo_rong → R2_tra_loi_xong` | 17 | 15 câu web KB2 (chỉ đồ thị tìm được); 1 câu gốc; 1 câu ngoài phạm vi |
| `R7_mac_dinh_vector → R8_thu_lai_mo_rong → R9_tu_choi` | 13 | 12 câu ngoài phạm vi; 1 câu gốc |
| `R3_thuoc_tinh_mot_gia_tri → R4_thuoc_tinh_da_co` | 2 | 2 câu thuộc tính một giá trị |

*Bảng 5.10. Chuỗi luật của tác tử trên 100 câu (trung vị 1,1 s mỗi câu khi không gọi LLM).*

Luật R8 là luật "đắt giá" nhất: 15/15 câu mà đáp án chỉ có trên web KB2 được trả lời nhờ lần thử lại bằng truy xuất lai, đổi lại 1 câu ngoài phạm vi cũng tìm được đoạn vượt cổng ở lần thử lại.

## 5.6. Học chính sách bằng học tăng cường

Luật R5–R8 do con người viết. Câu hỏi K5: nếu để hệ thống tự học nên dùng chiến lược nào cho loại câu hỏi nào, kết quả có tốt hơn? Bài toán được mô hình hóa thành contextual multi-armed bandit, dạng đơn giản nhất của học tăng cường (một quyết định mỗi câu hỏi):

- Ngữ cảnh $x$: dạng câu hỏi, có thực thể KB hay không, có số Điều hay không (do bước nhận thức sinh ra).
- Hành động $a \in \{\text{flat\_rag}, \text{graph\_rag}, \text{hybrid\_rag}\}$.
- Phần thưởng $r = \mathbb{1}[\text{đạt}] - \lambda t$, $t$ là độ trễ (giây), $\lambda = 0{,}02$, để không chọn chiến lược đắt khi chiến lược rẻ cho kết quả như nhau.

> Công thức 5.1. $a_t = \arg\max_a \left[\bar r_{x,a} + \sqrt{\dfrac{2\ln n_x}{n_{x,a}}}\right]$

Đây là quy tắc UCB1: số hạng đầu khai thác nhánh tốt đã biết, số hạng sau khám phá nhánh ít được chọn. Phần thưởng lấy từ lần chạy thật trên bộ 26 câu gốc (mỗi câu đã được trả lời bằng cả ba chiến lược, 15/11/2026); UCB1 học qua 200 lượt phát lại, đánh giá leave-one-out để không nhìn trộm đáp án (`scripts/20_bandit_policy.py`).

| Chính sách | Phần thưởng trung bình |
| :--- | ---: |
| Luôn dùng vector | 0,595 |
| Luôn dùng đồ thị | 0,458 |
| Luôn dùng truy xuất lai | 0,599 |
| Tác tử luật | 0,618 |
| Bandit UCB1, leave-one-out | 0,432 |
| Cận trên: biết trước nhánh tốt nhất | 0,749 |

*Bảng 5.11. Phần thưởng của các chính sách (26 câu, 200 lượt học).*

Tác tử luật cao nhất trong các chính sách thực tế. Bandit chỉ đạt 0,432 vì dữ liệu quá ít: 26 câu chia vào 11 ngữ cảnh, nhiều ngữ cảnh chỉ 1–2 câu, bỏ một câu ra để chấm thì ngữ cảnh gần như không còn dữ liệu học. Dù vậy bandit đã giúp sửa luật: nó cho thấy câu có thực thể không được lợi rõ từ truy xuất lai; bật R6 cho tỷ lệ đạt 69,2%, tắt cho 73,1%, nên R6 được giữ nhưng tắt mặc định. Khoảng cách tới cận trên (0,749) là dư địa khi có phản hồi thật: các câu hỏi được 👍 và người duyệt chấp nhận (mục 5.4.4) chính là dữ liệu có nhãn cho chính sách học.

## 5.7. Triển khai nhiều mô hình

Mô hình ở cả ba tầng chọn bằng biến môi trường, không sửa mã:

| Tầng | Đang dùng | Đã đo hoặc dự phòng | Biến cấu hình |
| :--- | :--- | :--- | :--- |
| Nhúng | `intfloat/multilingual-e5-small` | E5-Base, BKAI bi-encoder, MiniLM-L12 (Chương 3) | `EMBEDDING_MODEL`, `EMBEDDING_QUERY_PREFIX` |
| Chấm lại | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | Tắt chấm lại (Chương 3) | `RERANKER_MODEL`, `RERANK_GATE` |
| Sinh | Chuỗi dự phòng Groq → Gemini → OpenRouter → DeepSeek → Claude | Ollama cục bộ cho tài liệu mật; trích đoạn không LLM | `LLM_CHAIN`, `LLM_ALLOWED_PROVIDERS` |

*Bảng 5.12. Các mô hình được triển khai và cách thay thế.*

Gói miễn phí giới hạn số yêu cầu mỗi ngày cho từng model (Gemini: 20), mỗi câu hỏi dùng 2 yêu cầu (sinh, kiểm định), nên một model chỉ đủ khoảng 10 câu mỗi ngày. Chuỗi `LLM_CHAIN` cộng dồn hạn mức của nhiều model và nhà cung cấp:

```python
# ai-service/app/rag_service.py (ask): chỉ giữ nhà cung cấp mà độ mật cho phép (mục 5.4.1)
sensitivity = llm_policy.strictest(_label(hit, "sensitivity") for hit in selected_hits)
allowed_llm = llm_policy.restrict(llm, sensitivity)

# ai-service/app/llm_client.py (chat_completion, rút gọn)
for member in llm.members:
    if _is_resting(member):                        # vừa lỗi, đang nghỉ
        continue
    try:
        return _call_one(member, messages, temperature, limit)
    except Exception as exc:                       # 429, 5xx, hết giờ, rỗng, từ chối
        last_error = exc
        _rest(member, exc)                         # nghỉ LLM_COOLDOWN_S; hết hạn mức ngày: >= 1 giờ
raise last_error                                   # -> RAGService.ask trả trích đoạn có trích dẫn
```

Các nhà cung cấp dùng giao thức tương thích OpenAI; riêng Claude đi qua SDK `anthropic` (`llm_anthropic.py`) vì lời nhắc hệ thống ở trường riêng, model mới không nhận `temperature` và lời từ chối an toàn trả về `stop_reason = "refusal"` thay vì lỗi HTTP. Claude đứng cuối chuỗi vì tính tiền theo token. Mỗi câu trả lời ghi model đã thực sự trả lời (`model_used`) và token của mọi lần gọi (`llm_usage`). Đo trên hệ thống thật (23/11/2026, 4 câu): trung bình 2 lần gọi, khoảng 790 token vào, 70 token ra mỗi câu hỏi; nạp tài liệu không gọi LLM. Khi không còn LLM nào dùng được, hoặc bộ kiểm định không xác nhận câu trả lời, hệ thống trả trích đoạn nguyên văn có trích dẫn.

## 5.8. Hạn chế và hướng phát triển

- Tác tử đơn, luật viết tay: hướng phát triển là hệ đa tác tử (truy xuất, kiểm định, cập nhật KB) giao tiếp qua hàng đợi; khi có đủ phản hồi thật, để chính sách học ghi đè `priority` của R5–R8 trong KB, giữ R1, R9 làm ràng buộc cứng.
- Chưa mở rộng ngang: cần hàng đợi bền cho tác vụ nạp và kho tệp dùng chung trước khi đặt backend, ai-service sau bộ cân bằng tải.
- Bộ đệm chỉ khớp nguyên văn: bộ đệm theo nghĩa cần một ngưỡng tương đồng đủ chặt để "nghỉ phép" không trả lời thay "nghỉ ốm"; chưa có dữ liệu để đặt ngưỡng đó.
- Sửa dấu theo danh sách cụm: chỉ sửa được lỗi đã thấy; hướng tiếp theo là mô hình sửa chính tả tiếng Việt kiểm chứng bằng hộp tọa độ.

## 5.9. KẾT LUẬN

- K1: mỗi mối nối giữa frontend, backend, ai-service và bốn kho được chỉ ra bằng mã thật; cùng một `chunk_id` xuyên PostgreSQL, Qdrant và Neo4j.
- K2: backend là cổng duy nhất, tự gắn quyền từ JWT; quyền lọc ngay trong truy vấn Qdrant và Cypher; ai-service chỉ nhận yêu cầu có `X-Internal-Token`; backend và ai-service không giữ phiên nên mở rộng ngang được sau Nginx với hai điều kiện đã nêu.
- K3: chỉ tài liệu đã được người khác duyệt mới làm căn cứ; nhãn quản trị quyết định tab, thứ tự ưu tiên nội bộ – tham khảo và nhà cung cấp LLM; sáu định dạng tệp; 3.284 lỗi dấu OCR được sửa; lịch sử, bộ đệm, giám sát và vòng phản hồi có người duyệt.
- K4: tác tử với 9 luật lưu thành nút `AgentRule`, chọn bằng Cypher, ghi vết từng quyết định.
- K5: bandit UCB1 đạt 0,432 so với 0,618 của tác tử luật trên 26 câu; học tăng cường chưa thắng vì thiếu dữ liệu nhưng đã giúp điều chỉnh R6.
- K6: ba tầng mô hình thay bằng biến môi trường; tầng sinh có chuỗi dự phòng lọc theo độ mật và luôn có đường trích đoạn.

Chương 6 trình bày kết quả triển khai và đánh giá đầu–cuối.

<!-- PAGEBREAK -->
# CHƯƠNG 6. KẾT QUẢ TRIỂN KHAI VÀ ĐÁNH GIÁ HỆ THỐNG

## 6.1. Môi trường triển khai và dữ liệu

Hệ thống chạy bằng Docker Compose trên một máy cá nhân (Windows 10, Docker Desktop, CPU, không GPU); bảy container ở Bảng 2.4 khởi động bằng `docker compose up -d` (Ollama tùy chọn, không bật khi đo). Dữ liệu là dữ liệu thật của đồ án tại ngày 28/11/2026:

| Thành phần | Quy mô |
| :--- | :--- |
| Tài liệu tải lên qua giao diện (đã duyệt) | 15: quy chế, chính sách, thỏa ước lao động, hướng dẫn IT (DOCX, Markdown), sổ tay tham khảo, tài liệu marketing và luật bảo vệ người tiêu dùng |
| KB hợp nhất trong Neo4j | 60 tài liệu (52 đang dùng), 1.995 đoạn, 2.723 nút, 10.188 cạnh (Bảng 4.7) |
| Qdrant | Vector 384 chiều của các đoạn tài liệu tải lên |
| Tài khoản | Tài khoản mẫu bốn vai trò do `DemoDataInitializer` tạo |
| LLM | Chuỗi `LLM_CHAIN` (mục 5.7); trong ảnh chụp ngày 28/11 model trả lời là `qwen/qwen3.8-27b` qua Groq |

*Bảng 6.1. Môi trường và dữ liệu khi chụp và đo.*

Mọi màn hình được chụp tự động bằng Playwright trên chính các container (`tools/capture_ui.cjs`, `tools/capture_ui_v2.cjs`), nên chụp lại được khi hệ thống thay đổi. Giao diện có một thanh điều hướng chia nhóm Làm việc, Quản trị, Tiện ích; mục quản trị chỉ hiện theo vai trò; chân thanh hiện trạng thái dịch vụ AI.

## 6.2. Kết quả chạy các chức năng

### 6.2.1. Đăng nhập và quản lý tài liệu

![Màn hình đăng nhập](assets/ui/01_dang_nhap.png)

*Hình 6.1. Đăng nhập; mỗi vai trò được đưa tới trang chủ riêng.*

![Kho tài liệu](assets/ui/02_kho_tai_lieu.png)

*Hình 6.2. Kho tài liệu: loại, quyền truy cập, phiên bản và trạng thái lập chỉ mục.*

![Tải lên tài liệu](assets/ui/03_tai_len.png)

*Hình 6.3. Tải lên tài liệu mới (PDF, DOCX, XLSX, Markdown, HTML, TXT); sau khi được duyệt (Hình 5.1), tài liệu được nhúng và đồng bộ sang Qdrant, Neo4j.*

Chi tiết một tài liệu với nhãn, người phụ trách và vòng đời ở Hình 5.2.

### 6.2.2. Hỏi đáp có trích dẫn

![Hỏi đáp có trích dẫn](assets/ui/07_hoi_dap_trich_dan.png)

*Hình 6.4. "Hội đồng Quản trị gồm bao nhiêu thành viên?": câu trả lời có số thứ tự nguồn, danh sách trích dẫn bên phải và vết xử lý của tác tử.*

![Xem nguồn trên PDF](assets/ui/08_xem_nguon_pdf.png)

*Hình 6.5. Bấm một trích dẫn mở đúng trang PDF gốc, đoạn dẫn chứng tô vàng theo tọa độ OCR.*

Hỏi theo tab IT và tab Tham khảo bên ngoài, với cách trình bày và cảnh báo riêng của từng tab, ở Hình 5.3 và 5.4.

### 6.2.3. Tác tử trả lời từ cơ sở tri thức

![Tác tử trả lời vốn điều lệ](assets/ui/09_tac_tu_von_dieu_le.png)

*Hình 6.6. "Vốn điều lệ hiện nay của công ty là bao nhiêu?": luật R3 nhận ra câu hỏi thuộc tính một giá trị, đọc giá trị đã giải quyết mâu thuẫn trong KB (`kb-attribute`, không qua LLM) và liệt kê các giá trị cũ đã bị thay thế.*

![Trả lời từ trang web KB2](assets/ui/11_tra_loi_kb2.png)

*Hình 6.7. "Ngày 10/6/2015 công ty đổi tên thành gì?" của một nhân viên: đáp án chỉ có trên trang web "Giới thiệu chung" của KB2; tác tử thử vector rồi truy xuất lai (R7 → R8 → R2).*

![Trích dẫn trang web](assets/ui/12_trich_dan_web.png)

*Hình 6.8. Trích dẫn từ KB2 ghi nguồn "KB2 · Web" và mở trang gốc bằng liên kết.*

### 6.2.4. Từ chối khi không đủ căn cứ

![Từ chối câu hỏi ngoài phạm vi](assets/ui/10_tu_choi.png)

*Hình 6.9. Câu hỏi ngoài phạm vi bị từ chối, không trích dẫn; vết xử lý R7 → R8 → R9.*

### 6.2.5. Tìm kiếm và quản trị

![Tìm kiếm ngữ nghĩa](assets/ui/04_tim_kiem.png)

*Hình 6.10. Tìm kiếm ngữ nghĩa trên kho tài liệu.*

![Quản lý người dùng](assets/ui/05_nguoi_dung.png)

*Hình 6.11. Quản lý người dùng và vai trò (chỉ quản trị viên).*

Hàng đợi duyệt tài liệu, hàng đợi đề xuất câu hỏi kiểm thử và trang giám sát AI ở Hình 5.1, 5.5 và 5.6.

## 6.3. Đánh giá đầu–cuối

### 6.3.1. Bộ câu hỏi và cách chấm

| Bộ | Số câu | Nội dung | Script |
| :--- | ---: | :--- | :--- |
| `eval_questions_kb.json` | 100 | 26 câu gốc gán nhãn thủ công (18 có đáp án, 8 ngoài phạm vi) và 74 câu sinh từ cấu trúc KB: 30 điều khoản tài liệu upload, 20 điều khoản PDF KB1, 15 mốc thời gian web KB2, 2 thuộc tính, 7 ngoài phạm vi | `25_eval_by_group.py`, `26_quality_gate.py` |
| `eval_questions_tabs.json` | 28 | 14 câu thí điểm DOCX/Markdown (IT, nhân sự), 10 câu marketing, 4 câu luật người tiêu dùng | `30_eval_scopes.py` |

*Bảng 6.2. Hai bộ đánh giá.*

Một câu đạt khi câu trả lời trích đúng đoạn vàng và chứa đủ dữ kiện bắt buộc, hoặc — với câu ngoài phạm vi — khi hệ thống từ chối. Mọi lần đo chạy không LLM (trả trích đoạn nguyên văn) để kết quả không phụ thuộc cách diễn đạt và hạn mức của LLM; vì vậy chúng đo truy xuất, tác tử và chính sách bằng chứng. `26_quality_gate.py` so tỷ lệ đạt từng nhóm với ngưỡng sàn trong `quality_gate.json` và trả mã thoát 1 nếu có nhóm dưới sàn, dùng để chặn phát hành (`docs/engineering/release-process.md`).

### 6.3.2. Kết quả trên bộ 100 câu

So sánh bốn cấu hình có/không có KB theo nhóm câu hỏi đã trình bày ở Bảng 4.20. Chỉ số đầy đủ của cấu hình đang triển khai (tác tử):

| Chỉ số | Giá trị |
| :--- | ---: |
| Tỷ lệ đạt | 93/100 |
| MRR (85 câu có nhãn) | 0,885 |
| Recall@1 / @3 / @5 / @10 | 0,859 / 0,906 / 0,929 / 0,941 |
| Trích dẫn trúng đoạn vàng | 95,2% |
| Độ phủ dữ kiện của câu trả lời | 91,4% |
| Từ chối đúng câu ngoài phạm vi | 80,0% (12/15) |
| Từ chối nhầm câu có đáp án | 1,2% (1/85) |
| Thời gian trung bình mỗi câu (không LLM) | 0,78 s |

*Bảng 6.3. Tác tử trên bộ 100 câu (28/11/2026, `kb_agent_ctxoff.json`).*

| Nhóm | Đạt | Tỷ lệ | Ngưỡng sàn |
| :--- | ---: | ---: | ---: |
| Điều khoản PDF KB1 | 20/20 | 1,00 | 0,95 |
| Điều khoản tài liệu upload | 30/30 | 1,00 | 0,95 |
| 26 câu gốc (có đáp án) | 14/18 | 0,78 | 0,70 |
| Mốc thời gian web KB2 | 15/15 | 1,00 | 0,90 |
| Ngoài phạm vi | 12/15 | 0,80 | 0,80 |
| Thuộc tính một giá trị | 2/2 | 1,00 | 1,00 |
| Toàn bộ | 93/100 | 0,93 | 0,90 |

*Bảng 6.4. Cổng chất lượng: mọi nhóm đạt ngưỡng sàn (`QUALITY GATE PASSED`).*

### 6.3.3. Theo tab hỏi đáp

Với mỗi tab, câu hỏi được gửi kèm đúng bộ lọc mà backend đặt cho tab đó (bản sao của `ChatScope.java`). Ba chỉ số: toàn vẹn (mọi trích dẫn nằm trong tab, yêu cầu 100%), trích đúng (câu có đoạn vàng thuộc tab trích được đoạn đó), từ chối (15 câu ngoài phạm vi hỏi trong tab bị từ chối).

| Tab | Trích dẫn nằm trong tab | Câu có đáp án trong tab: trích đúng | Câu ngoài phạm vi: từ chối |
| :--- | :--- | ---: | ---: |
| Quy chế – Quy định | 100% (79 trích dẫn) | 65/70 (93%) | 12/15 (80%) |
| Nhân sự | 100% (23) | 22/22 (100%) | 15/15 (100%) |
| IT | 100% (13) | 11/12 (92%) | 15/15 (100%) |
| Marketing – Kinh doanh | 100% (20) | 13/14 (93%) | 15/15 (100%) |
| Tham khảo bên ngoài | 100% (50) | 42/43 (98%) | 15/15 (100%) |

*Bảng 6.5. Đánh giá theo tab (28/11/2026). Tab Chung trùng với Bảng 6.3.*

Không trích dẫn nào ra ngoài tab, nên bộ lọc tab là ràng buộc cứng chứ không phải gợi ý. Trong bốn tab hẹp, câu ngoài phạm vi bị từ chối 100%: tập ứng viên nhỏ hơn nên đoạn "gần chủ đề" ít hơn. Tab Quy chế giữ 3 câu trả lời nhầm giống tab Chung vì các câu đó hỏi đúng chủ đề quy chế.

### 6.3.4. Độ trễ

| Phép đo | Trung vị | p95 | Nguồn |
| :--- | ---: | ---: | :--- |
| Không LLM, bộ 100 câu | 0,78 s (trung bình) | — | `kb_agent_ctxoff.json` |
| Có LLM, người dùng thật, ngày 28/11 (21 câu) | 3,6 s | 5,8 s | `ai_audit_logs.latency_ms` |
| Có LLM, 23–26/11, trước khi đổi thứ tự chuỗi LLM | — | khoảng 180 s | `ai_audit_logs.latency_ms` |

*Bảng 6.6. Độ trễ. Yêu cầu phi chức năng P1: trung vị ≤ 5 s, p95 ≤ 10 s (`docs/engineering/nfr.md`).*

Gần như toàn bộ thời gian là chờ LLM: truy xuất, chấm lại và tác tử tốn dưới 1 s. Độ trễ đuôi trước 27/11 đến từ các model đầu chuỗi hết hạn mức và phải chờ hết thời gian mới chuyển model sau; đặt model có hạn mức lớn lên đầu chuỗi và giới hạn tổng thời gian cho cả chuỗi (`budget_s`) đưa p95 về 5,8 s. Đo trên CPU cá nhân nên chỉ dùng để so sánh tương đối.

### 6.3.5. Phân tích bảy câu chưa đạt

| Câu | Nhóm | Lỗi | Nguyên nhân |
| :--- | :--- | :--- | :--- |
| q003 "Số lượng thành viên Ban Kiểm soát …" | Ngoài phạm vi | Trả lời nhầm | Công ty không có Ban Kiểm soát; đoạn Điều 32 "Ủy ban Kiểm toán có từ 02 thành viên trở lên" đúng dạng `count` và vượt cổng |
| q004 "Nghị quyết ĐHĐCĐ thông qua khi đạt tỷ lệ …" | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 36 (Tổng Giám đốc) có "nghị quyết … thông qua" và "1% tổng giá trị tài sản" nên khớp dạng `ratio` |
| q009 "Cổ tức phải thanh toán trong thời hạn …" | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 23 "trong thời hạn hai mươi bốn giờ kể từ ngày cuộc họp ĐHĐCĐ kết thúc" (công bố biên bản) khớp dạng `time` |
| q013 "Công ty có thể mua lại cổ phần …" | Câu gốc | Trích sai đoạn | Đoạn vàng đứng hạng 1 nhưng cửa sổ được chọn là khoản 8 Điều 5 ("Công ty có thể mua cổ phần do chính Công ty đã phát hành…"): đúng chủ đề, thiếu dữ kiện "không quá 10%" |
| q014 "Nhân viên có được chia sẻ mật khẩu …" | Câu gốc | Trích sai đoạn | Khoảng cách từ vựng: tài liệu viết "bí mật chứng thực", E5-Small không nối được hai cách nói |
| q017 "Quy trình xử lý vụ việc gây rối …" | Câu gốc | Từ chối nhầm | Đoạn đúng ở hạng ≤ 10 nhưng điểm cross-encoder dưới cổng |
| q020 "Quy định về bảo mật và quản lý mật khẩu …" | Câu gốc | Trích sai đoạn | Cùng nguyên nhân với q014 |

*Bảng 6.7. Các câu chưa đạt và nguyên nhân.*

Ba câu ngoài phạm vi đều là câu gần chủ đề: đoạn được chọn đúng dạng thông tin (số lượng, tỷ lệ, thời hạn) và cùng từ vựng quản trị công ty, nhưng nói về một đối tượng khác với câu hỏi. Đây là giới hạn của cổng dựa trên điểm tương đồng; hướng khắc phục là cho bộ kiểm định LLM quyết định "tài liệu có trả lời đúng câu này không" thay vì chỉ "câu trả lời có dựa trên tài liệu không". Hai câu q014, q020 cần mở rộng truy vấn bằng tên gọi khác trong bản thể ("mật khẩu" ↔ "bí mật chứng thực") hoặc mô hình nhúng lớn hơn.

### 6.3.6. Tiến trình qua các lần đo

| Ngày | Bộ câu | Tác tử đạt | Thay đổi chính trước lần đo |
| :--- | :--- | ---: | :--- |
| 15/11/2026 | 26 câu gốc | 73,1% | Tác tử luật, truy xuất lai, cổng −6,0 |
| 23/11/2026 | 100 câu | 66% | Thêm 74 câu cần KB; KB viết bằng Cypher; RAG dùng toàn bộ KB |
| 28/11/2026 | 100 câu | 93% | Chỉ mục toàn văn gấp dấu và chỉ mục vector trong Neo4j; dạng câu trả lời và cổng theo cấu trúc; sửa dấu OCR; chỉ dùng tài liệu đã duyệt |

*Bảng 6.8. Tỷ lệ đạt của tác tử qua các lần đo.*

Bộ 100 câu giữ nguyên nội dung giữa hai lần đo cuối; 12 id đoạn vàng được gán lại theo nội dung vì lập chỉ mục lại làm chỉ số đoạn lùi một, không câu nào được thêm, bớt hay sửa đáp án.

### 6.3.7. Kiểm thử phần mềm

| Thành phần | Công cụ | Số ca | Kết quả |
| :--- | :--- | ---: | :--- |
| backend | JUnit 5, Spring Boot Test, MockMvc | 131 | Đạt |
| ai-service | pytest | 318 | Đạt |
| frontend | Vitest, Testing Library | 47 | Đạt |
| Toàn hệ thống | `26_quality_gate.py`, `30_eval_scopes.py` | 100 + 128 lượt theo tab | Đạt ngưỡng sàn, toàn vẹn tab 100% |

*Bảng 6.9. Kiểm thử tự động (28/11/2026).*

GitHub Actions chạy kiểm thử đơn vị của ba thành phần ở mỗi lần đẩy mã; cổng chất lượng cần cả hệ thống đang chạy với dữ liệu đã lập chỉ mục nên chạy trước mỗi lần phát hành.

## 6.4. KẾT LUẬN

Hệ thống chạy đầu–cuối trên dữ liệu thật: tài liệu sáu định dạng được duyệt rồi mới vào trợ lý; câu trả lời có trích dẫn mở tới đúng vùng trên tệp gốc; dữ kiện nhiều phiên bản được trả lời từ giá trị đã giải quyết mâu thuẫn; đáp án chỉ có trên web KB2 vẫn tìm được; câu ngoài phạm vi bị từ chối có kiểm soát. Trên 100 câu, tác tử đạt 93%, mọi nhóm qua ngưỡng sàn; theo tab, 100% trích dẫn nằm trong tab. Hạn chế còn lại là câu hỏi gần chủ đề (từ chối đúng 80% ở tab Chung) và khoảng cách từ vựng của mô hình nhúng nhỏ; bộ đánh giá do nhóm tự gán nhãn và chưa có lượt đo đầy đủ với LLM.

<!-- PAGEBREAK -->

# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## Kết quả đạt được

Đồ án xây dựng EAKWP, hệ thống quản lý tri thức doanh nghiệp hỏi đáp có trích dẫn trên tài liệu nội bộ tiếng Việt, gồm bảy dịch vụ chạy bằng Docker Compose. Đối chiếu với mục tiêu:

| Mục tiêu | Kết quả | Bằng chứng |
| :--- | :--- | :--- |
| Phân tích, thiết kế hệ thống microservice | 5 module, 28 chức năng lõi và 9 chức năng bổ sung; use case, kịch bản, tuần tự, hoạt động, trạng thái; lớp phân tích BCE → lớp thiết kế → mã nguồn; 14 bảng PostgreSQL, Qdrant, Redis, Neo4j | Chương 2 (40 hình), Chương 5 |
| Chọn mô hình học sâu bằng thực nghiệm | 4 mô hình nhúng trên 321 đoạn, 18 câu; E5-Small kết hợp cross-encoder; giữ dấu khi nhúng | Chương 3 |
| Cơ sở tri thức đồ thị và GraphRAG | KB 3 tầng viết bằng Cypher (10 tệp), 60 tài liệu từ PDF, web, upload; 7 vấn đề tích hợp xử lý bằng luật trong KB; precision trích xuất 0,976; RAG nối KB bằng mã chỉ rõ | Chương 4 |
| Tác tử hỏi đáp và vận hành | 9 luật tác tử trong KB; so sánh với học tăng cường; duyệt bốn mắt, nhãn, chính sách LLM theo độ mật, 6 tab, lịch sử, bộ đệm, giám sát, vòng phản hồi | Chương 5 |
| Kiểm chứng | 93/100 câu, 100% toàn vẹn tab, p95 5,8 s; 496 ca kiểm thử tự động | Chương 6 |

Bảng KL.1. Đối chiếu mục tiêu và kết quả.

Ba đóng góp chính:

1. Tri thức và luật là dữ liệu, không phải mã. Bản thể, 9 luật suy diễn, 9 luật tác tử nằm trong Neo4j và được truy vấn bằng Cypher; đổi luật đổi kết luận mà không sửa dòng mã nào, và mỗi kết luận ghi lại luật đã đưa ra nó.
2. Câu trả lời có căn cứ hoặc không có câu trả lời. Chỉ tài liệu đã được người khác duyệt mới làm căn cứ; mỗi đoạn phải đúng dạng thông tin câu hỏi cần và qua cổng điểm; quy định nội bộ đứng trước tài liệu tham khảo; tài liệu mật không rời máy chủ.
3. Đo trước khi tin. Mọi quyết định thiết kế quan trọng có số đo đi kèm, kể cả các thử nghiệm bị loại: bỏ dấu khi nhúng, học tăng cường thay luật, ghép đường dẫn mục vào vector.

## Hạn chế

- Bộ đánh giá do nhóm tự gán nhãn, chưa có người gán thứ hai; 74/100 câu sinh theo mẫu dễ hơn câu tự nhiên; chưa có lượt đo đầy đủ chất lượng câu trả lời của LLM.
- Từ chối đúng câu ngoài phạm vi ở tab Chung mới đạt 80%; mô hình nhúng nhỏ chưa nối được một số cặp đồng nghĩa chuyên ngành.
- Mô hình dùng nguyên trọng số có sẵn, chưa tinh chỉnh trên dữ liệu doanh nghiệp.
- Mỗi dịch vụ chạy một bản sao; tác vụ nạp chưa có hàng đợi bền.
- Tài liệu marketing nội bộ thật chưa có; tab Marketing đang dùng tài liệu tham khảo công khai.

## Hướng phát triển

1. Dữ liệu đánh giá từ người dùng thật: dùng vòng phản hồi có người duyệt (mục 5.4.4) để tăng bộ câu kiểm thử, rồi tinh chỉnh mô hình nhúng bằng InfoNCE trên các cặp đã duyệt và học chính sách tác tử từ dữ liệu đó.
2. Kiểm định theo câu hỏi: bộ kiểm định LLM quyết định tài liệu có trả lời đúng câu hỏi không, để từ chối câu gần chủ đề; mở rộng truy vấn bằng tên gọi khác của bản thể.
3. Mở rộng ngang: hàng đợi bền cho tác vụ nạp, kho tệp dùng chung, nhiều bản sao backend và ai-service sau Nginx `least_conn`.
4. Hệ đa tác tử: tách tác tử truy xuất, kiểm định, cập nhật KB, giao tiếp qua hàng đợi thông điệp.

<!-- PAGEBREAK -->
