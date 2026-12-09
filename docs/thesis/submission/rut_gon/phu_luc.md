# PHỤ LỤC

Phụ lục gồm các biểu đồ và bảng chi tiết bổ sung cho chính văn: Phụ lục A cho phần phân tích ở Chương 2 (yêu cầu phi chức năng, triển khai, use case chi tiết, kịch bản, biểu đồ tuần tự, hoạt động, trạng thái và lớp phân tích của bốn chức năng chính còn lại), Phụ lục B cho phần thiết kế ở Chương 2 (tầng, lớp thực thể và sơ đồ thực thể – quan hệ của từng dịch vụ, ràng buộc dữ liệu, API), Phụ lục C cho Chương 4 (vị trí lưu trữ và mã nối với KB, các tệp Cypher, đồ thị minh họa, mã luồng RAG, ví dụ hợp nhất mờ và mâu thuẫn vốn điều lệ), Phụ lục D cho Chương 5 và 6 (đọc tệp không phải PDF, trang giám sát AI, hàng đợi đề xuất, các câu chưa đạt, kiểm thử tự động, ảnh màn hình bổ sung). Mọi biểu đồ UML được vẽ bằng Visual Paradigm; tệp dự án nằm trong thư mục `assets/vp` của mã nguồn đồ án.

## A. BỔ SUNG CHO PHẦN PHÂN TÍCH

### A.1. Yêu cầu phi chức năng

| Nhóm | Yêu cầu | Cách đáp ứng |
| :--- | :--- | :--- |
| Bảo mật | Chỉ người đã xác thực được gọi API; mật khẩu không lưu dạng rõ; khóa tài khoản hay đổi vai trò có hiệu lực ngay | JWT ký HMAC, hạn 1 giờ; mật khẩu băm BCrypt, mật khẩu tạm phải đổi ở lần đăng nhập đầu; api-gateway hỏi identity-service trước mỗi yêu cầu có token (mục 2.3.3) |
| Bảo mật | Quên mật khẩu không làm lộ email; dịch vụ nội bộ không bị gọi từ ngoài | Trang “Quên mật khẩu” luôn trả cùng một câu, tối đa 3 yêu cầu/giờ; chỉ frontend và api-gateway mở cổng, đường dẫn nội bộ đòi hỏi `X-Internal-Token` |
| Phân quyền dữ liệu | Không lộ tài liệu ngoài quyền, kể cả qua câu trả lời AI | Vai trò của người hỏi đi kèm yêu cầu; Qdrant và Neo4j lọc theo vai trò được đọc ngay trong truy vấn |
| An toàn AI | Chống chèn lệnh; tài liệu mật không rời công ty | Đoạn trích được rào trong thẻ `<tai_lieu>`; nhà cung cấp LLM được chọn theo độ mật tài liệu (Chương 5) |
| Đáp ứng, tin cậy | Tải lên không làm treo giao diện; không mất tác vụ hay sự kiện khi dịch vụ khởi động lại | Trả `202 Accepted` kèm mã nhiệm vụ; nhiệm vụ nạp lưu bền trong cơ sở dữ liệu, sự kiện đi qua bảng outbox (mục 2.3.3) |
| Chống lạm dụng | Một người không chiếm hết tài nguyên AI; tránh tệp và câu hỏi bất thường | 30 yêu cầu/phút/người đếm bằng Redis, vượt trả `429`; sáu định dạng tệp, tối đa 25 MB, kiểm tra byte đầu tệp; câu hỏi tối đa 2.000 ký tự |
| Kịp thời, đồng thời | Người liên quan biết ngay khi có việc; hai người không cùng quyết định một đơn | Thông báo được lưu và đẩy qua WebSocket; khóa lạc quan trên đơn nghỉ và yêu cầu IT, người đến sau nhận `409` |
| Truy vết | Biết ai hỏi gì, câu trả lời dựa vào đâu | Nhật ký AI (dữ liệu cá nhân trong câu hỏi được che); câu trả lời lưu kèm trích dẫn; mã `X-Request-Id` xuyên qua mọi dịch vụ |
| Triển khai | Dựng lại được trên máy khác | `docker compose up -d`; lược đồ mỗi cơ sở dữ liệu do Flyway quản lý |

*Bảng A.1. Yêu cầu phi chức năng và cách đáp ứng.*

### A.2. Container và triển khai

| Container | Công nghệ | Cổng | Dữ liệu sở hữu | Vai trò |
| :--- | :--- | :--- | :--- | :--- |
| `frontend` | React 19, TypeScript, Nginx | 3000 (mở) | — | Giao diện; chuyển `/api`, `/ws` tới gateway |
| `api-gateway` | Spring Cloud Gateway 2026.0, Spring Boot 4.2 | 8080 (mở) | — | Định tuyến, kiểm tra tài khoản, `X-Request-Id` |
| `identity-service` | Spring Boot 4.1, Java 17 | 8081 | `identity_db` | Đăng nhập, JWT, tài khoản, hồ sơ |
| `document-service` | Spring Boot 4.1 | 8082 | `document_db`, kho tệp gốc | Tài liệu, phiên bản, duyệt, nạp |
| `assistant-service` | Spring Boot 4.1 | 8083 | `assistant_db`, Redis | Hỏi đáp, tìm kiếm, lịch sử, nhật ký AI |
| `workplace-service` | Spring Boot 4.1 | 8084 | `workplace_db` | Văn phòng, thông báo qua WebSocket |
| `ai-service` | FastAPI, Python 3.11 | 8001 | Qdrant, Neo4j, mô hình nhúng | Trích xuất, nhúng, truy xuất, Agent |
| `postgres` | PostgreSQL 15 | 5432 | Bốn cơ sở dữ liệu | — |
| `redis` | Redis 7 | 6379 | Bộ đếm tần suất, bộ đệm câu trả lời | — |
| `rabbitmq` | RabbitMQ 4.4 | 5672 | Exchange `enterprise.events` | Chuyển sự kiện |
| `qdrant` | Qdrant 1.19 | 6333 | Collection `enterprise_documents` | Tìm kiếm vector |
| `neo4j` | Neo4j 5.26 Community | 7687 | Đồ thị tri thức (Chương 4) | Truy vấn đồ thị |
| `ollama` | Ollama 0.12 (tùy chọn) | 11434 | Mô hình chạy cục bộ | LLM cho tài liệu mật |

*Bảng A.2. Các container, dữ liệu sở hữu và vai trò.*

api-gateway dùng Spring Boot 4.2 vì Spring Cloud Gateway 2026.0 đòi hỏi bản này; các dịch vụ khác giữ 4.1. Chỉ frontend và api-gateway mở cổng ra ngoài; các dịch vụ còn lại chỉ nghe trong mạng Docker hoặc trên `127.0.0.1`. Ollama chỉ chạy khi bật profile `local-llm`.

### A.3. Phân rã module và chức năng

![Sơ đồ phân rã chức năng {xoay}](assets/vp/H2_2_phan_ra_chuc_nang.png)

*Hình A.1. Phân rã hệ thống EAKWP thành 6 module và 47 chức năng.*

### A.4. Use case chi tiết theo module

#### M1. Xác thực và quản lý người dùng

![Use case M1](assets/vp/H2_4_uc_xac_thuc_nguoi_dung.png)

*Hình A.2. Use case của module Xác thực và quản lý người dùng.*

Use case Đăng nhập kiểm tra email, mật khẩu và trạng thái tài khoản rồi cấp JWT có vai trò; hệ thống nội bộ không có tự đăng ký. Quên mật khẩu và Đổi mật khẩu mở rộng Đăng nhập: yêu cầu quên mật khẩu được quản trị viên xác minh rồi đặt lại hoặc từ chối, người còn mật khẩu tạm phải đổi mật khẩu trước khi dùng hệ thống. Người dùng chỉ tự sửa số điện thoại trong hồ sơ; quản trị viên quản lý tài khoản (email thuộc tên miền công ty) và gán quản lý trực tiếp, không cho tạo vòng lặp quản lý.

