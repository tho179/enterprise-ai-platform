# CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG THEO KIẾN TRÚC MICROSERVICE

## 2.1. Vấn đề đặt ra và phạm vi giải quyết

Trước khi đi vào mô hình học sâu (Chương 3) và cơ sở tri thức (Chương 4), hệ thống cần một bản thiết kế chung: gồm những dịch vụ nào, ai dùng, làm được gì, các thành phần trao đổi với nhau theo trình tự nào và dữ liệu nằm ở đâu. Khi phân tích, nhóm gặp các vấn đề sau:

| Mã | Vấn đề | Câu hỏi cần trả lời |
| :--- | :--- | :--- |
| P1 | Phân rã hệ thống | Chia hệ thống thành những dịch vụ nào, theo ranh giới nào, để phần nghiệp vụ (Java) và phần AI (Python) phát triển, triển khai độc lập? |
| P2 | Tác nhân và chức năng | Ai sử dụng hệ thống, mỗi vai trò được làm gì, chức năng nào thuộc module nào? |
| P3 | Hành vi của chức năng | Luồng chuẩn và luồng ngoại lệ của từng chức năng chính diễn ra thế nào? |
| P4 | Tương tác giữa thành phần | Các lớp và dịch vụ gọi nhau theo trình tự nào? Xử lý thế nào với tác vụ chạy lâu như nạp một PDF vài chục trang? |
| P5 | Thiết kế dữ liệu | Dữ liệu nghiệp vụ, vector và đồ thị lưu ở đâu; giữ nhất quán giữa các kho bằng cách nào? |
| P6 | Hợp đồng giao tiếp | Các dịch vụ công bố API nào, ai được gọi, lỗi trả về theo quy ước nào? |

Chương này giải quyết P1–P6 như sau:

- **P1:** kiến trúc microservice gồm tám container, mỗi kho dữ liệu chỉ có một dịch vụ sở hữu (mục 2.3).
- **P2:** phân rã thành năm module và 28 chức năng; biểu đồ use case tổng quan và theo từng module (mục 2.4–2.6).
- **P3:** kịch bản chuẩn và ngoại lệ cho tám use case chính, lấy đúng thông báo lỗi trong mã nguồn (mục 2.7).
- **P4:** biểu đồ tuần tự cho ba luồng quan trọng nhất, biểu đồ hoạt động cho vòng đời phiên bản tài liệu, biểu đồ lớp của backend (mục 2.8–2.10).
- **P5:** kết hợp SQL (PostgreSQL) cho dữ liệu nghiệp vụ và NoSQL (Qdrant, Neo4j, Redis) cho vector, đồ thị và bộ đếm; thiết kế cơ sở dữ liệu quan hệ theo đúng lược đồ Flyway, cấu trúc payload vector và nguyên tắc đồng bộ giữa các kho (mục 2.11).
- **P6:** danh mục API công khai và nội bộ (mục 2.12).

Mọi biểu đồ trong chương được vẽ bằng Visual Paradigm (tệp `assets/vp/EAKWP_chuong_2.vpp`) và bám mã nguồn đang chạy. Việc các module được nối với nhau bằng đoạn mã cụ thể nào được trình bày ở Chương 5.

**Ngoài phạm vi.** Giao diện có thêm ba phân hệ mẫu là Nghỉ phép, Phê duyệt và Yêu cầu IT. Ba phân hệ này chỉ chạy trên dữ liệu giả lập trong trình duyệt (MSW), backend chưa có API tương ứng, nên chương này không thiết kế chúng.

## 2.2. Yêu cầu hệ thống

### 2.2.1. Tác nhân

| Tác nhân | Vai trò trong hệ thống | Quyền chính |
| :--- | :--- | :--- |
| Người dùng | `EMPLOYEE`, `MANAGER`, `IT_SUPPORT` | Đăng nhập, xem tài liệu được phép, hỏi đáp có trích dẫn, tìm kiếm ngữ nghĩa, xem PDF và trạng thái dịch vụ AI |
| Quản trị viên | `ADMIN`, kế thừa Người dùng | Thêm quản lý người dùng, tải lên và quản lý phiên bản tài liệu, theo dõi nạp, xem nhật ký truy vấn AI, quản trị cơ sở tri thức; thấy mọi tài liệu |
| Dịch vụ AI | Tác nhân hệ thống (`ai-service`) | Trích xuất, phân đoạn, nhúng, lưu vector và đồ thị; truy xuất và trả lời |
| Mô hình ngôn ngữ (LLM) | Hệ thống ngoài (Gemini, Ollama, OpenAI) | Sinh câu trả lời từ ngữ cảnh có đánh số trích dẫn |

*Bảng 2.1. Các tác nhân của hệ thống EAKWP.*

Ba vai trò `EMPLOYEE`, `MANAGER`, `IT_SUPPORT` có cùng quyền trên các API đã triển khai; chúng khác nhau ở **quyền đọc tài liệu**. Mỗi tài liệu có cột `allowed_roles` (ví dụ `EMPLOYEE,MANAGER` hoặc `*`), và một người dùng chỉ thấy tài liệu có vai trò của mình hoặc `*` (`DocumentService.canRead`). Quy tắc này được áp dụng cả ở danh sách tài liệu lẫn khi truy xuất cho hỏi đáp.

### 2.2.2. Yêu cầu chức năng

Yêu cầu chức năng được gom thành năm module (chi tiết ở Bảng 2.4):

1. **M1. Xác thực và người dùng:** đăng nhập, đăng ký, quản lý tài khoản và vai trò.
2. **M2. Quản lý tài liệu:** xem, lọc, tải lên, tạo phiên bản, đặt phiên bản hiện hành, xóa, xem PDF và đoạn trích.
3. **M3. Nạp và xử lý tài liệu:** đưa PDF qua 5 bước để thành tri thức truy xuất được; theo dõi, thử lại, nạp lại.
4. **M4. Hỏi đáp và tìm kiếm:** hỏi đáp có trích dẫn, tìm kiếm ngữ nghĩa, xem bằng chứng trên PDF, xem vết xử lý của tác tử.
5. **M5. Giám sát và tri thức:** trạng thái dịch vụ AI, nhật ký truy vấn, quản trị cơ sở tri thức đồ thị, đánh giá truy xuất.

### 2.2.3. Yêu cầu phi chức năng

| Nhóm | Yêu cầu | Cách đáp ứng trong thiết kế |
| :--- | :--- | :--- |
| Bảo mật | Chỉ người đã xác thực được gọi API; mật khẩu không lưu dạng rõ | JWT ký HMAC, hết hạn 1 giờ (`jwt.expiration=3600000`); mật khẩu băm BCrypt; API quản trị yêu cầu `ROLE_ADMIN` (`SecurityConfig`) |
| Bảo mật | Dịch vụ AI không bị gọi trực tiếp từ ngoài | `ai-service` chỉ gắn cổng `127.0.0.1` và kiểm tra header `X-Internal-Token` |
| Phân quyền dữ liệu | Không lộ tài liệu ngoài quyền, kể cả qua câu trả lời AI | Backend tự gắn `user_roles` từ JWT; Qdrant và Neo4j lọc theo `allowed_roles` ngay trong truy vấn |
| Đáp ứng | Tải lên không làm treo giao diện | Trả `202 Accepted` kèm `taskId`; nạp chạy bất đồng bộ (`@Async`), giao diện hỏi tiến trình |
| Chống lạm dụng | Một người không chiếm hết tài nguyên AI | Giới hạn 30 yêu cầu/phút/người qua Redis (`AiRateLimiter`), vượt ngưỡng trả `429` |
| Tin cậy | Lỗi một bước không làm hỏng dữ liệu | Phiên bản lỗi chuyển `FAILED` kèm thông báo; có thử lại; ai-service lỗi trích xuất thì backend dùng PDFBox |
| Truy vết | Biết ai hỏi gì, câu trả lời dựa vào đâu | Bảng `ai_audit_logs`; mỗi câu trả lời có trích dẫn trang và `agent_trace` |
| Giới hạn đầu vào | Tránh tệp quá lớn | Chỉ nhận PDF, tối đa 25 MB |
| Triển khai | Dựng lại được trên máy khác | Toàn bộ chạy bằng `docker compose up -d`; lược đồ CSDL do Flyway quản lý (`ddl-auto=validate`) |

*Bảng 2.2. Yêu cầu phi chức năng và cách đáp ứng.*

## 2.3. Kiến trúc microservice

### 2.3.1. Nguyên tắc phân rã

Hệ thống được tách theo **trách nhiệm và hệ sinh thái công nghệ**:

1. **Phần nghiệp vụ (Java) tách khỏi phần AI (Python).** Xác thực, phân quyền, quản lý tài liệu cần giao dịch và kiểu dữ liệu chặt chẽ, phù hợp Spring Boot. Trích xuất PDF, OCR, nhúng, đồ thị, tác tử cần thư viện học máy của Python. Hai phần có nhịp phát triển và tài nguyên (CPU, RAM cho mô hình) khác hẳn nhau.
2. **Mỗi kho dữ liệu có đúng một dịch vụ sở hữu.** PostgreSQL và kho tệp PDF thuộc backend. Qdrant và Neo4j thuộc ai-service. Không dịch vụ nào đọc thẳng kho của dịch vụ khác; muốn dữ liệu thì gọi API.
3. **Backend là cổng duy nhất của người dùng (API Gateway).** Trình duyệt chỉ gọi `/api/*` của backend. Backend xác thực, giới hạn tần suất, gắn quyền, ghi nhật ký rồi mới chuyển yêu cầu sang ai-service.
4. **Nguồn sự thật nằm ở PostgreSQL.** Qdrant và Neo4j là chỉ mục dẫn xuất, dựng lại được từ bảng `document_chunks` và tệp PDF gốc.

Giao tiếp giữa các dịch vụ là REST đồng bộ. Tác vụ dài (nạp tài liệu) không dùng hàng đợi thông điệp mà chạy bất đồng bộ trong backend, tiến trình được ghi vào bảng `ingestion_tasks`. Cách này đủ cho quy mô hiện tại và tránh thêm một broker; khi cần mở rộng ngang, `ingestion_tasks` có thể được thay bằng hàng đợi mà không đổi API.

### 2.3.2. Các dịch vụ

![Kiến trúc microservice của EAKWP](assets/vp/H2_1_kien_truc_microservice.png)

*Hình 2.1. Kiến trúc microservice: tám container và giao thức kết nối.*

Tám container trong `docker-compose.yml` gồm frontend, backend, ai-service, PostgreSQL, Redis, Qdrant, Neo4j và Ollama (khối LLM). Trình duyệt, kho tệp PDF (volume `backend_uploads`) và mô hình nhúng (chạy trong tiến trình ai-service, tệp mô hình nằm ở volume `huggingface_cache`) không phải container riêng. Chỉ frontend (cổng 3000) và backend (cổng 8080) mở ra ngoài. ai-service và các kho dữ liệu chỉ gắn cổng vào `127.0.0.1`, nên trình duyệt không gọi trực tiếp được.

| Dịch vụ | Công nghệ | Cổng | Dữ liệu sở hữu | Giao tiếp ra ngoài |
| :--- | :--- | :--- | :--- | :--- |
| `frontend` | React 19, TypeScript, Nginx | 3000 | Phiên đăng nhập và lịch sử chat trong `localStorage` của trình duyệt | REST `/api/*` tới backend |
| `backend` | Spring Boot, Java 17 | 8080 | PostgreSQL, kho tệp PDF (`app.upload-dir`) | REST `/api/v1/*` tới ai-service; JDBC; Redis |
| `ai-service` | FastAPI, Python 3.11 | 8001 (nội bộ) | Qdrant, Neo4j, mô hình nhúng và reranker trong tiến trình | HTTP tới LLM |
| `postgres` | PostgreSQL 15 | 5432 (nội bộ) | 6 bảng (mục 2.11) | — |
| `redis` | Redis 7 | 6379 (nội bộ) | Bộ đếm giới hạn tần suất | — |
| `qdrant` | Qdrant | 6333 (nội bộ) | Collection `enterprise_documents`, vector 384 chiều, cosine | — |
| `neo4j` | Neo4j 5.26 Community | 7687 (nội bộ) | Đồ thị KB1, KB2, KB (Chương 4) | — |
| `ollama` | Ollama 0.12 (tùy chọn) | 11434 (nội bộ) | Mô hình cục bộ | — |

*Bảng 2.3. Các dịch vụ, dữ liệu sở hữu và giao tiếp.*

![Biểu đồ triển khai](assets/vp/TK_trien_khai.png)

