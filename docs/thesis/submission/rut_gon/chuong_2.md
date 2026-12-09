# CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG EAKWP THEO KIẾN TRÚC MICROSERVICE

Chương này phân tích yêu cầu và thiết kế EAKWP bằng UML. Trước hết chương xác định tác nhân, yêu cầu và kiến trúc microservice của hệ thống; tiếp đó mô hình hóa chức năng bằng biểu đồ use case; ba chức năng chính (Hỏi đáp có trích dẫn; Tải lên, nạp và duyệt tài liệu; Gửi và duyệt đơn nghỉ phép) được trình bày đủ từ kịch bản, biểu đồ lớp phân tích, trạng thái, lớp thiết kế chi tiết, hoạt động tới biểu đồ tuần tự và bảng truy vết tới mã nguồn, sau biểu đồ gói và biểu đồ lớp thực thể của toàn hệ thống; sau cùng là cơ sở dữ liệu và API. Hai chức năng chính còn lại, các biểu đồ của từng dịch vụ và bố cục giao diện được đặt ở Phụ lục A và B.

## 2.1. Vấn đề đặt ra và phạm vi giải quyết

EAKWP (Enterprise AI Knowledge Workspace Platform) là trợ lý tri thức nội bộ của doanh nghiệp. Nhân viên đặt câu hỏi bằng tiếng Việt; hệ thống trả lời dựa trên tài liệu của công ty và chỉ ra đúng đoạn, đúng trang làm căn cứ. Chương này phân tích yêu cầu và thiết kế hệ thống theo UML [@uml], xoay quanh sáu vấn đề ở Bảng 2.1.

| Mã | Vấn đề | Mục giải quyết |
| :--- | :--- | :--- |
| P1 | Chia hệ thống thành những dịch vụ nào, các dịch vụ trao đổi với nhau ra sao? | 2.3 |
| P2 | Ai dùng hệ thống, mỗi vai trò làm được gì, chức năng thuộc module nào? | 2.2; Phụ lục A.3–A.4 |
| P3 | Luồng chuẩn và luồng ngoại lệ của từng chức năng chính? | 2.4–2.6; Phụ lục A.5 |
| P4 | Các lớp và dịch vụ phối hợp theo trình tự nào; tác vụ chạy lâu được xử lý thế nào? | 2.3–2.7; Phụ lục A.6–A.8 |
| P5 | Dữ liệu nghiệp vụ, vector và đồ thị lưu ở đâu; giữ nhất quán giữa các kho bằng cách nào? | 2.7 |
| P6 | Mỗi dịch vụ công bố API nào, ai được gọi, lỗi trả về theo quy ước nào? | 2.7.4 |

*Bảng 2.1. Sáu vấn đề thiết kế của chương.*

## 2.2. Yêu cầu hệ thống và mô hình use case

### 2.2.1. Tác nhân

| Tác nhân | Vai trò trong hệ thống | Quyền chính |
| :--- | :--- | :--- |
| Người dùng | `EMPLOYEE` | Đăng nhập, xem tài liệu được phép, hỏi đáp có trích dẫn, tìm kiếm, xem tệp gốc, xem lịch sử hội thoại và đánh giá câu trả lời; gửi đơn nghỉ phép, gửi yêu cầu IT |
| Hỗ trợ IT | `IT_SUPPORT`, kế thừa Người dùng | Tiếp nhận, phân loại lại và xử lý yêu cầu IT; xem gợi ý xử lý lấy từ kho tri thức |
| Quản lý | `MANAGER`, kế thừa Người dùng | Quản lý một đội ngũ: duyệt đơn nghỉ và xem thống kê của nhân viên mình quản lý trực tiếp; tải lên tài liệu mới và phiên bản mới của tài liệu mình phụ trách (chờ quản trị viên duyệt); duyệt đề xuất câu hỏi kiểm thử |
| Quản trị viên | `ADMIN`, kế thừa Quản lý | Quản lý tài khoản, gán quản lý trực tiếp; duyệt mọi phiên bản tài liệu (được tự duyệt bản mình tải lên), gắn nhãn, ngừng hiệu lực, xóa tài liệu; duyệt đơn nghỉ của người chưa có quản lý; giám sát AI, xem vết xử lý của Agent; quản trị cơ sở tri thức; thấy mọi tài liệu |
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
4. M4. Hỏi đáp và tìm kiếm: hỏi đáp có trích dẫn trên mọi tài liệu được phép đọc, quy định nội bộ được ưu tiên và nguồn bên ngoài có cảnh báo; tìm kiếm ngữ nghĩa, xem bằng chứng trên tệp gốc, lịch sử hội thoại; quản trị viên xem vết xử lý của Agent.
5. M5. Giám sát và tri thức: trạng thái dịch vụ AI, nhật ký và giám sát truy vấn, quản trị cơ sở tri thức đồ thị, đánh giá truy xuất, duyệt đề xuất câu hỏi kiểm thử.
6. M6. Nghiệp vụ văn phòng: đơn nghỉ phép do quản lý trực tiếp duyệt; yêu cầu hỗ trợ IT được AI đề xuất phân loại và được gợi ý cách xử lý từ kho tri thức; thông báo thời gian thực; thống kê đội ngũ.

### 2.2.3. Yêu cầu phi chức năng

Yêu cầu phi chức năng gồm chín nhóm: bảo mật (JWT ký HMAC hạn 1 giờ, mật khẩu băm BCrypt, khóa tài khoản có hiệu lực ngay), phân quyền dữ liệu kể cả trong câu trả lời AI, an toàn AI, đáp ứng và tin cậy (tác vụ nạp lưu bền, sự kiện qua outbox), chống lạm dụng (30 yêu cầu/phút/người), thông báo kịp thời, truy vết và triển khai bằng một lệnh. Yêu cầu và cách đáp ứng từng nhóm ở Bảng A.1 (Phụ lục A.1).

### 2.2.4. Biểu đồ use case tổng quan

![Use case tổng quan](assets/vp/H2_3_use_case_tong_quan.png)

*Hình 2.1. Biểu đồ use case tổng quan của hệ thống EAKWP.*

47 chức năng được gom thành 15 use case mức cao. Hỗ trợ IT và Quản lý kế thừa Người dùng, Quản trị viên kế thừa Quản lý (Bảng 2.2). Dịch vụ AI tham gia nạp tài liệu, hỏi đáp, tìm kiếm, quản trị đồ thị và hai bước của yêu cầu IT (đề xuất phân loại, gợi ý xử lý); LLM tham gia hỏi đáp. Use case chi tiết của từng module (Hình A.3 đến Hình A.8) ở Phụ lục A.4.