#### M2. Quản lý tài liệu

![Use case M2 {h=7.8}](assets/vp/H2_5_uc_quan_ly_tai_lieu.png)

*Hình A.3. Use case tra cứu và vòng đời tài liệu.*

![Use case M2 quản trị tài liệu](assets/vp/H2_5b_uc_quan_tri_tai_lieu.png)

*Hình A.4. Use case duyệt, gắn nhãn và hiệu lực tài liệu.*

Mọi vai trò xem danh sách, chi tiết, đoạn trích và tệp gốc của tài liệu mình được đọc (Hình A.3). Quản lý và quản trị viên tải lên tài liệu mới hoặc phiên bản mới; chỉ quản trị viên duyệt hoặc từ chối phiên bản (từ chối phải ghi lý do), gắn nhãn mức ràng buộc, độ mật, người phụ trách, hạn rà soát, và ngừng hoặc khôi phục hiệu lực (Hình A.4). Phiên bản chờ duyệt chưa được trợ lý dùng; ngừng hiệu lực gỡ tài liệu khỏi Qdrant và Neo4j nhưng giữ hồ sơ và tệp gốc để tra cứu.

#### M3. Nạp và xử lý tài liệu

![Use case M3 {h=5.4}](assets/vp/H2_6_uc_nap_tai_lieu.png)

*Hình A.5. Use case của module Nạp và xử lý tài liệu.*

Nạp tài liệu chạy bất đồng bộ qua năm bước: đọc tệp và OCR trang quét, chia đoạn theo Chương/Điều, lưu `document_chunks`, nhúng và ghi kho vector cùng đồ thị, rồi đánh dấu `INGESTED`; phiên bản chưa duyệt dừng sau bước thứ ba. Giao diện theo dõi trạng thái theo mã nhiệm vụ; phiên bản `FAILED` được thử lại, phiên bản hiện hành được nạp lại khi đổi bộ chia đoạn.

#### M4. Hỏi đáp và tìm kiếm

![Use case M4](assets/vp/H2_7_uc_hoi_dap_tim_kiem.png)

*Hình A.6. Use case của module Hỏi đáp và tìm kiếm.*

Hỏi đáp trả lời có số trích dẫn trỏ tới đoạn và trang; tìm kiếm ngữ nghĩa trả các đoạn gần nghĩa nhất kèm điểm. Cả hai dùng chung giới hạn tần suất, lọc theo quyền và nhật ký; phiên hội thoại lưu phía máy chủ và người dùng đánh giá được từng câu trả lời.

#### M5. Giám sát và quản trị tri thức

Trên Hình 2.1, module này gồm ba use case: Giám sát truy vấn AI, Quản trị cơ sở tri thức đồ thị (trong đó có chạy bộ đánh giá truy xuất với bốn cấu hình) và Duyệt câu hỏi đề xuất do người dùng đánh giá tốt. Chúng không thuộc năm chức năng chính nên không vẽ biểu đồ riêng.

#### M6. Nghiệp vụ văn phòng

![Use case M6](assets/vp/H2_8b_uc_van_phong.png)

*Hình A.7. Use case module Nghiệp vụ văn phòng.*

Người dùng gửi đơn nghỉ phép (chỉ đếm ngày làm việc, phép năm mặc định 12 ngày, phần vượt số dư là nghỉ không lương), xem số dư và hủy đơn còn chờ; quản lý trực tiếp duyệt hoặc từ chối, không ai tự duyệt đơn của mình. Người dùng gửi yêu cầu IT kèm tệp đến 10 MB và được AI đề xuất nhóm, mức ưu tiên; Hỗ trợ IT tiếp nhận, xử lý với gợi ý các bước từ kho tri thức; người gửi xác nhận đóng hoặc mở lại. Thông báo được đẩy qua WebSocket; quản lý xem thống kê nghỉ phép và yêu cầu IT của nhân viên mình.

### A.5. Use case chi tiết và kịch bản của hai chức năng chính còn lại

#### Đăng nhập

![Use case chi tiết đăng nhập](assets/vp/UC_dang_nhap.png)

*Hình A.8. Biểu đồ use case chi tiết chức năng đăng nhập.*

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng |
| Tiền điều kiện | Có tài khoản do quản trị viên cấp, chưa đăng nhập |
| Hậu điều kiện | Trình duyệt giữ JWT hạn 1 giờ, mở trang Tổng quan (mọi vai trò); tải lại trang thì ở nguyên trang đang xem |
| Luồng chuẩn | 1. Nhập email, mật khẩu.<br>2. `POST /api/auth/login` qua gateway tới identity-service.<br>3. `AuthService` tìm người dùng theo email.<br>4. So khớp BCrypt.<br>5. Kiểm tra tài khoản còn hoạt động.<br>6. `JwtService` sinh JWT.<br>7. Trả `token`, `role`, `fullName`, `mustChangePassword`.<br>8. Giao diện lưu phiên và mở trang Tổng quan, không quay lại trang của phiên trước (phiên đó có thể thuộc vai trò khác). |
| Ngoại lệ | 3a/4a. Sai email hoặc mật khẩu: `401` “Email hoặc mật khẩu không đúng.”<br>5a. Tài khoản bị khóa: `403` “Tài khoản đã bị khóa.”<br>8a. `mustChangePassword = true`: chuyển tới trang đổi mật khẩu; mọi API khác trả `403 PASSWORD_CHANGE_REQUIRED`.<br>8b. Token hết hạn hoặc cấp trước lần đổi mật khẩu gần nhất: `401`, về trang đăng nhập.<br>Quên mật khẩu: bấm “Quên mật khẩu?”, gửi email (`POST /api/auth/forgot-password`, luôn `202`); quản trị viên xác minh và cấp mật khẩu tạm, người dùng đăng nhập theo nhánh 8a. |

*Bảng A.3. Kịch bản chức năng đăng nhập.*

#### Gửi và xử lý yêu cầu IT

![Use case chi tiết yêu cầu IT](assets/vp/UC_yeu_cau_it.png)

*Hình A.9. Biểu đồ use case chi tiết chức năng yêu cầu IT.*

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng (gửi); Hỗ trợ IT (xử lý); Dịch vụ AI |
| Tiền điều kiện | Đăng nhập |
| Hậu điều kiện | Yêu cầu có mã `IT-<năm>-<số>`, đi qua `OPEN → IN_PROGRESS → RESOLVED → CLOSED`; mỗi bước ghi `approvals` và báo người liên quan |
| Luồng chuẩn | 1. Mở Yêu cầu IT, tab Tạo yêu cầu; nhập tiêu đề, mô tả, có thể đính kèm tệp.<br>2. Bấm Phân tích bằng AI: `POST /api/it-requests/classify-preview`; ai-service chấm theo từ khóa, độ tin cậy dưới 0,6 thì hỏi LLM; trả nhóm, mức ưu tiên, độ tin cậy.<br>3. Người gửi áp dụng hoặc sửa đề xuất, bấm Gửi (`POST /api/it-requests`); đề xuất của AI được lưu kèm để đo độ chính xác.<br>4. Lưu yêu cầu `OPEN`, báo nhóm Hỗ trợ IT.<br>5. Hỗ trợ IT bấm Tiếp nhận (`PATCH .../assign`): `IN_PROGRESS`, người gửi được báo.<br>6. Bấm Gợi ý xử lý: Agent hỏi đáp tìm các bước trong kho tri thức, có trích dẫn.<br>7. Ghi cách xử lý, bấm Xử lý xong (`.../resolve`): `RESOLVED`, người gửi được báo.<br>8. Người gửi xác nhận đóng (`CLOSED`) hoặc mở lại (`REOPENED`). |
| Ngoại lệ | 2a. AI không phản hồi: trả `UNCLASSIFIED`, người gửi tự chọn.<br>3a. Thiếu tiêu đề, mô tả hoặc nhóm sai: `400`.<br>3b. Tệp đính kèm quá 10 MB: yêu cầu vẫn được tạo, giao diện báo chưa tải được tệp.<br>5a. Yêu cầu đã có người khác nhận: `409`.<br>6a. Kho tri thức không có nội dung phù hợp: danh sách kiểm tra theo nhóm, ghi rõ không có trích dẫn.<br>7a. Người xử lý không phải người đã nhận: `403`. |