*Hình 2.2. Biểu đồ triển khai trên một máy chủ Docker.*

Biểu đồ triển khai đặt các container lên nút vật lý. Hàng trên là bốn dịch vụ xử lý, hàng dưới là kho dữ liệu và volume, mỗi kho nằm dưới dịch vụ sở hữu nó. Backend là dịch vụ duy nhất đọc PostgreSQL, Redis và thư mục tệp PDF; ai-service là dịch vụ duy nhất đọc Qdrant, Neo4j và gọi LLM. Mỗi kho có volume riêng (`postgres_data`, `redis_data`, `qdrant_data`, `neo4j_data`), nên xóa và tạo lại container không làm mất dữ liệu.

### 2.3.3. Lý do không chọn kiến trúc nguyên khối

Một ứng dụng nguyên khối viết bằng Python đơn giản hơn khi triển khai, nhưng có ba bất lợi với bài toán này. Thứ nhất, mô hình nhúng và reranker chiếm hàng GB RAM và khởi động lâu; gộp chung khiến mỗi lần sửa một API quản trị cũng phải nạp lại mô hình. Thứ hai, ranh giới bảo mật rõ hơn khi dịch vụ AI không mở ra Internet và không giữ dữ liệu người dùng. Thứ ba, hai nhóm thành viên (nghiệp vụ và AI) làm việc song song trên hai mã nguồn với hợp đồng API cố định. Cái giá phải trả là thêm một bước gọi mạng và phải đồng bộ dữ liệu giữa các kho (mục 2.11.6).

## 2.4. Phân rã module và chức năng

![Sơ đồ phân rã chức năng](assets/vp/H2_2_phan_ra_chuc_nang.png)

*Hình 2.3. Phân rã hệ thống thành 5 module và 28 chức năng.*

| Module | Mã | Chức năng | Dịch vụ thực hiện | Tác nhân |
| :--- | :--- | :--- | :--- | :--- |
| M1. Xác thực và người dùng | CN1.1 | Đăng nhập | backend | Người dùng |
| | CN1.2 | Đăng ký tài khoản | backend | Khách |
| | CN1.3 | Xem danh sách người dùng | backend | Quản trị viên |
| | CN1.4 | Tạo tài khoản | backend | Quản trị viên |
| | CN1.5 | Đổi vai trò | backend | Quản trị viên |
| | CN1.6 | Khóa / mở khóa tài khoản | backend | Quản trị viên |
| M2. Quản lý tài liệu | CN2.1 | Xem và lọc tài liệu | backend | Người dùng |
| | CN2.2 | Xem chi tiết, lịch sử phiên bản | backend | Người dùng |
| | CN2.3 | Xem đoạn trích (chunk) | backend | Người dùng |
| | CN2.4 | Xem PDF gốc | backend | Người dùng |
| | CN2.5 | Tải lên tài liệu mới | backend, ai-service | Quản trị viên |
| | CN2.6 | Tải lên phiên bản mới | backend, ai-service | Quản trị viên |
| | CN2.7 | Đặt phiên bản hiện hành | backend | Quản trị viên |
| | CN2.8 | Xóa tài liệu | backend, ai-service | Quản trị viên |
| M3. Nạp và xử lý tài liệu | CN3.1 | Trích xuất văn bản, OCR | ai-service (dự phòng PDFBox ở backend) | Dịch vụ AI |
| | CN3.2 | Phân đoạn theo cấu trúc | ai-service | Dịch vụ AI |
| | CN3.3 | Tạo embedding, ghi Qdrant và Neo4j | ai-service | Dịch vụ AI |
| | CN3.4 | Theo dõi tiến trình nạp | backend | Quản trị viên |
| | CN3.5 | Thử lại phiên bản lỗi | backend | Quản trị viên |
| | CN3.6 | Nạp lại phiên bản hiện hành | backend | Quản trị viên |
| M4. Hỏi đáp và tìm kiếm | CN4.1 | Hỏi đáp có trích dẫn | backend, ai-service, LLM | Người dùng |
| | CN4.2 | Tìm kiếm ngữ nghĩa | backend, ai-service | Người dùng |
| | CN4.3 | Xem trích dẫn trên PDF (tô vàng) | backend | Người dùng |
| | CN4.4 | Xem vết xử lý của tác tử | frontend | Người dùng |
| M5. Giám sát và tri thức | CN5.1 | Xem nhật ký truy vấn AI | backend | Quản trị viên |
| | CN5.2 | Kiểm tra trạng thái dịch vụ AI | backend, ai-service | Người dùng |
| | CN5.3 | Quản trị cơ sở tri thức đồ thị | ai-service | Quản trị viên |
| | CN5.4 | Đánh giá cấu hình truy xuất | ai-service | Quản trị viên |

*Bảng 2.4. Bảng phân rã chức năng.*

## 2.5. Biểu đồ use case tổng quan

![Use case tổng quan](assets/vp/H2_3_use_case_tong_quan.png)

*Hình 2.4. Biểu đồ use case tổng quan của hệ thống EAKWP.*

Biểu đồ tổng quan gom 28 chức năng thành 9 use case mức cao. Bốn use case phía trên phục vụ Người dùng; năm use case phía dưới dành cho Quản trị viên. Quản trị viên kế thừa toàn bộ use case của Người dùng. Dịch vụ AI tham gia vào nạp tài liệu, hỏi đáp, tìm kiếm và quản trị đồ thị; LLM chỉ tham gia vào hỏi đáp và có thể vắng mặt (khi đó hệ thống trả lời bằng trích đoạn nguyên văn, xem Chương 5).

## 2.6. Use case chi tiết theo module

### 2.6.1. M1. Xác thực và quản lý người dùng

![Use case M1](assets/vp/H2_4_uc_xac_thuc_nguoi_dung.png)

*Hình 2.5. Use case của module Xác thực và quản lý người dùng.*

| Use case | Mô tả |
| :--- | :--- |
| Đăng nhập | Người dùng nhập email, mật khẩu; hệ thống kiểm tra BCrypt, kiểm tra tài khoản đang hoạt động, cấp JWT có vai trò |
| Đăng ký tài khoản | Khách tự đăng ký; tài khoản mới luôn có vai trò `EMPLOYEE` và được cấp JWT ngay |
| Xem danh sách người dùng | Quản trị viên xem danh sách phân trang (20 dòng, mới nhất trước) |
| Tạo tài khoản | Quản trị viên tạo tài khoản với vai trò bất kỳ trong bốn vai trò |
| Đổi vai trò | Quản trị viên đổi vai trò; vai trò ngoài danh sách bị từ chối |
| Khóa / mở khóa tài khoản | Tài khoản bị khóa không đăng nhập được |
| Kiểm tra quyền ADMIN | Được `SecurityConfig` áp dụng cho mọi API ghi của module |

*Bảng 2.5. Mô tả use case module M1.*

### 2.6.2. M2. Quản lý tài liệu

![Use case M2](assets/vp/H2_5_uc_quan_ly_tai_lieu.png)

*Hình 2.6. Use case của module Quản lý tài liệu.*

| Use case | Mô tả |
| :--- | :--- |
| Xem danh sách tài liệu | Danh sách tài liệu người dùng được phép đọc; mở rộng bởi lọc theo từ khóa, danh mục, trạng thái |
| Xem chi tiết và phiên bản | Thông tin tài liệu, các phiên bản kèm trạng thái, số trang, số chunk, phiên bản hiện hành |
| Xem đoạn trích | Danh sách chunk của một phiên bản với trang và đường dẫn mục (Chương/Điều) |
| Xem PDF gốc | Mở tệp PDF của phiên bản hiện hành ngay trong giao diện |
| Tải lên tài liệu mới | Quản trị viên nhập mã, tiêu đề, danh mục, vai trò được đọc và chọn tệp PDF; bao gồm kiểm tra tệp và khởi chạy nạp |
| Tải lên phiên bản mới | Thêm phiên bản cho tài liệu đã có; bị chặn khi phiên bản trước đang nạp |
| Đặt phiên bản hiện hành | Chỉ phiên bản đã nạp xong (`INGESTED`) mới được chọn làm hiện hành |
| Xóa tài liệu | Xóa nhiều tài liệu một lần; bao gồm xóa vector ở ai-service trước khi xóa dữ liệu quan hệ |

*Bảng 2.6. Mô tả use case module M2.*

### 2.6.3. M3. Nạp và xử lý tài liệu

![Use case M3](assets/vp/H2_6_uc_nap_tai_lieu.png)

*Hình 2.7. Use case của module Nạp và xử lý tài liệu.*

| Use case | Mô tả |
| :--- | :--- |
| Nạp tài liệu (5 bước) | Use case trung tâm, chạy bất đồng bộ: (1) đọc và OCR PDF, (2) chia đoạn, (3) lưu `document_chunks`, (4) tạo embedding và ghi kho vector, (5) đánh dấu `INGESTED`, đặt hiện hành |
| Trích xuất văn bản, OCR | ai-service đọc lớp văn bản, OCR trang quét, trả về trang, chunk và tọa độ tô vàng |
| Phân đoạn theo Chương/Điều | Chia theo cấu trúc văn bản pháp quy; không có cấu trúc thì chia theo trang |
| Tạo embedding, ghi Qdrant | Nhúng bằng E5-Small (384 chiều), ghi kèm payload và quyền đọc |
| Ghi nút vào đồ thị Neo4j | Mở rộng của bước trên: cùng `chunk_id` được ghi vào đồ thị (Chương 4) |
| Theo dõi tiến trình nạp | Giao diện hỏi trạng thái theo `taskId`: bước hiện tại (1–5), số chunk, thông điệp |
| Thử lại phiên bản lỗi | Chạy lại toàn bộ pipeline cho phiên bản `FAILED` từ tệp gốc đã lưu |
| Nạp lại phiên bản hiện hành | Phân đoạn và nhúng lại phiên bản đang dùng, ví dụ sau khi đổi bộ chia đoạn |

*Bảng 2.7. Mô tả use case module M3.*

### 2.6.4. M4. Hỏi đáp và tìm kiếm

![Use case M4](assets/vp/H2_7_uc_hoi_dap_tim_kiem.png)

*Hình 2.8. Use case của module Hỏi đáp và tìm kiếm.*

| Use case | Mô tả |
| :--- | :--- |
| Hỏi đáp có trích dẫn | Người dùng đặt câu hỏi tự nhiên, nhận câu trả lời có số trích dẫn [n] trỏ đến đoạn và trang cụ thể |
| Tìm kiếm ngữ nghĩa | Trả về danh sách đoạn văn gần nghĩa nhất, có điểm liên quan |
| Giới hạn 30 yêu cầu/phút | Bao gồm trong cả hai use case trên, đếm theo email bằng Redis |
| Lọc theo quyền tài liệu | Bao gồm trong cả hai; quyền lấy từ JWT, không lấy từ trình duyệt |
| Ghi nhật ký truy vấn AI | Bao gồm trong cả hai, kể cả khi lỗi hoặc bị giới hạn |
| Sinh câu trả lời bằng LLM | Mở rộng của hỏi đáp: chỉ chạy khi có LLM và có đủ bằng chứng |
| Xem trích dẫn trên PDF | Mở rộng: mở PDF gốc tại trang trích dẫn, đoạn dẫn chứng được tô vàng |
| Xem vết xử lý tác tử | Mở rộng: xem tác tử đã chọn luật và công cụ nào ở từng bước |

*Bảng 2.8. Mô tả use case module M4.*

### 2.6.5. M5. Giám sát và quản trị tri thức

![Use case M5](assets/vp/H2_8_uc_giam_sat_tri_thuc.png)

*Hình 2.9. Use case của module Giám sát và quản trị tri thức.*

| Use case | Mô tả |
| :--- | :--- |
| Kiểm tra trạng thái dịch vụ AI | Thanh trạng thái hiển thị dịch vụ AI ổn định hay không, độ trễ, số vector |
| Xem nhật ký truy vấn AI | Quản trị viên xem tối đa 200 lời gọi gần nhất: người hỏi, vai trò, trạng thái, mô hình, độ trễ |
| Quản trị KB đồ thị | Nạp PDF vào KB1, nạp link vào KB2, gộp thành KB, bảo trì trùng lặp và mâu thuẫn (Chương 4) |
| Đánh giá cấu hình truy xuất | Chạy bộ câu hỏi chuẩn với các cấu hình `flat_rag`, `graph_rag`, `hybrid_rag` (Chương 3, 4, 5) |

*Bảng 2.9. Mô tả use case module M5.*

## 2.7. Kịch bản use case

