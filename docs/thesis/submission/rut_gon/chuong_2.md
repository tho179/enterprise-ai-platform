# CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG EAKWP THEO KIẾN TRÚC MICROSERVICE

Chương này phân tích và thiết kế EAKWP bằng UML [@uml]. Ba chức năng chính (hỏi đáp, nạp tài liệu, nghỉ phép) có đủ use case, kịch bản và biểu đồ tuần tự; biểu đồ lớp được vẽ ở cả pha phân tích và pha thiết kế. Phần còn lại ở Phụ lục A và B.

## 2.1. Vấn đề đặt ra

| Mã | Vấn đề | Mục |
| :--- | :--- | :--- |
| P1 | Ai dùng hệ thống, mỗi vai trò làm được gì? | 2.2 |
| P2 | Chia hệ thống thành những dịch vụ nào, trao đổi với nhau ra sao? | 2.3 |
| P3 | Luồng chuẩn, luồng ngoại lệ và các lớp của từng chức năng? | 2.4 |
| P4 | Dữ liệu nghiệp vụ, vector, đồ thị lưu ở đâu; các lớp phối hợp thế nào? | 2.5 |

*Bảng 2.1. Bốn vấn đề của chương.*

## 2.2. Yêu cầu hệ thống

a) Tác nhân

| Tác nhân | Vai trò | Quyền chính |
| :--- | :--- | :--- |
| Người dùng | `EMPLOYEE` | • Hỏi đáp, tìm kiếm, xem tài liệu được phép<br>• Gửi đơn nghỉ, yêu cầu IT<br>• Làm việc được giao, ghi giờ, tự đánh giá |
| Hỗ trợ IT | `IT_SUPPORT`, kế thừa Người dùng | • Nhận yêu cầu IT<br>• Phân loại lại, xử lý và đóng yêu cầu |
| Quản lý | `MANAGER`, kế thừa Người dùng | • Duyệt đơn nghỉ của nhân viên mình quản lý<br>• Giao, nghiệm thu việc; xác nhận giờ làm<br>• Đặt bộ tiêu chí, chấm điểm đánh giá<br>• Tải tài liệu lên |
| Quản trị viên | `ADMIN`, kế thừa Quản lý | • Quản lý tài khoản, phòng ban<br>• Mở và đóng kỳ đánh giá<br>• Duyệt tài liệu<br>• Giám sát AI |
| Dịch vụ AI | ai-service | • Trích xuất, nhúng tài liệu<br>• Truy xuất, trả lời |
| LLM | Hệ thống ngoài hoặc Ollama cục bộ | • Viết câu trả lời từ các đoạn trích đã chọn |

*Bảng 2.2. Các tác nhân của hệ thống EAKWP.*

b) Yêu cầu chức năng: 62 chức năng trong bảy module

| Module | Chức năng chính |
| :--- | :--- |
| M1. Xác thực và người dùng | • Đăng nhập, hồ sơ cá nhân<br>• Đổi và quên mật khẩu<br>• Quản lý tài khoản, phòng ban, quản lý trực tiếp<br>• Nhập nhân viên từ Excel |
| M2. Quản lý tài liệu | • Xem, lọc tài liệu<br>• Tải lên, tạo phiên bản mới<br>• Gắn nhãn, duyệt<br>• Ngừng hiệu lực, xóa |
| M3. Nạp và xử lý tài liệu | • Năm bước từ tệp đến tri thức<br>• Theo dõi tiến trình<br>• Thử lại, nạp lại |
| M4. Hỏi đáp và tìm kiếm | • Hỏi đáp có trích dẫn<br>• Tìm kiếm ngữ nghĩa<br>• Xem bằng chứng trên tệp gốc<br>• Lịch sử hội thoại |
| M5. Giám sát và tri thức | • Giám sát truy vấn AI<br>• Quản trị cơ sở tri thức<br>• Duyệt đề xuất câu hỏi kiểm thử |
| M6. Nghiệp vụ văn phòng | • Đơn nghỉ phép<br>• Yêu cầu hỗ trợ IT<br>• Thông báo thời gian thực<br>• Thống kê đội ngũ |
| M7. Công việc và đánh giá | • Giao việc, theo dõi tiến độ<br>• Ghi và xác nhận giờ làm, chỉ số<br>• Đánh giá định kỳ (AI không chấm điểm người) |

