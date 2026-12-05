# CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG EAKWP THEO KIẾN TRÚC MICROSERVICE

Chương này phân tích yêu cầu và thiết kế EAKWP bằng UML. Trước hết chương xác định tác nhân, yêu cầu và kiến trúc microservice của hệ thống; tiếp đó mô hình hóa chức năng bằng biểu đồ use case; ba chức năng chính (Hỏi đáp có trích dẫn; Tải lên, nạp và duyệt tài liệu; Gửi và duyệt đơn nghỉ phép) được trình bày đủ từ kịch bản, biểu đồ tuần tự, hoạt động, trạng thái tới biểu đồ lớp phân tích, biểu đồ lớp thiết kế chi tiết và bảng truy vết tới mã nguồn; sau cùng là lớp thực thể toàn hệ thống, cơ sở dữ liệu, API và giao diện. Hai chức năng chính còn lại và các biểu đồ của từng dịch vụ được đặt ở Phụ lục A và B.

## 2.1. Vấn đề đặt ra và phạm vi giải quyết

EAKWP (Enterprise AI Knowledge Workspace Platform) là trợ lý tri thức nội bộ của doanh nghiệp. Nhân viên đặt câu hỏi bằng tiếng Việt; hệ thống trả lời dựa trên tài liệu của công ty và chỉ ra đúng đoạn, đúng trang làm căn cứ. Chương này phân tích yêu cầu và thiết kế hệ thống theo UML [@uml], xoay quanh sáu vấn đề ở Bảng 2.1.

| Mã | Vấn đề | Mục giải quyết |
| :--- | :--- | :--- |
| P1 | Chia hệ thống thành những dịch vụ nào, các dịch vụ trao đổi với nhau ra sao? | 2.3 |
| P2 | Ai dùng hệ thống, mỗi vai trò làm được gì, chức năng thuộc module nào? | 2.2, 2.4; Phụ lục A.3–A.4 |
| P3 | Luồng chuẩn và luồng ngoại lệ của từng chức năng chính? | 2.6–2.8; Phụ lục A.5 |
| P4 | Các lớp và dịch vụ phối hợp theo trình tự nào; tác vụ chạy lâu được xử lý thế nào? | 2.5–2.9; Phụ lục A.6–A.8 |
| P5 | Dữ liệu nghiệp vụ, vector và đồ thị lưu ở đâu; giữ nhất quán giữa các kho bằng cách nào? | 2.10 |
| P6 | Mỗi dịch vụ công bố API nào, ai được gọi, lỗi trả về theo quy ước nào? | 2.11 |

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

Quyền đọc tài liệu đi theo quan hệ kế thừa của tác nhân: mỗi tài liệu có danh sách vai trò được đọc, và một vai trò đọc được tài liệu dành cho chính nó và cho mọi vai trò nó kế thừa. Tài liệu dành cho Nhân viên vì vậy mở cho mọi tài khoản; tài liệu dành cho Quản lý mở cho Quản lý và Quản trị viên nhưng không mở cho Hỗ trợ IT. Quy tắc này được tính ở một chỗ, dùng chung cho danh sách tài liệu và hỏi đáp.

Mỗi người có tối đa một quản lý trực tiếp, là người duyệt đơn nghỉ của họ. Người chưa có quản lý, hoặc có quản lý đã bị khóa hay bị đổi vai trò, được quản trị viên duyệt; quản lý của đội khác không bao giờ duyệt thay.

### 2.2.2. Yêu cầu chức năng

Yêu cầu chức năng được gom thành sáu module với 47 chức năng (sơ đồ phân rã ở Hình A.2, Phụ lục A.3).

1. M1. Xác thực và người dùng: đăng nhập, hồ sơ cá nhân, đổi mật khẩu, gửi yêu cầu khi quên mật khẩu; quản trị viên cấp và quản lý tài khoản, gán quản lý trực tiếp. Hệ thống nội bộ không có tự đăng ký. Sau khi đăng nhập, mọi vai trò vào trang Tổng quan; tải lại trang thì giữ nguyên trang đang xem.
2. M2. Quản lý tài liệu: xem, lọc, tải lên, tạo phiên bản, đặt hiện hành, xóa; gắn nhãn, duyệt phiên bản, ngừng hiệu lực tài liệu. Quản lý và quản trị viên tải lên; chỉ quản trị viên duyệt.
3. M3. Nạp và xử lý tài liệu: đưa tệp qua năm bước để thành tri thức truy xuất được; theo dõi tiến trình, thử lại, nạp lại.
4. M4. Hỏi đáp và tìm kiếm: hỏi đáp có trích dẫn trên mọi tài liệu được phép đọc, quy định nội bộ được ưu tiên và nguồn bên ngoài có cảnh báo; tìm kiếm ngữ nghĩa, xem bằng chứng trên tệp gốc, lịch sử hội thoại; quản trị viên xem vết xử lý của tác tử.
5. M5. Giám sát và tri thức: trạng thái dịch vụ AI, nhật ký và giám sát truy vấn, quản trị cơ sở tri thức đồ thị, đánh giá truy xuất, duyệt đề xuất câu hỏi kiểm thử.
6. M6. Nghiệp vụ văn phòng: đơn nghỉ phép do quản lý trực tiếp duyệt; yêu cầu hỗ trợ IT được AI đề xuất phân loại và được gợi ý cách xử lý từ kho tri thức; thông báo thời gian thực; thống kê đội ngũ.

### 2.2.3. Yêu cầu phi chức năng

Yêu cầu phi chức năng gồm chín nhóm: bảo mật (JWT ký HMAC hạn 1 giờ, mật khẩu băm BCrypt, khóa tài khoản có hiệu lực ngay), phân quyền dữ liệu kể cả trong câu trả lời AI, an toàn AI, đáp ứng và tin cậy (tác vụ nạp lưu bền, sự kiện qua outbox), chống lạm dụng (30 yêu cầu/phút/người), thông báo kịp thời, truy vết và triển khai bằng một lệnh. Yêu cầu và cách đáp ứng từng nhóm ở Bảng A.1 (Phụ lục A.1).

## 2.3. Kiến trúc microservice

### 2.3.1. Nguyên tắc phân rã

Kiến trúc microservice chia ứng dụng thành các dịch vụ nhỏ, triển khai độc lập, mỗi dịch vụ quanh một năng lực nghiệp vụ và sở hữu dữ liệu của riêng nó. EAKWP được phân rã theo bốn nguyên tắc.