Mỗi kịch bản gồm tác nhân, điều kiện trước, điều kiện sau, luồng chuẩn và luồng ngoại lệ. Thông báo lỗi lấy nguyên văn từ mã nguồn backend; mọi lỗi được trả theo dạng `{"message": "..."}` (`ApiExceptionHandler`).

### 2.7.1. Kịch bản Đăng nhập

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng |
| Điều kiện trước | Có tài khoản; chưa đăng nhập |
| Điều kiện sau | Trình duyệt giữ JWT còn hạn 1 giờ; giao diện mở trang mặc định theo vai trò |
| Luồng chuẩn | 1. Người dùng nhập email, mật khẩu và bấm Đăng nhập. 2. Giao diện gửi `POST /api/auth/login`. 3. `AuthService` tìm người dùng theo email. 4. So khớp mật khẩu bằng BCrypt. 5. Kiểm tra tài khoản đang hoạt động. 6. `JwtService` sinh JWT có claim `role`. 7. Backend trả `token`, `role`, `fullName`. 8. Giao diện lưu phiên và chuyển trang. |
| Ngoại lệ | 3a/4a. Không có email hoặc sai mật khẩu: `401` "Email hoặc mật khẩu không đúng." (cùng một thông báo để không lộ email nào tồn tại). 5a. Tài khoản bị khóa: `403` "Tài khoản đã bị khóa." 8a. JWT hết hạn ở lần gọi sau: `401`, giao diện đưa về trang đăng nhập. |

*Bảng 2.10. Kịch bản Đăng nhập.*

### 2.7.2. Kịch bản Quản lý người dùng (tạo tài khoản, đổi vai trò, khóa)

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên |
| Điều kiện trước | Đã đăng nhập với vai trò `ADMIN` |
| Điều kiện sau | Tài khoản được tạo hoặc cập nhật; thay đổi vai trò và khóa tài khoản có hiệu lực từ yêu cầu kế tiếp của người dùng đó |
| Luồng chuẩn | 1. Quản trị viên mở trang Người dùng; hệ thống tải danh sách phân trang. 2. Chọn Thêm người dùng, nhập họ tên, email, mật khẩu, vai trò. 3. Hệ thống chuẩn hóa vai trò, kiểm tra email chưa tồn tại, băm mật khẩu, lưu với `active = true`. 4. Để đổi vai trò, chọn vai trò mới (`PATCH /api/users/{id}/role`). 5. Để khóa, tắt trạng thái hoạt động (`PATCH /api/users/{id}/status`). |
| Ngoại lệ | 3a. Email đã có: `409` "Email đã tồn tại." 3b/4a. Vai trò ngoài `EMPLOYEE, MANAGER, ADMIN, IT_SUPPORT`: `400` "Vai trò không hợp lệ." *. Người gọi không phải `ADMIN`: `403`. |

*Bảng 2.11. Kịch bản Quản lý người dùng.*

### 2.7.3. Kịch bản Tải lên tài liệu mới

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên; Dịch vụ AI |
| Điều kiện trước | Đã đăng nhập `ADMIN`; có tệp PDF |
| Điều kiện sau | Có bản ghi `documents`, phiên bản 1 và một nhiệm vụ nạp; khi nạp xong, phiên bản là `INGESTED`, hiện hành, tìm được qua hỏi đáp |
| Luồng chuẩn | 1. Quản trị viên nhập mã tài liệu, tiêu đề, danh mục, vai trò được đọc (bỏ trống là `*`) và chọn tệp. 2. Giao diện gửi `POST /api/documents/upload` (multipart). 3. Backend kiểm tra mã chưa tồn tại. 4. Kiểm tra tệp: có tệp, đuôi `.pdf`, đúng chữ ký PDF, không quá 25 MB; lưu với tên UUID, tính SHA-256. 5. Lưu `documents`, `document_versions` (số 1, `PROCESSING`, hiện hành) và `ingestion_tasks`. 6. Gọi `IngestionService.process` bất đồng bộ và trả ngay `202 Accepted` kèm `taskId`. 7. Giao diện hỏi tiến trình định kỳ và hiển thị bước 1–5. 8. Khi xong, trạng thái là `INGESTED`. |
| Ngoại lệ | 3a. Trùng mã: `409` "Mã tài liệu đã tồn tại." 4a. Không có tệp: `400` "Vui lòng chọn tệp PDF." 4b. Sai đuôi: `400` "Chỉ hỗ trợ tệp PDF." 4c. Nội dung không phải PDF: `400` "Tệp tải lên không phải PDF hợp lệ." 4d. Quá 25 MB: `413` "Tệp vượt quá 25 MB." 5a. Lỗi khi lưu: tệp vừa ghi bị xóa. 7a. Lỗi trong pipeline: phiên bản `FAILED`, `error_message` có lý do, chuyển sang kịch bản Thử lại. |

*Bảng 2.12. Kịch bản Tải lên tài liệu mới.*

### 2.7.4. Kịch bản Tải lên phiên bản mới và đặt hiện hành

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên |
| Điều kiện trước | Tài liệu đã tồn tại; không có phiên bản nào đang `PROCESSING` |
| Điều kiện sau | Phiên bản mới (số thứ tự tăng 1) được nạp và trở thành hiện hành; vector của phiên bản cũ bị xóa khỏi Qdrant, bản ghi phiên bản cũ vẫn được giữ |
| Luồng chuẩn | 1. Quản trị viên mở chi tiết tài liệu, chọn Tải phiên bản mới, chọn tệp. 2. Backend kiểm tra không có phiên bản đang nạp, lưu tệp, tạo phiên bản `PROCESSING`. 3. Pipeline chạy như kịch bản 2.7.3. 4. Khi `INGESTED`, backend đặt phiên bản này hiện hành và xóa vector các phiên bản khác (`dropSupersededVectors`). 5. Nếu muốn quay về bản cũ, quản trị viên chọn phiên bản và bấm Đặt hiện hành (`PATCH /api/documents/versions/{id}/current`). |
| Ngoại lệ | 2a. Phiên bản trước đang nạp: `409` "Vui lòng đợi phiên bản trước nạp xong." 5a. Phiên bản chưa nạp xong: `409` "Chỉ đặt phiên bản đã nạp làm hiện hành." 5b. Không ghi lại được vector của phiên bản: `502`, cờ hiện hành giữ nguyên. |

*Bảng 2.13. Kịch bản Tải lên phiên bản mới và đặt hiện hành.*

### 2.7.5. Kịch bản Thử lại và nạp lại

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên |
| Điều kiện trước | Thử lại: phiên bản ở trạng thái `FAILED`. Nạp lại: phiên bản hiện hành ở trạng thái `INGESTED` |
| Điều kiện sau | Phiên bản được nạp lại từ tệp gốc; chunk và vector cũ của phiên bản được thay thế |
| Luồng chuẩn | 1. Quản trị viên bấm Thử lại (`POST /api/documents/versions/{id}/retry`) hoặc Nạp lại (`.../reindex`). 2. Backend kiểm tra trạng thái và tệp gốc còn trên đĩa. 3. Thử lại: xóa chunk cũ của phiên bản rồi chuyển về `PROCESSING`. Nạp lại: chuyển về `PROCESSING`, giữ chunk cũ cho đến khi có bản mới. 4. Tạo nhiệm vụ mới và chạy pipeline; với Nạp lại, pipeline chạy với cờ `replaceExisting` để thay chunk và vector cũ của phiên bản bằng bản mới. |
| Ngoại lệ | 2a. Thử lại phiên bản không lỗi: `409` "Chỉ có thể nạp lại phiên bản đang lỗi." 2b. Nạp lại phiên bản không phải hiện hành: `409` "Chỉ nạp lại được phiên bản hiện hành đã nạp xong." 2c. Mất tệp gốc: `400` "Tệp gốc không còn trên máy chủ, vui lòng tải phiên bản mới." |

*Bảng 2.14. Kịch bản Thử lại và nạp lại.*

### 2.7.6. Kịch bản Hỏi đáp có trích dẫn

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng; Dịch vụ AI; LLM |
| Điều kiện trước | Đã đăng nhập; có ít nhất một tài liệu `INGESTED` mà người dùng được đọc |
| Điều kiện sau | Người dùng nhận câu trả lời có trích dẫn hoặc lời từ chối; một dòng được ghi vào `ai_audit_logs` |
| Luồng chuẩn | 1. Người dùng nhập câu hỏi (tối đa 2.000 ký tự). 2. Giao diện gửi câu hỏi kèm 4 lượt hội thoại gần nhất tới `POST /api/ai/chat`. 3. Backend tăng bộ đếm Redis của người dùng. 4. Backend xóa `user_roles` do trình duyệt gửi (nếu có) và gắn vai trò từ JWT (ADMIN không bị lọc). 5. ai-service giao câu hỏi cho tác tử: nhận thức câu hỏi, chọn luật, chọn công cụ. 6. Công cụ truy xuất tìm Qdrant và Neo4j có lọc quyền, chấm lại bằng cross-encoder, chọn bằng chứng. 7. LLM sinh câu trả lời có [n]; bộ kiểm định đối chiếu với ngữ cảnh. 8. Backend ghi nhật ký `OK` kèm mô hình, số trích dẫn, độ trễ. 9. Giao diện hiển thị câu trả lời, thẻ trích dẫn và vết xử lý của tác tử. 10. Người dùng bấm một trích dẫn để mở PDF tại đoạn tô vàng. |
| Ngoại lệ | 3a. Quá 30 yêu cầu/phút: `429` "Bạn gửi quá nhiều yêu cầu, vui lòng thử lại sau một phút.", nhật ký `RATE_LIMITED`. 6a. Không đủ bằng chứng: tác tử từ chối, không gọi LLM, trả "chưa tìm thấy thông tin phù hợp". 7a. Không có LLM hoặc LLM lỗi: trả trích đoạn nguyên văn có trích dẫn. 5a/6b. ai-service không phản hồi: `502`, nhật ký `ERROR`. |

*Bảng 2.15. Kịch bản Hỏi đáp có trích dẫn.*

### 2.7.7. Kịch bản Tìm kiếm ngữ nghĩa

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng; Dịch vụ AI |
| Điều kiện trước | Đã đăng nhập |
| Điều kiện sau | Danh sách đoạn văn xếp theo độ liên quan; một dòng nhật ký `SEARCH` |
| Luồng chuẩn | 1. Người dùng nhập từ khóa hoặc câu hỏi, có thể chọn một tài liệu và số kết quả. 2. Backend áp dụng giới hạn tần suất và quyền như kịch bản 2.7.6. 3. ai-service nhúng truy vấn, tìm Qdrant có lọc quyền và lọc tài liệu, trả đoạn kèm điểm, trang, đường dẫn mục. 4. Giao diện tô đậm từ khớp và cho mở đoạn trên PDF. |
| Ngoại lệ | 2a. Như 3a của kịch bản 2.7.6. 3a. Không có đoạn đạt ngưỡng: danh sách rỗng và gợi ý từ khóa khác. |

*Bảng 2.16. Kịch bản Tìm kiếm ngữ nghĩa.*

### 2.7.8. Kịch bản Xóa tài liệu

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên; Dịch vụ AI |
| Điều kiện trước | Đã đăng nhập `ADMIN`; đã chọn ít nhất một tài liệu |
| Điều kiện sau | Vector, chunk, phiên bản, nhiệm vụ, tài liệu và tệp PDF của các tài liệu được chọn đều bị xóa |
| Luồng chuẩn | 1. Quản trị viên chọn tài liệu và bấm Xóa, xác nhận. 2. Backend kiểm tra không tài liệu nào đang nạp. 3. Gọi ai-service xóa vector (và nút đồ thị) theo `document_id`. 4. Xóa tệp PDF của mọi phiên bản. 5. Xóa dữ liệu quan hệ trong một giao dịch. 6. Trả số tài liệu đã xóa. |
| Ngoại lệ | 1a. Không chọn gì: `400` "Vui lòng chọn tài liệu cần xóa." 2a. Có tài liệu đang nạp: `409` "Không thể xóa ... khi đang nạp." 3a. ai-service lỗi: `502` "Không xóa được vector của tài liệu...", **không xóa gì trong PostgreSQL** để tránh để lại vector mồ côi mà không còn bản ghi gốc. |

*Bảng 2.17. Kịch bản Xóa tài liệu.*

## 2.8. Biểu đồ tuần tự

### 2.8.1. Đăng nhập

![Tuần tự đăng nhập](assets/vp/H2_9_tuan_tu_dang_nhap.png)

