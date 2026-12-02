# CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG EAKWP THEO KIẾN TRÚC MICROSERVICE

## 2.1. Vấn đề đặt ra và phạm vi giải quyết

EAKWP (Enterprise AI Knowledge Workspace Platform) là trợ lý tri thức nội bộ của doanh nghiệp. Nhân viên đặt câu hỏi bằng tiếng Việt; hệ thống trả lời dựa trên tài liệu của công ty và chỉ ra đúng đoạn, đúng trang làm căn cứ. Chương này phân tích yêu cầu và thiết kế hệ thống theo UML [@uml], xoay quanh sáu vấn đề ở Bảng 2.1.

| Mã | Vấn đề | Mục giải quyết |
| :--- | :--- | :--- |
| P1 | Chia hệ thống thành những dịch vụ nào, các dịch vụ trao đổi với nhau ra sao? | 2.3 |
| P2 | Ai dùng hệ thống, mỗi vai trò làm được gì, chức năng thuộc module nào? | 2.2, 2.4–2.6 |
| P3 | Luồng chuẩn và luồng ngoại lệ của từng chức năng chính? | 2.7 |
| P4 | Các lớp và dịch vụ phối hợp theo trình tự nào; tác vụ chạy lâu được xử lý thế nào? | 2.8–2.10 |
| P5 | Dữ liệu nghiệp vụ, vector và đồ thị lưu ở đâu; giữ nhất quán giữa các kho bằng cách nào? | 2.11 |
| P6 | Mỗi dịch vụ công bố API nào, ai được gọi, lỗi trả về theo quy ước nào? | 2.12 |

*Bảng 2.1. Sáu vấn đề thiết kế của chương.*

## 2.2. Yêu cầu hệ thống

### 2.2.1. Tác nhân

| Tác nhân | Vai trò trong hệ thống | Quyền chính |
| :--- | :--- | :--- |
| Người dùng | `EMPLOYEE`, `IT_SUPPORT` | Đăng nhập, xem tài liệu được phép, hỏi đáp có trích dẫn, tìm kiếm, xem tệp gốc, xem lịch sử hội thoại và đánh giá câu trả lời |
| Quản lý | `MANAGER`, kế thừa Người dùng | Duyệt hoặc từ chối phiên bản tài liệu; duyệt đề xuất câu hỏi kiểm thử |
| Quản trị viên | `ADMIN`, kế thừa Quản lý | Quản lý tài khoản; tải lên, gắn nhãn, ngừng hiệu lực, xóa tài liệu; giám sát AI; quản trị cơ sở tri thức; thấy mọi tài liệu |
| Dịch vụ AI | ai-service | Trích xuất, chia đoạn, nhúng, lưu vector và đồ thị; truy xuất và trả lời |
| Mô hình ngôn ngữ (LLM) | Hệ thống ngoài: Groq, Gemini, OpenRouter, DeepSeek, Anthropic hoặc Ollama chạy cục bộ | Viết câu trả lời từ các đoạn trích đã được chọn |

*Bảng 2.2. Các tác nhân của hệ thống EAKWP.*

Các vai trò khác nhau trước hết ở quyền đọc tài liệu. Mỗi tài liệu có danh sách vai trò được đọc (`allowed_roles`, ví dụ `EMPLOYEE,MANAGER` hoặc `*`), và người dùng chỉ thấy tài liệu có vai trò của mình. Quy tắc này được áp dụng cả ở danh sách tài liệu và trong truy vấn Qdrant, Neo4j khi hỏi đáp.

### 2.2.2. Yêu cầu chức năng

Yêu cầu chức năng được gom thành năm module; chi tiết từng chức năng ở Bảng 2.6.

1. M1. Xác thực và người dùng: đăng nhập, hồ sơ cá nhân, đổi mật khẩu; quản trị viên cấp và quản lý tài khoản. Hệ thống nội bộ không có tự đăng ký.
2. M2. Quản lý tài liệu: xem, lọc, tải lên, tạo phiên bản, đặt hiện hành, xóa; gắn nhãn, duyệt phiên bản, ngừng hiệu lực tài liệu.
3. M3. Nạp và xử lý tài liệu: đưa tệp qua năm bước để thành tri thức truy xuất được; theo dõi tiến trình, thử lại, nạp lại.
4. M4. Hỏi đáp và tìm kiếm: hỏi đáp có trích dẫn theo tab chủ đề, tìm kiếm ngữ nghĩa, xem bằng chứng trên tệp gốc, xem vết xử lý của tác tử, lịch sử hội thoại.
5. M5. Giám sát và tri thức: trạng thái dịch vụ AI, nhật ký và giám sát truy vấn, quản trị cơ sở tri thức đồ thị, đánh giá truy xuất, duyệt đề xuất câu hỏi kiểm thử.

### 2.2.3. Yêu cầu phi chức năng

| Nhóm | Yêu cầu | Cách đáp ứng |
| :--- | :--- | :--- |
| Bảo mật | Chỉ người đã xác thực được gọi API; mật khẩu không lưu dạng rõ | JWT ký HMAC, hạn 1 giờ; mật khẩu băm BCrypt; mật khẩu tạm phải đổi ở lần đăng nhập đầu; đổi mật khẩu làm mọi token cũ hết hiệu lực |
| Bảo mật | Khóa tài khoản hay đổi vai trò có hiệu lực ngay | api-gateway hỏi identity-service trước mỗi yêu cầu có token (mục 2.3.3) |
| Bảo mật | Dịch vụ nội bộ không bị gọi từ ngoài | Chỉ frontend và api-gateway mở cổng; đường dẫn `/internal/**` không có tuyến qua gateway và đòi hỏi `X-Internal-Token` |
| Phân quyền dữ liệu | Không lộ tài liệu ngoài quyền, kể cả qua câu trả lời AI | assistant-service gắn vai trò của người hỏi vào yêu cầu; Qdrant và Neo4j lọc theo `allowed_roles` ngay trong truy vấn |
| An toàn AI | Chống chèn lệnh; tài liệu mật không rời công ty | Đoạn trích được rào trong thẻ `<tai_lieu>`; nhà cung cấp LLM được chọn theo độ mật tài liệu (Chương 5) |
| Đáp ứng | Tải lên không làm treo giao diện | Trả `202 Accepted` kèm mã nhiệm vụ; việc nạp chạy trên nhóm luồng riêng |
| Tin cậy | Không mất tác vụ hay sự kiện khi một dịch vụ khởi động lại | Bảng `ingestion_tasks` là hàng đợi bền; sự kiện đi qua bảng outbox (mục 2.3.3) |
| Chống lạm dụng | Một người không chiếm hết tài nguyên AI | 30 yêu cầu/phút/người đếm bằng Redis; vượt ngưỡng trả `429` |
| Truy vết | Biết ai hỏi gì, câu trả lời dựa vào đâu | Bảng `ai_audit_logs` (dữ liệu cá nhân trong câu hỏi được che); mỗi câu trả lời lưu kèm trích dẫn và vết tác tử; mã `X-Request-Id` xuyên qua mọi dịch vụ |
| Giới hạn đầu vào | Tránh tệp và câu hỏi bất thường | PDF, DOCX, XLSX, Markdown, HTML, TXT, tối đa 25 MB, kiểm tra byte đầu tệp; câu hỏi tối đa 2.000 ký tự |
| Triển khai | Dựng lại được trên máy khác | `docker compose up -d`; lược đồ mỗi cơ sở dữ liệu do Flyway quản lý, Hibernate chỉ kiểm tra |

*Bảng 2.3. Yêu cầu phi chức năng và cách đáp ứng.*

## 2.3. Kiến trúc microservice

### 2.3.1. Nguyên tắc phân rã

Kiến trúc microservice chia ứng dụng thành các dịch vụ nhỏ, triển khai độc lập, mỗi dịch vụ quanh một năng lực nghiệp vụ và sở hữu dữ liệu của riêng nó. EAKWP được phân rã theo bốn nguyên tắc.

Thứ nhất, ranh giới dịch vụ trùng với ranh giới ngữ cảnh nghiệp vụ (bounded context). Tài khoản và quyền là một ngữ cảnh (identity-service); tài liệu, phiên bản và việc duyệt là một ngữ cảnh (document-service); hội thoại với trợ lý, bộ đệm và nhật ký AI là một ngữ cảnh (assistant-service); các nghiệp vụ văn phòng và thông báo là ngữ cảnh thứ tư (workplace-service). Phần AI (OCR, mô hình nhúng, đồ thị, tác tử) viết bằng Python thành ai-service.

