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
| Người dùng | `EMPLOYEE` | Đăng nhập, xem tài liệu được phép, hỏi đáp có trích dẫn, tìm kiếm, xem tệp gốc, xem lịch sử hội thoại và đánh giá câu trả lời; gửi đơn nghỉ phép, gửi yêu cầu IT |
| Hỗ trợ IT | `IT_SUPPORT`, kế thừa Người dùng | Tiếp nhận, phân loại lại và xử lý yêu cầu IT; xem gợi ý xử lý lấy từ kho tri thức |
| Quản lý | `MANAGER`, kế thừa Người dùng | Quản lý một đội ngũ: duyệt đơn nghỉ và xem thống kê của nhân viên mình quản lý trực tiếp; tải lên tài liệu mới và phiên bản mới của tài liệu mình phụ trách (chờ quản trị viên duyệt); duyệt đề xuất câu hỏi kiểm thử |
| Quản trị viên | `ADMIN`, kế thừa Quản lý | Quản lý tài khoản, gán quản lý trực tiếp; duyệt mọi phiên bản tài liệu (được tự duyệt bản mình tải lên), gắn nhãn, ngừng hiệu lực, xóa tài liệu; duyệt đơn nghỉ của người chưa có quản lý; giám sát AI, xem vết xử lý của tác tử; quản trị cơ sở tri thức; thấy mọi tài liệu |
| Dịch vụ AI | ai-service | Trích xuất, chia đoạn, nhúng, lưu vector và đồ thị; truy xuất và trả lời |
| Mô hình ngôn ngữ (LLM) | Hệ thống ngoài: Groq, Gemini, OpenRouter, DeepSeek, Anthropic hoặc Ollama chạy cục bộ | Viết câu trả lời từ các đoạn trích đã được chọn |

*Bảng 2.2. Các tác nhân của hệ thống EAKWP.*

Các vai trò khác nhau trước hết ở quyền đọc tài liệu. Mỗi tài liệu có danh sách vai trò được đọc (`allowed_roles`, ví dụ `EMPLOYEE,MANAGER` hoặc `*`), và người dùng chỉ thấy tài liệu có vai trò của mình. Quy tắc này được áp dụng cả ở danh sách tài liệu và trong truy vấn Qdrant, Neo4j khi hỏi đáp.

Về tổ chức, mỗi người có tối đa một quản lý trực tiếp (`manager_id`), thường là trưởng phòng của mình; một quản lý có nhiều nhân viên và có thể có quản lý cấp trên. Phòng ban là thuộc tính hồ sơ; khi gán một quản lý khác phòng, giao diện cảnh báo trước khi lưu. Quản lý trực tiếp là người duyệt đơn nghỉ, kể cả đơn đang chờ lúc đổi quản lý. Người chưa có quản lý, hoặc có quản lý đã bị khóa hay bị đổi vai trò, được quản trị viên duyệt đơn; quản lý của đội khác không bao giờ duyệt thay.

### 2.2.2. Yêu cầu chức năng

Yêu cầu chức năng được gom thành sáu module; chi tiết từng chức năng ở Bảng 2.6.

1. M1. Xác thực và người dùng: đăng nhập, hồ sơ cá nhân, đổi mật khẩu, gửi yêu cầu khi quên mật khẩu; quản trị viên cấp và quản lý tài khoản, gán quản lý trực tiếp. Hệ thống nội bộ không có tự đăng ký. Sau khi đăng nhập, mọi vai trò vào trang Tổng quan; tải lại trang thì giữ nguyên trang đang xem.
2. M2. Quản lý tài liệu: xem, lọc, tải lên, tạo phiên bản, đặt hiện hành, xóa; gắn nhãn, duyệt phiên bản, ngừng hiệu lực tài liệu. Quản lý và quản trị viên tải lên; chỉ quản trị viên duyệt.
3. M3. Nạp và xử lý tài liệu: đưa tệp qua năm bước để thành tri thức truy xuất được; theo dõi tiến trình, thử lại, nạp lại.
4. M4. Hỏi đáp và tìm kiếm: hỏi đáp có trích dẫn trên mọi tài liệu được phép đọc, quy định nội bộ được ưu tiên và nguồn bên ngoài có cảnh báo; tìm kiếm ngữ nghĩa, xem bằng chứng trên tệp gốc, lịch sử hội thoại; quản trị viên xem vết xử lý của tác tử.
5. M5. Giám sát và tri thức: trạng thái dịch vụ AI, nhật ký và giám sát truy vấn, quản trị cơ sở tri thức đồ thị, đánh giá truy xuất, duyệt đề xuất câu hỏi kiểm thử.
6. M6. Nghiệp vụ văn phòng: đơn nghỉ phép do quản lý trực tiếp duyệt; yêu cầu hỗ trợ IT được AI đề xuất phân loại và được gợi ý cách xử lý từ kho tri thức; thông báo thời gian thực; thống kê đội ngũ.

### 2.2.3. Yêu cầu phi chức năng

| Nhóm | Yêu cầu | Cách đáp ứng |
| :--- | :--- | :--- |
| Bảo mật | Chỉ người đã xác thực được gọi API; mật khẩu không lưu dạng rõ | JWT ký HMAC, hạn 1 giờ; mật khẩu băm BCrypt; mật khẩu tạm phải đổi ở lần đăng nhập đầu; đổi mật khẩu làm mọi token cũ hết hiệu lực |
| Bảo mật | Quên mật khẩu không làm lộ email nào có tài khoản | Trang "Quên mật khẩu" luôn trả cùng một câu; mỗi tài khoản tối đa 3 yêu cầu/giờ; quản trị viên xác minh người yêu cầu ngoài hệ thống rồi mới cấp mật khẩu tạm |
| Bảo mật | Khóa tài khoản hay đổi vai trò có hiệu lực ngay | api-gateway hỏi identity-service trước mỗi yêu cầu có token (mục 2.3.3) |
| Bảo mật | Dịch vụ nội bộ không bị gọi từ ngoài | Chỉ frontend và api-gateway mở cổng; đường dẫn `/internal/**` không có tuyến qua gateway và đòi hỏi `X-Internal-Token` |
| Phân quyền dữ liệu | Không lộ tài liệu ngoài quyền, kể cả qua câu trả lời AI | assistant-service gắn vai trò của người hỏi vào yêu cầu; Qdrant và Neo4j lọc theo `allowed_roles` ngay trong truy vấn |
| An toàn AI | Chống chèn lệnh; tài liệu mật không rời công ty | Đoạn trích được rào trong thẻ `<tai_lieu>`; nhà cung cấp LLM được chọn theo độ mật tài liệu (Chương 5) |
| Đáp ứng | Tải lên không làm treo giao diện | Trả `202 Accepted` kèm mã nhiệm vụ; việc nạp chạy trên nhóm luồng riêng |
| Tin cậy | Không mất tác vụ hay sự kiện khi một dịch vụ khởi động lại | Bảng `ingestion_tasks` là hàng đợi bền; sự kiện đi qua bảng outbox (mục 2.3.3) |
| Chống lạm dụng | Một người không chiếm hết tài nguyên AI | 30 yêu cầu/phút/người đếm bằng Redis; vượt ngưỡng trả `429` |
| Kịp thời | Người duyệt và người gửi biết ngay khi có việc hoặc có kết quả | Thông báo lưu trong bảng `notifications` và được đẩy qua WebSocket `/ws/notifications` |
| Đồng thời | Hai người không cùng quyết định một đơn, một yêu cầu | Cột `version` (khóa lạc quan) trên `leave_requests`, `it_tickets`; người đến sau nhận `409` |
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

Các lời gọi đồng bộ giữa dịch vụ gồm: document-service gọi ai-service để trích xuất tệp (`/api/v1/extract`), ghi và xóa vector (`/api/v1/ingest`); assistant-service gọi ai-service để hỏi đáp và tìm kiếm; workplace-service gọi ai-service để phân loại và gợi ý xử lý yêu cầu IT (`/api/v1/tickets/*`), và đọc danh bạ của identity-service khi khởi động. Mọi lời gọi nội bộ kèm `X-Internal-Token`.

Ngoài các lời gọi đồng bộ, ba loại sự kiện đi qua topic exchange `enterprise.events` của RabbitMQ, dùng giao thức AMQP 0-9-1:

| Sự kiện | Dịch vụ phát | Dịch vụ nhận | Tác dụng |
| :--- | :--- | :--- | :--- |
| `user.upserted` | identity-service, khi tạo, sửa, đổi vai trò, khóa tài khoản | workplace-service | Cập nhật bản sao chỉ đọc `user_directory` |
| `document.index-changed` | document-service, sau khi ghi hoặc xóa vector | assistant-service | Tăng `ai:answers:version`, mọi câu trả lời trong bộ đệm hết hiệu lực |
| `notification.requested` | document-service (chờ duyệt, kết quả duyệt); identity-service (đổi quản lý) | workplace-service | Tạo thông báo, đẩy qua WebSocket |
| `user.email-changed` | identity-service, khi quản trị viên đổi email đăng nhập | assistant-service, document-service | Chuyển lịch sử hội thoại và tài liệu phụ trách sang email mới |

*Bảng 2.5. Các sự kiện giữa những dịch vụ.*

Sự kiện được gửi theo mẫu transactional outbox [@richardson]: sự kiện được ghi thành một dòng của bảng `outbox_events` trong cùng giao dịch với thay đổi nghiệp vụ; `OutboxRelay` mỗi giây đọc tối đa 100 dòng chưa gửi theo thứ tự tạo và chuyển lên RabbitMQ. Mỗi bên nhận ghi mã sự kiện vào bảng `processed_events` trong cùng giao dịch xử lý và bỏ qua sự kiện đã có (idempotent consumer [@kleppmann]). Bộ xử lý lỗi được thử lại 5 lần với khoảng chờ tăng gấp đôi từ 1 giây; vẫn lỗi thì thông điệp chuyển sang hàng `.dlq` của hàng đợi đó để xem lại.