*Hình 2.10. Biểu đồ tuần tự chức năng Đăng nhập.*

Các biểu đồ tuần tự dùng ký hiệu Boundary – Control – Entity:
- trang giao diện là «boundary»;
- controller và service là «control»;
- repository là «entity»;
- hệ thống ngoài (ai-service, Redis, Qdrant, LLM) là lifeline thường.

Thông điệp trả về vẽ nét đứt. Nhánh lỗi nằm trong khối `alt`.

Luồng đăng nhập là đồng bộ và chỉ chạm PostgreSQL. Kiểm tra mật khẩu (thông điệp 6) và trạng thái hoạt động nằm trong cùng phương thức `AuthService.login`:
- sai email hoặc mật khẩu trả `401`;
- tài khoản bị khóa trả `403`;
- chỉ nhánh hợp lệ mới gọi `generateToken`.

Vì vậy không có đường nào để tài khoản bị khóa vẫn nhận được token.

### 2.8.2. Quản lý người dùng

![Tuần tự quản lý người dùng](assets/vp/SQ_quan_ly_nguoi_dung.png)

*Hình 2.11. Biểu đồ tuần tự chức năng Quản lý người dùng (tạo và khóa tài khoản).*

Biểu đồ gồm hai thao tác: tạo tài khoản (thông điệp 1–10) và khóa tài khoản (11–18). Đổi vai trò đi cùng đường với khóa tài khoản, chỉ khác phương thức `updateRole`. Kiểm tra vai trò `ADMIN` diễn ra ở `SecurityConfig` trước khi yêu cầu tới controller, nên nhánh `403` không xuất hiện trên biểu đồ. JWT chỉ mang email; ở mỗi yêu cầu, `JwtAuthenticationFilter` đọc lại người dùng trong PostgreSQL để lấy vai trò hiện tại và trả `401` nếu tài khoản đã bị khóa. Vì vậy đổi vai trò hay khóa tài khoản có hiệu lực ngay từ yêu cầu kế tiếp, không phải chờ token hết hạn; giao diện nhận `401` thì tự đăng xuất.

### 2.8.3. Tải lên và nạp tài liệu

![Tuần tự tải lên và nạp](assets/vp/H2_10_tuan_tu_tai_len_nap.png)

*Hình 2.12. Biểu đồ tuần tự chức năng Tải lên và nạp tài liệu.*

Biểu đồ cho thấy điểm thiết kế quan trọng nhất của P4: `process(taskId)` (thông điệp 7) là lời gọi bất đồng bộ, nên `202 ACCEPTED` (thông điệp 9) trả về **trước** khi pipeline bắt đầu. Các thông điệp 10–14 chạy trên luồng `@Async` của `IngestionService`, trong đó tệp chunk được gửi sang ai-service theo từng lô (khối `loop`). Mỗi bước cập nhật một dòng trong `ingestion_tasks`; giao diện đọc dòng đó định kỳ qua `GET /api/ai/status/{taskId}` để hiện tiến trình (thông điệp 15). Nhờ vậy một PDF 40 trang có OCR không giữ kết nối HTTP hàng phút.

### 2.8.4. Tải phiên bản mới và đặt hiện hành

![Tuần tự phiên bản mới](assets/vp/SQ_phien_ban_moi.png)

*Hình 2.13. Biểu đồ tuần tự chức năng Tải phiên bản mới và đặt hiện hành.*

Phần trên của biểu đồ giống luồng tải lên, khác ở bước kiểm tra: nếu tài liệu còn phiên bản `PROCESSING` thì trả `409`, vì hai pipeline chạy song song trên cùng tài liệu sẽ tranh nhau cờ hiện hành. Phần dưới là thao tác đặt hiện hành, chỉ áp dụng cho phiên bản `INGESTED`. Vector của phiên bản cũ đã bị xóa khi bản mới nạp xong, nên trước khi đổi cờ, backend đọc lại chunk của phiên bản được chọn từ PostgreSQL và ghi lại vào Qdrant (thông điệp 17–19); không cần OCR lại vì chunk vẫn được giữ. Chỉ khi bước này thành công, cờ `is_current` mới được đổi và vector của các phiên bản còn lại mới bị xóa (thông điệp 20–22). Nếu ai-service lỗi, backend trả `502` và phiên bản hiện hành cũ vẫn giữ nguyên, nên hỏi đáp không bao giờ trỏ vào một phiên bản không có vector.

### 2.8.5. Thử lại nạp

![Tuần tự thử lại](assets/vp/SQ_thu_lai_nap_lai.png)

*Hình 2.14. Biểu đồ tuần tự chức năng Thử lại nạp tài liệu.*

Khối `alt` có ba nhánh, khớp với ba ngoại lệ của kịch bản 2.7.5. Ở nhánh hợp lệ, chunk cũ của phiên bản bị xóa trước (thông điệp 8) rồi mới chuyển trạng thái, để lần nạp mới không trộn với kết quả dở dang của lần lỗi. Nạp lại (`reindex`) có cùng cấu trúc nhưng điều kiện là phiên bản hiện hành đã `INGESTED`, không xóa chunk trước và gọi `process(taskId, true)`.

### 2.8.6. Hỏi đáp có trích dẫn

![Tuần tự hỏi đáp](assets/vp/H2_11_tuan_tu_hoi_dap.png)

*Hình 2.15. Biểu đồ tuần tự chức năng Hỏi đáp có trích dẫn.*

`AiGatewayService` là điểm duy nhất áp dụng ba chính sách cắt ngang: giới hạn tần suất (thông điệp 4–7, khóa Redis `ai:rate:{email}:{phút}`), gắn quyền (thông điệp 10) và kiểm toán (thông điệp 8 và 13). Khối `alt` cho thấy cả yêu cầu bị chặn (`429`) cũng được ghi nhật ký. Bên trong ai-service, tác tử quyết định dùng công cụ nào; chi tiết bảng luật và vòng lặp của tác tử ở Chương 5, chi tiết truy xuất lai ở Chương 4.

### 2.8.7. Tìm kiếm ngữ nghĩa

![Tuần tự tìm kiếm](assets/vp/SQ_tim_kiem.png)

*Hình 2.16. Biểu đồ tuần tự chức năng Tìm kiếm ngữ nghĩa.*

Tìm kiếm đi qua cùng `AiGatewayService` với hỏi đáp, nên dùng chung giới hạn 30 yêu cầu/phút, cách gắn `user_roles` và nhật ký kiểm toán. Khác biệt là ai-service chỉ truy xuất và chấm lại, không gọi tác tử và LLM, nên kết quả là danh sách đoạn kèm điểm và số trang.

### 2.8.8. Xóa tài liệu

![Tuần tự xóa tài liệu](assets/vp/SQ_xoa_tai_lieu.png)

*Hình 2.17. Biểu đồ tuần tự chức năng Xóa tài liệu.*

`DocumentService.delete` chạy trong một giao dịch và đi qua danh sách tài liệu ba lần. Lần đầu chỉ kiểm tra: một tài liệu đang nạp làm cả yêu cầu bị từ chối với `409`. Lần thứ hai xóa vector ở ai-service; nếu một lời gọi lỗi, backend trả `502` và giao dịch không xóa dòng nào trong PostgreSQL. Lần thứ ba mới xóa tệp PDF và các bảng theo thứ tự nhiệm vụ → chunk → phiên bản → tài liệu. Tách ba vòng như vậy bảo đảm không có bản ghi bị xóa khi vector còn nằm trong Qdrant.

## 2.9. Biểu đồ hoạt động

Mỗi biểu đồ hoạt động chia làn theo bên thực hiện (người dùng, frontend, backend, ai-service), nên thấy được bước nào chạy ở đâu và nhánh lỗi dừng ở tầng nào.

### 2.9.1. Đăng nhập

![Hoạt động đăng nhập](assets/vp/HD_dang_nhap.png)

*Hình 2.18. Biểu đồ hoạt động chức năng Đăng nhập.*

Ba nút quyết định ở làn Backend tương ứng ba kiểm tra trong `AuthService.login`. Email không tồn tại và sai mật khẩu cùng trả `401` với một thông báo, để không lộ email nào có trong hệ thống.

### 2.9.2. Quản lý người dùng

![Hoạt động quản lý người dùng](assets/vp/HD_quan_ly_nguoi_dung.png)

*Hình 2.19. Biểu đồ hoạt động chức năng Quản lý người dùng.*

### 2.9.3. Tải lên và nạp tài liệu

![Hoạt động tải lên và nạp](assets/vp/HD_tai_len_nap.png)

*Hình 2.20. Biểu đồ hoạt động chức năng Tải lên và nạp tài liệu.*

Luồng tách làm hai nhánh song song sau khi tạo nhiệm vụ nạp: một nhánh trả `202` và để giao diện hỏi trạng thái mỗi 1,4 giây, nhánh kia chạy pipeline. Khi ai-service không trích xuất được, backend dùng PDFBox thay thế thay vì báo lỗi ngay.

### 2.9.4. Hỏi đáp có trích dẫn

![Hoạt động hỏi đáp](assets/vp/HD_hoi_dap.png)

*Hình 2.21. Biểu đồ hoạt động chức năng Hỏi đáp có trích dẫn.*

Cả hai nhánh cuối (có câu trả lời và từ chối) đều quay về backend để ghi nhật ký, nên mọi câu hỏi đều để lại một dòng trong `ai_audit_logs`.

### 2.9.5. Tìm kiếm ngữ nghĩa

![Hoạt động tìm kiếm](assets/vp/HD_tim_kiem.png)

*Hình 2.22. Biểu đồ hoạt động chức năng Tìm kiếm ngữ nghĩa.*

### 2.9.6. Xóa tài liệu

![Hoạt động xóa tài liệu](assets/vp/HD_xoa_tai_lieu.png)

*Hình 2.23. Biểu đồ hoạt động chức năng Xóa tài liệu.*

### 2.9.7. Vòng đời phiên bản tài liệu

![Vòng đời phiên bản](assets/vp/H2_12_hoat_dong_vong_doi_phien_ban.png)

*Hình 2.24. Biểu đồ hoạt động vòng đời của một phiên bản tài liệu.*

Một phiên bản chỉ có ba trạng thái: `PROCESSING`, `INGESTED`, `FAILED`. Nhiệm vụ nạp đi kèm có thêm số bước để giao diện hiển thị tiến trình:

| Bước | Trạng thái nhiệm vụ | Thông điệp hiển thị (rút gọn) |
| ---: | :--- | :--- |
| 1 | `PROCESSING` | Đang đọc và OCR tệp PDF |
| 2 | `PROCESSING` | Đã trích xuất N trang (OCR k trang), đang chia đoạn |
| 3 | `PROCESSING` | Đã tạo M đoạn trích, đang tạo embedding |
| 4 | `PROCESSING` | Đang ghi kho vector |
| 5 | `INGESTED` | Đã tạo M đoạn trích và đưa tài liệu vào kho vector |
| giữ nguyên | `FAILED` | Lý do lỗi thân thiện với người dùng |

*Bảng 2.18. Các bước của nhiệm vụ nạp (`IngestionService`).*

Thứ tự ở bước 5 có chủ ý: phiên bản được lưu `INGESTED` trước, rồi mới đánh dấu hiện hành và xóa vector bản cũ. Nếu làm ngược lại, luồng bất đồng bộ có thể ghi đè cờ hiện hành bằng một bản sao cũ của thực thể.

### 2.9.8. Biểu đồ trạng thái

![Trạng thái phiên bản](assets/vp/TT_phien_ban.png)

*Hình 2.25. Biểu đồ trạng thái của một phiên bản tài liệu.*

Cột `status` chỉ có ba giá trị, nhưng `INGESTED` được tách thành hai trạng thái theo cờ `is_current`, vì hai trạng thái này cho phép thao tác khác nhau: chỉ phiên bản hiện hành được nạp lại, còn phiên bản không hiện hành chỉ có thể được đặt hiện hành trở lại. Phiên bản `FAILED` không tự chuyển trạng thái; quản trị viên phải bấm Thử lại.

![Trạng thái nhiệm vụ nạp](assets/vp/TT_nhiem_vu_nap.png)

*Hình 2.26. Biểu đồ trạng thái của nhiệm vụ nạp (`ingestion_tasks`).*

Nhiệm vụ nạp đi tuần tự qua bốn bước của Bảng 2.18. Lỗi ở bất kỳ bước nào đưa nhiệm vụ về `FAILED` và giữ nguyên số bước, nên giao diện cho biết pipeline dừng ở đâu.

## 2.10. Từ phân tích đến thiết kế lớp