Thứ nhất, ranh giới dịch vụ trùng với ranh giới ngữ cảnh nghiệp vụ (bounded context). Tài khoản và quyền là một ngữ cảnh (identity-service); tài liệu, phiên bản và việc duyệt là một ngữ cảnh (document-service); hội thoại với trợ lý, bộ đệm và nhật ký AI là một ngữ cảnh (assistant-service); các nghiệp vụ văn phòng và thông báo là ngữ cảnh thứ tư (workplace-service). Phần AI (OCR, mô hình nhúng, đồ thị, tác tử) viết bằng Python thành ai-service.

Thứ hai, mỗi dịch vụ có cơ sở dữ liệu riêng (database per service) [@richardson]. Bốn dịch vụ Java dùng bốn cơ sở dữ liệu `identity_db`, `document_db`, `assistant_db`, `workplace_db` trên cùng một máy chủ PostgreSQL; không dịch vụ nào đọc bảng của dịch vụ khác. Qdrant và Neo4j thuộc ai-service. Cần dữ liệu của dịch vụ khác thì gọi API hoặc giữ bản sao cập nhật bằng sự kiện.

Thứ ba, người dùng chỉ đi qua một cổng (API gateway) [@richardson]. api-gateway chuyển yêu cầu tới đúng dịch vụ, kiểm tra tài khoản một lần ở cửa vào và gắn mã yêu cầu để truy vết.

Thứ tư, thay đổi được lan truyền bằng sự kiện bất đồng bộ. Truy vấn cần trả lời ngay (hỏi đáp, trích xuất tệp) dùng REST đồng bộ; còn thông tin "đã có thay đổi" (người dùng được sửa, chỉ mục vector đổi, có phiên bản chờ duyệt) đi qua RabbitMQ.

### 2.3.2. Các dịch vụ

![Kiến trúc microservice của EAKWP](assets/vp/H2_1_kien_truc_microservice.png)

*Hình 2.1. Kiến trúc microservice của EAKWP.*

Hàng trên của Hình 2.1 là đường vào: trình duyệt tải ứng dụng React từ frontend (Nginx), mọi lời gọi `/api` và `/ws` được Nginx chuyển tới api-gateway. Hàng giữa là bốn dịch vụ Java, mỗi dịch vụ nối với cơ sở dữ liệu của mình và với RabbitMQ. Hàng dưới là ai-service cùng các kho của nó; document-service, assistant-service và workplace-service gọi ai-service qua HTTP nội bộ. Phiên bản công nghệ, cổng và dữ liệu sở hữu của từng container ở Bảng A.2; toàn bộ chạy bằng Docker Compose trên một máy chủ, biểu đồ triển khai ở Hình A.1 (Phụ lục A.2).

### 2.3.3. Giao tiếp giữa các dịch vụ

Về xác thực, JWT do identity-service ký, mang email, mã, họ tên và vai trò người dùng. Trước khi chuyển một yêu cầu có token, api-gateway hỏi identity-service: tài khoản không còn, bị khóa, đã đổi vai trò, hay token được cấp trước lần đổi mật khẩu gần nhất thì trả `401`; tài khoản còn mật khẩu tạm thì mọi đường dẫn ngoài hồ sơ cá nhân trả `403`. Các dịch vụ phía sau chỉ kiểm tra chữ ký và đọc vai trò từ token. Gateway cũng xóa `X-Internal-Token` do bên ngoài gửi và gắn `X-Request-Id` cho mỗi yêu cầu.

Các lời gọi đồng bộ giữa dịch vụ gồm: document-service gọi ai-service để trích xuất tệp (`/api/v1/extract`), ghi và xóa vector (`/api/v1/ingest`); assistant-service gọi ai-service để hỏi đáp và tìm kiếm; workplace-service gọi ai-service để phân loại và gợi ý xử lý yêu cầu IT (`/api/v1/tickets/*`), và đọc danh bạ của identity-service khi khởi động. Mọi lời gọi nội bộ kèm `X-Internal-Token`.

Ngoài các lời gọi đồng bộ, bốn loại sự kiện đi qua topic exchange `enterprise.events` của RabbitMQ, dùng giao thức AMQP 0-9-1:

| Sự kiện | Dịch vụ phát | Dịch vụ nhận | Tác dụng |
| :--- | :--- | :--- | :--- |
| `user.upserted` | identity-service, khi tạo, sửa, đổi vai trò, khóa tài khoản | workplace-service | Cập nhật bản sao chỉ đọc `user_directory` |
| `document.index-changed` | document-service, sau khi ghi hoặc xóa vector | assistant-service | Tăng `ai:answers:version`, mọi câu trả lời trong bộ đệm hết hiệu lực |
| `notification.requested` | document-service (chờ duyệt, kết quả duyệt); identity-service (đổi quản lý) | workplace-service | Tạo thông báo, đẩy qua WebSocket |
| `user.email-changed` | identity-service, khi quản trị viên đổi email đăng nhập | assistant-service, document-service | Chuyển lịch sử hội thoại và tài liệu phụ trách sang email mới |

*Bảng 2.3. Các sự kiện giữa những dịch vụ.*

Sự kiện được gửi theo mẫu transactional outbox [@richardson]: sự kiện được ghi thành một dòng của bảng `outbox_events` trong cùng giao dịch với thay đổi nghiệp vụ; `OutboxRelay` mỗi giây đọc tối đa 100 dòng chưa gửi theo thứ tự tạo và chuyển lên RabbitMQ. Mỗi bên nhận ghi mã sự kiện vào bảng `processed_events` trong cùng giao dịch xử lý và bỏ qua sự kiện đã có (idempotent consumer). Bộ xử lý lỗi được thử lại 5 lần với khoảng chờ tăng gấp đôi từ 1 giây; vẫn lỗi thì thông điệp chuyển sang hàng `.dlq` của hàng đợi đó để xem lại.

## 2.4. Biểu đồ use case tổng quan

![Use case tổng quan](assets/vp/H2_3_use_case_tong_quan.png)

*Hình 2.2. Biểu đồ use case tổng quan của hệ thống EAKWP.*

47 chức năng được gom thành 15 use case mức cao. Hỗ trợ IT và Quản lý kế thừa Người dùng, Quản trị viên kế thừa Quản lý (Bảng 2.2). Dịch vụ AI tham gia nạp tài liệu, hỏi đáp, tìm kiếm, quản trị đồ thị và hai bước của yêu cầu IT (đề xuất phân loại, gợi ý xử lý); LLM tham gia hỏi đáp. Use case chi tiết của từng module (Hình A.3 đến Hình A.8) ở Phụ lục A.4.

## 2.5. Kiến trúc phân tầng và quy ước biểu đồ lớp

### 2.5.1. Kiến trúc phân tầng