### 2.3.4. Triển khai

![Biểu đồ triển khai](assets/vp/TK_trien_khai.png)

*Hình 2.2. Biểu đồ triển khai: Docker Compose trên một máy chủ, mỗi kho dữ liệu một volume; bốn dịch vụ Java dùng chung module `platform-common`.*

## 2.4. Phân rã module và chức năng

![Sơ đồ phân rã chức năng](assets/vp/H2_2_phan_ra_chuc_nang.png)

*Hình 2.3. Phân rã hệ thống EAKWP thành 6 module và 47 chức năng.*

| Module | Mã | Chức năng | Dịch vụ | Tác nhân |
| :--- | :--- | :--- | :--- | :--- |
| M1 | CN1.1–1.3 | Đăng nhập; hồ sơ cá nhân và đổi mật khẩu; gửi yêu cầu khi quên mật khẩu | identity | Người dùng |
| | CN1.4–1.8 | Xem danh sách; tạo tài khoản với mật khẩu tạm; sửa thông tin và đổi vai trò; khóa/mở khóa và đặt lại mật khẩu (xử lý yêu cầu quên mật khẩu); gán quản lý trực tiếp | identity | Quản trị viên |
| M2 | CN2.1–2.4 | Xem và lọc tài liệu; chi tiết và phiên bản; đoạn trích; tệp gốc | document | Người dùng |
| | CN2.5–2.6 | Tải lên tài liệu mới; tải phiên bản mới (quản lý: tài liệu mình phụ trách) | document, ai-service | Quản lý, Quản trị viên |
| | CN2.7–2.8 | Đặt phiên bản hiện hành; xóa tài liệu | document, ai-service | Quản trị viên |
| | CN2.9–2.11 | Gắn nhãn tài liệu; duyệt/từ chối phiên bản; ngừng hiệu lực/khôi phục | document, ai-service | Quản trị viên |
| M3 | CN3.1–3.3 | Trích xuất PDF (có OCR), DOCX, XLSX, Markdown, HTML, TXT; chia đoạn theo cấu trúc; nhúng, ghi Qdrant và Neo4j | ai-service | Dịch vụ AI |
| | CN3.4–3.6 | Theo dõi tiến trình; thử lại bản lỗi; nạp lại bản hiện hành | document | Quản trị viên |
| M4 | CN4.1–4.3 | Hỏi đáp có trích dẫn; tìm kiếm ngữ nghĩa; xem trích dẫn trên tệp gốc | assistant, ai-service, LLM | Người dùng |
| | CN4.4 | Xem vết xử lý của tác tử | assistant | Quản trị viên |
| | CN4.5–4.7 | Ưu tiên quy định nội bộ, cảnh báo khi chỉ có nguồn bên ngoài; lịch sử hội thoại và đánh giá câu trả lời; trả lời câu hỏi lặp lại từ bộ đệm | assistant, ai-service | Người dùng |
| M5 | CN5.1–5.4 | Nhật ký truy vấn AI; trạng thái dịch vụ AI; quản trị cơ sở tri thức đồ thị; đánh giá cấu hình truy xuất | assistant, ai-service | Quản trị viên |
| | CN5.5–5.6 | Giám sát AI (từ chối, độ trễ, cảnh báo); duyệt đề xuất câu hỏi kiểm thử | assistant | Quản trị viên; Quản lý |
| M6 | CN6.1–6.3 | Gửi đơn nghỉ phép (đếm ngày làm việc, cảnh báo vượt phép); xem số dư, hủy đơn chờ duyệt; duyệt/từ chối đơn | workplace | Người dùng; Quản lý, Quản trị viên |
| | CN6.4–6.7 | Gửi yêu cầu IT có AI đề xuất nhóm và mức ưu tiên; tiếp nhận, phân loại lại; gợi ý xử lý từ kho tri thức; xử lý xong, đóng, mở lại | workplace, ai-service | Người dùng; Hỗ trợ IT |
| | CN6.8–6.9 | Thông báo thời gian thực; thống kê nghỉ phép và yêu cầu IT của đội ngũ | workplace | Mọi vai trò; Quản lý, Quản trị viên |

*Bảng 2.6. Phân rã 47 chức năng theo module và dịch vụ.*

## 2.5. Biểu đồ use case tổng quan

![Use case tổng quan](assets/vp/H2_3_use_case_tong_quan.png)

*Hình 2.4. Biểu đồ use case tổng quan của hệ thống EAKWP.*

47 chức năng được gom thành 15 use case mức cao. Hỗ trợ IT và Quản lý kế thừa Người dùng, Quản trị viên kế thừa Quản lý (Bảng 2.2). Dịch vụ AI tham gia nạp tài liệu, hỏi đáp, tìm kiếm, quản trị đồ thị và hai bước của yêu cầu IT (đề xuất phân loại, gợi ý xử lý); LLM tham gia hỏi đáp.

## 2.6. Use case chi tiết theo module

### 2.6.1. M1. Xác thực và quản lý người dùng

![Use case M1](assets/vp/H2_4_uc_xac_thuc_nguoi_dung.png)

*Hình 2.5. Use case của module Xác thực và quản lý người dùng.*

| Use case | Mô tả |
| :--- | :--- |
| Đăng nhập | Kiểm tra email, mật khẩu BCrypt và trạng thái tài khoản; cấp JWT có vai trò. Không có tự đăng ký: `POST /api/auth/register` trả `403` trừ khi bật cấu hình `app.self-registration` |
| Quên mật khẩu (gửi yêu cầu) | Mở rộng Đăng nhập: nhập email và lời nhắn; trang luôn trả cùng một câu nên không lộ email nào có tài khoản. Yêu cầu của tài khoản đang hoạt động được lưu (tối đa 3 lần/giờ) và báo cho quản trị viên; quản trị viên xác minh người yêu cầu qua số điện thoại trong hồ sơ hoặc gặp trực tiếp, rồi Đặt lại mật khẩu (yêu cầu tự đóng) hoặc Từ chối |
| Đổi mật khẩu | Mở rộng Đăng nhập: tài khoản còn mật khẩu tạm chỉ được gọi `/api/me` cho đến khi đổi; mật khẩu mới tối thiểu 8 ký tự, có chữ và số; trả JWT mới, các JWT cấp trước đó hết hiệu lực |
| Xem, sửa hồ sơ cá nhân | Xem họ tên, email, chức vụ, phòng ban, quản lý trực tiếp; người dùng chỉ tự sửa số điện thoại, các trường còn lại là dữ liệu nhân sự do quản trị viên giữ |
| Quản lý tài khoản | Xem danh sách (20 dòng/trang), tạo tài khoản với mật khẩu tạm, sửa thông tin, đổi vai trò, khóa/mở khóa, đặt lại mật khẩu (mật khẩu tạm 10 ký tự, hiện một lần). Email phải thuộc tên miền công ty (cấu hình, mặc định `@congty.vn`); email tạo nhầm được đổi, người dùng bị đăng xuất và đăng nhập lại bằng email mới |
| Gán quản lý trực tiếp | Chọn một quản lý đang hoạt động (cùng phòng được xếp trước) hoặc "Chưa có"; xác nhận trước khi lưu, cảnh báo khi khác phòng; không tự quản lý mình, không tạo vòng lặp. Nhân viên, quản lý cũ và quản lý mới nhận thông báo |

*Bảng 2.7. Use case module M1.*

### 2.6.2. M2. Quản lý tài liệu

![Use case M2](assets/vp/H2_5_uc_quan_ly_tai_lieu.png)

*Hình 2.6. Use case của module Quản lý tài liệu: tra cứu và vòng đời tệp.*

![Use case M2 quản trị tài liệu](assets/vp/H2_5b_uc_quan_tri_tai_lieu.png)

*Hình 2.7. Use case của module Quản lý tài liệu: duyệt, gắn nhãn và hiệu lực.*

| Use case | Mô tả |
| :--- | :--- |
| Xem danh sách, chi tiết, đoạn trích, tệp gốc | Chỉ tài liệu người dùng được đọc; lọc theo từ khóa, danh mục, trạng thái; đoạn trích có trang và đường dẫn mục (Chương/Điều) |
| Tải lên tài liệu mới, phiên bản mới | Quản lý hoặc quản trị viên nhập mã, tiêu đề, danh mục, vai trò được đọc, nhãn; kiểm tra tệp rồi đưa vào hàng đợi nạp. Quản lý trở thành người phụ trách tài liệu mình tải lên và chỉ tải phiên bản mới cho tài liệu mình phụ trách. Không nhận phiên bản mới khi phiên bản trước còn đang nạp |
| Đặt phiên bản hiện hành | Chỉ phiên bản đã nạp xong, đã duyệt, của tài liệu còn hiệu lực |
| Xóa tài liệu | Xóa vector ở ai-service trước, dữ liệu quan hệ sau |
| Duyệt / từ chối phiên bản | Phiên bản mới ở trạng thái chờ duyệt, chưa được trợ lý dùng. Chỉ quản trị viên duyệt: bản do quản lý tải lên luôn chờ quản trị viên; quản trị viên được tự duyệt bản của mình sau khi xác nhận, lịch sử ghi "Tự duyệt". Người tải lên được nhận diện theo mã tài khoản, không theo họ tên. Duyệt thì phiên bản được đưa vào Qdrant, Neo4j và thành hiện hành; từ chối phải ghi lý do và không bao giờ được dùng. Người tải lên nhận thông báo kết quả |
| Gắn nhãn | Mức ràng buộc (quy định nội bộ bắt buộc, hướng dẫn nội bộ, tham khảo ngoài), độ mật (mật, nội bộ, công khai), người phụ trách, hạn rà soát. Lưu vào bảng `documents` rồi nạp lại phiên bản hiện hành, nên nhãn mới đi kèm từng vector trong Qdrant và từng nút trong Neo4j; nội dung đoạn không đổi |
| Ngừng hiệu lực / khôi phục | Hết hiệu lực: `lifecycle_status = RETIRED` trong PostgreSQL, vector bị xóa khỏi Qdrant và đồ thị của tài liệu bị xóa khỏi Neo4j; hồ sơ, phiên bản và tệp gốc được giữ để tra cứu và kiểm tra. Khôi phục thì nạp lại phiên bản đã duyệt vào cả hai kho. Khác với Xóa tài liệu là xóa hẳn mọi thứ |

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
| Hỏi đáp có trích dẫn | Câu trả lời có số thứ tự trỏ tới đoạn và trang cụ thể; hệ thống giới hạn tần suất, lọc theo quyền và ghi nhật ký. Mọi câu hỏi tìm trong toàn bộ tài liệu được phép đọc, quy định nội bộ đứng trước; câu trả lời chỉ dựa trên tài liệu bên ngoài có cảnh báo. Mở rộng: sinh câu trả lời qua LLM, xem trích dẫn trên tệp gốc. Vết xử lý của tác tử (luật, công cụ, thời gian từng bước) chỉ hiện cho quản trị viên |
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