Thứ hai, mỗi dịch vụ có cơ sở dữ liệu riêng (database per service) [@richardson]. Bốn dịch vụ Java dùng bốn cơ sở dữ liệu `identity_db`, `document_db`, `assistant_db`, `workplace_db` trên cùng một máy chủ PostgreSQL; không dịch vụ nào đọc bảng của dịch vụ khác. Qdrant và Neo4j thuộc ai-service. Cần dữ liệu của dịch vụ khác thì gọi API hoặc giữ bản sao cập nhật bằng sự kiện.

Thứ ba, người dùng chỉ đi qua một cổng (API gateway) [@richardson]. api-gateway chuyển yêu cầu tới đúng dịch vụ, kiểm tra tài khoản một lần ở cửa vào và gắn mã yêu cầu để truy vết.

Thứ tư, thay đổi được lan truyền bằng sự kiện bất đồng bộ. Truy vấn cần trả lời ngay (hỏi đáp, trích xuất tệp) dùng REST đồng bộ; còn thông tin "đã có thay đổi" (người dùng được sửa, chỉ mục vector đổi, có phiên bản chờ duyệt) đi qua RabbitMQ.

### 2.3.2. Các dịch vụ

![Kiến trúc microservice của EAKWP](assets/vp/H2_1_kien_truc_microservice.png)

*Hình 2.1. Kiến trúc microservice của EAKWP: các dịch vụ, kho dữ liệu và giao thức kết nối.*

Hàng trên của Hình 2.1 là đường vào: trình duyệt tải ứng dụng React từ frontend (Nginx), mọi lời gọi `/api` và `/ws` được Nginx chuyển tới api-gateway. Hàng giữa là bốn dịch vụ Java, mỗi dịch vụ nối với cơ sở dữ liệu của mình và với RabbitMQ. Hàng dưới là ai-service cùng các kho của nó; document-service, assistant-service và workplace-service gọi ai-service qua HTTP nội bộ.

| Container | Công nghệ | Cổng | Dữ liệu sở hữu | Vai trò |
| :--- | :--- | :--- | :--- | :--- |
| `frontend` | React 19, TypeScript, Nginx | 3000 (mở) | — | Giao diện; chuyển `/api`, `/ws` tới gateway |
| `api-gateway` | Spring Cloud Gateway, Spring Boot 4.2 | 8080 (mở) | — | Định tuyến, kiểm tra tài khoản, `X-Request-Id` |
| `identity-service` | Spring Boot 4.1, Java 17 | 8081 | `identity_db` | Đăng nhập, JWT, tài khoản, hồ sơ |
| `document-service` | Spring Boot 4.1 | 8082 | `document_db`, kho tệp gốc | Tài liệu, phiên bản, duyệt, nạp |
| `assistant-service` | Spring Boot 4.1 | 8083 | `assistant_db`, Redis | Hỏi đáp, tìm kiếm, lịch sử, nhật ký AI |
| `workplace-service` | Spring Boot 4.1 | 8084 | `workplace_db` | Văn phòng, thông báo qua WebSocket |
| `ai-service` | FastAPI, Python 3.11 | 8001 | Qdrant, Neo4j, mô hình nhúng | Trích xuất, nhúng, truy xuất, tác tử |
| `postgres` | PostgreSQL 15 | 5432 | Bốn cơ sở dữ liệu | — |
| `redis` | Redis 7 | 6379 | Bộ đếm tần suất, bộ đệm câu trả lời | — |
| `rabbitmq` | RabbitMQ 4.4 | 5672 | Exchange `enterprise.events` | Chuyển sự kiện |
| `qdrant` | Qdrant 1.19 | 6333 | Collection `enterprise_documents` | Tìm kiếm vector |
| `neo4j` | Neo4j 5.26 Community | 7687 | Đồ thị tri thức (Chương 4) | Truy vấn đồ thị |
| `ollama` | Ollama 0.12 (tùy chọn) | 11434 | Mô hình chạy cục bộ | LLM cho tài liệu mật |

*Bảng 2.4. Các container, dữ liệu sở hữu và vai trò.*

Chỉ frontend và api-gateway mở cổng ra ngoài; các dịch vụ còn lại chỉ nghe trong mạng Docker hoặc trên `127.0.0.1`. Ollama chỉ chạy khi bật profile `local-llm`.

### 2.3.3. Giao tiếp giữa các dịch vụ

Về xác thực, JWT do identity-service ký, mang email (`sub`) và ba claim `uid`, `name`, `role`. Trước khi chuyển một yêu cầu có token, bộ lọc `AccountCheckFilter` của api-gateway gọi `GET /internal/auth/check` của identity-service. Lời gọi này từ chối (`401`) nếu chữ ký sai, tài khoản không còn, bị khóa, vai trò hoặc mã người dùng khác với trong token, hay token được cấp trước lần đổi mật khẩu gần nhất; trả `403 PASSWORD_CHANGE_REQUIRED` nếu tài khoản còn mật khẩu tạm và đường dẫn không phải `/api/me`. Các dịch vụ phía sau chỉ kiểm tra chữ ký và đọc vai trò từ claim. Gateway cũng xóa mọi `X-Internal-Token` do bên ngoài gửi và gắn `X-Request-Id` cho mỗi yêu cầu.

Các lời gọi đồng bộ giữa dịch vụ gồm: document-service gọi ai-service để trích xuất tệp (`/api/v1/extract`), ghi và xóa vector (`/api/v1/ingest`); assistant-service gọi ai-service để hỏi đáp và tìm kiếm; workplace-service đọc danh bạ của identity-service khi khởi động. Mọi lời gọi nội bộ kèm `X-Internal-Token`.

Ngoài các lời gọi đồng bộ, ba loại sự kiện đi qua topic exchange `enterprise.events` của RabbitMQ, dùng giao thức AMQP 0-9-1:

| Sự kiện | Dịch vụ phát | Dịch vụ nhận | Tác dụng |
| :--- | :--- | :--- | :--- |
| `user.upserted` | identity-service, khi tạo, sửa, đổi vai trò, khóa tài khoản | workplace-service | Cập nhật bản sao chỉ đọc `user_directory` |
| `document.index-changed` | document-service, sau khi ghi hoặc xóa vector | assistant-service | Tăng `ai:answers:version`, mọi câu trả lời trong bộ đệm hết hiệu lực |
| `notification.requested` | document-service, khi có phiên bản chờ duyệt | workplace-service | Tạo thông báo cho người duyệt và đẩy qua WebSocket |

*Bảng 2.5. Các sự kiện giữa những dịch vụ.*

Sự kiện được gửi theo mẫu transactional outbox [@richardson]: sự kiện được ghi thành một dòng của bảng `outbox_events` trong cùng giao dịch với thay đổi nghiệp vụ; `OutboxRelay` mỗi giây đọc tối đa 100 dòng chưa gửi theo thứ tự tạo và chuyển lên RabbitMQ. Mỗi bên nhận ghi mã sự kiện vào bảng `processed_events` trong cùng giao dịch xử lý và bỏ qua sự kiện đã có (idempotent consumer [@kleppmann]). Bộ xử lý lỗi được thử lại 5 lần với khoảng chờ tăng gấp đôi từ 1 giây; vẫn lỗi thì thông điệp chuyển sang hàng `.dlq` của hàng đợi đó để xem lại.

### 2.3.4. Triển khai

![Biểu đồ triển khai](assets/vp/TK_trien_khai.png)

*Hình 2.2. Biểu đồ triển khai trên một máy chủ Docker.*

Toàn bộ hệ thống chạy bằng Docker Compose trên một máy chủ. Mỗi kho dữ liệu có volume riêng. Bốn dịch vụ Java dùng chung module `platform-common` gồm phần bảo mật, nhắn tin và cấu hình mặc định.

## 2.4. Phân rã module và chức năng

![Sơ đồ phân rã chức năng](assets/vp/H2_2_phan_ra_chuc_nang.png)

*Hình 2.3. Phân rã hệ thống EAKWP thành 5 module và 36 chức năng.*