![Kiến trúc phân tầng {h=11}](assets/vp/TK2_1_kien_truc_phan_tang.png)

*Hình 2.3. Kiến trúc phân tầng của EAKWP.*

Mỗi dịch vụ được tổ chức theo kiến trúc phân tầng (Hình 2.3): mỗi tầng chỉ gọi tầng ngay dưới; dịch vụ Java gọi ai-service qua các lớp client ở tầng 4; frontend chỉ gọi api-gateway. Lớp và phương thức chính của từng tầng ở Bảng B.1 (Phụ lục B.1).

### 2.5.2. Quy ước biểu đồ lớp

Biểu đồ lớp phân tích theo mẫu Biên – Điều khiển – Thực thể (BCE) [@uml]. Lớp «Boundary» là một màn hình React hoặc một client gọi dịch vụ khác; lớp «Control» là lớp dịch vụ điều phối một chức năng và giữ các quy tắc nghiệp vụ của nó; lớp «Entity» là lớp thực thể JPA hoặc nhãn nút trong Neo4j. Lớp biên gọi lớp điều khiển, và chỉ lớp điều khiển đọc ghi lớp thực thể. Biểu đồ lớp chỉ gồm lớp và quan hệ giữa các lớp, không vẽ tác nhân; tác nhân đã có ở biểu đồ use case và biểu đồ tuần tự. Tên lớp, thuộc tính, thao tác và giá trị liệt kê lấy đúng theo mã nguồn, nên lớp ở pha phân tích là chính lớp sẽ hiện thực nó; pha phân tích chỉ giữ các thành phần thể hiện nghiệp vụ, pha thiết kế bổ sung controller, repository và phương thức private. Thuộc tính và tham số có kiểu; miền giá trị là lớp «enumeration» (như `LeaveStatus`, `Role`), giá trị trả về không có định danh là «datatype». Liên kết giữa các lớp thực thể mang tên trường hoặc quan hệ hiện thực nó và bội số ở hai đầu; hình thoi đặc (hợp thành) dùng khi phần không tồn tại tách khỏi toàn thể, như tin nhắn của một phiên hay đoạn của một phiên bản.

Biểu đồ lớp thiết kế chi tiết dùng đúng tên lớp, thuộc tính và phương thức của mã nguồn: công cụ sinh biểu đồ đọc trực tiếp tệp Java và Python, và dừng lại nếu một thành phần được nêu không còn trong mã, nên biểu đồ luôn khớp với mã. Mỗi lớp mang stereotype theo annotation của Spring («RestController», «Service», «Component», «Repository», «Entity», «DTO»), hoặc «module» với một mô-đun Python. Tham số và giá trị trả về có kiểu; `+` là public, `-` private, `#` protected, `~` phạm vi gói. Phương thức private được giữ lại vì đó là nơi đặt quy tắc nghiệp vụ. Mũi tên nét đứt là phụ thuộc giữa các tầng của Hình 2.3; liên kết giữa các lớp thực thể mang tên trường hiện thực nó và bội số ở hai đầu. Phương thức có hơn ba tham số được rút gọn bằng "…", trừ biểu đồ nghỉ phép.

Mục 2.6 đến 2.8 trình bày đủ ba chức năng chính theo cùng thứ tự: kịch bản, biểu đồ tuần tự, biểu đồ hoạt động và trạng thái, biểu đồ lớp phân tích, biểu đồ lớp thiết kế chi tiết và bảng truy vết từ thao tác của lớp điều khiển tới phương thức trong mã. Hai chức năng chính còn lại, Đăng nhập và Gửi, xử lý yêu cầu IT, được trình bày theo cùng cách ở Phụ lục A.5 đến A.8.

## 2.6. Chức năng Hỏi đáp có trích dẫn

Hỏi đáp có trích dẫn là chức năng cốt lõi: người dùng hỏi bằng tiếng Việt, hệ thống trả lời từ tài liệu nội bộ và chỉ ra đoạn làm căn cứ (Bảng 2.4).

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng; Dịch vụ AI; LLM |
| Trước / sau | Đăng nhập, có tài liệu đã duyệt mà người dùng được đọc / Câu trả lời có trích dẫn hoặc lời từ chối; câu hỏi, câu trả lời và trích dẫn được lưu vào phiên; một dòng `ai_audit_logs` |
| Luồng chuẩn | 1. Nhập câu hỏi.<br>2. `POST /api/ai/chat` qua gateway tới assistant-service.<br>3. `ChatHistoryService` đọc hai lượt hỏi–đáp gần nhất của phiên làm ngữ cảnh.<br>4. `AiGatewayService` tăng bộ đếm Redis, đặt phạm vi Chung, gắn vai trò từ token.<br>5. Câu hỏi độc lập đã có trong bộ đệm: trả ngay.<br>6. ai-service giao cho tác tử: nhận diện câu hỏi, chọn luật, chọn công cụ.<br>7. Truy xuất Qdrant và Neo4j có lọc quyền, ưu tiên tài liệu nội bộ, chấm lại, chọn bằng chứng.<br>8. LLM được phép theo độ mật tài liệu viết câu trả lời có trích dẫn; bộ kiểm định đối chiếu với đoạn trích.<br>9. Ghi nhật ký, lưu bộ đệm nếu có trích dẫn; lưu tin nhắn và trích dẫn vào phiên.<br>10. Giao diện hiển thị câu trả lời, trích dẫn (vết tác tử chỉ hiện với quản trị viên); bấm trích dẫn để mở tệp gốc tại đoạn được tô. |
| Ngoại lệ | 4a. `429` "Bạn gửi quá nhiều yêu cầu, vui lòng thử lại sau một phút." (nhật ký `RATE_LIMITED`).<br>6a. ai-service không phản hồi: `502` (nhật ký `ERROR`).<br>7a. Không đủ bằng chứng: từ chối, không gọi LLM.<br>8a. Không có LLM hoặc LLM lỗi: trả trích đoạn nguyên văn.<br>8b. Câu hỏi có dấu hiệu chèn lệnh: gắn cờ, ghi nhật ký, không lưu bộ đệm. |

*Bảng 2.4. Kịch bản Hỏi đáp có trích dẫn.*

Hình 2.4 là biểu đồ tuần tự đi theo các bước của Bảng 2.4: từ trang ChatPage qua api-gateway (kiểm tra tài khoản ở identity-service) tới ChatHistoryService và AiGatewayService của assistant-service, dùng Redis cho bộ đếm và bộ đệm, gọi ai-service rồi lưu lượt hỏi–đáp vào assistant_db. Trang giao diện là lớp biên, controller và service là lớp điều khiển, repository là lớp thực thể; thông điệp trả về vẽ nét đứt, nhánh rẽ đặt trong khối `alt`, vòng lặp trong khối `loop`.