## 2.3. Kiến trúc hệ thống

### 2.3.1. Nguyên tắc phân rã

Kiến trúc microservice chia ứng dụng thành các dịch vụ nhỏ, triển khai độc lập, mỗi dịch vụ quanh một năng lực nghiệp vụ và sở hữu dữ liệu của riêng nó. EAKWP được phân rã theo bốn nguyên tắc.

Thứ nhất, ranh giới dịch vụ trùng với ranh giới ngữ cảnh nghiệp vụ (bounded context). Tài khoản và quyền là một ngữ cảnh (identity-service); tài liệu, phiên bản và việc duyệt là một ngữ cảnh (document-service); hội thoại với trợ lý, bộ đệm và nhật ký AI là một ngữ cảnh (assistant-service); các nghiệp vụ văn phòng và thông báo là ngữ cảnh thứ tư (workplace-service). Phần AI (OCR, mô hình nhúng, đồ thị, Agent) viết bằng Python thành ai-service.

Thứ hai, mỗi dịch vụ có cơ sở dữ liệu riêng (database per service) [@richardson]. Bốn dịch vụ Java dùng bốn cơ sở dữ liệu `identity_db`, `document_db`, `assistant_db`, `workplace_db` trên cùng một máy chủ PostgreSQL; không dịch vụ nào đọc bảng của dịch vụ khác. Qdrant và Neo4j thuộc ai-service. Cần dữ liệu của dịch vụ khác thì gọi API hoặc giữ bản sao cập nhật bằng sự kiện.

Thứ ba, người dùng chỉ đi qua một cổng (API gateway) [@richardson]. api-gateway chuyển yêu cầu tới đúng dịch vụ, kiểm tra tài khoản một lần ở cửa vào và gắn mã yêu cầu để truy vết.

Thứ tư, thay đổi được lan truyền bằng sự kiện bất đồng bộ. Truy vấn cần trả lời ngay (hỏi đáp, trích xuất tệp) dùng REST đồng bộ; còn thông tin “đã có thay đổi” (người dùng được sửa, chỉ mục vector đổi, có phiên bản chờ duyệt) đi qua RabbitMQ.

### 2.3.2. Các dịch vụ

![Kiến trúc microservice của EAKWP](assets/vp/H2_1_kien_truc_microservice.png)

*Hình 2.2. Kiến trúc microservice của EAKWP.*

Hàng trên của Hình 2.2 là đường vào: trình duyệt tải ứng dụng React từ frontend (Nginx), mọi lời gọi `/api` và `/ws` được Nginx chuyển tới api-gateway. Hàng giữa là bốn dịch vụ Java, mỗi dịch vụ nối với cơ sở dữ liệu của mình và với RabbitMQ. Hàng dưới là ai-service cùng các kho của nó; document-service, assistant-service và workplace-service gọi ai-service qua HTTP nội bộ. Phiên bản công nghệ, cổng và dữ liệu sở hữu của từng container ở Bảng A.2; toàn bộ chạy bằng Docker Compose trên một máy chủ, biểu đồ triển khai ở Hình A.1 (Phụ lục A.2).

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

### 2.3.4. Kiến trúc phân tầng

![Kiến trúc phân tầng {h=11}](assets/vp/TK2_1_kien_truc_phan_tang.png)

*Hình 2.3. Kiến trúc phân tầng của EAKWP.*

Mỗi dịch vụ được tổ chức theo kiến trúc phân tầng (Hình 2.3): mỗi tầng chỉ gọi tầng ngay dưới; dịch vụ Java gọi ai-service qua các lớp client ở tầng 4; frontend chỉ gọi api-gateway. Lớp và phương thức chính của từng tầng ở Bảng B.1 (Phụ lục B.1).

### 2.3.5. Biểu đồ gói

Biểu đồ gói (Hình 2.4) cho thấy mã nguồn được tổ chức thế nào. Mỗi gói ngoài là một thành phần triển khai: frontend, api-gateway, bốn dịch vụ Java, thư viện dùng chung platform-common và ai-service; bên trong là các gói thật của nó: gói Java dưới `com.tho.enterpriseai` (ví dụ `leave`, `ticket`, `approval` của workplace-service), thư mục của `frontend/src` và gói Python của `ai-service/app`. Trong mỗi dịch vụ, mã được chia gói theo nghiệp vụ; controller, service, repository và lớp thực thể của một nghiệp vụ nằm chung một gói, nên các tầng ở Hình 2.3 nằm bên trong từng gói. Mũi tên nét đứt là phụ thuộc: REST giữa frontend, api-gateway, các dịch vụ và ai-service; AMQP khi một dịch vụ nhận sự kiện của dịch vụ khác, tên sự kiện ghi trên mũi tên (Bảng 2.3); import khi dịch vụ dùng lớp của platform-common. Gói và phụ thuộc được lấy từ cây thư mục và mã nguồn; cách các thành phần được đặt lên máy chủ ở biểu đồ triển khai (Hình A.1, Phụ lục A.2).

![Biểu đồ gói](assets/vp/TK2_0_bieu_do_goi.png)

*Hình 2.4. Biểu đồ gói của EAKWP.*

### 2.3.6. Quy ước biểu đồ lớp

Biểu đồ lớp phân tích của mỗi chức năng chỉ gồm lớp biên và lớp thực thể. Mỗi màn hình (trang, khung hoặc hộp thoại của giao diện React) là một lớp biên; thuộc tính của nó là các thành phần trên màn hình, có tiền tố `in` (ô nhập), `out` (vùng hiển thị) hoặc `sub` (nút gửi); lớp biên không có phương thức. Phương thức đặt ở lớp thực thể mà kết quả của nó liên quan; nếu kết quả không thuộc một thực thể thì đặt ở thực thể của tham số vào. Lớp thực thể mang tên khái niệm nghiệp vụ (`Document`, `ChatMessage`, `LeaveRequest`…), không mang hậu tố `Entity` của mã, và ứng với một lớp thực thể JPA hoặc một nhãn nút trong Neo4j; thuộc tính chưa ghi kiểu, không có id và khóa ngoại, vì tham chiếu sang lớp khác đã là liên kết. Liên kết giữa các lớp thực thể có bội số ở hai đầu và không ghi tên, trừ khi hai lớp có hai liên kết (người gửi `user` và người duyệt `approver` của đơn nghỉ) hoặc một lớp liên kết với chính nó (`manager` của `User`); hình thoi đặc (hợp thành) dùng khi phần không tồn tại tách khỏi toàn thể, như tin nhắn của một phiên hay đoạn của một phiên bản. Quan hệ giữa các lớp thực thể trong biểu đồ của từng chức năng trùng với biểu đồ lớp thực thể toàn hệ thống (mục 2.3.7). Biểu đồ lớp không vẽ tác nhân, không có stereotype và ghi chú; lớp biên nối với lớp thực thể nó dùng và với màn hình nó mở bằng đường liên kết. Thuộc tính, thành phần giao diện và phương thức lấy đúng theo mã nguồn: tên phương thức là tên phương thức hiện thực nó ở pha thiết kế.