### 2.6.6. M6. Nghiệp vụ văn phòng

![Use case M6](assets/vp/H2_8b_uc_van_phong.png)

*Hình 2.11. Use case của module Nghiệp vụ văn phòng: nghỉ phép và yêu cầu IT.*

| Use case | Mô tả |
| :--- | :--- |
| Gửi đơn nghỉ phép | Chọn khoảng ngày, nhập lý do (10–500 ký tự). Chỉ đếm ngày làm việc (bỏ thứ Bảy, Chủ nhật); không xin cho ngày đã qua, không kéo sang năm sau, không trùng đơn đang chờ hoặc đã duyệt. Phép năm mặc định 12 ngày; phần vượt số dư (đã trừ đơn đang chờ) là nghỉ không lương và phải được nhân viên xác nhận |
| Xem số dư, hủy đơn | Số ngày được phép, đã dùng, đang chờ, còn lại; nhân viên hủy được đơn của mình khi đơn còn chờ duyệt |
| Duyệt / từ chối đơn nghỉ | Quản lý trực tiếp của nhân viên duyệt, kèm ghi chú; người chưa có quản lý (hoặc quản lý bị khóa, bị đổi vai trò) thì quản trị viên duyệt. Không ai tự duyệt đơn của mình. Mỗi quyết định được ghi vào bảng `approvals` |
| Xem thống kê đội ngũ | Quản lý xem số ngày nghỉ, đơn theo trạng thái của nhân viên mình quản lý trực tiếp; quản trị viên xem toàn công ty; kèm số liệu yêu cầu IT |
| Gửi yêu cầu IT | Tiêu đề, mô tả, nhóm (Mạng, Phần cứng, Phần mềm, Tài khoản, Khác), mức ưu tiên, tệp đính kèm đến 10 MB. Mở rộng: AI đề xuất nhóm, mức ưu tiên và độ tin cậy; người gửi quyết định cuối cùng. Mã yêu cầu dạng `IT-<năm>-<số>` lấy từ sequence nên không trùng |
| Tiếp nhận, phân loại lại | Hỗ trợ IT nhận yêu cầu (một yêu cầu chỉ một người xử lý), sửa nhóm hoặc mức ưu tiên kèm ghi chú. Mở rộng: gợi ý các bước xử lý do tác tử hỏi đáp lấy từ kho tri thức, có trích dẫn; kho không có thì trả danh sách kiểm tra theo nhóm |
| Xử lý xong, đóng, mở lại | IT ghi cách đã xử lý; người gửi xác nhận đóng hoặc mở lại nếu sự cố còn |
| Nhận thông báo | Đơn mới, kết quả duyệt, yêu cầu được nhận hay được xử lý, phiên bản tài liệu chờ duyệt: lưu và đẩy qua WebSocket, chuông trên thanh tiêu đề |

*Bảng 2.12. Use case module M6.*

## 2.7. Kịch bản use case

Mỗi kịch bản gồm tác nhân, điều kiện trước và sau, luồng chuẩn và luồng ngoại lệ.

### 2.7.1. Kịch bản Đăng nhập

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng |
| Trước / sau | Có tài khoản do quản trị viên cấp, chưa đăng nhập / Trình duyệt giữ JWT hạn 1 giờ, mở trang Tổng quan (mọi vai trò); tải lại trang thì ở nguyên trang đang xem |
| Luồng chuẩn | 1. Nhập email, mật khẩu.<br>2. `POST /api/auth/login` qua gateway tới identity-service.<br>3. `AuthService` tìm người dùng theo email.<br>4. So khớp BCrypt.<br>5. Kiểm tra tài khoản còn hoạt động.<br>6. `JwtService` sinh JWT.<br>7. Trả `token`, `role`, `fullName`, `mustChangePassword`.<br>8. Giao diện lưu phiên và mở trang Tổng quan, không quay lại trang của phiên trước (phiên đó có thể thuộc vai trò khác). |
| Ngoại lệ | 3a/4a. Sai email hoặc mật khẩu: `401` "Email hoặc mật khẩu không đúng."<br>5a. Tài khoản bị khóa: `403` "Tài khoản đã bị khóa."<br>8a. `mustChangePassword = true`: chuyển tới trang đổi mật khẩu; mọi API khác trả `403 PASSWORD_CHANGE_REQUIRED`.<br>8b. Token hết hạn hoặc cấp trước lần đổi mật khẩu gần nhất: `401`, về trang đăng nhập.<br>Quên mật khẩu: bấm "Quên mật khẩu?", gửi email (`POST /api/auth/forgot-password`, luôn `202`); quản trị viên xác minh và cấp mật khẩu tạm, người dùng đăng nhập theo nhánh 8a. |

*Bảng 2.13. Kịch bản Đăng nhập.*

### 2.7.2. Kịch bản Quản lý người dùng

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên |
| Trước / sau | Đăng nhập `ADMIN` / Tài khoản được tạo hoặc cập nhật, sự kiện `user.upserted` được phát; đổi vai trò hay khóa có hiệu lực từ yêu cầu kế tiếp của người đó |
| Luồng chuẩn | 1. Mở trang Người dùng, tải danh sách phân trang.<br>2. Thêm người dùng: họ tên, email, chức vụ, phòng ban, mật khẩu tạm, vai trò.<br>3. Kiểm tra email chưa có, kiểm tra độ mạnh mật khẩu, băm mật khẩu, lưu với `active = true`, `must_change_password = true`, ghi sự kiện vào outbox.<br>4. Sửa thông tin (`PATCH /api/users/{id}`), đổi vai trò (`.../role`).<br>5. Đặt lại mật khẩu (`POST .../reset-password`): trả mật khẩu tạm một lần, cập nhật `password_changed_at`.<br>6. Khóa hoặc mở khóa (`PATCH .../status`). |
| Ngoại lệ | 3a. Email đã có: `409` "Email đã tồn tại."<br>3b. Mật khẩu yếu: `400` "Mật khẩu phải có cả chữ và số."<br>4a. Vai trò ngoài bốn vai trò: `400` "Vai trò không hợp lệ."<br>Người gọi không phải `ADMIN`: `403`. |

*Bảng 2.14. Kịch bản Quản lý người dùng.*

### 2.7.3. Kịch bản Tải lên tài liệu mới

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản lý hoặc Quản trị viên (tải lên); Quản trị viên (duyệt); Dịch vụ AI |
| Trước / sau | Đăng nhập `MANAGER` hoặc `ADMIN`, có tệp / Có tài liệu, phiên bản 1 và nhiệm vụ nạp; quản lý tải lên thì là người phụ trách; nạp xong thì phiên bản ở trạng thái chờ duyệt và chỉ được trợ lý dùng sau khi quản trị viên duyệt |
| Luồng chuẩn | 1. Nhập mã, tiêu đề, danh mục, vai trò được đọc (trống là `*`), nhãn; chọn tệp.<br>2. `POST /api/documents/upload` (multipart).<br>3. Kiểm tra mã chưa tồn tại.<br>4. Kiểm tra tệp: đuôi được hỗ trợ, byte đầu khớp đuôi (`%PDF-` cho PDF, ZIP cho DOCX/XLSX, không có byte NUL cho văn bản), không quá 25 MB; lưu với tên UUID, tính SHA-256.<br>5. Lưu tài liệu, phiên bản số 1 (`PROCESSING`, chờ duyệt) và nhiệm vụ nạp trong một giao dịch.<br>6. Giao nhiệm vụ cho hàng đợi nạp, trả ngay `202` kèm mã nhiệm vụ.<br>7. Giao diện hiển thị tiến trình.<br>8. Nạp xong bước 3, phiên bản `INGESTED` chờ duyệt; quản trị viên nhận thông báo.<br>9. Quản trị viên bấm Duyệt: phiên bản được ghi vào Qdrant, Neo4j và thành hiện hành; người tải lên nhận thông báo kết quả. |
| Ngoại lệ | 3a. `409` "Mã tài liệu đã tồn tại."<br>4a. `400` "Vui lòng chọn tệp tài liệu."<br>4b. `400` "Chỉ hỗ trợ tệp PDF, Word (.docx), Excel (.xlsx), Markdown, HTML hoặc văn bản (.txt)."<br>4c. `400` "Nội dung tệp không khớp với định dạng .pdf."<br>4d. `413` "Tệp vượt quá 25 MB."<br>5a. Lỗi khi lưu: xóa tệp vừa ghi.<br>7a. Lỗi khi nạp: phiên bản `FAILED` kèm lý do.<br>9a. Từ chối (bắt buộc lý do): phiên bản `REJECTED`, không được dùng; người tải lên nhận lý do.<br>9b. Quản lý gọi duyệt hoặc từ chối: `403` "Chỉ quản trị viên được duyệt tài liệu."<br>9c. Quản trị viên tự duyệt khi cấu hình bắt buộc người duyệt thứ hai: `403`. |