![Tuần tự hỏi đáp](assets/vp/H2_11_tuan_tu_hoi_dap.png)

*Hình 2.4. Biểu đồ tuần tự chức năng Hỏi đáp có trích dẫn.*

Biểu đồ hoạt động (Hình 2.5) chia bốn làn theo bên thực hiện: Người dùng, Frontend, Backend (api-gateway và assistant-service) và ai-service.

![Hoạt động hỏi đáp {h=13.6}](assets/vp/HD_hoi_dap.png)

*Hình 2.5. Biểu đồ hoạt động chức năng Hỏi đáp có trích dẫn.*

Trong biểu đồ lớp phân tích (Hình 2.6), `ChatPage` gửi câu hỏi tới `ChatHistoryService`; lớp này lấy ngữ cảnh của phiên (`contextOf`) rồi chuyển cho `AiGatewayService`, nơi câu hỏi được làm sạch (`sanitize`), chuyển sang ai-service (`forward`) và ghi `AiAuditLogEntity` (`audit`). Ở ai-service, `RuleBasedAgent` chọn một `AgentRule`, đọc `Claim` hoặc giao cho `RAGService` truy xuất `Chunk` (`retrieve_hits`), viết câu trả lời và kiểm chứng nó qua `llm_client`, hoặc từ chối khi không đủ căn cứ; kết quả là giá trị `AskResponse`. Mỗi `ChatMessageEntity` thuộc một `ChatSessionEntity` (liên kết `sessionId`) và có các `ChatCitationEntity` trỏ tới đoạn bằng `chunkId`; `CitationModal` mở tệp gốc đã tô sáng đoạn được trích, do `DocumentService.renderChunkPdf` dựng.

![Biểu đồ lớp phân tích của chức năng Hỏi đáp có trích dẫn {xoay}](assets/vp/PT_1_bce_hoi_dap.png)

*Hình 2.6. Biểu đồ lớp phân tích chức năng Hỏi đáp có trích dẫn.*

Ở pha thiết kế, phần điều phối thêm `AiGatewayController`, `AiRateLimiter` và `AiAnswerCache` của assistant-service (đã xuất hiện ở Hình 2.4); phần suy luận ở ai-service được mở ra thành các mô-đun (Hình 2.7). Router `chat` giao câu hỏi cho `RuleBasedAgent`; tác tử nhận diện câu hỏi (`perception`), chọn luật (`rules`) rồi gọi `RetrieveTool` hoặc `KBAttributeTool`; `RAGService` truy xuất qua `VectorRetriever` và `graph_service`, chọn bằng chứng bằng `answer_policy` và gọi LLM qua `llm_client`. Bảng 2.5 nối từng thao tác trên Hình 2.6 với đường gọi hiện thực nó.

![Biểu đồ lớp thiết kế chi tiết của ai-service cho chức năng Hỏi đáp {xoay}](assets/vp/TK2_6_lop_ai_hoi_dap.png)

*Hình 2.7. Biểu đồ lớp thiết kế chi tiết của ai-service cho chức năng Hỏi đáp có trích dẫn.*

| Lớp trên Hình 2.6 | Thao tác | Đường gọi trong mã |
| :--- | :--- | :--- |
| `ChatPage` | `handleSend`; `rate` | `POST` tới `AiGatewayController.chat` → `ChatHistoryService.ask`; `ChatHistoryController.feedback` → `ChatHistoryService.feedback` |
| `ChatHistoryService` | `ask`; `contextOf` | gọi `AiGatewayService.chat` rồi lưu `ChatSessionEntity`, `ChatMessageEntity`, `ChatCitationEntity`; đọc các lượt trước của phiên |
| `AiGatewayService` | `sanitize` | lọc trường của yêu cầu; `guardrails.injection_flags` (ai-service) |
| | `forward` | `AiRateLimiter.allow` (Redis `INCR`) → `AiAnswerCache.get` → gọi `/api/v1/chat/ask` → `AiAnswerCache.put` |
| | `audit` | ghi `AiAuditLogEntity` cho mọi kết quả (`OK`, `RATE_LIMITED`, `ERROR`) |
| `RuleBasedAgent` | `ask` | `rules.match` → `Neo4jStore.select_agent_rule`; `KBAttributeTool.__call__` → `Neo4jStore.attribute_values`; `tools.refusal` |
| `RAGService` | `retrieve_hits` | `VectorRetriever.search` (Qdrant), `graph_service.graph_search` (Neo4j) |
| | `ask`; `_verify_answer` | `answer_policy.select_evidence` → `llm_client.chat_completion`; kiểm chứng bằng một lượt gọi LLM nữa |
| `CitationModal`, `DocumentService` | `chunkPdfUrl`; `renderChunkPdf` | `DocumentController.chunkHighlightedPdf` → `DocumentService.renderChunkPdf` |
| Thực thể | `ChatSessionEntity`, `ChatMessageEntity`, `ChatCitationEntity`, `AiAuditLogEntity`; `Document`, `Chunk`, `Claim`, `AgentRule` | bảng PostgreSQL của assistant-service; nút trong KB Neo4j, `Chunk` còn là điểm trong Qdrant |

*Bảng 2.5. Truy vết chức năng Hỏi đáp có trích dẫn từ biểu đồ lớp phân tích tới mã nguồn.*

## 2.7. Chức năng Tải lên, nạp và duyệt tài liệu

