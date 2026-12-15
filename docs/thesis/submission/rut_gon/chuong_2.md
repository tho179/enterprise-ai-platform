# CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG EAKWP THEO KIẾN TRÚC MICROSERVICE

Chương này phân tích và thiết kế EAKWP bằng UML [@uml]. Ba chức năng chính (hỏi đáp, nạp tài liệu, nghỉ phép) có đủ use case, kịch bản và biểu đồ tuần tự; biểu đồ lớp được vẽ ở cả pha phân tích và pha thiết kế.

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
| Quản lý | `MANAGER`, kế thừa Người dùng | • Xem đội ngũ mình quản lý<br>• Duyệt đơn nghỉ của nhân viên mình quản lý<br>• Giao, nghiệm thu việc; xác nhận giờ làm<br>• Đặt bộ tiêu chí, chấm điểm đánh giá<br>• Tải tài liệu lên |
| Quản trị viên | `ADMIN`, kế thừa Quản lý | • Quản lý tài khoản, phòng ban<br>• Mở và đóng kỳ đánh giá<br>• Duyệt tài liệu<br>• Giám sát AI |
| Dịch vụ AI | ai-service | • Trích xuất, nhúng tài liệu<br>• Truy xuất, trả lời |
| LLM | Hệ thống ngoài hoặc Ollama cục bộ | • Viết câu trả lời từ các đoạn trích đã chọn |

*Bảng 2.2. Các tác nhân của hệ thống EAKWP.*

Nhân viên mình quản lý là người nhận mình làm quản lý trực tiếp hoặc thuộc phòng mình làm trưởng phòng. Giờ làm của một quản lý do quản lý trực tiếp hoặc trưởng phòng của người đó xác nhận, nếu không có thì do quản trị viên; không ai tự xác nhận giờ của mình.

b) Yêu cầu chức năng

Hệ thống có 63 chức năng, chia thành bảy module.

| Module | Chức năng chính |
| :--- | :--- |
| M1. Xác thực và người dùng | • Đăng nhập, hồ sơ cá nhân<br>• Đổi và quên mật khẩu<br>• Quản lý tài khoản, phòng ban, quản lý trực tiếp<br>• Nhập nhân viên từ Excel |
| M2. Quản lý tài liệu | • Xem, lọc tài liệu<br>• Tải lên, tạo phiên bản mới<br>• Gắn nhãn, duyệt<br>• Ngừng hiệu lực, xóa |
| M3. Nạp và xử lý tài liệu | • Năm bước từ tệp đến tri thức<br>• Theo dõi tiến trình<br>• Thử lại, nạp lại |
| M4. Hỏi đáp và tìm kiếm | • Hỏi đáp có trích dẫn<br>• Tìm kiếm ngữ nghĩa<br>• Xem bằng chứng trên tệp gốc<br>• Lịch sử hội thoại |
| M5. Giám sát và tri thức | • Giám sát truy vấn AI<br>• Quản trị cơ sở tri thức<br>• Duyệt đề xuất câu hỏi kiểm thử |
| M6. Nghiệp vụ văn phòng | • Đơn nghỉ phép<br>• Yêu cầu hỗ trợ IT<br>• Thông báo thời gian thực<br>• Thống kê đội ngũ |
| M7. Công việc và đánh giá | • Xem đội ngũ mình quản lý<br>• Giao việc, theo dõi tiến độ<br>• Ghi và xác nhận giờ làm, chỉ số<br>• Đánh giá định kỳ (AI không chấm điểm người) |

*Bảng 2.3. Bảy module chức năng.*

c) Yêu cầu phi chức năng

Bảo mật, phân quyền cả trong câu trả lời AI, an toàn AI, tin cậy, chống lạm dụng (30 yêu cầu/phút/người), truy vết và triển khai bằng một lệnh.

d) Use case tổng quan

![Use case tổng quan {h=16.2}](assets/vp/H2_3_use_case_tong_quan.png)

*Hình 2.1. Biểu đồ use case tổng quan của hệ thống EAKWP.*