*Bảng 2.15. Kịch bản Tải lên tài liệu mới.*

### 2.7.4. Kịch bản Tải lên phiên bản mới và đặt hiện hành

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản lý phụ trách tài liệu hoặc Quản trị viên (tải lên); Quản trị viên (duyệt, đặt hiện hành) |
| Trước / sau | Tài liệu đã có, không phiên bản nào đang `PROCESSING` / Phiên bản mới được nạp, duyệt và thành hiện hành; vector các bản khác bị xóa khỏi Qdrant, bản ghi được giữ |
| Luồng chuẩn | 1. Mở chi tiết tài liệu, chọn Tải phiên bản mới.<br>2. Kiểm tra không có phiên bản đang nạp, lưu tệp, tạo phiên bản `PROCESSING` và nhiệm vụ nạp.<br>3. Nạp và duyệt như kịch bản 2.7.3.<br>4. Khi được duyệt, phiên bản thành hiện hành và vector các phiên bản khác bị xóa.<br>5. Muốn quay về bản cũ: chọn phiên bản, bấm Đặt hiện hành (`PATCH /api/documents/versions/{id}/current`); vector bản đó được ghi lại trước khi đổi cờ. |
| Ngoại lệ | 2a. `409` "Vui lòng đợi phiên bản trước nạp xong."<br>2b. Quản lý không phụ trách tài liệu: `403` "Chỉ người phụ trách tài liệu hoặc quản trị viên mới tải được phiên bản mới."<br>5a. `409` "Chỉ đặt phiên bản đã nạp làm hiện hành."<br>5b. `409` "Chỉ đặt hiện hành được phiên bản đã duyệt của tài liệu còn hiệu lực."<br>5c. Không ghi lại được vector: `502`, cờ hiện hành giữ nguyên. |

*Bảng 2.16. Kịch bản Tải lên phiên bản mới và đặt hiện hành.*

### 2.7.5. Kịch bản Thử lại và nạp lại

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên |
| Trước / sau | Thử lại: phiên bản `FAILED`. Nạp lại: phiên bản hiện hành `INGESTED` / Phiên bản được nạp lại từ tệp gốc, đoạn và vector cũ được thay |
| Luồng chuẩn | 1. Bấm Thử lại (`POST /api/documents/versions/{id}/retry`) hoặc Nạp lại (`.../reindex`).<br>2. Kiểm tra trạng thái và tệp gốc.<br>3. Thử lại: xóa các đoạn cũ rồi chuyển về `PROCESSING`. Nạp lại: chuyển về `PROCESSING`, giữ đoạn cũ tới khi có kết quả mới.<br>4. Tạo nhiệm vụ (`PROCESS` hoặc `REINDEX`) và giao cho hàng đợi. |
| Ngoại lệ | 2a. `409` "Chỉ có thể nạp lại phiên bản đang lỗi."<br>2b. `409` "Chỉ nạp lại được phiên bản hiện hành đã nạp xong."<br>2c. `400` "Tệp gốc không còn trên máy chủ, vui lòng tải phiên bản mới." |

*Bảng 2.17. Kịch bản Thử lại và nạp lại.*

### 2.7.6. Kịch bản Hỏi đáp có trích dẫn

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng; Dịch vụ AI; LLM |
| Trước / sau | Đăng nhập, có tài liệu đã duyệt mà người dùng được đọc / Câu trả lời có trích dẫn hoặc lời từ chối; câu hỏi, câu trả lời và trích dẫn được lưu vào phiên; một dòng `ai_audit_logs` |
| Luồng chuẩn | 1. Nhập câu hỏi.<br>2. `POST /api/ai/chat` qua gateway tới assistant-service.<br>3. `ChatHistoryService` đọc hai lượt hỏi–đáp gần nhất của phiên làm ngữ cảnh.<br>4. `AiGatewayService` tăng bộ đếm Redis, đặt phạm vi Chung, gắn vai trò từ token.<br>5. Câu hỏi độc lập đã có trong bộ đệm: trả ngay.<br>6. ai-service giao cho tác tử: nhận diện câu hỏi, chọn luật, chọn công cụ.<br>7. Truy xuất Qdrant và Neo4j có lọc quyền, ưu tiên tài liệu nội bộ, chấm lại, chọn bằng chứng.<br>8. LLM được phép theo độ mật tài liệu viết câu trả lời có trích dẫn; bộ kiểm định đối chiếu với đoạn trích.<br>9. Ghi nhật ký, lưu bộ đệm nếu có trích dẫn; lưu tin nhắn và trích dẫn vào phiên.<br>10. Giao diện hiển thị câu trả lời, trích dẫn (vết tác tử chỉ hiện với quản trị viên); bấm trích dẫn để mở tệp gốc tại đoạn được tô. |
| Ngoại lệ | 4a. `429` "Bạn gửi quá nhiều yêu cầu, vui lòng thử lại sau một phút." (nhật ký `RATE_LIMITED`).<br>6a. ai-service không phản hồi: `502` (nhật ký `ERROR`).<br>7a. Không đủ bằng chứng: từ chối, không gọi LLM.<br>8a. Không có LLM hoặc LLM lỗi: trả trích đoạn nguyên văn.<br>8b. Câu hỏi có dấu hiệu chèn lệnh: gắn cờ, ghi nhật ký, không lưu bộ đệm. |

*Bảng 2.18. Kịch bản Hỏi đáp có trích dẫn.*

### 2.7.7. Kịch bản Tìm kiếm ngữ nghĩa

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng; Dịch vụ AI |
| Trước / sau | Đăng nhập / Danh sách đoạn xếp theo độ liên quan; nhật ký `SEARCH` |
| Luồng chuẩn | 1. Nhập từ khóa hoặc câu hỏi, có thể chọn tài liệu và số kết quả.<br>2. assistant-service áp dụng giới hạn tần suất và quyền như kịch bản 2.7.6 (tìm kiếm không dùng bộ đệm).<br>3. ai-service nhúng truy vấn, tìm Qdrant có lọc quyền, chấm lại, trả đoạn kèm điểm, trang, đường dẫn mục.<br>4. Giao diện tô đậm từ khớp, cho mở đoạn trên tệp gốc. |
| Ngoại lệ | 2a. Như 4a của kịch bản 2.7.6.<br>3a. Không đoạn nào đạt ngưỡng: danh sách rỗng, gợi ý từ khóa khác. |

*Bảng 2.19. Kịch bản Tìm kiếm ngữ nghĩa.*

### 2.7.8. Kịch bản Xóa tài liệu

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản trị viên; Dịch vụ AI |
| Trước / sau | Đăng nhập `ADMIN`, đã chọn tài liệu / Vector, đoạn, phiên bản, nhiệm vụ, tài liệu và tệp gốc bị xóa; sự kiện `document.index-changed` được phát |
| Luồng chuẩn | 1. Chọn tài liệu, bấm Xóa, xác nhận.<br>2. Kiểm tra không tài liệu nào đang nạp.<br>3. Gọi ai-service xóa vector và nút đồ thị theo `document_id`.<br>4. Xóa tệp của mọi phiên bản.<br>5. Xóa dữ liệu quan hệ trong một giao dịch.<br>6. Trả số tài liệu đã xóa. |
| Ngoại lệ | 1a. `400` "Vui lòng chọn tài liệu cần xóa."<br>2a. `409` "Không thể xóa ... khi đang nạp."<br>3a. ai-service lỗi: `502`, không xóa dữ liệu trong PostgreSQL. |

*Bảng 2.20. Kịch bản Xóa tài liệu.*

### 2.7.9. Kịch bản Gửi và duyệt đơn nghỉ phép

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng (gửi); Quản lý trực tiếp hoặc Quản trị viên (duyệt) |
| Trước / sau | Đăng nhập / Đơn `PENDING` được lưu, người duyệt được báo; sau quyết định, đơn `APPROVED` hoặc `REJECTED`, một dòng `approvals`, nhân viên được báo |
| Luồng chuẩn | 1. Mở Nghỉ phép, tab Tạo đơn nghỉ; chọn ngày bắt đầu, ngày kết thúc, nhập lý do. Giao diện hiện số ngày làm việc.<br>2. `POST /api/leave-requests` tới workplace-service.<br>3. Kiểm tra khoảng ngày, đếm ngày làm việc, kiểm tra trùng đơn.<br>4. Tính số dư năm (đã trừ đơn đang chờ) và số ngày không lương.<br>5. Lưu đơn `PENDING`; báo người duyệt: quản lý trực tiếp đang hoạt động, nếu không có thì các quản trị viên.<br>6. Người duyệt mở Phê duyệt nghỉ phép, xem lịch sử đơn của nhân viên, bấm Duyệt hoặc Từ chối kèm ghi chú (`PATCH .../approve`, `.../reject`).<br>7. Kiểm tra quyền, cập nhật đơn, ghi `approvals`, báo nhân viên. |
| Ngoại lệ | 3a. Ngày kết thúc trước ngày bắt đầu, ngày đã qua, kéo sang năm sau, chỉ gồm thứ Bảy, Chủ nhật: `400`.<br>3b. Trùng đơn đang chờ hoặc đã duyệt: `409`.<br>4a. Vượt số dư mà chưa xác nhận: `400 LEAVE_EXCEEDS_BALANCE`; giao diện hỏi xác nhận nghỉ không lương rồi gửi lại.<br>7a. Người duyệt không phải quản lý trực tiếp, không phải quản trị viên, hoặc duyệt đơn của chính mình: `403`.<br>7b. Đơn đã được xử lý hoặc hủy: `409`.<br>Nhân viên hủy đơn còn chờ: `CANCELLED`. |