Biểu đồ lớp thiết kế chi tiết theo cách của mẫu môn học: ba tầng, từ màn hình xuống controller, lớp truy cập dữ liệu rồi lớp thực thể. Màn hình (trang React) giữ các thành phần có tiền tố `in`, `out`, `sub` như ở pha phân tích, kèm kiểu là thành phần Ant Design hoặc kiểu TypeScript của nó. Controller nhận yêu cầu của màn hình, đóng vai trang `do*.jsp` của mẫu, và chỉ hiện các phương thức public mà màn hình gọi. Lớp truy cập dữ liệu đóng vai lớp DAO: repository kế thừa `JpaRepository<T, ID>` như mỗi DAO của mẫu kế thừa lớp `DAO`; cùng tầng này là các client gọi ai-service, kho tệp đính kèm, bộ đệm và bộ đếm trên Redis. Mỗi lớp truy cập dữ liệu chỉ hiện phương thức mà chức năng dùng; `JpaRepository<T, ID>` chỉ hiện phương thức kế thừa được dùng. Lớp nghiệp vụ (service) nằm giữa controller và lớp truy cập dữ liệu không được vẽ, như trong mẫu: controller phụ thuộc mọi lớp truy cập dữ liệu mà phương thức của nó dùng tới qua service, còn đường gọi qua service được trình bày ở biểu đồ tuần tự và bảng truy vết. Công cụ sinh biểu đồ đọc trực tiếp tệp Java và Python, lần theo lời gọi để tính các phụ thuộc đó, và dừng lại nếu một thành phần được nêu không còn trong mã, nên biểu đồ luôn khớp với mã. Lớp không mang stereotype; thuộc tính, tham số và giá trị trả về đều có kiểu; `+` là public, `-` private. Một mô-đun Python được vẽ thành lớp mang tên tệp, các hàm là phương thức. Các đường nối đều là ký hiệu UML chuẩn: phụ thuộc (nét đứt, mũi tên mở) từ màn hình tới controller, từ controller tới lớp truy cập dữ liệu, từ repository tới lớp thực thể nó đọc ghi, và từ client tới mô-đun của ai-service, ghi đường dẫn HTTP trên mũi tên; tổng quát hóa (tam giác rỗng) từ repository tới `JpaRepository<T, ID>`; liên kết giữa các lớp thực thể giữ bội số và hình thoi đặc của pha phân tích, kèm tên trường hiện thực nó. Phương thức có hơn ba tham số được rút gọn bằng “…”.

Độ chính xác của các biểu đồ được kiểm tra tự động: mỗi lần dựng, công cụ `verify_diagrams.py` đối chiếu mọi tên trên biểu đồ với mã nguồn và dừng lại nếu có chỗ lệch. Thành phần màn hình được so với tệp React; thuộc tính và phương thức với lớp Java, Python; tên quan hệ với trường hoặc quan hệ Neo4j; phụ thuộc trong biểu đồ gói với tuyến của api-gateway, client và hàng đợi; bảng và cột của sơ đồ thực thể – quan hệ với migration Flyway; ở biểu đồ lớp thiết kế, kiểu thuộc tính của màn hình với tệp React, mỗi liên kết với trường của lớp, mỗi tổng quát hóa với kiểu cha, mỗi phụ thuộc của repository với lớp thực thể nó được khai báo, mỗi nhãn phụ thuộc với đường dẫn trong mã. Khi biểu đồ và mã khác nhau, mã được coi là đúng. Kết quả ở Bảng B.8.

Mục 2.4 đến 2.6 trình bày đủ ba chức năng chính theo cùng thứ tự: kịch bản, biểu đồ lớp phân tích, biểu đồ trạng thái, biểu đồ lớp thiết kế chi tiết, biểu đồ hoạt động, biểu đồ tuần tự và bảng truy vết từ phương thức trên lớp thực thể tới mã. Hai chức năng chính còn lại, Đăng nhập và Gửi, xử lý yêu cầu IT, được trình bày theo cùng cách ở Phụ lục A.5 đến A.8 và B.2.

### 2.3.7. Lớp thực thể của toàn hệ thống

Trước khi đi vào từng chức năng, biểu đồ lớp thực thể pha phân tích của toàn hệ thống (Hình 2.5) cho mô hình chung mà biểu đồ lớp phân tích của mọi chức năng ở mục 2.4 đến 2.6 dùng lại. `User` là trung tâm: mỗi người dùng có nhiều phiên hỏi đáp, đơn nghỉ, yêu cầu IT, thông báo và dòng nhật ký AI, và có thể có một quản lý trực tiếp (liên kết `manager` của `User` với chính nó). Một `Document` gồm ít nhất một `DocumentVersion`, mỗi phiên bản chia thành các `DocumentChunk` và được xử lý qua các `IngestionTask`; `ChatCitation` nối một tin nhắn với đoạn được trích, và `Claim` trong KB được rút từ đoạn (`ASSERTS`). `Approval` ghi quyết định cho cả đơn nghỉ và yêu cầu IT qua cặp `requestType`, `requestId`. `AgentRule` là luật của Agent lưu trong KB. Mỗi lớp có cùng danh sách thuộc tính ở mọi biểu đồ lớp phân tích; đủ các trường ở pha thiết kế (Hình 2.6).

![Biểu đồ lớp thực thể {h=13}](assets/vp/PT_4_lop_thuc_the.png)

*Hình 2.5. Biểu đồ lớp thực thể pha phân tích của toàn hệ thống.*

