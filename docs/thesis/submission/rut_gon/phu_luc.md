# PHỤ LỤC

Phụ lục gồm các biểu đồ và bảng chi tiết bổ sung cho chính văn: Phụ lục A cho phần phân tích ở Chương 2 (yêu cầu phi chức năng, triển khai, use case chi tiết, kịch bản, biểu đồ tuần tự, hoạt động, trạng thái và lớp phân tích của bốn chức năng chính còn lại), Phụ lục B cho phần thiết kế ở Chương 2 (tầng, lớp thực thể và sơ đồ thực thể – quan hệ của từng dịch vụ, ràng buộc dữ liệu, API), Phụ lục C cho Chương 4 (vị trí lưu trữ và mã nối với KB, các tệp Cypher, đồ thị minh họa, mã luồng RAG). Mọi biểu đồ UML được vẽ bằng Visual Paradigm; tệp dự án nằm trong thư mục `assets/vp` của mã nguồn đồ án.

## A. BỔ SUNG CHO PHẦN PHÂN TÍCH

### A.1. Yêu cầu phi chức năng

| Nhóm | Yêu cầu | Cách đáp ứng |
| :--- | :--- | :--- |
| Bảo mật | Chỉ người đã xác thực được gọi API; mật khẩu không lưu dạng rõ; khóa tài khoản hay đổi vai trò có hiệu lực ngay | JWT ký HMAC, hạn 1 giờ; mật khẩu băm BCrypt, mật khẩu tạm phải đổi ở lần đăng nhập đầu; api-gateway hỏi identity-service trước mỗi yêu cầu có token (mục 2.3.3) |
| Bảo mật | Quên mật khẩu không làm lộ email; dịch vụ nội bộ không bị gọi từ ngoài | Trang "Quên mật khẩu" luôn trả cùng một câu, tối đa 3 yêu cầu/giờ; chỉ frontend và api-gateway mở cổng, đường dẫn nội bộ đòi hỏi `X-Internal-Token` |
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
| `ai-service` | FastAPI, Python 3.11 | 8001 | Qdrant, Neo4j, mô hình nhúng | Trích xuất, nhúng, truy xuất, tác tử |
| `postgres` | PostgreSQL 15 | 5432 | Bốn cơ sở dữ liệu | — |
| `redis` | Redis 7 | 6379 | Bộ đếm tần suất, bộ đệm câu trả lời | — |
| `rabbitmq` | RabbitMQ 4.4 | 5672 | Exchange `enterprise.events` | Chuyển sự kiện |
| `qdrant` | Qdrant 1.19 | 6333 | Collection `enterprise_documents` | Tìm kiếm vector |
| `neo4j` | Neo4j 5.26 Community | 7687 | Đồ thị tri thức (Chương 4) | Truy vấn đồ thị |
| `ollama` | Ollama 0.12 (tùy chọn) | 11434 | Mô hình chạy cục bộ | LLM cho tài liệu mật |

*Bảng A.2. Các container, dữ liệu sở hữu và vai trò.*

api-gateway dùng Spring Boot 4.2 vì Spring Cloud Gateway 2026.0 đòi hỏi bản này; các dịch vụ khác giữ 4.1. Chỉ frontend và api-gateway mở cổng ra ngoài; các dịch vụ còn lại chỉ nghe trong mạng Docker hoặc trên `127.0.0.1`. Ollama chỉ chạy khi bật profile `local-llm`.

Hệ thống chạy bằng Docker Compose trên một máy chủ (Hình A.1): mỗi kho dữ liệu có một volume riêng, bốn dịch vụ Java dùng chung module `platform-common`.

![Biểu đồ triển khai](assets/vp/TK_trien_khai.png)

*Hình A.1. Biểu đồ triển khai.*

### A.3. Phân rã module và chức năng

![Sơ đồ phân rã chức năng {xoay}](assets/vp/H2_2_phan_ra_chuc_nang.png)

*Hình A.2. Phân rã hệ thống EAKWP thành 6 module và 47 chức năng.*

### A.4. Use case chi tiết theo module

#### M1. Xác thực và quản lý người dùng

![Use case M1](assets/vp/H2_4_uc_xac_thuc_nguoi_dung.png)

*Hình A.3. Use case của module Xác thực và quản lý người dùng.*

Use case Đăng nhập kiểm tra email, mật khẩu và trạng thái tài khoản rồi cấp JWT có vai trò; hệ thống nội bộ không có tự đăng ký. Quên mật khẩu và Đổi mật khẩu mở rộng Đăng nhập: yêu cầu quên mật khẩu được quản trị viên xác minh rồi đặt lại hoặc từ chối, người còn mật khẩu tạm phải đổi mật khẩu trước khi dùng hệ thống. Người dùng chỉ tự sửa số điện thoại trong hồ sơ; quản trị viên quản lý tài khoản (email thuộc tên miền công ty) và gán quản lý trực tiếp, không cho tạo vòng lặp quản lý.

#### M2. Quản lý tài liệu

![Use case M2 {h=7.8}](assets/vp/H2_5_uc_quan_ly_tai_lieu.png)

*Hình A.4. Use case tra cứu và vòng đời tài liệu.*

![Use case M2 quản trị tài liệu](assets/vp/H2_5b_uc_quan_tri_tai_lieu.png)

*Hình A.5. Use case duyệt, gắn nhãn và hiệu lực tài liệu.*