*Bảng 2.3. Bảy module chức năng.*

c) Yêu cầu phi chức năng: bảo mật, phân quyền cả trong câu trả lời AI, an toàn AI, tin cậy, chống lạm dụng (30 yêu cầu/phút/người), truy vết và triển khai bằng một lệnh (Phụ lục A.1).

d) Use case tổng quan

![Use case tổng quan {h=16.2}](assets/vp/H2_3_use_case_tong_quan.png)

*Hình 2.1. Biểu đồ use case tổng quan của hệ thống EAKWP.*

## 2.3. Kiến trúc microservice

a) So sánh các kiểu kiến trúc

Trước khi chọn, bốn kiểu kiến trúc thường dùng cho hệ thống doanh nghiệp được so theo đúng các đòi hỏi của EAKWP: phần AI viết bằng Python còn phần nghiệp vụ viết bằng Java, phần AI nặng và hay phải khởi động lại, lỗi một phần không được kéo sập cả hệ thống, và mọi thứ phải chạy được trên một máy chủ nội bộ [@richardson].

| Kiểu kiến trúc | Ưu điểm | Nhược điểm | Với EAKWP |
| :--- | :--- | :--- | :--- |
| Nguyên khối (monolith): một chương trình, một cơ sở dữ liệu | • Dễ viết, dễ triển khai<br>• Gọi hàm trực tiếp, giao dịch ở một chỗ | • Chỉ một ngôn ngữ<br>• Một lỗi hay một phần nặng làm chậm hoặc dừng cả hệ thống<br>• Sửa nhỏ cũng phải triển khai lại toàn bộ | Không hợp: phần AI cần Python, phần nghiệp vụ dùng Java |
| Nguyên khối chia module | • Ranh giới module rõ trong mã<br>• Vẫn triển khai một khối, dễ vận hành | • Chung tiến trình, ngôn ngữ và cơ sở dữ liệu<br>• Module dùng nhiều bộ nhớ kéo cả khối theo | Chỉ hợp cho phần Java; phần AI vẫn phải tách |
| Hướng dịch vụ (SOA) có trục ESB | • Nối được nhiều hệ thống có sẵn<br>• Dịch vụ dùng lại được | • Trục ESB là điểm trung tâm nặng, cần sản phẩm riêng<br>• Hợp với doanh nghiệp lớn có nhiều hệ thống cũ | Thừa: EAKWP xây mới, không có hệ thống cũ để nối |
| Microservice | • Mỗi dịch vụ một ngôn ngữ, một cơ sở dữ liệu<br>• Triển khai, mở rộng riêng<br>• Lỗi bị khoanh vùng | • Nhiều thành phần phải vận hành<br>• Gọi qua mạng chậm hơn<br>• Dữ liệu giữa các dịch vụ chỉ khớp sau một khoảng ngắn | Hợp: tách Python và Java, khoanh vùng lỗi; Docker Compose chạy được trên một máy |

*Bảng 2.4. So sánh các kiểu kiến trúc.*

b) Lý do chọn microservice

- Hai ngôn ngữ: OCR, mô hình học sâu và đồ thị tri thức dùng thư viện Python; xác thực, phân quyền và nghiệp vụ dùng Spring Boot. Hai phần chạy riêng và nói chuyện qua REST.
- Lỗi bị khoanh vùng: khi thử dừng từng container (Chương 6), ai-service dừng thì chỉ hỏi đáp báo lỗi, còn tài liệu, nghỉ phép, yêu cầu IT và công việc vẫn chạy.
- Tải khác nhau: ai-service giữ mô hình trong bộ nhớ và dùng nhiều CPU khi nạp tài liệu, nên được giới hạn bộ nhớ, khởi động lại và mở rộng riêng mà không ảnh hưởng phần nghiệp vụ.
- Dữ liệu và quyền tách bạch: mỗi dịch vụ một cơ sở dữ liệu; tài khoản chỉ nằm ở identity-service, nhật ký AI chỉ ở assistant-service.
- Cái giá phải trả: 13 container thay vì một hai chương trình, lời gọi qua mạng, và bản sao dữ liệu giữa các dịch vụ (như danh bạ người dùng) chỉ khớp sau vài giây. Đề tài xử lý bằng api-gateway có bộ ngắt mạch, sự kiện qua outbox và RabbitMQ, và một tệp Docker Compose khởi động cả hệ thống bằng một lệnh.

