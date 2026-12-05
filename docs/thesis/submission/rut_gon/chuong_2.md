# CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG EAKWP THEO KIẾN TRÚC MICROSERVICE

Chương này phân tích yêu cầu và thiết kế EAKWP bằng UML. Trước hết chương xác định tác nhân, yêu cầu và kiến trúc microservice của hệ thống; tiếp đó mô hình hóa chức năng bằng biểu đồ use case, trình bày kịch bản, biểu đồ tuần tự và hoạt động của chức năng cốt lõi Hỏi đáp có trích dẫn; sau cùng đi từ biểu đồ lớp phân tích tới biểu đồ lớp thực thể pha thiết kế, cơ sở dữ liệu, API và giao diện. Các biểu đồ và bảng chi tiết của bốn chức năng chính còn lại và của từng dịch vụ được đặt ở Phụ lục A và B.

## 2.1. Vấn đề đặt ra và phạm vi giải quyết

EAKWP (Enterprise AI Knowledge Workspace Platform) là trợ lý tri thức nội bộ của doanh nghiệp. Nhân viên đặt câu hỏi bằng tiếng Việt; hệ thống trả lời dựa trên tài liệu của công ty và chỉ ra đúng đoạn, đúng trang làm căn cứ. Chương này phân tích yêu cầu và thiết kế hệ thống theo UML [@uml], xoay quanh sáu vấn đề ở Bảng 2.1.

| Mã | Vấn đề | Mục giải quyết |
| :--- | :--- | :--- |
| P1 | Chia hệ thống thành những dịch vụ nào, các dịch vụ trao đổi với nhau ra sao? | 2.3 |
| P2 | Ai dùng hệ thống, mỗi vai trò làm được gì, chức năng thuộc module nào? | 2.2, 2.4; Phụ lục A.3–A.4 |
| P3 | Luồng chuẩn và luồng ngoại lệ của từng chức năng chính? | 2.5; Phụ lục A.5 |
| P4 | Các lớp và dịch vụ phối hợp theo trình tự nào; tác vụ chạy lâu được xử lý thế nào? | 2.6–2.7; Phụ lục A.6–A.8 |
| P5 | Dữ liệu nghiệp vụ, vector và đồ thị lưu ở đâu; giữ nhất quán giữa các kho bằng cách nào? | 2.8 |
| P6 | Mỗi dịch vụ công bố API nào, ai được gọi, lỗi trả về theo quy ước nào? | 2.9 |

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

## 2.5. Kịch bản chức năng Hỏi đáp có trích dẫn

Năm chức năng chính của hệ thống là Đăng nhập; Tải lên, nạp và duyệt tài liệu; Hỏi đáp có trích dẫn; Gửi và duyệt đơn nghỉ phép; Gửi và xử lý yêu cầu IT. Mỗi kịch bản gồm tác nhân, điều kiện trước và sau, luồng chuẩn và luồng ngoại lệ. Chính văn trình bày đầy đủ chức năng cốt lõi Hỏi đáp có trích dẫn, từ kịch bản tới biểu đồ tuần tự, hoạt động và lớp phân tích; bốn chức năng còn lại được mô tả theo cùng cách ở Phụ lục A.5 đến A.8.

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng; Dịch vụ AI; LLM |
| Trước / sau | Đăng nhập, có tài liệu đã duyệt mà người dùng được đọc / Câu trả lời có trích dẫn hoặc lời từ chối; câu hỏi, câu trả lời và trích dẫn được lưu vào phiên; một dòng `ai_audit_logs` |
| Luồng chuẩn | 1. Nhập câu hỏi.<br>2. `POST /api/ai/chat` qua gateway tới assistant-service.<br>3. `ChatHistoryService` đọc hai lượt hỏi–đáp gần nhất của phiên làm ngữ cảnh.<br>4. `AiGatewayService` tăng bộ đếm Redis, đặt phạm vi Chung, gắn vai trò từ token.<br>5. Câu hỏi độc lập đã có trong bộ đệm: trả ngay.<br>6. ai-service giao cho tác tử: nhận diện câu hỏi, chọn luật, chọn công cụ.<br>7. Truy xuất Qdrant và Neo4j có lọc quyền, ưu tiên tài liệu nội bộ, chấm lại, chọn bằng chứng.<br>8. LLM được phép theo độ mật tài liệu viết câu trả lời có trích dẫn; bộ kiểm định đối chiếu với đoạn trích.<br>9. Ghi nhật ký, lưu bộ đệm nếu có trích dẫn; lưu tin nhắn và trích dẫn vào phiên.<br>10. Giao diện hiển thị câu trả lời, trích dẫn (vết tác tử chỉ hiện với quản trị viên); bấm trích dẫn để mở tệp gốc tại đoạn được tô. |
| Ngoại lệ | 4a. `429` "Bạn gửi quá nhiều yêu cầu, vui lòng thử lại sau một phút." (nhật ký `RATE_LIMITED`).<br>6a. ai-service không phản hồi: `502` (nhật ký `ERROR`).<br>7a. Không đủ bằng chứng: từ chối, không gọi LLM.<br>8a. Không có LLM hoặc LLM lỗi: trả trích đoạn nguyên văn.<br>8b. Câu hỏi có dấu hiệu chèn lệnh: gắn cờ, ghi nhật ký, không lưu bộ đệm. |