Mọi vai trò xem danh sách, chi tiết, đoạn trích và tệp gốc của tài liệu mình được đọc (Hình A.4). Quản lý và quản trị viên tải lên tài liệu mới hoặc phiên bản mới; chỉ quản trị viên duyệt hoặc từ chối phiên bản (từ chối phải ghi lý do), gắn nhãn mức ràng buộc, độ mật, người phụ trách, hạn rà soát, và ngừng hoặc khôi phục hiệu lực (Hình A.5). Phiên bản chờ duyệt chưa được trợ lý dùng; ngừng hiệu lực gỡ tài liệu khỏi Qdrant và Neo4j nhưng giữ hồ sơ và tệp gốc để tra cứu.

#### M3. Nạp và xử lý tài liệu

![Use case M3 {h=5.4}](assets/vp/H2_6_uc_nap_tai_lieu.png)

*Hình A.6. Use case của module Nạp và xử lý tài liệu.*

Nạp tài liệu chạy bất đồng bộ qua năm bước: đọc tệp và OCR trang quét, chia đoạn theo Chương/Điều, lưu `document_chunks`, nhúng và ghi kho vector cùng đồ thị, rồi đánh dấu `INGESTED`; phiên bản chưa duyệt dừng sau bước thứ ba. Giao diện theo dõi trạng thái theo mã nhiệm vụ; phiên bản `FAILED` được thử lại, phiên bản hiện hành được nạp lại khi đổi bộ chia đoạn.

#### M4. Hỏi đáp và tìm kiếm

![Use case M4](assets/vp/H2_7_uc_hoi_dap_tim_kiem.png)

*Hình A.7. Use case của module Hỏi đáp và tìm kiếm.*

Hỏi đáp trả lời có số trích dẫn trỏ tới đoạn và trang; tìm kiếm ngữ nghĩa trả các đoạn gần nghĩa nhất kèm điểm. Cả hai dùng chung giới hạn tần suất, lọc theo quyền và nhật ký; phiên hội thoại lưu phía máy chủ và người dùng đánh giá được từng câu trả lời.

#### M5. Giám sát và quản trị tri thức

Trên Hình 2.2, module này gồm ba use case: Giám sát truy vấn AI, Quản trị cơ sở tri thức đồ thị (trong đó có chạy bộ đánh giá truy xuất với bốn cấu hình) và Duyệt câu hỏi đề xuất do người dùng đánh giá tốt. Chúng không thuộc năm chức năng chính nên không vẽ biểu đồ riêng.

#### M6. Nghiệp vụ văn phòng

![Use case M6](assets/vp/H2_8b_uc_van_phong.png)

*Hình A.8. Use case module Nghiệp vụ văn phòng.*

Người dùng gửi đơn nghỉ phép (chỉ đếm ngày làm việc, phép năm mặc định 12 ngày, phần vượt số dư là nghỉ không lương), xem số dư và hủy đơn còn chờ; quản lý trực tiếp duyệt hoặc từ chối, không ai tự duyệt đơn của mình. Người dùng gửi yêu cầu IT kèm tệp đến 10 MB và được AI đề xuất nhóm, mức ưu tiên; Hỗ trợ IT tiếp nhận, xử lý với gợi ý các bước từ kho tri thức; người gửi xác nhận đóng hoặc mở lại. Thông báo được đẩy qua WebSocket; quản lý xem thống kê nghỉ phép và yêu cầu IT của nhân viên mình.

### A.5. Kịch bản của bốn chức năng chính còn lại

#### Kịch bản Đăng nhập

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng |
| Trước / sau | Có tài khoản do quản trị viên cấp, chưa đăng nhập / Trình duyệt giữ JWT hạn 1 giờ, mở trang Tổng quan (mọi vai trò); tải lại trang thì ở nguyên trang đang xem |
| Luồng chuẩn | 1. Nhập email, mật khẩu.<br>2. `POST /api/auth/login` qua gateway tới identity-service.<br>3. `AuthService` tìm người dùng theo email.<br>4. So khớp BCrypt.<br>5. Kiểm tra tài khoản còn hoạt động.<br>6. `JwtService` sinh JWT.<br>7. Trả `token`, `role`, `fullName`, `mustChangePassword`.<br>8. Giao diện lưu phiên và mở trang Tổng quan, không quay lại trang của phiên trước (phiên đó có thể thuộc vai trò khác). |
| Ngoại lệ | 3a/4a. Sai email hoặc mật khẩu: `401` "Email hoặc mật khẩu không đúng."<br>5a. Tài khoản bị khóa: `403` "Tài khoản đã bị khóa."<br>8a. `mustChangePassword = true`: chuyển tới trang đổi mật khẩu; mọi API khác trả `403 PASSWORD_CHANGE_REQUIRED`.<br>8b. Token hết hạn hoặc cấp trước lần đổi mật khẩu gần nhất: `401`, về trang đăng nhập.<br>Quên mật khẩu: bấm "Quên mật khẩu?", gửi email (`POST /api/auth/forgot-password`, luôn `202`); quản trị viên xác minh và cấp mật khẩu tạm, người dùng đăng nhập theo nhánh 8a. |

*Bảng A.3. Kịch bản Đăng nhập.*