Chức năng này đưa tri thức vào hệ thống: quản lý tải tài liệu lên, hệ thống nạp nền, quản trị viên duyệt trước khi trợ lý được dùng (Bảng 2.6).

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản lý hoặc Quản trị viên (tải lên); Quản trị viên (duyệt); Dịch vụ AI |
| Trước / sau | Đăng nhập `MANAGER` hoặc `ADMIN`, có tệp / Có tài liệu, phiên bản 1 và nhiệm vụ nạp; quản lý tải lên thì là người phụ trách; nạp xong thì phiên bản ở trạng thái chờ duyệt và chỉ được trợ lý dùng sau khi quản trị viên duyệt |
| Luồng chuẩn | 1. Nhập mã, tiêu đề, danh mục, vai trò được đọc (trống là `*`), nhãn; chọn tệp.<br>2. `POST /api/documents/upload` (multipart).<br>3. Kiểm tra mã chưa tồn tại.<br>4. Kiểm tra tệp: đuôi được hỗ trợ, byte đầu khớp đuôi (`%PDF-` cho PDF, ZIP cho DOCX/XLSX, không có byte NUL cho văn bản), không quá 25 MB; lưu với tên UUID, tính SHA-256.<br>5. Lưu tài liệu, phiên bản số 1 (`PROCESSING`, chờ duyệt) và nhiệm vụ nạp trong một giao dịch.<br>6. Giao nhiệm vụ cho hàng đợi nạp, trả ngay `202` kèm mã nhiệm vụ.<br>7. Giao diện hiển thị tiến trình.<br>8. Nạp xong bước 3, phiên bản `INGESTED` chờ duyệt; quản trị viên nhận thông báo.<br>9. Quản trị viên bấm Duyệt: phiên bản được ghi vào Qdrant, Neo4j và thành hiện hành; người tải lên nhận thông báo kết quả. |
| Ngoại lệ | 3a. `409` "Mã tài liệu đã tồn tại."<br>4a. `400` "Vui lòng chọn tệp tài liệu."<br>4b. `400` "Chỉ hỗ trợ tệp PDF, Word (.docx), Excel (.xlsx), Markdown, HTML hoặc văn bản (.txt)."<br>4c. `400` "Nội dung tệp không khớp với định dạng .pdf."<br>4d. `413` "Tệp vượt quá 25 MB."<br>5a. Lỗi khi lưu: xóa tệp vừa ghi.<br>7a. Lỗi khi nạp: phiên bản `FAILED` kèm lý do.<br>9a. Từ chối (bắt buộc lý do): phiên bản `REJECTED`, không được dùng; người tải lên nhận lý do.<br>9b. Quản lý gọi duyệt hoặc từ chối: `403` "Chỉ quản trị viên được duyệt tài liệu."<br>9c. Quản trị viên tự duyệt khi cấu hình bắt buộc người duyệt thứ hai: `403`. |

*Bảng 2.6. Kịch bản Tải lên, nạp và duyệt tài liệu.*

Biểu đồ tuần tự được tách làm hai: tải lên trả ngay mã nhiệm vụ (Hình 2.8), còn nạp, duyệt và công bố chạy nền (Hình 2.9).

![Tuần tự tải lên](assets/vp/SQ_tai_len.png)

*Hình 2.8. Biểu đồ tuần tự chức năng Tải lên và nạp tài liệu (1): tải lên.*

![Tuần tự nạp và duyệt](assets/vp/SQ_nap_duyet.png)

*Hình 2.9. Biểu đồ tuần tự chức năng Tải lên và nạp tài liệu (2): nạp, duyệt và công bố.*

![Hoạt động tải lên và nạp](assets/vp/HD_tai_len_nap.png)

*Hình 2.10. Biểu đồ hoạt động chức năng Tải lên và nạp tài liệu.*

Phiên bản tài liệu (Hình 2.11) ở trạng thái Đã nạp có ba trạng thái con: chờ duyệt, hiện hành và không hiện hành; phiên bản chờ duyệt chỉ có thể được duyệt hoặc từ chối, chỉ phiên bản hiện hành được nạp lại. Nhiệm vụ nạp (Hình 2.12) được lưu bền trong cơ sở dữ liệu; nhiệm vụ đang xử lý dở khi dịch vụ khởi động lại được giao lại, nhiệm vụ công bố tạo ra khi phiên bản được duyệt bắt đầu từ bước 4.

![Trạng thái phiên bản {h=5.6}](assets/vp/TT_phien_ban.png)

*Hình 2.11. Biểu đồ trạng thái của một phiên bản tài liệu.*

![Trạng thái nhiệm vụ nạp](assets/vp/TT_nhiem_vu_nap.png)

*Hình 2.12. Biểu đồ trạng thái của nhiệm vụ nạp.*

Biểu đồ lớp phân tích (Hình 2.13) có các lớp điều khiển ứng với ba bên thực hiện: `DocumentService` kiểm tra tệp (`store`), tạo tài liệu, phiên bản và tác vụ nạp (`upload`, `uploadVersion`); `IngestionQueue` và `IngestionService` nhận tác vụ, nhờ `AiParseClient` phân tích tệp, chia đoạn (`buildAiChunks`) và đăng lên kho tri thức qua `AiIngestClient` (`publish`); `DocumentReviewService` cho quản trị viên duyệt hoặc từ chối phiên bản và báo cho người tải lên (`tellUploader`). Một `DocumentEntity` gồm các `DocumentVersionEntity` (liên kết `documentId`), mỗi phiên bản chia thành các `DocumentChunkEntity` và được xử lý qua các `IngestionTaskEntity` (liên kết `versionId`); `DocumentStatus`, `ReviewStatus` và `Kind` là các lớp liệt kê.

![Biểu đồ lớp phân tích của chức năng Tải lên và nạp tài liệu {xoay}](assets/vp/PT_2_bce_nap_tai_lieu.png)

*Hình 2.13. Biểu đồ lớp phân tích chức năng Tải lên, nạp và duyệt tài liệu.*

Ở pha thiết kế, `DocumentService` và `DocumentReviewService` có thêm controller và repository của document-service (Hình 2.14); `IngestionQueue`, `IngestionService` và hai client gọi ai-service được trình bày ở Hình 2.15. Quy tắc nghiệp vụ nằm ở phương thức private: `store` kiểm tra đuôi tệp, byte đầu và kích thước; `initialReviewStatus` đặt phiên bản vào trạng thái chờ duyệt; `requireReviewer` và `uploadedByCurrentUser` chặn người không có quyền và việc tự duyệt.

![Biểu đồ lớp thiết kế chi tiết của tải lên và duyệt tài liệu](assets/vp/TK2_2_lop_backend_tai_lieu.png)

*Hình 2.14. Biểu đồ lớp thiết kế chi tiết của document-service: tải lên và duyệt tài liệu.*

![Biểu đồ lớp thiết kế chi tiết của nạp tài liệu {xoay}](assets/vp/TK2_3_lop_backend_nap_tai_lieu.png)

*Hình 2.15. Biểu đồ lớp thiết kế chi tiết của document-service: nạp tài liệu qua ai-service.*