| Module | Mã | Chức năng | Dịch vụ | Tác nhân |
| :--- | :--- | :--- | :--- | :--- |
| M1 | CN1.1–1.2 | Đăng nhập; hồ sơ cá nhân và đổi mật khẩu | identity | Người dùng |
| | CN1.3–1.6 | Xem danh sách; tạo tài khoản với mật khẩu tạm; sửa thông tin và đổi vai trò; khóa/mở khóa và đặt lại mật khẩu | identity | Quản trị viên |
| M2 | CN2.1–2.4 | Xem và lọc tài liệu; chi tiết và phiên bản; đoạn trích; tệp gốc | document | Người dùng |
| | CN2.5–2.8 | Tải lên tài liệu mới; tải phiên bản mới; đặt phiên bản hiện hành; xóa tài liệu | document, ai-service | Quản trị viên |
| | CN2.9–2.11 | Gắn nhãn tài liệu; duyệt/từ chối phiên bản; ngừng hiệu lực/khôi phục | document, ai-service | Quản lý, Quản trị viên |
| M3 | CN3.1–3.3 | Trích xuất PDF (có OCR), DOCX, XLSX, Markdown, HTML, TXT; chia đoạn theo cấu trúc; nhúng, ghi Qdrant và Neo4j | ai-service | Dịch vụ AI |
| | CN3.4–3.6 | Theo dõi tiến trình; thử lại bản lỗi; nạp lại bản hiện hành | document | Quản trị viên |
| M4 | CN4.1–4.4 | Hỏi đáp có trích dẫn; tìm kiếm ngữ nghĩa; xem trích dẫn trên tệp gốc; xem vết xử lý của tác tử | assistant, ai-service, LLM | Người dùng |
| | CN4.5–4.7 | Hỏi theo 6 tab chủ đề; lịch sử hội thoại và đánh giá câu trả lời; trả lời câu hỏi lặp lại từ bộ đệm | assistant | Người dùng |
| M5 | CN5.1–5.4 | Nhật ký truy vấn AI; trạng thái dịch vụ AI; quản trị cơ sở tri thức đồ thị; đánh giá cấu hình truy xuất | assistant, ai-service | Quản trị viên |
| | CN5.5–5.6 | Giám sát AI (từ chối, độ trễ, cảnh báo); duyệt đề xuất câu hỏi kiểm thử | assistant | Quản trị viên; Quản lý |

*Bảng 2.6. Phân rã 36 chức năng theo module và dịch vụ.*

## 2.5. Biểu đồ use case tổng quan

![Use case tổng quan](assets/vp/H2_3_use_case_tong_quan.png)

*Hình 2.4. Biểu đồ use case tổng quan của hệ thống EAKWP.*

36 chức năng được gom thành 10 use case mức cao. Quản lý kế thừa Người dùng và Quản trị viên kế thừa Quản lý (Bảng 2.2). Dịch vụ AI tham gia nạp tài liệu, hỏi đáp, tìm kiếm và quản trị đồ thị; LLM chỉ tham gia hỏi đáp.

## 2.6. Use case chi tiết theo module

### 2.6.1. M1. Xác thực và quản lý người dùng

![Use case M1](assets/vp/H2_4_uc_xac_thuc_nguoi_dung.png)

*Hình 2.5. Use case của module Xác thực và quản lý người dùng.*

| Use case | Mô tả |
| :--- | :--- |
| Đăng nhập | Kiểm tra email, mật khẩu BCrypt và trạng thái tài khoản; cấp JWT có vai trò. Không có tự đăng ký: `POST /api/auth/register` trả `403` trừ khi bật cấu hình `app.self-registration` |
| Đổi mật khẩu | Mở rộng Đăng nhập: tài khoản còn mật khẩu tạm chỉ được gọi `/api/me` cho đến khi đổi; mật khẩu mới tối thiểu 8 ký tự, có chữ và số; trả JWT mới, các JWT cấp trước đó hết hiệu lực |
| Xem, sửa hồ sơ cá nhân | Xem họ tên, email, chức vụ, phòng ban, quản lý trực tiếp; người dùng chỉ tự sửa số điện thoại, các trường còn lại là dữ liệu nhân sự do quản trị viên giữ |
| Quản lý tài khoản | Xem danh sách (20 dòng/trang), tạo tài khoản với mật khẩu tạm, sửa thông tin, đổi vai trò, khóa/mở khóa, đặt lại mật khẩu (mật khẩu tạm 10 ký tự, hiện một lần) |

*Bảng 2.7. Use case module M1.*

### 2.6.2. M2. Quản lý tài liệu

![Use case M2](assets/vp/H2_5_uc_quan_ly_tai_lieu.png)

*Hình 2.6. Use case của module Quản lý tài liệu: tra cứu và vòng đời tệp.*

![Use case M2 quản trị tài liệu](assets/vp/H2_5b_uc_quan_tri_tai_lieu.png)

*Hình 2.7. Use case của module Quản lý tài liệu: duyệt, gắn nhãn và hiệu lực.*

| Use case | Mô tả |
| :--- | :--- |
| Xem danh sách, chi tiết, đoạn trích, tệp gốc | Chỉ tài liệu người dùng được đọc; lọc theo từ khóa, danh mục, trạng thái; đoạn trích có trang và đường dẫn mục (Chương/Điều) |
| Tải lên tài liệu mới, phiên bản mới | Nhập mã, tiêu đề, danh mục, vai trò được đọc, nhãn; kiểm tra tệp rồi đưa vào hàng đợi nạp. Không nhận phiên bản mới khi phiên bản trước còn đang nạp |
| Đặt phiên bản hiện hành | Chỉ phiên bản đã nạp xong, đã duyệt, của tài liệu còn hiệu lực |
| Xóa tài liệu | Xóa vector ở ai-service trước, dữ liệu quan hệ sau |
| Duyệt / từ chối phiên bản | Phiên bản mới ở trạng thái chờ duyệt, chưa được trợ lý dùng. Người duyệt nên khác người tải lên; tự duyệt được phép sau khi xác nhận và được ghi chú lại. Duyệt thì phiên bản được đưa vào Qdrant, Neo4j và thành hiện hành; từ chối thì không bao giờ được dùng |
| Gắn nhãn | Mức ràng buộc (quy định nội bộ bắt buộc, hướng dẫn nội bộ, tham khảo ngoài), lĩnh vực, độ mật (mật, nội bộ, công khai); nhãn đi kèm từng vector |
| Ngừng hiệu lực / khôi phục | Tài liệu hết hiệu lực bị xóa vector khỏi trợ lý nhưng vẫn giữ để tra cứu; khôi phục thì đưa phiên bản đã duyệt trở lại |

*Bảng 2.8. Use case module M2.*

### 2.6.3. M3. Nạp và xử lý tài liệu

![Use case M3](assets/vp/H2_6_uc_nap_tai_lieu.png)

*Hình 2.8. Use case của module Nạp và xử lý tài liệu.*

| Use case | Mô tả |
| :--- | :--- |
| Nạp tài liệu (5 bước) | Bất đồng bộ: (1) đọc tệp, OCR trang quét; (2) chia đoạn; (3) lưu `document_chunks`; (4) nhúng và ghi kho vector, đồ thị; (5) đánh dấu `INGESTED`. Phiên bản chưa duyệt dừng sau bước 3 |
| Trích xuất, chia đoạn, nhúng | ai-service đọc lớp văn bản hoặc OCR trang quét, chia theo Chương/Điều (không có cấu trúc thì theo trang hoặc mục), nhúng bằng mô hình 384 chiều (Chương 3), ghi Qdrant và ghi cùng `chunk_id` vào Neo4j |
| Theo dõi, thử lại, nạp lại | Giao diện hỏi trạng thái theo mã nhiệm vụ; thử lại phiên bản `FAILED`; nạp lại phiên bản hiện hành sau khi đổi bộ chia đoạn |

*Bảng 2.9. Use case module M3.*

### 2.6.4. M4. Hỏi đáp và tìm kiếm

![Use case M4](assets/vp/H2_7_uc_hoi_dap_tim_kiem.png)

*Hình 2.9. Use case của module Hỏi đáp và tìm kiếm.*

| Use case | Mô tả |
| :--- | :--- |
| Hỏi đáp có trích dẫn | Câu trả lời có số thứ tự trỏ tới đoạn và trang cụ thể; hệ thống giới hạn tần suất, lọc theo quyền và ghi nhật ký. Mở rộng: sinh câu trả lời qua LLM, chọn tab chủ đề, xem trích dẫn trên tệp gốc, xem vết tác tử |
| Tìm kiếm ngữ nghĩa | Danh sách đoạn gần nghĩa nhất kèm điểm; dùng chung giới hạn tần suất, lọc quyền và nhật ký |
| Lịch sử và đánh giá | Mỗi phiên hội thoại được lưu phía máy chủ; mở rộng: người dùng đánh giá tốt hoặc chưa tốt từng câu trả lời |

*Bảng 2.10. Use case module M4.*

### 2.6.5. M5. Giám sát và quản trị tri thức

![Use case M5](assets/vp/H2_8_uc_giam_sat_tri_thuc.png)

*Hình 2.10. Use case của module Giám sát và quản trị tri thức.*