*Bảng 2.4. Kịch bản Hỏi đáp có trích dẫn.*

## 2.6. Biểu đồ tuần tự và biểu đồ hoạt động

Hình 2.3 là biểu đồ tuần tự của chức năng Hỏi đáp có trích dẫn, đi theo các bước của kịch bản ở Bảng 2.4: từ trang ChatPage qua api-gateway (kiểm tra tài khoản ở identity-service) tới ChatHistoryService và AiGatewayService của assistant-service, dùng Redis cho bộ đếm và bộ đệm, gọi ai-service rồi lưu lượt hỏi–đáp vào assistant_db.

![Tuần tự hỏi đáp](assets/vp/H2_11_tuan_tu_hoi_dap.png)

*Hình 2.3. Biểu đồ tuần tự chức năng Hỏi đáp có trích dẫn.*

Trong biểu đồ tuần tự, trang giao diện là lớp biên, controller và service là lớp điều khiển, repository là lớp thực thể; thông điệp trả về vẽ nét đứt, nhánh rẽ đặt trong khối `alt`, vòng lặp trong khối `loop`. Biểu đồ hoạt động (Hình 2.4) chia bốn làn theo bên thực hiện: Người dùng, Frontend, Backend (api-gateway và assistant-service) và ai-service. Biểu đồ tuần tự, hoạt động và trạng thái của bốn chức năng còn lại ở Phụ lục A.6 và A.7.

![Hoạt động hỏi đáp {h=13.6}](assets/vp/HD_hoi_dap.png)

*Hình 2.4. Biểu đồ hoạt động chức năng Hỏi đáp có trích dẫn.*

## 2.7. Từ phân tích đến thiết kế lớp

### 2.7.1. Biểu đồ lớp phân tích

Biểu đồ lớp phân tích của mỗi chức năng gồm các lớp giao diện và các lớp thực thể mà chức năng dùng tới. Thuộc tính của lớp giao diện có tiền tố `in` (ô nhập, ô chọn), `out` (dữ liệu hiển thị) và `sub` (nút gửi, liên kết). Mỗi bước xử lý trong kịch bản được gán thành phương thức của lớp thực thể giữ dữ liệu tương ứng. Hình 2.5 là biểu đồ lớp phân tích của chức năng Hỏi đáp có trích dẫn; biểu đồ của bốn chức năng còn lại (Hình A.24, Hình A.25, Hình A.26, Hình A.27) ở Phụ lục A.8.

![Biểu đồ lớp phân tích của chức năng Hỏi đáp có trích dẫn {h=8.3}](assets/vp/PT_1_bce_hoi_dap.png)

*Hình 2.5. Biểu đồ lớp phân tích chức năng Hỏi đáp có trích dẫn.*

Bảng 2.5 gán từng bước của năm kịch bản (mục 2.5 và Phụ lục A.5) cho phương thức của lớp thực thể giữ dữ liệu tương ứng.