c) Nguyên tắc phân rã

- Mỗi dịch vụ là một ngữ cảnh nghiệp vụ và có cơ sở dữ liệu riêng; không dịch vụ nào đọc bảng của dịch vụ khác.
- Người dùng chỉ đi qua api-gateway; gateway kiểm tra tài khoản ở cửa vào và gắn mã yêu cầu để truy vết.
- Việc cần trả lời ngay dùng REST; thông tin “đã có thay đổi” đi qua RabbitMQ.

| Dịch vụ | Trách nhiệm | Kho dữ liệu |
| :--- | :--- | :--- |
| api-gateway | Định tuyến, kiểm tra tài khoản, ngắt mạch | – |
| identity-service | Tài khoản, vai trò, phòng ban, JWT | `identity_db` |
| document-service | Tài liệu, phiên bản, duyệt, nhiệm vụ nạp | `document_db`, kho tệp |
| assistant-service | Hội thoại, bộ đệm, hạn mức, nhật ký AI | `assistant_db`, Redis |
| workplace-service | Nghỉ phép, yêu cầu IT, thông báo | `workplace_db` |
| work-service | Công việc, giờ làm, đánh giá | `work_db` |
| ai-service (Python) | OCR, nhúng, truy xuất, đồ thị, Agent | Qdrant, Neo4j |

*Bảng 2.5. Trách nhiệm và kho dữ liệu của từng dịch vụ.*

d) Sơ đồ kiến trúc

![Kiến trúc microservice của EAKWP](assets/vp/H2_1_kien_truc_microservice.png)

*Hình 2.2. Kiến trúc microservice của EAKWP.*

e) Sự kiện giữa các dịch vụ

| Sự kiện | Bên phát → bên nhận | Tác dụng |
| :--- | :--- | :--- |
| `user.upserted` | identity → workplace, work | Cập nhật bản sao `user_directory` |
| `user.email-changed` | identity → assistant, work, document | Chuyển dữ liệu sang email mới |
| `document.index-changed` | document → assistant | Xóa hiệu lực bộ đệm câu trả lời |
| `notification.requested` | document, identity, work → workplace | Tạo thông báo, đẩy qua WebSocket |
| `holiday.changed`, `leave.changed`, `ticket.changed` | workplace → work | Cập nhật bản sao để tính giờ làm và chỉ số |

*Bảng 2.6. Các sự kiện giữa những dịch vụ.*

Sự kiện được ghi vào bảng outbox trong cùng giao dịch với thay đổi nghiệp vụ rồi mới gửi đi; bên nhận bỏ qua sự kiện đã xử lý. Lời gọi REST nội bộ kèm `X-Internal-Token` và đi qua bộ ngắt mạch, nên một dịch vụ ngừng không kéo theo dịch vụ khác.

## 2.4. Phân tích

### 2.4.1. Hỏi đáp có trích dẫn

a) Use case chi tiết

![Use case chi tiết hỏi đáp {h=4.6}](assets/vp/UC_hoi_dap.png)

*Hình 2.3. Biểu đồ use case chi tiết chức năng hỏi đáp.*