*Bảng 2.21. Kịch bản Gửi và duyệt đơn nghỉ phép.*

### 2.7.10. Kịch bản Gửi và xử lý yêu cầu IT

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng (gửi); Hỗ trợ IT (xử lý); Dịch vụ AI |
| Trước / sau | Đăng nhập / Yêu cầu có mã `IT-<năm>-<số>`, đi qua `OPEN → IN_PROGRESS → RESOLVED → CLOSED`; mỗi bước ghi `approvals` và báo người liên quan |
| Luồng chuẩn | 1. Mở Yêu cầu IT, tab Tạo yêu cầu; nhập tiêu đề, mô tả, có thể đính kèm tệp.<br>2. Bấm Phân tích bằng AI: `POST /api/it-requests/classify-preview`; ai-service chấm theo từ khóa, độ tin cậy dưới 0,6 thì hỏi LLM; trả nhóm, mức ưu tiên, độ tin cậy.<br>3. Người gửi áp dụng hoặc sửa đề xuất, bấm Gửi (`POST /api/it-requests`); đề xuất của AI được lưu kèm để đo độ chính xác.<br>4. Lưu yêu cầu `OPEN`, báo nhóm Hỗ trợ IT.<br>5. Hỗ trợ IT bấm Tiếp nhận (`PATCH .../assign`): `IN_PROGRESS`, người gửi được báo.<br>6. Bấm Gợi ý xử lý: tác tử hỏi đáp tìm các bước trong kho tri thức, có trích dẫn.<br>7. Ghi cách xử lý, bấm Xử lý xong (`.../resolve`): `RESOLVED`, người gửi được báo.<br>8. Người gửi xác nhận đóng (`CLOSED`) hoặc mở lại (`REOPENED`). |
| Ngoại lệ | 2a. AI không phản hồi: trả `UNCLASSIFIED`, người gửi tự chọn.<br>3a. Thiếu tiêu đề, mô tả hoặc nhóm sai: `400`.<br>3b. Tệp đính kèm quá 10 MB: yêu cầu vẫn được tạo, giao diện báo chưa tải được tệp.<br>5a. Yêu cầu đã có người khác nhận: `409`.<br>6a. Kho tri thức không có nội dung phù hợp: danh sách kiểm tra theo nhóm, ghi rõ không có trích dẫn.<br>7a. Người xử lý không phải người đã nhận: `403`. |

*Bảng 2.22. Kịch bản Gửi và xử lý yêu cầu IT.*

## 2.8. Biểu đồ tuần tự

Trong các biểu đồ tuần tự, trang giao diện là lớp biên, controller và service là lớp điều khiển, repository là lớp thực thể; thông điệp trả về vẽ nét đứt, nhánh rẽ đặt trong khối `alt`, vòng lặp trong khối `loop`.

### 2.8.1. Đăng nhập

![Tuần tự đăng nhập](assets/vp/H2_9_tuan_tu_dang_nhap.png)

*Hình 2.12. Biểu đồ tuần tự chức năng Đăng nhập.*

### 2.8.2. Quản lý người dùng

![Tuần tự quản lý người dùng](assets/vp/SQ_quan_ly_nguoi_dung.png)

*Hình 2.13. Biểu đồ tuần tự chức năng Quản lý người dùng (tạo và khóa tài khoản).*

### 2.8.3. Tải lên và nạp tài liệu

![Tuần tự tải lên và nạp](assets/vp/H2_10_tuan_tu_tai_len_nap.png)

*Hình 2.14. Biểu đồ tuần tự chức năng Tải lên và nạp tài liệu.*

### 2.8.4. Tải phiên bản mới và đặt hiện hành

![Tuần tự phiên bản mới](assets/vp/SQ_phien_ban_moi.png)

*Hình 2.15. Biểu đồ tuần tự chức năng Tải phiên bản mới và đặt hiện hành.*

### 2.8.5. Thử lại nạp

![Tuần tự thử lại](assets/vp/SQ_thu_lai_nap_lai.png)

*Hình 2.16. Biểu đồ tuần tự chức năng Thử lại nạp tài liệu.*

### 2.8.6. Hỏi đáp có trích dẫn

![Tuần tự hỏi đáp](assets/vp/H2_11_tuan_tu_hoi_dap.png)

*Hình 2.17. Biểu đồ tuần tự chức năng Hỏi đáp có trích dẫn.*

### 2.8.7. Tìm kiếm ngữ nghĩa

![Tuần tự tìm kiếm](assets/vp/SQ_tim_kiem.png)

*Hình 2.18. Biểu đồ tuần tự chức năng Tìm kiếm ngữ nghĩa.*

### 2.8.8. Xóa tài liệu

![Tuần tự xóa tài liệu](assets/vp/SQ_xoa_tai_lieu.png)

*Hình 2.19. Biểu đồ tuần tự chức năng Xóa tài liệu.*

### 2.8.9. Gửi và duyệt đơn nghỉ phép

![Tuần tự nghỉ phép](assets/vp/SQ_nghi_phep.png)

*Hình 2.20. Biểu đồ tuần tự chức năng Gửi và duyệt đơn nghỉ phép.*

`approversOf` trả về quản lý trực tiếp còn hoạt động và còn vai trò `MANAGER`; nếu không có thì trả về các quản trị viên. `canDecide` dùng đúng quy tắc đó khi duyệt, khi liệt kê đơn chờ và khi xem lịch sử, nên người được báo cũng là người được duyệt.

### 2.8.10. Gửi và xử lý yêu cầu IT

![Tuần tự yêu cầu IT](assets/vp/SQ_yeu_cau_it.png)

*Hình 2.21. Biểu đồ tuần tự chức năng Gửi và xử lý yêu cầu IT.*

## 2.9. Biểu đồ hoạt động và biểu đồ trạng thái

Mỗi biểu đồ hoạt động chia làn theo bên thực hiện: người dùng, frontend, backend (api-gateway và dịch vụ Java phụ trách chức năng) và ai-service.

### 2.9.1. Đăng nhập và quản lý người dùng

![Hoạt động đăng nhập](assets/vp/HD_dang_nhap.png)

*Hình 2.22. Biểu đồ hoạt động chức năng Đăng nhập.*

![Hoạt động quản lý người dùng](assets/vp/HD_quan_ly_nguoi_dung.png)

*Hình 2.23. Biểu đồ hoạt động chức năng Quản lý người dùng.*

### 2.9.2. Tải lên và nạp tài liệu

![Hoạt động tải lên và nạp](assets/vp/HD_tai_len_nap.png)

*Hình 2.24. Biểu đồ hoạt động chức năng Tải lên và nạp tài liệu.*

### 2.9.3. Hỏi đáp và tìm kiếm

![Hoạt động hỏi đáp](assets/vp/HD_hoi_dap.png)

*Hình 2.25. Biểu đồ hoạt động chức năng Hỏi đáp có trích dẫn.*

![Hoạt động tìm kiếm](assets/vp/HD_tim_kiem.png)

*Hình 2.26. Biểu đồ hoạt động chức năng Tìm kiếm ngữ nghĩa.*

### 2.9.4. Xóa tài liệu

![Hoạt động xóa tài liệu](assets/vp/HD_xoa_tai_lieu.png)

*Hình 2.27. Biểu đồ hoạt động chức năng Xóa tài liệu.*

### 2.9.5. Vòng đời phiên bản tài liệu

![Vòng đời phiên bản](assets/vp/H2_12_hoat_dong_vong_doi_phien_ban.png)

*Hình 2.28. Biểu đồ hoạt động vòng đời của một phiên bản tài liệu.*

| Bước | Trạng thái nhiệm vụ | Thông điệp hiển thị (rút gọn) |
| ---: | :--- | :--- |
| 0 | `PROCESSING` | Đang chờ trong hàng đợi |
| 1 | `PROCESSING` | Đang đọc tệp tài liệu (OCR nếu là PDF scan) |
| 2 | `PROCESSING` | Đã trích xuất N trang (OCR k trang), đang chia đoạn |
| 3 | `PROCESSING` | Đã tạo M đoạn trích, đang tạo embedding |
| 4 | `PROCESSING` | Đang ghi kho vector |
| 5 | `INGESTED` | Đã đưa tài liệu vào kho vector, hoặc: phiên bản đang chờ duyệt |
| giữ nguyên | `FAILED` | Lý do lỗi |

*Bảng 2.23. Các bước của nhiệm vụ nạp.*

### 2.9.6. Biểu đồ trạng thái

Trạng thái `INGESTED` của phiên bản có ba trạng thái con: chờ duyệt, hiện hành và không hiện hành. Phiên bản chờ duyệt chỉ có thể được duyệt hoặc từ chối; chỉ phiên bản hiện hành được nạp lại. Nhiệm vụ nạp được lưu trong bảng `ingestion_tasks`; nhiệm vụ còn ở `PROCESSING` khi dịch vụ khởi động lại được giao lại. Nhiệm vụ loại `PUBLISH`, tạo ra khi phiên bản được duyệt, bắt đầu từ bước 4.

![Trạng thái phiên bản](assets/vp/TT_phien_ban.png)

*Hình 2.29. Biểu đồ trạng thái của một phiên bản tài liệu.*