| Use case | Mô tả |
| :--- | :--- |
| Trạng thái dịch vụ AI | Thanh trạng thái: dịch vụ ổn định hay không, độ trễ, số vector |
| Nhật ký và giám sát AI | Tối đa 200 lời gọi gần nhất (người hỏi, vai trò, trạng thái, mô hình, độ trễ); tỉ lệ từ chối, độ trễ, cảnh báo và tỉ lệ đánh giá tốt theo ngày |
| Quản trị cơ sở tri thức đồ thị | Nạp PDF vào KB1, trang web vào KB2, gộp thành KB, bảo trì trùng lặp và mâu thuẫn (Chương 4) |
| Đánh giá truy xuất | Chạy bộ câu hỏi chuẩn với bốn cấu hình `flat_rag`, `graph_rag`, `hybrid_rag`, `agent` |
| Duyệt đề xuất câu hỏi | Câu trả lời được đánh giá tốt thành đề xuất; Quản lý duyệt thì cặp câu hỏi – đoạn được đưa vào bộ kiểm thử |

*Bảng 2.11. Use case module M5.*

## 2.7. Kịch bản use case

Mỗi kịch bản gồm tác nhân, điều kiện trước và sau, luồng chuẩn và luồng ngoại lệ.

### 2.7.1. Kịch bản Đăng nhập

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng |
| Trước / sau | Có tài khoản do quản trị viên cấp, chưa đăng nhập / Trình duyệt giữ JWT hạn 1 giờ, mở trang mặc định theo vai trò |
| Luồng chuẩn | 1. Nhập email, mật khẩu.<br>2. `POST /api/auth/login` qua gateway tới identity-service.<br>3. `AuthService` tìm người dùng theo email.<br>4. So khớp BCrypt.<br>5. Kiểm tra tài khoản còn hoạt động.<br>6. `JwtService` sinh JWT.<br>7. Trả `token`, `role`, `fullName`, `mustChangePassword`.<br>8. Giao diện lưu phiên và chuyển trang. |
| Ngoại lệ | 3a/4a. Sai email hoặc mật khẩu: `401` "Email hoặc mật khẩu không đúng."<br>5a. Tài khoản bị khóa: `403` "Tài khoản đã bị khóa."<br>8a. `mustChangePassword = true`: chuyển tới trang đổi mật khẩu; mọi API khác trả `403 PASSWORD_CHANGE_REQUIRED`.<br>8b. Token hết hạn hoặc cấp trước lần đổi mật khẩu gần nhất: `401`, về trang đăng nhập. |

*Bảng 2.12. Kịch bản Đăng nhập.*

### 2.7.2. Kịch bản Quản lý người dùng

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên |
| Trước / sau | Đăng nhập `ADMIN` / Tài khoản được tạo hoặc cập nhật, sự kiện `user.upserted` được phát; đổi vai trò hay khóa có hiệu lực từ yêu cầu kế tiếp của người đó |
| Luồng chuẩn | 1. Mở trang Người dùng, tải danh sách phân trang.<br>2. Thêm người dùng: họ tên, email, chức vụ, phòng ban, mật khẩu tạm, vai trò.<br>3. Kiểm tra email chưa có, kiểm tra độ mạnh mật khẩu, băm mật khẩu, lưu với `active = true`, `must_change_password = true`, ghi sự kiện vào outbox.<br>4. Sửa thông tin (`PATCH /api/users/{id}`), đổi vai trò (`.../role`).<br>5. Đặt lại mật khẩu (`POST .../reset-password`): trả mật khẩu tạm một lần, cập nhật `password_changed_at`.<br>6. Khóa hoặc mở khóa (`PATCH .../status`). |
| Ngoại lệ | 3a. Email đã có: `409` "Email đã tồn tại."<br>3b. Mật khẩu yếu: `400` "Mật khẩu phải có cả chữ và số."<br>4a. Vai trò ngoài bốn vai trò: `400` "Vai trò không hợp lệ."<br>Người gọi không phải `ADMIN`: `403`. |

*Bảng 2.13. Kịch bản Quản lý người dùng.*

### 2.7.3. Kịch bản Tải lên tài liệu mới

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên; Quản lý (duyệt); Dịch vụ AI |
| Trước / sau | Đăng nhập `ADMIN`, có tệp / Có tài liệu, phiên bản 1 và nhiệm vụ nạp; nạp xong thì phiên bản ở trạng thái chờ duyệt và chỉ được trợ lý dùng sau khi được duyệt |
| Luồng chuẩn | 1. Nhập mã, tiêu đề, danh mục, vai trò được đọc (trống là `*`), nhãn; chọn tệp.<br>2. `POST /api/documents/upload` (multipart).<br>3. Kiểm tra mã chưa tồn tại.<br>4. Kiểm tra tệp: đuôi được hỗ trợ, byte đầu khớp đuôi (`%PDF-` cho PDF, ZIP cho DOCX/XLSX, không có byte NUL cho văn bản), không quá 25 MB; lưu với tên UUID, tính SHA-256.<br>5. Lưu tài liệu, phiên bản số 1 (`PROCESSING`, chờ duyệt) và nhiệm vụ nạp trong một giao dịch.<br>6. Giao nhiệm vụ cho hàng đợi nạp, trả ngay `202` kèm mã nhiệm vụ.<br>7. Giao diện hiển thị tiến trình.<br>8. Nạp xong bước 3, phiên bản `INGESTED` chờ duyệt; người duyệt nhận thông báo.<br>9. Người duyệt bấm Duyệt: phiên bản được ghi vào Qdrant, Neo4j và thành hiện hành. |
| Ngoại lệ | 3a. `409` "Mã tài liệu đã tồn tại."<br>4a. `400` "Vui lòng chọn tệp tài liệu."<br>4b. `400` "Chỉ hỗ trợ tệp PDF, Word (.docx), Excel (.xlsx), Markdown, HTML hoặc văn bản (.txt)."<br>4c. `400` "Nội dung tệp không khớp với định dạng .pdf."<br>4d. `413` "Tệp vượt quá 25 MB."<br>5a. Lỗi khi lưu: xóa tệp vừa ghi.<br>7a. Lỗi khi nạp: phiên bản `FAILED` kèm lý do.<br>9a. Từ chối: phiên bản `REJECTED`, không được dùng.<br>9b. Người tải lên tự duyệt khi cấu hình không cho phép: `403`. |

*Bảng 2.14. Kịch bản Tải lên tài liệu mới.*

### 2.7.4. Kịch bản Tải lên phiên bản mới và đặt hiện hành

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên |
| Trước / sau | Tài liệu đã có, không phiên bản nào đang `PROCESSING` / Phiên bản mới được nạp, duyệt và thành hiện hành; vector các bản khác bị xóa khỏi Qdrant, bản ghi được giữ |
| Luồng chuẩn | 1. Mở chi tiết tài liệu, chọn Tải phiên bản mới.<br>2. Kiểm tra không có phiên bản đang nạp, lưu tệp, tạo phiên bản `PROCESSING` và nhiệm vụ nạp.<br>3. Nạp và duyệt như kịch bản 2.7.3.<br>4. Khi được duyệt, phiên bản thành hiện hành và vector các phiên bản khác bị xóa.<br>5. Muốn quay về bản cũ: chọn phiên bản, bấm Đặt hiện hành (`PATCH /api/documents/versions/{id}/current`); vector bản đó được ghi lại trước khi đổi cờ. |
| Ngoại lệ | 2a. `409` "Vui lòng đợi phiên bản trước nạp xong."<br>5a. `409` "Chỉ đặt phiên bản đã nạp làm hiện hành."<br>5b. `409` "Chỉ đặt hiện hành được phiên bản đã duyệt của tài liệu còn hiệu lực."<br>5c. Không ghi lại được vector: `502`, cờ hiện hành giữ nguyên. |

*Bảng 2.15. Kịch bản Tải lên phiên bản mới và đặt hiện hành.*

### 2.7.5. Kịch bản Thử lại và nạp lại

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên |
| Trước / sau | Thử lại: phiên bản `FAILED`. Nạp lại: phiên bản hiện hành `INGESTED` / Phiên bản được nạp lại từ tệp gốc, đoạn và vector cũ được thay |
| Luồng chuẩn | 1. Bấm Thử lại (`POST /api/documents/versions/{id}/retry`) hoặc Nạp lại (`.../reindex`).<br>2. Kiểm tra trạng thái và tệp gốc.<br>3. Thử lại: xóa các đoạn cũ rồi chuyển về `PROCESSING`. Nạp lại: chuyển về `PROCESSING`, giữ đoạn cũ tới khi có kết quả mới.<br>4. Tạo nhiệm vụ (`PROCESS` hoặc `REINDEX`) và giao cho hàng đợi. |
| Ngoại lệ | 2a. `409` "Chỉ có thể nạp lại phiên bản đang lỗi."<br>2b. `409` "Chỉ nạp lại được phiên bản hiện hành đã nạp xong."<br>2c. `400` "Tệp gốc không còn trên máy chủ, vui lòng tải phiên bản mới." |