b) Kịch bản

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng; Dịch vụ AI; LLM |
| Tiền điều kiện | Đăng nhập, có tài liệu đã duyệt mà người dùng được đọc |
| Hậu điều kiện | Câu trả lời có trích dẫn hoặc lời từ chối; câu hỏi, câu trả lời và trích dẫn được lưu vào phiên; một dòng `ai_audit_logs` |
| Luồng chuẩn | 1. Nhập câu hỏi.<br>2. `POST /api/ai/chat` qua gateway tới assistant-service.<br>3. `ChatHistoryService` đọc hai lượt hỏi–đáp gần nhất của phiên làm ngữ cảnh.<br>4. `AiGatewayService` tăng bộ đếm Redis, đặt phạm vi Chung, gắn vai trò từ token.<br>5. Câu hỏi độc lập đã có trong bộ đệm: trả ngay.<br>6. ai-service giao cho Agent: nhận diện câu hỏi, chọn luật, chọn công cụ.<br>7. Truy xuất Qdrant và Neo4j có lọc quyền, ưu tiên tài liệu nội bộ, chấm lại, chọn bằng chứng.<br>8. LLM được phép theo độ mật tài liệu viết câu trả lời có trích dẫn; bộ kiểm định đối chiếu với đoạn trích.<br>9. Ghi nhật ký, lưu bộ đệm nếu có trích dẫn; lưu tin nhắn và trích dẫn vào phiên.<br>10. Giao diện hiển thị câu trả lời, trích dẫn (vết Agent chỉ hiện với quản trị viên); bấm trích dẫn để mở tệp gốc tại đoạn được tô. |
| Ngoại lệ | 4a. `429` “Bạn gửi quá nhiều yêu cầu, vui lòng thử lại sau một phút.” (nhật ký `RATE_LIMITED`).<br>6a. ai-service không phản hồi: `502` (nhật ký `ERROR`).<br>7a. Không đủ bằng chứng: từ chối, không gọi LLM.<br>8a. Không có LLM hoặc LLM lỗi: trả trích đoạn nguyên văn.<br>8b. Câu hỏi có dấu hiệu chèn lệnh: gắn cờ, ghi nhật ký, không lưu bộ đệm. |

*Bảng 2.7. Kịch bản chức năng hỏi đáp.*

c) Biểu đồ tuần tự

![Tuần tự hỏi đáp](assets/vp/SQ_PT_hoi_dap.png)

*Hình 2.4. Biểu đồ tuần tự chức năng hỏi đáp.*

### 2.4.2. Tải lên, nạp và duyệt tài liệu

a) Use case chi tiết

![Use case chi tiết nạp tài liệu {h=4.2}](assets/vp/UC_tai_len_duyet.png)

*Hình 2.5. Biểu đồ use case chi tiết chức năng nạp tài liệu.*

b) Kịch bản

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản lý hoặc Quản trị viên (tải lên); Quản trị viên (duyệt); Dịch vụ AI |
| Tiền điều kiện | Đăng nhập `MANAGER` hoặc `ADMIN`, có tệp |
| Hậu điều kiện | Có tài liệu, phiên bản 1 và nhiệm vụ nạp; nạp xong, phiên bản chờ quản trị viên duyệt rồi mới được dùng |
| Luồng chuẩn | 1. Nhập mã, tiêu đề, danh mục, vai trò được đọc (trống là `*`), nhãn; chọn tệp.<br>2. `POST /api/documents/upload` (multipart).<br>3. Kiểm tra mã chưa tồn tại.<br>4. Kiểm tra tệp: đuôi được hỗ trợ, byte đầu khớp đuôi (`%PDF-` cho PDF, ZIP cho DOCX/XLSX), không quá 25 MB; lưu với tên UUID, tính SHA-256.<br>5. Lưu tài liệu, phiên bản 1 (`PROCESSING`, chờ duyệt), nhiệm vụ nạp trong một giao dịch.<br>6. Giao nhiệm vụ cho hàng đợi nạp, trả ngay `202` kèm mã nhiệm vụ.<br>7. Giao diện hiển thị tiến trình.<br>8. Nạp xong bước 3, phiên bản `INGESTED` chờ duyệt, báo quản trị viên.<br>9. Quản trị viên bấm Duyệt: phiên bản được ghi vào Qdrant, Neo4j và thành hiện hành; người tải lên nhận thông báo kết quả. |
| Ngoại lệ | 3a. `409` “Mã tài liệu đã tồn tại.”<br>4a. `400` khi chưa chọn tệp, đuôi tệp không được hỗ trợ hoặc nội dung không khớp đuôi.<br>4b. `413` “Tệp vượt quá 25 MB.”<br>5a. Lỗi khi lưu: xóa tệp vừa ghi.<br>7a. Lỗi khi nạp: phiên bản `FAILED` kèm lý do.<br>9a. Từ chối (bắt buộc lý do): phiên bản `REJECTED`, người tải lên nhận lý do.<br>9b. Quản lý duyệt hoặc từ chối: `403` “Chỉ quản trị viên được duyệt tài liệu.”<br>9c. Quản trị viên tự duyệt khi cấu hình bắt buộc người duyệt thứ hai: `403`. |