![Trạng thái nhiệm vụ nạp](assets/vp/TT_nhiem_vu_nap.png)

*Hình 2.30. Biểu đồ trạng thái của nhiệm vụ nạp (`ingestion_tasks`).*

![Trạng thái yêu cầu IT](assets/vp/TT_yeu_cau_it.png)

*Hình 2.31. Biểu đồ trạng thái của yêu cầu IT (`it_tickets`).*

Yêu cầu IT có vòng mở lại: yêu cầu đã xử lý hoặc đã đóng được người gửi mở lại thì quay về hàng đợi. Đơn nghỉ đơn giản hơn: `PENDING` chuyển sang `APPROVED`, `REJECTED` (người duyệt) hoặc `CANCELLED` (nhân viên hủy), đều là trạng thái cuối.

## 2.10. Từ phân tích đến thiết kế lớp

### 2.10.1. Biểu đồ lớp phân tích

Biểu đồ lớp phân tích của mỗi chức năng gồm các lớp giao diện và các lớp thực thể mà chức năng dùng tới. Thuộc tính của lớp giao diện có tiền tố `in` (ô nhập, ô chọn), `out` (dữ liệu hiển thị) và `sub` (nút gửi, liên kết). Mỗi bước xử lý trong kịch bản được gán thành phương thức của lớp thực thể giữ dữ liệu tương ứng.

![Biểu đồ lớp phân tích của chức năng Hỏi đáp có trích dẫn](assets/vp/PT_1_bce_hoi_dap.png)

*Hình 2.32. Biểu đồ lớp phân tích của chức năng Hỏi đáp có trích dẫn.*

| Phương thức | Đầu vào | Đầu ra | Lớp chủ thể |
| :--- | :--- | :--- | :--- |
| `kiemTraQuyen()` | email trong token | vai trò, trạng thái tài khoản | `NguoiDung` |
| `layLichSu()` | mã phiên | hai lượt hỏi–đáp gần nhất | `PhienHoiThoai` |
| `chonLuat()` | quan sát về câu hỏi | luật có ưu tiên cao nhất | `LuatTacTu` |
| `layGiaTriHienHanh()` | thuộc tính | giá trị đã được chấp nhận, nguồn | `DuKien` |
| `timTheoNghia()`, `timTheoThucThe()` | câu hỏi, vai trò | danh sách đoạn kèm điểm | `DoanTaiLieu` |
| `luuTinNhan()` | câu hỏi, câu trả lời, trích dẫn | tin nhắn đã lưu | `PhienHoiThoai` |
| `ghiNhatKy()` | người hỏi, câu hỏi, trạng thái, độ trễ | dòng nhật ký | `NhatKyAI` |

*Bảng 2.24. Phương thức của các lớp thực thể trong chức năng Hỏi đáp có trích dẫn.*

![Biểu đồ lớp phân tích của chức năng Tải lên và nạp tài liệu](assets/vp/PT_2_bce_nap_tai_lieu.png)

*Hình 2.33. Biểu đồ lớp phân tích của chức năng Tải lên và nạp tài liệu.*

![Biểu đồ lớp phân tích của chức năng Quản trị cơ sở tri thức](assets/vp/PT_3_bce_quan_tri_kb.png)

*Hình 2.34. Biểu đồ lớp phân tích của chức năng Quản trị cơ sở tri thức.*

### 2.10.2. Kiến trúc phân tầng

![Kiến trúc phân tầng](assets/vp/TK2_1_kien_truc_phan_tang.png)

*Hình 2.35. Kiến trúc phân tầng của EAKWP và các lớp thuộc mỗi tầng.*

Mỗi dịch vụ được tổ chức theo kiến trúc phân tầng: mỗi tầng chỉ gọi tầng ngay dưới; dịch vụ Java gọi ai-service qua các lớp client ở tầng 4; frontend chỉ gọi api-gateway.

| Tầng | Lớp (dịch vụ Java / ai-service) | Phương thức chính | Phụ thuộc được phép |
| :--- | :--- | :--- | :--- |
| 1. Trình bày | `LoginPage`, `ChatPage`, `SearchPage`, `DocumentsPage`, `UploadPage`, `UsersPage`, `LeavePage`, `ApprovalsPage`, `TicketsPage`, `TicketQueuePage` (React); quyền theo vai trò ở một chỗ (`permissions.ts`) | `chatApi.ask`, `documentsApi.*`, `leaveApi.*`, `ticketsApi.*` | Chỉ REST và WebSocket qua api-gateway |
| 2. API | api-gateway; `AuthController`, `UserController`, `DocumentController`, `AiGatewayController`, `LeaveController`, `TicketController`, `NotificationController` / router `chat`, `search`, `extract`, `ingest`, `tickets`, `knowledge_graph` | `login`, `upload`, `setCurrent`, `chat`, `approve`, `assign` / `ask_document_question`, `ingest_chunks`, `classify` | Tầng 3; quyền qua cấu hình bảo mật, `X-Internal-Token` |
| 3. Nghiệp vụ | `AuthService`, `UserService`, `DocumentService`, `DocumentReviewService`, `IngestionQueue`, `IngestionService`, `AiGatewayService`, `LeaveService`, `TicketService`, `NotificationService` / `RuleBasedAgent`, `RAGService`, `answer_policy`, `tickets` | `upload`, `approve`, `process`, `chat`, `create`, `approversOf` / `ask`, `retrieve_hits`, `classify`, `suggest` | Tầng 4 |
| 4. Truy cập dữ liệu, tích hợp | `*Repository`, `AiParseClient`, `AiIngestClient`, `AiGatewayClient`, `AiRateLimiter`, `PdfProcessor`, `EventPublisher`, `OutboxRelay`, `UserDirectorySync` / `VectorRetriever`, `EmbeddingService`, `RerankerService`, `QdrantService`, `Neo4jStore`, `llm_client` | `parse`, `ingest`, `allow`, `publish` / `search`, `rerank`, `graph_candidates`, `chat_completion` | Tầng 5 |
| 5. Lưu trữ | PostgreSQL (4 CSDL), Redis, RabbitMQ, kho tệp / Qdrant, Neo4j, API LLM | JPA, `INCR`, AMQP / HTTP, Bolt + Cypher, HTTPS | Không phụ thuộc ngược |

*Bảng 2.25. Tầng, lớp, phương thức chính và phụ thuộc được phép.*

### 2.10.3. Biểu đồ lớp thiết kế theo module

Trong các biểu đồ lớp thiết kế, `-` là private, `+` là public, mũi tên nét đứt là phụ thuộc.

![Lớp backend: quản lý tài liệu](assets/vp/TK2_2_lop_backend_tai_lieu.png)

*Hình 2.36. Biểu đồ lớp module tài liệu của document-service.*

![Lớp backend: nạp tài liệu](assets/vp/TK2_3_lop_backend_nap_tai_lieu.png)

*Hình 2.37. Biểu đồ lớp luồng nạp tài liệu: từ document-service sang API nội bộ của ai-service.*

![Lớp backend: AI Gateway](assets/vp/TK2_4_lop_backend_ai_gateway.png)

*Hình 2.38. Biểu đồ lớp module hỏi đáp của assistant-service.*

![Lớp backend: xác thực và người dùng](assets/vp/TK2_5_lop_backend_xac_thuc.png)

*Hình 2.39. Biểu đồ lớp module xác thực và người dùng.*

![Lớp ai-service: hỏi đáp](assets/vp/TK2_6_lop_ai_hoi_dap.png)

*Hình 2.40. Biểu đồ lớp luồng hỏi đáp của ai-service: tác tử, RAG và truy cập kho.*

![Lớp ai-service: cơ sở tri thức](assets/vp/TK2_7_lop_ai_tri_thuc.png)

*Hình 2.41. Biểu đồ lớp phần cơ sở tri thức của ai-service.*

## 2.11. Thiết kế cơ sở dữ liệu

### 2.11.1. Lựa chọn SQL và NoSQL

| Kho | Loại | Mô hình | Dữ liệu | Đặc điểm sử dụng |
| :--- | :--- | :--- | :--- | :--- |
| PostgreSQL 15 | SQL | Bảng, khóa chính, khóa ngoại, `UNIQUE`, `CHECK` | Người dùng, tài liệu, phiên bản, đoạn, nhiệm vụ, nhật ký AI, hội thoại, outbox | Cần giao dịch ACID khi đổi hiện hành hay xóa nhiều bảng, ràng buộc duy nhất, lọc và phân trang |
| Qdrant | NoSQL – vector | Điểm gồm vector 384 chiều và payload JSON | Vector của từng đoạn kèm quyền và nhãn | Tìm k láng giềng gần theo cosine trên chỉ mục HNSW [@hnsw], lọc payload ngay trong truy vấn |
| Neo4j 5 | NoSQL – đồ thị | Nút, cạnh có nhãn và thuộc tính | Tài liệu, đoạn, thực thể, khẳng định, bản thể, luật (Chương 4) | Truy vấn nhiều bước nhảy và suy diễn bằng Cypher [@cypher] |
| Redis 7 | NoSQL – khóa – giá trị | Khóa → giá trị, có thời hạn | Bộ đếm tần suất, bộ đệm câu trả lời | `INCR` nguyên tử, tự hết hạn, độ trễ dưới mili giây |

*Bảng 2.26. Lựa chọn SQL và NoSQL cho từng loại dữ liệu.*

PostgreSQL là nguồn dữ liệu gốc; Qdrant và Neo4j dựng lại được từ `document_chunks` và tệp gốc, Redis chỉ chứa dữ liệu tạm. Mỗi đoạn có một `chunk_id` dùng chung ở cả ba kho.

### 2.11.2. Sơ đồ thực thể – quan hệ