*Bảng 2.16. Kịch bản Thử lại và nạp lại.*

### 2.7.6. Kịch bản Hỏi đáp có trích dẫn

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng; Dịch vụ AI; LLM |
| Trước / sau | Đăng nhập, có tài liệu đã duyệt mà người dùng được đọc / Câu trả lời có trích dẫn hoặc lời từ chối; câu hỏi, câu trả lời và trích dẫn được lưu vào phiên; một dòng `ai_audit_logs` |
| Luồng chuẩn | 1. Chọn tab (Chung, Quy chế, Nhân sự, IT, Marketing, Tham khảo), nhập câu hỏi.<br>2. `POST /api/ai/chat` qua gateway tới assistant-service.<br>3. `ChatHistoryService` đọc hai lượt hỏi–đáp gần nhất của phiên làm ngữ cảnh.<br>4. `AiGatewayService` tăng bộ đếm Redis, đổi tab thành bộ lọc tài liệu, gắn vai trò từ token.<br>5. Câu hỏi độc lập đã có trong bộ đệm: trả ngay.<br>6. ai-service giao cho tác tử: nhận diện câu hỏi, chọn luật, chọn công cụ.<br>7. Truy xuất Qdrant và Neo4j có lọc quyền và tab, chấm lại, chọn bằng chứng.<br>8. LLM được phép theo độ mật tài liệu viết câu trả lời có trích dẫn; bộ kiểm định đối chiếu với đoạn trích.<br>9. Ghi nhật ký, lưu bộ đệm nếu có trích dẫn; lưu tin nhắn và trích dẫn vào phiên.<br>10. Giao diện hiển thị câu trả lời, trích dẫn, vết tác tử; bấm trích dẫn để mở tệp gốc tại đoạn được tô. |
| Ngoại lệ | 4a. `429` "Bạn gửi quá nhiều yêu cầu, vui lòng thử lại sau một phút." (nhật ký `RATE_LIMITED`).<br>6a. ai-service không phản hồi: `502` (nhật ký `ERROR`).<br>7a. Không đủ bằng chứng: từ chối, không gọi LLM.<br>8a. Không có LLM hoặc LLM lỗi: trả trích đoạn nguyên văn.<br>8b. Câu hỏi có dấu hiệu chèn lệnh: gắn cờ, ghi nhật ký, không lưu bộ đệm. |

*Bảng 2.17. Kịch bản Hỏi đáp có trích dẫn.*

### 2.7.7. Kịch bản Tìm kiếm ngữ nghĩa

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng; Dịch vụ AI |
| Trước / sau | Đăng nhập / Danh sách đoạn xếp theo độ liên quan; nhật ký `SEARCH` |
| Luồng chuẩn | 1. Nhập từ khóa hoặc câu hỏi, có thể chọn tài liệu và số kết quả.<br>2. assistant-service áp dụng giới hạn tần suất và quyền như kịch bản 2.7.6 (tìm kiếm không dùng bộ đệm).<br>3. ai-service nhúng truy vấn, tìm Qdrant có lọc quyền, chấm lại, trả đoạn kèm điểm, trang, đường dẫn mục.<br>4. Giao diện tô đậm từ khớp, cho mở đoạn trên tệp gốc. |
| Ngoại lệ | 2a. Như 4a của kịch bản 2.7.6.<br>3a. Không đoạn nào đạt ngưỡng: danh sách rỗng, gợi ý từ khóa khác. |

*Bảng 2.18. Kịch bản Tìm kiếm ngữ nghĩa.*

### 2.7.8. Kịch bản Xóa tài liệu

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên; Dịch vụ AI |
| Trước / sau | Đăng nhập `ADMIN`, đã chọn tài liệu / Vector, đoạn, phiên bản, nhiệm vụ, tài liệu và tệp gốc bị xóa; sự kiện `document.index-changed` được phát |
| Luồng chuẩn | 1. Chọn tài liệu, bấm Xóa, xác nhận.<br>2. Kiểm tra không tài liệu nào đang nạp.<br>3. Gọi ai-service xóa vector và nút đồ thị theo `document_id`.<br>4. Xóa tệp của mọi phiên bản.<br>5. Xóa dữ liệu quan hệ trong một giao dịch.<br>6. Trả số tài liệu đã xóa. |
| Ngoại lệ | 1a. `400` "Vui lòng chọn tài liệu cần xóa."<br>2a. `409` "Không thể xóa ... khi đang nạp."<br>3a. ai-service lỗi: `502`, không xóa dữ liệu trong PostgreSQL. |

*Bảng 2.19. Kịch bản Xóa tài liệu.*

## 2.8. Biểu đồ tuần tự

Trong các biểu đồ tuần tự, trang giao diện là lớp biên, controller và service là lớp điều khiển, repository là lớp thực thể; thông điệp trả về vẽ nét đứt, nhánh rẽ đặt trong khối `alt`, vòng lặp trong khối `loop`.

### 2.8.1. Đăng nhập

![Tuần tự đăng nhập](assets/vp/H2_9_tuan_tu_dang_nhap.png)

*Hình 2.11. Biểu đồ tuần tự chức năng Đăng nhập.*

### 2.8.2. Quản lý người dùng

![Tuần tự quản lý người dùng](assets/vp/SQ_quan_ly_nguoi_dung.png)

*Hình 2.12. Biểu đồ tuần tự chức năng Quản lý người dùng (tạo và khóa tài khoản).*

### 2.8.3. Tải lên và nạp tài liệu

![Tuần tự tải lên và nạp](assets/vp/H2_10_tuan_tu_tai_len_nap.png)

*Hình 2.13. Biểu đồ tuần tự chức năng Tải lên và nạp tài liệu.*

### 2.8.4. Tải phiên bản mới và đặt hiện hành

![Tuần tự phiên bản mới](assets/vp/SQ_phien_ban_moi.png)

*Hình 2.14. Biểu đồ tuần tự chức năng Tải phiên bản mới và đặt hiện hành.*

### 2.8.5. Thử lại nạp

![Tuần tự thử lại](assets/vp/SQ_thu_lai_nap_lai.png)

*Hình 2.15. Biểu đồ tuần tự chức năng Thử lại nạp tài liệu.*

### 2.8.6. Hỏi đáp có trích dẫn

![Tuần tự hỏi đáp](assets/vp/H2_11_tuan_tu_hoi_dap.png)

*Hình 2.16. Biểu đồ tuần tự chức năng Hỏi đáp có trích dẫn.*

### 2.8.7. Tìm kiếm ngữ nghĩa

![Tuần tự tìm kiếm](assets/vp/SQ_tim_kiem.png)

*Hình 2.17. Biểu đồ tuần tự chức năng Tìm kiếm ngữ nghĩa.*

### 2.8.8. Xóa tài liệu

![Tuần tự xóa tài liệu](assets/vp/SQ_xoa_tai_lieu.png)

*Hình 2.18. Biểu đồ tuần tự chức năng Xóa tài liệu.*

## 2.9. Biểu đồ hoạt động và biểu đồ trạng thái

Mỗi biểu đồ hoạt động chia làn theo bên thực hiện: người dùng, frontend, backend (api-gateway và dịch vụ Java phụ trách chức năng) và ai-service.

### 2.9.1. Đăng nhập và quản lý người dùng

![Hoạt động đăng nhập](assets/vp/HD_dang_nhap.png)

*Hình 2.19. Biểu đồ hoạt động chức năng Đăng nhập.*

![Hoạt động quản lý người dùng](assets/vp/HD_quan_ly_nguoi_dung.png)

*Hình 2.20. Biểu đồ hoạt động chức năng Quản lý người dùng.*

### 2.9.2. Tải lên và nạp tài liệu

![Hoạt động tải lên và nạp](assets/vp/HD_tai_len_nap.png)

*Hình 2.21. Biểu đồ hoạt động chức năng Tải lên và nạp tài liệu.*

### 2.9.3. Hỏi đáp và tìm kiếm

![Hoạt động hỏi đáp](assets/vp/HD_hoi_dap.png)

*Hình 2.22. Biểu đồ hoạt động chức năng Hỏi đáp có trích dẫn.*

![Hoạt động tìm kiếm](assets/vp/HD_tim_kiem.png)

*Hình 2.23. Biểu đồ hoạt động chức năng Tìm kiếm ngữ nghĩa.*

### 2.9.4. Xóa tài liệu

![Hoạt động xóa tài liệu](assets/vp/HD_xoa_tai_lieu.png)

*Hình 2.24. Biểu đồ hoạt động chức năng Xóa tài liệu.*

### 2.9.5. Vòng đời phiên bản tài liệu