| Lớp trên Hình 2.13 | Thao tác | Đường gọi trong mã |
| :--- | :--- | :--- |
| `UploadPage` | `upload`; `ingestionStatus` | `DocumentController.upload` → `DocumentService.upload`; `IngestionController.status` → `DocumentService.status` |
| `ReviewQueuePage`, `GovernancePanel` | `approve`; `reject` | `DocumentReviewController.approve` → `DocumentReviewService.approve`; `DocumentReviewService.reject` |
| `DocumentService` | `store` | `DocumentFormats.checkHeader` (đuôi tệp, byte đầu, kích thước) |
| | `uploadVersion`; `retry` | `requireMayAddVersion` rồi tạo phiên bản mới; tạo lại tác vụ nạp cho phiên bản lỗi |
| `IngestionQueue` | `submit`; `sweep` | giao `IngestionTaskEntity` cho một worker; mỗi phút nộp lại tác vụ `PROCESSING` chưa có worker giữ |
| `IngestionService` | `process`; `buildAiChunks` | `AiParseClient.parse` (`POST /api/v1/extract`) → tạo `DocumentChunkEntity` |
| | `publish`; `markCurrent`, `dropSupersededVectors` | `AiIngestClient.ingest` (`POST /api/v1/ingest`); đổi phiên bản hiện hành, `AiIngestClient.deleteVersionVectors` |
| `DocumentReviewService` | `pending`; `onVersionAwaitingReview`; `tellUploader` | danh sách chờ duyệt; báo người duyệt khi có phiên bản mới; báo người tải lên kết quả |
| Thực thể | `DocumentEntity`, `DocumentVersionEntity`, `DocumentChunkEntity`, `IngestionTaskEntity` | bảng PostgreSQL của document-service |

*Bảng 2.7. Truy vết chức năng Tải lên, nạp và duyệt tài liệu từ biểu đồ lớp phân tích tới mã nguồn.*

## 2.8. Chức năng Gửi và duyệt đơn nghỉ phép

Đây là nghiệp vụ văn phòng có phê duyệt: nhân viên gửi đơn, quản lý trực tiếp duyệt (Bảng 2.8).

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng (gửi); Quản lý trực tiếp hoặc Quản trị viên (duyệt) |
| Trước / sau | Đăng nhập / Đơn `PENDING` được lưu, người duyệt được báo; sau quyết định, đơn `APPROVED` hoặc `REJECTED`, một dòng `approvals`, nhân viên được báo |
| Luồng chuẩn | 1. Mở Nghỉ phép, tab Tạo đơn nghỉ; chọn ngày bắt đầu, ngày kết thúc, nhập lý do. Giao diện hiện số ngày làm việc.<br>2. `POST /api/leave-requests` tới workplace-service.<br>3. Kiểm tra khoảng ngày, đếm ngày làm việc, kiểm tra trùng đơn.<br>4. Tính số dư năm (đã trừ đơn đang chờ) và số ngày không lương.<br>5. Lưu đơn `PENDING`; báo người duyệt: quản lý trực tiếp đang hoạt động, nếu không có thì các quản trị viên.<br>6. Người duyệt mở Phê duyệt nghỉ phép, xem lịch sử đơn của nhân viên, bấm Duyệt hoặc Từ chối kèm ghi chú (`PATCH .../approve`, `.../reject`).<br>7. Kiểm tra quyền, cập nhật đơn, ghi `approvals`, báo nhân viên. |
| Ngoại lệ | 3a. Ngày kết thúc trước ngày bắt đầu, ngày đã qua, kéo sang năm sau, chỉ gồm thứ Bảy, Chủ nhật: `400`.<br>3b. Trùng đơn đang chờ hoặc đã duyệt: `409`.<br>4a. Vượt số dư mà chưa xác nhận: `400 LEAVE_EXCEEDS_BALANCE`; giao diện hỏi xác nhận nghỉ không lương rồi gửi lại.<br>7a. Người duyệt không phải quản lý trực tiếp, không phải quản trị viên, hoặc duyệt đơn của chính mình: `403`.<br>7b. Đơn đã được xử lý hoặc hủy: `409`.<br>Nhân viên hủy đơn còn chờ: `CANCELLED`. |

*Bảng 2.8. Kịch bản Gửi và duyệt đơn nghỉ phép.*

Việc gửi đơn (Hình 2.16) và việc duyệt đơn (Hình 2.17) là hai biểu đồ tuần tự riêng vì do hai người thực hiện vào hai thời điểm khác nhau.

![Tuần tự gửi đơn nghỉ](assets/vp/SQ_nghi_phep_gui.png)

*Hình 2.16. Biểu đồ tuần tự chức năng Gửi và duyệt đơn nghỉ phép (1): gửi đơn.*

![Tuần tự duyệt đơn nghỉ](assets/vp/SQ_nghi_phep_duyet.png)

*Hình 2.17. Biểu đồ tuần tự chức năng Gửi và duyệt đơn nghỉ phép (2): duyệt đơn.*

Người duyệt đơn là quản lý trực tiếp nếu người đó còn hoạt động và còn vai trò Quản lý; nếu không thì là các quản trị viên. Cùng một quy tắc được dùng khi gửi thông báo, khi duyệt, khi liệt kê đơn chờ và khi xem lịch sử, nên người được báo cũng là người được duyệt.

![Hoạt động nghỉ phép](assets/vp/HD_nghi_phep.png)

*Hình 2.18. Biểu đồ hoạt động chức năng Gửi và duyệt đơn nghỉ phép.*

Đơn vượt số dư không bị chặn mà được hỏi lại: nhân viên đồng ý nghỉ không lương phần vượt thì đơn được gửi lại kèm xác nhận. Đơn nghỉ (Hình 2.19) từ Chờ duyệt chuyển sang Đã duyệt, Bị từ chối (người duyệt) hoặc Đã hủy (nhân viên hủy), đều là trạng thái cuối.

![Trạng thái đơn nghỉ phép](assets/vp/TT_don_nghi.png)

*Hình 2.19. Biểu đồ trạng thái của đơn nghỉ phép.*

Biểu đồ lớp phân tích (Hình 2.20) có hai màn hình theo hai vai: nhân viên dùng `LeavePage` để xem số dư, gửi và hủy đơn; quản lý dùng `ApprovalsPage` để duyệt, từ chối và xem lịch sử. Cả hai gọi `LeaveService`, lớp đếm ngày làm việc (`countWorkingDays`), tính số dư (`balance`), kiểm tra quyền duyệt (`canDecide`) và đổi trạng thái đơn theo `LeaveStatus`. Mỗi `LeaveRequestEntity` nối với `User` hai lần, qua người gửi (`user`) và người duyệt (`approver`); mỗi quyết định để lại một `ApprovalEntity` do `ApprovalLog` ghi và một `NotificationEntity` do `NotificationService` gửi cho người liên quan.

![Biểu đồ lớp phân tích của chức năng Gửi và duyệt đơn nghỉ phép](assets/vp/PT_6_bce_nghi_phep.png)

*Hình 2.20. Biểu đồ lớp phân tích chức năng Gửi và duyệt đơn nghỉ phép.*