![ERD của bốn cơ sở dữ liệu](assets/vp/H2_14_erd_postgresql.png)

*Hình 2.42. Sơ đồ thực thể – quan hệ của các bảng tài khoản, tài liệu và trợ lý AI.*

Tên mỗi bảng có tiền tố là cơ sở dữ liệu chứa nó. Nét liền là khóa ngoại với `ON DELETE CASCADE` trong cùng một cơ sở dữ liệu; nét đứt có nhãn (`user_email`, `owner_email`, `chunk_id`) là tham chiếu theo giá trị giữa hai cơ sở dữ liệu khác nhau. `user_directory` là bản sao chỉ đọc của `users`, cập nhật bằng sự kiện `user.upserted`. Bảng `outbox_events` và `processed_events` có ở mọi cơ sở dữ liệu (Bảng 2.28).

![ERD của workplace_db](assets/vp/H2_14b_erd_workplace.png)

*Hình 2.43. Sơ đồ thực thể – quan hệ của `workplace_db`: bản sao tài khoản và các bảng nghiệp vụ văn phòng.*

Trong `workplace_db`, đơn nghỉ, yêu cầu IT, nhật ký quyết định và thông báo đều trỏ tới `user_directory` bằng khóa ngoại. `approvals` ghi mọi quyết định của cả hai loại yêu cầu: `request_type` cho biết `request_id` là đơn nghỉ (`LEAVE`) hay yêu cầu IT (`IT`).

### 2.11.3. Từ điển dữ liệu

| Bảng | Cột chính | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `password_reset_requests` | `id`, `user_id`, `note`, `status`, `requested_at`, `handled_by`, `handled_at`, `resolution_note` | PK; FK → `users` CASCADE; `CHECK` trạng thái | Yêu cầu "Quên mật khẩu"; `status` thuộc {PENDING, DONE, REJECTED}; Đặt lại mật khẩu chuyển sang DONE |
| `users` | `id`, `email`, `full_name`, `password`, `role`, `active`, `manager_id`, `position`, `department`, `phone`, `must_change_password`, `password_changed_at` | PK; `email` UNIQUE, thuộc tên miền công ty | `password` là băm BCrypt; `role` thuộc {EMPLOYEE, MANAGER, IT_SUPPORT, ADMIN}; `active = false` là bị khóa; token cấp trước `password_changed_at` bị từ chối |
| `documents` | `id`, `document_code`, `title`, `category`, `allowed_roles`, `authority`, `domain`, `sensitivity`, `owner_email`, `lifecycle_status`, `next_review_date` | PK; `document_code` UNIQUE; `CHECK` trên ba nhãn và vòng đời | `id` cũng là `document_id` ở Qdrant và Neo4j; `lifecycle_status` thuộc {ACTIVE, RETIRED} |
| `document_versions` | `id`, `document_id`, `version_number`, `status`, `is_current`, `review_status`, `reviewed_by`, `reviewed_at`, `review_note`, `page_count`, `chunk_count`, `file_hash`, `storage_path`, `error_message`, `created_by`, `created_by_id` | PK; FK → `documents` | `status` thuộc {PROCESSING, INGESTED, FAILED}; `review_status` thuộc {PENDING_REVIEW, APPROVED, REJECTED}; `file_hash` là SHA-256; `created_by_id` là tài khoản tải lên, dùng nhận diện tự duyệt và gửi kết quả duyệt |

*Bảng 2.27. Từ điển dữ liệu: người dùng, tài liệu và phiên bản.*

| Bảng | Cột chính | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `document_chunks` | `id`, `document_id`, `version_id`, `chunk_id`, `chunk_index`, `vector_id`, `page_start`, `page_end`, `heading_level`, `section_path`, `content`, `highlight_json` | PK; `chunk_id` UNIQUE; FK → phiên bản, tài liệu | `section_path` ví dụ "Chương IV > Điều 16"; `highlight_json` là tọa độ tô sáng trên PDF |
| `ingestion_tasks` | `id`, `document_id`, `version_id`, `kind`, `status`, `step`, `chunk_count`, `message`, `updated_at` | PK; FK → phiên bản, tài liệu | `kind` thuộc {PROCESS, REINDEX, PUBLISH}; tiến trình theo Bảng 2.23 |
| `outbox_events`, `processed_events` | `id`, `event_type`, `envelope`, `published_at`, `attempts` / `event_id`, `processed_at` | PK | Sự kiện chờ gửi và sự kiện đã xử lý của mỗi dịch vụ |

*Bảng 2.28. Từ điển dữ liệu: đoạn tài liệu, nhiệm vụ nạp và bảng nhắn tin.*

| Bảng | Cột chính | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `ai_audit_logs` | `id`, `user_email`, `user_role`, `action`, `query_text`, `document_id`, `status`, `model_used`, `result_count`, `latency_ms`, `guardrail_flags`, `created_at` | PK | `action` thuộc {CHAT, SEARCH}; `status` thuộc {OK, ERROR, RATE_LIMITED}; câu hỏi đã che dữ liệu cá nhân; `model_used = cache:<mô hình>` khi trả từ bộ đệm |
| `chat_sessions` | `id`, `user_email`, `title`, `scope`, `created_at`, `updated_at` | PK | Một cuộc hội thoại; `scope` luôn là `chung` (giữ để mở rộng) |
| `chat_messages` | `id`, `session_id`, `question`, `answer`, `status`, `model_used`, `verified`, `latency_ms`, `guardrail_flags`, `feedback`, `feedback_note` | PK; FK → `chat_sessions` CASCADE | `status` thuộc {ANSWERED, REFUSED}; `feedback` thuộc {−1, 1} |
| `chat_citations` | `id`, `message_id`, `citation_index`, `chunk_id`, `document_id`, `document_version_id`, `title`, `pages`, `section_path`, `snippet`, `source_type`, `source_uri`, `authority` | PK; FK → `chat_messages` CASCADE | Đoạn được trích như lúc trả lời, mở lại được dù tài liệu đã có phiên bản mới |
| `qa_suggestions` | `id`, `message_id`, `question`, `answer`, `chunk_ids`, `document_titles`, `status`, `reviewed_by`, `reviewed_at`, `review_note` | PK; `message_id` UNIQUE, FK CASCADE | Câu trả lời được đánh giá tốt, chờ duyệt thành câu kiểm thử |

*Bảng 2.29. Từ điển dữ liệu: nhật ký AI, hội thoại và đề xuất.*

| Bảng | Cột chính | Ràng buộc | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| `user_directory` | như `users`, không có `password` | PK | Bản sao chỉ đọc để biết ai quản lý ai và hiện tên trên đơn |
| `leave_requests` | `id`, `user_id`, `start_date`, `end_date`, `total_days`, `unpaid_days`, `reason`, `status`, `approver_id`, `decision_comment`, `decided_at`, `version` | PK; FK → `user_directory`; `CHECK` `end_date ≥ start_date`, `total_days > 0`, `0 ≤ unpaid_days ≤ total_days` | `status` thuộc {PENDING, APPROVED, REJECTED, CANCELLED}; `total_days` chỉ đếm ngày làm việc; `version` chống hai người quyết định cùng lúc |
| `it_tickets` | `id`, `ticket_code`, `requester_id`, `assignee_id`, `title`, `description`, `category`, `priority`, `ai_category`, `ai_priority`, `ai_confidence`, `status`, `resolution_note`, `attachment_*`, các mốc thời gian, `version` | PK; `ticket_code` UNIQUE; FK → `user_directory`; `CHECK` mức ưu tiên, trạng thái | `ticket_code` = `IT-<năm>-<số>` từ sequence `it_ticket_number_seq`; `ai_*` giữ đề xuất của AI để so với lựa chọn cuối |
| `approvals` | `id`, `request_type`, `request_id`, `actor_id`, `decision`, `comment`, `created_at` | PK; FK `actor_id` | Nhật ký quyết định của đơn nghỉ và yêu cầu IT |
| `notifications` | `id`, `user_id`, `title`, `body`, `href`, `is_read`, `created_at` | PK; FK `user_id` CASCADE | Thông báo đã gửi; `href` là trang mở khi bấm |

*Bảng 2.30. Từ điển dữ liệu: nghiệp vụ văn phòng (`workplace_db`).*

### 2.11.4. Cấu trúc dữ liệu trong Qdrant, Redis và Neo4j

| Trường payload | Nguồn | Dùng để |
| :--- | :--- | :--- |
| `chunk_id`, `content` | `document_chunks` | Trả về đoạn, nối lại PostgreSQL |
| `document_id`, `document_code`, `title`, `document_type` | `documents` | Lọc theo tài liệu, hiển thị nguồn |
| `version_id`, `version_number` | `document_versions` | Xóa vector của một phiên bản |
| `allowed_roles`, `authority`, `domain`, `sensitivity` | `documents` | Lọc quyền, ưu tiên nội bộ, chọn nhà cung cấp LLM |
| `file_format`, `page_start`, `page_end`, `chunk_index`, `section_path` | `document_versions`, `document_chunks` | Trích dẫn theo trang (PDF) hoặc theo mục (định dạng khác) |

*Bảng 2.31. Payload của một điểm trong Qdrant.*

![Cấu trúc Qdrant và Redis](assets/vp/CSDL_qdrant_redis.png)

*Hình 2.44. Cấu trúc dữ liệu NoSQL: collection Qdrant và ba loại khóa Redis.*

Redis giữ ba loại khóa. `ai:rate:{email}:{phút}` đếm số yêu cầu của một người trong một phút và tự hết hạn sau hai phút. `ai:answers:{sha256}` lưu câu trả lời trong 24 giờ; giá trị băm được tính từ phiên bản chỉ mục, vai trò, câu hỏi đã chuẩn hóa và phạm vi tài liệu. `ai:answers:version` là số phiên bản chỉ mục, tăng lên mỗi khi có sự kiện `document.index-changed`.

