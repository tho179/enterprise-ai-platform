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

EAKWP (Enterprise AI Knowledge Workspace Platform) là trợ lý tri thức nội bộ của doanh nghiệp. Nhân viên đặt câu hỏi bằng tiếng Việt; hệ thống trả lời dựa trên tài liệu của công ty và chỉ ra đúng đoạn, đúng trang làm căn cứ. Chương này phân tích yêu cầu và thiết kế hệ thống theo UML [1], xoay quanh sáu vấn đề ở Bảng 2.1.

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

Thứ hai, mỗi dịch vụ có cơ sở dữ liệu riêng (database per service) [2]. Bốn dịch vụ Java dùng bốn cơ sở dữ liệu `identity_db`, `document_db`, `assistant_db`, `workplace_db` trên cùng một máy chủ PostgreSQL; không dịch vụ nào đọc bảng của dịch vụ khác. Qdrant và Neo4j thuộc ai-service. Cần dữ liệu của dịch vụ khác thì gọi API hoặc giữ bản sao cập nhật bằng sự kiện.

Thứ ba, người dùng chỉ đi qua một cổng (API gateway) [2]. api-gateway chuyển yêu cầu tới đúng dịch vụ, kiểm tra tài khoản một lần ở cửa vào và gắn mã yêu cầu để truy vết.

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

Sự kiện được gửi theo mẫu transactional outbox [2]: sự kiện được ghi thành một dòng của bảng `outbox_events` trong cùng giao dịch với thay đổi nghiệp vụ; `OutboxRelay` mỗi giây đọc tối đa 100 dòng chưa gửi theo thứ tự tạo và chuyển lên RabbitMQ. Mỗi bên nhận ghi mã sự kiện vào bảng `processed_events` trong cùng giao dịch xử lý và bỏ qua sự kiện đã có (idempotent consumer [3]). Bộ xử lý lỗi được thử lại 5 lần với khoảng chờ tăng gấp đôi từ 1 giây; vẫn lỗi thì thông điệp chuyển sang hàng `.dlq` của hàng đợi đó để xem lại.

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
| Qdrant | NoSQL – vector | Điểm gồm vector 384 chiều và payload JSON | Vector của từng đoạn kèm quyền và nhãn | Tìm k láng giềng gần theo cosine trên chỉ mục HNSW [4], lọc payload ngay trong truy vấn |
| Neo4j 5 | NoSQL – đồ thị | Nút, cạnh có nhãn và thuộc tính | Tài liệu, đoạn, thực thể, khẳng định, bản thể, luật (Chương 4) | Truy vấn nhiều bước nhảy và suy diễn bằng Cypher [5] |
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

Hệ thống không dùng giao dịch phân tán. Trong mỗi cơ sở dữ liệu, giao dịch cục bộ đảm bảo nhất quán; giữa các dịch vụ và các kho, dữ liệu nhất quán sau một khoảng trễ ngắn (eventual consistency [3]) theo năm quy tắc:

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

# CHƯƠNG 3. HỌC SÂU CHO BIỂU DIỄN NGỮ NGHĨA VĂN BẢN TIẾNG VIỆT TRONG EAKWP

## 3.1. Vấn đề đặt ra và phạm vi giải quyết

EAKWP chỉ trả lời đúng khi tìm đúng đoạn chứa câu trả lời. Việc tìm này do hai mô hình học sâu đảm nhận: mô hình nhúng (bi-encoder, gọi là mô hình A) chọn ứng viên, mô hình chấm lại (cross-encoder, gọi là mô hình B) sắp xếp lại các ứng viên đó. Chương giải quyết bốn vấn đề ở Bảng 3.1.

| Mã | Vấn đề | Cách giải quyết |
| :--- | :--- | :--- |
| V1 | Chọn mô hình nhúng nào cho tiếng Việt khi chỉ có CPU | So sánh bốn mô hình trên cùng 321 đoạn và 18 câu hỏi có nhãn (mục 3.5) |
| V2 | Một bi-encoder chưa đủ chính xác: đoạn nhiễu có cosine cao hơn đoạn đúng | Ghép thêm cross-encoder thành mô hình AB, đo trên cả bốn mô hình A (mục 3.5.2) |
| V3 | Văn bản quét mất dấu: nên bỏ dấu hay giữ dấu khi nhúng | Đo hai cách tiền xử lý (mục 3.5.3) |
| V4 | Tự huấn luyện hay dùng mô hình có sẵn | Không có đủ cặp câu hỏi – đoạn để tinh chỉnh; dùng trọng số có sẵn, chọn bằng thực nghiệm (mục 3.7) |

*Bảng 3.1. Bốn vấn đề của chương.*

## 3.2. Cơ sở lý thuyết

### 3.2.1. Từ vector thưa đến biểu diễn học được

Mô hình không gian vector cổ điển như TF-IDF hay BM25 biểu diễn văn bản bằng vector thưa, mỗi chiều là một từ [6]. Với cách biểu diễn này, "nghỉ phép" và "số ngày nghỉ hằng năm" gần như trực giao dù cùng nghĩa. Học sâu ánh xạ văn bản vào vector đặc $f_\theta(x) \in \mathbb{R}^m$ sao cho các câu cùng nghĩa nằm gần nhau. Một tầng mạng có dạng $h^{(l)} = \sigma(W^{(l)} h^{(l-1)} + b^{(l)})$; tham số $\theta$ được học bằng cách cực tiểu hàm mất mát qua lan truyền ngược với bộ tối ưu Adam.

### 3.2.2. Transformer encoder

Transformer [7] thay mạng hồi quy bằng cơ chế tự chú ý (self-attention): mỗi token nhìn trực tiếp mọi token khác và các phép tính chạy song song. Với ma trận $X \in \mathbb{R}^{n \times d}$ gồm vector của $n$ token, ba ma trận truy vấn, khóa và giá trị được tính theo Công thức 3.1, trong đó $W_Q, W_K, W_V$ là tham số học được.

> Công thức 3.1. $Q = XW_Q, \quad K = XW_K, \quad V = XW_V$

Phép chú ý tính trọng số giữa mọi cặp token rồi lấy tổng có trọng số của các vector giá trị; $d_k$ là số chiều của vector khóa:

> Công thức 3.2. $\text{Attention}(Q, K, V) = \text{softmax}\left(\dfrac{QK^{T}}{\sqrt{d_k}}\right)V$

Multi-head attention chạy $h$ phép chú ý song song rồi nối kết quả lại. Mỗi khối encoder gồm một tầng multi-head attention và một mạng truyền thẳng (FFN), mỗi tầng có kết nối tắt và chuẩn hóa LayerNorm (LN):

> Công thức 3.3. $h' = \text{LN}\big(h + \text{MultiHead}(h)\big)$

> Công thức 3.4. $h'' = \text{LN}\big(h' + \text{FFN}(h')\big)$

Độ phức tạp của phép chú ý là $O(n^2 d)$ theo số token $n$; vì vậy tài liệu được chia thành đoạn khoảng 1.200 ký tự (xấp xỉ 300 token), nằm trong giới hạn 512 token của các mô hình dùng ở đây. EAKWP dùng kiến trúc chỉ có encoder, theo cách tiền huấn luyện của BERT [8], cho việc nhúng và chấm lại; còn kiến trúc chỉ có decoder (LLM gọi qua API) dùng để viết câu trả lời.

### 3.2.3. Bi-encoder và học tương phản

Bi-encoder [9] mã hóa độc lập câu hỏi và đoạn bằng cùng một encoder, $e_q = f_\theta(q)$, $e_d = f_\theta(d)$, rồi so sánh bằng cosine trên vector đã chuẩn hóa L2. Vector của mọi đoạn được tính trước và lưu trong Qdrant.

![Kiến trúc bi-encoder](assets/vp/H3_1_bi_encoder.png)

*Hình 3.1. Bi-encoder dùng chung encoder cho câu hỏi và đoạn văn, so sánh bằng cosine.*

Mô hình được huấn luyện bằng hàm mất mát tương phản InfoNCE (Công thức 3.5): trong một lô gồm $N$ cặp câu hỏi – đoạn đúng $(q_i, d_i^+)$, với câu hỏi $q_i$ thì đoạn $d_i^+$ là lớp mục tiêu, còn đoạn đúng của $N-1$ câu hỏi khác trong lô là mẫu âm; $\tau$ là hệ số nhiệt độ. Họ mô hình E5 dùng đúng hàm mất mát này, tiền huấn luyện trên các cặp văn bản thu thập từ web rồi tinh chỉnh trên dữ liệu có nhãn [10].

> Công thức 3.5. $\mathcal{L} = -\dfrac{1}{N}\sum_{i=1}^{N}\log\dfrac{\exp\big(\cos(e_{q_i}, e_{d_i^+})/\tau\big)}{\sum_{j=1}^{N}\exp\big(\cos(e_{q_i}, e_{d_j^+})/\tau\big)}$

### 3.2.4. Cross-encoder

Cross-encoder nhận đồng thời câu hỏi và đoạn dưới dạng `[CLS] q [SEP] d` và cho ra một điểm liên quan $s(q,d) = W \cdot f_\theta([q; d]) + b$ [11]. Vì thấy được tương tác giữa từng từ của hai bên nên mô hình này chính xác hơn bi-encoder, nhưng phải chạy cho từng cặp và không tính trước được. Do đó truy xuất thường được tổ chức thành hai tầng: bi-encoder lấy nhiều ứng viên một cách nhanh chóng, cross-encoder chấm lại vài chục ứng viên đầu, chậm hơn nhưng chính xác hơn.

## 3.3. Kiến trúc mô hình và các tầng xử lý trong EAKWP

Hai mô hình được chọn ở mục 3.5 có cấu trúc tầng như Bảng 3.2. Mô hình nhúng là bản đa ngữ của E5 [10], dùng bộ tách từ SentencePiece và từ vựng của XLM-R; mô hình chấm lại là MiniLM tinh chỉnh trên mMARCO, bản đa ngữ của tập MS MARCO.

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

Trước khi nhúng, câu hỏi được gắn tiền tố `query:`, đoạn văn gắn tiền tố `passage:`, và văn bản giữ nguyên dấu tiếng Việt (mục 3.5.3). Bước chấm lại xét tối đa 10 đoạn đầu, mỗi đoạn cắt còn 800 ký tự. Điểm của cross-encoder còn được dùng làm cổng bằng chứng: đoạn có điểm dưới −1,5 không được dùng để trả lời (mục 4.4).

## 3.4. Thiết kế thực nghiệm

| Thành phần | Mô tả |
| :--- | :--- |
| Dữ liệu | 321 đoạn của 7 tài liệu thật đã tải lên (Điều lệ, Quy chế hoạt động HĐQT, Thỏa ước lao động tập thể, Chính sách an ninh thông tin, ...), qua cùng pipeline chia đoạn của Chương 4; có trang quét bằng OCR |
| Câu hỏi | 18 câu, mỗi câu được gán tay một hoặc nhiều đoạn chứa đáp án |
| Mô hình A | MiniLM-L12 đa ngữ (384 chiều), BKAI Vietnamese bi-encoder dựa trên PhoBERT (768), Multilingual-E5-Small (384), Multilingual-E5-Base (768) |
| Mô hình B | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, chấm lại 20 đoạn đầu của A |
| Chỉ số | MRR, Recall@1, @3, @10, thời gian mỗi câu |
| Môi trường | Docker, CPU, cùng thư viện; chỉ đổi mô hình |

*Bảng 3.3. Thiết kế thực nghiệm chọn mô hình.*

Hai chỉ số Recall@k và MRR được tính theo Công thức 3.6 và 3.7 [6], trong đó $Q$ là tập câu hỏi, $\text{rank}_i$ là hạng của đoạn đúng đầu tiên với câu hỏi thứ $i$, và $1/\text{rank}_i = 0$ khi không tìm thấy đoạn đúng.

> Công thức 3.6. $\text{Recall@}k = \dfrac{1}{|Q|}\sum_{i=1}^{|Q|} \mathbb{1}\left[\text{rank}_i \le k\right]$

> Công thức 3.7. $\text{MRR} = \dfrac{1}{|Q|}\sum_{i=1}^{|Q|} \dfrac{1}{\text{rank}_i}$

MRR là chỉ số chính: đáp án ở hạng 1 được 1 điểm, ở hạng 2 được 0,5. Mọi mô hình được đo bằng cùng một hàm cosine và cùng cách xác định hạng.

## 3.5. Kết quả và phân tích

### 3.5.1. So sánh bốn mô hình nhúng (mô hình A)

