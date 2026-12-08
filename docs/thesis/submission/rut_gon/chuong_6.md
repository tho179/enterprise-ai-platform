# CHƯƠNG 6. CÀI ĐẶT, TRIỂN KHAI VÀ KẾT QUẢ CHẠY HỆ THỐNG

Chương này trình bày cách cài đặt hệ thống trên một máy mới và kết quả chạy các chức năng trên giao diện với dữ liệu thật; đánh giá định lượng của toàn hệ thống ở mục 5.7.

## 6.1. Cấu hình máy cài đặt

Mọi thành phần chạy trong container, nên máy cài đặt không cần Java, Python, Node.js, Tesseract hay hệ quản trị cơ sở dữ liệu. Bảng 6.1 nêu cấu hình cần có.

| Hạng mục | Yêu cầu |
| :--- | :--- |
| Hệ điều hành | Windows 10/11 (Docker Desktop trên WSL 2), macOS hoặc Linux 64 bit |
| Bộ xử lý | 4 nhân x86-64 trở lên; không cần GPU |
| Bộ nhớ | 16 GB, trong đó cấp cho Docker ít nhất 8 GB |
| Ổ đĩa trống | Khoảng 15 GB cho image, mô hình nhúng và dữ liệu; thêm 3 GB nếu chạy Ollama |
| Phần mềm | Docker Engine hoặc Docker Desktop có Compose v2; Git |
| Mạng | Internet ở lần build đầu để tải image, thư viện Maven, npm và mô hình nhúng |
| Trình duyệt | Chrome, Edge hoặc Firefox bản mới |

*Bảng 6.1. Cấu hình máy cài đặt.*

Giới hạn bộ nhớ đặt trong `docker-compose.yml` cộng lại khoảng 8 GB: ai-service 3 GB vì giữ mô hình nhúng và cross-encoder, Neo4j 1,5 GB, Qdrant và document-service mỗi dịch vụ 512 MB, các container còn lại từ 64 đến 384 MB.

## 6.2. Cài đặt hệ thống

### 6.2.1. Tải dự án và cấu hình môi trường

Mã nguồn được lấy từ kho Git, sau đó tạo tệp `.env` từ tệp mẫu (Hình 6.1).

```shell
PS C:\> git clone https://github.com/tho179/enterprise-ai-platform.git
Cloning into 'enterprise-ai-platform'...
Updating files: 100% (812/812), done.
PS C:\> cd enterprise-ai-platform
PS C:\enterprise-ai-platform> cp .env.example .env
```

*Hình 6.1. Tải mã nguồn và tạo tệp .env trong PowerShell.*

Tệp `.env` phải có mười bí mật: mật khẩu của PostgreSQL, Neo4j và RabbitMQ, khóa API của Qdrant, khóa ký JWT, mã xác thực nội bộ giữa các dịch vụ và mật khẩu cơ sở dữ liệu riêng của bốn dịch vụ Java; tên các biến có sẵn trong `.env.example`. Thiếu biến nào thì Compose dừng ngay và báo tên biến đó. Mỗi giá trị là một chuỗi ngẫu nhiên, tạo bằng `openssl rand -hex 48`; tệp `.env` không được đưa vào Git.

### 6.2.2. Khởi động bằng Docker Compose

Lệnh `docker compose up -d --build` build image và khởi động mười hai container theo biểu đồ triển khai (Hình A.1, Phụ lục A.2); lần đầu mất khoảng 10–20 phút vì phải tải image, thư viện và mô hình nhúng `intfloat/multilingual-e5-small`. Các dịch vụ khởi động theo thứ tự phụ thuộc: kho dữ liệu trước, ai-service và bốn dịch vụ Java sau, api-gateway và frontend cuối cùng. Khi `docker compose ps` cho thấy mọi container ở trạng thái `healthy`, giao diện mở tại `http://localhost:3000`. Chỉ frontend (3000) và api-gateway (8080) mở ra ngoài; các cổng quản trị của kho dữ liệu chỉ nghe trên `127.0.0.1`.

### 6.2.3. Cơ sở dữ liệu và tài khoản khởi tạo