*Bảng 2.8. Kịch bản chức năng nạp tài liệu.*

c) Biểu đồ tuần tự

![Tuần tự nạp tài liệu](assets/vp/SQ_PT_nap_tai_lieu.png)

*Hình 2.6. Biểu đồ tuần tự chức năng nạp tài liệu.*

### 2.4.3. Gửi và duyệt đơn nghỉ phép

a) Use case chi tiết

![Use case chi tiết nghỉ phép {h=3.6}](assets/vp/UC_nghi_phep.png)

*Hình 2.7. Biểu đồ use case chi tiết chức năng nghỉ phép.*

b) Kịch bản

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng (gửi); Quản lý trực tiếp hoặc Quản trị viên (duyệt) |
| Tiền điều kiện | Đăng nhập |
| Hậu điều kiện | Đơn `PENDING` được lưu, người duyệt được báo; sau quyết định, đơn `APPROVED` hoặc `REJECTED`, một dòng `approvals`, nhân viên được báo |
| Luồng chuẩn | 1. Mở Nghỉ phép, tab Tạo đơn nghỉ; chọn ngày bắt đầu, ngày kết thúc, nhập lý do. Giao diện hiện số ngày làm việc.<br>2. `POST /api/leave-requests` tới workplace-service.<br>3. Kiểm tra khoảng ngày, đếm ngày làm việc (bỏ cuối tuần và ngày nghỉ lễ), kiểm tra trùng đơn.<br>4. Tính số dư năm (đã trừ đơn đang chờ) và số ngày không lương.<br>5. Lưu đơn `PENDING`; báo người duyệt: quản lý trực tiếp đang hoạt động, nếu không có thì các quản trị viên.<br>6. Người duyệt mở Phê duyệt nghỉ phép, xem lịch sử đơn của nhân viên, bấm Duyệt, hoặc Từ chối kèm lý do (`PATCH .../approve`, `.../reject`).<br>7. Kiểm tra quyền, cập nhật đơn, ghi `approvals`, báo nhân viên. |
| Ngoại lệ | 3a. Ngày kết thúc trước ngày bắt đầu, ngày đã qua, kéo sang năm sau, hoặc không có ngày làm việc nào: `400`.<br>3b. Trùng đơn đang chờ hoặc đã duyệt: `409`.<br>4a. Vượt số dư mà chưa xác nhận: `400 LEAVE_EXCEEDS_BALANCE`; giao diện hỏi xác nhận nghỉ không lương rồi gửi lại.<br>7a. Người duyệt không phải quản lý trực tiếp, không phải quản trị viên, hoặc duyệt đơn của chính mình: `403`.<br>7b. Đơn đã được xử lý hoặc hủy: `409`.<br>7c. Từ chối mà không ghi lý do: `400`.<br>Nhân viên hủy đơn còn chờ, hoặc đơn đã duyệt mà chưa tới ngày nghỉ: `CANCELLED`, số ngày được trả lại. |

*Bảng 2.9. Kịch bản chức năng nghỉ phép.*

c) Biểu đồ tuần tự

![Tuần tự nghỉ phép](assets/vp/SQ_PT_nghi_phep.png)

*Hình 2.8. Biểu đồ tuần tự chức năng nghỉ phép.*

### 2.4.4. Lớp thực thể của toàn hệ thống

![Biểu đồ lớp thực thể của toàn hệ thống {h=13.6}](assets/vp/PT_4_lop_thuc_the.png)

