# CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG EAKWP THEO KIẾN TRÚC MICROSERVICE

Chương này phân tích và thiết kế EAKWP bằng UML [@uml]: yêu cầu, kiến trúc microservice, rồi pha phân tích và pha thiết kế. Hỏi đáp có trích dẫn là chức năng cốt lõi nên được trình bày đủ bộ biểu đồ trong chương; biểu đồ của sáu chức năng chính còn lại và của identity-service, work-service nằm ở Phụ lục A và B.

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
| Người dùng | `EMPLOYEE` | Hỏi đáp, tìm kiếm, xem tài liệu được phép; gửi đơn nghỉ, yêu cầu IT; làm việc được giao, ghi giờ, tự đánh giá |
| Hỗ trợ IT | `IT_SUPPORT`, kế thừa Người dùng | Nhận, phân loại lại và xử lý yêu cầu IT |
| Quản lý | `MANAGER`, kế thừa Người dùng | Duyệt đơn nghỉ, giao và nghiệm thu việc, xác nhận giờ, chấm điểm nhân viên mình quản lý; tải tài liệu lên |
| Quản trị viên | `ADMIN`, kế thừa Quản lý | Quản lý tài khoản, phòng ban, kỳ đánh giá; duyệt tài liệu; giám sát AI |
| Dịch vụ AI | ai-service | Trích xuất, nhúng, truy xuất, trả lời |
| LLM | Hệ thống ngoài hoặc Ollama cục bộ | Viết câu trả lời từ các đoạn trích đã chọn |

*Bảng 2.2. Các tác nhân của hệ thống EAKWP.*

b) Use case tổng quan

![Use case tổng quan {h=16.2}](assets/vp/H2_3_use_case_tong_quan.png)

*Hình 2.1. Biểu đồ use case tổng quan của hệ thống EAKWP.*

c) Yêu cầu phi chức năng: bảo mật, phân quyền cả trong câu trả lời AI, an toàn AI, tin cậy, chống lạm dụng (30 yêu cầu/phút/người), truy vết và triển khai bằng một lệnh (Phụ lục A.1).

d) Yêu cầu chức năng: 62 chức năng trong bảy module

| Module | Chức năng chính |
| :--- | :--- |
| M1. Xác thực và người dùng | Đăng nhập, hồ sơ, đổi và quên mật khẩu; quản lý tài khoản, phòng ban, quản lý trực tiếp; nhập nhân viên từ Excel |
| M2. Quản lý tài liệu | Xem, lọc, tải lên, tạo phiên bản, gắn nhãn, duyệt, ngừng hiệu lực, xóa |
| M3. Nạp và xử lý tài liệu | Năm bước từ tệp đến tri thức; theo dõi tiến trình, thử lại, nạp lại |
| M4. Hỏi đáp và tìm kiếm | Hỏi đáp có trích dẫn, tìm kiếm ngữ nghĩa, xem bằng chứng trên tệp gốc, lịch sử hội thoại |
| M5. Giám sát và tri thức | Giám sát truy vấn AI, quản trị cơ sở tri thức, duyệt đề xuất câu hỏi kiểm thử |
| M6. Nghiệp vụ văn phòng | Đơn nghỉ phép, yêu cầu hỗ trợ IT, thông báo thời gian thực, thống kê đội ngũ |
| M7. Công việc và đánh giá | Giao việc, ghi và xác nhận giờ làm, chỉ số, đánh giá định kỳ; AI không chấm điểm người |

*Bảng 2.3. Bảy module chức năng.*

## 2.3. Kiến trúc microservice

a) Nguyên tắc phân rã [@richardson]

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

*Bảng 2.4. Trách nhiệm và kho dữ liệu của từng dịch vụ.*

b) Sơ đồ kiến trúc

![Kiến trúc microservice của EAKWP](assets/vp/H2_1_kien_truc_microservice.png)

*Hình 2.2. Kiến trúc microservice của EAKWP.*

c) Sự kiện giữa các dịch vụ

| Sự kiện | Bên phát → bên nhận | Tác dụng |
| :--- | :--- | :--- |
| `user.upserted` | identity → workplace, work | Cập nhật bản sao `user_directory` |
| `user.email-changed` | identity → assistant, work, document | Chuyển dữ liệu sang email mới |
| `document.index-changed` | document → assistant | Xóa hiệu lực bộ đệm câu trả lời |
| `notification.requested` | document, identity, work → workplace | Tạo thông báo, đẩy qua WebSocket |
| `holiday.changed`, `leave.changed`, `ticket.changed` | workplace → work | Cập nhật bản sao để tính giờ làm và chỉ số |