#### Kịch bản Tải lên, nạp và duyệt tài liệu

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Quản lý hoặc Quản trị viên (tải lên); Quản trị viên (duyệt); Dịch vụ AI |
| Trước / sau | Đăng nhập `MANAGER` hoặc `ADMIN`, có tệp / Có tài liệu, phiên bản 1 và nhiệm vụ nạp; quản lý tải lên thì là người phụ trách; nạp xong thì phiên bản ở trạng thái chờ duyệt và chỉ được trợ lý dùng sau khi quản trị viên duyệt |
| Luồng chuẩn | 1. Nhập mã, tiêu đề, danh mục, vai trò được đọc (trống là `*`), nhãn; chọn tệp.<br>2. `POST /api/documents/upload` (multipart).<br>3. Kiểm tra mã chưa tồn tại.<br>4. Kiểm tra tệp: đuôi được hỗ trợ, byte đầu khớp đuôi (`%PDF-` cho PDF, ZIP cho DOCX/XLSX, không có byte NUL cho văn bản), không quá 25 MB; lưu với tên UUID, tính SHA-256.<br>5. Lưu tài liệu, phiên bản số 1 (`PROCESSING`, chờ duyệt) và nhiệm vụ nạp trong một giao dịch.<br>6. Giao nhiệm vụ cho hàng đợi nạp, trả ngay `202` kèm mã nhiệm vụ.<br>7. Giao diện hiển thị tiến trình.<br>8. Nạp xong bước 3, phiên bản `INGESTED` chờ duyệt; quản trị viên nhận thông báo.<br>9. Quản trị viên bấm Duyệt: phiên bản được ghi vào Qdrant, Neo4j và thành hiện hành; người tải lên nhận thông báo kết quả. |
| Ngoại lệ | 3a. `409` "Mã tài liệu đã tồn tại."<br>4a. `400` "Vui lòng chọn tệp tài liệu."<br>4b. `400` "Chỉ hỗ trợ tệp PDF, Word (.docx), Excel (.xlsx), Markdown, HTML hoặc văn bản (.txt)."<br>4c. `400` "Nội dung tệp không khớp với định dạng .pdf."<br>4d. `413` "Tệp vượt quá 25 MB."<br>5a. Lỗi khi lưu: xóa tệp vừa ghi.<br>7a. Lỗi khi nạp: phiên bản `FAILED` kèm lý do.<br>9a. Từ chối (bắt buộc lý do): phiên bản `REJECTED`, không được dùng; người tải lên nhận lý do.<br>9b. Quản lý gọi duyệt hoặc từ chối: `403` "Chỉ quản trị viên được duyệt tài liệu."<br>9c. Quản trị viên tự duyệt khi cấu hình bắt buộc người duyệt thứ hai: `403`. |

*Bảng A.4. Kịch bản Tải lên, nạp và duyệt tài liệu.*

#### Kịch bản Gửi và duyệt đơn nghỉ phép

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng (gửi); Quản lý trực tiếp hoặc Quản trị viên (duyệt) |
| Trước / sau | Đăng nhập / Đơn `PENDING` được lưu, người duyệt được báo; sau quyết định, đơn `APPROVED` hoặc `REJECTED`, một dòng `approvals`, nhân viên được báo |
| Luồng chuẩn | 1. Mở Nghỉ phép, tab Tạo đơn nghỉ; chọn ngày bắt đầu, ngày kết thúc, nhập lý do. Giao diện hiện số ngày làm việc.<br>2. `POST /api/leave-requests` tới workplace-service.<br>3. Kiểm tra khoảng ngày, đếm ngày làm việc, kiểm tra trùng đơn.<br>4. Tính số dư năm (đã trừ đơn đang chờ) và số ngày không lương.<br>5. Lưu đơn `PENDING`; báo người duyệt: quản lý trực tiếp đang hoạt động, nếu không có thì các quản trị viên.<br>6. Người duyệt mở Phê duyệt nghỉ phép, xem lịch sử đơn của nhân viên, bấm Duyệt hoặc Từ chối kèm ghi chú (`PATCH .../approve`, `.../reject`).<br>7. Kiểm tra quyền, cập nhật đơn, ghi `approvals`, báo nhân viên. |
| Ngoại lệ | 3a. Ngày kết thúc trước ngày bắt đầu, ngày đã qua, kéo sang năm sau, chỉ gồm thứ Bảy, Chủ nhật: `400`.<br>3b. Trùng đơn đang chờ hoặc đã duyệt: `409`.<br>4a. Vượt số dư mà chưa xác nhận: `400 LEAVE_EXCEEDS_BALANCE`; giao diện hỏi xác nhận nghỉ không lương rồi gửi lại.<br>7a. Người duyệt không phải quản lý trực tiếp, không phải quản trị viên, hoặc duyệt đơn của chính mình: `403`.<br>7b. Đơn đã được xử lý hoặc hủy: `409`.<br>Nhân viên hủy đơn còn chờ: `CANCELLED`. |

*Bảng A.5. Kịch bản Gửi và duyệt đơn nghỉ phép.*

#### Kịch bản Gửi và xử lý yêu cầu IT

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng (gửi); Hỗ trợ IT (xử lý); Dịch vụ AI |
| Trước / sau | Đăng nhập / Yêu cầu có mã `IT-<năm>-<số>`, đi qua `OPEN → IN_PROGRESS → RESOLVED → CLOSED`; mỗi bước ghi `approvals` và báo người liên quan |
| Luồng chuẩn | 1. Mở Yêu cầu IT, tab Tạo yêu cầu; nhập tiêu đề, mô tả, có thể đính kèm tệp.<br>2. Bấm Phân tích bằng AI: `POST /api/it-requests/classify-preview`; ai-service chấm theo từ khóa, độ tin cậy dưới 0,6 thì hỏi LLM; trả nhóm, mức ưu tiên, độ tin cậy.<br>3. Người gửi áp dụng hoặc sửa đề xuất, bấm Gửi (`POST /api/it-requests`); đề xuất của AI được lưu kèm để đo độ chính xác.<br>4. Lưu yêu cầu `OPEN`, báo nhóm Hỗ trợ IT.<br>5. Hỗ trợ IT bấm Tiếp nhận (`PATCH .../assign`): `IN_PROGRESS`, người gửi được báo.<br>6. Bấm Gợi ý xử lý: tác tử hỏi đáp tìm các bước trong kho tri thức, có trích dẫn.<br>7. Ghi cách xử lý, bấm Xử lý xong (`.../resolve`): `RESOLVED`, người gửi được báo.<br>8. Người gửi xác nhận đóng (`CLOSED`) hoặc mở lại (`REOPENED`). |
| Ngoại lệ | 2a. AI không phản hồi: trả `UNCLASSIFIED`, người gửi tự chọn.<br>3a. Thiếu tiêu đề, mô tả hoặc nhóm sai: `400`.<br>3b. Tệp đính kèm quá 10 MB: yêu cầu vẫn được tạo, giao diện báo chưa tải được tệp.<br>5a. Yêu cầu đã có người khác nhận: `409`.<br>6a. Kho tri thức không có nội dung phù hợp: danh sách kiểm tra theo nhóm, ghi rõ không có trích dẫn.<br>7a. Người xử lý không phải người đã nhận: `403`. |