Đủ 63 chức năng, yêu cầu phi chức năng chi tiết và use case của từng module được trình bày ở Phụ lục A.1–A.3.

## 2.3. Kiến trúc microservice

a) Đòi hỏi của EAKWP đối với kiến trúc

Kiến trúc được chọn theo sáu đòi hỏi rút ra từ chính dự án [@richardson].

| Mã | Đòi hỏi | Lấy từ đâu |
| :--- | :--- | :--- |
| Y1 | Hai ngôn ngữ trong một hệ thống | Phần AI (OCR, mô hình nhúng, đồ thị tri thức) dùng thư viện Python; phần đăng nhập và nghiệp vụ dùng Spring Boot (Java) |
| Y2 | Các phần chịu tải rất khác nhau | ai-service cần tới 3 GB bộ nhớ, mỗi dịch vụ nghiệp vụ khoảng 320–360 MB |
| Y3 | Phần này hỏng thì phần kia vẫn chạy | Hỏi đáp dừng thì nghỉ phép, yêu cầu IT vẫn phải dùng được |
| Y4 | Dữ liệu nhạy cảm tách riêng | Mật khẩu, nhật ký AI, kết quả đánh giá con người không nằm chung một cơ sở dữ liệu |
| Y5 | Thêm hoặc sửa một module mà không dừng phần khác | Bảy module được làm dần, từng module một |
| Y6 | Chạy tại chỗ trên một máy chủ, bằng một lệnh | Tài liệu mật không được ra khỏi mạng nội bộ |

*Bảng 2.4. Sáu đòi hỏi của EAKWP đối với kiến trúc.*

b) So sánh sáu kiến trúc

✓: đáp ứng, ~: đáp ứng một phần, ✗: không đáp ứng.

| Kiến trúc | Y1 | Y2 | Y3 | Y4 | Y5 | Y6 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Monolithic Architecture | ✗ | ✗ | ✗ | ~ | ✗ | ✓ |
| Modular Monolith | ✗ | ✗ | ✗ | ~ | ~ | ✓ |
| Modular Monolith + AI service | ✓ | ✓ | ~ | ~ | ~ | ✓ |
| SOA với ESB | ✓ | ✓ | ~ | ✓ | ~ | ✗ |
| Serverless (FaaS) | ✓ | ~ | ✓ | ✓ | ✓ | ✗ |
| Microservices Architecture | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

*Bảng 2.5. So sánh sáu kiến trúc theo đòi hỏi của EAKWP.*

- Monolithic Architecture: cả hệ thống là một chương trình viết bằng một ngôn ngữ, nên không chạy được cả Python cho AI lẫn Java cho nghiệp vụ; phần AI chạy nặng hay bị lỗi thì cả hệ thống chậm hoặc dừng theo.
- Modular Monolith: mã được chia thành các module rõ ràng nhưng vẫn chạy chung một chương trình, một ngôn ngữ; một module tốn bộ nhớ hay bị lỗi vẫn kéo cả chương trình dừng.
- Modular Monolith + AI service: phần AI tách thành một dịch vụ Python chạy riêng nên giải quyết được hai ngôn ngữ và tải nặng; nhưng tài khoản, tài liệu, nghỉ phép, công việc vẫn chung một chương trình, lỗi hay cập nhật một phần vẫn dừng cả khối.
- Service-Oriented Architecture (SOA) với Enterprise Service Bus (ESB): các dịch vụ gọi nhau qua trục ESB, một phần mềm riêng và nặng, thường dùng để nối nhiều hệ thống cũ của doanh nghiệp lớn; trục hỏng thì không dịch vụ nào gọi được nhau, trong khi EAKWP xây mới.
- Serverless (Function as a Service, FaaS): mỗi chức năng là một hàm chỉ khởi động khi có yêu cầu, thường chạy trên đám mây; ai-service dùng khoảng 1,3 GB ngay cả lúc rảnh, mỗi lần khởi động lại phải nạp lại mô hình nên câu trả lời đầu tiên rất chậm (cold start).
- Microservices Architecture: mỗi phần nghiệp vụ là một dịch vụ riêng, có cơ sở dữ liệu riêng, viết bằng ngôn ngữ phù hợp; đáp ứng cả sáu đòi hỏi, cái giá là phải vận hành 13 container.