Lần chạy đầu, PostgreSQL thực thi các tệp trong `deploy/postgres/init` để tạo bốn cơ sở dữ liệu và bốn tài khoản đăng nhập riêng. Mỗi dịch vụ Java tự tạo bảng của mình bằng Flyway khi khởi động. Trên cơ sở dữ liệu trống, identity-service tạo sáu tài khoản khởi tạo cùng mật khẩu `Demo@123`: `admin@congty.vn` (quản trị viên), `manager@congty.vn` (quản lý), `nva@`, `lhb@`, `vtc@congty.vn` (nhân viên) và `it@congty.vn` (hỗ trợ IT); cần đổi mật khẩu trước khi dùng thật.

### 6.2.4. Nạp cơ sở tri thức và tài liệu

Đồ thị KB1, KB2 (Chương 4) được nạp lại từ tệp xuất của Neo4j bằng `cypher-shell`, sau đó chạy tệp lược đồ `01_schema.cypher` để tạo ràng buộc và chỉ mục. Việc nạp mất khoảng 45 giây, tạo 2.205 nút và 8.632 cạnh của KB1, KB2; phần còn lại của KB hợp nhất (Bảng 6.2) sinh ra khi nạp tài liệu tải lên. Tài liệu nội bộ được tải lên qua giao diện bằng tài khoản quản lý hoặc quản trị viên; sau khi quản trị viên duyệt, document-service gửi tài liệu sang ai-service để trích xuất, nhúng và ghi vào Qdrant, Neo4j. Khi đổi bộ chia đoạn hoặc mô hình nhúng, lệnh `python ai-service/scripts/14_reindex_uploads.py` nạp lại toàn bộ tài liệu đã duyệt.

### 6.2.5. Bật mô hình ngôn ngữ

Không cấu hình LLM thì hệ thống vẫn chạy: câu trả lời là các đoạn trích nguyên văn có trích dẫn (`extractive-fallback`). Có hai cách bật LLM. Cách thứ nhất chạy cục bộ bằng Ollama (profile `local-llm`, mô hình `qwen2.5:3b`), dùng cho tài liệu mật vì dữ liệu không rời máy chủ; `LLM_BASE_URL` trỏ tới `http://ollama:11434/v1`. Cách thứ hai dùng dịch vụ đám mây: đặt khóa API của một hay nhiều nhà cung cấp (Gemini, Groq, OpenRouter, DeepSeek, Anthropic) và thứ tự thử các mô hình trong `LLM_CHAIN` (mục 5.4.5). Sau khi sửa `.env`, chạy `docker compose up -d ai-service` để áp dụng.

### 6.2.6. Kiểm tra sau cài đặt

Sau khi cài, `docker compose ps` phải báo mọi container `healthy`; đăng nhập bằng tài khoản quản trị thì vào trang Tổng quan và thanh điều hướng báo dịch vụ AI sẵn sàng; Qdrant có collection `enterprise_documents`, Neo4j có các nút `KnowledgeBase`; câu hỏi “Hội đồng Quản trị gồm bao nhiêu thành viên?” nhận câu trả lời có trích dẫn. `docker compose down` dừng hệ thống nhưng giữ volume dữ liệu.

## 6.3. Môi trường triển khai và dữ liệu

Các kết quả dưới đây lấy trên một máy cá nhân (Windows 10, Docker Desktop, chỉ CPU) cài theo mục 6.2; Ollama không được bật khi đo. Các phép đo chất lượng và độ trễ được thực hiện ngày 28/11/2026 trên dữ liệu thật của đồ án; Bảng 6.2 tóm tắt dữ liệu dùng khi đo.

| Thành phần | Quy mô |
| :--- | :--- |
| Tài liệu tải lên qua giao diện (đã duyệt) | 15: quy chế, chính sách, thỏa ước lao động, hướng dẫn IT (DOCX, Markdown), sổ tay tham khảo, tài liệu marketing và luật bảo vệ người tiêu dùng |
| Nguồn tài liệu của KB | 35 PDF (Điều lệ, phụ lục sửa đổi, quy chế, quy trình, nội quy, thỏa ước lao động) và 10 trang web của một công ty đại chúng, lấy từ tài liệu công bố công khai, dùng cho mục đích học tập và đóng vai tài liệu nội bộ |
| KB hợp nhất trong Neo4j | 60 tài liệu (52 đang dùng), 1.995 đoạn, 2.723 nút, 10.188 cạnh (Bảng 4.7) |
| Qdrant | Vector 384 chiều của các đoạn tài liệu tải lên |
| Tài khoản | Tài khoản khởi tạo cho bốn vai trò: một quản trị viên; năm quản lý, mỗi phòng một người (Hành chính – Nhân sự, Tài chính – Kế toán, Kinh doanh, Marketing, Công nghệ thông tin); mỗi nhân viên và nhân viên hỗ trợ IT báo cáo cho quản lý phòng mình |
| LLM | Chuỗi mô hình ở mục 5.4.5; trong ảnh chụp ngày 28/11, mô hình trả lời là `qwen/qwen3.8-27b` qua Groq |