*Bảng A.6. Kịch bản Gửi và xử lý yêu cầu IT.*

### A.6. Biểu đồ tuần tự của bốn chức năng chính còn lại

#### Đăng nhập

![Tuần tự đăng nhập](assets/vp/H2_9_tuan_tu_dang_nhap.png)

*Hình A.9. Biểu đồ tuần tự chức năng Đăng nhập.*

#### Tải lên và nạp tài liệu

![Tuần tự tải lên](assets/vp/SQ_tai_len.png)

*Hình A.10. Biểu đồ tuần tự chức năng Tải lên và nạp tài liệu (1): tải lên.*

![Tuần tự nạp và duyệt](assets/vp/SQ_nap_duyet.png)

*Hình A.11. Biểu đồ tuần tự chức năng Tải lên và nạp tài liệu (2): nạp, duyệt và công bố.*

#### Gửi và duyệt đơn nghỉ phép

![Tuần tự gửi đơn nghỉ](assets/vp/SQ_nghi_phep_gui.png)

*Hình A.12. Biểu đồ tuần tự chức năng Gửi và duyệt đơn nghỉ phép (1): gửi đơn.*

![Tuần tự duyệt đơn nghỉ](assets/vp/SQ_nghi_phep_duyet.png)

*Hình A.13. Biểu đồ tuần tự chức năng Gửi và duyệt đơn nghỉ phép (2): duyệt đơn.*

#### Gửi và xử lý yêu cầu IT

![Tuần tự gửi yêu cầu IT](assets/vp/SQ_yeu_cau_it_gui.png)

*Hình A.14. Biểu đồ tuần tự chức năng Gửi và xử lý yêu cầu IT (1): gửi yêu cầu.*

![Tuần tự xử lý yêu cầu IT {xoay}](assets/vp/SQ_yeu_cau_it_xu_ly.png)

*Hình A.15. Biểu đồ tuần tự chức năng Gửi và xử lý yêu cầu IT (2): tiếp nhận và xử lý.*

### A.7. Biểu đồ hoạt động và biểu đồ trạng thái

#### Đăng nhập

![Hoạt động đăng nhập](assets/vp/HD_dang_nhap.png)

*Hình A.16. Biểu đồ hoạt động chức năng Đăng nhập.*

#### Tải lên, nạp và duyệt tài liệu

![Hoạt động tải lên và nạp](assets/vp/HD_tai_len_nap.png)

*Hình A.17. Biểu đồ hoạt động chức năng Tải lên và nạp tài liệu.*

Phiên bản tài liệu (Hình A.18) ở trạng thái Đã nạp có ba trạng thái con: chờ duyệt, hiện hành và không hiện hành; phiên bản chờ duyệt chỉ có thể được duyệt hoặc từ chối, chỉ phiên bản hiện hành được nạp lại. Nhiệm vụ nạp (Hình A.19) được lưu bền trong cơ sở dữ liệu; nhiệm vụ đang xử lý dở khi dịch vụ khởi động lại được giao lại, nhiệm vụ công bố tạo ra khi phiên bản được duyệt bắt đầu từ bước 4.

![Trạng thái phiên bản {h=5.6}](assets/vp/TT_phien_ban.png)

*Hình A.18. Biểu đồ trạng thái của một phiên bản tài liệu.*

![Trạng thái nhiệm vụ nạp](assets/vp/TT_nhiem_vu_nap.png)

*Hình A.19. Biểu đồ trạng thái của nhiệm vụ nạp.*

#### Gửi và duyệt đơn nghỉ phép

Người duyệt đơn là quản lý trực tiếp nếu người đó còn hoạt động và còn vai trò Quản lý; nếu không thì là các quản trị viên. Cùng một quy tắc được dùng khi gửi thông báo, khi duyệt, khi liệt kê đơn chờ và khi xem lịch sử, nên người được báo cũng là người được duyệt.

![Hoạt động nghỉ phép](assets/vp/HD_nghi_phep.png)

*Hình A.20. Biểu đồ hoạt động chức năng Gửi và duyệt đơn nghỉ phép.*

Đơn vượt số dư không bị chặn mà được hỏi lại: nhân viên đồng ý nghỉ không lương phần vượt thì đơn được gửi lại kèm xác nhận.

Đơn nghỉ (Hình A.21) từ Chờ duyệt chuyển sang Đã duyệt, Bị từ chối (người duyệt) hoặc Đã hủy (nhân viên hủy), đều là trạng thái cuối.

![Trạng thái đơn nghỉ phép](assets/vp/TT_don_nghi.png)