c) Vì sao Microservices Architecture hợp với EAKWP

- Y1, Y2: phần AI chạy trong ai-service (Python, trần bộ nhớ 3 GB), tách khỏi năm dịch vụ Spring Boot; nó khởi động lại hay chạy nặng khi nạp tài liệu không ảnh hưởng nghiệp vụ.
- Y3: khi thử dừng từng container (Chương 6), dừng ai-service thì chỉ hỏi đáp báo lỗi, dừng document-service thì chỉ phần tài liệu báo lỗi.
- Y4: tài khoản chỉ ở identity-service, nhật ký AI chỉ ở assistant-service, kết quả đánh giá chỉ ở work-service.
- Y5: tính năng “Đội ngũ của tôi” được thêm bằng cách dựng lại đúng hai container work-service và frontend; các dịch vụ khác không dừng.
- Y6: một tệp Docker Compose dựng cả 13 container trên một máy chủ nội bộ.
- Phương án gần nhất, Modular Monolith + AI service, thua ở Y3 và Y5 vì các phần nghiệp vụ vẫn chung một chương trình.

d) Cái giá phải trả và cách giảm

Cái giá là 13 container thay vì một hai chương trình, lời gọi qua mạng chậm hơn gọi hàm, và bản sao dữ liệu giữa các dịch vụ (như danh bạ người dùng) chỉ khớp sau vài giây. Đề tài giảm cái giá đó bằng API Gateway có Circuit Breaker, sự kiện gửi qua Transactional Outbox và RabbitMQ, và một tệp Docker Compose khởi động cả hệ thống bằng một lệnh.

e) Nguyên tắc phân rã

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

*Bảng 2.6. Trách nhiệm và kho dữ liệu của từng dịch vụ.*

f) Sự kiện giữa các dịch vụ

| Sự kiện | Bên phát → bên nhận | Tác dụng |
| :--- | :--- | :--- |
| `user.upserted` | identity → workplace, work | Cập nhật bản sao `user_directory` |
| `user.email-changed` | identity → assistant, work, document | Chuyển dữ liệu sang email mới |
| `document.index-changed` | document → assistant | Xóa hiệu lực bộ đệm câu trả lời |
| `notification.requested` | document, identity, work → workplace | Tạo thông báo, đẩy qua WebSocket |
| `holiday.changed`, `leave.changed`, `ticket.changed` | workplace → work | Cập nhật bản sao để tính giờ làm và chỉ số |

*Bảng 2.7. Các sự kiện giữa những dịch vụ.*

Sự kiện được ghi vào bảng outbox trong cùng giao dịch với thay đổi nghiệp vụ rồi mới gửi đi; bên nhận bỏ qua sự kiện đã xử lý. Lời gọi REST nội bộ kèm `X-Internal-Token` và đi qua bộ ngắt mạch, nên một dịch vụ ngừng không kéo theo dịch vụ khác.

g) Sơ đồ kiến trúc

![Kiến trúc microservice của EAKWP](assets/vp/H2_1_kien_truc_microservice.png)