*Bảng 6.2. Môi trường và dữ liệu khi chụp và đo.*

Giao diện có thanh điều hướng chia ba nhóm Làm việc, Quản trị và Tiện ích; mục quản trị chỉ hiện theo vai trò; chân thanh điều hướng hiện trạng thái dịch vụ AI.

## 6.4. Kết quả chạy các chức năng

### 6.4.1. Đăng nhập và tải lên tài liệu

Màn hình đăng nhập (Hình D.3, Phụ lục D.3) chỉ có một khung đăng nhập trên nền ảnh văn phòng làm mờ. Tài khoản do quản trị viên cấp; liên kết “Quên mật khẩu?” gửi yêu cầu tới quản trị viên, yêu cầu này hiện ở trang Quản lý người dùng của quản trị viên. Sau khi đăng nhập, mọi vai trò vào trang Tổng quan.

Quản lý tải tài liệu mới lên ở dạng PDF, DOCX, XLSX, Markdown, HTML hoặc TXT và là người phụ trách tài liệu đó (Hình 6.2). Sau khi quản trị viên duyệt, tài liệu được nhúng và đồng bộ sang Qdrant, Neo4j.

![Tải lên tài liệu {h=7.6}](assets/ui/03_tai_len.png)

*Hình 6.2. Tải lên tài liệu mới.*

### 6.4.2. Hỏi đáp có trích dẫn

Ở Hình 6.3, quản trị viên hỏi “Hội đồng Quản trị gồm bao nhiêu thành viên?”. Câu trả lời đánh số các nguồn, danh sách trích dẫn nằm bên phải; ở đây chỉ có một nguồn là Điều 6 của Quy chế hoạt động Hội đồng Quản trị, trang 5. Vết xử lý của Agent chỉ hiện với quản trị viên.

![Hỏi đáp có trích dẫn {h=7.6}](assets/ui/07_hoi_dap_trich_dan.png)

*Hình 6.3. Hỏi đáp có trích dẫn.*

Bấm một trích dẫn sẽ mở đúng trang của tệp PDF gốc, các dòng của đoạn dẫn chứng được tô vàng theo tọa độ trên trang (Hình 6.4).

![Xem nguồn trên PDF {h=7.6}](assets/ui/08_xem_nguon_pdf.png)

*Hình 6.4. Xem nguồn trên PDF gốc.*

### 6.4.3. Agent trả lời từ cơ sở tri thức

Với câu “Vốn điều lệ hiện nay của công ty là bao nhiêu?” (Hình 6.5), luật R3 nhận ra đây là câu hỏi về thuộc tính một giá trị. Agent đọc giá trị đã được giải quyết mâu thuẫn trong KB (không qua LLM) và liệt kê các giá trị cũ đã bị thay thế.

![Agent trả lời vốn điều lệ {h=7.6}](assets/ui/09_tac_tu_von_dieu_le.png)

*Hình 6.5. Agent trả lời vốn điều lệ từ KB.*

Câu “Ngày 10/6/2015 công ty đổi tên thành gì?” chỉ có đáp án trên trang web “Giới thiệu chung” của KB2. Agent thử truy xuất vector, không qua cổng bằng chứng, rồi chuyển sang hybrid retrieval (R7 → R8 → R2) và tìm được đáp án. Trích dẫn từ KB2 ghi nguồn “KB2 · Web” và mở trang gốc bằng liên kết.

### 6.4.4. Từ chối khi không đủ căn cứ

Câu hỏi ngoài phạm vi ở Hình 6.6 bị từ chối và không kèm trích dẫn; vết xử lý đi qua R7 → R8 → R9.

![Từ chối câu hỏi ngoài phạm vi {h=7.6}](assets/ui/10_tu_choi.png)

*Hình 6.6. Từ chối câu hỏi ngoài phạm vi.*

### 6.4.5. Nghiệp vụ văn phòng