Mục này đi theo đúng thứ tự làm việc:

1. Từ use case rút ra **lớp phân tích** (Boundary – Control – Entity). Các lớp này chỉ gồm khái niệm, chưa có công nghệ.
2. Xếp các trách nhiệm đó vào **kiến trúc phân tầng**.
3. Chi tiết hóa từng tầng thành **biểu đồ lớp thiết kế**, có thuộc tính, phương thức và stereotype.
4. Lập **ma trận truy vết** từ use case đến API và kho dữ liệu, để mỗi lớp thiết kế đều có nguồn gốc ở yêu cầu.
5. Ghi lại các **quyết định thiết kế** cùng phương án đã loại.

Mọi thuộc tính và phương thức trong các biểu đồ ở mục 2.10.3 được bộ sinh hình `tools/vp_gen/code_model.py` đọc thẳng từ mã nguồn (Java và Python), nên hình luôn khớp với mã.

### 2.10.1. Lớp phân tích (Boundary – Control – Entity)

Phân tích dùng ba loại lớp của Jacobson:
- **Boundary**: điểm tiếp xúc với tác nhân hoặc hệ thống ngoài.
- **Control**: điều phối một kịch bản.
- **Entity**: thông tin cần lưu giữ.

Biểu đồ tuân theo quy tắc robustness: tác nhân chỉ nói chuyện với Boundary, Boundary không chạm trực tiếp Entity, mọi truy cập dữ liệu đi qua Control. Ba use case được chọn là ba luồng có nhiều quyết định nhất: hỏi đáp (M4), nạp tài liệu (M3) và quản trị cơ sở tri thức (M5).

![Lớp phân tích của use case Hỏi đáp có trích dẫn](assets/vp/PT_1_bce_hoi_dap.png)

*Hình 2.27. Lớp phân tích BCE của use case Hỏi đáp có trích dẫn.*

Kịch bản hỏi đáp (Bảng 2.15) được chia cho hai lớp điều khiển:
- *Kiểm soát quyền và tần suất*: đọc *Người dùng và vai trò*, ghi *Nhật ký kiểm toán*. Lớp này ứng với ba use case «include» ở Bảng 2.8.
- *Điều phối hỏi đáp*: chọn chiến lược theo *Luật tác tử*, rồi giao cho ba lớp điều khiển con.

Ba lớp điều khiển con là:
- *Truy xuất bằng chứng*: đọc *Đoạn tài liệu* và *Thực thể và quan hệ*.
- *Tra giá trị thuộc tính*: đọc *Dữ kiện đã giải quyết mâu thuẫn*.
- *Kiểm định và sinh câu trả lời*: là lớp duy nhất đi qua Boundary *Giao tiếp mô hình ngôn ngữ* tới mô hình ngôn ngữ bên ngoài.

Tách lớp điều phối khỏi lớp truy xuất là điểm gốc của tác tử dựa trên luật ở Chương 5.

![Lớp phân tích của use case Nạp tài liệu](assets/vp/PT_2_bce_nap_tai_lieu.png)

*Hình 2.28. Lớp phân tích BCE của use case Tải lên và nạp tài liệu.*

Use case nạp tài liệu có hai lớp điều khiển, ứng với hai thời điểm của kịch bản:
- *Kiểm tra và lưu tệp* chạy trong lúc người dùng chờ và tạo *Tài liệu*, *Phiên bản tài liệu*.
- *Điều phối nạp bất đồng bộ* chạy sau khi trả mã nhiệm vụ. Lớp này ghi *Nhiệm vụ nạp* và gọi lần lượt *Trích xuất và chia đoạn*, *Lập chỉ mục vector*, *Đồng bộ đồ thị tri thức*.

Ranh giới giữa hai lớp này chính là ranh giới giữa lời gọi đồng bộ và `@Async` ở thiết kế (Hình 2.32).

![Lớp phân tích của use case Quản trị cơ sở tri thức](assets/vp/PT_3_bce_quan_tri_kb.png)

*Hình 2.29. Lớp phân tích BCE của use case Quản trị cơ sở tri thức.*

Ở use case quản trị KB:
- *Xây dựng KB từ nguồn* đọc trang web qua Boundary *Giao tiếp trang web* và tạo *Tài liệu và đoạn*.
- *Suy diễn và bảo trì KB* điều phối ba lớp điều khiển: hợp nhất thực thể, phát hiện trùng lặp và phiên bản, giải quyết mâu thuẫn.

Cả ba lớp đều đọc cùng một Entity là *Bản thể và luật*. Ngay ở bước phân tích, luật đã là **dữ liệu** chứ không phải mã. Thiết kế giữ nguyên điều đó: luật là các node `Rule` trong Neo4j (Chương 4).

### 2.10.2. Kiến trúc phân tầng

![Kiến trúc phân tầng](assets/vp/TK2_1_kien_truc_phan_tang.png)

*Hình 2.30. Kiến trúc phân tầng của EAKWP và các lớp thuộc mỗi tầng.*

Cả ba dịch vụ được tổ chức theo năm tầng. Quy tắc phụ thuộc gồm ba điểm:
- **Mỗi tầng chỉ gọi tầng ngay dưới nó.** Trình bày → API → nghiệp vụ → truy cập dữ liệu → lưu trữ.
- **Backend và ai-service chỉ gặp nhau ở một điểm.** Các lớp Client của tầng 4 backend (`AiParseClient`, `AiIngestClient`, `AiGatewayClient`) gọi tầng API của ai-service qua HTTP nội bộ, có kèm `X-Internal-Token`. Không lớp nào của backend đọc trực tiếp Qdrant hay Neo4j, và ai-service không đọc PostgreSQL.
- **Frontend chỉ gọi backend.** Mọi yêu cầu mang JWT, và backend tự gắn vai trò trước khi chuyển sang ai-service, nên trình duyệt không thể tự khai vai trò.

Bảng 2.19 ghi cụ thể các lớp, phương thức chính và các phụ thuộc được phép. Các ngoại lệ đã biết được nêu ở cột cuối.

| Tầng | Lớp (backend / ai-service) | Phương thức chính | Phụ thuộc được phép |
| :--- | :--- | :--- | :--- |
| 1. Trình bày | `LoginPage`, `ChatPage`, `SearchPage`, `DocumentsPage`, `UploadPage`, `UsersPage` (React) | gọi `chatApi.ask`, `documentsApi.*` | Chỉ REST của backend (tầng 2) |
| 2. API | `AuthController`, `UserController`, `DocumentController`, `IngestionController`, `AiGatewayController` / router `chat`, `search`, `extract`, `ingest`, `knowledge_graph` | `login`, `upload`, `setCurrent`, `chat` / `ask_document_question`, `ingest_chunks`, `load_pdf_path` | Tầng 3. Kiểm tra quyền bằng `SecurityConfig` (backend) và `X-Internal-Token` (ai-service) |
| 3. Nghiệp vụ | `AuthService`, `UserService`, `DocumentService`, `IngestionService`, `AiGatewayService` / `RuleBasedAgent`, `RAGService`, `answer_policy`, `pipeline`, `extract`, `consistency` | `DocumentService.upload`, `IngestionService.process` (`@Async`), `AiGatewayService.chat` / `RuleBasedAgent.ask`, `RAGService.retrieve_hits`, `select_evidence`, `pipeline.maintain` | Tầng 4. Gọi ngang trong cùng tầng được phép khi chuyển sang luồng bất đồng bộ (`DocumentService` → `IngestionService`) hoặc chuyển giao chiến lược (`RuleBasedAgent` → công cụ → `RAGService`) |
| 4. Truy cập dữ liệu và tích hợp | `*Repository`, `AiParseClient`, `AiIngestClient`, `AiGatewayClient`, `AiRateLimiter`, `PdfProcessor` / `VectorRetriever`, `EmbeddingService`, `RerankerService`, `QdrantService`, `Neo4jStore`, `llm_client` | `findByDocumentIdAndCurrentTrue`, `parse`, `ingest`, `allow` / `search`, `rerank`, `graph_candidates`, `attribute_values`, `chat_completion` | Tầng 5. `Neo4jStore` chỉ chạy truy vấn có tên trong các tệp `.cypher`. Ngoại lệ: `KBAttributeTool` và `rules.match` đọc thẳng `Neo4jStore` (chỉ đọc, bỏ qua tầng 3) |
| 5. Lưu trữ | PostgreSQL, Redis, tệp PDF / Qdrant, Neo4j (KB viết bằng Cypher), API mô hình ngôn ngữ | SQL qua JPA, `INCR` / gRPC-HTTP Qdrant, Bolt + Cypher, HTTPS | Không phụ thuộc ngược lên |

*Bảng 2.19. Tầng, lớp, phương thức chính và phụ thuộc được phép.*

### 2.10.3. Biểu đồ lớp thiết kế theo module

Mỗi biểu đồ dưới đây vẽ một module, trong đó các lớp được đặt vào đúng tầng của Hình 2.30:
- stereotype lấy từ annotation Spring (`«RestController»`, `«Service»`, `«Component»`, `«Repository»`, `«Entity»`) hoặc từ vai trò trong Python (`«module»` cho module chỉ gồm hàm, `«router»` cho FastAPI router, `«Cypher»` cho tệp truy vấn của KB);
- dấu `-` là thành viên private, `+` là public;
- mũi tên nét đứt là phụ thuộc (gọi hoặc giữ tham chiếu).

Với Controller, kiểu trả về `ResponseEntity<…>` được lược bớt để hình không quá rộng. Tham số quá ba cái được thay bằng "…".

![Lớp backend: quản lý tài liệu](assets/vp/TK2_2_lop_backend_tai_lieu.png)

*Hình 2.31. Biểu đồ lớp module tài liệu của backend: truy vấn, phiên bản và PDF.*

Hình 2.31 cho thấy:
- `DocumentService` là lớp nghiệp vụ duy nhất mà hai Controller gọi.
- Mỗi Repository đứng thẳng trên Entity mà nó quản lý; bốn Entity ánh xạ bốn bảng ở mục 2.11.4.
- Quan hệ `DocumentEntity 1 : 1..* DocumentVersionEntity 1 : 0..* DocumentChunkEntity` chính là vòng đời phiên bản ở Hình 2.24.
- Thuộc tính `current` cùng phương thức `setCurrent` hiện thực ràng buộc "mỗi tài liệu có đúng một phiên bản hiện hành".

![Lớp backend: nạp tài liệu](assets/vp/TK2_3_lop_backend_nap_tai_lieu.png)

*Hình 2.32. Biểu đồ lớp luồng nạp tài liệu: từ backend sang API nội bộ của ai-service.*

Hình 2.32 hiện thực lớp phân tích ở Hình 2.28:
- `DocumentService.upload` lưu tệp, tạo phiên bản và nhiệm vụ, rồi giao `IngestionService.process` chạy `@Async`.
- `IngestionService` dùng `AiParseClient.parse` (gọi `POST /api/v1/extract`), `AiIngestClient.ingest` (gọi `POST /api/v1/ingest`) và `PdfProcessor` làm đường dự phòng khi ai-service không đọc được PDF.
- Tầng dưới cùng là hai router của ai-service nhận các lời gọi này. Đây là điểm duy nhất hai dịch vụ nối với nhau trong luồng nạp.

![Lớp backend: AI Gateway](assets/vp/TK2_4_lop_backend_ai_gateway.png)

*Hình 2.33. Biểu đồ lớp module AI Gateway của backend.*

`AiGatewayService` gom bốn trách nhiệm xuyên suốt của use case hỏi đáp và tìm kiếm, mỗi trách nhiệm giao cho một lớp riêng:
- giới hạn tần suất: `AiRateLimiter`, đếm bằng `INCR` trên Redis theo cửa sổ cố định 1 phút cho mỗi email;
- lấy người dùng hiện tại: `CurrentUser`, đọc từ `SecurityContextHolder`;
- chuyển tiếp: `AiGatewayClient`, tới router `chat` của ai-service;
- ghi kiểm toán: `AiAuditLogRepository`.

Đây là thiết kế của lớp phân tích *Kiểm soát quyền và tần suất* ở Hình 2.27.

![Lớp backend: xác thực và người dùng](assets/vp/TK2_5_lop_backend_xac_thuc.png)

*Hình 2.34. Biểu đồ lớp module xác thực và người dùng.*

`JwtAuthenticationFilter` đứng cùng tầng với Controller vì nó chặn mọi yêu cầu trước khi đến Controller. Nó dùng `JwtService` để kiểm tra token và `UserRepository` để xác nhận tài khoản còn hoạt động. `AuthService` và `UserService` dùng chung `UserRepository`; mật khẩu chỉ được lưu dưới dạng băm BCrypt trong `User.password`.