*Hình 2.9. Biểu đồ lớp thực thể pha phân tích của toàn hệ thống.*

### 2.4.5. Lớp phân tích của từng dịch vụ

Mỗi biểu đồ gồm lớp biên (màn hình, với ô nhập `in…`, vùng hiển thị `out…`, nút `sub…`) và lớp thực thể.

a) assistant-service

- `ChatPage` gửi câu hỏi; bấm trích dẫn thì mở tệp gốc ở `CitationModal`.
- `ChatMessage.ask()` trả câu trả lời kèm trích dẫn; `AgentRule.select_agent_rule()` chọn luật cho Agent.

![Biểu đồ lớp phân tích của assistant-service {h=9.4}](assets/vp/PT_3_lop_phan_tich_assistant.png)

*Hình 2.10. Biểu đồ lớp phân tích của assistant-service.*

b) document-service

- `UploadPage` tải tài liệu lên; `ReviewQueuePage` duyệt; `ComparisonPanel` so tệp mới với tài liệu đã có.
- `DocumentVersion` giữ việc duyệt và đặt hiện hành; `IngestionTask` giữ tiến trình nạp.

![Biểu đồ lớp phân tích của document-service {h=8.9}](assets/vp/PT_2_lop_phan_tich_document.png)

*Hình 2.11. Biểu đồ lớp phân tích của document-service.*

c) workplace-service

- `LeavePage`, `ApprovalsPage` cho nghỉ phép; `PublicHoliday.workingDays()` đếm ngày làm việc.
- `TicketsPage`, `TicketQueuePage` cho yêu cầu IT; `Notification.notifyUser()` báo kết quả.

![Biểu đồ lớp phân tích của workplace-service {h=9.6}](assets/vp/PT_5_lop_phan_tich_workplace.png)

*Hình 2.12. Biểu đồ lớp phân tích của workplace-service.*

## 2.5. Thiết kế

### 2.5.1. Kiến trúc phân tầng

- Năm tầng: trình bày, API, nghiệp vụ, truy cập dữ liệu và tích hợp, lưu trữ; mỗi tầng chỉ gọi tầng ngay dưới (biểu đồ ở Phụ lục B.1).
- Frontend chỉ gọi api-gateway; năm dịch vụ Java cùng một bố cục gói nên đọc một dịch vụ là đọc được các dịch vụ còn lại.
- JWT do identity-service ký; tài khoản bị khóa, đổi vai trò hay đổi mật khẩu thì token cũ bị gateway từ chối ngay.
- API dùng JSON, tác vụ dài trả `202` kèm `taskId`; danh sách API ở Phụ lục B.6.

### 2.5.2. Lớp thực thể pha thiết kế

Biểu đồ bổ sung kiểu dữ liệu cho mọi thuộc tính của các lớp thực thể ở pha phân tích. Mỗi lớp ứng với một bảng trong cơ sở dữ liệu của dịch vụ sở hữu nó (mục 2.5.3).

![Lớp thực thể pha thiết kế toàn hệ thống {h=14.4}](assets/vp/TK3_1_lop_thuc_the_he_thong.png)

*Hình 2.13. Biểu đồ lớp thực thể pha thiết kế của toàn hệ thống.*

### 2.5.3. Cơ sở dữ liệu

a) Lựa chọn kho dữ liệu

| Kho | Dữ liệu | Lý do chọn |
| :--- | :--- | :--- |
| PostgreSQL 15 | Dữ liệu gốc của năm dịch vụ | Giao dịch ACID, ràng buộc, lọc và phân trang |
| Qdrant | Vector 384 chiều của từng đoạn, kèm quyền và nhãn | Tìm láng giềng gần theo cosine, lọc quyền ngay trong truy vấn |
| Neo4j 5 | Tài liệu, đoạn, thực thể, dữ kiện, luật | Truy vấn nhiều bước nhảy, suy diễn bằng Cypher |
| Redis 7 | Bộ đếm tần suất, bộ đệm câu trả lời | Tự hết hạn, độ trễ dưới mili giây |