Khi tạo đơn nghỉ (Hình 6.7), nhân viên thấy số dư phép và chọn khoảng ngày trên lịch; ngày đã qua bị khóa, số ngày làm việc được tính không kể thứ Bảy, Chủ nhật.

![Tạo đơn nghỉ phép {h=7.6}](assets/ui/30_nghi_phep.png)

*Hình 6.7. Tạo đơn nghỉ phép.*

Trang Phê duyệt nghỉ phép của quản lý (tab Lịch sử, Hình D.4, Phụ lục D.3) chỉ có đơn của nhân viên mà người đó quản lý trực tiếp, kèm người xử lý và ghi chú. Menu của quản lý có mục Tải tài liệu lên nhưng không có Duyệt tài liệu.

Ở Hình 6.8, nhân viên báo cả phòng không in được. AI đề xuất nhóm Phần cứng, mức Khẩn cấp với độ tin cậy 65%; người gửi áp dụng hoặc sửa đề xuất trước khi gửi.

![Yêu cầu IT có AI phân loại {h=7.6}](assets/ui/32_yeu_cau_it.png)

*Hình 6.8. Tạo yêu cầu IT có AI đề xuất phân loại.*

Trong hàng đợi IT (Hình D.5, Phụ lục D.3), yêu cầu `IT-2026-0006` đang chờ tiếp nhận. Kho tri thức chưa có hướng dẫn về VPN, nên AI trả danh sách kiểm tra theo nhóm sự cố và ghi rõ điều đó.

## 6.5. KẾT LUẬN

Hệ thống cài được trên một máy mới bằng Docker Compose với một tệp `.env` và vài lệnh, và chạy đầu–cuối trên dữ liệu thật: tài liệu sáu định dạng do quản lý hoặc quản trị viên tải lên phải được quản trị viên duyệt rồi mới vào trợ lý; câu trả lời có trích dẫn mở tới đúng vùng trên tệp gốc; dữ kiện có nhiều phiên bản được trả lời từ giá trị đã giải quyết mâu thuẫn; câu ngoài phạm vi bị từ chối có kiểm soát; đơn nghỉ đi đúng tới quản lý trực tiếp, yêu cầu IT được AI đề xuất phân loại và gợi ý cách xử lý. Kết quả định lượng của các chức năng này nằm ở mục 5.7.

<!-- PAGEBREAK -->

# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## Kết quả đạt được

Đồ án xây dựng EAKWP, hệ thống hỏi đáp tiếng Việt chỉ trả lời khi có căn cứ trong tài liệu nội bộ đã được duyệt, chỉ ra trang và đoạn của căn cứ, tôn trọng quyền đọc và độ mật của từng tài liệu, và phục vụ hai nghiệp vụ văn phòng gắn với các quy định đó. Hệ thống gồm api-gateway, bốn dịch vụ Java, một dịch vụ AI và bốn kho dữ liệu chạy bằng Docker Compose; pipeline sáu tầng đọc cả PDF quét, giữ cấu trúc Chương – Điều – Khoản và lập chỉ mục trong Qdrant và Neo4j; Agent dựa trên luật chọn chiến lược truy xuất, cổng bằng chứng chỉ giữ đoạn đúng dạng thông tin được hỏi, LLM được chọn theo độ mật, và trích dẫn mở được PDF gốc với đoạn được tô sáng.

Thực nghiệm cho thấy các lựa chọn này có cơ sở. Trên bộ 100 câu, cấu hình triển khai đạt 93 câu, trong đó 14/18 câu hỏi tự nhiên có đáp án, và chỉ từ chối nhầm 1/85 câu có đáp án; khi có LLM, p95 thời gian trả lời là 5,8 s, trong giới hạn 10 s của yêu cầu. Phép đo công bằng tách được nguồn gốc của kết quả: đưa KB1 và KB2 vào hệ thống giúp trả lời các câu chỉ có trong hai nguồn này, còn cấu trúc đồ thị không làm tăng tỷ lệ đạt mà cải thiện thứ hạng (Recall@5 0,95 so với 0,87) và giảm khoảng một nửa độ trễ truy xuất. Bảng KL.1 đối chiếu kết quả với các mục tiêu cụ thể nêu ở Mở đầu.