| Lớp thực thể | Phương thức | Bước kịch bản |
| :--- | :--- | :--- |
| `NguoiDung` | `timTheoEmail()`, `kiemTraMatKhau()`, `kiemTraHoatDong()`, `doiMatKhau()`; `kiemTraQuyen()`; `layNguoiDuyet()`, `kiemTraQuyenDuyet()`; `layNhomHoTroIT()` | Đăng nhập 3–5, 8a; Hỏi đáp 4; Nghỉ phép 5, 7; Yêu cầu IT 4 |
| `PhienDangNhap`, `YeuCauDatLaiMatKhau` | `capMaTruyCap()`, `xacMinh()`; `taoYeuCau()` | Đăng nhập 6, 8b; Quên mật khẩu |
| `TaiLieu`, `TepGoc` | `kiemTraMaTonTai()`, `luuTaiLieu()`; `kiemTraDinhDang()`, `luuTep()` | Tải lên 3–5 |
| `PhienBan`, `NhiemVuNap` | `taoPhienBan()`, `duyet()`, `tuChoi()`, `datHienHanh()`; `taoNhiemVu()`, `capNhatTienTrinh()` | Tải lên 5–9, 9a |
| `DoanTaiLieu` | `chiaDoan()`, `nhungVaLuu()`; `timTheoNghia()`, `timTheoThucThe()`; `timCachXuLy()` | Tải lên 8; Hỏi đáp 7; Yêu cầu IT 6 |
| `PhienHoiThoai`, `NhatKyAI` | `layLichSu()`, `luuTinNhan()`; `ghiNhatKy()` | Hỏi đáp 3, 9 |
| `LuatTacTu`, `DuKien` | `chonLuat()`; `layGiaTriHienHanh()` | Hỏi đáp 6–7 |
| `DonNghiPhep` | `demNgayLamViec()`, `kiemTraTrung()`, `tinhSoDu()`, `luuDon()`, `duyet()`, `tuChoi()`, `huy()` | Nghỉ phép 3–7 |
| `YeuCauIT`, `TepDinhKem` | `deXuatPhanLoai()`, `taoMa()`, `luuYeuCau()`, `tiepNhan()`, `xuLyXong()`, `dong()`, `moLai()`; `kiemTraKichThuoc()`, `luuTep()` | Yêu cầu IT 1–8 |
| `QuyetDinh`, `ThongBao` | `ghiQuyetDinh()`; `guiThongBao()` | Nghỉ phép 5, 7; Yêu cầu IT 4–8 |

*Bảng 2.5. Phương thức của các lớp thực thể theo bước kịch bản.*

Gộp các lớp thực thể của mọi chức năng được biểu đồ lớp thực thể pha phân tích của toàn hệ thống (Hình 2.6). `NguoiDung` là trung tâm: mỗi người dùng có nhiều phiên hỏi đáp, đơn nghỉ, yêu cầu IT, thông báo và dòng nhật ký AI. Một tài liệu có ít nhất một phiên bản, mỗi phiên bản sinh ra các đoạn và các nhiệm vụ nạp; trích dẫn nối một tin nhắn với đoạn được trích. `QuyetDinh` ghi quyết định cho cả đơn nghỉ và yêu cầu IT. Quan hệ quản lý trực tiếp giữa hai người dùng không vẽ trên hình để hình gọn; phương thức ở Bảng 2.5.

![Biểu đồ lớp thực thể](assets/vp/PT_4_lop_thuc_the.png)

*Hình 2.6. Biểu đồ lớp thực thể pha phân tích của toàn hệ thống.*

### 2.7.2. Kiến trúc phân tầng

![Kiến trúc phân tầng {h=11}](assets/vp/TK2_1_kien_truc_phan_tang.png)

*Hình 2.7. Kiến trúc phân tầng của EAKWP.*

Mỗi dịch vụ được tổ chức theo kiến trúc phân tầng (Hình 2.7): mỗi tầng chỉ gọi tầng ngay dưới; dịch vụ Java gọi ai-service qua các lớp client ở tầng 4; frontend chỉ gọi api-gateway. Lớp và phương thức chính của từng tầng ở Bảng B.1 (Phụ lục B.1).

### 2.7.3. Biểu đồ lớp thực thể pha thiết kế

Ở pha thiết kế, mỗi lớp thực thể phân tích trở thành một lớp thực thể JPA của dịch vụ sở hữu dữ liệu đó; tên lớp, tên và kiểu thuộc tính lấy từ mã nguồn, `-` là private, `+` là public. Biểu đồ toàn hệ thống (Hình 2.8) xếp các lớp theo dịch vụ và chỉ hiện khóa, tham chiếu và các trường chính; biểu đồ của từng dịch vụ (Hình B.1 đến Hình B.4, Phụ lục B.2) hiện đủ thuộc tính.