*Hình A.21. Biểu đồ trạng thái của đơn nghỉ phép.*

#### Gửi và xử lý yêu cầu IT

![Hoạt động yêu cầu IT](assets/vp/HD_yeu_cau_it.png)

*Hình A.22. Biểu đồ hoạt động chức năng Gửi và xử lý yêu cầu IT.*

Đề xuất của AI chỉ là gợi ý: người gửi quyết định nhóm và mức ưu tiên cuối cùng, đề xuất được lưu kèm yêu cầu để đo độ chính xác.

Yêu cầu IT (Hình A.23) có vòng mở lại: yêu cầu đã xử lý hoặc đã đóng được người gửi mở lại thì quay về hàng đợi.

![Trạng thái yêu cầu IT](assets/vp/TT_yeu_cau_it.png)

*Hình A.23. Biểu đồ trạng thái của yêu cầu IT (`it_tickets`).*

### A.8. Biểu đồ lớp phân tích của bốn chức năng chính còn lại

![Biểu đồ lớp phân tích của chức năng Đăng nhập {h=9.5}](assets/vp/PT_5_bce_dang_nhap.png)

*Hình A.24. Biểu đồ lớp phân tích chức năng Đăng nhập.*

![Biểu đồ lớp phân tích của chức năng Tải lên và nạp tài liệu {h=10.5}](assets/vp/PT_2_bce_nap_tai_lieu.png)

*Hình A.25. Biểu đồ lớp phân tích chức năng Tải lên, nạp và duyệt tài liệu.*

![Biểu đồ lớp phân tích của chức năng Gửi và duyệt đơn nghỉ phép {h=10}](assets/vp/PT_6_bce_nghi_phep.png)

*Hình A.26. Biểu đồ lớp phân tích chức năng Gửi và duyệt đơn nghỉ phép.*

![Biểu đồ lớp phân tích của chức năng Gửi và xử lý yêu cầu IT {h=11.8}](assets/vp/PT_7_bce_yeu_cau_it.png)

*Hình A.27. Biểu đồ lớp phân tích chức năng Gửi và xử lý yêu cầu IT.*

## B. BỔ SUNG CHO PHẦN THIẾT KẾ

### B.1. Tầng, lớp và phụ thuộc

| Tầng | Lớp (dịch vụ Java / ai-service) | Phương thức chính | Phụ thuộc được phép |
| :--- | :--- | :--- | :--- |
| 1. Trình bày | `LoginPage`, `ChatPage`, `SearchPage`, `DocumentsPage`, `UploadPage`, `UsersPage`, `LeavePage`, `ApprovalsPage`, `TicketsPage`, `TicketQueuePage` (React); quyền theo vai trò ở một chỗ (`permissions.ts`) | `chatApi.ask`, `documentsApi.*`, `leaveApi.*`, `ticketsApi.*` | Chỉ REST và WebSocket qua api-gateway |
| 2. API | api-gateway; `AuthController`, `UserController`, `DocumentController`, `AiGatewayController`, `LeaveController`, `TicketController`, `NotificationController` / router `chat`, `search`, `extract`, `ingest`, `tickets`, `knowledge_graph` | `login`, `upload`, `setCurrent`, `chat`, `approve`, `assign` / `ask_document_question`, `ingest_chunks`, `classify` | Tầng 3; quyền qua cấu hình bảo mật, `X-Internal-Token` |
| 3. Nghiệp vụ | `AuthService`, `UserService`, `DocumentService`, `DocumentReviewService`, `IngestionQueue`, `IngestionService`, `AiGatewayService`, `LeaveService`, `TicketService`, `NotificationService` / `RuleBasedAgent`, `RAGService`, `answer_policy`, `tickets` | `upload`, `approve`, `process`, `chat`, `create`, `approversOf` / `ask`, `retrieve_hits`, `classify`, `suggest` | Tầng 4 |
| 4. Truy cập dữ liệu, tích hợp | `*Repository`, `AiParseClient`, `AiIngestClient`, `AiGatewayClient`, `AiRateLimiter`, `PdfProcessor`, `EventPublisher`, `OutboxRelay`, `UserDirectorySync` / `VectorRetriever`, `EmbeddingService`, `RerankerService`, `QdrantService`, `Neo4jStore`, `llm_client` | `parse`, `ingest`, `allow`, `publish` / `search`, `rerank`, `graph_candidates`, `chat_completion` | Tầng 5 |
| 5. Lưu trữ | PostgreSQL (4 CSDL), Redis, RabbitMQ, kho tệp / Qdrant, Neo4j, API LLM | JPA, `INCR`, AMQP / HTTP, Bolt + Cypher, HTTPS | Không phụ thuộc ngược |

*Bảng B.1. Tầng, lớp, phương thức chính và phụ thuộc được phép.*

### B.2. Lớp thực thể pha thiết kế của từng dịch vụ

![Lớp thực thể identity-service {h=6.2}](assets/vp/TK3_2_lop_thuc_the_identity.png)

*Hình B.1. Biểu đồ lớp thực thể pha thiết kế của identity-service.*

![Lớp thực thể document-service](assets/vp/TK3_3_lop_thuc_the_document.png)

*Hình B.2. Biểu đồ lớp thực thể pha thiết kế của document-service.*

![Lớp thực thể assistant-service](assets/vp/TK3_4_lop_thuc_the_assistant.png)

*Hình B.3. Biểu đồ lớp thực thể pha thiết kế của assistant-service.*

![Lớp thực thể workplace-service](assets/vp/TK3_5_lop_thuc_the_workplace.png)

*Hình B.4. Biểu đồ lớp thực thể pha thiết kế của workplace-service.*