Ở pha thiết kế, mỗi lớp thực thể phân tích trở thành một lớp thực thể JPA của dịch vụ sở hữu dữ liệu đó, mang tên của mã (`ChatMessage` thành `ChatMessageEntity`, `User` giữ nguyên); tên lớp, tên và kiểu thuộc tính lấy từ mã nguồn, `-` là private, `+` là public. Biểu đồ toàn hệ thống (Hình 2.6) đặt các lớp của mỗi dịch vụ trong một gói và hiện đủ thuộc tính có kiểu; liên kết trong một dịch vụ giữ bội số và hình thoi của pha phân tích, kèm tên trường hiện thực nó.

So với pha phân tích có ba thay đổi. `User` của pha phân tích tách thành hai lớp cùng tên: `User` của identity-service, giữ mật khẩu, và bản sao của workplace-service, cập nhật bằng sự kiện `user.upserted`. Liên kết qua ranh giới dịch vụ là tham chiếu theo giá trị (email người dùng, mã đoạn), không phải khóa ngoại; Hình 2.6 vẽ hai tham chiếu như vậy bằng đường phụ thuộc: `User` của workplace-service phụ thuộc `User` của identity-service (sự kiện `user.upserted`), `ChatCitationEntity` phụ thuộc `DocumentChunkEntity` (`chunkId`). Trong một dịch vụ, document-service và assistant-service giữ khóa của lớp cha dưới dạng `UUID`, còn workplace-service ánh xạ thẳng quan hệ tới `User`; `OutboxEvent` và `ProcessedEvent` thuộc thư viện dùng chung platform-common, mỗi dịch vụ có bảng riêng.

![Lớp thực thể pha thiết kế toàn hệ thống](assets/vp/TK3_1_lop_thuc_the_he_thong.png)

*Hình 2.6. Biểu đồ lớp thực thể pha thiết kế của toàn hệ thống.*

Phương thức trên lớp thực thể ở pha phân tích được hiện thực ở tầng nghiệp vụ (service) và tầng truy cập dữ liệu (repository) của pha thiết kế (Bảng 2.5, Bảng 2.7, Bảng 2.9); lớp thực thể JPA chỉ giữ dữ liệu và ràng buộc. Bảng B.2 và Bảng B.3 (Phụ lục B.3) nối cả năm chức năng chính từ lớp phân tích sang lớp thiết kế, API và dữ liệu.

## 2.4. Chức năng Hỏi đáp có trích dẫn

Hỏi đáp có trích dẫn là chức năng cốt lõi: người dùng hỏi bằng tiếng Việt, hệ thống trả lời từ tài liệu nội bộ và chỉ ra đoạn làm căn cứ (Bảng 2.4).

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng; Dịch vụ AI; LLM |
| Trước / sau | Đăng nhập, có tài liệu đã duyệt mà người dùng được đọc / Câu trả lời có trích dẫn hoặc lời từ chối; câu hỏi, câu trả lời và trích dẫn được lưu vào phiên; một dòng `ai_audit_logs` |
| Luồng chuẩn | 1. Nhập câu hỏi.<br>2. `POST /api/ai/chat` qua gateway tới assistant-service.<br>3. `ChatHistoryService` đọc hai lượt hỏi–đáp gần nhất của phiên làm ngữ cảnh.<br>4. `AiGatewayService` tăng bộ đếm Redis, đặt phạm vi Chung, gắn vai trò từ token.<br>5. Câu hỏi độc lập đã có trong bộ đệm: trả ngay.<br>6. ai-service giao cho Agent: nhận diện câu hỏi, chọn luật, chọn công cụ.<br>7. Truy xuất Qdrant và Neo4j có lọc quyền, ưu tiên tài liệu nội bộ, chấm lại, chọn bằng chứng.<br>8. LLM được phép theo độ mật tài liệu viết câu trả lời có trích dẫn; bộ kiểm định đối chiếu với đoạn trích.<br>9. Ghi nhật ký, lưu bộ đệm nếu có trích dẫn; lưu tin nhắn và trích dẫn vào phiên.<br>10. Giao diện hiển thị câu trả lời, trích dẫn (vết Agent chỉ hiện với quản trị viên); bấm trích dẫn để mở tệp gốc tại đoạn được tô. |
| Ngoại lệ | 4a. `429` “Bạn gửi quá nhiều yêu cầu, vui lòng thử lại sau một phút.” (nhật ký `RATE_LIMITED`).<br>6a. ai-service không phản hồi: `502` (nhật ký `ERROR`).<br>7a. Không đủ bằng chứng: từ chối, không gọi LLM.<br>8a. Không có LLM hoặc LLM lỗi: trả trích đoạn nguyên văn.<br>8b. Câu hỏi có dấu hiệu chèn lệnh: gắn cờ, ghi nhật ký, không lưu bộ đệm. |

*Bảng 2.4. Kịch bản chức năng hỏi đáp.*

Biểu đồ lớp phân tích (Hình 2.7) gồm hai lớp biên và tám lớp thực thể. `ChatPage` là màn hình hỏi đáp: ô nhập câu hỏi (`inInput`), danh sách tin nhắn và phiên (`outMessages`, `outSessions`), các nút gửi, đánh giá, mở cuộc trò chuyện mới, chọn phiên và mở trích dẫn (`sub…`); bấm một trích dẫn mở `CitationModal`, nơi hiện tệp gốc đã tô sáng (`outPdf`). Phương thức đặt ở lớp thực thể mà kết quả của nó thuộc về: `ChatMessage.ask()` trả câu trả lời kèm trích dẫn, `contextOf()` lấy các lượt trước của phiên, `feedback()` ghi đánh giá; `ChatSession` cho danh sách phiên (`mySessions()`, `session()`); `DocumentChunk.retrieve_hits()` truy xuất đoạn và `renderChunkPdf()` dựng trang PDF có tô sáng; `AgentRule.select_agent_rule()` chọn luật cho Agent, `Claim.attribute_values()` đọc dữ kiện, `AiAuditLog.audit()` ghi nhật ký. Mỗi `ChatMessage` thuộc một `ChatSession` của một `User` và gồm các `ChatCitation`, mỗi trích dẫn trỏ tới một đoạn; mỗi đoạn khẳng định các `Claim`; mỗi `AiAuditLog` thuộc một `User`.

![Biểu đồ lớp phân tích của chức năng Hỏi đáp có trích dẫn {h=8.8}](assets/vp/PT_1_bce_hoi_dap.png)

*Hình 2.7. Biểu đồ lớp phân tích chức năng hỏi đáp.*