So với pha phân tích có ba thay đổi. `NguoiDung` tách thành `User` của identity-service, giữ mật khẩu, và bản sao `User` của workplace-service, cập nhật bằng sự kiện `user.upserted`. Liên kết qua ranh giới dịch vụ là tham chiếu theo giá trị (email người dùng, mã đoạn), không phải khóa ngoại. Trong một dịch vụ, document-service và assistant-service giữ khóa của lớp cha dưới dạng `UUID`, còn workplace-service ánh xạ thẳng quan hệ tới `User`; `OutboxEvent` và `ProcessedEvent` thuộc thư viện dùng chung platform-common, mỗi dịch vụ có bảng riêng.

![Lớp thực thể pha thiết kế toàn hệ thống](assets/vp/TK3_1_lop_thuc_the_he_thong.png)

*Hình 2.8. Biểu đồ lớp thực thể pha thiết kế của toàn hệ thống.*

Phương thức gán cho lớp thực thể ở pha phân tích (Bảng 2.5) được hiện thực ở tầng nghiệp vụ của pha thiết kế: chẳng hạn `NguoiDung.kiemTraMatKhau` thành `AuthService.login` dùng `PasswordEncoder`, `DonNghiPhep.demNgayLamViec` và `tinhSoDu` thành `LeaveService.create` và `balance`, `PhienBan.duyet` thành `DocumentReviewService`; lớp thực thể JPA chỉ giữ dữ liệu và ràng buộc, còn repository đọc ghi chúng. Bảng B.2 (Phụ lục B.3) nối mỗi chức năng chính từ lớp phân tích sang lớp thiết kế, API và dữ liệu.

## 2.8. Thiết kế cơ sở dữ liệu

### 2.8.1. Lựa chọn SQL và NoSQL

| Kho | Loại | Mô hình | Dữ liệu | Đặc điểm sử dụng |
| :--- | :--- | :--- | :--- | :--- |
| PostgreSQL 15 | SQL | Bảng, khóa chính, khóa ngoại, `UNIQUE`, `CHECK` | Người dùng, tài liệu, phiên bản, đoạn, nhiệm vụ, nhật ký AI, hội thoại, outbox | Cần giao dịch ACID khi đổi hiện hành hay xóa nhiều bảng, ràng buộc duy nhất, lọc và phân trang |
| Qdrant | NoSQL – vector | Điểm gồm vector 384 chiều và payload JSON | Vector của từng đoạn kèm quyền và nhãn | Tìm k láng giềng gần theo cosine trên chỉ mục HNSW, lọc payload ngay trong truy vấn |
| Neo4j 5 | NoSQL – đồ thị | Nút, cạnh có nhãn và thuộc tính | Tài liệu, đoạn, thực thể, khẳng định, bản thể, luật (Chương 4) | Truy vấn nhiều bước nhảy và suy diễn bằng Cypher |
| Redis 7 | NoSQL – khóa – giá trị | Khóa → giá trị, có thời hạn | Bộ đếm tần suất, bộ đệm câu trả lời | `INCR` nguyên tử, tự hết hạn, độ trễ dưới mili giây |

*Bảng 2.6. Lựa chọn SQL và NoSQL cho từng loại dữ liệu.*

PostgreSQL là nguồn dữ liệu gốc; Qdrant và Neo4j dựng lại được từ `document_chunks` và tệp gốc, Redis chỉ chứa dữ liệu tạm. Mỗi đoạn có một `chunk_id` dùng chung ở cả ba kho.

### 2.8.2. Sơ đồ thực thể – quan hệ

Sơ đồ tổng thể (Hình 2.9) gồm các bảng nghiệp vụ của bốn cơ sở dữ liệu, mỗi bảng chỉ hiện khóa và cột tham chiếu; bảng thuộc cơ sở dữ liệu nào xem ở sơ đồ của từng dịch vụ (Hình B.5 đến Hình B.8, Phụ lục B.4). Quan hệ không nhãn là khóa ngoại trong cùng một cơ sở dữ liệu, xóa theo dây chuyền (`ON DELETE CASCADE`). Bốn quan hệ có nhãn là tham chiếu theo giá trị giữa hai cơ sở dữ liệu, không có khóa ngoại: `user_directory` là bản sao chỉ đọc của `users`; tài liệu, phiên hỏi đáp và trích dẫn trỏ tới người dùng hoặc đoạn qua `owner_email`, `user_email`, `chunk_id`.

![ERD tổng thể](assets/vp/H2_14_erd_tong_the.png)

*Hình 2.9. Sơ đồ thực thể – quan hệ tổng thể của bốn cơ sở dữ liệu.*