### B.3. Truy vết từ chức năng sang thiết kế

| Chức năng | Lớp phân tích (biên; thực thể) | Lớp thiết kế (giao diện → controller → service → truy cập dữ liệu) | API | Dữ liệu |
| :--- | :--- | :--- | :--- | :--- |
| Đăng nhập | GDDangNhap, GDDoiMatKhau, GDQuenMatKhau; NguoiDung, PhienDangNhap, YeuCauDatLaiMatKhau | `LoginPage`, `ChangePasswordPage` → `AuthController`, `MeController` → `AuthService`, `ProfileService`, `PasswordResetService`, `JwtService` → `UserRepository`, `PasswordResetRequestRepository` | `POST /api/auth/login`, `/forgot-password`; `PATCH /api/me/password` | `users`, `password_reset_requests` |
| Tải lên, nạp và duyệt tài liệu | GDTaiLenTaiLieu, GDDuyetTaiLieu, GDTienTrinhNap; TaiLieu, PhienBan, NhiemVuNap, TepGoc, DoanTaiLieu | `UploadPage`, `ReviewQueuePage` → `DocumentController`, `DocumentReviewController`, `IngestionController` → `DocumentService`, `DocumentReviewService`, `IngestionService` → các repository tài liệu, `AiParseClient`, `AiIngestClient` | `POST /api/documents/upload`; `POST /versions/{id}/approve`, `/reject`; `GET /api/ai/status/{taskId}` | `documents`, `document_versions`, `ingestion_tasks`, `document_chunks`; Qdrant, Neo4j |
| Hỏi đáp có trích dẫn | GDHoiDap, GDXemNguon; PhienHoiThoai, TinNhan, TrichDan, DoanTaiLieu, DuKien, LuatTacTu, NhatKyAI | `ChatPage` → `AiGatewayController` → `AiGatewayService`, `ChatHistoryService` → `AiGatewayClient`, `AiAuditLogRepository`; ai-service: `RuleBasedAgent` → `RAGService` → `VectorRetriever`, `Neo4jStore` | `POST /api/ai/chat` → `/api/v1/chat/ask` | `chat_sessions`, `chat_messages`, `chat_citations`, `ai_audit_logs`; Qdrant, Neo4j |
| Gửi và duyệt đơn nghỉ phép | GDTaoDonNghi, GDPheDuyetNghiPhep; NguoiDung, DonNghiPhep, QuyetDinh, ThongBao | `LeavePage`, `ApprovalsPage` → `LeaveController` → `LeaveService`, `NotificationService` → `LeaveRequestRepository`, `ApprovalRepository`, `NotificationRepository` | `POST /api/leave-requests`; `PATCH /{id}/approve`, `/reject`, `/cancel` | `leave_requests`, `approvals`, `notifications`, `user_directory` |
| Gửi và xử lý yêu cầu IT | GDTaoYeuCauIT, GDXuLyYeuCauIT; YeuCauIT, TepDinhKem, DoanTaiLieu, QuyetDinh, ThongBao | `TicketsPage`, `TicketQueuePage` → `TicketController` → `TicketService`, `NotificationService` → `TicketRepository`, `ApprovalRepository`; ai-service phân loại và gợi ý xử lý | `POST /api/it-requests`, `/classify-preview`; `PATCH /{id}/assign`, `/resolve`, `/close`, `/reopen` | `it_tickets`, `approvals`, `notifications` |

*Bảng B.2. Truy vết từ chức năng chính sang lớp phân tích, lớp thiết kế, API và dữ liệu.*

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
| `document_chunks`, `ingestion_tasks` | `chunk_id` UNIQUE; FK → phiên bản | `chunk_id` dùng chung ở ba kho; `section_path` ví dụ "Chương IV > Điều 16"; `kind` ∈ {PROCESS, REINDEX, PUBLISH}, `step` từ 0 đến 5 |
| `ai_audit_logs` | — | `action` ∈ {CHAT, SEARCH}; `status` ∈ {OK, ERROR, RATE_LIMITED}; câu hỏi đã che dữ liệu cá nhân |
| `chat_messages`, `chat_citations`, `qa_suggestions` | FK CASCADE; `message_id` của đề xuất UNIQUE | `status` ∈ {ANSWERED, REFUSED}; `feedback` ∈ {−1, 1}; trích dẫn lưu đoạn như lúc trả lời |
| `leave_requests` | `CHECK end_date ≥ start_date`, `total_days > 0`, `0 ≤ unpaid_days ≤ total_days` | `status` ∈ {PENDING, APPROVED, REJECTED, CANCELLED}; `version` chống hai người quyết định cùng lúc |
| `it_tickets` | `ticket_code` UNIQUE; `CHECK` mức ưu tiên, trạng thái | Mã `IT-<năm>-<số>` lấy từ sequence; `ai_*` giữ đề xuất của AI để so với lựa chọn cuối |

*Bảng B.3. Ràng buộc và miền giá trị của các bảng.*

#### Cấu trúc dữ liệu trong Qdrant, Redis và Neo4j

| Trường payload | Nguồn | Dùng để |
| :--- | :--- | :--- |
| `chunk_id`, `content` | `document_chunks` | Trả về đoạn, nối lại PostgreSQL |
| `document_id`, `document_code`, `title`, `document_type` | `documents` | Lọc theo tài liệu, hiển thị nguồn |
| `version_id`, `version_number` | `document_versions` | Xóa vector của một phiên bản |
| `allowed_roles`, `authority`, `domain`, `sensitivity` | `documents` | Lọc quyền, ưu tiên nội bộ, chọn nhà cung cấp LLM |
| `file_format`, `page_start`, `page_end`, `chunk_index`, `section_path` | `document_versions`, `document_chunks` | Trích dẫn theo trang (PDF) hoặc theo mục (định dạng khác) |