![Lớp ai-service: hỏi đáp](assets/vp/TK2_6_lop_ai_hoi_dap.png)

*Hình 2.35. Biểu đồ lớp luồng hỏi đáp của ai-service: tác tử, RAG và truy cập kho.*

Hình 2.35 là thiết kế của các lớp điều khiển ở Hình 2.27:
- `RuleBasedAgent.ask` (*Điều phối hỏi đáp*) nhận `Observation` từ `perception.perceive`, rồi hỏi `rules.match`. Hàm này chạy truy vấn `SELECT_AGENT_RULE` trên các node `AgentRule`.
- Theo luật được chọn, tác tử gọi một trong hai công cụ:
  - `RetrieveTool` → `RAGService` (*Truy xuất bằng chứng*, *Kiểm định và sinh câu trả lời*);
  - `KBAttributeTool` → `Neo4jStore.attribute_values` (*Tra giá trị thuộc tính*).
- `RAGService.retrieve_hits` gọi song song:
  - `VectorRetriever.search` (Qdrant);
  - `graph_service.graph_search`, hàm này gọi `Neo4jStore.graph_candidates` và `expand_from_chunks` (Neo4j).
- Hai kết quả được trộn bằng `_fuse_hits` (RRF). `answer_policy.select_evidence` lọc bằng chứng, cuối cùng `llm_client.chat_completion` sinh câu trả lời.
- Đường đi của một câu hỏi thật qua từng lớp này, kèm tham số Cypher và các hàng Neo4j trả về, được ghi trong `ai-service/data/eval/results/trace/trace_question.md`, sinh bằng `scripts/23_trace_question.py`.

![Lớp ai-service: cơ sở tri thức](assets/vp/TK2_7_lop_ai_tri_thuc.png)

*Hình 2.36. Biểu đồ lớp phần cơ sở tri thức của ai-service và các tệp Cypher.*

Hình 2.36 cho thấy nguyên tắc **Python đo, Cypher quyết định**:
- `extract` và `consistency` chỉ đọc văn bản và đo (thực thể, độ chồng lấp, giá trị số).
- Mọi quyết định do các truy vấn trong tầng dưới cùng thực hiện: hợp nhất, trùng lặp, chuỗi phiên bản, giải quyết mâu thuẫn và chọn luật tác tử. Các truy vấn này nằm trong `09_inference.cypher`, và đọc bản thể ở `00_ontology.cypher` cùng luật ở `08_rules.cypher`.
- `Neo4jStore` không chứa câu Cypher nào. Lớp này chỉ chạy các khối có tên mà `cypher_loader` đọc từ tệp, ví dụ `query(name)`.
- `ontology.get()` đọc bản thể từ Neo4j. Khi Neo4j không chạy, nó đọc thẳng tệp `00_ontology.cypher`, nên tri thức chỉ có một nguồn.

### 2.10.4. Ma trận truy vết

Bảng 2.20 nối mỗi use case với lớp phân tích, lớp thiết kế, API và nơi lưu dữ liệu. Đọc theo hàng để biết một yêu cầu được hiện thực ở đâu; đọc theo cột để biết một lớp hay một bảng phục vụ yêu cầu nào.

| Use case | Lớp phân tích (B / C / E) | Lớp thiết kế | API | PostgreSQL / Qdrant / Neo4j |
| :--- | :--- | :--- | :--- | :--- |
| Đăng nhập (M1) | Màn hình đăng nhập / Xác thực / Người dùng và vai trò | `LoginPage`, `AuthController.login`, `AuthService.login`, `JwtService.generateToken`, `UserRepository.findByEmail` | `POST /api/auth/login` | `users` |
| Quản lý người dùng (M1) | Màn hình người dùng / Quản lý tài khoản / Người dùng và vai trò | `UsersPage`, `UserController`, `UserService.createUser`, `updateRole`, `setActive` | `GET`, `POST /api/users`, `PATCH /api/users/{id}/role`, `/status` | `users` |
| Tải lên tài liệu mới (M2) | Màn hình tải tài liệu / Kiểm tra và lưu tệp, Điều phối nạp bất đồng bộ / Tài liệu, Phiên bản, Nhiệm vụ nạp | `UploadPage`, `DocumentController.upload`, `DocumentService.upload`, `IngestionService.process` | `POST /api/documents/upload` | `documents`, `document_versions`, `ingestion_tasks` |
| Nạp tài liệu 5 bước (M3) | Trích xuất và chia đoạn, Lập chỉ mục vector, Đồng bộ đồ thị / Đoạn tài liệu, Vector nhúng, Thực thể và quan hệ | `AiParseClient.parse`, `AiIngestClient.ingest`; ai-service `extract_pdf`, `ingest_chunks`, `QdrantService.upsert_chunks`, `sync_ingest_chunks` → `Neo4jStore.upsert_record` | `POST /api/v1/extract`, `POST /api/v1/ingest` | `document_chunks`; collection `enterprise_documents`; `Document`, `Chunk`, `Entity`, `MENTIONS` (`UPSERT_DOCUMENT`, `UPSERT_ENTITIES`) |
| Theo dõi tiến trình nạp (M3) | Màn hình tải tài liệu / Điều phối nạp / Nhiệm vụ nạp | `IngestionController.status`, `DocumentService.status` | `GET /api/ai/status/{taskId}` | `ingestion_tasks` |
| Đặt phiên bản hiện hành (M2) | Màn hình chi tiết tài liệu / Quản lý phiên bản / Phiên bản tài liệu | `DocumentController.setCurrent`, `DocumentService.setCurrent`, `IngestionService.dropSupersededVectors` | `PATCH /api/documents/versions/{id}/current` | `document_versions.is_current`; xóa điểm Qdrant của phiên bản cũ |
| Xóa tài liệu (M2) | Màn hình danh sách / Xóa tài liệu / Tài liệu, Đoạn, Vector | `DocumentService.delete`, `AiIngestClient.deleteDocumentVectors`; ai-service `delete_document_vectors`, `Neo4jStore.delete_document` | `DELETE /api/documents`, `DELETE /api/v1/ingest/documents/{id}` | 4 bảng tài liệu; Qdrant; `DELETE_DOCUMENT_CHUNKS` |
| Hỏi đáp có trích dẫn (M4) | Màn hình hỏi đáp / Kiểm soát quyền và tần suất, Điều phối hỏi đáp, Truy xuất bằng chứng, Tra giá trị thuộc tính, Kiểm định và sinh / Người dùng, Nhật ký, Đoạn, Thực thể, Dữ kiện, Luật tác tử | `ChatPage`, `AiGatewayService.chat`, `AiRateLimiter.allow`, `AiGatewayClient.post`; `chat.ask_document_question`, `RuleBasedAgent.ask`, `rules.match`, `RetrieveTool`, `KBAttributeTool`, `RAGService.retrieve_hits`, `VectorRetriever.search`, `graph_search`, `select_evidence`, `chat_completion` | `POST /api/ai/chat` → `POST /api/v1/chat/ask` | `ai_audit_logs`; Qdrant; `AgentRule` (`SELECT_AGENT_RULE`), `Entity`/`Chunk` (`GRAPH_CANDIDATES`, `EXPAND_*`), `Claim` (`ATTRIBUTE_VALUES`) |
| Tìm kiếm ngữ nghĩa (M4) | Màn hình tìm kiếm / Kiểm soát quyền, Truy xuất bằng chứng / Đoạn tài liệu | `SearchPage`, `AiGatewayService.search`, router `search`, `VectorRetriever.search` | `POST /api/ai/search` → `POST /api/v1/search` | `ai_audit_logs`; Qdrant |
| Xem trích dẫn trên PDF (M4) | Màn hình hỏi đáp / Hiển thị bằng chứng / Đoạn tài liệu | `CitationModal`, `DocumentController.chunkHighlightedPdf`, `DocumentService.renderChunkPdf`, `PdfProcessor.renderPdfWithHighlight` | `GET /api/documents/{id}/chunks/{chunkId}/highlighted` | `document_chunks.highlight_json` |
| Xem nhật ký truy vấn (M5) | Màn hình tổng quan / Kiểm toán / Nhật ký kiểm toán | `AiGatewayController.audit`, `AiGatewayService.recentAudit`, `AiAuditLogRepository` | `GET /api/ai/audit` | `ai_audit_logs` |
| Quản trị KB đồ thị (M5) | Giao diện quản trị KB / Xây dựng KB từ nguồn, Suy diễn và bảo trì KB (hợp nhất, trùng lặp, mâu thuẫn) / Tài liệu và đoạn, Thực thể, Bản thể và luật, Dữ kiện | router `knowledge_graph`, `pipeline.load_pdf_folder`, `load_links`, `merge`, `maintain`; `extract`, `consistency`; `Neo4jStore.seed_knowledge`, `infer_*` | `/api/v1/knowledge-graph/kb1/load-path`, `/kb2/load-links`, `/kb/merge`; `maintain` qua `scripts/10_build_neo4j_kb.py` | `KnowledgeBase`, `Document`, `Concept`, `Alias`, `Rule`, `AgentRule`, `Claim`; khối `ONTOLOGY_*`, `RULES_*`, `INFER_*` |
| Đánh giá cấu hình truy xuất (M5) | Giao diện quản trị / Đánh giá / Bộ câu hỏi chuẩn | router `evaluation`, `RAGService.retrieve_hits` với `flat_rag`, `graph_rag`, `hybrid_rag` | `/api/v1/eval/*` | Đọc Qdrant và Neo4j; kết quả ở `data/eval/results` |

*Bảng 2.20. Ma trận truy vết từ use case đến lớp, API và kho dữ liệu.*

Ma trận cho thấy hai điều:
- Không lớp thiết kế nào trong Hình 2.31–2.36 nằm ngoài một use case.
- Use case *Hỏi đáp có trích dẫn* là use case duy nhất chạm cả ba kho (PostgreSQL, Qdrant, Neo4j). Vì vậy Chương 4 và Chương 5 tập trung vào luồng này.

### 2.10.5. Quyết định thiết kế

| Quyết định | Phương án đã xét | Tiêu chí | Lý do chọn |
| :--- | :--- | :--- | :--- |
| Tách backend (Java) và ai-service (Python) thành hai dịch vụ | Một ứng dụng nguyên khối Python hoặc Java | Hệ sinh thái thư viện, khả năng mở rộng riêng, cô lập lỗi | Thư viện OCR, embedding và LLM chủ yếu có ở Python. Nghiệp vụ, giao dịch và phân quyền thuận tiện hơn với Spring. ai-service tốn CPU/RAM nên cần mở rộng độc lập. Lỗi của mô hình không làm sập phần quản lý tài liệu (mục 2.3.3) |
| Lưu trữ đa kho: PostgreSQL, Qdrant, Neo4j, Redis | Chỉ PostgreSQL (kèm pgvector), hoặc chỉ Neo4j (kèm chỉ mục vector) | Đúng mô hình dữ liệu, hiệu năng truy vấn đặc thù, độ phức tạp vận hành | Mỗi loại truy vấn dùng kho hợp nhất: giao dịch nghiệp vụ dùng PostgreSQL; tìm láng giềng gần dùng Qdrant (lọc payload theo quyền); duyệt nhiều bước và suy diễn dùng Neo4j; bộ đếm có thời hạn dùng Redis. Cái giá là phải giữ nhất quán qua `chunk_id` chung (mục 2.11.6) |
| Cơ sở tri thức trên Neo4j, viết bằng Cypher (bản thể, luật, suy diễn) | Luật và từ điển viết thẳng trong mã Python; RDF/OWL với bộ suy diễn | Tri thức tách khỏi mã, sửa luật không cần sửa mã, truy vết được, chi phí học | Bản thể và luật là node; suy diễn là truy vấn có tên. Đổi ưu tiên một luật trong KB là kết luận đổi theo, không sửa dòng mã nào (có kiểm thử). Cypher đủ diễn đạt các luật cần dùng mà không phải thêm một hệ OWL riêng |
| Tác tử dựa trên luật chọn chiến lược truy xuất | Luôn dùng một chiến lược (vector hoặc lai); để LLM tự chọn công cụ | Giải thích được, chi phí, độ ổn định | Mỗi quyết định ghi rõ luật nào khớp (`agent_trace`). Không tốn thêm lời gọi LLM. Bảng luật là dữ liệu trong KB nên chỉnh được theo kết quả thực nghiệm (Chương 5) |
| Truy xuất lai: vector + đồ thị trộn bằng RRF, sau đó cổng bằng chứng | Chỉ vector; chỉ đồ thị | Độ phủ, độ chính xác, khả năng dùng KB1/KB2 | Qdrant chỉ chứa tài liệu upload, còn Neo4j chứa toàn bộ KB. Đường đồ thị là cách duy nhất để KB1/KB2 vào câu trả lời. Cổng bằng chứng chặn đoạn nhiễu trước khi gọi LLM |
| Gọi giữa dịch vụ qua HTTP đồng bộ, nạp tài liệu bằng `@Async` | Hàng đợi thông điệp (RabbitMQ, Kafka) | Độ phức tạp, yêu cầu tải hiện tại | Tải hiện tại nhỏ. `@Async` cùng bảng `ingestion_tasks` đủ để theo dõi và thử lại. Hạn chế: nhiệm vụ đang chạy mất khi backend khởi động lại, nên hàng đợi được đưa vào hướng phát triển |