![Lược đồ Neo4j](assets/vp/CSDL_neo4j.png)

*Hình 2.45. Lược đồ đồ thị Neo4j: các loại nút và quan hệ chính.*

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
| Xác thực | `POST /api/auth/login`; `POST /api/auth/forgot-password` | identity | Công khai (quên mật khẩu: luôn `202`, 3 lần/giờ) | CN1.1, CN1.3 |
| Tài khoản của tôi | `GET`, `PATCH /api/me`; `PATCH /api/me/password` | identity | Đăng nhập (cả khi còn mật khẩu tạm) | CN1.2 |
| Người dùng | `GET`, `POST /api/users`; `PATCH /api/users/{id}`, `/{id}/role`, `/{id}/manager`, `/{id}/status`, `/{id}/email`; `POST /{id}/reset-password`; `GET /api/users/password-reset-requests`, `POST .../{id}/reject` | identity | ADMIN | CN1.4–1.8 |
| Tài liệu | `GET /api/documents`, `/{id}`, `/{id}/versions`, `/{id}/chunks`, `/{id}/file`, `.../highlighted` | document | Đăng nhập, lọc `allowed_roles` | CN2.1–2.4, CN4.3 |
| | `POST /api/documents/upload`, `/{id}/versions` | document | MANAGER (phiên bản mới: tài liệu mình phụ trách), ADMIN | CN2.5–2.6 |
| | `POST /versions/{id}/retry`, `/reindex`; `PATCH /versions/{id}/current`; `DELETE /api/documents` | document | ADMIN | CN2.7–2.8, CN3.5–3.6 |
| Quản trị tài liệu | `GET /api/documents/reviews/pending`; `POST /versions/{id}/approve`, `/reject` | document | ADMIN | CN2.10 |
| | `PATCH /api/documents/{id}/labels`; `POST /{id}/retire`, `/restore` | document | ADMIN | CN2.9, CN2.11 |
| Tiến trình nạp | `GET /api/ai/status/{taskId}` | document | Đăng nhập | CN3.4 |
| AI | `POST /api/ai/chat`, `/api/ai/search`; `GET /api/ai/scopes`, `/api/ai/health` | assistant | Đăng nhập, 30 lần/phút | CN4.1–4.2, CN4.5, CN5.2 |
| | `GET /api/ai/audit`, `/api/ai/monitoring` | assistant | ADMIN | CN5.1, CN5.5 |
| Lịch sử | `GET`, `DELETE /api/chat/sessions[/{id}]`; `POST /api/chat/messages/{id}/feedback` | assistant | Chủ hội thoại | CN4.6 |
| Đề xuất | `GET /api/knowledge/suggestions`; `POST /{id}/accept`, `/reject`; `GET /export` | assistant | MANAGER, ADMIN | CN5.6 |
| Nghỉ phép | `GET`, `POST /api/leave-requests`; `GET /balance`, `/{id}/history`; `PATCH /{id}/cancel` | workplace | Đăng nhập (đơn của mình) | CN6.1–6.2 |
| | `PATCH /api/leave-requests/{id}/approve`, `/reject` | workplace | MANAGER (quản lý trực tiếp), ADMIN | CN6.3 |
| Yêu cầu IT | `GET`, `POST /api/it-requests`; `POST /classify-preview`, `/{id}/attachment`; `PATCH /{id}/close`, `/reopen`; `GET /{id}/history` | workplace | Đăng nhập (yêu cầu của mình) | CN6.4, CN6.7 |
| | `PATCH /api/it-requests/{id}/assign`, `/resolve`, `/classify`; `GET /{id}/suggestions` | workplace | IT_SUPPORT, ADMIN | CN6.5–6.7 |
| Thông báo, thống kê | `GET /api/notifications`, `PATCH /{id}/read`, `/read-all`, WebSocket `/ws/notifications`; `GET /api/reports/summary` | workplace | Đăng nhập; MANAGER, ADMIN | CN6.8–6.9 |

*Bảng 2.32. API công khai qua api-gateway.*

| Phương thức và đường dẫn | Bên gọi | Chức năng |
| :--- | :--- | :--- |
| `GET /internal/auth/check` | api-gateway | Kiểm tra tài khoản cho mỗi yêu cầu có token |
| `GET /internal/users`, `/internal/users/by-email` | workplace-service | Đồng bộ danh bạ lần đầu hoặc khi thiếu |
| `POST /api/v1/extract` | document-service | Đọc tệp (PDF có OCR; DOCX, XLSX, MD, HTML, TXT), chia đoạn, tọa độ tô sáng |
| `POST /api/v1/ingest`; `DELETE /api/v1/ingest/documents/{id}` | document-service | Nhúng, ghi Qdrant và Neo4j; xóa vector và nút đồ thị |
| `POST /api/v1/chat/ask`, `/api/v1/search`; `GET /api/v1/chat/scopes` | assistant-service | Hỏi đáp qua tác tử; tìm kiếm; số tài liệu được đọc |
| `POST /api/v1/tickets/classify`, `/api/v1/tickets/suggest` | workplace-service | Đề xuất nhóm, mức ưu tiên của yêu cầu IT; các bước xử lý từ kho tri thức |
| `/api/v1/knowledge-graph/*`, `/api/v1/eval/*` | Quản trị | Lược đồ, nạp KB1/KB2, gộp, thống kê; đánh giá |
| `GET /health`, `/health/dependencies`, `/api/v1/metrics/latency` | Docker, vận hành | Sức khỏe, phụ thuộc, độ trễ từng bước |

*Bảng 2.33. API nội bộ: mọi đường dẫn đòi hỏi `X-Internal-Token`, trừ `/health`.*

Quy ước chung: JSON UTF-8, tải tệp bằng `multipart/form-data`; xác thực bằng `Authorization: Bearer <JWT>` (trừ `/api/auth/**`); lỗi có dạng `{"message": "..."}` với mã `400` đầu vào sai, `401` chưa xác thực, `403` không đủ quyền, `404` không tìm thấy (kể cả tài liệu hay hội thoại không được phép xem), `409` xung đột trạng thái, `413` tệp quá lớn, `429` quá tần suất, `502` dịch vụ AI lỗi, `503` dịch vụ xác thực không phản hồi; tác vụ dài trả `202` kèm `taskId`.

## 2.13. Thiết kế giao diện

Giao diện là ứng dụng trang đơn viết bằng React, gồm thanh điều hướng bên trái theo vai trò, thanh tiêu đề, vùng nội dung và thanh trạng thái dịch vụ AI.

![Bố cục chung](assets/ui/06_tong_quan.png)

*Hình 2.46. Bố cục chung của giao diện, minh họa bằng trang Tổng quan.*

| Màn hình | Đường dẫn | Vai trò | Chức năng |
| :--- | :--- | :--- | :--- |
| Đăng nhập (có Quên mật khẩu); Tổng quan | `/login`; `/dashboard` | Công khai; mọi vai trò (trang mở sau đăng nhập) | CN1.1, CN1.3; việc cần làm theo vai trò |
| Đổi mật khẩu lần đầu; Hồ sơ cá nhân | `/change-password`; `/profile` | Đăng nhập | CN1.2 |
| Trợ lý AI | `/chat` | Đăng nhập | CN4.1, CN4.3–4.7 |
| Tìm kiếm tri thức | `/search` | Đăng nhập | CN4.2 |
| Kho tài liệu; chi tiết | `/documents`, `/documents/:id` | Đăng nhập | CN2.1–2.11, CN3.5–3.6 |
| Tải tài liệu | `/documents/upload` | MANAGER, ADMIN | CN2.5, CN3.4 |
| Duyệt tài liệu | `/documents/reviews` | ADMIN | CN2.10 |
| Giám sát AI; Đề xuất từ người dùng | `/ai/monitoring`; `/ai/suggestions` | ADMIN; MANAGER, ADMIN | CN5.5; CN5.6 |
| Người dùng | `/users` | ADMIN | CN1.4–1.8 |
| Nghỉ phép; Phê duyệt nghỉ phép | `/leave`; `/approvals` | EMPLOYEE, MANAGER, IT_SUPPORT; MANAGER, ADMIN | CN6.1–6.2; CN6.3 |
| Yêu cầu IT; Hàng đợi IT | `/tickets`; `/tickets/queue` | Đăng nhập; IT_SUPPORT | CN6.4, CN6.7; CN6.5–6.7 |
| Thống kê | `/reports` | MANAGER, ADMIN | CN6.9 |

*Bảng 2.34. Các màn hình chính và chức năng.*

Quyền theo vai trò của giao diện được khai báo một lần (`ROLE_RULES` trong `permissions.ts`) và dùng chung cho bộ định tuyến, thanh điều hướng và các nút trên trang, nên ba nơi không thể lệch nhau. Frontend ẩn mục menu không thuộc vai trò của người dùng; mở thẳng đường dẫn không được phép thì hiện trang "Không có quyền truy cập"; dịch vụ phía sau vẫn kiểm tra vai trò ở mỗi yêu cầu.

## 2.14. KẾT LUẬN

Chương đã thiết kế EAKWP theo microservice: api-gateway, bốn dịch vụ Java và ai-service, mỗi dịch vụ một cơ sở dữ liệu, trao đổi qua REST và RabbitMQ. Sáu module, 47 chức năng được mô tả bằng use case, kịch bản, biểu đồ tuần tự, hoạt động, trạng thái và biểu đồ lớp. PostgreSQL giữ dữ liệu gốc; Qdrant, Neo4j, Redis giữ dữ liệu dẫn xuất.

<!-- PAGEBREAK -->