*Hình 2.2. Kiến trúc microservice của EAKWP.*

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
| Hậu điều kiện | Câu trả lời hoặc lời từ chối được lưu vào phiên; một dòng `ai_audit_logs` |
| Luồng chuẩn | 1. Nhập câu hỏi.<br>2. `POST /api/ai/chat` qua gateway tới assistant-service.<br>3. `ChatHistoryService` đọc hai lượt hỏi–đáp gần nhất làm ngữ cảnh.<br>4. `AiGatewayService` tăng bộ đếm Redis, đặt phạm vi Chung, gắn vai trò.<br>5. Câu hỏi độc lập đã có trong bộ đệm: trả ngay.<br>6. ai-service giao cho Agent: nhận diện câu hỏi, chọn luật, chọn công cụ.<br>7. Truy xuất Qdrant và Neo4j có lọc quyền, ưu tiên tài liệu nội bộ, chấm lại, chọn bằng chứng.<br>8. LLM được phép theo độ mật tài liệu viết câu trả lời có trích dẫn; bộ kiểm định đối chiếu với đoạn trích.<br>9. Ghi nhật ký; có trích dẫn thì lưu bộ đệm; lưu tin nhắn vào phiên.<br>10. Giao diện hiển thị câu trả lời, trích dẫn (vết Agent chỉ hiện với quản trị viên); bấm trích dẫn để mở tệp gốc tại đoạn được tô. |
| Ngoại lệ | 4a. `429` “Bạn gửi quá nhiều yêu cầu…” (nhật ký `RATE_LIMITED`).<br>6a. ai-service không phản hồi: `502` (nhật ký `ERROR`).<br>7a. Không đủ bằng chứng: từ chối, không gọi LLM.<br>8a. Không có LLM hoặc LLM lỗi: trả trích đoạn nguyên văn.<br>8b. Câu hỏi có dấu hiệu chèn lệnh: gắn cờ, ghi nhật ký, không lưu bộ đệm. |

*Bảng 2.8. Kịch bản chức năng hỏi đáp.*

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

*Bảng 2.9. Kịch bản chức năng nạp tài liệu.*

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

*Bảng 2.10. Kịch bản chức năng nghỉ phép.*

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

Use case, kịch bản và biểu đồ trạng thái của bốn chức năng còn lại (đăng nhập, yêu cầu IT, giao việc, đánh giá), cùng lớp phân tích của identity-service và work-service, được trình bày chi tiết ở Phụ lục A.4–A.6.

## 2.5. Thiết kế

### 2.5.1. Kiến trúc phân tầng

- Năm tầng: trình bày, API, nghiệp vụ, truy cập dữ liệu và tích hợp, lưu trữ; mỗi tầng chỉ gọi tầng ngay dưới.
- Frontend chỉ gọi api-gateway; năm dịch vụ Java cùng một bố cục gói nên đọc một dịch vụ là đọc được các dịch vụ còn lại.
- JWT do identity-service ký; tài khoản bị khóa, đổi vai trò hay đổi mật khẩu thì token cũ bị gateway từ chối ngay.
- API dùng JSON, tác vụ dài trả `202` kèm `taskId`.

### 2.5.2. Lớp thực thể pha thiết kế

Biểu đồ bổ sung kiểu dữ liệu cho mọi thuộc tính của các lớp thực thể ở pha phân tích. Mỗi lớp ứng với một bảng trong cơ sở dữ liệu của dịch vụ sở hữu nó (mục 2.5.3).

![Lớp thực thể pha thiết kế toàn hệ thống {h=14.4}](assets/vp/TK3_1_lop_thuc_the_he_thong.png)

*Hình 2.13. Biểu đồ lớp thực thể pha thiết kế của toàn hệ thống.*

### 2.5.3. Cơ sở dữ liệu

a) Lựa chọn kho dữ liệu

| Kho | Dữ liệu | Lý do chọn |
| :--- | :--- | :--- |
| PostgreSQL 15 | Dữ liệu gốc của năm dịch vụ | Giao dịch ACID, ràng buộc |
| Qdrant | Vector 384 chiều của từng đoạn, kèm quyền và nhãn | Tìm láng giềng gần theo cosine, lọc quyền ngay trong truy vấn |
| Neo4j 5 | Thực thể, dữ kiện, luật | Truy vấn nhiều bước, suy diễn |
| Redis 7 | Bộ đếm, bộ đệm câu trả lời | Tự hết hạn, độ trễ dưới mili giây |

*Bảng 2.11. Bốn kho dữ liệu.*

Mỗi đoạn có một mã `chunk_id` chung cho cả ba kho PostgreSQL, Qdrant và Neo4j. PostgreSQL là nguồn gốc; hai kho kia dựng lại được bằng cách nạp lại, nên hệ thống không cần giao dịch phân tán.

Mỗi dịch vụ có cơ sở dữ liệu riêng. Ba sơ đồ dưới đây ứng với ba chức năng chính.