*Bảng A.4. Kịch bản chức năng yêu cầu IT.*

### A.6. Biểu đồ lớp phân tích của hai chức năng chính còn lại

Ở chức năng đăng nhập, `LoginPage` có ô nhập email, mật khẩu và ghi chú khi quên mật khẩu (`inEmail`, `inPassword`, `inNote`); tài khoản còn mật khẩu tạm được chuyển sang `ChangePasswordForm`. Đăng nhập, tạo và kiểm tra token, kiểm tra mật khẩu và đổi mật khẩu là phương thức của `User`; yêu cầu khi quên mật khẩu là `PasswordResetRequest.request()`.

![Biểu đồ lớp phân tích của chức năng Đăng nhập](assets/vp/PT_5_bce_dang_nhap.png)

*Hình A.10. Biểu đồ lớp phân tích chức năng đăng nhập.*

Ở chức năng yêu cầu IT, người dùng tạo và theo dõi yêu cầu ở `TicketsPage`, nơi AI đề xuất nhóm và mức ưu tiên (`outClassification`); nhân viên hỗ trợ IT tiếp nhận, phân loại lại, giải quyết và đóng yêu cầu ở `TicketQueuePage`. Các phương thức về yêu cầu nằm ở `Ticket`; mỗi quyết định được ghi bằng `Approval.record()` và báo bằng `Notification.notifyUser()`.

![Biểu đồ lớp phân tích của chức năng Gửi và xử lý yêu cầu IT](assets/vp/PT_7_bce_yeu_cau_it.png)

*Hình A.11. Biểu đồ lớp phân tích chức năng yêu cầu IT.*

### A.7. Biểu đồ hoạt động và biểu đồ trạng thái của hai chức năng chính còn lại

#### Đăng nhập

![Hoạt động đăng nhập](assets/vp/HD_dang_nhap.png)

*Hình A.12. Biểu đồ hoạt động chức năng đăng nhập.*

#### Gửi và xử lý yêu cầu IT

![Hoạt động yêu cầu IT](assets/vp/HD_yeu_cau_it.png)

*Hình A.13. Biểu đồ hoạt động chức năng yêu cầu IT.*

Đề xuất của AI chỉ là gợi ý: người gửi quyết định nhóm và mức ưu tiên cuối cùng, đề xuất được lưu kèm yêu cầu để đo độ chính xác.

Yêu cầu IT (Hình A.14) có vòng mở lại: yêu cầu đã xử lý hoặc đã đóng được người gửi mở lại thì quay về hàng đợi.

![Trạng thái yêu cầu IT](assets/vp/TT_yeu_cau_it.png)

*Hình A.14. Biểu đồ trạng thái của yêu cầu IT (`it_tickets`).*

### A.8. Biểu đồ tuần tự của hai chức năng chính còn lại

#### Đăng nhập

![Tuần tự đăng nhập](assets/vp/H2_9_tuan_tu_dang_nhap.png)

*Hình A.15. Biểu đồ tuần tự chức năng đăng nhập.*

#### Gửi và xử lý yêu cầu IT

![Tuần tự gửi yêu cầu IT](assets/vp/SQ_yeu_cau_it_gui.png)

*Hình A.16. Biểu đồ tuần tự chức năng yêu cầu IT (1): gửi yêu cầu.*

![Tuần tự xử lý yêu cầu IT {xoay}](assets/vp/SQ_yeu_cau_it_xu_ly.png)

*Hình A.17. Biểu đồ tuần tự chức năng yêu cầu IT (2): xử lý.*

## B. BỔ SUNG CHO PHẦN THIẾT KẾ

### B.1. Tầng, lớp và phụ thuộc

| Tầng | Lớp (dịch vụ Java / ai-service) | Phương thức chính | Phụ thuộc được phép |
| :--- | :--- | :--- | :--- |
| 1. Trình bày | `LoginPage`, `ChatPage`, `SearchPage`, `DocumentsPage`, `UploadPage`, `UsersPage`, `LeavePage`, `ApprovalsPage`, `TicketsPage`, `TicketQueuePage` (React) | `chatApi.ask`, `documentsApi.*`, `leaveApi.*`, `ticketsApi.*` | Chỉ REST và WebSocket qua api-gateway |
| 2. API | api-gateway; `AuthController`, `UserController`, `DocumentController`, `AiGatewayController`, `LeaveController`, `TicketController`, `NotificationController` / router `chat`, `search`, `extract`, `ingest`, `tickets`, `knowledge_graph` | `login`, `upload`, `setCurrent`, `chat`, `approve`, `assign` / `ask_document_question`, `ingest_chunks`, `classify` | Tầng 3; quyền qua cấu hình bảo mật, `X-Internal-Token` |
| 3. Nghiệp vụ | `AuthService`, `UserService`, `DocumentService`, `DocumentReviewService`, `IngestionQueue`, `IngestionService`, `AiGatewayService`, `LeaveService`, `TicketService`, `NotificationService` / `RuleBasedAgent`, `RAGService`, `answer_policy`, `tickets` | `upload`, `approve`, `process`, `chat`, `create`, `approversOf` / `ask`, `retrieve_hits`, `classify`, `suggest` | Tầng 4 |
| 4. Truy cập dữ liệu, tích hợp | `*Repository`, `AiParseClient`, `AiIngestClient`, `AiGatewayClient`, `AiRateLimiter`, `PdfProcessor`, `EventPublisher`, `OutboxRelay`, `UserDirectorySync` / `VectorRetriever`, `EmbeddingService`, `RerankerService`, `QdrantService`, `Neo4jStore`, `llm_client` | `parse`, `ingest`, `allow`, `publish` / `search`, `rerank`, `graph_candidates`, `chat_completion` | Tầng 5 |
| 5. Lưu trữ | PostgreSQL (4 CSDL), Redis, RabbitMQ, kho tệp / Qdrant, Neo4j, API LLM | JPA, `INCR`, AMQP / HTTP, Bolt + Cypher, HTTPS | Không phụ thuộc ngược |

*Bảng B.1. Tầng, lớp, phương thức chính và phụ thuộc được phép.*

### B.2. Biểu đồ lớp thiết kế bổ sung

Hình B.1 là phần còn lại của chức năng hỏi đáp (mục 2.5.3): `ChatPage` gọi `ChatHistoryController` để xem, xóa phiên và đánh giá câu trả lời, dùng `ChatSessionRepository` và `ChatMessageRepository`; `CitationModal` lấy trang có tô sáng từ `DocumentController.chunkHighlightedPdf` của document-service, dùng repository của tài liệu và phiên bản.

![Biểu đồ lớp thiết kế lịch sử hỏi đáp và trích dẫn](assets/vp/TK2_6_lop_backend_lich_su_hoi_dap.png)

*Hình B.1. Biểu đồ lớp thiết kế lịch sử hỏi đáp và trích dẫn.*

Hình B.2 là phần duyệt của chức năng tải lên, nạp và duyệt tài liệu (mục 2.5.3): `ReviewQueuePage` và `GovernancePanel` gọi `DocumentReviewController` để xem hàng chờ, phê duyệt hoặc từ chối một phiên bản. Phê duyệt gửi nhiệm vụ vào hàng đợi nạp, nên controller cũng phụ thuộc đủ bốn repository và hai client gọi ai-service như Hình 2.20.