*Bảng 2.21. Các quyết định thiết kế chính, phương án thay thế và lý do chọn.*

## 2.11. Thiết kế cơ sở dữ liệu

### 2.11.1. Lựa chọn SQL và NoSQL

Hệ thống không dùng một loại cơ sở dữ liệu cho mọi thứ mà dùng **kết hợp SQL và NoSQL** (polyglot persistence): mỗi loại dữ liệu nằm ở kho có mô hình dữ liệu phù hợp nhất với cách nó được đọc và ghi.

| Kho | Loại | Mô hình dữ liệu | Dữ liệu lưu | Lý do chọn |
| :--- | :--- | :--- | :--- | :--- |
| PostgreSQL 15 | SQL (quan hệ) | Bảng, cột, khóa chính, ràng buộc `UNIQUE` | Người dùng, tài liệu, phiên bản, chunk, nhiệm vụ nạp, nhật ký AI | Dữ liệu nghiệp vụ có cấu trúc cố định, cần giao dịch ACID (đổi phiên bản hiện hành, xóa nhiều bảng cùng lúc), ràng buộc duy nhất (email, mã tài liệu, `chunk_id`) và truy vấn lọc, phân trang |
| Qdrant | NoSQL – cơ sở dữ liệu vector | Điểm = vector 384 chiều + payload JSON | Vector nhúng của từng chunk kèm quyền đọc | Tìm k láng giềng gần nhất theo cosine trên chỉ mục HNSW; SQL không làm được việc này hiệu quả. Payload cho phép lọc quyền ngay trong truy vấn |
| Neo4j 5 | NoSQL – cơ sở dữ liệu đồ thị | Nút, cạnh có nhãn và thuộc tính | Tài liệu, chunk, thực thể, khẳng định và quan hệ của KB (Chương 4) | Truy vấn nhiều bước nhảy (chunk → thực thể → chunk khác) bằng Cypher; nếu làm bằng SQL phải nối bảng đệ quy, khó viết và chậm |
| Redis 7 | NoSQL – key-value trong bộ nhớ | Khóa chuỗi → số nguyên, có TTL | Bộ đếm giới hạn tần suất `ai:rate:{email}:{phút}` | Tăng bộ đếm nguyên tử (`INCR`) và tự hết hạn (`EXPIRE` 2 phút) với độ trễ dưới mili giây, dùng chung cho nhiều tiến trình backend |

*Bảng 2.22. Lựa chọn SQL và NoSQL cho từng loại dữ liệu.*

Nguyên tắc phân chia: **PostgreSQL là nguồn sự thật**, ba kho NoSQL là dữ liệu dẫn xuất hoặc tạm thời. Mất Qdrant hoặc Neo4j thì dựng lại được từ PostgreSQL và tệp PDF; mất Redis chỉ làm bộ đếm về 0 (backend cho qua khi Redis lỗi, xem `AiRateLimiter`). Ngược lại, dữ liệu nghiệp vụ không bao giờ chỉ nằm ở kho NoSQL.

### 2.11.2. Mô hình dữ liệu đa kho

| Kho | Vai trò | Dữ liệu | Khóa liên kết |
| :--- | :--- | :--- | :--- |
| PostgreSQL | Nguồn sự thật, giao dịch | Người dùng, tài liệu, phiên bản, chunk, nhiệm vụ nạp, nhật ký AI | `documents.id`, `document_versions.id`, `document_chunks.chunk_id` |
| Kho tệp | Bản gốc | Tệp PDF của mọi phiên bản, tên UUID | `document_versions.storage_path` |
| Qdrant | Chỉ mục vector dẫn xuất | Vector 384 chiều + payload của từng chunk | point id = UUIDv5(`chunk_id`) |
| Neo4j | Đồ thị dẫn xuất | Tài liệu, chunk, thực thể, quan hệ (Chương 4) | `Chunk.chunk_id`, `Document.doc_id` = `documents.id` |

*Bảng 2.23. Phân vai các kho dữ liệu.*

Một định danh `chunk_id` sinh ở backend đi xuyên qua ba kho. Nhờ vậy, khi Qdrant hoặc Neo4j trả về một đoạn, backend tìm được đúng dòng `document_chunks`, đúng phiên bản và đúng tệp PDF để mở và tô vàng.

### 2.11.3. Sơ đồ thực thể – quan hệ

![ERD PostgreSQL](assets/vp/H2_14_erd_postgresql.png)

*Hình 2.37. Sơ đồ thực thể – quan hệ của cơ sở dữ liệu PostgreSQL (Flyway V1–V2).*

Lược đồ do Flyway quản lý: `V1__baseline.sql` tạo năm bảng gốc, `V2__document_access_and_ai_audit.sql` thêm cột `documents.allowed_roles` và bảng `ai_audit_logs`. Hibernate chạy ở chế độ `validate`, tức chỉ kiểm tra thực thể khớp lược đồ chứ không tự sửa lược đồ. Sơ đồ ghi kiểu theo kiểu chung của Visual Paradigm: `char(36)` tương ứng `uuid`, `bit` tương ứng `boolean`, `clob` tương ứng `text` của PostgreSQL.

Năm quan hệ một – nhiều được vẽ với biểu tượng khóa ngoại ở cột con: `documents` → `document_versions`, `document_chunks`, `ingestion_tasks` qua `document_id`, và `document_versions` → `document_chunks`, `ingestion_tasks` qua `version_id`. Bảng `ai_audit_logs` đứng riêng: mỗi dòng là ảnh chụp tại thời điểm hỏi (email, vai trò, câu hỏi), không trỏ tới `users` hay `documents`, nên xóa tài liệu hoặc người dùng không làm mất nhật ký.

Các quan hệ này là **khóa ngoại logic**: lược đồ không khai báo `FOREIGN KEY` vật lý, toàn vẹn tham chiếu do `DocumentService` bảo đảm (ví dụ xóa theo thứ tự nhiệm vụ → chunk → phiên bản → tài liệu trong một giao dịch). Lựa chọn này giữ cho thao tác xóa hàng loạt và nạp lại đơn giản; cái giá là ràng buộc nằm ở mã nguồn chứ không ở CSDL. Bổ sung khóa ngoại vật lý là một bước cải tiến được nêu ở mục 2.14.

### 2.11.4. Từ điển dữ liệu

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `id` | `uuid` | PK | Định danh |
| `email` | `varchar(255)` | NOT NULL, UNIQUE | Tên đăng nhập |
| `full_name` | `varchar(255)` | NOT NULL | Họ tên |
| `password` | `varchar(255)` | NOT NULL | Mật khẩu đã băm BCrypt |
| `role` | `varchar(255)` | NOT NULL | `EMPLOYEE`, `MANAGER`, `IT_SUPPORT`, `ADMIN` |
| `active` | `boolean` | | `false` là bị khóa |
| `created_at` | `timestamp` | NOT NULL | Thời điểm tạo |

*Bảng 2.24. Bảng `users`.*

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `id` | `uuid` | PK | Định danh, cũng là `document_id` trong Qdrant và Neo4j |
| `document_code` | `varchar(64)` | NOT NULL, UNIQUE | Mã tài liệu do quản trị viên đặt |
| `title` | `varchar(255)` | NOT NULL | Tiêu đề |
| `category` | `varchar(64)` | NOT NULL | Danh mục (Nội quy, Quy chế, Chính sách IT, Hướng dẫn) |
| `allowed_roles` | `varchar(255)` | NOT NULL, mặc định `'*'` | Các vai trò được đọc, phân tách bằng dấu phẩy |
| `created_by` | `varchar(255)` | NOT NULL | Người tạo |
| `created_at`, `updated_at` | `timestamp` | NOT NULL | Thời điểm tạo, cập nhật |

*Bảng 2.25. Bảng `documents`.*

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `id` | `uuid` | PK | Định danh phiên bản |
| `document_id` | `uuid` | NOT NULL, index | Tài liệu sở hữu |
| `version_number` | `integer` | NOT NULL | Số thứ tự phiên bản, bắt đầu từ 1 |
| `status` | `varchar(32)` | NOT NULL | `PROCESSING`, `INGESTED`, `FAILED` |
| `is_current` | `boolean` | NOT NULL, index cùng `document_id` | Phiên bản hiện hành, mỗi tài liệu một bản |
| `page_count`, `chunk_count` | `integer` | NOT NULL | Số trang, số chunk |
| `file_hash` | `varchar(64)` | NOT NULL | SHA-256 của tệp |
| `file_name` | `varchar(255)` | NOT NULL | Tên tệp gốc |
| `storage_path` | `varchar(1024)` | NOT NULL | Đường dẫn tệp trên máy chủ |
| `error_message` | `varchar(2000)` | | Lý do lỗi khi `FAILED` |
| `created_by`, `created_at` | `varchar(255)`, `timestamp` | NOT NULL | Người tải lên, thời điểm |

*Bảng 2.26. Bảng `document_versions`.*

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `id` | `uuid` | PK | Định danh dòng |
| `document_id`, `version_id` | `uuid` | NOT NULL, index | Tài liệu và phiên bản |
| `chunk_id` | `varchar(128)` | NOT NULL, UNIQUE | Định danh chunk dùng chung với Qdrant, Neo4j |
| `chunk_index` | `integer` | NOT NULL | Thứ tự trong phiên bản |
| `vector_id` | `varchar(128)` | NOT NULL | Định danh điểm trong Qdrant |
| `page_start`, `page_end` | `integer` | NOT NULL | Khoảng trang |
| `heading_level` | `integer` | NOT NULL | Cấp đề mục (Phần, Chương, Điều, ...) |
| `section_path` | `varchar(512)` | NOT NULL | Đường dẫn mục, ví dụ "Chương IV > Điều 16" |
| `content` | `text` | NOT NULL | Nội dung chunk |
| `highlight_json` | `text` | | Tọa độ dòng để tô vàng trên PDF |

*Bảng 2.27. Bảng `document_chunks`.*

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `id` | `varchar(64)` | PK | `taskId` trả cho giao diện |
| `document_id`, `version_id` | `uuid` | NOT NULL, index `document_id` | Tài liệu và phiên bản đang nạp |
| `status` | `varchar(32)` | NOT NULL | `PROCESSING`, `INGESTED`, `FAILED` |
| `step` | `integer` | NOT NULL | Bước 1–5 |
| `chunk_count` | `integer` | NOT NULL | Số chunk đã tạo |
| `message` | `varchar(2000)` | | Thông điệp tiến trình hoặc lỗi |
| `updated_at` | `timestamp` | NOT NULL | Lần cập nhật cuối |

*Bảng 2.28. Bảng `ingestion_tasks`.*

| Cột | Kiểu | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `id` | `uuid` | PK | Định danh |
| `user_email`, `user_role` | `varchar(255)`, `varchar(64)` | NOT NULL | Người gọi và vai trò lúc gọi |
| `action` | `varchar(32)` | NOT NULL | `CHAT` hoặc `SEARCH` |
| `query_text` | `varchar(2000)` | NOT NULL | Câu hỏi hoặc từ khóa |
| `document_id` | `varchar(64)` | | Tài liệu được lọc (nếu có) |
| `status` | `varchar(32)` | NOT NULL | `OK`, `ERROR`, `RATE_LIMITED` |
| `model_used` | `varchar(128)` | | Mô hình đã trả lời |
| `result_count` | `integer` | NOT NULL | Số trích dẫn hoặc kết quả |
| `latency_ms` | `bigint` | NOT NULL | Độ trễ đầu–cuối tại backend |
| `created_at` | `timestamp` | NOT NULL, index giảm dần | Thời điểm gọi |