| Mục tiêu | Kết quả | Bằng chứng |
| :--- | :--- | :--- |
| Phân tích, thiết kế hệ thống microservice | Bốn dịch vụ Java theo ngữ cảnh nghiệp vụ và một dịch vụ AI, mỗi dịch vụ một cơ sở dữ liệu, sự kiện qua RabbitMQ với outbox; 6 module, 47 chức năng gồm cả nghiệp vụ văn phòng; use case, kịch bản, tuần tự, hoạt động, trạng thái, lớp phân tích, lớp thiết kế vẽ bằng Visual Paradigm | Chương 2, Phụ lục A, B |
| Chọn mô hình học sâu bằng thực nghiệm | 4 mô hình nhúng trên 321 đoạn, 18 câu; E5-Small kết hợp cross-encoder; giữ dấu khi nhúng | Chương 3 |
| Cơ sở tri thức đồ thị và GraphRAG | KB 3 tầng viết bằng Cypher (10 tệp), 11 luật suy diễn, 60 tài liệu từ PDF, web, tài liệu tải lên; 8 vấn đề tích hợp xử lý bằng luật trong KB; precision trích xuất 0,976; hybrid retrieval vector và đồ thị | Chương 4 |
| Agent hỏi đáp và vận hành | 9 luật Agent trong KB; so sánh với học tăng cường; duyệt trước khi nạp (chỉ quản trị viên duyệt, tự duyệt có ghi vết), nhãn, chính sách LLM theo độ mật, một phạm vi hỏi đáp ưu tiên quy định nội bộ, lịch sử, bộ đệm, giám sát, vòng phản hồi | Chương 5 |
| Kiểm chứng | 93/100 câu (câu tự nhiên 14/18), p95 5,8 s; 640 ca kiểm thử tự động | Mục 5.7 |

*Bảng KL.1. Đối chiếu mục tiêu và kết quả.*

## Hạn chế

- Đánh giá: phép so sánh mô hình nhúng ở Chương 3 chỉ có 18 câu; bộ 100 câu do nhóm gán nhãn, chưa có người gán thứ hai; 74/100 câu sinh theo mẫu từ tài liệu nên dễ hơn câu tự nhiên; độ trung thực của câu văn do LLM viết chưa được đo trực tiếp.
- Chất lượng trả lời: từ chối đúng câu ngoài phạm vi mới đạt 80%; mô hình nhúng dùng nguyên trọng số có sẵn, chưa nối được một số cặp đồng nghĩa chuyên ngành (như “mật khẩu” và “bí mật chứng thực”); bộ sửa dấu sau OCR theo danh sách cụm chỉ sửa được lỗi đã gặp.
- Agent và vận hành: Agent đơn với luật viết tay; bộ đệm câu trả lời chỉ khớp nguyên văn câu hỏi.
- Phân quyền và quy mô: quyền đọc mới xét theo vai trò, chưa theo phòng ban; tài khoản chưa đồng bộ với Active Directory/LDAP; mỗi dịch vụ đang chạy một bản sao trên một máy, chưa thử tải đồng thời; riêng document-service và workplace-service muốn chạy nhiều bản còn cần khóa nhiệm vụ nạp theo từng dòng, kho tệp dùng chung và phát thông báo tới mọi bản sao.
- Tri thức: chất lượng KB vẫn phụ thuộc OCR; luật văn bản sửa đổi chỉ nhận ra văn bản gốc đã có trong KB.

## Hướng phát triển

1. Đo độ trung thực và mức liên quan của câu trả lời bằng khung Ragas với giám khảo là LLM chạy cục bộ, đối chiếu một mẫu với người chấm.
2. Dùng các cặp câu hỏi – đoạn đúng từ vòng phản hồi có người duyệt (mục 5.4.4) làm bộ kiểm thử độc lập và dữ liệu tinh chỉnh mô hình nhúng (InfoNCE, đoạn bị chấm nhầm làm mẫu âm khó); mở rộng truy vấn bằng tên gọi khác trong bản thể để nối các cặp đồng nghĩa.
3. Phân quyền theo phòng ban, lọc ngay trong truy vấn Qdrant và Neo4j; đồng bộ tài khoản từ Active Directory/LDAP hoặc đăng nhập một lần (SSO).
4. Chạy nhiều bản sao sau bộ cân bằng tải; tách Agent thành các Agent truy xuất, kiểm định và cập nhật KB giao tiếp qua RabbitMQ, và để chính sách học điều chỉnh độ ưu tiên của các luật R5–R8 khi có đủ phản hồi thật.

<!-- PAGEBREAK -->