Ở pha thiết kế (Hình 2.21), `LeaveService` của workplace-service có thêm `LeaveController` phía trên và các repository phía dưới; một lớp dịch vụ phục vụ cả hai vai vì cả hai cùng đọc ghi `LeaveRequestEntity` trong một giao dịch. Quy tắc của kịch bản là các phương thức: `countWorkingDays` (bước 3), `balanceOf` (bước 4), `mayDecide` (bước 7, ngoại lệ 7a), `requirePending` (ngoại lệ 7b); kiểm tra trùng đơn là truy vấn `overlaps` của `LeaveRequestRepository`. `ApprovalLog` và `NotificationService` là thành phần dùng chung với chức năng yêu cầu IT.

![Biểu đồ lớp thiết kế chi tiết của chức năng nghỉ phép](assets/vp/TK2_8_lop_backend_nghi_phep.png)

*Hình 2.21. Biểu đồ lớp thiết kế chi tiết của workplace-service cho chức năng Gửi và duyệt đơn nghỉ phép.*

| Lớp trên Hình 2.20 | Thao tác | Đường gọi trong mã |
| :--- | :--- | :--- |
| `LeavePage`, `ApprovalsPage` | `handleSubmit`, `cancel`; `submitDecision` | `LeaveController.create`, `cancel`; `LeaveController.approve`, `reject` |
| `LeaveService` | `list`; `balance` | `list` với `mine = true` (đơn của tôi) hoặc `false` (đơn chờ duyệt); `balanceOf` → `LeaveRequestRepository.sumDays` |
| | `countWorkingDays` | đếm ngày từ `startDate` tới `endDate`, bỏ thứ Bảy và Chủ nhật |
| | `create` | `LeaveRequestRepository.overlaps`, `NotificationService.approversOf`, `notifyUser` |
| | `cancel` | `requirePending`, `ApprovalLog.record` |
| | `canDecide` | qua `mayDecide`: người duyệt khác người gửi, là ADMIN hoặc là quản lý trực tiếp |
| | `approve`; `reject` | `decide` → `requirePending`, `ApprovalLog.record`, `NotificationService.notifyUser` |
| | `history` | `ApprovalLog.history` |
| Thực thể | `LeaveRequestEntity`, `ApprovalEntity`, `NotificationEntity`, `User` | bảng PostgreSQL của workplace-service; `User` là bản sao của identity-service |

*Bảng 2.9. Truy vết chức năng Gửi và duyệt đơn nghỉ phép từ biểu đồ lớp phân tích tới mã nguồn.*

## 2.9. Lớp thực thể của toàn hệ thống

Gộp các lớp thực thể của mọi chức năng được biểu đồ lớp thực thể pha phân tích của toàn hệ thống (Hình 2.22). `User` là trung tâm: mỗi người dùng có nhiều phiên hỏi đáp, đơn nghỉ, yêu cầu IT, thông báo và dòng nhật ký AI, và có thể có một quản lý trực tiếp (`managerId`). Một `DocumentEntity` gồm ít nhất một `DocumentVersionEntity`, mỗi phiên bản chia thành các `DocumentChunkEntity` và được xử lý qua các `IngestionTaskEntity`; `ChatCitationEntity` nối một tin nhắn với đoạn được trích, và `Claim` trong KB được rút từ đoạn (`ASSERTS`). `ApprovalEntity` ghi quyết định cho cả đơn nghỉ và yêu cầu IT qua cặp `requestType`, `requestId`. Hình chỉ giữ các thuộc tính nghiệp vụ chính của mỗi lớp; danh sách đủ ở các biểu đồ lớp phân tích theo chức năng và ở pha thiết kế.

![Biểu đồ lớp thực thể](assets/vp/PT_4_lop_thuc_the.png)

*Hình 2.22. Biểu đồ lớp thực thể pha phân tích của toàn hệ thống.*

Ở pha thiết kế, mỗi lớp thực thể phân tích trở thành một lớp thực thể JPA của dịch vụ sở hữu dữ liệu đó; tên lớp, tên và kiểu thuộc tính lấy từ mã nguồn, `-` là private, `+` là public. Biểu đồ toàn hệ thống (Hình 2.23) xếp các lớp theo dịch vụ và chỉ hiện khóa, tham chiếu và các trường chính; biểu đồ của từng dịch vụ (Hình B.1 đến Hình B.4, Phụ lục B.2) hiện đủ thuộc tính.

So với pha phân tích có ba thay đổi. `User` của pha phân tích tách thành hai lớp cùng tên: `User` của identity-service, giữ mật khẩu, và bản sao của workplace-service, cập nhật bằng sự kiện `user.upserted`. Liên kết qua ranh giới dịch vụ là tham chiếu theo giá trị (email người dùng, mã đoạn), không phải khóa ngoại. Trong một dịch vụ, document-service và assistant-service giữ khóa của lớp cha dưới dạng `UUID`, còn workplace-service ánh xạ thẳng quan hệ tới `User`; `OutboxEvent` và `ProcessedEvent` thuộc thư viện dùng chung platform-common, mỗi dịch vụ có bảng riêng.

![Lớp thực thể pha thiết kế toàn hệ thống](assets/vp/TK3_1_lop_thuc_the_he_thong.png)

*Hình 2.23. Biểu đồ lớp thực thể pha thiết kế của toàn hệ thống.*

Thao tác của lớp điều khiển ở pha phân tích được hiện thực ở tầng nghiệp vụ của pha thiết kế (Bảng 2.5, Bảng 2.7, Bảng 2.9); lớp thực thể JPA chỉ giữ dữ liệu và ràng buộc, còn repository đọc ghi chúng. Bảng B.2 và Bảng B.3 (Phụ lục B.3) nối cả năm chức năng chính từ lớp phân tích sang lớp thiết kế, API và dữ liệu.

## 2.10. Thiết kế cơ sở dữ liệu

### 2.10.1. Lựa chọn SQL và NoSQL

| Kho | Loại | Mô hình | Dữ liệu | Đặc điểm sử dụng |
| :--- | :--- | :--- | :--- | :--- |
| PostgreSQL 15 | SQL | Bảng, khóa chính, khóa ngoại, `UNIQUE`, `CHECK` | Người dùng, tài liệu, phiên bản, đoạn, nhiệm vụ, nhật ký AI, hội thoại, outbox | Cần giao dịch ACID khi đổi hiện hành hay xóa nhiều bảng, ràng buộc duy nhất, lọc và phân trang |
| Qdrant | NoSQL – vector | Điểm gồm vector 384 chiều và payload JSON | Vector của từng đoạn kèm quyền và nhãn | Tìm k láng giềng gần theo cosine trên chỉ mục HNSW, lọc payload ngay trong truy vấn |
| Neo4j 5 | NoSQL – đồ thị | Nút, cạnh có nhãn và thuộc tính | Tài liệu, đoạn, thực thể, khẳng định, bản thể, luật (Chương 4) | Truy vấn nhiều bước nhảy và suy diễn bằng Cypher |
| Redis 7 | NoSQL – khóa – giá trị | Khóa → giá trị, có thời hạn | Bộ đếm tần suất, bộ đệm câu trả lời | `INCR` nguyên tử, tự hết hạn, độ trễ dưới mili giây |