![Vòng đời phiên bản](assets/vp/H2_12_hoat_dong_vong_doi_phien_ban.png)

*Hình 2.25. Biểu đồ hoạt động vòng đời của một phiên bản tài liệu.*

| Bước | Trạng thái nhiệm vụ | Thông điệp hiển thị (rút gọn) |
| ---: | :--- | :--- |
| 0 | `PROCESSING` | Đang chờ trong hàng đợi |
| 1 | `PROCESSING` | Đang đọc tệp tài liệu (OCR nếu là PDF scan) |
| 2 | `PROCESSING` | Đã trích xuất N trang (OCR k trang), đang chia đoạn |
| 3 | `PROCESSING` | Đã tạo M đoạn trích, đang tạo embedding |
| 4 | `PROCESSING` | Đang ghi kho vector |
| 5 | `INGESTED` | Đã đưa tài liệu vào kho vector, hoặc: phiên bản đang chờ duyệt |
| giữ nguyên | `FAILED` | Lý do lỗi |

*Bảng 2.20. Các bước của nhiệm vụ nạp.*

### 2.9.6. Biểu đồ trạng thái

Trạng thái `INGESTED` của phiên bản có ba trạng thái con: chờ duyệt, hiện hành và không hiện hành. Phiên bản chờ duyệt chỉ có thể được duyệt hoặc từ chối; chỉ phiên bản hiện hành được nạp lại. Nhiệm vụ nạp được lưu trong bảng `ingestion_tasks`; nhiệm vụ còn ở `PROCESSING` khi dịch vụ khởi động lại được giao lại. Nhiệm vụ loại `PUBLISH`, tạo ra khi phiên bản được duyệt, bắt đầu từ bước 4.

![Trạng thái phiên bản](assets/vp/TT_phien_ban.png)

*Hình 2.26. Biểu đồ trạng thái của một phiên bản tài liệu.*

![Trạng thái nhiệm vụ nạp](assets/vp/TT_nhiem_vu_nap.png)

*Hình 2.27. Biểu đồ trạng thái của nhiệm vụ nạp (`ingestion_tasks`).*

## 2.10. Từ phân tích đến thiết kế lớp

### 2.10.1. Biểu đồ lớp phân tích

Biểu đồ lớp phân tích của mỗi chức năng gồm các lớp giao diện và các lớp thực thể mà chức năng dùng tới. Thuộc tính của lớp giao diện có tiền tố `in` (ô nhập, ô chọn), `out` (dữ liệu hiển thị) và `sub` (nút gửi, liên kết). Mỗi bước xử lý trong kịch bản được gán thành phương thức của lớp thực thể giữ dữ liệu tương ứng.

![Biểu đồ lớp phân tích của chức năng Hỏi đáp có trích dẫn](assets/vp/PT_1_bce_hoi_dap.png)

*Hình 2.28. Biểu đồ lớp phân tích của chức năng Hỏi đáp có trích dẫn.*

| Phương thức | Đầu vào | Đầu ra | Lớp chủ thể |
| :--- | :--- | :--- | :--- |
| `kiemTraQuyen()` | email trong token | vai trò, trạng thái tài khoản | `NguoiDung` |
| `layLichSu()` | mã phiên | hai lượt hỏi–đáp gần nhất | `PhienHoiThoai` |
| `chonLuat()` | quan sát về câu hỏi | luật có ưu tiên cao nhất | `LuatTacTu` |
| `layGiaTriHienHanh()` | thuộc tính | giá trị đã được chấp nhận, nguồn | `DuKien` |
| `timTheoNghia()`, `timTheoThucThe()` | câu hỏi, vai trò, tab | danh sách đoạn kèm điểm | `DoanTaiLieu` |
| `luuTinNhan()` | câu hỏi, câu trả lời, trích dẫn | tin nhắn đã lưu | `PhienHoiThoai` |
| `ghiNhatKy()` | người hỏi, câu hỏi, trạng thái, độ trễ | dòng nhật ký | `NhatKyAI` |

*Bảng 2.21. Phương thức của các lớp thực thể trong chức năng Hỏi đáp có trích dẫn.*

![Biểu đồ lớp phân tích của chức năng Tải lên và nạp tài liệu](assets/vp/PT_2_bce_nap_tai_lieu.png)

*Hình 2.29. Biểu đồ lớp phân tích của chức năng Tải lên và nạp tài liệu.*

![Biểu đồ lớp phân tích của chức năng Quản trị cơ sở tri thức](assets/vp/PT_3_bce_quan_tri_kb.png)

*Hình 2.30. Biểu đồ lớp phân tích của chức năng Quản trị cơ sở tri thức.*

### 2.10.2. Kiến trúc phân tầng

![Kiến trúc phân tầng](assets/vp/TK2_1_kien_truc_phan_tang.png)

*Hình 2.31. Kiến trúc phân tầng của EAKWP và các lớp thuộc mỗi tầng.*

Mỗi dịch vụ được tổ chức theo kiến trúc phân tầng: mỗi tầng chỉ gọi tầng ngay dưới; dịch vụ Java gọi ai-service qua các lớp client ở tầng 4; frontend chỉ gọi api-gateway.

| Tầng | Lớp (dịch vụ Java / ai-service) | Phương thức chính | Phụ thuộc được phép |
| :--- | :--- | :--- | :--- |
| 1. Trình bày | `LoginPage`, `ChatPage`, `SearchPage`, `DocumentsPage`, `UploadPage`, `UsersPage` (React) | `chatApi.ask`, `documentsApi.*` | Chỉ REST qua api-gateway |
| 2. API | api-gateway; `AuthController`, `UserController`, `DocumentController`, `AiGatewayController` / router `chat`, `search`, `extract`, `ingest`, `knowledge_graph` | `login`, `upload`, `setCurrent`, `chat` / `ask_document_question`, `ingest_chunks` | Tầng 3; quyền qua cấu hình bảo mật, `X-Internal-Token` |
| 3. Nghiệp vụ | `AuthService`, `UserService`, `DocumentService`, `IngestionQueue`, `IngestionService`, `AiGatewayService` / `RuleBasedAgent`, `RAGService`, `answer_policy`, `pipeline` | `upload`, `submit`, `process`, `chat` / `ask`, `retrieve_hits`, `select_evidence` | Tầng 4 |
| 4. Truy cập dữ liệu, tích hợp | `*Repository`, `AiParseClient`, `AiIngestClient`, `AiGatewayClient`, `AiRateLimiter`, `PdfProcessor`, `EventPublisher`, `OutboxRelay`, `UserDirectorySync` / `VectorRetriever`, `EmbeddingService`, `RerankerService`, `QdrantService`, `Neo4jStore`, `llm_client` | `parse`, `ingest`, `allow`, `publish` / `search`, `rerank`, `graph_candidates`, `chat_completion` | Tầng 5 |
| 5. Lưu trữ | PostgreSQL (4 CSDL), Redis, RabbitMQ, kho tệp / Qdrant, Neo4j, API LLM | JPA, `INCR`, AMQP / HTTP, Bolt + Cypher, HTTPS | Không phụ thuộc ngược |

*Bảng 2.22. Tầng, lớp, phương thức chính và phụ thuộc được phép.*

### 2.10.3. Biểu đồ lớp thiết kế theo module

Trong các biểu đồ lớp thiết kế, `-` là private, `+` là public, mũi tên nét đứt là phụ thuộc.

![Lớp backend: quản lý tài liệu](assets/vp/TK2_2_lop_backend_tai_lieu.png)

*Hình 2.32. Biểu đồ lớp module tài liệu của document-service.*

![Lớp backend: nạp tài liệu](assets/vp/TK2_3_lop_backend_nap_tai_lieu.png)

*Hình 2.33. Biểu đồ lớp luồng nạp tài liệu: từ document-service sang API nội bộ của ai-service.*

![Lớp backend: AI Gateway](assets/vp/TK2_4_lop_backend_ai_gateway.png)

*Hình 2.34. Biểu đồ lớp module hỏi đáp của assistant-service.*

![Lớp backend: xác thực và người dùng](assets/vp/TK2_5_lop_backend_xac_thuc.png)

*Hình 2.35. Biểu đồ lớp module xác thực và người dùng.*

![Lớp ai-service: hỏi đáp](assets/vp/TK2_6_lop_ai_hoi_dap.png)

*Hình 2.36. Biểu đồ lớp luồng hỏi đáp của ai-service: tác tử, RAG và truy cập kho.*

![Lớp ai-service: cơ sở tri thức](assets/vp/TK2_7_lop_ai_tri_thuc.png)

*Hình 2.37. Biểu đồ lớp phần cơ sở tri thức của ai-service.*