Ràng buộc và miền giá trị của các bảng, payload của Qdrant và các khóa Redis ở Phụ lục B.5; lược đồ đồ thị của Neo4j ở mục 4.5.2.

### 2.8.3. Nhất quán giữa các kho

Hệ thống không dùng giao dịch phân tán. Trong mỗi cơ sở dữ liệu, giao dịch cục bộ đảm bảo nhất quán; giữa các dịch vụ và các kho, dữ liệu nhất quán sau một khoảng trễ ngắn (eventual consistency) theo năm quy tắc:

1. Ghi idempotent: point id là UUIDv5 của `chunk_id`, nạp lại thì ghi đè chứ không nhân bản; bên nhận sự kiện bỏ qua mã sự kiện đã xử lý.
2. Thay đổi và sự kiện được ghi trong cùng một giao dịch nhờ bảng outbox.
3. Thứ tự xóa an toàn: xóa vector và nút đồ thị trước; ai-service xác nhận xong mới xóa dữ liệu quan hệ.
4. Bản cũ chỉ rời chỉ mục khi bản mới sẵn sàng: vector bản cũ chỉ bị xóa sau khi bản mới đã `INGESTED` và được duyệt; quay về bản cũ thì ghi lại vector trước rồi mới đổi cờ.
5. Dựng lại được: Qdrant và Neo4j được dựng lại từ PostgreSQL và tệp gốc bằng cách nạp lại.

## 2.9. Thiết kế giao diện lập trình (API)

Mỗi dịch vụ công bố API REST qua api-gateway, gom thành các nhóm Xác thực, Tài khoản, Người dùng, Tài liệu, Quản trị tài liệu, Tiến trình nạp, AI, Lịch sử, Đề xuất, Nghỉ phép, Yêu cầu IT, Thông báo và thống kê; danh sách đầy đủ kèm quyền gọi ở Bảng B.5 (Phụ lục B.6).

Các dịch vụ gọi nhau qua `/internal/*` của identity-service và `/api/v1/*` của ai-service, đều đòi hỏi `X-Internal-Token`.

Quy ước chung: JSON UTF-8, tải tệp bằng `multipart/form-data`, xác thực bằng `Authorization: Bearer <JWT>`; lỗi có dạng `{"message": "..."}` với mã `400`, `401`, `403`, `404` (kể cả tài nguyên không được phép xem), `409`, `413`, `429`, `502`, `503`; tác vụ dài trả `202` kèm `taskId`.

## 2.10. Thiết kế giao diện

Giao diện là ứng dụng trang đơn viết bằng React, gồm thanh điều hướng bên trái theo vai trò, thanh tiêu đề, vùng nội dung và thanh trạng thái dịch vụ AI (Hình 2.10). Mọi vai trò có Tổng quan, Trợ lý AI, Tìm kiếm, Kho tài liệu, Nghỉ phép, Yêu cầu IT và Hồ sơ; Quản lý có thêm Tải tài liệu, Phê duyệt nghỉ phép, Đề xuất và Thống kê; Hỗ trợ IT có Hàng đợi IT; Quản trị viên có thêm Duyệt tài liệu, Người dùng và Giám sát AI. Màn hình của năm chức năng chính được trình bày ở mục 6.4.

![Bố cục chung {h=9}](assets/ui/06_tong_quan.png)

*Hình 2.10. Bố cục chung của giao diện.*

Quyền theo vai trò của giao diện được khai báo một lần (`ROLE_RULES` trong `permissions.ts`) và dùng chung cho bộ định tuyến, thanh điều hướng và các nút; dịch vụ phía sau vẫn kiểm tra vai trò ở mỗi yêu cầu.

## 2.11. KẾT LUẬN

Chương đã thiết kế EAKWP theo microservice: api-gateway, bốn dịch vụ Java và ai-service, mỗi dịch vụ một cơ sở dữ liệu, trao đổi qua REST và RabbitMQ. Sáu module, 47 chức năng được mô tả bằng use case; chức năng cốt lõi Hỏi đáp có trích dẫn được trình bày đủ kịch bản, biểu đồ tuần tự, hoạt động và lớp phân tích, bốn chức năng chính còn lại ở Phụ lục A. Biểu đồ lớp thực thể pha phân tích và pha thiết kế của toàn hệ thống nối kết quả phân tích với mã nguồn. PostgreSQL giữ dữ liệu gốc; Qdrant, Neo4j, Redis giữ dữ liệu dẫn xuất.

<!-- PAGEBREAK -->