*Bảng 2.5. Các sự kiện giữa những dịch vụ.*

Sự kiện được ghi vào bảng outbox trong cùng giao dịch với thay đổi nghiệp vụ rồi mới gửi đi; bên nhận bỏ qua sự kiện đã xử lý. Lời gọi REST nội bộ kèm `X-Internal-Token` và đi qua bộ ngắt mạch, nên một dịch vụ ngừng không kéo theo dịch vụ khác.

## 2.4. Phân tích

### 2.4.1. Chức năng hỏi đáp có trích dẫn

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

*Bảng 2.6. Kịch bản chức năng hỏi đáp.*

c) Biểu đồ tuần tự pha phân tích

![Tuần tự pha phân tích hỏi đáp](assets/vp/SQ_PT_hoi_dap.png)

*Hình 2.4. Biểu đồ tuần tự pha phân tích chức năng hỏi đáp.*

### 2.4.2. Lớp thực thể của toàn hệ thống

![Biểu đồ lớp thực thể của toàn hệ thống {h=13.6}](assets/vp/PT_4_lop_thuc_the.png)

*Hình 2.5. Biểu đồ lớp thực thể pha phân tích của toàn hệ thống.*

### 2.4.3. Lớp phân tích của từng dịch vụ

Mỗi biểu đồ gồm lớp biên (màn hình, với ô nhập `in…`, vùng hiển thị `out…`, nút `sub…`) và lớp thực thể.

a) assistant-service

- `ChatPage` gửi câu hỏi; bấm trích dẫn thì mở tệp gốc ở `CitationModal`.
- `ChatMessage.ask()` trả câu trả lời kèm trích dẫn; `AgentRule.select_agent_rule()` chọn luật cho Agent.

![Biểu đồ lớp phân tích của assistant-service {h=9.4}](assets/vp/PT_3_lop_phan_tich_assistant.png)

*Hình 2.6. Biểu đồ lớp phân tích của assistant-service.*

b) document-service

- `UploadPage` tải tài liệu lên; `ReviewQueuePage` duyệt; `ComparisonPanel` so tệp mới với tài liệu đã có.
- `DocumentVersion` giữ việc duyệt và đặt hiện hành; `IngestionTask` giữ tiến trình nạp.

![Biểu đồ lớp phân tích của document-service {h=8.9}](assets/vp/PT_2_lop_phan_tich_document.png)

*Hình 2.7. Biểu đồ lớp phân tích của document-service.*

c) workplace-service

- `LeavePage`, `ApprovalsPage` cho nghỉ phép; `PublicHoliday.workingDays()` đếm ngày làm việc.
- `TicketsPage`, `TicketQueuePage` cho yêu cầu IT; `Notification.notifyUser()` báo kết quả.

![Biểu đồ lớp phân tích của workplace-service {h=9.6}](assets/vp/PT_5_lop_phan_tich_workplace.png)

*Hình 2.8. Biểu đồ lớp phân tích của workplace-service.*

## 2.5. Thiết kế

### 2.5.1. Kiến trúc phân tầng

- Năm tầng: trình bày, API, nghiệp vụ, truy cập dữ liệu và tích hợp, lưu trữ; mỗi tầng chỉ gọi tầng ngay dưới (biểu đồ ở Phụ lục B.1).
- Frontend chỉ gọi api-gateway; năm dịch vụ Java cùng một bố cục gói nên đọc một dịch vụ là đọc được các dịch vụ còn lại.
- JWT do identity-service ký; tài khoản bị khóa, đổi vai trò hay đổi mật khẩu thì token cũ bị gateway từ chối ngay.
- API dùng JSON, tác vụ dài trả `202` kèm `taskId`; danh sách API ở Phụ lục B.6.

### 2.5.2. Cơ sở dữ liệu

a) Lớp thực thể pha thiết kế

![Lớp thực thể pha thiết kế toàn hệ thống {h=14.4}](assets/vp/TK3_1_lop_thuc_the_he_thong.png)

*Hình 2.9. Biểu đồ lớp thực thể pha thiết kế của toàn hệ thống.*

b) Lựa chọn kho dữ liệu