![Biểu đồ lớp thiết kế duyệt tài liệu {xoay}](assets/vp/TK2_3_lop_backend_duyet_tai_lieu.png)

*Hình B.2. Biểu đồ lớp thiết kế duyệt tài liệu.*

Ở chức năng đăng nhập (Hình B.3), `LoginPage` gọi `AuthController` để đăng nhập và gửi yêu cầu cấp lại mật khẩu, `ChangePasswordForm` gọi `MeController.changePassword`. Các controller dùng `UserRepository` để tìm và lưu người dùng, `PasswordResetRequestRepository` để giới hạn số yêu cầu (`countByUserIdAndRequestedAtAfter`) và tìm yêu cầu đang chờ; việc so mật khẩu, cấp token và kiểm tra mật khẩu mới nằm ở `AuthService`, `JwtService`, `ProfileService` và `PasswordPolicy`.

![Biểu đồ lớp thiết kế đăng nhập](assets/vp/TK2_5_lop_backend_dang_nhap.png)

*Hình B.3. Biểu đồ lớp thiết kế chức năng đăng nhập.*

Ở chức năng yêu cầu IT (Hình B.4), `TicketsPage` và `TicketQueuePage` gửi yêu cầu tới `TicketController`. Controller dùng `TicketAttachmentStore` để lưu và mở tệp đính kèm, `AiGatewayClient` để gọi ai-service đề xuất nhóm, mức ưu tiên (`/api/v1/tickets/classify`) và gợi ý cách xử lý (`/api/v1/tickets/suggest`), cùng bốn repository của yêu cầu, quyết định, thông báo và người dùng. Quy tắc `readable` (chỉ người gửi và bộ phận IT xem yêu cầu) và `requireHandler` (chỉ bộ phận IT xử lý) nằm ở `TicketService`.

![Biểu đồ lớp thiết kế yêu cầu IT](assets/vp/TK2_9_lop_backend_yeu_cau_it.png)

*Hình B.4. Biểu đồ lớp thiết kế chức năng yêu cầu IT.*

### B.3. Truy vết từ chức năng sang thiết kế

Bảng B.2 và Bảng B.3 nối năm chức năng chính với các lớp trên biểu đồ lớp phân tích và biểu đồ lớp thiết kế, API và dữ liệu; các service mà controller gọi tới ở Bảng B.4 đến Bảng B.6.

| Chức năng | Lớp phân tích (biên; thực thể) | Lớp thiết kế (giao diện → controller → truy cập dữ liệu → thực thể) | API | Dữ liệu |
| :--- | :--- | :--- | :--- | :--- |
| Hỏi đáp có trích dẫn | `ChatPage`, `CitationModal`; `User`, `ChatSession`, `ChatMessage`, `ChatCitation`, `DocumentChunk`, `Claim`, `AgentRule`, `AiAuditLog` | `ChatPage` → `AiGatewayController` → `AiRateLimiter`, `AiAnswerCache`, `AiGatewayClient` (gọi `chat.py` của ai-service) và repository nhật ký, phiên, tin nhắn, trích dẫn → lớp thực thể JPA tương ứng (Hình 2.19); lịch sử và trang trích dẫn qua `ChatHistoryController`, `DocumentController` (Hình B.1) | `POST /api/ai/chat` → `/api/v1/chat/ask` | `chat_sessions`, `chat_messages`, `chat_citations`, `ai_audit_logs`; Qdrant, Neo4j |
| Tải lên, nạp và duyệt tài liệu | `UploadPage`, `ReviewQueuePage`, `GovernancePanel`; `Document`, `DocumentVersion`, `DocumentChunk`, `IngestionTask` | `UploadPage` → `DocumentController`, `IngestionController`; `ReviewQueuePage`, `GovernancePanel` → `DocumentReviewController`; các controller → bốn repository tài liệu, `AiParseClient`, `AiIngestClient` (gọi `extract.py`, `ingest.py`) → lớp thực thể JPA tương ứng (Hình 2.20, Hình B.2) | `POST /api/documents/upload`; `POST /versions/{id}/approve`, `/reject`; `GET /api/ai/status/{taskId}` | `documents`, `document_versions`, `ingestion_tasks`, `document_chunks`; Qdrant, Neo4j |
| Gửi và duyệt đơn nghỉ phép | `LeavePage`, `ApprovalsPage`; `User`, `LeaveRequest`, `Approval`, `Notification` | `LeavePage`, `ApprovalsPage` → `LeaveController` → repository đơn nghỉ, quyết định, thông báo, người dùng → lớp thực thể JPA tương ứng (Hình 2.21) | `POST /api/leave-requests`; `PATCH /{id}/approve`, `/reject`, `/cancel` | `leave_requests`, `approvals`, `notifications`, `user_directory` |

*Bảng B.2. Truy vết ba chức năng của Chương 2.*

| Chức năng | Lớp phân tích (biên; thực thể) | Lớp thiết kế (giao diện → controller → truy cập dữ liệu → thực thể) | API | Dữ liệu |
| :--- | :--- | :--- | :--- | :--- |
| Đăng nhập | `LoginPage`, `ChangePasswordForm`; `User`, `PasswordResetRequest` | `LoginPage` → `AuthController`; `ChangePasswordForm` → `MeController`; hai controller → `UserRepository`, `PasswordResetRequestRepository` → `User`, `PasswordResetRequest` (Hình B.3) | `POST /api/auth/login`, `/forgot-password`; `PATCH /api/me/password` | `users`, `password_reset_requests` |
| Gửi và xử lý yêu cầu IT | `TicketsPage`, `TicketQueuePage`; `User`, `Ticket`, `Approval`, `Notification` | `TicketsPage`, `TicketQueuePage` → `TicketController` → repository yêu cầu, quyết định, thông báo, người dùng, `TicketAttachmentStore`, `AiGatewayClient` (gọi `tickets.py`) → lớp thực thể JPA tương ứng (Hình B.4) | `POST /api/it-requests`, `/classify-preview`; `PATCH /{id}/assign`, `/resolve`, `/close`, `/reopen` | `it_tickets`, `approvals`, `notifications` |

*Bảng B.3. Truy vết hai chức năng ở Phụ lục A.*

Bảng B.4 đến Bảng B.6 nối từng phương thức trên biểu đồ lớp phân tích của ba chức năng chính (Hình 2.8 đến Hình 2.10) với lớp và đường gọi hiện thực nó.

| Lớp trên Hình 2.8 | Phương thức | Hiện thực trong mã |
| :--- | :--- | :--- |
| `ChatMessage` | `ask` | `AiGatewayController.chat` → `ChatHistoryService.ask` → `AiGatewayService.chat`: `sanitize`, rồi `forward` (`AiRateLimiter.allow`, `AiAnswerCache.get`, gọi `/api/v1/chat/ask`, `AiAnswerCache.put`) |
| | `contextOf`; `feedback` | `ChatHistoryService.contextOf`; `ChatHistoryController.feedback` → `ChatHistoryService.feedback` |
| `ChatSession` | `mySessions`; `session` | `ChatHistoryService.mySessions`; `ChatHistoryService.session` |
| `DocumentChunk` | `retrieve_hits` | `RAGService.retrieve_hits` → `VectorRetriever.search` (Qdrant), `graph_service.graph_search` (Neo4j); `RAGService.ask` → `answer_policy.select_evidence` → `llm_client.chat_completion` |
| | `renderChunkPdf` | `DocumentController.chunkHighlightedPdf` → `DocumentService.renderChunkPdf` |
| `AgentRule` | `select_agent_rule` | `RuleBasedAgent.ask` → `rules.match` → `Neo4jStore.select_agent_rule` |
| `Claim` | `attribute_values` | `KBAttributeTool.__call__` → `Neo4jStore.attribute_values` |
| `AiAuditLog` | `audit` | `AiGatewayService.audit` cho mọi kết quả (`OK`, `RATE_LIMITED`, `ERROR`) |
| `ChatPage`, `CitationModal` | thành phần `in`/`out`/`sub` | `pages/ChatPage.tsx`; `components/citations/CitationList.tsx` |