*Bảng B.4. Payload của một điểm trong Qdrant.*

![Cấu trúc Qdrant và Redis](assets/vp/CSDL_qdrant_redis.png)

*Hình B.9. Cấu trúc dữ liệu trong Qdrant và Redis.*

Redis giữ ba loại khóa. `ai:rate:{email}:{phút}` đếm số yêu cầu của một người trong một phút và tự hết hạn sau hai phút. `ai:answers:{sha256}` lưu câu trả lời trong 24 giờ; giá trị băm được tính từ phiên bản chỉ mục, vai trò, câu hỏi đã chuẩn hóa và phạm vi tài liệu. `ai:answers:version` là số phiên bản chỉ mục, tăng lên mỗi khi có sự kiện `document.index-changed`.

Lược đồ đồ thị của Neo4j (các loại nút, quan hệ và ba tầng dữ liệu, bản thể, luật) được trình bày ở mục 4.5.2.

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
| AI | `POST /api/ai/chat`, `/api/ai/search`; `GET /api/ai/scopes`, `/api/ai/health` | assistant | Đăng nhập, 30 lần/phút |
| | `GET /api/ai/audit`, `/api/ai/monitoring` | assistant | ADMIN |
| Lịch sử | `GET`, `DELETE /api/chat/sessions[/{id}]`; `POST /api/chat/messages/{id}/feedback` | assistant | Chủ hội thoại |
| Đề xuất | `GET /api/knowledge/suggestions`; `POST /{id}/accept`, `/reject`; `GET /export` | assistant | MANAGER, ADMIN |
| Nghỉ phép | `GET`, `POST /api/leave-requests`; `GET /balance`, `/{id}/history`; `PATCH /{id}/cancel` | workplace | Đăng nhập (đơn của mình) |
| | `PATCH /api/leave-requests/{id}/approve`, `/reject` | workplace | MANAGER (quản lý trực tiếp), ADMIN |
| Yêu cầu IT | `GET`, `POST /api/it-requests`; `POST /classify-preview`, `/{id}/attachment`; `PATCH /{id}/close`, `/reopen`; `GET /{id}/history` | workplace | Đăng nhập (yêu cầu của mình) |
| | `PATCH /api/it-requests/{id}/assign`, `/resolve`, `/classify`; `GET /{id}/suggestions` | workplace | IT_SUPPORT, ADMIN |
| Thông báo, thống kê | `GET /api/notifications`, `PATCH /{id}/read`, `/read-all`, WebSocket `/ws/notifications`; `GET /api/reports/summary` | workplace | Đăng nhập; MANAGER, ADMIN |

*Bảng B.5. API công khai qua api-gateway.*

## C. BỔ SUNG CHO CHƯƠNG 4

### C.1. Vị trí lưu trữ và mã nối ai-service với KB

Về vị trí vật lý, KB là cơ sở dữ liệu `neo4j` trong container `neo4j` (ảnh `neo4j:5.26.32-community`), dữ liệu nằm ở Docker volume `neo4j_data`; ai-service kết nối qua Bolt theo các biến `NEO4J_URI` (`bolt://neo4j:7687` trong Docker Compose), `NEO4J_USER`, `NEO4J_PASSWORD`, `NEO4J_DATABASE`. Mười tệp Cypher nằm ở `ai-service/app/knowledge_graph/cypher/`, bản xuất tự chứa ở `ai-service/data/kb/kb_export.cypher`. Đoạn mã dưới đây là chỗ nối giữa ai-service và KB: mỗi khối `// :name …` trong tệp Cypher thành một hằng truy vấn, và một driver Bolt dùng chung chạy các truy vấn đó.

```py
# ai-service/app/knowledge_graph/schema.py: mỗi khối "// :name X" thành hằng schema.X
QUERIES = load_queries()   # đọc cypher/00_ontology … 09_inference

# ai-service/app/knowledge_graph/store.py: một driver Bolt cho cả KB
class Neo4jStore:
    def __init__(self, uri, user, password, database="neo4j"):
        self.driver = GraphDatabase.driver(uri, auth=(user, password),
                                           connection_timeout=3.0)
    def query(self, name, **params):   # chạy truy vấn có tên
        return self._run(schema.QUERIES[name], **params)

# ai-service/app/knowledge_graph/service.py: get_store() đọc cấu hình NEO4J_*
store = Neo4jStore(uri=settings.NEO4J_URI, user=settings.NEO4J_USER,
                   password=settings.NEO4J_PASSWORD, database=settings.NEO4J_DATABASE)
store.verify(); store.init_schema()   # ràng buộc, chỉ mục (01_schema)
```

### C.2. Các tệp Cypher, kiểu cạnh và truy vấn suy diễn

| Tệp | Nội dung |
| :--- | :--- |
| `00_ontology` | Bản thể: 6 lớp thực thể, 50 khái niệm, 144 tên gọi khác, 2 thuộc tính đơn trị, 4 loại nguồn, 12 phương pháp trích xuất |
| `01_schema` | Ràng buộc duy nhất; chỉ mục toàn văn có gấp dấu; chỉ mục vector 384 chiều |
| `02_ingest` | Ghi Document, Chunk, Entity và các cạnh; lan truyền sang KB đã gộp |
| `03_merge_and_resolve`, `04_update` | Gộp KB, tên đồng nghĩa; bản hiện hành, thay thế, nối phiên bản, xóa |
| `05_retrieval` | Truy xuất cho RAG, tra dữ kiện, đếm tài liệu được đọc |
| `06_quality`, `07_explore` | Chỉ số đánh giá KB; truy vấn minh họa |
| `08_rules` | 11 luật suy diễn: 5 luật mâu thuẫn, luật độ tin cậy dữ kiện, hợp nhất mờ, trùng lặp, chuỗi phiên bản, 2 luật văn bản sửa đổi; 9 luật tác tử |
| `09_inference` | Suy diễn: độ tin cậy nguồn, trùng lặp, phiên bản, hợp nhất thực thể, mâu thuẫn, chọn luật tác tử |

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
| `SELECT_AGENT_RULE` | `AgentRule`, quan sát của tác tử | Luật được kích hoạt |