| Kho | Dữ liệu | Lý do chọn |
| :--- | :--- | :--- |
| PostgreSQL 15 | Dữ liệu gốc của năm dịch vụ | Giao dịch ACID, ràng buộc, lọc và phân trang |
| Qdrant | Vector 384 chiều của từng đoạn, kèm quyền và nhãn | Tìm láng giềng gần theo cosine, lọc quyền ngay trong truy vấn |
| Neo4j 5 | Tài liệu, đoạn, thực thể, dữ kiện, luật | Truy vấn nhiều bước nhảy, suy diễn bằng Cypher |
| Redis 7 | Bộ đếm tần suất, bộ đệm câu trả lời | Tự hết hạn, độ trễ dưới mili giây |

*Bảng 2.7. Bốn kho dữ liệu.*

c) Sơ đồ thực thể – quan hệ (`work_db` ở Hình B.11)

![ERD tổng thể {h=10.2}](assets/vp/H2_14_erd_tong_the.png)

*Hình 2.10. Sơ đồ thực thể – quan hệ tổng thể.*

Mỗi đoạn có một `chunk_id` dùng chung ở PostgreSQL, Qdrant và Neo4j. PostgreSQL là nguồn gốc; hai kho kia dựng lại được bằng cách nạp lại, nên hệ thống không cần giao dịch phân tán.

### 2.5.3. Biểu đồ gói

Ba gói lớn ứng với ba thư mục mã nguồn; đường ghi REST là lời gọi qua mạng. Biểu đồ triển khai nằm ở Chương 6.

![Biểu đồ gói của toàn hệ thống {h=11.6}](assets/vp/TK2_0_bieu_do_goi.png)

*Hình 2.11. Biểu đồ gói của toàn hệ thống.*

### 2.5.4. Lớp thiết kế của từng dịch vụ

Biểu đồ đọc từ màn hình, qua controller và lớp truy cập dữ liệu, tới lớp thực thể.

a) assistant-service: câu hỏi đi qua `AiRateLimiter`, `AiAnswerCache` rồi `AiGatewayClient` gọi ai-service; ở đó `chat.py` giao cho Agent.

b) document-service: `DocumentController` nhận tệp, `DocumentReviewController` duyệt; bốn client gọi ai-service để gợi ý ô nhập, trích xuất, so sánh và ghi vector.

c) workplace-service: `LeaveController` và `TicketController`; `HolidayCalendar` đếm ngày làm việc, `TicketAttachmentStore` lưu tệp đính kèm.

![Biểu đồ lớp thiết kế của assistant-service {xoay}](assets/vp/TK2_4_lop_thiet_ke_assistant.png)

*Hình 2.12. Biểu đồ lớp thiết kế của assistant-service.*

![Biểu đồ lớp thiết kế của document-service {xoay}](assets/vp/TK2_3_lop_thiet_ke_document.png)

*Hình 2.13. Biểu đồ lớp thiết kế của document-service.*

![Biểu đồ lớp thiết kế của workplace-service {xoay}](assets/vp/TK2_5_lop_thiet_ke_workplace.png)

*Hình 2.14. Biểu đồ lớp thiết kế của workplace-service.*

### 2.5.5. Biểu đồ hoạt động và tuần tự của hỏi đáp

a) Biểu đồ hoạt động

![Hoạt động hỏi đáp {h=14}](assets/vp/HD_hoi_dap.png)

*Hình 2.15. Biểu đồ hoạt động chức năng hỏi đáp.*

b) Biểu đồ tuần tự pha thiết kế

![Tuần tự hỏi đáp](assets/vp/H2_11_tuan_tu_hoi_dap.png)

*Hình 2.16. Biểu đồ tuần tự chức năng hỏi đáp.*

## 2.6. KẾT LUẬN

EAKWP được chia thành api-gateway, năm dịch vụ Java và ai-service, mỗi dịch vụ một cơ sở dữ liệu (P2); sáu tác nhân dùng 62 chức năng trong bảy module (P1). Chức năng hỏi đáp được phân tích và thiết kế đủ từ use case, kịch bản đến lớp và tuần tự (P3). PostgreSQL giữ dữ liệu gốc, Qdrant và Neo4j giữ dữ liệu dẫn xuất với cùng mã đoạn (P4). Hai chương tiếp theo xây dựng phần AI bên trong ai-service.

<!-- PAGEBREAK -->