Ở pha thiết kế (Hình 2.8), `ChatPage` gửi câu hỏi tới `AiGatewayController.chat` của assistant-service. Controller phụ thuộc các lớp truy cập dữ liệu mà câu hỏi đi qua: `AiRateLimiter` (bộ đếm trên Redis), `AiAnswerCache` (bộ đệm câu trả lời), `AiGatewayClient` (gọi `POST /api/v1/chat/ask` của ai-service) và các repository ghi nhật ký, phiên, tin nhắn, trích dẫn. Các phương thức của lớp thực thể phân tích ở trên (`ask`, `contextOf`, `audit`…) nằm ở `ChatHistoryService` và `AiGatewayService` giữa controller và các lớp đó, theo đường gọi ở Bảng 2.5. Xem lịch sử, đánh giá câu trả lời và mở trang trích dẫn (`ChatHistoryController`, `DocumentController.chunkHighlightedPdf`) ở Hình B.1 (Phụ lục B.2). Phía sau `chat.py`, ai-service giao câu hỏi cho Agent: nhận diện câu hỏi, chọn luật, truy xuất bằng chứng rồi gọi LLM (Bảng 2.5).

![Biểu đồ lớp thiết kế hỏi đáp {xoay}](assets/vp/TK2_4_lop_backend_hoi_dap.png)

*Hình 2.8. Biểu đồ lớp thiết kế chức năng hỏi đáp.*

Biểu đồ hoạt động (Hình 2.9) chia bốn làn theo bên thực hiện: Người dùng, Frontend, Backend (api-gateway và assistant-service) và ai-service.

![Hoạt động hỏi đáp {h=13.6}](assets/vp/HD_hoi_dap.png)

*Hình 2.9. Biểu đồ hoạt động chức năng hỏi đáp.*

Hình 2.10 là biểu đồ tuần tự đi theo các bước của Bảng 2.4: từ trang ChatPage qua api-gateway (kiểm tra tài khoản ở identity-service) tới ChatHistoryService và AiGatewayService của assistant-service, dùng Redis cho bộ đếm và bộ đệm, gọi ai-service rồi lưu lượt hỏi–đáp vào assistant_db. Thông điệp trả về vẽ nét đứt, nhánh rẽ đặt trong khối `alt`, vòng lặp trong khối `loop`.

![Tuần tự hỏi đáp](assets/vp/H2_11_tuan_tu_hoi_dap.png)

*Hình 2.10. Biểu đồ tuần tự chức năng hỏi đáp.*

Bảng 2.5 nối từng phương thức trên Hình 2.7 với lớp và đường gọi hiện thực nó.

| Lớp trên Hình 2.7 | Phương thức | Hiện thực trong mã |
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

*Bảng 2.5. Truy vết chức năng hỏi đáp.*

## 2.5. Chức năng Tải lên, nạp và duyệt tài liệu

Chức năng này đưa tri thức vào hệ thống: quản lý tải tài liệu lên, hệ thống nạp nền, quản trị viên duyệt trước khi trợ lý được dùng (Bảng 2.6).

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản lý hoặc Quản trị viên (tải lên); Quản trị viên (duyệt); Dịch vụ AI |
| Trước / sau | Đăng nhập `MANAGER` hoặc `ADMIN`, có tệp / Có tài liệu, phiên bản 1 và nhiệm vụ nạp; quản lý tải lên thì là người phụ trách; nạp xong thì phiên bản ở trạng thái chờ duyệt và chỉ được trợ lý dùng sau khi quản trị viên duyệt |
| Luồng chuẩn | 1. Nhập mã, tiêu đề, danh mục, vai trò được đọc (trống là `*`), nhãn; chọn tệp.<br>2. `POST /api/documents/upload` (multipart).<br>3. Kiểm tra mã chưa tồn tại.<br>4. Kiểm tra tệp: đuôi được hỗ trợ, byte đầu khớp đuôi (`%PDF-` cho PDF, ZIP cho DOCX/XLSX, không có byte NUL cho văn bản), không quá 25 MB; lưu với tên UUID, tính SHA-256.<br>5. Lưu tài liệu, phiên bản số 1 (`PROCESSING`, chờ duyệt) và nhiệm vụ nạp trong một giao dịch.<br>6. Giao nhiệm vụ cho hàng đợi nạp, trả ngay `202` kèm mã nhiệm vụ.<br>7. Giao diện hiển thị tiến trình.<br>8. Nạp xong bước 3, phiên bản `INGESTED` chờ duyệt; quản trị viên nhận thông báo.<br>9. Quản trị viên bấm Duyệt: phiên bản được ghi vào Qdrant, Neo4j và thành hiện hành; người tải lên nhận thông báo kết quả. |
| Ngoại lệ | 3a. `409` “Mã tài liệu đã tồn tại.”<br>4a. `400` “Vui lòng chọn tệp tài liệu.”<br>4b. `400` “Chỉ hỗ trợ tệp PDF, Word (.docx), Excel (.xlsx), Markdown, HTML hoặc văn bản (.txt).”<br>4c. `400` “Nội dung tệp không khớp với định dạng .pdf.”<br>4d. `413` “Tệp vượt quá 25 MB.”<br>5a. Lỗi khi lưu: xóa tệp vừa ghi.<br>7a. Lỗi khi nạp: phiên bản `FAILED` kèm lý do.<br>9a. Từ chối (bắt buộc lý do): phiên bản `REJECTED`, không được dùng; người tải lên nhận lý do.<br>9b. Quản lý gọi duyệt hoặc từ chối: `403` “Chỉ quản trị viên được duyệt tài liệu.”<br>9c. Quản trị viên tự duyệt khi cấu hình bắt buộc người duyệt thứ hai: `403`. |

*Bảng 2.6. Kịch bản chức năng nạp tài liệu.*

Biểu đồ lớp phân tích (Hình 2.11) gồm ba lớp biên và bốn lớp thực thể. `UploadPage` có các ô nhập mã, tiêu đề, danh mục, mức ràng buộc, độ mật, vai trò được đọc, người phụ trách và tệp (`in…`), vùng tiến trình nạp (`outTask`) và nút tải lên (`subUpload`). `ReviewQueuePage` hiện các phiên bản chờ duyệt (`outPending`) và nút duyệt; từ đó mở `GovernancePanel` của tài liệu để duyệt hoặc từ chối kèm lý do (`inReason`). `Document.upload()` tạo tài liệu; các phương thức về một phiên bản (lưu tệp `store`, thêm phiên bản `uploadVersion`, nạp lại `retry`, lấy danh sách chờ duyệt `pending`, duyệt `approve`, từ chối `reject`, đặt hiện hành `markCurrent`) nằm ở `DocumentVersion`; nhiệm vụ nạp (`status`, `submit`, `sweep`, `process`, `publish`) ở `IngestionTask`; tạo đoạn (`buildAiChunks`) và xóa vector của phiên bản cũ (`dropSupersededVectors`) ở `DocumentChunk`. Một `Document` gồm các `DocumentVersion`; mỗi phiên bản chia thành các `DocumentChunk` và được xử lý qua các `IngestionTask`.