*Bảng B.4. Truy vết chức năng hỏi đáp.*

| Lớp trên Hình 2.9 | Phương thức | Hiện thực trong mã |
| :--- | :--- | :--- |
| `Document` | `upload` | `DocumentController.upload` → `DocumentService.upload`: tài liệu, phiên bản 1 và nhiệm vụ nạp trong một giao dịch |
| `DocumentVersion` | `store` | `DocumentService.store` → `DocumentFormats.checkHeader` (đuôi tệp, byte đầu, kích thước) |
| | `uploadVersion`; `retry` | `DocumentService.uploadVersion` (sau `requireMayAddVersion`); `DocumentService.retry` |
| | `pending`; `approve`; `reject` | `DocumentReviewService.pending`; `DocumentReviewController.approve` → `DocumentReviewService.approve`; `DocumentReviewService.reject`, rồi `tellUploader` |
| | `markCurrent` | `IngestionService.markCurrent` |
| `IngestionTask` | `status` | `IngestionController.status` → `DocumentService.status` |
| | `submit`; `sweep` | `IngestionQueue.submit`; `IngestionQueue.sweep` (mỗi phút nộp lại nhiệm vụ `PROCESSING` chưa có worker giữ) |
| | `process`; `publish` | `IngestionService.process` → `AiParseClient.parse` (`POST /api/v1/extract`); `IngestionService.publish` → `AiIngestClient.ingest` (`POST /api/v1/ingest`) |
| `DocumentChunk` | `buildAiChunks`; `dropSupersededVectors` | `IngestionService.buildAiChunks`; `IngestionService.dropSupersededVectors` → `AiIngestClient.deleteVersionVectors` |
| `UploadPage`, `ReviewQueuePage`, `GovernancePanel` | thành phần `in`/`out`/`sub` | `pages/UploadPage.tsx`; `pages/ReviewQueuePage.tsx`; `components/documents/GovernancePanel.tsx` |

*Bảng B.5. Truy vết chức năng nạp tài liệu.*

| Lớp trên Hình 2.10 | Phương thức | Hiện thực trong mã |
| :--- | :--- | :--- |
| `LeaveRequest` | `list`; `balance` | `LeaveController.list` → `LeaveService.list` (`mine = true`: đơn của tôi; `false`: đơn chờ duyệt); `LeaveService.balance` → `balanceOf` → `LeaveRequestRepository.sumDays` |
| | `countWorkingDays`; `overlaps` | `LeaveService.countWorkingDays` (bỏ thứ Bảy, Chủ nhật); `LeaveRequestRepository.overlaps` |
| | `create`; `cancel` | `LeaveController.create` → `LeaveService.create`; `LeaveService.cancel` → `requirePending`, `ApprovalLog.record` |
| | `approve`; `reject` | `LeaveController.approve`, `reject` → `LeaveService.decide` → `requirePending`, `ApprovalLog.record`, `NotificationService.notifyUser` |
| `User` | `canDecide`; `approversOf` | `LeaveService.canDecide`, qua `mayDecide` (khác người gửi, là ADMIN hoặc quản lý trực tiếp); `NotificationService.approversOf` |
| `Approval` | `record`; `history` | `ApprovalLog.record`; `LeaveService.history` → `ApprovalLog.history` |
| `Notification` | `notifyUser` | `NotificationService.notifyUser` |
| `LeavePage`, `ApprovalsPage` | thành phần `in`/`out`/`sub` | `pages/LeavePage.tsx`; `pages/ApprovalsPage.tsx` |

*Bảng B.6. Truy vết chức năng nghỉ phép.*

### B.4. Sơ đồ thực thể – quan hệ của từng dịch vụ

Sơ đồ của từng dịch vụ (Hình B.5 đến Hình B.8) hiện đủ cột và kiểu, kể cả hai bảng `outbox_events` và `processed_events` có ở mọi cơ sở dữ liệu. Công cụ vẽ chỉ có kiểu JDBC chung nên `uuid` hiện thành `char(36)`, `boolean` thành `bit`, `text` thành `clob`. Trong `workplace_db`, `approvals` ghi quyết định của cả hai loại yêu cầu: `request_type` cho biết `request_id` là đơn nghỉ (`LEAVE`) hay yêu cầu IT (`IT`), nên cột này không có khóa ngoại.

![ERD identity_db {h=7.8}](assets/vp/ERD_identity.png)

*Hình B.5. Sơ đồ thực thể – quan hệ của `identity_db`.*

![ERD document_db {h=11}](assets/vp/ERD_document.png)

*Hình B.6. Sơ đồ thực thể – quan hệ của `document_db`.*

![ERD assistant_db {h=8.1}](assets/vp/ERD_assistant.png)

*Hình B.7. Sơ đồ thực thể – quan hệ của `assistant_db`.*

![ERD workplace_db](assets/vp/ERD_workplace.png)

*Hình B.8. Sơ đồ thực thể – quan hệ của `workplace_db`.*

### B.5. Ràng buộc, miền giá trị và cấu trúc dữ liệu NoSQL

#### Ràng buộc và miền giá trị

| Bảng | Ràng buộc | Miền giá trị và ý nghĩa |
| :--- | :--- | :--- |
| `users` | `email` UNIQUE, thuộc tên miền công ty | `password` là băm BCrypt; `role` ∈ {EMPLOYEE, MANAGER, IT_SUPPORT, ADMIN}; `active = false` là bị khóa; token cấp trước `password_changed_at` bị từ chối |
| `password_reset_requests` | FK → `users` CASCADE | `status` ∈ {PENDING, DONE, REJECTED} |
| `documents` | `document_code` UNIQUE; `CHECK` ba nhãn | `id` cũng là mã tài liệu ở Qdrant và Neo4j; `lifecycle_status` ∈ {ACTIVE, RETIRED} |
| `document_versions` | FK → `documents` | `status` ∈ {PROCESSING, INGESTED, FAILED}; `review_status` ∈ {PENDING_REVIEW, APPROVED, REJECTED}; `file_hash` là SHA-256 |
| `document_chunks`, `ingestion_tasks` | `chunk_id` UNIQUE; FK → phiên bản | `chunk_id` dùng chung ở ba kho; `section_path` ví dụ “Chương IV > Điều 16”; `kind` ∈ {PROCESS, REINDEX, PUBLISH}, `step` từ 0 đến 5 |
| `ai_audit_logs` | — | `action` ∈ {CHAT, SEARCH}; `status` ∈ {OK, ERROR, RATE_LIMITED}; câu hỏi đã che dữ liệu cá nhân |
| `chat_messages`, `chat_citations`, `qa_suggestions` | FK CASCADE; `message_id` của đề xuất UNIQUE | `status` ∈ {ANSWERED, REFUSED}; `feedback` ∈ {−1, 1}; trích dẫn lưu đoạn như lúc trả lời |
| `leave_requests` | `CHECK end_date ≥ start_date`, `total_days > 0`, `0 ≤ unpaid_days ≤ total_days` | `status` ∈ {PENDING, APPROVED, REJECTED, CANCELLED}; `version` chống hai người quyết định cùng lúc |
| `it_tickets` | `ticket_code` UNIQUE; `CHECK` mức ưu tiên, trạng thái | Mã `IT-<năm>-<số>` lấy từ sequence; `ai_*` giữ đề xuất của AI để so với lựa chọn cuối |

*Bảng B.7. Ràng buộc và miền giá trị của các bảng.*

#### Cấu trúc dữ liệu trong Qdrant, Redis và Neo4j