*Bảng 2.10. Bốn kho dữ liệu.*

Mỗi đoạn có một mã `chunk_id` chung cho cả ba kho PostgreSQL, Qdrant và Neo4j. PostgreSQL là nguồn gốc; hai kho kia dựng lại được bằng cách nạp lại, nên hệ thống không cần giao dịch phân tán.

Mỗi dịch vụ có cơ sở dữ liệu riêng. Ba sơ đồ dưới đây ứng với ba chức năng chính; sơ đồ tổng thể và sơ đồ của `identity_db`, `work_db` ở Phụ lục B.2.

b) `document_db`: tải lên, nạp và duyệt tài liệu

![ERD document_db {h=9}](assets/vp/ERD_document.png)

*Hình 2.14. Sơ đồ thực thể – quan hệ của `document_db`.*

c) `assistant_db`: hỏi đáp có trích dẫn. `ai_audit_logs` chỉ trỏ tới dữ liệu của dịch vụ khác nên các bảng đó được vẽ rút gọn.

![ERD assistant_db {h=9.8}](assets/vp/ERD_assistant.png)

*Hình 2.15. Sơ đồ thực thể – quan hệ của `assistant_db`.*

d) `workplace_db`: nghỉ phép và yêu cầu IT. `approvals` ghi quyết định của cả hai loại yêu cầu nên cột `request_id` không có khóa ngoại.

![ERD workplace_db](assets/vp/ERD_workplace.png)

*Hình 2.16. Sơ đồ thực thể – quan hệ của `workplace_db`.*

### 2.5.4. Biểu đồ gói

Ba gói lớn ứng với ba thư mục mã nguồn; đường ghi REST là lời gọi qua mạng. Biểu đồ triển khai nằm ở Chương 6.

![Biểu đồ gói của toàn hệ thống {h=11.6}](assets/vp/TK2_0_bieu_do_goi.png)

*Hình 2.17. Biểu đồ gói của toàn hệ thống.*

### 2.5.5. Lớp thiết kế của từng dịch vụ

Biểu đồ đọc từ màn hình, qua controller và lớp truy cập dữ liệu, tới lớp thực thể.

a) assistant-service: câu hỏi đi qua `AiRateLimiter`, `AiAnswerCache` rồi `AiGatewayClient` gọi ai-service; ở đó `chat.py` giao cho Agent.

b) document-service: `DocumentController` nhận tệp, `DocumentReviewController` duyệt; bốn client gọi ai-service để gợi ý ô nhập, trích xuất, so sánh và ghi vector.

c) workplace-service: `LeaveController` nhận đơn nghỉ, `TicketController` nhận yêu cầu IT; `HolidayCalendar` đếm ngày làm việc và `TicketAttachmentStore` lưu tệp đính kèm.

![Biểu đồ lớp thiết kế của assistant-service {xoay}](assets/vp/TK2_4_lop_thiet_ke_assistant.png)

*Hình 2.18. Biểu đồ lớp thiết kế của assistant-service.*

![Biểu đồ lớp thiết kế của document-service {xoay}](assets/vp/TK2_3_lop_thiet_ke_document.png)

*Hình 2.19. Biểu đồ lớp thiết kế của document-service.*

![Biểu đồ lớp thiết kế của workplace-service {xoay}](assets/vp/TK2_5_lop_thiet_ke_workplace.png)

*Hình 2.20. Biểu đồ lớp thiết kế của workplace-service.*

## 2.6. KẾT LUẬN

EAKWP được chia thành api-gateway, năm dịch vụ Java và ai-service, mỗi dịch vụ một cơ sở dữ liệu (P2); sáu tác nhân dùng 62 chức năng trong bảy module (P1). Ba chức năng chính có đủ use case, kịch bản và biểu đồ tuần tự; lớp được vẽ ở pha phân tích rồi pha thiết kế (P3). PostgreSQL giữ dữ liệu gốc, Qdrant và Neo4j giữ dữ liệu dẫn xuất với cùng mã đoạn (P4). Hai chương tiếp theo xây dựng phần AI bên trong ai-service.

<!-- PAGEBREAK -->