*Bảng C.3. Các truy vấn suy diễn.*

### C.3. Đồ thị minh họa trong Neo4j Browser

Các hình dưới được chụp từ Neo4j Browser trên KB thật: toàn cảnh ba KB, bản thể lớp chức danh, KB2 dựng từ trang web công khai, các cạnh trùng lặp và phiên bản trên KB hợp nhất, và các thực thể đã hợp nhất cùng nguồn của chúng.

![Toàn cảnh KB1, KB2 và KB hợp nhất](assets/neo4j/neo4j_g1_kb_toan_canh.png)

*Hình C.1. Toàn cảnh KB1, KB2 và KB hợp nhất.*

![Bản thể lớp chức danh](assets/neo4j/neo4j_g10_ban_the.png)

*Hình C.2. Bản thể lớp chức danh.*

![KB2 từ trang web công khai](assets/neo4j/neo4j_g8_kb2_web.png)

*Hình C.3. KB2 từ trang web công khai.*

Hình C.4 cho thấy các cạnh `DUPLICATE_OF`, `SIMILAR_TO` và `NEW_VERSION_OF` trên KB hợp nhất (53 nút, 71 cạnh).

![Trùng lặp và phiên bản trên toàn KB](assets/neo4j/neo4j_g5_phien_ban.png)

*Hình C.4. Trùng lặp và phiên bản trên toàn KB.*

Hình C.5 cho thấy các thực thể đã hợp nhất bằng `SAME_AS`, `POSSIBLY_SAME_AS` cùng đoạn và tài liệu nguồn (93 nút, 133 cạnh).

![Hợp nhất thực thể nối các nguồn](assets/neo4j/neo4j_g7_hop_nhat_thuc_the.png)

*Hình C.5. Thực thể đã hợp nhất và nguồn.*

### C.4. Mã luồng RAG nối KB

Truy vấn `GRAPH_CANDIDATES` áp dụng các kết quả xử lý tích hợp ngay trong điều kiện lọc:

```cy
// ai-service/app/knowledge_graph/cypher/05_retrieval.cypher: GRAPH_CANDIDATES (rút gọn)
MATCH (seed:Entity) WHERE seed.name IN $names
MATCH (seed)-[:RELATES_TO*0..1]-(e:Entity)<-[m:MENTIONS]-(c:Chunk)<-[:HAS_CHUNK]-(d:Document)
MATCH (kb:KnowledgeBase)-[:HAS_DOCUMENT]->(d)
WHERE kb.kb_id IN $kb_ids
  AND coalesce(m.confidence, 1.0) >= $min_confidence   // không chắc chắn
  AND coalesce(d.is_current, true) AND d.duplicate_of IS NULL   // phiên bản, trùng lặp
  AND ($roles IS NULL OR any(role IN coalesce(d.allowed_roles, []) WHERE role IN $roles OR role = '*'))
  AND ($domains IS NULL OR coalesce(d.domain, 'chung') IN $domains)   // lọc lĩnh vực (tùy chọn)
  AND ($authorities IS NULL OR coalesce(d.authority, 'noi_bo_bat_buoc') IN $authorities)
```

Phía Python, luồng này (Hình 4.8) nằm trong hai hàm: `RAGService.retrieve_hits` gọi Qdrant và KB rồi trộn, `graph_search` gom tên thực thể và gọi `GRAPH_CANDIDATES`. Năm đoạn đầu của Qdrant (`GRAPH_EXPAND_SEEDS`) làm hạt giống để đồ thị đi thêm một đến hai bước nhảy; cả hai phía nhận cùng bộ lọc quyền.

```py
# ai-service/app/rag_service.py: RAGService.retrieve_hits (rút gọn)
query_vector = self.retriever.embedding.embed_query(cleaned_query)   # E5-Small
vector_hits = self.retriever.search(query=cleaned_query, top_k=candidate_k,
                                    query_vector=query_vector, allowed_roles=allowed_roles)
graph_hits = graph_search(cleaned_query, query_vector=query_vector,   # Neo4j (KB)
                          seed_chunk_ids=[h["chunk_id"] for h in vector_hits[:settings.GRAPH_EXPAND_SEEDS]],
                          allowed_roles=allowed_roles)
hits = self._fuse_hits(vector_hits, graph_hits)   # RRF
hits = reranker.rerank(cleaned_query, pool) + rest   # cross-encoder

# ai-service/app/knowledge_graph/service.py: graph_search (rút gọn)
names = {e["name"] for e in extract_entities(question)}   # bản thể, tên trong KB
names.update(store.similar_entities(query_vector, settings.GRAPH_ENTITY_MIN_SCORE))
names.update(store.aliases_of(sorted(names)))   # tên đồng nghĩa SAME_AS
rows = store.graph_candidates(names=sorted(names), kb_ids=(KB,),
                              min_confidence=settings.GRAPH_MIN_MENTION_CONFIDENCE, **filters)
```