| Trường payload | Nguồn | Dùng để |
| :--- | :--- | :--- |
| `chunk_id`, `content` | `document_chunks` | Trả về đoạn, nối lại PostgreSQL |
| `document_id`, `document_code`, `title`, `document_type` | `documents` | Lọc theo tài liệu, hiển thị nguồn |
| `version_id`, `version_number` | `document_versions` | Xóa vector của một phiên bản |
| `allowed_roles`, `authority`, `domain`, `sensitivity` | `documents` | Lọc quyền, ưu tiên nội bộ, chọn nhà cung cấp LLM |
| `file_format`, `page_start`, `page_end`, `chunk_index`, `section_path` | `document_versions`, `document_chunks` | Trích dẫn theo trang (PDF) hoặc theo mục (định dạng khác) |

*Bảng B.8. Payload của một điểm trong Qdrant.*

![Cấu trúc Qdrant và Redis](assets/vp/CSDL_qdrant_redis.png)

*Hình B.9. Cấu trúc dữ liệu trong Qdrant và Redis.*

Redis giữ ba loại khóa. `ai:rate:{email}:{phút}` đếm số yêu cầu của một người trong một phút và tự hết hạn sau hai phút. `ai:answers:{sha256}` lưu câu trả lời trong 24 giờ; giá trị băm được tính từ phiên bản chỉ mục, vai trò, câu hỏi đã chuẩn hóa và phạm vi tài liệu. `ai:answers:version` là số phiên bản chỉ mục, tăng lên mỗi khi có sự kiện `document.index-changed`.

Lược đồ đồ thị của Neo4j (các loại nút, quan hệ và ba tầng dữ liệu, bản thể, luật) được trình bày ở mục 4.4.2.

### B.6. API công khai

| Nhóm | Phương thức và đường dẫn | Dịch vụ | Quyền |
| :--- | :--- | :--- | :--- |
| Xác thực | `POST /api/auth/login`; `POST /api/auth/forgot-password` | identity | Công khai (quên mật khẩu: luôn `202`, 3 lần/giờ) |
| Tài khoản của tôi | `GET`, `PATCH /api/me`; `PATCH /api/me/password` | identity | Đăng nhập (cả khi còn mật khẩu tạm) |
| Người dùng | `GET`, `POST /api/users`; `PATCH /api/users/{id}`, `/{id}/role`, `/{id}/manager`, `/{id}/status`, `/{id}/email`; `POST /{id}/reset-password`; `GET /api/users/password-reset-requests`, `POST .../{id}/reject` | identity | ADMIN |
| Tài liệu | `GET /api/documents`, `/{id}`, `/{id}/versions`, `/{id}/chunks`, `/{id}/file`, `.../highlighted` | document | Đăng nhập, lọc `allowed_roles` |
| | `POST /api/documents/upload`, `/{id}/versions` | document | MANAGER (phiên bản mới: tài liệu mình phụ trách), ADMIN |
| | `POST /versions/{id}/retry`, `/reindex`, `/highlights`; `PATCH /versions/{id}/current`; `DELETE /api/documents` | document | ADMIN |
| Quản trị tài liệu | `GET /api/documents/reviews/pending`; `POST /versions/{id}/approve`, `/reject` | document | ADMIN |
| | `PATCH /api/documents/{id}/labels`; `POST /{id}/retire`, `/restore` | document | ADMIN |
| Tiến trình nạp | `GET /api/ai/status/{taskId}` | document | Đăng nhập |

*Bảng B.9. API công khai qua api-gateway (1): identity-service và document-service.*

| Nhóm | Phương thức và đường dẫn | Dịch vụ | Quyền |
| :--- | :--- | :--- | :--- |
| AI | `POST /api/ai/chat`, `/api/ai/search`; `GET /api/ai/scopes`, `/api/ai/health` | assistant | Đăng nhập, 30 lần/phút |
| | `GET /api/ai/audit`, `/api/ai/monitoring` | assistant | ADMIN |
| Lịch sử | `GET`, `DELETE /api/chat/sessions[/{id}]`; `POST /api/chat/messages/{id}/feedback` | assistant | Chủ hội thoại |
| Đề xuất | `GET /api/knowledge/suggestions`; `POST /{id}/accept`, `/reject`; `GET /export` | assistant | MANAGER, ADMIN |
| Nghỉ phép | `GET`, `POST /api/leave-requests`; `GET /balance`, `/{id}/history`; `PATCH /{id}/cancel` | workplace | Đăng nhập (đơn của mình) |
| | `PATCH /api/leave-requests/{id}/approve`, `/reject` | workplace | MANAGER (quản lý trực tiếp), ADMIN |
| Yêu cầu IT | `GET`, `POST /api/it-requests`; `POST /classify-preview`, `/{id}/attachment`; `PATCH /{id}/close`, `/reopen`; `GET /{id}/history` | workplace | Đăng nhập (yêu cầu của mình) |
| | `PATCH /api/it-requests/{id}/assign`, `/resolve`, `/classify`; `GET /{id}/suggestions` | workplace | IT_SUPPORT, ADMIN |
| Thông báo, thống kê | `GET /api/notifications`, `PATCH /{id}/read`, `/read-all`, WebSocket `/ws/notifications`; `GET /api/reports/summary` | workplace | Đăng nhập; MANAGER, ADMIN |

*Bảng B.10. API công khai qua api-gateway (2): assistant-service và workplace-service.*

### B.7. Bố cục giao diện

Giao diện là ứng dụng trang đơn viết bằng React, gồm thanh điều hướng bên trái theo vai trò, thanh tiêu đề, vùng nội dung và thanh trạng thái dịch vụ AI (Hình B.10). Mọi vai trò có Tổng quan, Trợ lý AI, Tìm kiếm, Kho tài liệu, Nghỉ phép, Yêu cầu IT và Hồ sơ; Quản lý có thêm Tải tài liệu, Phê duyệt nghỉ phép, Đề xuất và Thống kê; Hỗ trợ IT có Hàng đợi IT; Quản trị viên có thêm Duyệt tài liệu, Người dùng và Giám sát AI. Màn hình của năm chức năng chính được trình bày ở mục 6.4.

![Bố cục chung {h=9}](assets/ui/06_tong_quan.png)

*Hình B.10. Bố cục chung của giao diện.*

Quyền theo vai trò của giao diện được khai báo một lần (`ROLE_RULES` trong `permissions.ts`) và dùng chung cho bộ định tuyến, thanh điều hướng và các nút; dịch vụ phía sau vẫn kiểm tra vai trò ở mỗi yêu cầu.

### B.8. Đối chiếu biểu đồ với mã nguồn

Bảng B.11 là kết quả đối chiếu các biểu đồ với mã nguồn nộp kèm đồ án bằng `verify_diagrams.py`.

| Biểu đồ | Đối chiếu với | Số mục | Lệch |
| :--- | :--- | ---: | ---: |
| Lớp phân tích: màn hình, thuộc tính, phương thức | Tệp React; trường JPA, thuộc tính Neo4j; phương thức Java, Python | 214 | 0 |
| Lớp phân tích: quan hệ giữa lớp thực thể | Trường, quan hệ Neo4j; biểu đồ lớp thực thể toàn hệ thống | 70 | 0 |
| Biểu đồ gói | Tuyến api-gateway, client REST, hàng đợi, import | 18 | 0 |
| Kiến trúc phân tầng (Hình 2.3) | Lớp Java, mô-đun Python | 50 | 0 |
| Tuần tự (8 biểu đồ) | Phương thức của lớp nhận thông điệp | 27 | 0 |
| Trạng thái | Hằng trạng thái trong mã | 18 | 0 |
| Thực thể – quan hệ | Bảng, cột sau các migration Flyway | 200 | 0 |
| Bảng truy vết 2.5, 2.7, 2.9 | Phương thức trên đường gọi | 66 | 0 |
| Lớp thiết kế (8 biểu đồ) | Thẻ JSX, kiểu TypeScript; trường, kiểu cha, thực thể của repository, đường dẫn trong mã | 208 | 0 |