## 2.11. Thiết kế cơ sở dữ liệu

### 2.11.1. Lựa chọn SQL và NoSQL

| Kho | Loại | Mô hình | Dữ liệu | Đặc điểm sử dụng |
| :--- | :--- | :--- | :--- | :--- |
| PostgreSQL 15 | SQL | Bảng, khóa chính, khóa ngoại, `UNIQUE`, `CHECK` | Người dùng, tài liệu, phiên bản, đoạn, nhiệm vụ, nhật ký AI, hội thoại, outbox | Cần giao dịch ACID khi đổi hiện hành hay xóa nhiều bảng, ràng buộc duy nhất, lọc và phân trang |
| Qdrant | NoSQL – vector | Điểm gồm vector 384 chiều và payload JSON | Vector của từng đoạn kèm quyền và nhãn | Tìm k láng giềng gần theo cosine trên chỉ mục HNSW [@hnsw], lọc payload ngay trong truy vấn |
| Neo4j 5 | NoSQL – đồ thị | Nút, cạnh có nhãn và thuộc tính | Tài liệu, đoạn, thực thể, khẳng định, bản thể, luật (Chương 4) | Truy vấn nhiều bước nhảy và suy diễn bằng Cypher [@cypher] |
| Redis 7 | NoSQL – khóa – giá trị | Khóa → giá trị, có thời hạn | Bộ đếm tần suất, bộ đệm câu trả lời | `INCR` nguyên tử, tự hết hạn, độ trễ dưới mili giây |

*Bảng 2.23. Lựa chọn SQL và NoSQL cho từng loại dữ liệu.*

PostgreSQL là nguồn dữ liệu gốc; Qdrant và Neo4j dựng lại được từ `document_chunks` và tệp gốc, Redis chỉ chứa dữ liệu tạm. Mỗi đoạn có một `chunk_id` dùng chung ở cả ba kho.

### 2.11.2. Sơ đồ thực thể – quan hệ

![ERD của bốn cơ sở dữ liệu](assets/vp/H2_14_erd_postgresql.png)

*Hình 2.38. Sơ đồ thực thể – quan hệ của các bảng nghiệp vụ trong bốn cơ sở dữ liệu.*

Tên mỗi bảng có tiền tố là cơ sở dữ liệu chứa nó. Nét liền là khóa ngoại với `ON DELETE CASCADE` trong cùng một cơ sở dữ liệu; nét đứt có nhãn (`user_email`, `owner_email`, `chunk_id`) là tham chiếu theo giá trị giữa hai cơ sở dữ liệu khác nhau. `user_directory` là bản sao chỉ đọc của `users`, cập nhật bằng sự kiện `user.upserted`. Bảng `outbox_events` và `processed_events` có ở mọi cơ sở dữ liệu (Bảng 2.25).

### 2.11.3. Từ điển dữ liệu

| Bảng | Cột chính | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `users` | `id`, `email`, `full_name`, `password`, `role`, `active`, `manager_id`, `position`, `department`, `phone`, `must_change_password`, `password_changed_at` | PK; `email` UNIQUE | `password` là băm BCrypt; `role` thuộc {EMPLOYEE, MANAGER, IT_SUPPORT, ADMIN}; `active = false` là bị khóa; token cấp trước `password_changed_at` bị từ chối |
| `documents` | `id`, `document_code`, `title`, `category`, `allowed_roles`, `authority`, `domain`, `sensitivity`, `owner_email`, `lifecycle_status`, `next_review_date` | PK; `document_code` UNIQUE; `CHECK` trên ba nhãn và vòng đời | `id` cũng là `document_id` ở Qdrant và Neo4j; `lifecycle_status` thuộc {ACTIVE, RETIRED} |
| `document_versions` | `id`, `document_id`, `version_number`, `status`, `is_current`, `review_status`, `reviewed_by`, `reviewed_at`, `review_note`, `page_count`, `chunk_count`, `file_hash`, `storage_path`, `error_message` | PK; FK → `documents` | `status` thuộc {PROCESSING, INGESTED, FAILED}; `review_status` thuộc {PENDING_REVIEW, APPROVED, REJECTED}; `file_hash` là SHA-256 |

*Bảng 2.24. Từ điển dữ liệu: người dùng, tài liệu và phiên bản.*

| Bảng | Cột chính | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `document_chunks` | `id`, `document_id`, `version_id`, `chunk_id`, `chunk_index`, `vector_id`, `page_start`, `page_end`, `heading_level`, `section_path`, `content`, `highlight_json` | PK; `chunk_id` UNIQUE; FK → phiên bản, tài liệu | `section_path` ví dụ "Chương IV > Điều 16"; `highlight_json` là tọa độ tô sáng trên PDF |
| `ingestion_tasks` | `id`, `document_id`, `version_id`, `kind`, `status`, `step`, `chunk_count`, `message`, `updated_at` | PK; FK → phiên bản, tài liệu | `kind` thuộc {PROCESS, REINDEX, PUBLISH}; tiến trình theo Bảng 2.20 |
| `outbox_events`, `processed_events` | `id`, `event_type`, `envelope`, `published_at`, `attempts` / `event_id`, `processed_at` | PK | Sự kiện chờ gửi và sự kiện đã xử lý của mỗi dịch vụ |

*Bảng 2.25. Từ điển dữ liệu: đoạn tài liệu, nhiệm vụ nạp và bảng nhắn tin.*

| Bảng | Cột chính | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `ai_audit_logs` | `id`, `user_email`, `user_role`, `action`, `query_text`, `document_id`, `status`, `model_used`, `result_count`, `latency_ms`, `guardrail_flags`, `created_at` | PK | `action` thuộc {CHAT, SEARCH}; `status` thuộc {OK, ERROR, RATE_LIMITED}; câu hỏi đã che dữ liệu cá nhân; `model_used = cache:<mô hình>` khi trả từ bộ đệm |
| `chat_sessions` | `id`, `user_email`, `title`, `scope`, `created_at`, `updated_at` | PK | Một cuộc hội thoại, gắn với một tab |
| `chat_messages` | `id`, `session_id`, `question`, `answer`, `status`, `model_used`, `verified`, `latency_ms`, `guardrail_flags`, `feedback`, `feedback_note` | PK; FK → `chat_sessions` CASCADE | `status` thuộc {ANSWERED, REFUSED}; `feedback` thuộc {−1, 1} |
| `chat_citations` | `id`, `message_id`, `citation_index`, `chunk_id`, `document_id`, `document_version_id`, `title`, `pages`, `section_path`, `snippet`, `source_type`, `source_uri`, `authority` | PK; FK → `chat_messages` CASCADE | Đoạn được trích như lúc trả lời, mở lại được dù tài liệu đã có phiên bản mới |
| `qa_suggestions` | `id`, `message_id`, `question`, `answer`, `chunk_ids`, `document_titles`, `status`, `reviewed_by`, `reviewed_at`, `review_note` | PK; `message_id` UNIQUE, FK CASCADE | Câu trả lời được đánh giá tốt, chờ duyệt thành câu kiểm thử |

*Bảng 2.26. Từ điển dữ liệu: nhật ký AI, hội thoại và đề xuất.*

### 2.11.4. Cấu trúc dữ liệu trong Qdrant, Redis và Neo4j

| Trường payload | Nguồn | Dùng để |
| :--- | :--- | :--- |
| `chunk_id`, `content` | `document_chunks` | Trả về đoạn, nối lại PostgreSQL |
| `document_id`, `document_code`, `title`, `document_type` | `documents` | Lọc theo tài liệu, hiển thị nguồn |
| `version_id`, `version_number` | `document_versions` | Xóa vector của một phiên bản |
| `allowed_roles`, `authority`, `domain`, `sensitivity` | `documents` | Lọc quyền, lọc tab, chọn nhà cung cấp LLM |
| `file_format`, `page_start`, `page_end`, `chunk_index`, `section_path` | `document_versions`, `document_chunks` | Trích dẫn theo trang (PDF) hoặc theo mục (định dạng khác) |

*Bảng 2.27. Payload của một điểm trong Qdrant.*

![Cấu trúc Qdrant và Redis](assets/vp/CSDL_qdrant_redis.png)

*Hình 2.39. Cấu trúc dữ liệu NoSQL: collection Qdrant và ba loại khóa Redis.*

Redis giữ ba loại khóa. `ai:rate:{email}:{phút}` đếm số yêu cầu của một người trong một phút và tự hết hạn sau hai phút. `ai:answers:{sha256}` lưu câu trả lời trong 24 giờ; giá trị băm được tính từ phiên bản chỉ mục, vai trò, câu hỏi đã chuẩn hóa và phạm vi tài liệu. `ai:answers:version` là số phiên bản chỉ mục, tăng lên mỗi khi có sự kiện `document.index-changed`.