b) `document_db`

Tải lên, nạp và duyệt tài liệu.

![ERD document_db {h=9}](assets/vp/ERD_document.png)

*Hình 2.14. Sơ đồ thực thể – quan hệ của `document_db`.*

c) `assistant_db`

Hỏi đáp có trích dẫn. `ai_audit_logs` chỉ trỏ tới dữ liệu của dịch vụ khác nên các bảng đó được vẽ rút gọn.

![ERD assistant_db {h=9.1}](assets/vp/ERD_assistant.png)

*Hình 2.15. Sơ đồ thực thể – quan hệ của `assistant_db`.*

d) `workplace_db`

Nghỉ phép và yêu cầu IT. `approvals` ghi quyết định của cả hai loại yêu cầu nên cột `request_id` không có khóa ngoại.

![ERD workplace_db {h=8.5}](assets/vp/ERD_workplace.png)

*Hình 2.16. Sơ đồ thực thể – quan hệ của `workplace_db`.*

### 2.5.4. Biểu đồ gói

Ba gói lớn ứng với ba thư mục mã nguồn; đường ghi REST là lời gọi qua mạng. Biểu đồ triển khai nằm ở Chương 6.

![Biểu đồ gói của toàn hệ thống {h=11.6}](assets/vp/TK2_0_bieu_do_goi.png)

*Hình 2.17. Biểu đồ gói của toàn hệ thống.*

### 2.5.5. Lớp thiết kế của từng dịch vụ

Biểu đồ đọc từ màn hình, qua controller và lớp truy cập dữ liệu, tới lớp thực thể.

a) assistant-service

Câu hỏi đi qua `AiRateLimiter`, `AiAnswerCache` rồi `AiGatewayClient` gọi ai-service; ở đó `chat.py` giao cho Agent.

b) document-service

`DocumentController` nhận tệp, `DocumentReviewController` duyệt; bốn client gọi ai-service để gợi ý ô nhập, trích xuất, so sánh và ghi vector.

c) workplace-service

`LeaveController` nhận đơn nghỉ, `TicketController` nhận yêu cầu IT; `HolidayCalendar` đếm ngày làm việc và `TicketAttachmentStore` lưu tệp đính kèm.

![Biểu đồ lớp thiết kế của assistant-service {xoay}](assets/vp/TK2_4_lop_thiet_ke_assistant.png)

*Hình 2.18. Biểu đồ lớp thiết kế của assistant-service.*

![Biểu đồ lớp thiết kế của document-service {xoay}](assets/vp/TK2_3_lop_thiet_ke_document.png)

*Hình 2.19. Biểu đồ lớp thiết kế của document-service.*

![Biểu đồ lớp thiết kế của workplace-service {xoay}](assets/vp/TK2_5_lop_thiet_ke_workplace.png)

*Hình 2.20. Biểu đồ lớp thiết kế của workplace-service.*

Biểu đồ phân tầng (Phụ lục B.1), cơ sở dữ liệu của từng dịch vụ (B.2), ràng buộc và dữ liệu NoSQL (B.3), bố cục giao diện và lớp thiết kế của hai dịch vụ còn lại (B.4), biểu đồ hoạt động và biểu đồ tuần tự của bốn chức năng còn lại (B.5), API công khai (B.6) và truy vết sang thiết kế (B.8) được trình bày ở Phụ lục B.

## 2.6. KẾT LUẬN

EAKWP được chia thành api-gateway, năm dịch vụ Java và ai-service, mỗi dịch vụ một cơ sở dữ liệu (P2); sáu tác nhân dùng 63 chức năng trong bảy module (P1). Ba chức năng chính có đủ use case, kịch bản và biểu đồ tuần tự; lớp được vẽ ở pha phân tích rồi pha thiết kế (P3). PostgreSQL giữ dữ liệu gốc, Qdrant và Neo4j giữ dữ liệu dẫn xuất với cùng mã đoạn (P4). Hai chương tiếp theo xây dựng phần AI bên trong ai-service.

<!-- PAGEBREAK -->