*Bảng B.11. Kết quả đối chiếu biểu đồ với mã nguồn.*

## C. BỔ SUNG CHO CHƯƠNG 4

### C.1. Vị trí lưu trữ và mã nối ai-service với KB

Về vị trí vật lý, KB là cơ sở dữ liệu `neo4j` trong container `neo4j` (ảnh `neo4j:5.26.32-community`), dữ liệu nằm ở Docker volume `neo4j_data`; ai-service kết nối qua Bolt theo các biến `NEO4J_URI` (`bolt://neo4j:7687` trong Docker Compose), `NEO4J_USER`, `NEO4J_PASSWORD`, `NEO4J_DATABASE`. Mười tệp Cypher nằm ở `ai-service/app/knowledge_graph/cypher/`, bản xuất tự chứa ở `ai-service/data/kb/kb_export.cypher`. Ba hình mã dưới đây là chỗ nối giữa ai-service và KB: mỗi khối `// :name …` trong tệp Cypher thành một truy vấn có tên, và một driver Bolt dùng chung chạy các truy vấn đó.

```src
ai-service/app/knowledge_graph/cypher_loader.py:43-51 | @lru_cache(maxsize=1)
```

*Hình C.1. Nạp các truy vấn có tên từ tệp Cypher.*

`schema.py` gọi hàm này một lần: `QUERIES = load_queries()`.

```src
ai-service/app/knowledge_graph/store.py:9-38 | class Neo4jStore:
```

*Hình C.2. Lớp Neo4jStore dùng chung một driver Bolt.*

```src
ai-service/app/knowledge_graph/service.py:30-48 | def get_store() -> Neo4jStore:
```

*Hình C.3. Hàm get_store() tạo driver từ cấu hình.*

### C.2. Các tệp Cypher, kiểu cạnh và truy vấn suy diễn

| Tệp | Nội dung |
| :--- | :--- |
| `00_ontology` | Bản thể: 6 lớp thực thể, 50 khái niệm, 144 tên gọi khác, 2 thuộc tính đơn trị, 4 loại nguồn, 12 phương pháp trích xuất |
| `01_schema` | Ràng buộc duy nhất; chỉ mục toàn văn có gấp dấu; chỉ mục vector 384 chiều |
| `02_ingest` | Ghi Document, Chunk, Entity và các cạnh; lan truyền sang KB đã gộp |
| `03_merge_and_resolve`, `04_update` | Gộp KB, tên đồng nghĩa; bản hiện hành, thay thế, nối phiên bản, xóa |
| `05_retrieval` | Truy xuất cho RAG, tra dữ kiện, đếm tài liệu được đọc |
| `06_quality`, `07_explore` | Chỉ số đánh giá KB; truy vấn minh họa |
| `08_rules` | 11 luật suy diễn: 5 luật mâu thuẫn, luật độ tin cậy dữ kiện, hợp nhất mờ, trùng lặp, chuỗi phiên bản, 2 luật văn bản sửa đổi; 9 luật Agent |
| `09_inference` | Suy diễn: độ tin cậy nguồn, trùng lặp, phiên bản, hợp nhất thực thể, mâu thuẫn, chọn luật Agent |

*Bảng C.1. Các tệp Cypher của KB.*

| Cạnh | Ý nghĩa |
| :--- | :--- |
| `HAS_DOCUMENT`, `HAS_CHUNK`, `MERGED_INTO` | Cấu trúc chứa; nguồn gốc của kho hợp nhất |
| `MENTIONS {confidence, method}`, `APPLIES_TO` | Đoạn nhắc thực thể kèm độ tin cậy; thực thể là chủ đề của mục |
| `REFERENCES`, `RELATES_TO {weight, confidence}` | Điều khoản dẫn chiếu điều khoản; hai thực thể cùng xuất hiện |
| `SAME_AS`, `POSSIBLY_SAME_AS {score, membership}` | Hợp nhất thực thể mờ |
| `NEW_VERSION_OF`, `DUPLICATE_OF`, `SIMILAR_TO {overlap}` | Phiên bản, trùng lặp, gần trùng |
| `ASSERTS`, `CONFLICTS_WITH {reason}` | Dữ kiện và mâu thuẫn; `reason` là mã của luật đã quyết định |
| `ALIAS_OF`, `INSTANCE_OF`, `REALIZES`, `DESCRIBES`, `OF_ATTRIBUTE`, `FROM_SOURCE`, `UPDATED` | Nối dữ liệu với bản thể và nhật ký |

*Bảng C.2. Các kiểu cạnh chính.*

| Truy vấn suy diễn | Đọc | Ghi |
| :--- | :--- | :--- |
| `INFER_SOURCE_TRUST` | `SourceType.trust`, `default_roles` | `Document.source_trust`, `allowed_roles` |
| `INFER_DUPLICATES` | Độ chồng lấp; luật `DUP_trung_lap` | `DUPLICATE_OF`, `SIMILAR_TO` |
| `INFER_SERIES` | Tiêu đề, ngày hiệu lực; luật `VS_chuoi_phien_ban` | `NEW_VERSION_OF`, `is_current` |
| `INFER_ENTITY_RESOLUTION` | Tên thực thể; luật `ER_hop_nhat_mo` | `SAME_AS`, `POSSIBLY_SAME_AS` |
| `INFER_CLAIM_FEATURES`, `INFER_CONFLICTS` | `ExtractionMethod`, các luật mâu thuẫn theo ưu tiên | `Claim.confidence`, `status`, `CONFLICTS_WITH {reason}` |
| `SELECT_AGENT_RULE` | `AgentRule`, quan sát của Agent | Luật được kích hoạt |

*Bảng C.3. Các truy vấn suy diễn.*

### C.3. Đồ thị minh họa trong Neo4j Browser

Các hình dưới được chụp từ Neo4j Browser trên KB thật: bản thể lớp chức danh, KB2 dựng từ trang web công khai, các cạnh trùng lặp và phiên bản trên KB hợp nhất, và các thực thể đã hợp nhất cùng nguồn của chúng.

![Bản thể lớp chức danh](assets/neo4j/neo4j_g10_ban_the.png)

*Hình C.4. Bản thể lớp chức danh.*

![KB2 từ trang web công khai](assets/neo4j/neo4j_g8_kb2_web.png)

*Hình C.5. KB2 từ trang web công khai.*

Hình C.6 cho thấy các cạnh `DUPLICATE_OF`, `SIMILAR_TO` và `NEW_VERSION_OF` trên KB hợp nhất (53 nút, 71 cạnh).

![Trùng lặp và phiên bản trên toàn KB](assets/neo4j/neo4j_g5_phien_ban.png)

*Hình C.6. Trùng lặp và phiên bản trên toàn KB.*

Hình C.7 cho thấy các thực thể đã hợp nhất bằng `SAME_AS`, `POSSIBLY_SAME_AS` cùng đoạn và tài liệu nguồn (93 nút, 133 cạnh).

![Hợp nhất thực thể nối các nguồn](assets/neo4j/neo4j_g7_hop_nhat_thuc_the.png)

*Hình C.7. Thực thể đã hợp nhất và nguồn.*

### C.4. Mã luồng RAG nối KB

Truy vấn `GRAPH_CANDIDATES` áp dụng các kết quả xử lý tích hợp ngay trong điều kiện lọc (Hình C.8).

```src
ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:16-29 | // :name GRAPH_CANDIDATES
```

*Hình C.8. Điều kiện lọc của GRAPH_CANDIDATES.*

Phía Python, luồng này (Hình 4.12) nằm trong hai hàm: `RAGService.retrieve_hits` gọi Qdrant và KB rồi trộn, `graph_search` gom tên thực thể và gọi `GRAPH_CANDIDATES`. Năm đoạn đầu của Qdrant (`GRAPH_EXPAND_SEEDS`) làm hạt giống để đồ thị đi thêm một đến hai bước nhảy; cả hai phía nhận cùng bộ lọc quyền.