![Lược đồ Neo4j](assets/vp/CSDL_neo4j.png)

*Hình 2.40. Lược đồ đồ thị Neo4j: các loại nút và quan hệ chính.*

### 2.11.5. Nhất quán giữa các kho

Hệ thống không dùng giao dịch phân tán. Trong mỗi cơ sở dữ liệu, giao dịch cục bộ đảm bảo nhất quán; giữa các dịch vụ và các kho, dữ liệu nhất quán sau một khoảng trễ ngắn (eventual consistency [@kleppmann]) theo năm quy tắc:

1. Ghi idempotent: point id là UUIDv5 của `chunk_id`, nạp lại thì ghi đè chứ không nhân bản; bên nhận sự kiện bỏ qua mã sự kiện đã xử lý.
2. Thay đổi và sự kiện được ghi trong cùng một giao dịch nhờ bảng outbox.
3. Thứ tự xóa an toàn: xóa vector và nút đồ thị trước; ai-service xác nhận xong mới xóa dữ liệu quan hệ.
4. Bản cũ chỉ rời chỉ mục khi bản mới sẵn sàng: vector bản cũ chỉ bị xóa sau khi bản mới đã `INGESTED` và được duyệt; quay về bản cũ thì ghi lại vector trước rồi mới đổi cờ.
5. Dựng lại được: Qdrant và Neo4j được dựng lại từ PostgreSQL và tệp gốc bằng cách nạp lại.

## 2.12. Thiết kế giao diện lập trình (API)

| Nhóm | Phương thức và đường dẫn | Dịch vụ | Quyền | Chức năng |
| :--- | :--- | :--- | :--- | :--- |
| Xác thực | `POST /api/auth/login` | identity | Công khai | CN1.1 |
| Tài khoản của tôi | `GET`, `PATCH /api/me`; `PATCH /api/me/password` | identity | Đăng nhập (cả khi còn mật khẩu tạm) | CN1.2 |
| Người dùng | `GET`, `POST /api/users`; `PATCH /api/users/{id}`, `/{id}/role`, `/{id}/status`; `POST /{id}/reset-password` | identity | ADMIN | CN1.3–1.6 |
| Tài liệu | `GET /api/documents`, `/{id}`, `/{id}/versions`, `/{id}/chunks`, `/{id}/file`, `.../highlighted` | document | Đăng nhập, lọc `allowed_roles` | CN2.1–2.4, CN4.3 |
| | `POST /api/documents/upload`, `/{id}/versions`; `/versions/{id}/retry`, `/reindex`; `PATCH /versions/{id}/current`; `DELETE /api/documents` | document | ADMIN | CN2.5–2.8, CN3.5–3.6 |
| Quản trị tài liệu | `GET /api/documents/reviews/pending`; `POST /versions/{id}/approve`, `/reject` | document | MANAGER, ADMIN | CN2.10 |
| | `PATCH /api/documents/{id}/labels`; `POST /{id}/retire`, `/restore` | document | ADMIN | CN2.9, CN2.11 |
| Tiến trình nạp | `GET /api/ai/status/{taskId}` | document | Đăng nhập | CN3.4 |
| AI | `POST /api/ai/chat`, `/api/ai/search`; `GET /api/ai/scopes`, `/api/ai/health` | assistant | Đăng nhập, 30 lần/phút | CN4.1–4.2, CN4.5, CN5.2 |
| | `GET /api/ai/audit`, `/api/ai/monitoring` | assistant | ADMIN | CN5.1, CN5.5 |
| Lịch sử | `GET`, `DELETE /api/chat/sessions[/{id}]`; `POST /api/chat/messages/{id}/feedback` | assistant | Chủ hội thoại | CN4.6 |
| Đề xuất | `GET /api/knowledge/suggestions`; `POST /{id}/accept`, `/reject`; `GET /export` | assistant | MANAGER, ADMIN | CN5.6 |

*Bảng 2.28. API công khai qua api-gateway.*

| Phương thức và đường dẫn | Bên gọi | Chức năng |
| :--- | :--- | :--- |
| `GET /internal/auth/check` | api-gateway | Kiểm tra tài khoản cho mỗi yêu cầu có token |
| `GET /internal/users`, `/internal/users/by-email` | workplace-service | Đồng bộ danh bạ lần đầu hoặc khi thiếu |
| `POST /api/v1/extract` | document-service | Đọc tệp (PDF có OCR; DOCX, XLSX, MD, HTML, TXT), chia đoạn, tọa độ tô sáng |
| `POST /api/v1/ingest`; `DELETE /api/v1/ingest/documents/{id}` | document-service | Nhúng, ghi Qdrant và Neo4j; xóa vector và nút đồ thị |
| `POST /api/v1/chat/ask`, `/api/v1/search`; `GET /api/v1/chat/scopes` | assistant-service | Hỏi đáp qua tác tử; tìm kiếm; số tài liệu theo tab |
| `/api/v1/knowledge-graph/*`, `/api/v1/eval/*` | Quản trị | Lược đồ, nạp KB1/KB2, gộp, thống kê; đánh giá |
| `GET /health`, `/health/dependencies`, `/api/v1/metrics/latency` | Docker, vận hành | Sức khỏe, phụ thuộc, độ trễ từng bước |

*Bảng 2.29. API nội bộ: mọi đường dẫn đòi hỏi `X-Internal-Token`, trừ `/health`.*

Quy ước chung: JSON UTF-8, tải tệp bằng `multipart/form-data`; xác thực bằng `Authorization: Bearer <JWT>` (trừ `/api/auth/**`); lỗi có dạng `{"message": "..."}` với mã `400` đầu vào sai, `401` chưa xác thực, `403` không đủ quyền, `404` không tìm thấy (kể cả tài liệu hay hội thoại không được phép xem), `409` xung đột trạng thái, `413` tệp quá lớn, `429` quá tần suất, `502` dịch vụ AI lỗi, `503` dịch vụ xác thực không phản hồi; tác vụ dài trả `202` kèm `taskId`.

## 2.13. Thiết kế giao diện

Giao diện là ứng dụng trang đơn viết bằng React, gồm thanh điều hướng bên trái theo vai trò, thanh tiêu đề, vùng nội dung và thanh trạng thái dịch vụ AI.

![Bố cục chung](assets/ui/06_tong_quan.png)

*Hình 2.41. Bố cục chung của giao diện, minh họa bằng trang Tổng quan.*

| Màn hình | Đường dẫn | Vai trò | Chức năng |
| :--- | :--- | :--- | :--- |
| Đăng nhập; Tổng quan | `/login`; `/dashboard` | Công khai; đăng nhập | CN1.1; số liệu kho, trạng thái |
| Đổi mật khẩu lần đầu; Hồ sơ cá nhân | `/change-password`; `/profile` | Đăng nhập | CN1.2 |
| Trợ lý AI | `/chat` | Đăng nhập | CN4.1, CN4.3–4.7 |
| Tìm kiếm tri thức | `/search` | Đăng nhập | CN4.2 |
| Kho tài liệu; chi tiết | `/documents`, `/documents/:id` | Đăng nhập | CN2.1–2.11, CN3.5–3.6 |
| Tải tài liệu | `/documents/upload` | ADMIN | CN2.5, CN3.4 |
| Duyệt tài liệu | `/documents/reviews` | MANAGER, ADMIN | CN2.10 |
| Giám sát AI; Đề xuất từ người dùng | `/ai/monitoring`; `/ai/suggestions` | ADMIN; MANAGER, ADMIN | CN5.5; CN5.6 |
| Người dùng | `/users` | ADMIN | CN1.3–1.6 |

*Bảng 2.30. Các màn hình chính và chức năng.*

Frontend ẩn mục menu không thuộc vai trò của người dùng; dịch vụ phía sau vẫn kiểm tra vai trò ở mỗi yêu cầu.

## 2.14. KẾT LUẬN

Chương đã phân tích và thiết kế EAKWP theo kiến trúc microservice. Hệ thống gồm api-gateway, bốn dịch vụ Java theo ngữ cảnh nghiệp vụ và ai-service; mỗi dịch vụ có cơ sở dữ liệu riêng, trao đổi qua REST và qua sự kiện RabbitMQ. Yêu cầu được tổ chức thành năm module với 36 chức năng, mô tả bằng biểu đồ use case, kịch bản, biểu đồ tuần tự, hoạt động, trạng thái, biểu đồ lớp phân tích và biểu đồ lớp thiết kế. Dữ liệu nghiệp vụ nằm ở PostgreSQL; Qdrant, Neo4j và Redis giữ dữ liệu dẫn xuất.

<!-- PAGEBREAK -->