![Biểu đồ lớp phân tích của chức năng Tải lên và nạp tài liệu](assets/vp/PT_2_bce_nap_tai_lieu.png)

*Hình 2.11. Biểu đồ lớp phân tích chức năng nạp tài liệu.*

Phiên bản tài liệu (Hình 2.12) ở trạng thái Đã nạp có ba trạng thái con: chờ duyệt, hiện hành và không hiện hành; phiên bản chờ duyệt chỉ có thể được duyệt hoặc từ chối, chỉ phiên bản hiện hành được nạp lại. Nhiệm vụ nạp (Hình 2.13) được lưu bền trong cơ sở dữ liệu; nhiệm vụ đang xử lý dở khi dịch vụ khởi động lại được giao lại, nhiệm vụ công bố tạo ra khi phiên bản được duyệt bắt đầu từ bước 4.

![Trạng thái phiên bản {h=5.6}](assets/vp/TT_phien_ban.png)

*Hình 2.12. Biểu đồ trạng thái của một phiên bản tài liệu.*

![Trạng thái nhiệm vụ nạp](assets/vp/TT_nhiem_vu_nap.png)

*Hình 2.13. Biểu đồ trạng thái của nhiệm vụ nạp.*

Ở pha thiết kế, tải lên và theo dõi việc nạp (Hình 2.14) đi từ `UploadPage` tới `DocumentController` (`upload`, `uploadVersion`, `retry`) và `IngestionController.status`; duyệt (Hình B.2, Phụ lục B.2) đi từ `ReviewQueuePage` và `GovernancePanel` tới `DocumentReviewController`. `DocumentController` và `DocumentReviewController` đều phụ thuộc bốn repository và hai client gọi ai-service, vì tải lên, nạp lại và phê duyệt đều gửi nhiệm vụ vào hàng đợi nạp, nơi `AiParseClient` trích xuất tệp (`POST /api/v1/extract`) và `AiIngestClient` ghi, xóa vector (`POST /api/v1/ingest`). Các phương thức của lớp thực thể phân tích nằm ở `DocumentService`, `DocumentReviewService`, `IngestionQueue` và `IngestionService` giữa controller và các lớp đó (Bảng 2.7). Quy tắc nghiệp vụ nằm ở phương thức private của các service: `store` kiểm tra đuôi tệp, byte đầu và kích thước; `initialReviewStatus` đặt phiên bản vào trạng thái chờ duyệt; `requireReviewer` và `uploadedByCurrentUser` chặn người không có quyền và việc tự duyệt.

![Biểu đồ lớp thiết kế tải lên và nạp tài liệu {xoay}](assets/vp/TK2_2_lop_backend_tai_lieu.png)

*Hình 2.14. Biểu đồ lớp thiết kế tải lên và nạp tài liệu.*

Biểu đồ hoạt động (Hình 2.15) đi theo các bước của Bảng 2.6, từ lúc chọn tệp tới khi phiên bản được duyệt.

![Hoạt động tải lên và nạp](assets/vp/HD_tai_len_nap.png)

*Hình 2.15. Biểu đồ hoạt động chức năng nạp tài liệu.*

Biểu đồ tuần tự được tách làm hai: tải lên trả ngay mã nhiệm vụ (Hình 2.16), còn nạp, duyệt và công bố chạy nền (Hình 2.17).

![Tuần tự tải lên](assets/vp/SQ_tai_len.png)

*Hình 2.16. Biểu đồ tuần tự chức năng nạp tài liệu (1): tải lên.*

![Tuần tự nạp và duyệt](assets/vp/SQ_nap_duyet.png)

*Hình 2.17. Biểu đồ tuần tự chức năng nạp tài liệu (2): nạp và duyệt.*

| Lớp trên Hình 2.11 | Phương thức | Hiện thực trong mã |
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

*Bảng 2.7. Truy vết chức năng nạp tài liệu.*

## 2.6. Chức năng Gửi và duyệt đơn nghỉ phép

Đây là nghiệp vụ văn phòng có phê duyệt: nhân viên gửi đơn, quản lý trực tiếp duyệt (Bảng 2.8).

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng (gửi); Quản lý trực tiếp hoặc Quản trị viên (duyệt) |
| Trước / sau | Đăng nhập / Đơn `PENDING` được lưu, người duyệt được báo; sau quyết định, đơn `APPROVED` hoặc `REJECTED`, một dòng `approvals`, nhân viên được báo |
| Luồng chuẩn | 1. Mở Nghỉ phép, tab Tạo đơn nghỉ; chọn ngày bắt đầu, ngày kết thúc, nhập lý do. Giao diện hiện số ngày làm việc.<br>2. `POST /api/leave-requests` tới workplace-service.<br>3. Kiểm tra khoảng ngày, đếm ngày làm việc, kiểm tra trùng đơn.<br>4. Tính số dư năm (đã trừ đơn đang chờ) và số ngày không lương.<br>5. Lưu đơn `PENDING`; báo người duyệt: quản lý trực tiếp đang hoạt động, nếu không có thì các quản trị viên.<br>6. Người duyệt mở Phê duyệt nghỉ phép, xem lịch sử đơn của nhân viên, bấm Duyệt hoặc Từ chối kèm ghi chú (`PATCH .../approve`, `.../reject`).<br>7. Kiểm tra quyền, cập nhật đơn, ghi `approvals`, báo nhân viên. |
| Ngoại lệ | 3a. Ngày kết thúc trước ngày bắt đầu, ngày đã qua, kéo sang năm sau, chỉ gồm thứ Bảy, Chủ nhật: `400`.<br>3b. Trùng đơn đang chờ hoặc đã duyệt: `409`.<br>4a. Vượt số dư mà chưa xác nhận: `400 LEAVE_EXCEEDS_BALANCE`; giao diện hỏi xác nhận nghỉ không lương rồi gửi lại.<br>7a. Người duyệt không phải quản lý trực tiếp, không phải quản trị viên, hoặc duyệt đơn của chính mình: `403`.<br>7b. Đơn đã được xử lý hoặc hủy: `409`.<br>Nhân viên hủy đơn còn chờ: `CANCELLED`. |