```src
ai-service/app/rag_service.py:204-274 fold 223-243 | with timer.step("embed"):
```

*Hình C.9. Hàm retrieve_hits: truy xuất và trộn kết quả.*

Trong Hình C.9, khối tìm thêm trong tài liệu nội bộ được thu gọn.

```src
ai-service/app/knowledge_graph/service.py:296-330 fold 302-312 | names = {entity["name"]
```

*Hình C.10. Hàm graph_search gom thực thể rồi gọi GRAPH_CANDIDATES.*

Trong Hình C.10, khối so tên thực thể với câu hỏi được thu gọn.

### C.5. Ví dụ hợp nhất mờ và mâu thuẫn vốn điều lệ

Hai bảng dưới đây là số liệu chi tiết của mục 4.5.5 và 4.5.6.

| Quan hệ | $s$ | $\mu$ | Thực thể A | Thực thể B |
| :--- | ---: | ---: | :--- | :--- |
| `SAME_AS` | 0,954 | 1 | Vẫn điều lệ, cổ phần, các loại chứng khoán khác | Vôn điều lệ, cô phân, các loại chứng khoán khác |
| `SAME_AS` | 0,924 | 1 | Ngưửi nhụ trách quản trị Công ty và Thư ký Công ty | Người phụ trách quản trị Công ty và Thư ký Công ty |
| `POSSIBLY_SAME_AS` | 0,934 | 1 → chờ duyệt | Quy trình xử lý vụ việc chưa xác định người vi phạm | … đã xác định … |
| `POSSIBLY_SAME_AS` | 0,877 | 0,83 | Bộ luật Lao động | Luật Lao Động |
| `POSSIBLY_SAME_AS` | 0,821 | 0,44 | Quyền và nghĩa vụ của HĐQT | Quyền và nghĩa vụ của thành viên HĐQT |

*Bảng C.4. Ví dụ hợp nhất mờ, đo trước bước sửa dấu.*

| Ngày hiệu lực | Nguồn | Vốn điều lệ (đồng) | Trạng thái | Luật |
| :--- | :--- | ---: | :--- | :--- |
| (không có) | Trang web “Giới thiệu chung” | 28.500.000.000 | superseded | R2 |
| 12/06/2012 | Phụ lục lần 1.2 | 5.025.000.000.000 | superseded | R2 |
| 27/06/2014 | Phụ lục lần 6 | 5.313.263.220.000 | superseded | R2 |
| 28/08/2019 | Phụ lục lần 8.1 | 7.229.246.040.000 | superseded | R2 |
| 05/09/2024 | Phụ lục lần 5.1 | 7.355.531.790.000 | superseded | R2 (cờ lệch) |
| 2025 | Điều lệ 2025 | 10.623.648.220.000 | superseded | R1 |
| 2026 | Điều lệ 2026 | 13.074.049.490.000 | accepted | |

*Bảng C.5. Một phần các khẳng định về vốn điều lệ và kết quả.*

## D. BỔ SUNG CHO CHƯƠNG 5 VÀ CHƯƠNG 6

### D.1. Quản trị tài liệu và vận hành AI

| Định dạng | Cách đọc | Vị trí ghi trong trích dẫn |
| :--- | :--- | :--- |
| DOCX | XML trong gói zip; cấp tiêu đề lấy từ style `Heading N` hoặc đoạn ngắn in đậm; bảng thành dòng “cột: giá trị” | “Tệp DOCX” và đường dẫn mục |
| XLSX | Mỗi sheet một trang; dòng đầu là tên cột | “Sheet N” |
| Markdown, HTML | Tiêu đề `#`, `<h1>`–`<h6>` thành mục; bỏ script, style | “Tệp MD/HTML” và đường dẫn mục |
| TXT | Nhận UTF-8 và cp1258, chuẩn hóa NFC; từ chối tệp chứa byte nhị phân | “Tệp TXT” |

*Bảng D.1. Đọc tài liệu không phải PDF.*

![Trang Giám sát AI {h=8.6}](assets/ui/17_giam_sat_ai.png)

*Hình D.1. Trang Giám sát AI của quản trị viên.*

![Hàng đợi đề xuất từ người dùng {h=8.6}](assets/ui/16_hang_doi_goi_y.png)

*Hình D.2. Hàng đợi đề xuất câu hỏi kiểm thử.*

### D.2. Đánh giá đầu–cuối và kiểm thử

| Câu | Nhóm | Lỗi | Nguyên nhân |
| :--- | :--- | :--- | :--- |
| q003 “Số lượng thành viên Ban Kiểm soát …” | Ngoài phạm vi | Trả lời nhầm | Công ty không có Ban Kiểm soát; đoạn Điều 32 “Ủy ban Kiểm toán có từ 02 thành viên trở lên” đúng dạng `count` và vượt cổng |
| q004 “Nghị quyết ĐHĐCĐ thông qua khi đạt tỷ lệ …” | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 36 (Tổng Giám đốc) có “nghị quyết … thông qua” và “1% tổng giá trị tài sản” nên khớp dạng `ratio` |
| q009 “Cổ tức phải thanh toán trong thời hạn …” | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 23 “trong thời hạn hai mươi bốn giờ kể từ ngày cuộc họp ĐHĐCĐ kết thúc” (công bố biên bản) khớp dạng `time` |
| q013 “Công ty có thể mua lại cổ phần …” | Câu gốc | Trích sai đoạn | Đoạn vàng đứng hạng 1 nhưng cửa sổ được chọn là khoản 8 Điều 5 (“Công ty có thể mua cổ phần do chính Công ty đã phát hành…”): đúng chủ đề, thiếu dữ kiện “không quá 10%” |
| q014 “Nhân viên có được chia sẻ mật khẩu …” | Câu gốc | Trích sai đoạn | Khoảng cách từ vựng: tài liệu viết “bí mật chứng thực”, E5-Small không nối được hai cách nói |
| q017 “Quy trình xử lý vụ việc gây rối …” | Câu gốc | Từ chối nhầm | Đoạn đúng ở hạng ≤ 10 nhưng điểm cross-encoder dưới cổng |
| q020 “Quy định về bảo mật và quản lý mật khẩu …” | Câu gốc | Trích sai đoạn | Cùng nguyên nhân với q014 |

*Bảng D.2. Các câu chưa đạt và nguyên nhân.*

| Thành phần | Công cụ | Số ca | Kết quả |
| :--- | :--- | ---: | :--- |
| api-gateway, platform-common | JUnit 5, Spring Boot Test | 12 | Đạt |
| identity-service | JUnit 5, Spring Boot Test, MockMvc | 36 | Đạt |
| document-service | JUnit 5, Spring Boot Test, MockMvc | 71 | Đạt |
| assistant-service | JUnit 5, Spring Boot Test, MockMvc | 40 | Đạt |
| workplace-service | JUnit 5, Spring Boot Test, MockMvc | 54 | Đạt |
| ai-service | pytest | 357 | Đạt |
| frontend | Vitest, Testing Library | 70 | Đạt |
| Toàn hệ thống | Bộ 100 câu | 100 lượt | Đạt ngưỡng sàn mọi nhóm |

*Bảng D.3. Kiểm thử tự động theo thành phần.*

### D.3. Ảnh màn hình bổ sung

![Màn hình đăng nhập {h=7.6}](assets/ui/01_dang_nhap.png)

*Hình D.3. Giao diện đăng nhập.*

![Phê duyệt nghỉ phép {h=7.6}](assets/ui/31_phe_duyet.png)

*Hình D.4. Phê duyệt nghỉ phép của quản lý.*

![Hàng đợi IT {h=7.6}](assets/ui/33_hang_doi_it.png)

*Hình D.5. Hàng đợi yêu cầu IT.*