*Bảng 2.29. Bảng `ai_audit_logs`.*

### 2.11.5. Cấu trúc payload trong Qdrant

Mỗi chunk là một điểm trong collection `enterprise_documents` (vector 384 chiều, khoảng cách cosine). Payload do `AiIngestClient` dựng và được dùng để lọc ngay trong truy vấn:

| Trường | Nguồn | Dùng để |
| :--- | :--- | :--- |
| `chunk_id`, `content` | `document_chunks` | Trả về đoạn và nối lại với PostgreSQL |
| `document_id`, `document_code`, `title`, `document_type` | `documents` | Lọc theo tài liệu, hiển thị nguồn |
| `version_id`, `version_number` | `document_versions` | Xóa vector của một phiên bản |
| `allowed_roles` | `documents.allowed_roles` | Lọc quyền trong truy vấn |
| `page_start`, `page_end`, `chunk_index`, `section_path` | `document_chunks` | Trích dẫn trang và mục |

*Bảng 2.30. Payload của một điểm trong Qdrant.*

![Cấu trúc Qdrant và Redis](assets/vp/CSDL_qdrant_redis.png)

*Hình 2.38. Cấu trúc dữ liệu NoSQL: collection Qdrant và khóa Redis.*

Hình trên vẽ lại Bảng 2.30 cùng khóa Redis dưới dạng sơ đồ để đặt cạnh ERD. Hai kho này không có quan hệ giữa các bản ghi: Qdrant liên kết về PostgreSQL qua `chunk_id`, `document_id`, `version_id`; khóa Redis chỉ sống 120 giây.

![Lược đồ Neo4j](assets/vp/CSDL_neo4j.png)

*Hình 2.39. Lược đồ đồ thị Neo4j: các loại nút và quan hệ chính.*

Trong Neo4j, mỗi hộp là một nhãn nút và mỗi đường nối là một loại cạnh. `Document.doc_id` bằng `documents.id` và `Chunk.chunk_id` bằng `document_chunks.chunk_id`, nên một kết quả truy xuất đồ thị vẫn mở được đúng trang PDF. Các thuộc tính và cách xây dựng đồ thị được trình bày ở Chương 4.

### 2.11.6. Nhất quán giữa các kho

Hệ thống không dùng giao dịch phân tán. Nhất quán giữa PostgreSQL, Qdrant và Neo4j được giữ bằng bốn quy tắc:

1. **Ghi idempotent.** Point id trong Qdrant là UUIDv5 của `chunk_id`, nên nạp lại cùng một chunk ghi đè chứ không nhân bản.
2. **Thứ tự xóa an toàn.** Khi xóa tài liệu, vector và nút đồ thị bị xóa trước; chỉ khi ai-service xác nhận mới xóa dữ liệu quan hệ. Nếu bước đầu lỗi, không có gì bị xóa (kịch bản 2.7.8).
3. **Phiên bản cũ rời chỉ mục khi bản mới sẵn sàng.** Vector của phiên bản cũ chỉ bị xóa sau khi phiên bản mới đã `INGESTED`, nên không có khoảng thời gian tài liệu "biến mất" khỏi hỏi đáp. Khi quay về một phiên bản cũ, chiều ngược lại cũng đúng: vector của nó được ghi lại trước, rồi mới đổi cờ hiện hành.
4. **Dựng lại được.** Qdrant và Neo4j là dữ liệu dẫn xuất: nạp lại (CN3.6) hoặc các script ở Chương 4 dựng lại chỉ mục từ PostgreSQL và tệp PDF.

## 2.12. Thiết kế giao diện lập trình (API)

### 2.12.1. API công khai của backend

| Nhóm | Phương thức và đường dẫn | Quyền | Chức năng |
| :--- | :--- | :--- | :--- |
| Xác thực | `POST /api/auth/register`, `POST /api/auth/login` | Công khai | CN1.2, CN1.1 |
| Người dùng | `GET /api/users`, `POST /api/users`, `PATCH /api/users/{id}/role`, `PATCH /api/users/{id}/status` | ADMIN | CN1.3–CN1.6 |
| Tài liệu | `GET /api/documents?q=&category=&status=`, `GET /api/documents/{id}`, `GET /api/documents/{id}/versions`, `GET /api/documents/{id}/chunks` | Đã đăng nhập, lọc theo `allowed_roles` | CN2.1–CN2.3 |
| | `GET /api/documents/{id}/file` | Đã đăng nhập | CN2.4 |
| | `GET /api/documents/{id}/chunks/{chunkId}/preview`, `.../highlighted` | Đã đăng nhập | CN4.3 |
| | `POST /api/documents/upload`, `POST /api/documents/{id}/versions` | ADMIN, trả `202` | CN2.5, CN2.6 |
| | `PATCH /api/documents/versions/{id}/current` | ADMIN | CN2.7 |
| | `POST /api/documents/versions/{id}/retry`, `.../reindex` | ADMIN, trả `202` | CN3.5, CN3.6 |
| | `DELETE /api/documents` (thân là danh sách id) | ADMIN | CN2.8 |
| AI | `POST /api/ai/chat`, `POST /api/ai/search` | Đã đăng nhập, 30 lần/phút | CN4.1, CN4.2 |
| | `GET /api/ai/status/{taskId}` | Đã đăng nhập | CN3.4 |
| | `GET /api/ai/health` | Đã đăng nhập | CN5.2 |
| | `GET /api/ai/audit?limit=` | ADMIN | CN5.1 |

*Bảng 2.31. API công khai của backend.*

### 2.12.2. API nội bộ của ai-service

Mọi endpoint dưới đây (trừ `/health`) yêu cầu header `X-Internal-Token`; chỉ backend và công cụ quản trị nội bộ gọi được.

| Phương thức và đường dẫn | Bên gọi | Chức năng |
| :--- | :--- | :--- |
| `POST /api/v1/extract` | `AiParseClient` | Đọc, OCR, chia đoạn, trả tọa độ tô vàng |
| `POST /api/v1/ingest` | `AiIngestClient` | Nhúng, ghi Qdrant và đồng bộ Neo4j |
| `DELETE /api/v1/ingest/documents/{id}?version_id=` | `AiIngestClient` | Xóa vector và nút đồ thị của tài liệu hoặc một phiên bản |
| `POST /api/v1/chat/ask` | `AiGatewayService` | Hỏi đáp qua tác tử |
| `GET /api/v1/chat/agent/rules` | Quản trị | Bảng luật của tác tử (Chương 5) |
| `POST /api/v1/search`, `GET /api/v1/search/stats` | `AiGatewayService` | Tìm kiếm ngữ nghĩa, thống kê collection |
| `/api/v1/knowledge-graph/*` | Quản trị | Khởi tạo lược đồ, nạp KB1, KB2, gộp, thống kê (Chương 4) |
| `/api/v1/eval/*` | Quản trị | Chạy và so sánh cấu hình truy xuất |
| `GET /health`, `/health/dependencies`, `/api/v1/metrics/latency` | Docker, vận hành | Sức khỏe, phụ thuộc, độ trễ p50/p95 từng bước |

*Bảng 2.32. API nội bộ của ai-service.*

### 2.12.3. Quy ước chung

- Dữ liệu trao đổi là JSON UTF-8; tải tệp dùng `multipart/form-data`.
- Xác thực bằng `Authorization: Bearer <JWT>`, trừ `/api/auth/**`.
- Lỗi luôn có dạng `{"message": "..."}` với thông điệp tiếng Việt hiển thị thẳng cho người dùng; mã HTTP phản ánh loại lỗi (`400` đầu vào, `401` chưa xác thực, `403` không đủ quyền, `404` không tìm thấy, `409` xung đột trạng thái, `413` tệp quá lớn, `429` quá tần suất, `502` dịch vụ AI lỗi).
- Tác vụ dài trả `202 Accepted` kèm `taskId`; kết quả đọc qua `GET /api/ai/status/{taskId}`.

## 2.13. Thiết kế giao diện

Giao diện là một ứng dụng trang đơn (React) dùng chung một khung: thanh điều hướng bên trái theo vai trò, thanh tiêu đề có ô tìm nhanh, vùng nội dung và thanh trạng thái phía dưới (tình trạng ai-service, độ trễ, số vector, mô hình nhúng).

![Bố cục chung](assets/ui/06_tong_quan.png)

*Hình 2.40. Bố cục chung của giao diện, minh họa bằng trang Tổng quan.*

| Màn hình | Đường dẫn | Vai trò | Chức năng |
| :--- | :--- | :--- | :--- |
| Đăng nhập | `/login` | Công khai | CN1.1 |
| Tổng quan | `/dashboard` | Đã đăng nhập | Số liệu kho, tài liệu mới, trạng thái hệ thống |
| Trợ lý AI | `/chat` | Đã đăng nhập | CN4.1, CN4.3 |
| Tìm kiếm tri thức | `/search` | Đã đăng nhập | CN4.2 |
| Kho tài liệu | `/documents` | Đã đăng nhập | CN2.1, CN2.8 |
| Chi tiết tài liệu | `/documents/:id` | Đã đăng nhập | CN2.2–CN2.4, CN2.6, CN2.7, CN3.5, CN3.6 |
| Tải tài liệu mới | `/documents/upload` | ADMIN | CN2.5, CN3.4 |
| Người dùng | `/users` | ADMIN | CN1.3–CN1.6 |

*Bảng 2.33. Các màn hình chính và chức năng tương ứng.*

Màn hình chỉ dành cho `ADMIN` được chặn hai lớp: frontend không hiện mục menu và chuyển sang trang `/forbidden` (`RequireRole`), backend vẫn kiểm tra vai trò ở mỗi yêu cầu. Ảnh chụp các màn hình khi chạy thật được trình bày ở Chương 6.

## 2.14. KẾT LUẬN

Chương 2 đã trả lời sáu vấn đề đặt ra ở đầu chương:

- **P1:** hệ thống được phân rã thành tám container theo kiến trúc microservice. Backend Spring Boot là cổng duy nhất của người dùng và sở hữu PostgreSQL. ai-service FastAPI sở hữu Qdrant và Neo4j và không mở ra ngoài.
- **P2:** bốn tác nhân, năm module, 28 chức năng được đặc tả bằng một biểu đồ use case tổng quan và năm biểu đồ use case chi tiết có quan hệ `include` và `extend`.
- **P3:** tám kịch bản chuẩn và ngoại lệ, với thông điệp lỗi trùng với mã nguồn, làm căn cứ cho kiểm thử chấp nhận.
- **P4:** tám biểu đồ tuần tự theo đúng tám kịch bản, bảy biểu đồ hoạt động có làn, hai biểu đồ trạng thái, biểu đồ triển khai, biểu đồ gói và biểu đồ lớp ba tầng. Tác vụ nạp dài được tách khỏi yêu cầu HTTP bằng `202 Accepted` và bảng `ingestion_tasks`.
- **P5:** dữ liệu được chia theo mô hình phù hợp: SQL (PostgreSQL) là nguồn sự thật cho dữ liệu nghiệp vụ, NoSQL gồm Qdrant (vector), Neo4j (đồ thị) và Redis (key-value). Cơ sở dữ liệu quan hệ gồm 6 bảng theo đúng lược đồ Flyway, kèm từ điển dữ liệu; payload Qdrant mang sẵn quyền đọc; một `chunk_id` xuyên suốt ba kho và bốn quy tắc giữ nhất quán khi không có giao dịch phân tán.
- **P6:** 24 endpoint công khai và các nhóm endpoint nội bộ, cùng một quy ước lỗi thống nhất.

Thiết kế còn ba hạn chế được ghi nhận. Thứ nhất, toàn vẹn tham chiếu do mã nguồn bảo đảm, chưa có khóa ngoại vật lý. Thứ hai, nạp tài liệu chạy bất đồng bộ trong một tiến trình backend, chưa có hàng đợi nên chưa mở rộng ngang được. Thứ ba, lịch sử hỏi đáp chỉ lưu trong trình duyệt. Ba hướng cải tiến tương ứng là thêm `FOREIGN KEY` bằng một migration Flyway mới, chuyển `ingestion_tasks` sang một hàng đợi thông điệp, và thêm bảng hội thoại phía máy chủ.

Các chương sau đi sâu vào từng khối của kiến trúc này: Chương 3 chọn mô hình nhúng cho bước "tạo embedding", Chương 4 xây dựng cơ sở tri thức đồ thị phía sau ai-service, và Chương 5 trình bày cách các module được nối với nhau bằng mã nguồn cùng tác tử hỏi đáp.

<!-- PAGEBREAK -->