*Bảng 2.8. Kịch bản chức năng nghỉ phép.*

Biểu đồ lớp phân tích (Hình 2.18) gồm hai lớp biên theo hai vai và bốn lớp thực thể. Nhân viên dùng `LeavePage`: chọn khoảng ngày và nhập lý do (`inRange`, `inReason`), lọc theo trạng thái (`inStatusFilter`), xem số dư và danh sách đơn (`outBalance`, `outFilteredLeaves`), gửi hoặc hủy đơn (`subCreate`, `subCancel`). Quản lý dùng `ApprovalsPage`: xem đơn chờ duyệt và lịch sử (`outPending`, `outHistory`), nhập nhận xét (`inComment`) rồi quyết định (`subDecision`). Các phương thức về đơn nằm ở `LeaveRequest` (`list`, `balance`, `countWorkingDays`, `overlaps`, `create`, `cancel`, `approve`, `reject`); việc ai được duyệt (`canDecide`) và ai nhận thông báo (`approversOf`) nằm ở `User` vì đều xét trên người dùng; mỗi quyết định được ghi bằng `Approval.record()` và báo bằng `Notification.notifyUser()`. Mỗi `LeaveRequest` nối với `User` hai lần, qua người gửi (`user`) và người duyệt (`approver`); liên kết `manager` của `User` với chính nó là quản lý trực tiếp.

![Biểu đồ lớp phân tích của chức năng Gửi và duyệt đơn nghỉ phép {h=13}](assets/vp/PT_6_bce_nghi_phep.png)

*Hình 2.18. Biểu đồ lớp phân tích chức năng nghỉ phép.*

Đơn vượt số dư không bị chặn mà được hỏi lại: nhân viên đồng ý nghỉ không lương phần vượt thì đơn được gửi lại kèm xác nhận. Đơn nghỉ (Hình 2.19) từ Chờ duyệt chuyển sang Đã duyệt, Bị từ chối (người duyệt) hoặc Đã hủy (nhân viên hủy), đều là trạng thái cuối.

![Trạng thái đơn nghỉ phép](assets/vp/TT_don_nghi.png)

*Hình 2.19. Biểu đồ trạng thái của đơn nghỉ phép.*

Ở pha thiết kế (Hình 2.20), `LeavePage` và `ApprovalsPage` gửi yêu cầu tới `LeaveController` của workplace-service; controller phụ thuộc bốn repository mà các phương thức của nó dùng tới: đơn nghỉ, quyết định duyệt, thông báo và người dùng. Các phương thức của lớp thực thể phân tích nằm ở `LeaveService`, `ApprovalLog` và `NotificationService` giữa controller và các repository (Bảng 2.9). Quy tắc của kịch bản là các phương thức của `LeaveService`: `countWorkingDays` (bước 3), `balanceOf` (bước 4), `mayDecide` (bước 7, ngoại lệ 7a), `requirePending` (ngoại lệ 7b); kiểm tra trùng đơn và tính số ngày đã dùng là truy vấn `overlaps` và `sumDays` của `LeaveRequestRepository`.

![Biểu đồ lớp thiết kế chi tiết của chức năng nghỉ phép {h=16.3}](assets/vp/TK2_8_lop_backend_nghi_phep.png)

*Hình 2.20. Biểu đồ lớp thiết kế chức năng nghỉ phép.*

Biểu đồ hoạt động (Hình 2.21) đi theo các bước của Bảng 2.8, cả nhánh hỏi lại khi đơn vượt số dư.

![Hoạt động nghỉ phép {dai=18}](assets/vp/HD_nghi_phep.png)

*Hình 2.21. Biểu đồ hoạt động chức năng nghỉ phép.*

Người duyệt đơn là quản lý trực tiếp nếu người đó còn hoạt động và còn vai trò Quản lý; nếu không thì là các quản trị viên. Quy tắc này dùng chung khi gửi thông báo, khi duyệt, khi liệt kê đơn chờ và khi xem lịch sử, nên người được báo cũng là người được duyệt. Gửi đơn (Hình 2.22) và duyệt đơn (Hình 2.23) do hai người làm vào hai lúc nên được vẽ thành hai biểu đồ tuần tự.

![Tuần tự gửi đơn nghỉ](assets/vp/SQ_nghi_phep_gui.png)

*Hình 2.22. Biểu đồ tuần tự chức năng nghỉ phép (1): gửi đơn.*

![Tuần tự duyệt đơn nghỉ](assets/vp/SQ_nghi_phep_duyet.png)

*Hình 2.23. Biểu đồ tuần tự chức năng nghỉ phép (2): duyệt đơn.*

| Lớp trên Hình 2.18 | Phương thức | Hiện thực trong mã |
| :--- | :--- | :--- |
| `LeaveRequest` | `list`; `balance` | `LeaveController.list` → `LeaveService.list` (`mine = true`: đơn của tôi; `false`: đơn chờ duyệt); `LeaveService.balance` → `balanceOf` → `LeaveRequestRepository.sumDays` |
| | `countWorkingDays`; `overlaps` | `LeaveService.countWorkingDays` (bỏ thứ Bảy, Chủ nhật); `LeaveRequestRepository.overlaps` |
| | `create`; `cancel` | `LeaveController.create` → `LeaveService.create`; `LeaveService.cancel` → `requirePending`, `ApprovalLog.record` |
| | `approve`; `reject` | `LeaveController.approve`, `reject` → `LeaveService.decide` → `requirePending`, `ApprovalLog.record`, `NotificationService.notifyUser` |
| `User` | `canDecide`; `approversOf` | `LeaveService.canDecide`, qua `mayDecide` (khác người gửi, là ADMIN hoặc quản lý trực tiếp); `NotificationService.approversOf` |
| `Approval` | `record`; `history` | `ApprovalLog.record`; `LeaveService.history` → `ApprovalLog.history` |
| `Notification` | `notifyUser` | `NotificationService.notifyUser` |
| `LeavePage`, `ApprovalsPage` | thành phần `in`/`out`/`sub` | `pages/LeavePage.tsx`; `pages/ApprovalsPage.tsx` |

*Bảng 2.9. Truy vết chức năng nghỉ phép.*

## 2.7. Thiết kế cơ sở dữ liệu và API

### 2.7.1. Lựa chọn SQL và NoSQL