*Bảng 2.10. Lựa chọn SQL và NoSQL cho từng loại dữ liệu.*

PostgreSQL là nguồn dữ liệu gốc; Qdrant và Neo4j dựng lại được từ `document_chunks` và tệp gốc, Redis chỉ chứa dữ liệu tạm. Mỗi đoạn có một `chunk_id` dùng chung ở cả ba kho.

### 2.10.2. Sơ đồ thực thể – quan hệ

Sơ đồ tổng thể (Hình 2.24) gồm các bảng nghiệp vụ của bốn cơ sở dữ liệu, mỗi bảng chỉ hiện khóa và cột tham chiếu; bảng thuộc cơ sở dữ liệu nào xem ở sơ đồ của từng dịch vụ (Hình B.5 đến Hình B.8, Phụ lục B.4). Quan hệ không nhãn là khóa ngoại trong cùng một cơ sở dữ liệu, xóa theo dây chuyền (`ON DELETE CASCADE`). Bốn quan hệ có nhãn là tham chiếu theo giá trị giữa hai cơ sở dữ liệu, không có khóa ngoại: `user_directory` là bản sao chỉ đọc của `users`; tài liệu, phiên hỏi đáp và trích dẫn trỏ tới người dùng hoặc đoạn qua `owner_email`, `user_email`, `chunk_id`.

![ERD tổng thể](assets/vp/H2_14_erd_tong_the.png)

*Hình 2.24. Sơ đồ thực thể – quan hệ tổng thể của bốn cơ sở dữ liệu.*

Ràng buộc và miền giá trị của các bảng, payload của Qdrant và các khóa Redis ở Phụ lục B.5; lược đồ đồ thị của Neo4j ở mục 4.5.2.

### 2.10.3. Nhất quán giữa các kho

Hệ thống không dùng giao dịch phân tán. Trong mỗi cơ sở dữ liệu, giao dịch cục bộ đảm bảo nhất quán; giữa các dịch vụ và các kho, dữ liệu nhất quán sau một khoảng trễ ngắn (eventual consistency) theo năm quy tắc:

1. Ghi idempotent: point id là UUIDv5 của `chunk_id`, nạp lại thì ghi đè chứ không nhân bản; bên nhận sự kiện bỏ qua mã sự kiện đã xử lý.
2. Thay đổi và sự kiện được ghi trong cùng một giao dịch nhờ bảng outbox.
3. Thứ tự xóa an toàn: xóa vector và nút đồ thị trước; ai-service xác nhận xong mới xóa dữ liệu quan hệ.
4. Bản cũ chỉ rời chỉ mục khi bản mới sẵn sàng: vector bản cũ chỉ bị xóa sau khi bản mới đã `INGESTED` và được duyệt; quay về bản cũ thì ghi lại vector trước rồi mới đổi cờ.
5. Dựng lại được: Qdrant và Neo4j được dựng lại từ PostgreSQL và tệp gốc bằng cách nạp lại.

## 2.11. Thiết kế giao diện lập trình (API)

Mỗi dịch vụ công bố API REST qua api-gateway, gom thành các nhóm Xác thực, Tài khoản, Người dùng, Tài liệu, Quản trị tài liệu, Tiến trình nạp, AI, Lịch sử, Đề xuất, Nghỉ phép, Yêu cầu IT, Thông báo và thống kê; danh sách đầy đủ kèm quyền gọi ở Bảng B.6 và Bảng B.7 (Phụ lục B.6).

Các dịch vụ gọi nhau qua `/internal/*` của identity-service và `/api/v1/*` của ai-service, đều đòi hỏi `X-Internal-Token`.

Quy ước chung: JSON UTF-8, tải tệp bằng `multipart/form-data`, xác thực bằng `Authorization: Bearer <JWT>`; lỗi có dạng `{"message": "..."}` với mã `400`, `401`, `403`, `404` (kể cả tài nguyên không được phép xem), `409`, `413`, `429`, `502`, `503`; tác vụ dài trả `202` kèm `taskId`.

## 2.12. Thiết kế giao diện

Giao diện là ứng dụng trang đơn viết bằng React, gồm thanh điều hướng bên trái theo vai trò, thanh tiêu đề, vùng nội dung và thanh trạng thái dịch vụ AI (Hình 2.25). Mọi vai trò có Tổng quan, Trợ lý AI, Tìm kiếm, Kho tài liệu, Nghỉ phép, Yêu cầu IT và Hồ sơ; Quản lý có thêm Tải tài liệu, Phê duyệt nghỉ phép, Đề xuất và Thống kê; Hỗ trợ IT có Hàng đợi IT; Quản trị viên có thêm Duyệt tài liệu, Người dùng và Giám sát AI. Màn hình của năm chức năng chính được trình bày ở mục 6.4.

![Bố cục chung {h=9}](assets/ui/06_tong_quan.png)

*Hình 2.25. Bố cục chung của giao diện.*

Quyền theo vai trò của giao diện được khai báo một lần (`ROLE_RULES` trong `permissions.ts`) và dùng chung cho bộ định tuyến, thanh điều hướng và các nút; dịch vụ phía sau vẫn kiểm tra vai trò ở mỗi yêu cầu.

## 2.13. KẾT LUẬN

Chương đã thiết kế EAKWP theo microservice: api-gateway, bốn dịch vụ Java và ai-service, mỗi dịch vụ một cơ sở dữ liệu, trao đổi qua REST và RabbitMQ. Sáu module, 47 chức năng được mô tả bằng use case; ba chức năng chính được trình bày đủ kịch bản, biểu đồ tuần tự, hoạt động, trạng thái, lớp phân tích theo BCE và lớp thiết kế chi tiết sinh từ mã nguồn, kèm bảng truy vết từ thao tác phân tích tới phương thức; hai chức năng còn lại ở Phụ lục A. Biểu đồ lớp thực thể pha phân tích và pha thiết kế của toàn hệ thống nối kết quả phân tích với mã nguồn. PostgreSQL giữ dữ liệu gốc; Qdrant, Neo4j, Redis giữ dữ liệu dẫn xuất.

<!-- PAGEBREAK -->