| Mô hình A | Chiều | Tham số | MRR | Recall@1 | Recall@3 | Recall@10 | ms/câu | Nhúng 321 đoạn (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MiniLM-L12 (đa ngữ) | 384 | 118 M | 0,556 | 0,389 | 0,722 | 0,778 | 67 | 15,9 |
| BKAI Vietnamese bi-encoder | 768 | 135 M | 0,631 | 0,500 | 0,778 | 0,833 | 138 | 86,8 |
| Multilingual-E5-Small | 384 | 118 M | 0,806 | 0,722 | 0,889 | 1,000 | 59 | 38,0 |
| Multilingual-E5-Base | 768 | 278 M | 0,787 | 0,722 | 0,833 | 0,944 | 152 | 118,9 |

*Bảng 3.4. Bốn mô hình nhúng trên 321 đoạn, 18 câu hỏi.*

E5-Small dẫn đầu mọi chỉ số chất lượng và nhanh nhất khi truy vấn. Với Recall@10 = 1, đáp án luôn nằm trong 10 ứng viên được đưa sang bước chấm lại. Mô hình chuyên tiếng Việt BKAI thua E5 ở cả MRR lẫn tốc độ; E5-Base gấp đôi tham số và số chiều nhưng không tốt hơn E5-Small. Vector 384 chiều chiếm một nửa dung lượng Qdrant so với 768 chiều.

### 3.5.2. Cải tiến A thành AB bằng cross-encoder

| Mô hình A | MRR (A → AB) | Recall@1 (A → AB) | Recall@3 (A → AB) | ms/câu (A → AB) |
| :--- | :---: | :---: | :---: | :---: |
| MiniLM-L12 | 0,556 → 0,713 | 0,389 → 0,611 | 0,722 → 0,778 | 67 → 1.995 |
| BKAI | 0,631 → 0,732 | 0,500 → 0,611 | 0,778 → 0,778 | 138 → 2.163 |
| E5-Small | 0,806 → 0,829 | 0,722 → 0,722 | 0,889 → 0,944 | 59 → 1.926 |
| E5-Base | 0,787 → 0,770 | 0,722 → 0,667 | 0,833 → 0,778 | 152 → 2.156 |

*Bảng 3.5. Mô hình A so với mô hình AB (thêm cross-encoder chấm lại 20 đoạn).*

Mô hình B cải thiện mạnh các mô hình A yếu (MiniLM tăng 0,157 MRR, BKAI tăng 0,100). Với E5-Small, B thêm ít hơn nhưng vẫn đưa Recall@3 lên 0,944; tổ hợp AB với E5-Small là cấu hình tốt nhất và là cấu hình hệ thống dùng. Chấm lại 20 đoạn trên CPU tốn khoảng 2 giây mỗi câu; hệ thống chỉ chấm 10 đoạn, cắt 800 ký tự và nhớ điểm đã chấm. Với 18 câu, chênh lệch dưới ~0,03 MRR (một câu đổi hạng) chưa đủ để kết luận.

### 3.5.3. Bỏ dấu hay giữ dấu khi nhúng

| Tiền xử lý (E5-Small, 321 đoạn, 18 câu) | MRR | Recall@1 | Recall@3 | Recall@10 |
| :--- | ---: | ---: | ---: | ---: |
| Bỏ dấu trước khi nhúng | 0,169 | 0,056 | 0,222 | 0,389 |
| Giữ dấu | 0,806 | 0,722 | 0,889 | 1,000 |

*Bảng 3.6. Ảnh hưởng của việc bỏ dấu tiếng Việt.*

Bỏ dấu làm MRR giảm từ 0,806 xuống 0,169: "Hội đồng" và "hội đông", "cổ phần" và "có phần" trở thành cùng một chuỗi, trong khi E5 được huấn luyện trên văn bản có dấu. Hệ thống giữ dấu khi nhúng; lỗi dấu do OCR được sửa ở bước đọc tài liệu (mục 5.4.2).

## 3.6. Tích hợp vào hệ thống

Vector 384 chiều được lưu trong Qdrant và đo bằng cosine trên chỉ mục HNSW [4]; payload mang quyền đọc và nhãn để lọc ngay trong truy vấn (Bảng 2.31). Cùng vector đó được ghi vào thuộc tính `Chunk.embedding` của Neo4j.

## 3.7. Hạn chế và hướng phát triển

- Bộ 18 câu còn nhỏ; bộ đánh giá toàn hệ thống ở Chương 6 có 100 câu.
- Mô hình dùng nguyên trọng số có sẵn, chưa tinh chỉnh. Hướng tinh chỉnh: lấy các câu trả lời được người dùng đánh giá tốt và được người duyệt chấp nhận (mục 5.4.4) làm cặp dương, đoạn bị chấm nhầm làm mẫu âm khó, huấn luyện bằng InfoNCE với tốc độ học 2e-5 trong 3–5 epoch.
- E5-Small chưa nối được một số cặp đồng nghĩa chuyên ngành, ví dụ "mật khẩu" và "bí mật chứng thực"; hướng xử lý là mô hình nhúng lớn hơn hoặc mở rộng truy vấn bằng tên gọi khác trong bản thể (Chương 4).

## 3.8. KẾT LUẬN

Với V1, thực nghiệm trên 321 đoạn thật và 18 câu hỏi có nhãn cho thấy Multilingual-E5-Small là mô hình nhúng tốt nhất (MRR 0,806, Recall@10 = 1, 59 ms mỗi câu, 384 chiều). Với V2, ghép thêm cross-encoder nâng MRR của E5-Small từ 0,806 lên 0,829 và Recall@3 từ 0,889 lên 0,944. Với V3, giữ dấu khi nhúng là bắt buộc: bỏ dấu làm MRR giảm còn 0,169. Với V4, mô hình có sẵn được chọn bằng thực nghiệm; tinh chỉnh trên dữ liệu doanh nghiệp là hướng phát triển.

<!-- PAGEBREAK -->

# CHƯƠNG 4. CƠ SỞ TRI THỨC ĐỒ THỊ VÀ GRAPHRAG CỦA EAKWP

## 4.1. Vấn đề đặt ra và phạm vi giải quyết

Để hỏi đáp có căn cứ, tri thức trong 35 tệp PDF nội bộ, 10 trang web công khai và các tài liệu người dùng tải lên phải được tổ chức thành một cơ sở tri thức (knowledge base, KB) có cấu trúc, truy vết được nguồn, cập nhật được và nối được vào luồng sinh câu trả lời có tăng cường truy xuất (RAG) [12]. Chương trả lời bảy câu hỏi ở Bảng 4.1.

| Mã | Câu hỏi | Mục |
| :--- | :--- | :--- |
| T1 | Biến PDF quét, văn bản pháp quy Chương/Điều/Khoản thành đoạn có ngữ cảnh và trích dẫn được thế nào? | 4.3 |
| T2 | KB biểu diễn dưới dạng nào, tri thức miền và luật viết ở đâu, KB lưu ở đâu? | 4.5, 4.6 |
| T3 | KB khai thác từ đâu, gộp nhiều nguồn gặp vấn đề gì: trùng lặp, phiên bản, song ngữ, nhiễu OCR, tên gọi khác nhau, mâu thuẫn? | 4.5, 4.7 |
| T4 | Phép trích xuất nào đáng tin hơn; hai tên gần giống có phải một thực thể? | 4.7 |
| T5 | KB nối với RAG thế nào? | 4.4, 4.8 |
| T6 | Tài liệu thêm, sửa, xóa thì KB cập nhật ra sao? | 4.9 |
| T7 | Đánh giá KB bằng chỉ số gì? | 4.10 |

*Bảng 4.1. Bảy câu hỏi của chương.*

Thực thể và quan hệ được trích xuất theo luật với độ tin cậy đo được; suy diễn là các truy vấn Cypher đọc luật được lưu trong KB.

## 4.2. Đồ thị tri thức và GraphRAG

### 4.2.1. Từ dữ liệu đến tri thức

Một tệp PDF là dữ liệu; chuỗi ký tự, số trang và tọa độ dòng bóc tách từ tệp là thông tin; thông tin thành tri thức khi được tổ chức theo cấu trúc (Chương, Điều, trang), gắn ngữ nghĩa (đây là quyền hạn của ai) và truy vết được (nguồn nào, phiên bản nào) [13]. Ví dụ: "Chủ tịch HĐQT có quyền triệu tập họp HĐQT — Điều 39, Chương VII, trang 12, Điều lệ 2026, đang hiệu lực".

![Các lớp biểu diễn tri thức của EAKWP](assets/vp/H4_1_nam_lop_tri_thuc.png)

*Hình 4.1. Năm lớp biểu diễn tri thức, từ bản gốc đến tri thức thủ tục.*

| Lớp | Nội dung | Kho lưu |
| :--- | :--- | :--- |
| L0 Bản gốc | Tệp, hash, phiên bản | Kho tệp, PostgreSQL |
| L1 Cấu trúc | Chương, Điều, Khoản, trang | `section_path`, `page_start`, `page_end` |
| L2 Ngữ nghĩa | Đoạn và vector 384 chiều | Qdrant, `Chunk.embedding` trong Neo4j |
| L3 Quan hệ | Thực thể, quan hệ, dữ kiện, bản thể, luật | Neo4j (KB1, KB2, KB) |
| L4 Thủ tục | Chọn bằng chứng, trích dẫn, từ chối | Chính sách trả lời và tác tử (Chương 5) |

*Bảng 4.2. Năm lớp tri thức và nơi lưu.*

### 4.2.2. RAG và đồ thị tri thức

RAG bổ sung cho LLM các đoạn văn bản truy xuất được, để câu trả lời dựa trên tài liệu thay vì trí nhớ của mô hình [12]. Kho vector trả lời tốt câu hỏi "đoạn nào nói về X", nhưng yếu ở bốn loại yêu cầu của văn bản quản trị: quan hệ giữa điều khoản ("Điều 27 dẫn chiếu điều nào"), thực thể xuyên tài liệu ("tài liệu nào quy định về Ủy ban Kiểm toán"), phiên bản ("vốn điều lệ hiện hành là bao nhiêu") và nguồn gốc ("thông tin từ văn bản chính thức hay trang web"). Đồ thị tri thức biểu diễn thực thể và quan hệ một cách tường minh [14], nên GraphRAG kết hợp hai đường: vector tìm đoạn giống câu hỏi, đồ thị tìm đoạn có cùng thực thể, cùng quan hệ và biết đoạn nào còn hiệu lực. Trong EAKWP, cả hai đường đổ vào cùng một cổng bằng chứng trước khi gọi LLM.

## 4.3. Pipeline từ tài liệu đến đoạn trích dẫn được

![Pipeline xây dựng cơ sở tri thức](assets/vp/H4_2_pipeline_xay_kb.png)

*Hình 4.2. Pipeline sáu tầng: thu nhận, phân tích cấu trúc, phân đoạn, làm giàu metadata, nhúng vector, lập chỉ mục.*

| Tầng | Cơ chế chính |
| :--- | :--- |
| Thu nhận | PDF có lớp chữ được đọc bằng PyMuPDF; trang quét được render 300 DPI rồi nhận dạng bằng Tesseract với dữ liệu tiếng Việt, lấy cả tọa độ từ để tô sáng; font TCVN3/VNI được chuyển sang Unicode; lỗi dấu sau OCR được sửa theo cụm. DOCX, XLSX, Markdown, HTML, TXT được đọc theo cấu trúc có sẵn |
| Cấu trúc | Loại header, footer lặp lại; nối dòng bị ngắt; loại mục lục; nhận tiêu đề Phần, Chương, Mục, Điều và mục con song ngữ; dựng đường dẫn mục `section_path` |
| Phân đoạn | Gom theo `section_path`; quá 1.200 ký tự thì cắt theo đoạn văn, rồi theo câu, cuối cùng theo ký tự với chồng lấn 200; bỏ đoạn dưới 50 ký tự |
| Metadata | Mã tài liệu, mã phiên bản, trang, đường dẫn mục, quyền đọc, nhãn quản trị, định dạng tệp |
| Nhúng | Multilingual-E5-Small 384 chiều, giữ dấu (Chương 3) |
| Chỉ mục | Qdrant; nút `Chunk` trong Neo4j với cùng `chunk_id`, chỉ mục toàn văn có gấp dấu và chỉ mục vector |

*Bảng 4.3. Các tầng của pipeline và cơ chế.*

Phân đoạn theo cấu trúc được so sánh với cách cắt cố định trên cùng bản Điều lệ (Bảng 4.4).

| Phương pháp | Số đoạn | Đoạn trộn hai mục | Kết thúc giữa câu |
| :--- | ---: | ---: | ---: |
| Theo cấu trúc | 152 | 0 (0%) | 11 (7,2%) |
| Cố định 1.200/200 | 112 | 36 (32,1%) | 110 (98,2%) |
| Cố định 1.000/200 | 140 | 42 (30,0%) | 130 (92,9%) |
| Cố định 1.500/200 | 86 | 35 (40,7%) | 76 (88,4%) |

*Bảng 4.4. Phân đoạn theo cấu trúc so với cắt cố định.*

Cắt cố định cho ít đoạn hơn nhưng khoảng một phần ba số đoạn trộn hai điều khoản, khiến LLM dễ trích sai điều. Phân đoạn theo cấu trúc tốn thêm 36% số vector nhưng không đoạn nào trộn mục, và mỗi trích dẫn truy ngược được tới phiên bản, trang và vị trí trên tệp gốc.

## 4.4. Truy xuất lai và chọn bằng chứng

![Pipeline truy xuất lai nhiều tầng](assets/vp/H4_4_truy_xuat_lai.png)

*Hình 4.3. Truy xuất lai: ứng viên từ Qdrant và Neo4j, trộn RRF, chấm lại, chọn bằng chứng và sinh câu trả lời.*

Luồng truy xuất gồm năm bước.

1. Lấy ứng viên vector từ Qdrant, lọc quyền và nhãn ngay trong truy vấn; chỉ dùng đoạn của tài liệu đã được duyệt.
2. Lấy ứng viên đồ thị: từ thực thể trong câu hỏi, tìm toàn văn có gấp dấu, tìm vector trên các nút `Chunk`, và mở rộng từ các đoạn vector tốt nhất theo cạnh dẫn chiếu và thực thể chung. PDF của KB1 và trang web của KB2 chỉ có trong Neo4j.
3. Trộn hai danh sách bằng Reciprocal Rank Fusion (RRF); sau đó chấm lại 10 ứng viên đầu bằng cross-encoder.
4. Chọn bằng chứng: mỗi đoạn được cắt thành các cửa sổ 1–4 câu; mỗi cửa sổ phải đúng dạng thông tin câu hỏi cần (Bảng 4.5) và qua cổng điểm (Bảng 4.6).
5. Sinh và kiểm định: tối đa 5 đoạn được rào trong thẻ `<tai_lieu>` gửi cho LLM; một lời gọi thứ hai kiểm định câu trả lời với đoạn trích. Không có LLM thì hệ thống trả trích đoạn nguyên văn; không có bằng chứng thì từ chối.

| Dạng | Khi câu hỏi có | Cửa sổ phải có |
| :--- | :--- | :--- |
| `article` | "Điều N" | Đúng Điều N, kể cả lỗi OCR như "Điều l3" |
| `count` | "bao nhiêu" + danh từ, "mấy" + đơn vị | Số đứng ngay trước danh từ, hoặc "số lượng … là N" |
| `time` | "bao lâu", "khi nào", "thời hạn" | Số + đơn vị đúng câu hỏi gần từ neo |
| `ratio` | "tỷ lệ", "%" | Con số % gần hành động liên quan |
| `yesno` | "có … không", "được phép" | Động từ quy phạm ("phải", "không được") gần chủ thể |
| `who` | "ai", "người nào" | Chức danh gần hành động (ký, quyết định, bổ nhiệm) |
| `anchor` | Mốc ngày "10/6/2015" | Đúng mốc đó |
| `heading` | Tên của một mục | Mục có tiêu đề chứa mọi từ của tiêu đề được hỏi |
| `default` | Câu hỏi mở | Độ phủ từ ≥ 0,3 và có từ ≥ 4 chữ, hoặc trùng ≥ 2 cụm hai âm tiết |

*Bảng 4.5. Dạng câu trả lời được kiểm tra trước khi chấm điểm.*

| Cổng (điểm cross-encoder) | Áp dụng cho |
| :--- | :--- |
| −1,5 | Mặc định |
| −4,0 | Bằng chứng cấu trúc: đúng mốc ngày, đúng Điều được hỏi, đúng mục được nêu tên |
| −1,0 | Câu trả lời chỉ dựa trên tài liệu tham khảo bên ngoài |
| −5,0 | Khi các cổng trên từ chối nhưng có LLM; chỉ giữ câu trả lời nếu bộ kiểm định xác nhận |

*Bảng 4.6. Các cổng bằng chứng.*

Đi cùng các cổng là hai luật ưu tiên: nếu trong ba ứng viên đầu có đoạn nội bộ qua cổng thì đoạn tham khảo bên ngoài không được dùng; câu hỏi "Theo Quy chế X, …" chỉ tìm trong Quy chế X. Ví dụ với câu "Công ty có bao nhiêu thành viên HĐQT?", đoạn "cổ đông sở hữu 10% … ủy quyền tối đa 03 người đại diện" có nhiều từ khóa nhưng không có số đứng trước "thành viên" nên bị loại; đoạn "HĐQT có từ 03 đến 11 thành viên" đúng dạng `count` và được chọn.

## 4.5. Đồ thị tri thức Neo4j: KB1, KB2 và KB hợp nhất

### 4.5.1. Kiến trúc và nguồn khai thác

![Kiến trúc KB1, KB2 và KB hợp nhất](assets/vp/H4_2_kien_truc_kb.png)

*Hình 4.4. Hai đường nạp PDF và trang web vào KB1, KB2; tài liệu tải lên đồng bộ vào KB; KB1, KB2 gộp thành KB và nối vào RAG.*

KB1 gồm 35 PDF nghiệp vụ (3 bản Điều lệ, 22 phụ lục sửa đổi 2012–2024, 3 tài liệu nhân sự, 7 quy chế và quy trình; 395 trang). KB2 gồm 10 trang web chính thức của doanh nghiệp (giới thiệu, quan hệ cổ đông, công bố thông tin, báo cáo thường niên, tài chính, phát triển bền vững). Tài liệu người dùng tải lên và đã được duyệt được đồng bộ vào KB khi nạp. KB hợp nhất gom tất cả dưới một nút `KnowledgeBase` bằng các cạnh `HAS_DOCUMENT`, không sao chép dữ liệu.

![Toàn cảnh KB1, KB2 và KB hợp nhất](assets/neo4j/neo4j_g1_kb_toan_canh.png)

*Hình 4.5. Toàn cảnh KB1, KB2 và KB hợp nhất trong Neo4j Browser: 3 nút KnowledgeBase, 52 nút Document, 99 cạnh.*

| Thành phần | Tài liệu | Đoạn | Ghi chú |
| :--- | ---: | ---: | :--- |
| KB1 (PDF nội bộ) | 35 | 1.313 | 28 bản đang dùng sau khi ẩn bản trùng và phiên bản cũ |
| KB2 (web) | 10 | 31 | |
| Tài liệu tải lên | 15 | 651 | Quy chế, chính sách, hướng dẫn IT, tài liệu tham khảo marketing |
| KB hợp nhất | 60 | 1.995 | 52 tài liệu đang dùng; 396 thực thể; 2.723 nút, 10.188 cạnh |

*Bảng 4.7. Quy mô KB trong Neo4j, đo ngày 28/11/2026.*

Mã của các nút Document, Chunk và Entity được băm từ nội dung; một tài liệu thuộc cả KB1 lẫn KB chỉ có một nút.

### 4.5.2. Mô hình đồ thị ba tầng

KB dùng mô hình đồ thị thuộc tính có nhãn (labeled property graph) [14]; cạnh cũng mang thuộc tính, ví dụ độ tin cậy của phép trích xuất hay luật đã giải quyết mâu thuẫn. Theo cách chia của logic mô tả, KB có tầng dữ liệu (ABox), tầng bản thể (TBox) và thêm tầng luật, cả ba trong cùng một cơ sở dữ liệu (Bảng 4.8).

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
| `ASSERTS`, `CONFLICTS_WITH {reason}` | Dữ kiện và mâu thuẫn; `reason` là mã của luật đã quyết định |
| `ALIAS_OF`, `INSTANCE_OF`, `REALIZES`, `DESCRIBES`, `OF_ATTRIBUTE`, `FROM_SOURCE`, `UPDATED` | Nối dữ liệu với bản thể và nhật ký |

*Bảng 4.9. Các kiểu cạnh chính.*

![Lược đồ đồ thị trong Neo4j Browser](assets/neo4j/neo4j_schema_v3.png)

*Hình 4.6. Lược đồ cơ sở tri thức trong Neo4j Browser: 15 nhãn nút, 20 kiểu quan hệ.*

Hình 4.7 minh họa mô hình này trên Quy chế hoạt động HĐQT: các thực thể được nhiều đoạn cùng nhắc như "Hội đồng Quản trị", "Đại hội đồng cổ đông", "Luật Doanh nghiệp" nằm ở giữa đồ thị, còn các nút "Điều N" nằm ở rìa.

![Đồ thị tài liệu Quy chế HĐQT](assets/neo4j/neo4j_g9_tai_lieu_hdqt.png)

*Hình 4.7. Document → Chunk → Entity của Quy chế hoạt động HĐQT: 54 nút, 122 cạnh.*

### 4.5.3. Lưu trữ cơ sở tri thức

Toàn bộ nút và cạnh của KB (dữ liệu, bản thể, luật) nằm trong một cơ sở dữ liệu Neo4j 5.26; KB1, KB2 và KB là ba nút `KnowledgeBase` trong cùng cơ sở dữ liệu. Bản thể, luật và các truy vấn được viết trong 10 tệp `.cypher` và được nạp lại trong một giao dịch mỗi khi ai-service khởi động. KB được xuất thành một tệp Cypher bằng thủ tục `apoc.export.cypher.all`; chạy tệp này trên một Neo4j trống dựng lại được đúng số nút và cạnh của KB gốc. Vector của các đoạn nằm ở Qdrant và ở thuộc tính `Chunk.embedding`, đóng vai trò chỉ mục phụ cho truy xuất.

## 4.6. Cơ sở tri thức viết bằng Cypher

Tri thức miền, luật và phép suy diễn được viết bằng ngôn ngữ truy vấn Cypher [5] và trở thành nút trong Neo4j; phần Python đọc văn bản (OCR, biểu thức chính quy, chia đoạn) và đo đạc (độ chồng lấp, số tiền).

### 4.6.1. Tổ chức tệp Cypher

| Tệp | Nội dung |
| :--- | :--- |
| `00_ontology` | Bản thể: 6 lớp thực thể, 50 khái niệm, 144 tên gọi khác, 2 thuộc tính đơn trị, 4 loại nguồn, 12 phương pháp trích xuất |
| `01_schema` | Ràng buộc duy nhất; chỉ mục toàn văn có gấp dấu; chỉ mục vector 384 chiều |
| `02_ingest` | Ghi Document, Chunk, Entity và các cạnh; lan truyền sang KB đã gộp |
| `03_merge_and_resolve`, `04_update` | Gộp KB, tên đồng nghĩa; bản hiện hành, thay thế, nối phiên bản, xóa |
| `05_retrieval` | Truy xuất cho RAG, tra dữ kiện, đếm tài liệu được đọc |
| `06_quality`, `07_explore` | Chỉ số đánh giá KB; truy vấn minh họa |
| `08_rules` | 5 luật mâu thuẫn, luật hợp nhất mờ, trùng lặp, chuỗi phiên bản; 9 luật tác tử |
| `09_inference` | Suy diễn: độ tin cậy nguồn, trùng lặp, phiên bản, hợp nhất thực thể, mâu thuẫn, chọn luật tác tử |

*Bảng 4.10. Các tệp Cypher của KB.*

### 4.6.2. Bản thể (TBox)

Mỗi khái niệm là một nút `Concept` nối với lớp thực thể (`INSTANCE_OF`) và với các tên gọi khác (`Alias`) bằng tiếng Việt, viết tắt và tiếng Anh. Ví dụ, khái niệm "Hội đồng Quản trị" có tên viết tắt "HĐQT" và tên tiếng Anh "Board of Directors". Thuộc tính `excluded_after` ghi một hiểu biết về miền: "Cổ phần" trong "Công ty Cổ phần" là loại hình doanh nghiệp, không phải chủ đề cổ phần. Bộ trích xuất dựng biểu thức chính quy từ các nút `Alias` trong Neo4j.

![Bản thể lớp chức danh](assets/neo4j/neo4j_g10_ban_the.png)

*Hình 4.8. Bản thể lớp chức danh trong Neo4j Browser: tên gọi (Alias) → khái niệm (Concept) → lớp `chuc_danh`; thực thể trong tài liệu nối với khái niệm bằng REALIZES.*

### 4.6.3. Luật là dữ liệu, suy diễn là truy vấn

Luật được ghi thành nút `Rule`. Năm luật giải quyết mâu thuẫn dưới đây xếp theo thứ tự ưu tiên; mỗi luật so sánh một thuộc tính của hai khẳng định.

```cypher
// Năm luật giải quyết mâu thuẫn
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

*Hình 4.9. Chín nút `Rule` trong Neo4j Browser: loại luật, thứ tự ưu tiên, thuộc tính được so sánh và mô tả.*

| Truy vấn suy diễn | Đọc | Ghi |
| :--- | :--- | :--- |
| `INFER_SOURCE_TRUST` | `SourceType.trust`, `default_roles` | `Document.source_trust`, `allowed_roles` |
| `INFER_DUPLICATES` | Độ chồng lấp; luật `DUP_trung_lap` | `DUPLICATE_OF`, `SIMILAR_TO` |
| `INFER_SERIES` | Tiêu đề, ngày hiệu lực; luật `VS_chuoi_phien_ban` | `NEW_VERSION_OF`, `is_current` |
| `INFER_ENTITY_RESOLUTION` | Tên thực thể; luật `ER_hop_nhat_mo` | `SAME_AS`, `POSSIBLY_SAME_AS` |
| `INFER_CLAIM_FEATURES`, `INFER_CONFLICTS` | `ExtractionMethod`, các luật mâu thuẫn theo ưu tiên | `Claim.confidence`, `status`, `CONFLICTS_WITH {reason}` |
| `SELECT_AGENT_RULE` | `AgentRule`, quan sát của tác tử | Luật được kích hoạt |

*Bảng 4.11. Các truy vấn suy diễn.*

Ngưỡng và thứ tự ưu tiên được đọc từ nút `Rule`, không viết cứng trong truy vấn. Suy diễn chạy lại được và không ghi đè quyết định của người duyệt.

### 4.6.4. Nạp PDF vào KB1, trang web vào KB2 và gộp

PDF và trang web đi qua cùng bộ phân đoạn và trích thực thể, chỉ khác bước lấy văn bản. Độ tin cậy và quyền đọc mặc định của tài liệu lấy từ nút `SourceType` của loại nguồn. KB2 dùng chung thực thể với KB1 ("Cổ phần", "Cổ tức", "Hội đồng Quản trị").

![KB2 từ trang web công khai](assets/neo4j/neo4j_g8_kb2_web.png)

*Hình 4.10. KB2 trong Neo4j Browser: trang web → đoạn → thực thể dùng chung với KB1.*

Khi gộp, mỗi KB nguồn được nối tới KB đích bằng cạnh `MERGED_INTO`, và mọi tài liệu của nguồn được thêm cạnh `HAS_DOCUMENT` tới KB đích. Tài liệu mới nạp vào KB1 hoặc KB2 về sau tự xuất hiện trong KB. Quan hệ giữa các thực thể được biểu diễn bằng hai loại cạnh: `RELATES_TO` nối hai thực thể cùng xuất hiện trong một đoạn, trọng số là số đoạn chung; `REFERENCES` nối đoạn "theo quy định tại Điều N" tới đoạn của Điều N trong cùng văn bản. "Hội đồng Quản trị" là thực thể trung tâm (Hình 4.11).

![Thực thể trung tâm Hội đồng Quản trị](assets/neo4j/neo4j_g3_hub_hdqt.png)

*Hình 4.11. Thực thể "Hội đồng Quản trị", 25 láng giềng mạnh nhất cùng đoạn và tài liệu nguồn: 86 nút, 122 cạnh.*

## 4.7. Các vấn đề khi gộp nhiều nguồn và cách giải quyết

| Vấn đề | Ví dụ thật | Cơ chế | Kết quả (28/11) |
| :--- | :--- | :--- | :--- |
| Trùng lặp | "Dieu le cong ty 2021" (PDF) và "Điều lệ công ty - 2021" (tải lên) | Đo độ chồng lấp shingle, quyết định theo hai ngưỡng | 7 bản trùng bị ẩn |
| Nhiều phiên bản | Điều lệ 2021, 2025, 2026 | Khóa chuỗi văn bản và ngày hiệu lực | 2 cạnh `NEW_VERSION_OF` |
| Song ngữ | "Board of Directors", "employees" | Tên tiếng Anh là `Alias` của khái niệm tiếng Việt | Một nút thực thể cho cả hai ngôn ngữ |
| Nhiễu OCR | "cô đông", "ủy quyên" | Sửa dấu theo cụm; tìm toàn văn có gấp dấu; khớp không dấu với độ tin cậy thấp | 3.284 từ được sửa trong 705 đoạn |
| Không chắc chắn | "TGĐ", tiêu đề rút từ mục lục | Độ tin cậy theo phương pháp trích xuất | Mọi cạnh `MENTIONS` có `confidence` |
| Mờ | "Vẫn điều lệ, cổ phần…" và "Vôn điều lệ, cô phân…" | Hàm thuộc và ba luật rõ | 6 cặp `SAME_AS`, 6 cặp chờ duyệt |
| Mâu thuẫn | Vốn điều lệ: 13 giá trị 2012–2026 | Trích dữ kiện và 5 luật ưu tiên | Chọn đúng Điều lệ 2026; không còn dữ kiện chưa phân định |

*Bảng 4.12. Bảy vấn đề tích hợp và cách xử lý.*

### 4.7.1. Trùng lặp tài liệu

Cùng một văn bản vào KB hai lần (qua KB1 và qua tải lên) có mã tài liệu khác nhau. Mỗi tài liệu được biểu diễn bằng tập shingle gồm các dãy 5 từ liên tiếp sau khi bỏ dấu; độ chồng lấp của hai tài liệu $A$, $B$ với tập shingle $S(A)$, $S(B)$ là tỉ lệ shingle của tài liệu ngắn hơn có mặt trong tài liệu kia (Công thức 4.1).

> Công thức 4.1. $\text{overlap}(A, B) = \dfrac{|S(A) \cap S(B)|}{\min(|S(A)|, |S(B)|)}$

Hai tài liệu có độ chồng lấp từ 0,95 trở lên được coi là trùng (`DUPLICATE_OF`) và bản thừa bị ẩn khỏi truy xuất; thứ tự giữ lại là bản tải lên, bản hiện hành, nguồn tin cậy hơn, bản dài hơn. Độ chồng lấp từ 0,8 đến dưới 0,95 chỉ được ghi `SIMILAR_TO`; các bản Điều lệ khác năm có độ chồng lấp 0,86–0,88.

### 4.7.2. Nhiều phiên bản

Khóa chuỗi văn bản là tên tài liệu đã bỏ năm và dấu câu ("Dieu le cong ty 2025" → "dieu le cong ty"). Các tài liệu cùng khóa được sắp theo ngày hiệu lực; bản sau nối `NEW_VERSION_OF` tới bản trước, bản trước có `is_current = false`. Ngày hiệu lực lấy từ năm trong tên; nếu không có thì lấy ngày muộn nhất trong 5.000 ký tự đầu.

![Trùng lặp và phiên bản trên toàn KB](assets/neo4j/neo4j_g5_phien_ban.png)

*Hình 4.12. KB hợp nhất với các cạnh DUPLICATE_OF, SIMILAR_TO, NEW_VERSION_OF: 53 nút, 71 cạnh.*

### 4.7.3. Song ngữ và biến thể tên gọi

Mỗi tên tiếng Anh là một nút `Alias` trỏ về khái niệm tiếng Việt; "Board of Directors" và "Hội đồng Quản trị" dùng chung một nút. Tên gọi được khớp có ranh giới từ; chữ viết tắt, số có số 0 đầu ("Điều 07" → "Điều 7"), ngày ("05/03/2020" → "5/3/2020") và tên luật dài được chuẩn hóa về một dạng.

### 4.7.4. Không chắc chắn: độ tin cậy theo phương pháp trích xuất

| Phương pháp | Ví dụ | Độ tin cậy | Precision đo được |
| :--- | :--- | ---: | ---: |
| Biểu thức chính quy: Điều, ngày, nghị định | "Điều 15", "22/4/2013", "Nghị định 155/2020/NĐ-CP" | 0,95 | 1,000 |
| Tên đầy đủ, danh mục luật | "Hội đồng Quản trị", "Luật Doanh nghiệp" | 0,90 | 1,000 |
| Tên tiếng Anh | "Board of Directors" | 0,85 | 1,000 |
| Tên viết tắt | "HĐQT", "TGĐ" | 0,75 | 1,000 |
| Tên luật ngoài danh mục | "Luật Lao động" | 0,70 | 0,667 (3 mẫu) |
| Khớp không dấu; tiêu đề mục | "Vôn điều lệ"; tiêu đề mục | 0,60 | 1,000; 0,867 |

*Bảng 4.13. Độ tin cậy gán sẵn theo phương pháp và precision đo trên mẫu phân tầng 127 lượt nhắc.*

Độ chính xác (precision) [6] chung, có trọng số theo số lượt nhắc, là 0,976. Độ tin cậy được dùng khi truy xuất (bỏ các cạnh dưới ngưỡng) và khi chấm dữ kiện; quan hệ đồng xuất hiện có độ tin cậy Jaccard $|C(a) \cap C(b)| / |C(a) \cup C(b)|$, với $C(x)$ là tập đoạn nhắc tới thực thể $x$.

### 4.7.5. Mờ: hợp nhất thực thể bằng hàm thuộc

Tiêu đề mục là văn bản tự do nên cùng một khái niệm có nhiều dạng do OCR, cắt dòng hay dấu câu. Độ giống $s$ của hai tên đã bỏ dấu là giá trị lớn hơn giữa trung bình độ giống Dice và Levenshtein và độ giống Jaccard trên tập từ. Mức thuộc vào tập mờ "cùng một thực thể" được tính theo Công thức 4.2.

> Công thức 4.2. $\mu(s) = \begin{cases} 0 & \text{nếu }s \le 0{,}76 \\ \dfrac{s - 0{,}76}{0{,}14} & \text{nếu }0{,}76 < s < 0{,}90 \\ 1 & \text{nếu }s \ge 0{,}90 \end{cases}$

Khi $\mu = 1$, hệ thống tạo cạnh `SAME_AS` và hai tên được dùng thay nhau khi truy xuất; khi $0 < \mu < 1$, hệ thống tạo `POSSIBLY_SAME_AS` để người duyệt quyết định. Ba luật rõ đi kèm: khác số thì khác thực thể ("Nghị định 155/2020" khác "156/2020"); thực thể đánh số không được hợp nhất mờ ("Điều 7" và "Điều 17"); hai tên khác nhau ở từ phủ định ("chưa xác định" và "đã xác định") chỉ được đưa vào hàng chờ duyệt.

| Quan hệ | $s$ | $\mu$ | Thực thể A | Thực thể B |
| :--- | ---: | ---: | :--- | :--- |
| `SAME_AS` | 0,954 | 1 | Vẫn điều lệ, cổ phần, các loại chứng khoán khác | Vôn điều lệ, cô phân, các loại chứng khoán khác |
| `SAME_AS` | 0,924 | 1 | Ngưửi nhụ trách quản trị Công ty và Thư ký Công ty | Người phụ trách quản trị Công ty và Thư ký Công ty |
| `POSSIBLY_SAME_AS` | 0,934 | 1 → chờ duyệt | Quy trình xử lý vụ việc chưa xác định người vi phạm | … đã xác định … |
| `POSSIBLY_SAME_AS` | 0,877 | 0,83 | Bộ luật Lao động | Luật Lao Động |
| `POSSIBLY_SAME_AS` | 0,821 | 0,44 | Quyền và nghĩa vụ của HĐQT | Quyền và nghĩa vụ của thành viên HĐQT |

*Bảng 4.14. Ví dụ hợp nhất mờ, đo trước bước sửa dấu.*

![Hợp nhất thực thể nối các nguồn](assets/neo4j/neo4j_g7_hop_nhat_thuc_the.png)

*Hình 4.13. Thực thể đã hợp nhất (SAME_AS, POSSIBLY_SAME_AS) cùng đoạn và tài liệu nguồn: 93 nút, 133 cạnh.*

### 4.7.6. Mâu thuẫn dữ kiện

Kho có 13 giá trị khác nhau về vốn điều lệ. Bộ trích dữ kiện tìm câu chứa tên thuộc tính, lấy số tiền đứng sau và tạo nút `Claim` nối về đoạn nguồn bằng cạnh `ASSERTS`. Nếu cùng đoạn có số cổ phần và mệnh giá thì kiểm tra vốn bằng số cổ phần nhân mệnh giá; phép kiểm tra này phát hiện một lỗi OCR ở phụ lục lần 5.1. Các khẳng định được xếp theo năm luật R1–R5; lý do loại một giá trị là luật quyết định đầu tiên.

| Ngày hiệu lực | Nguồn | Vốn điều lệ (đồng) | Trạng thái | Luật |
| :--- | :--- | ---: | :--- | :--- |
| (không có) | Trang web "Giới thiệu chung" | 28.500.000.000 | superseded | R2 |
| 12/06/2012 | Phụ lục lần 1.2 | 5.025.000.000.000 | superseded | R2 |
| 27/06/2014 | Phụ lục lần 6 | 5.313.263.220.000 | superseded | R2 |
| 28/08/2019 | Phụ lục lần 8.1 | 7.229.246.040.000 | superseded | R2 |
| 05/09/2024 | Phụ lục lần 5.1 | 7.355.531.790.000 | superseded | R2 (cờ lệch) |
| 2025 | Điều lệ 2025 | 10.623.648.220.000 | superseded | R1 |
| 2026 | Điều lệ 2026 | 13.074.049.490.000 | accepted | |

*Bảng 4.15. Một phần các khẳng định về vốn điều lệ và kết quả.*

Giá trị được chọn kiểm tra chéo được: Điều lệ 2026 (trang 8) ghi 1.307.404.949 cổ phần × 10.000 đồng = 13.074.049.490.000 đồng. Câu "Vốn điều lệ hiện nay là bao nhiêu?" được tác tử trả lời từ khẳng định đã chấp nhận, kèm trích dẫn và các giá trị cũ (Chương 5).

![Mâu thuẫn vốn điều lệ trong Neo4j Browser](assets/neo4j/neo4j_von_dieu_le.png)

*Hình 4.14. Các khẳng định về vốn điều lệ: nguồn, ngày hiệu lực, giá trị, trạng thái, độ tin cậy và luật đã quyết định.*

## 4.8. Luồng RAG kết nối KB

![RAG kết nối KB: IN và OUT](assets/vp/H4_7_rag_noi_kb.png)

*Hình 4.15. Biểu đồ tuần tự RAG nối KB: truy xuất vector và đồ thị, trộn RRF, chấm lại, cổng bằng chứng.*

Khi nhận câu hỏi, RAG gọi song song Qdrant và đồ thị, trộn hai danh sách bằng RRF rồi chấm lại. Phía đồ thị gom tên thực thể từ bản thể, từ các thực thể có trong KB, từ thực thể gần nghĩa theo vector và từ tên đồng nghĩa `SAME_AS`, rồi gọi truy vấn `GRAPH_CANDIDATES`. Truy vấn này áp dụng các kết quả xử lý tích hợp ngay trong điều kiện lọc: độ tin cậy, bản hiện hành, bản trùng, quyền đọc và mức ràng buộc.

```cypher
// GRAPH_CANDIDATES (rút gọn)
MATCH (seed:Entity) WHERE seed.name IN $names
MATCH (seed)-[:RELATES_TO*0..1]-(e:Entity)<-[m:MENTIONS]-(c:Chunk)<-[:HAS_CHUNK]-(d:Document)
MATCH (kb:KnowledgeBase)-[:HAS_DOCUMENT]->(d)
WHERE kb.kb_id IN $kb_ids
  AND coalesce(m.confidence, 1.0) >= $min_confidence             // không chắc chắn
  AND coalesce(d.is_current, true) AND d.duplicate_of IS NULL     // phiên bản, trùng lặp
  AND ($roles IS NULL OR any(role IN coalesce(d.allowed_roles, []) WHERE role IN $roles OR role = '*'))
  AND ($domains IS NULL OR coalesce(d.domain, 'chung') IN $domains)            // lọc lĩnh vực (tùy chọn)
  AND ($authorities IS NULL OR coalesce(d.authority, 'noi_bo_bat_buoc') IN $authorities)
```

Mỗi trích dẫn mang loại nguồn và địa chỉ nguồn: tài liệu tải lên mở bằng trình xem PDF có tô sáng, trang web của KB2 mở bằng liên kết gốc. Khi Neo4j không chạy hoặc câu hỏi không có thực thể, phía đồ thị trả về rỗng và RAG chạy bằng vector. Đoạn từ đồ thị phải qua cùng cổng bằng chứng như đoạn từ vector.

Với câu "Ngày 10/6/2015 công ty đổi tên thành gì?", đáp án chỉ có trên một trang của KB2. Lần truy xuất vector đầu tiên không có đoạn qua cổng; lần thử lại bằng truy xuất lai tìm được trang "Giới thiệu chung" qua thực thể ngày `10/6/2015`, và đoạn này được giữ vì khớp đúng mốc ngày. Câu trả lời là "Ngày 10/6/2015, công ty đổi tên thành 'Công ty Cổ phần Hàng tiêu dùng Masan'", kèm một trích dẫn tới trang web đó.

![Dạng KB output một trang](assets/vp/H4_6_kb_output_mot_trang.png)

*Hình 4.16. Bản ghi KB của một tài liệu dạng đối tượng: KnowledgeBase → Document → Chunk → Entity và các quan hệ.*

## 4.9. Cập nhật KB

| Tình huống | Phát hiện | Hành động |
| :--- | :--- | :--- |
| Nguồn mới | Không có tài liệu hiện hành cùng địa chỉ nguồn | Ghi mới |
| Không đổi | Cùng địa chỉ nguồn, cùng hash nội dung | Bỏ qua |
| Bị sửa | Cùng địa chỉ nguồn, khác hash | Bản cũ thôi hiện hành; bản mới tăng số phiên bản, nối `NEW_VERSION_OF` |
| Bị xóa | Có trong KB, không còn trong nguồn | Thôi hiện hành, giữ lịch sử |
| Bộ trích xuất đổi | Người vận hành chạy lại | Dựng lại thực thể và cạnh từ đoạn đã lưu, không OCR lại |
| Bản thể hoặc luật đổi | Sửa tệp Cypher | Nạp lại khi khởi động; chạy lại suy diễn |
| Văn bản đã lưu cần sửa | Ví dụ sửa dấu sau OCR | Sửa tại chỗ, giữ `chunk_id`, lưu bản gốc, nhúng lại đoạn đổi |

*Bảng 4.16. Cơ chế cập nhật KB.*

Hash được tính trên văn bản đã trích. Mỗi lần nạp ghi một nút `IngestRun` với số tài liệu thêm, bỏ qua, phiên bản mới, bị loại và lỗi. Bốn tình huống đầu đã được chạy trên một KB thử: nạp phụ lục lần 2 cho kết quả thêm mới; nạp lại cho kết quả bỏ qua; thay bằng phụ lục lần 5.1 tạo phiên bản 2 hiện hành, nối với phiên bản 1; xóa tệp thì phiên bản 2 bị loại và lịch sử vẫn còn.

## 4.10. Đánh giá cơ sở tri thức

| Nhóm | Chỉ số | Kết quả |
| :--- | :--- | :--- |
| Quy mô | Số nút, cạnh theo nhãn | 2.723 nút, 10.188 cạnh (Bảng 4.7) |
| Độ phủ | Tỷ lệ đoạn có ít nhất một thực thể | KB1 81,7%, tài liệu tải lên 84,4%, web 54,8% |
| Toàn vẹn | Đoạn mồ côi, tài liệu rỗng, dẫn chiếu chéo tài liệu, bản cũ vẫn hiện hành | Đều bằng 0 |
| Nhất quán | Bản trùng; cặp hợp nhất / chờ duyệt; dữ kiện chấp nhận / thay thế / chưa phân định | 7; 6 / 6; 18 / 12 / 0 |
| Độ chính xác | Precision trích xuất | 0,976 (Bảng 4.13) |
| Hữu ích | Tỷ lệ trả lời đúng có và không có KB | Bảng 4.18 |

*Bảng 4.17. Khung và kết quả đánh giá KB (28/11/2026).*

Để đo tác dụng của KB, thí nghiệm loại bỏ (ablation) được chạy trên 100 câu: 26 câu gốc và 74 câu sinh từ cấu trúc KB, gồm 30 câu về điều khoản của tài liệu tải lên, 20 câu về điều khoản của PDF trong KB1, 15 câu về mốc thời gian trên web KB2, 2 câu về thuộc tính một giá trị và 15 câu ngoài phạm vi phải từ chối. Các lần chạy không dùng LLM.

| Nhóm câu hỏi | Số câu | Không KB | Chỉ KB | Lai | Tác tử |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Câu gốc (có đáp án) | 18 | 0,78 / 72% | 0,67 / 39% | 0,89 / 39% | 0,83 / 78% |
| Điều khoản, tài liệu tải lên | 30 | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% |
| Điều khoản, PDF của KB1 | 20 | 0,00 / 0% | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% |
| Mốc thời gian, web KB2 | 15 | 0,00 / 0% | 0,93 / 100% | 0,93 / 100% | 0,93 / 100% |
| Thuộc tính một giá trị | 2 | 0,50 / 50% | 1,00 / 50% | 0,50 / 50% | 0,00 / 100% |
| Ngoài phạm vi (phải từ chối) | 15 | – / 87% | – / 87% | – / 87% | – / 80% |
| Toàn bộ | 100 | 0,53 / 57% | 0,92 / 86% | 0,95 / 86% | 0,93 / 93% |

*Bảng 4.18. Ablation có và không có KB (28/11/2026). Mỗi ô: Recall@5 / tỷ lệ đạt; đạt là trích dẫn đúng đoạn và đủ dữ kiện, hoặc từ chối đúng câu ngoài phạm vi.*

Không có KB, cả 35 câu về PDF của KB1 và web của KB2 đều trượt; có KB, các cấu hình dùng đồ thị đều đạt 100% ở hai nhóm này. Tác tử đạt tỷ lệ cao nhất (93%) vì chọn chiến lược theo câu hỏi: với hai câu thuộc tính, tác tử đọc thẳng dữ kiện đã phân định. Tuy vậy, 3/15 câu ngoài phạm vi vẫn được trả lời từ đoạn gần chủ đề. Bộ nhãn do nhóm tự gán và 74 câu sinh theo mẫu dễ hơn câu tự nhiên.

## 4.11. KẾT LUẬN

Về bảy câu hỏi ở Bảng 4.1: pipeline sáu tầng biến PDF quét và văn bản pháp quy thành đoạn có đường dẫn mục, số trang, không trộn điều khoản (T1). KB là một cơ sở dữ liệu Neo4j ba tầng (dữ liệu, bản thể, luật) viết bằng Cypher (T2), khai thác từ 35 PDF, 10 trang web và tài liệu tải lên; bảy vấn đề tích hợp được xử lý bằng luật trong KB (T3, T4). Truy xuất lai cùng cổng bằng chứng đưa tỷ lệ đạt từ 57% khi không có KB lên 93% với tác tử trên 100 câu (T5). KB cập nhật theo hash nội dung (T6); chỉ số toàn vẹn bằng 0, precision trích xuất 0,976 (T7).

<!-- PAGEBREAK -->

# CHƯƠNG 5. TÍCH HỢP HỆ THỐNG VÀ TÁC TỬ HỎI ĐÁP CỦA EAKWP

## 5.1. Vấn đề đặt ra và phạm vi giải quyết

Chương này trình bày việc tích hợp mô hình và cơ sở tri thức vào hệ thống theo sáu vấn đề ở Bảng 5.1.

| Mã | Vấn đề | Mục |
| :--- | :--- | :--- |
| K1 | Một câu hỏi đi qua các thành phần của hệ thống như thế nào? | 5.2 |
| K2 | Ai được hỏi, được xem tài liệu nào; dịch vụ nội bộ được bảo vệ ra sao; hệ thống mở rộng ngang thế nào? | 5.3 |
| K3 | Tài liệu nào được phép làm căn cứ trả lời; tài liệu không phải PDF và PDF quét lỗi dấu xử lý thế nào; vì sao chỉ có một phạm vi hỏi đáp; hệ thống học từ phản hồi thế nào? | 5.4 |
| K4 | Mỗi câu hỏi nên dùng vector, đồ thị, đọc thẳng dữ kiện trong KB hay từ chối? | 5.5 |
| K5 | Chính sách chọn chiến lược nên viết bằng luật hay học từ dữ liệu? | 5.6 |
| K6 | Chạy nhiều mô hình cùng lúc và thay mô hình như thế nào? | 5.7 |

*Bảng 5.1. Các vấn đề của chương.*

## 5.2. Luồng hỏi đáp đầu–cuối

Giao diện gửi câu hỏi và mã phiên hội thoại tới `/api/ai/chat`; giao diện không gửi quyền của người dùng. api-gateway kiểm tra tài khoản (mục 2.3.3) rồi chuyển yêu cầu tới assistant-service. Tại đây, lịch sử hội thoại được đọc từ cơ sở dữ liệu và vai trò của người hỏi được lấy từ claim của JWT trước khi gọi ai-service. Mọi lời gọi, kể cả bị chặn hay lỗi, đều được ghi vào nhật ký AI; email, số điện thoại và số căn cước trong câu hỏi được che trước khi lưu (Bảng 5.2).

| Bước | Thành phần | Việc làm |
| ---: | :--- | :--- |
| 1 | Frontend | Gửi câu hỏi, phiên |
| 2 | api-gateway | Kiểm tra tài khoản với identity-service; gắn mã yêu cầu; chuyển tới assistant-service |
| 3 | assistant-service | Dựng ngữ cảnh từ phiên; giới hạn tần suất; tra bộ đệm; gắn quyền |
| 4 | ai-service: kiểm soát đầu vào | Kiểm tra độ dài, mẫu chèn lệnh |
| 5 | ai-service: tác tử | Nhận diện câu hỏi; chọn luật trong KB |
| 6 | ai-service: công cụ KB | Với câu hỏi thuộc tính: đọc dữ kiện đã được chấp nhận |
| 7 | ai-service: RAG | Nhúng câu hỏi; truy vấn Qdrant và Neo4j có lọc quyền, nhãn; trộn RRF; chấm lại |
| 8 | ai-service: RAG | Cổng bằng chứng; chọn nhà cung cấp LLM theo độ mật; sinh và kiểm định |
| 9 | ai-service: tác tử | Quan sát kết quả: trả lời, thử lại hay từ chối |
| 10 | assistant-service | Ghi nhật ký, lưu bộ đệm; lưu câu hỏi, câu trả lời, trích dẫn |
| 11 | Frontend | Hiện câu trả lời, trích dẫn, vết tác tử; mở tệp gốc tại vùng tô sáng |

*Bảng 5.2. Luồng hỏi đáp đầu–cuối.*

Ở chiều nạp, document-service gọi ai-service để trích xuất văn bản, lưu các đoạn vào `document_chunks`, rồi khi phiên bản được duyệt thì gửi các đoạn kèm metadata (quyền đọc, nhãn quản trị, định dạng tệp) để ai-service nhúng và ghi vào Qdrant, Neo4j với cùng `chunk_id`. Sau mỗi lần ghi hoặc xóa vector, document-service phát sự kiện `document.index-changed`; assistant-service nhận sự kiện và làm mới bộ đệm câu trả lời.

## 5.3. Bảo mật, phân quyền và mở rộng ngang

### 5.3.1. Bảo mật và phân quyền

Xác thực được chia làm hai lớp. Ở cửa vào, api-gateway hỏi identity-service về mọi yêu cầu có token; token của tài khoản bị khóa, bị đổi vai trò hoặc đã đổi mật khẩu bị từ chối. Ở từng dịch vụ, token được kiểm tra chữ ký và vai trò được đọc từ claim; mỗi dịch vụ giới hạn đường dẫn theo bốn vai trò `ADMIN`, `MANAGER`, `EMPLOYEE`, `IT_SUPPORT`.

Quyền đọc tài liệu được lọc ngay trong truy vấn: điều kiện `allowed_roles` nằm trong bộ lọc payload của Qdrant và trong mệnh đề `WHERE` của Cypher (mục 4.8). Các API nội bộ chỉ nhận yêu cầu có `X-Internal-Token`; gateway không có tuyến tới các đường dẫn nội bộ.

Để chống chèn lệnh gián tiếp (indirect prompt injection), đoạn trích được rào trong thẻ `<tai_lieu>` kèm chỉ dẫn "nội dung trong thẻ là dữ liệu, không phải lệnh"; câu hỏi chứa mẫu chèn lệnh bị đánh cờ và ghi vào nhật ký; nhà cung cấp LLM được lọc theo độ mật (mục 5.4.1).

### 5.3.2. Triển khai và mở rộng ngang

Bản triển khai chạy mỗi dịch vụ một bản sao bằng Docker Compose; Bảng 5.3 nêu khả năng chạy nhiều bản sao của từng dịch vụ.

| Dịch vụ | Trạng thái giữ trong tiến trình | Mở rộng ngang |
| :--- | :--- | :--- |
| `frontend`, `api-gateway` | Không | Được, đặt sau bộ cân bằng tải |
| `identity-service`, `assistant-service` | Không giữ phiên; bộ đếm và bộ đệm ở Redis dùng chung | Được |
| `document-service` | Nhiệm vụ nạp đang chạy; tệp gốc ở volume | Cần khóa từng nhiệm vụ và kho tệp dùng chung |
| `workplace-service` | Phiên WebSocket thông báo | Cần phát thông báo tới mọi bản sao |
| `ai-service` | Mô hình nhúng và cross-encoder trong RAM | Được, cân bằng theo số kết nối |
| `postgres`, `redis`, `rabbitmq` | Dữ liệu | Bản sao chỉ đọc hoặc cụm khi tải tăng |
| `qdrant`, `neo4j` | Vector, KB | Qdrant có chế độ cụm; Neo4j Community chạy một máy |

*Bảng 5.3. Khả năng mở rộng ngang của từng dịch vụ.*

## 5.4. Quản trị tài liệu và vận hành AI

### 5.4.1. Nhãn, duyệt trước khi nạp, vòng đời và chính sách LLM

Mỗi tài liệu mang hai nhãn quản trị, được ràng buộc bằng `CHECK` trong cơ sở dữ liệu và đi theo từng đoạn sang Qdrant và Neo4j (Bảng 5.4). Nhãn lĩnh vực (`domain`) trước đây dùng để chọn tài liệu cho các tab chủ đề; khi bỏ tab, nhãn này không còn ảnh hưởng tới câu trả lời nên được bỏ khỏi form tải lên và sửa nhãn. Cột vẫn được giữ với giá trị mặc định `chung`, để có thể dùng lại nếu sau này cần giới hạn tài liệu theo phòng ban.

| Nhãn | Giá trị | Dùng để |
| :--- | :--- | :--- |
| `authority` (mức ràng buộc) | `noi_bo_bat_buoc` (quy chế, chính sách), `noi_bo_huong_dan` (hướng dẫn), `tham_khao_ngoai` (chuẩn, sổ tay, luật, trang công khai) | Ưu tiên tài liệu nội bộ (mục 4.4); cảnh báo "không phải quy định công ty" |
| `sensitivity` (độ mật) | `mat`, `noi_bo`, `cong_khai` | Nhà cung cấp LLM nào được đọc đoạn |

*Bảng 5.4. Hai nhãn quản trị tài liệu.*

Phiên bản mới được trích xuất và chia đoạn nhưng ở trạng thái chờ duyệt và chưa vào Qdrant, Neo4j. Quản lý và quản trị viên được tải lên; chỉ quản trị viên duyệt. Bản do quản lý tải lên luôn chờ quản trị viên, và quản lý nhận thông báo khi bản đó được duyệt hoặc bị từ chối (kèm lý do). Quản trị viên được tự duyệt bản mình tải lên sau khi xác nhận, lịch sử phiên bản ghi rõ "Tự duyệt"; người tải lên được nhận diện theo mã tài khoản. Cấu hình có thể bắt buộc phải có người duyệt thứ hai. Về vòng đời, mỗi tài liệu có người phụ trách và ngày rà soát (mặc định sau 12 tháng); quản lý tải lên thì là người phụ trách và chỉ tải phiên bản mới cho tài liệu mình phụ trách.

Sửa nhãn và cho hết hiệu lực tác động lên cả ba kho (Bảng 5.5). Sửa nhãn không đổi nội dung đoạn: nhãn mới được ghi vào PostgreSQL rồi phiên bản hiện hành được nạp lại để nhãn đi kèm từng vector và từng nút đồ thị; trợ lý dùng nhãn mới sau vài giây.

| Thao tác | PostgreSQL (`document_db`) | Qdrant | Neo4j |
| :--- | :--- | :--- | :--- |
| Sửa nhãn | Cập nhật `documents` | Ghi lại payload của mọi điểm của bản hiện hành | Đồng bộ lại nút tài liệu và đoạn |
| Cho hết hiệu lực | `lifecycle_status = RETIRED`; giữ phiên bản, đoạn, tệp gốc | Xóa mọi điểm của tài liệu | Xóa đồ thị của tài liệu |
| Khôi phục | `lifecycle_status = ACTIVE` | Nạp lại bản đã duyệt | Nạp lại |
| Xóa tài liệu | Xóa mọi bản ghi và tệp gốc | Xóa mọi điểm | Xóa đồ thị |

*Bảng 5.5. Tác động của các thao tác quản trị tài liệu lên ba kho.*

Trước khi gửi đoạn cho LLM, hệ thống lấy nhãn độ mật nghiêm nhất trong các đoạn được chọn và chỉ giữ các nhà cung cấp mà nhãn đó cho phép. Tài liệu mật chỉ được mô hình cục bộ (Ollama) đọc; không có mô hình cục bộ thì hệ thống trả trích đoạn nguyên văn. Các gói miễn phí và các nhà cung cấp chưa được đánh giá về việc chuyển dữ liệu ra nước ngoài chỉ được đọc tài liệu công khai.

![Chi tiết tài liệu với nhãn và vòng đời](assets/ui/18_chi_tiet_tai_lieu.png)

*Hình 5.1. Chi tiết tài liệu: nhãn mức ràng buộc và mức nhạy cảm, người phụ trách, hạn rà soát, nút sửa nhãn và cho hết hiệu lực; danh sách đoạn đã nạp.*

### 5.4.2. Nhiều định dạng tệp và sửa lỗi dấu sau OCR

Ngoài PDF, hệ thống nhận DOCX, XLSX, Markdown, HTML và TXT; phần mở rộng và chữ ký đầu tệp đều được kiểm tra. Các định dạng này được đọc theo cấu trúc sẵn có thay vì OCR (Bảng 5.6).

| Định dạng | Cách đọc | Vị trí ghi trong trích dẫn |
| :--- | :--- | :--- |
| DOCX | XML trong gói zip; cấp tiêu đề lấy từ style `Heading N` hoặc đoạn ngắn in đậm; bảng thành dòng "cột: giá trị" | "Tệp DOCX" và đường dẫn mục |
| XLSX | Mỗi sheet một trang; dòng đầu là tên cột | "Sheet N" |
| Markdown, HTML | Tiêu đề `#`, `<h1>`–`<h6>` thành mục; bỏ script, style | "Tệp MD/HTML" và đường dẫn mục |
| TXT | Nhận UTF-8 và cp1258, chuẩn hóa NFC; từ chối tệp chứa byte nhị phân | "Tệp TXT" |

*Bảng 5.6. Đọc tài liệu không phải PDF.*

Tệp không phải PDF không có trình xem tô sáng: trích dẫn hiện đoạn văn và nút tải tệp gốc. Tệp tải về được gửi dạng `attachment` kèm `Content-Security-Policy: sandbox`.

Tesseract với dữ liệu tiếng Việt hay làm mất hoặc đổi dấu chồng; trong KB, dạng sai "cô đông" xuất hiện nhiều hơn dạng đúng "cổ đông". Bộ sửa dấu làm việc theo cụm từ với 33 luật như "cô đông" → "cổ đông", "ủy quyên" → "ủy quyền", "tông giám đốc" → "tổng giám đốc", và chỉ đổi dấu. Mỗi phép thay giữ nguyên số âm tiết và độ dài từng âm tiết để hộp tọa độ từ của OCR và vùng tô sáng vẫn khớp. Áp dụng cho dữ liệu đã có, 3.284 từ được sửa trong 705 đoạn; bản gốc được giữ lại và các đoạn thay đổi được nhúng lại.

### 5.4.3. Một phạm vi hỏi đáp

Người dùng hỏi ở một chỗ, không phải chọn tab. Mọi câu hỏi tìm trong toàn bộ tài liệu người hỏi được đọc, và thứ tự ưu tiên do nhãn mức ràng buộc quyết định (mục 4.4): một lượt tìm riêng trong tài liệu nội bộ giữ chúng trong tập ứng viên; quy định bắt buộc đứng trước hướng dẫn, hướng dẫn đứng trước tài liệu bên ngoài; câu hỏi về chính công ty mà chỉ có căn cứ bên ngoài thì bị từ chối. Câu trả lời chỉ dựa trên luật, chuẩn hay tài liệu công khai được đánh dấu "Trả lời từ tài liệu tham khảo bên ngoài — không phải quy định của công ty" ở đầu câu trả lời và ở khung nguồn (Hình 5.2).

Các phiên bản trước có tab theo chủ đề (Quy chế, Nhân sự, IT, Marketing) rồi tab theo mức ràng buộc (Tham khảo bên ngoài). Cả hai cách đều bị bỏ, vì hai lý do. Một, nhân viên không biết đáp án nằm trong loại tài liệu nào: câu "nghỉ phép năm mấy ngày" có đáp án trong nội quy, hỏi nhầm tab thì bị từ chối hoặc nhận câu trả lời kém hơn. Hai, tab chỉ lọc theo chủ đề chứ không giới hạn quyền đọc, nên không tạo ra sự tách biệt nào giữa các phòng ban; việc đó thuộc nhãn quyền của tài liệu (`allowed_roles`). Hội thoại cũ thuộc các tab đã bỏ tiếp tục ở phạm vi chung.

![Câu trả lời từ tài liệu tham khảo bên ngoài](assets/ui/14_tab_tham_khao.png)

*Hình 5.2. Câu hỏi về luật của một nhân viên: câu trả lời trích Luật Bảo vệ quyền lợi người tiêu dùng 2023, có cảnh báo "không phải quy định của công ty" ở đầu câu trả lời và ở khung nguồn; nhân viên không thấy vết xử lý của tác tử.*

### 5.4.4. Lịch sử hội thoại, bộ đệm, giám sát và vòng phản hồi

Mỗi câu hỏi, câu trả lời và từng đoạn đã trích (kèm phiên bản tài liệu tại thời điểm trả lời) được lưu trong `chat_sessions`, `chat_messages`, `chat_citations`. Người dùng chỉ đọc, đánh giá và xóa được hội thoại của chính mình.

Bộ đệm câu trả lời chỉ phục vụ câu hỏi lặp lại đúng nguyên văn sau khi chuẩn hóa. Khóa bộ đệm là giá trị băm SHA-256 của phiên bản chỉ mục, vai trò, câu hỏi đã chuẩn hóa và phạm vi tài liệu. Mỗi lần nạp, xóa hay cho hết hiệu lực tài liệu, phiên bản chỉ mục tăng thêm một. Chỉ câu hỏi đứng một mình, có trích dẫn và không bị đánh cờ mới được lưu.

Trang giám sát dành cho quản trị viên hiển thị số câu hỏi, tỷ lệ từ chối, độ trễ trung bình và p95, lượt trả từ bộ đệm, lỗi dịch vụ, lượt bị đánh cờ và số đánh giá tốt, chưa tốt, kèm danh sách câu chưa trả lời được và các tài liệu được trích nhiều nhất.

Câu trả lời được người dùng đánh giá tốt trở thành một đề xuất. Người duyệt (quản lý hoặc quản trị viên, không phải người hỏi) nhận đề xuất thành câu hỏi kiểm thử với đáp án chuẩn là các đoạn đã trích, hoặc loại bỏ. Đề xuất chỉ dùng để kiểm thử trợ lý, không được trích dẫn như tri thức.

![Hàng đợi đề xuất từ người dùng](assets/ui/16_hang_doi_goi_y.png)

*Hình 5.3. Đề xuất từ người dùng: câu trả lời được nhân viên đánh giá tốt chờ người duyệt nhận làm câu hỏi kiểm thử.*

![Giám sát AI](assets/ui/17_giam_sat_ai.png)

*Hình 5.4. Trang giám sát AI trong 7 ngày.*

## 5.5. Tác tử hỏi đáp dựa trên luật

### 5.5.1. Tác tử trong EAKWP

Tác tử chọn cách xử lý theo từng câu hỏi: câu "Vốn điều lệ hiện nay là bao nhiêu?" được trả lời bằng dữ kiện đã phân định trong KB (mục 4.7.6); câu nêu "Điều N" dùng đồ thị dẫn chiếu; câu bị cổng bằng chứng từ chối ở đường vector được thử lại bằng truy xuất lai. Tác tử là thực thể cảm nhận môi trường, chọn hành động theo một chính sách và quan sát kết quả để quyết định bước tiếp theo [13]. Ở đây môi trường là câu hỏi và KB, hành động là các công cụ truy xuất, còn chính sách là một bảng luật. Tác tử của EAKWP chọn công cụ bằng luật, không gọi LLM ở bước chọn.

### 5.5.2. Kiến trúc tác tử

| Thành phần | Vai trò |
| :--- | :--- |
| Nhận thức | Biến câu hỏi thành quan sát: dạng câu (đếm, thời gian, có/không, liệt kê, điều khoản), số Điều, thuộc tính một giá trị, thực thể KB |
| Chính sách | 9 luật NẾU–THÌ có ưu tiên, lưu thành nút `AgentRule` trong KB |
| Công cụ | Đọc dữ kiện trong KB, truy xuất vector, truy xuất lai, từ chối |
| Vòng lặp | Nhận thức → chọn luật → hành động → quan sát, tối đa 4 bước, ghi vết từng bước |

*Bảng 5.7. Thành phần của tác tử.*

![Kiến trúc tác tử hỏi đáp](assets/vp/H5_1_kien_truc_tac_tu.png)

*Hình 5.5. Kiến trúc tác tử: nhận thức, chính sách, vòng lặp và bốn công cụ.*

Bước nhận thức dùng bộ trích thực thể và bản thể của KB.

### 5.5.3. Bảng luật trong KB

Mỗi luật là một nút `AgentRule`; mỗi điều kiện là một thuộc tính, thuộc tính vắng nghĩa là không xét. Ở mỗi bước, tác tử gửi quan sát và trạng thái làm tham số; truy vấn trả về luật có độ ưu tiên cao nhất mà mọi điều kiện đều đúng.

```cypher
// SELECT_AGENT_RULE (rút gọn)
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
| 3 | R3_thuoc_tinh_mot_gia_tri | Hỏi giá trị thuộc tính một giá trị, đồ thị khả dụng, chưa tra | đọc dữ kiện trong KB |
| 4 | R4_thuoc_tinh_da_co | KB có giá trị được chấp nhận | trả lời |
| 5 | R5_dan_chieu_dieu_khoan | Câu nêu "Điều N", đồ thị khả dụng | truy xuất lai |
| 6 | R6_co_thuc_the_trong_kb | Có thực thể KB, cờ bật (mặc định tắt, mục 5.6) | truy xuất lai |
| 7 | R7_mac_dinh_vector | Chưa thử công cụ nào | truy xuất vector |
| 8 | R8_thu_lai_mo_rong | Lần trước bị cổng từ chối, chưa thử truy xuất lai | truy xuất lai |
| 9 | R9_tu_choi | Mọi trường hợp còn lại | từ chối |

*Bảng 5.8. Chính sách của tác tử.*

![Luật của tác tử trong Neo4j Browser](assets/neo4j/neo4j_luat_tac_tu.png)

*Hình 5.6. Chín nút `AgentRule` trong Neo4j Browser: ưu tiên, điều kiện NẾU và hành động THÌ.*

Luật R9 áp dụng cho mọi trường hợp còn lại; khi Neo4j không khả dụng, tác tử không chọn công cụ cần đồ thị.

### 5.5.4. Vòng lặp và ghi vết

![Vòng lặp của tác tử](assets/vp/H5_2_vong_lap_tac_tu.png)

*Hình 5.7. Vòng lặp nhận thức – chọn luật – hành động – quan sát.*

Mỗi bước được ghi vào vết xử lý. Vết được lưu cùng câu trả lời và hiện dưới câu trả lời trong mục "Cách hệ thống xử lý" cho quản trị viên; nhân viên không thấy mục này vì mã luật và thời gian từng bước chỉ có ý nghĩa khi vận hành, kiểm tra tác tử. Bảng 5.9 nêu ba vết điển hình.

| Câu hỏi | Chuỗi luật | Diễn giải |
| :--- | :--- | :--- |
| "Vốn điều lệ hiện nay của công ty là bao nhiêu?" | R3 → R4 | Không truy xuất văn bản; đọc dữ kiện được chấp nhận: 13.074.049.490.000 đồng theo Điều lệ 2026, kèm giá trị cũ đã bị thay thế |
| "Ngày 10/6/2015 công ty đổi tên thành gì?" | R7 → R8 → R2 | Qdrant không có đoạn qua cổng; truy xuất lai tìm trang web của KB2 qua thực thể ngày (mục 4.8) |
| "Giá vàng hôm nay là bao nhiêu?" | R7 → R8 → R9 | Cả hai lần đều bị cổng từ chối; tác tử từ chối thay vì đoán |

*Bảng 5.9. Vết xử lý của ba câu hỏi.*

Trên bộ 100 câu của Chương 6 (chạy không LLM), tác tử đi theo các chuỗi luật ở Bảng 5.10.

| Chuỗi luật | Số câu | Nhóm câu hỏi chủ yếu |
| :--- | ---: | :--- |
| R5 → R2 | 51 | 50 câu điều khoản (tài liệu tải lên, KB1) và 1 câu gốc |
| R7 → R2 | 17 | 15 câu gốc; 2 câu ngoài phạm vi bị trả lời nhầm |
| R7 → R8 → R2 | 17 | 15 câu web KB2; 1 câu gốc; 1 câu ngoài phạm vi |
| R7 → R8 → R9 | 13 | 12 câu ngoài phạm vi; 1 câu gốc |
| R3 → R4 | 2 | 2 câu thuộc tính một giá trị |

*Bảng 5.10. Chuỗi luật của tác tử trên 100 câu (trung vị 1,1 giây mỗi câu khi không gọi LLM).*

Cả 15 câu có đáp án chỉ nằm trên web KB2 được trả lời nhờ lần thử lại theo luật R8; đồng thời luật này cũng làm 1 câu ngoài phạm vi tìm được đoạn vượt cổng.

## 5.6. Học chính sách bằng học tăng cường

Việc chọn chiến lược truy xuất được mô hình hóa thành bài toán máy đánh bạc nhiều tay có ngữ cảnh (contextual multi-armed bandit):

- Ngữ cảnh $x$: dạng câu hỏi, có thực thể KB hay không, có số Điều hay không.
- Hành động $a$: một trong ba chiến lược truy xuất `flat_rag`, `graph_rag`, `hybrid_rag`.
- Phần thưởng $r = \mathbb{1}[\text{đạt}] - \lambda t$, với $t$ là độ trễ tính bằng giây và $\lambda = 0{,}02$.

> Công thức 5.1. $a_t = \arg\max_{a} \left[\, \bar{r}_{x,a} + \sqrt{\dfrac{2 \ln(n_x)}{n_{x,a}}} \,\right]$

Công thức 5.1 là quy tắc UCB1 [15], trong đó $\bar{r}_{x,a}$ là phần thưởng trung bình của hành động $a$ trong ngữ cảnh $x$, $n_x$ là số lần gặp ngữ cảnh $x$ và $n_{x,a}$ là số lần đã chọn $a$ trong ngữ cảnh đó. Phần thưởng lấy từ lần chạy thật trên bộ 26 câu gốc, mỗi câu đã được trả lời bằng cả ba chiến lược; UCB1 học qua 200 lượt và được đánh giá theo cách bỏ-một (leave-one-out).

| Chính sách | Phần thưởng trung bình |
| :--- | ---: |
| Luôn dùng vector | 0,595 |
| Luôn dùng đồ thị | 0,458 |
| Luôn dùng truy xuất lai | 0,599 |
| Tác tử luật | 0,618 |
| Bandit UCB1, leave-one-out | 0,432 |
| Cận trên: biết trước nhánh tốt nhất | 0,749 |

*Bảng 5.11. Phần thưởng của các chính sách (26 câu, 200 lượt học).*

Tác tử luật đạt phần thưởng cao nhất trong các chính sách áp dụng được thực tế. Bandit đạt 0,432 do 26 câu chia vào 11 ngữ cảnh, nhiều ngữ cảnh chỉ có 1–2 câu. Câu có thực thể không được lợi rõ từ truy xuất lai (bật R6 cho tỷ lệ đạt 69,2%, tắt R6 cho 73,1%); R6 được giữ trong bảng nhưng tắt mặc định.

## 5.7. Triển khai nhiều mô hình

| Tầng | Đang dùng | Đã đo hoặc dự phòng |
| :--- | :--- | :--- |
| Nhúng | `intfloat/multilingual-e5-small` | E5-Base, BKAI bi-encoder, MiniLM-L12 (Chương 3) |
| Chấm lại | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | Tắt chấm lại (Chương 3) |
| Sinh | Chuỗi dự phòng Groq → Gemini → OpenRouter → DeepSeek → Claude | Ollama cục bộ cho tài liệu mật; trích đoạn không LLM |

*Bảng 5.12. Các mô hình được triển khai.*

Mô hình ở cả ba tầng được chọn bằng cấu hình. Tầng sinh dùng một chuỗi mô hình: mô hình đang lỗi hoặc hết hạn mức bị tạm bỏ qua và yêu cầu chuyển sang mô hình kế tiếp trong chuỗi. Khi không còn mô hình nào dùng được, hoặc bộ kiểm định không xác nhận câu trả lời, hệ thống trả trích đoạn nguyên văn có trích dẫn. Đo trên hệ thống thật, mỗi câu hỏi trung bình dùng 2 lần gọi, khoảng 790 token vào và 70 token ra; việc nạp tài liệu không gọi LLM.

## 5.8. Hạn chế và hướng phát triển

- Tác tử đơn với luật viết tay. Hướng phát triển là hệ đa tác tử (truy xuất, kiểm định, cập nhật KB) giao tiếp qua RabbitMQ, và để chính sách học điều chỉnh độ ưu tiên của R5–R8 khi có đủ phản hồi thật.
- Chưa chạy nhiều bản sao: document-service cần khóa nhiệm vụ nạp theo từng dòng và kho tệp dùng chung; workplace-service cần phát thông báo tới mọi bản sao.
- Bộ đệm chỉ khớp nguyên văn; bộ đệm theo nghĩa cần một ngưỡng tương đồng đủ chặt mà hiện chưa có dữ liệu để đặt.
- Bộ sửa dấu theo danh sách cụm chỉ sửa được lỗi đã gặp.

## 5.9. KẾT LUẬN

Chương đã trình bày luồng hỏi đáp qua các thành phần của hệ thống, trong đó một `chunk_id` xuyên qua PostgreSQL, Qdrant và Neo4j (K1). Quyền được kiểm tra ở cửa vào, tài liệu được lọc ngay trong truy vấn, và phần lớn dịch vụ chạy được nhiều bản sao (K2). Chỉ tài liệu đã được duyệt mới làm căn cứ trả lời; nhãn quản trị quyết định thứ tự ưu tiên, cảnh báo nguồn bên ngoài và nhà cung cấp LLM; hệ thống nhận sáu định dạng tệp và sửa 3.284 lỗi dấu OCR (K3). Tác tử dùng 9 luật lưu trong KB và ghi vết từng quyết định (K4). Bandit UCB1 đạt 0,432 so với 0,618 của tác tử luật trên 26 câu (K5). Tầng sinh dùng chuỗi mô hình lọc theo độ mật và luôn có đường trả trích đoạn (K6).

<!-- PAGEBREAK -->

# CHƯƠNG 6. KẾT QUẢ TRIỂN KHAI VÀ ĐÁNH GIÁ HỆ THỐNG

## 6.1. Môi trường triển khai và dữ liệu

Hệ thống chạy bằng Docker Compose trên một máy cá nhân (Windows 10, Docker Desktop, CPU, không GPU); mười hai container ở Bảng 2.4 khởi động bằng `docker compose up -d`, Ollama không được bật khi đo. Các phép đo chất lượng và độ trễ được thực hiện ngày 28/11/2026 trên dữ liệu thật của đồ án; Bảng 6.1 tóm tắt dữ liệu dùng khi đo.

| Thành phần | Quy mô |
| :--- | :--- |
| Tài liệu tải lên qua giao diện (đã duyệt) | 15: quy chế, chính sách, thỏa ước lao động, hướng dẫn IT (DOCX, Markdown), sổ tay tham khảo, tài liệu marketing và luật bảo vệ người tiêu dùng |
| KB hợp nhất trong Neo4j | 60 tài liệu (52 đang dùng), 1.995 đoạn, 2.723 nút, 10.188 cạnh (Bảng 4.7) |
| Qdrant | Vector 384 chiều của các đoạn tài liệu tải lên |
| Tài khoản | Tài khoản mẫu cho bốn vai trò: một quản trị viên; năm quản lý, mỗi phòng một người (Hành chính – Nhân sự, Tài chính – Kế toán, Kinh doanh, Marketing, Công nghệ thông tin); mỗi nhân viên và nhân viên hỗ trợ IT báo cáo cho quản lý phòng mình |
| LLM | Chuỗi mô hình ở mục 5.7; trong ảnh chụp ngày 28/11, mô hình trả lời là `qwen/qwen3.8-27b` qua Groq |

*Bảng 6.1. Môi trường và dữ liệu khi chụp và đo.*

Giao diện có thanh điều hướng chia ba nhóm Làm việc, Quản trị và Tiện ích; mục quản trị chỉ hiện theo vai trò; chân thanh điều hướng hiện trạng thái dịch vụ AI.

## 6.2. Kết quả chạy các chức năng

### 6.2.1. Đăng nhập và quản lý tài liệu

![Màn hình đăng nhập](assets/ui/01_dang_nhap.png)

*Hình 6.1. Đăng nhập: một khung đăng nhập trên nền ảnh văn phòng làm mờ; tài khoản do quản trị viên cấp; link "Quên mật khẩu?" gửi yêu cầu tới quản trị viên (Hình 6.10). Sau khi đăng nhập mọi vai trò vào trang Tổng quan.*

![Kho tài liệu](assets/ui/02_kho_tai_lieu.png)

*Hình 6.2. Kho tài liệu: loại, quyền truy cập, phiên bản và trạng thái lập chỉ mục.*

![Tải lên tài liệu](assets/ui/03_tai_len.png)

*Hình 6.3. Quản lý tải lên tài liệu mới (PDF, DOCX, XLSX, Markdown, HTML, TXT): người phụ trách là chính quản lý; sau khi quản trị viên duyệt (Hình 5.1), tài liệu được nhúng và đồng bộ sang Qdrant, Neo4j.*

### 6.2.2. Hỏi đáp có trích dẫn

![Hỏi đáp có trích dẫn](assets/ui/07_hoi_dap_trich_dan.png)

*Hình 6.4. "Hội đồng Quản trị gồm bao nhiêu thành viên?" với tài khoản quản trị viên: câu trả lời có số thứ tự nguồn, danh sách trích dẫn bên phải và vết xử lý của tác tử (chỉ quản trị viên thấy).*

![Xem nguồn trên PDF](assets/ui/08_xem_nguon_pdf.png)

*Hình 6.5. Bấm một trích dẫn mở đúng trang PDF gốc, đoạn dẫn chứng được tô sáng theo tọa độ OCR.*

### 6.2.3. Tác tử trả lời từ cơ sở tri thức

![Tác tử trả lời vốn điều lệ](assets/ui/09_tac_tu_von_dieu_le.png)

*Hình 6.6. "Vốn điều lệ hiện nay của công ty là bao nhiêu?": luật R3 nhận ra câu hỏi thuộc tính một giá trị, đọc giá trị đã giải quyết mâu thuẫn trong KB (`kb-attribute`, không qua LLM) và liệt kê các giá trị cũ đã bị thay thế.*

![Trả lời từ trang web KB2](assets/ui/11_tra_loi_kb2.png)

*Hình 6.7. "Ngày 10/6/2015 công ty đổi tên thành gì?": đáp án chỉ có trên trang web "Giới thiệu chung" của KB2; tác tử thử vector rồi truy xuất lai (R7 → R8 → R2).*

![Trích dẫn trang web](assets/ui/12_trich_dan_web.png)

*Hình 6.8. Trích dẫn từ KB2 ghi nguồn "KB2 · Web" và mở trang gốc bằng liên kết.*

### 6.2.4. Từ chối khi không đủ căn cứ

![Từ chối câu hỏi ngoài phạm vi](assets/ui/10_tu_choi.png)

*Hình 6.9. Câu hỏi ngoài phạm vi bị từ chối, không trích dẫn; vết xử lý R7 → R8 → R9.*

### 6.2.5. Tìm kiếm và quản trị

![Tìm kiếm ngữ nghĩa](assets/ui/04_tim_kiem.png)

*Hình 6.10. Tìm kiếm ngữ nghĩa trên kho tài liệu.*

![Quản lý người dùng](assets/ui/05_nguoi_dung.png)

*Hình 6.11. Quản lý người dùng: một yêu cầu đặt lại mật khẩu đang chờ (nút Đặt lại mật khẩu, Từ chối); vai trò, phòng ban và quản lý trực tiếp của từng người (chỉ quản trị viên). Quản lý trực tiếp được chọn trong danh sách quản lý kèm phòng ban, "Chưa có" nghĩa là quản trị viên duyệt đơn nghỉ; đổi quản lý phải xác nhận.*

### 6.2.6. Nghiệp vụ văn phòng

![Tạo đơn nghỉ phép](assets/ui/30_nghi_phep.png)

*Hình 6.12. Nhân viên tạo đơn nghỉ: số dư phép, chọn khoảng ngày trên lịch (ngày đã qua bị khóa), số ngày làm việc được tính không kể thứ Bảy, Chủ nhật.*

![Phê duyệt nghỉ phép](assets/ui/31_phe_duyet.png)

*Hình 6.13. Trang Phê duyệt nghỉ phép của quản lý, tab Lịch sử: chỉ đơn của nhân viên mình quản lý trực tiếp, kèm người xử lý và ghi chú. Menu của quản lý có Tải tài liệu lên nhưng không có Duyệt tài liệu.*

![Yêu cầu IT có AI phân loại](assets/ui/32_yeu_cau_it.png)

*Hình 6.14. Nhân viên tạo yêu cầu IT: AI đề xuất nhóm Phần cứng, mức Khẩn cấp với độ tin cậy 65% (cả phòng không in được); người gửi áp dụng hoặc sửa trước khi gửi.*

![Hàng đợi IT](assets/ui/33_hang_doi_it.png)

*Hình 6.15. Hàng đợi IT: yêu cầu `IT-2026-0006` chờ tiếp nhận; kho tri thức chưa có hướng dẫn VPN nên AI trả danh sách kiểm tra theo nhóm và ghi rõ điều đó.*

## 6.3. Đánh giá đầu–cuối

### 6.3.1. Bộ câu hỏi và cách chấm

| Bộ | Số câu | Nội dung |
| :--- | ---: | :--- |
| Bộ toàn hệ thống | 100 | 26 câu gốc gán nhãn thủ công (18 có đáp án, 8 ngoài phạm vi) và 74 câu sinh từ cấu trúc KB: 30 điều khoản tài liệu tải lên, 20 điều khoản PDF của KB1, 15 mốc thời gian trên web KB2, 2 thuộc tính, 7 ngoài phạm vi |

*Bảng 6.2. Bộ đánh giá.*

Một câu được tính là đạt khi câu trả lời trích đúng đoạn chuẩn (đoạn vàng) và chứa đủ dữ kiện bắt buộc; với câu ngoài phạm vi, câu đạt khi hệ thống từ chối. Mọi lần đo chạy không có LLM, hệ thống trả trích đoạn nguyên văn; các con số phản ánh chất lượng truy xuất, tác tử và chính sách bằng chứng. Các chỉ số xếp hạng MRR và Recall@k được tính theo Công thức 3.6 và 3.7. Tỷ lệ đạt của từng nhóm được so với một ngưỡng sàn; có nhóm dưới sàn thì bản phát hành bị chặn. Chất lượng câu trả lời do LLM viết chưa được đánh giá đầy đủ.

### 6.3.2. Kết quả trên bộ 100 câu

Bảng 6.3 nêu chỉ số của cấu hình đang triển khai là tác tử; so sánh bốn cấu hình theo nhóm câu hỏi ở Bảng 4.18.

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

*Bảng 6.3. Tác tử trên bộ 100 câu (28/11/2026).*

| Nhóm | Đạt | Tỷ lệ | Ngưỡng sàn |
| :--- | ---: | ---: | ---: |
| Điều khoản PDF KB1 | 20/20 | 1,00 | 0,95 |
| Điều khoản tài liệu tải lên | 30/30 | 1,00 | 0,95 |
| 26 câu gốc (có đáp án) | 14/18 | 0,78 | 0,70 |
| Mốc thời gian web KB2 | 15/15 | 1,00 | 0,90 |
| Ngoài phạm vi | 12/15 | 0,80 | 0,80 |
| Thuộc tính một giá trị | 2/2 | 1,00 | 1,00 |
| Toàn bộ | 93/100 | 0,93 | 0,90 |

*Bảng 6.4. Tỷ lệ đạt theo nhóm so với ngưỡng sàn.*

### 6.3.3. Độ trễ

| Phép đo | Trung vị | p95 |
| :--- | ---: | ---: |
| Không LLM, bộ 100 câu | 0,78 s (trung bình) | — |
| Có LLM, người dùng thật, ngày 28/11 (21 câu) | 3,6 s | 5,8 s |

*Bảng 6.5. Độ trễ, so với yêu cầu phi chức năng của dự án: trung vị không quá 5 s, p95 không quá 10 s.*

Phần lớn thời gian là chờ LLM; truy xuất, chấm lại và tác tử tốn dưới 1 giây. Các số đo lấy trên CPU của máy cá nhân.

### 6.3.4. Phân tích bảy câu chưa đạt

| Câu | Nhóm | Lỗi | Nguyên nhân |
| :--- | :--- | :--- | :--- |
| q003 "Số lượng thành viên Ban Kiểm soát …" | Ngoài phạm vi | Trả lời nhầm | Công ty không có Ban Kiểm soát; đoạn Điều 32 "Ủy ban Kiểm toán có từ 02 thành viên trở lên" đúng dạng `count` và vượt cổng |
| q004 "Nghị quyết ĐHĐCĐ thông qua khi đạt tỷ lệ …" | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 36 (Tổng Giám đốc) có "nghị quyết … thông qua" và "1% tổng giá trị tài sản" nên khớp dạng `ratio` |
| q009 "Cổ tức phải thanh toán trong thời hạn …" | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 23 "trong thời hạn hai mươi bốn giờ kể từ ngày cuộc họp ĐHĐCĐ kết thúc" (công bố biên bản) khớp dạng `time` |
| q013 "Công ty có thể mua lại cổ phần …" | Câu gốc | Trích sai đoạn | Đoạn vàng đứng hạng 1 nhưng cửa sổ được chọn là khoản 8 Điều 5 ("Công ty có thể mua cổ phần do chính Công ty đã phát hành…"): đúng chủ đề, thiếu dữ kiện "không quá 10%" |
| q014 "Nhân viên có được chia sẻ mật khẩu …" | Câu gốc | Trích sai đoạn | Khoảng cách từ vựng: tài liệu viết "bí mật chứng thực", E5-Small không nối được hai cách nói |
| q017 "Quy trình xử lý vụ việc gây rối …" | Câu gốc | Từ chối nhầm | Đoạn đúng ở hạng ≤ 10 nhưng điểm cross-encoder dưới cổng |
| q020 "Quy định về bảo mật và quản lý mật khẩu …" | Câu gốc | Trích sai đoạn | Cùng nguyên nhân với q014 |

*Bảng 6.6. Các câu chưa đạt và nguyên nhân.*

Ba câu ngoài phạm vi đều là câu gần chủ đề: đoạn được chọn đúng dạng thông tin (số lượng, tỷ lệ, thời hạn) và cùng từ vựng quản trị công ty, nhưng nói về một đối tượng khác với câu hỏi. Hướng khắc phục là cho bộ kiểm định LLM xét "tài liệu có trả lời đúng câu này không". Hai câu q014, q020 cần mở rộng truy vấn bằng tên gọi khác trong bản thể ("mật khẩu" ↔ "bí mật chứng thực") hoặc mô hình nhúng lớn hơn.

### 6.3.5. Kiểm thử phần mềm

| Thành phần | Công cụ | Số ca | Kết quả |
| :--- | :--- | ---: | :--- |
| api-gateway, platform-common | JUnit 5, Spring Boot Test | 9 | Đạt |
| identity-service | JUnit 5, Spring Boot Test, MockMvc | 33 | Đạt |
| document-service | JUnit 5, Spring Boot Test, MockMvc | 61 | Đạt |
| assistant-service | JUnit 5, Spring Boot Test, MockMvc | 38 | Đạt |
| workplace-service | JUnit 5, Spring Boot Test, MockMvc | 54 | Đạt |
| ai-service | pytest | 338 | Đạt |
| frontend | Vitest, Testing Library | 68 | Đạt |
| Toàn hệ thống | Bộ 100 câu | 100 lượt | Đạt ngưỡng sàn mọi nhóm |

*Bảng 6.7. Kiểm thử tự động trên bản microservice (03/12/2026).*

Kiểm thử của các dịch vụ Java, ai-service và frontend chạy tự động ở mỗi lần đẩy mã; đánh giá toàn hệ thống chạy trước mỗi lần phát hành.

## 6.4. KẾT LUẬN

Hệ thống chạy đầu–cuối trên dữ liệu thật: tài liệu sáu định dạng do quản lý hoặc quản trị viên tải lên phải được quản trị viên duyệt rồi mới vào trợ lý; đơn nghỉ đi đúng tới quản lý trực tiếp, yêu cầu IT được AI đề xuất phân loại và gợi ý cách xử lý; câu trả lời có trích dẫn mở tới đúng vùng trên tệp gốc; dữ kiện có nhiều phiên bản được trả lời từ giá trị đã giải quyết mâu thuẫn; đáp án chỉ có trên web KB2 vẫn tìm được; câu ngoài phạm vi bị từ chối có kiểm soát. Trên 100 câu, tác tử đạt 93%, mọi nhóm qua ngưỡng sàn. Hạn chế còn lại là câu hỏi gần chủ đề (từ chối đúng 80%) và khoảng cách từ vựng của mô hình nhúng nhỏ; bộ đánh giá do nhóm tự gán nhãn và chưa có lượt đo đầy đủ với LLM.

<!-- PAGEBREAK -->

# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## Kết quả đạt được

Đồ án đã xây dựng EAKWP, hệ thống quản lý tri thức doanh nghiệp hỏi đáp có trích dẫn trên tài liệu nội bộ tiếng Việt, gồm api-gateway, bốn dịch vụ Java, một dịch vụ AI và các kho dữ liệu chạy bằng Docker Compose. Bảng KL.1 đối chiếu kết quả với mục tiêu.

| Mục tiêu | Kết quả | Bằng chứng |
| :--- | :--- | :--- |
| Phân tích, thiết kế hệ thống microservice | Bốn dịch vụ Java theo ngữ cảnh nghiệp vụ và một dịch vụ AI, mỗi dịch vụ một cơ sở dữ liệu, sự kiện qua RabbitMQ với outbox; 6 module, 46 chức năng gồm cả nghiệp vụ văn phòng (nghỉ phép theo quản lý trực tiếp, yêu cầu IT có AI hỗ trợ); use case, kịch bản, tuần tự, hoạt động, trạng thái; lớp phân tích, lớp thiết kế; PostgreSQL, Qdrant, Redis, Neo4j | Chương 2, Chương 5 |
| Chọn mô hình học sâu bằng thực nghiệm | 4 mô hình nhúng trên 321 đoạn, 18 câu; E5-Small kết hợp cross-encoder; giữ dấu khi nhúng | Chương 3 |
| Cơ sở tri thức đồ thị và GraphRAG | KB 3 tầng viết bằng Cypher (10 tệp), 60 tài liệu từ PDF, web, tài liệu tải lên; 7 vấn đề tích hợp xử lý bằng luật trong KB; precision trích xuất 0,976; truy xuất lai vector và đồ thị | Chương 4 |
| Tác tử hỏi đáp và vận hành | 9 luật tác tử trong KB; so sánh với học tăng cường; duyệt trước khi nạp (chỉ quản trị viên duyệt, tự duyệt có ghi vết), nhãn, chính sách LLM theo độ mật, một phạm vi hỏi đáp ưu tiên quy định nội bộ, lịch sử, bộ đệm, giám sát, vòng phản hồi | Chương 5 |
| Kiểm chứng | 93/100 câu, p95 5,8 s; 592 ca kiểm thử tự động | Chương 6 |

Bảng KL.1. Đối chiếu mục tiêu và kết quả.

Ba đóng góp chính:

1. Tri thức và luật được lưu như dữ liệu trong KB: bản thể, 9 luật suy diễn và 9 luật tác tử nằm trong Neo4j và được truy vấn bằng Cypher; mỗi kết luận ghi lại luật đã đưa ra nó.
2. Câu trả lời phải có căn cứ, nếu không thì hệ thống từ chối. Chỉ tài liệu đã được duyệt mới làm căn cứ; mỗi đoạn phải đúng dạng thông tin câu hỏi cần và qua cổng điểm; quy định nội bộ đứng trước tài liệu tham khảo; tài liệu mật không rời máy chủ.
3. Các lựa chọn mô hình và chính sách được kiểm chứng bằng số đo, kể cả các phương án bị loại như bỏ dấu khi nhúng hay học tăng cường thay cho luật.

## Hạn chế

- Bộ đánh giá do nhóm tự gán nhãn, chưa có người gán thứ hai; 74/100 câu sinh theo mẫu dễ hơn câu tự nhiên; chưa có lượt đo đầy đủ chất lượng câu trả lời của LLM.
- Từ chối đúng câu ngoài phạm vi mới đạt 80%; mô hình nhúng nhỏ chưa nối được một số cặp đồng nghĩa chuyên ngành.
- Mô hình dùng nguyên trọng số có sẵn, chưa tinh chỉnh trên dữ liệu doanh nghiệp.
- Mỗi dịch vụ đang chạy một bản sao trên một máy; document-service và workplace-service còn hai điều kiện trước khi chạy được nhiều bản sao (mục 5.3.2).
- Tài liệu marketing nội bộ thật chưa có; kho đang dùng tài liệu marketing tham khảo công khai.
- Quyền đọc tài liệu mới xét theo vai trò; giới hạn theo phòng ban (tài liệu riêng của một phòng) chưa có. Phòng ban hiện là thuộc tính hồ sơ, chưa có danh mục phòng ban với trưởng phòng.

## Hướng phát triển

1. Thu thập dữ liệu đánh giá từ người dùng thật qua vòng phản hồi có người duyệt (mục 5.4.4) để mở rộng bộ câu kiểm thử, rồi tinh chỉnh mô hình nhúng bằng InfoNCE trên các cặp đã duyệt và học chính sách tác tử từ dữ liệu đó.
2. Kiểm định theo câu hỏi: để bộ kiểm định LLM quyết định tài liệu có trả lời đúng câu hỏi hay không, nhằm từ chối các câu gần chủ đề; mở rộng truy vấn bằng các tên gọi khác trong bản thể.
3. Mở rộng ngang: khóa nhiệm vụ nạp theo dòng, kho tệp dùng chung, phát thông báo tới mọi bản sao; chạy nhiều bản sao của các dịch vụ sau bộ cân bằng tải.
4. Hệ đa tác tử: tách tác tử truy xuất, kiểm định và cập nhật KB, giao tiếp qua RabbitMQ.
5. Tổ chức theo phòng ban: danh mục phòng ban có trưởng phòng, quản lý trực tiếp mặc định là trưởng phòng; nhãn quyền đọc theo phòng ban được lọc ngay trong truy vấn Qdrant và Neo4j như nhãn vai trò hiện nay.

<!-- PAGEBREAK -->

# TÀI LIỆU THAM KHẢO

[1] G. Booch, J. Rumbaugh, and I. Jacobson, *The Unified Modeling Language User Guide*, 2nd ed. Boston, MA, USA: Addison-Wesley, 2005.

[2] C. Richardson, *Microservices Patterns: With Examples in Java*. Shelter Island, NY, USA: Manning Publications, 2018.

[3] M. Kleppmann, *Designing Data-Intensive Applications*. Sebastopol, CA, USA: O'Reilly Media, 2017.

[4] Y. A. Malkov and D. A. Yashunin, "Efficient and robust approximate nearest neighbor search using hierarchical navigable small world graphs," *IEEE Trans. Pattern Anal. Mach. Intell.*, vol. 42, no. 4, pp. 824–836, 2020.

[5] N. Francis et al., "Cypher: An evolving query language for property graphs," in *Proc. 2018 Int. Conf. Management of Data (SIGMOD)*, Houston, TX, USA, 2018, pp. 1433–1445.

[6] C. D. Manning, P. Raghavan, and H. Schütze, *Introduction to Information Retrieval*. Cambridge, U.K.: Cambridge University Press, 2008.

[7] A. Vaswani et al., "Attention is all you need," in *Advances in Neural Information Processing Systems 30 (NIPS 2017)*, Long Beach, CA, USA, 2017, pp. 5998–6008.

[8] J. Devlin, M.-W. Chang, K. Lee, and K. Toutanova, "BERT: Pre-training of deep bidirectional transformers for language understanding," in *Proc. NAACL-HLT 2019*, Minneapolis, MN, USA, 2019, pp. 4171–4186.

[9] N. Reimers and I. Gurevych, "Sentence-BERT: Sentence embeddings using Siamese BERT-networks," in *Proc. EMNLP-IJCNLP 2019*, Hong Kong, China, 2019, pp. 3982–3992.

[10] L. Wang, N. Yang, X. Huang, L. Yang, R. Majumder, and F. Wei, "Multilingual E5 text embeddings: A technical report," arXiv:2402.05672, 2024.

[11] R. Nogueira and K. Cho, "Passage re-ranking with BERT," arXiv:1901.04085, 2019.

[12] P. Lewis et al., "Retrieval-augmented generation for knowledge-intensive NLP tasks," in *Advances in Neural Information Processing Systems 33 (NeurIPS 2020)*, 2020, pp. 9459–9474.

[13] S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed. Hoboken, NJ, USA: Pearson, 2020.

[14] A. Hogan et al., "Knowledge graphs," *ACM Computing Surveys*, vol. 54, no. 4, Art. no. 71, 2021.

[15] P. Auer, N. Cesa-Bianchi, and P. Fischer, "Finite-time analysis of the multiarmed bandit problem," *Machine Learning*, vol. 47, no. 2–3, pp. 235–256, 2002.