| Kho | Loại | Mô hình | Dữ liệu | Đặc điểm sử dụng |
| :--- | :--- | :--- | :--- | :--- |
| PostgreSQL 15 | SQL | Bảng, khóa chính, khóa ngoại, `UNIQUE`, `CHECK` | Người dùng, tài liệu, phiên bản, đoạn, nhiệm vụ, nhật ký AI, hội thoại, outbox | Cần giao dịch ACID khi đổi hiện hành hay xóa nhiều bảng, ràng buộc duy nhất, lọc và phân trang |
| Qdrant | NoSQL – vector | Điểm gồm vector 384 chiều và payload JSON | Vector của từng đoạn kèm quyền và nhãn | Tìm k láng giềng gần theo cosine trên chỉ mục HNSW, lọc payload ngay trong truy vấn |
| Neo4j 5 | NoSQL – đồ thị | Nút, cạnh có nhãn và thuộc tính | Tài liệu, đoạn, thực thể, khẳng định, bản thể, luật (Chương 4) | Truy vấn nhiều bước nhảy và suy diễn bằng Cypher |
| Redis 7 | NoSQL – khóa – giá trị | Khóa → giá trị, có thời hạn | Bộ đếm tần suất, bộ đệm câu trả lời | `INCR` nguyên tử, tự hết hạn, độ trễ dưới mili giây |

*Bảng 2.10. Lựa chọn SQL và NoSQL cho từng loại dữ liệu.*

PostgreSQL là nguồn dữ liệu gốc; Qdrant và Neo4j dựng lại được từ `document_chunks` và tệp gốc, Redis chỉ chứa dữ liệu tạm. Mỗi đoạn có một `chunk_id` dùng chung ở cả ba kho.

### 2.7.2. Sơ đồ thực thể – quan hệ

Sơ đồ tổng thể (Hình 2.24) gồm các bảng nghiệp vụ của bốn cơ sở dữ liệu, mỗi bảng chỉ hiện khóa và cột tham chiếu; bảng thuộc cơ sở dữ liệu nào xem ở sơ đồ của từng dịch vụ (Hình B.5 đến Hình B.8, Phụ lục B.4). Quan hệ không nhãn là khóa ngoại trong cùng một cơ sở dữ liệu, xóa theo dây chuyền (`ON DELETE CASCADE`). Bốn quan hệ có nhãn là tham chiếu theo giá trị giữa hai cơ sở dữ liệu, không có khóa ngoại: `user_directory` là bản sao chỉ đọc của `users`; tài liệu, phiên hỏi đáp và trích dẫn trỏ tới người dùng hoặc đoạn qua `owner_email`, `user_email`, `chunk_id`.

![ERD tổng thể](assets/vp/H2_14_erd_tong_the.png)

*Hình 2.24. Sơ đồ thực thể – quan hệ tổng thể.*

Ràng buộc và miền giá trị của các bảng, payload của Qdrant và các khóa Redis ở Phụ lục B.5; lược đồ đồ thị của Neo4j ở mục 4.4.2.

### 2.7.3. Nhất quán giữa các kho

Hệ thống không dùng giao dịch phân tán. Trong mỗi cơ sở dữ liệu, giao dịch cục bộ đảm bảo nhất quán; giữa các dịch vụ và các kho, dữ liệu nhất quán sau một khoảng trễ ngắn (eventual consistency) theo năm quy tắc:

1. Ghi idempotent: point id là UUIDv5 của `chunk_id`, nạp lại thì ghi đè chứ không nhân bản; bên nhận sự kiện bỏ qua mã sự kiện đã xử lý.
2. Thay đổi và sự kiện được ghi trong cùng một giao dịch nhờ bảng outbox.
3. Thứ tự xóa an toàn: xóa vector và nút đồ thị trước; ai-service xác nhận xong mới xóa dữ liệu quan hệ.
4. Bản cũ chỉ rời chỉ mục khi bản mới sẵn sàng: vector bản cũ chỉ bị xóa sau khi bản mới đã `INGESTED` và được duyệt; quay về bản cũ thì ghi lại vector trước rồi mới đổi cờ.
5. Dựng lại được: Qdrant và Neo4j được dựng lại từ PostgreSQL và tệp gốc bằng cách nạp lại.

### 2.7.4. Thiết kế giao diện lập trình (API)

Mỗi dịch vụ công bố API REST qua api-gateway, gom thành các nhóm Xác thực, Tài khoản, Người dùng, Tài liệu, Quản trị tài liệu, Tiến trình nạp, AI, Lịch sử, Đề xuất, Nghỉ phép, Yêu cầu IT, Thông báo và thống kê; danh sách đầy đủ kèm quyền gọi ở Bảng B.6 và Bảng B.7 (Phụ lục B.6).

Các dịch vụ gọi nhau qua `/internal/*` của identity-service và `/api/v1/*` của ai-service, đều đòi hỏi `X-Internal-Token`.

Quy ước chung: JSON UTF-8, tải tệp bằng `multipart/form-data`, xác thực bằng `Authorization: Bearer <JWT>`; lỗi có dạng `{"message": "..."}` với mã `400`, `401`, `403`, `404` (kể cả tài nguyên không được phép xem), `409`, `413`, `429`, `502`, `503`; tác vụ dài trả `202` kèm `taskId`.

Bố cục giao diện và cách giao diện áp quyền theo vai trò ở Phụ lục B.7 (Hình B.10); ảnh màn hình các chức năng ở Chương 6.

## 2.8. KẾT LUẬN

Chương đã thiết kế EAKWP theo microservice: api-gateway, bốn dịch vụ Java và ai-service, mỗi dịch vụ một cơ sở dữ liệu, trao đổi qua REST và RabbitMQ. Sáu module, 47 chức năng được mô tả bằng use case; mã nguồn được tổ chức theo biểu đồ gói; ba chức năng chính được trình bày đủ kịch bản, lớp phân tích (lớp biên là màn hình, phương thức đặt trên lớp thực thể), trạng thái, lớp thiết kế chi tiết sinh từ mã nguồn, hoạt động và tuần tự, kèm bảng truy vết từ phương thức trên lớp thực thể tới mã; hai chức năng còn lại ở Phụ lục A. Biểu đồ lớp thực thể pha phân tích và pha thiết kế của toàn hệ thống nối kết quả phân tích với mã nguồn. PostgreSQL giữ dữ liệu gốc; Qdrant, Neo4j, Redis giữ dữ liệu dẫn xuất.

<!-- PAGEBREAK -->
