# CHƯƠNG 6. CÀI ĐẶT, TRIỂN KHAI VÀ KẾT QUẢ CHẠY HỆ THỐNG

Chương này trình bày hệ thống dưới góc nhìn của người vận hành: gồm những container nào và vì sao cần, cài đặt và khởi động theo thứ tự nào, theo dõi một yêu cầu ra sao, container nào hỏng thì phần nào ngừng, sao lưu và khôi phục thế nào; sau cùng là kết quả chạy các chức năng trên giao diện.

## 6.1. Kiến trúc triển khai

a) Ba nguyên tắc triển khai

- Mở ít cổng nhất: chỉ giao diện (3000) và gateway (8080) nghe trên mọi địa chỉ; cổng quản trị của các kho chỉ nghe trên `127.0.0.1`; năm dịch vụ Java không mở cổng nào.
- Mỗi container có trần bộ nhớ: khi vượt trần, chỉ container đó bị khởi động lại, không kéo cả máy theo. Tổng trần khoảng 8,3 GB.
- Cố định phiên bản của các kho: `postgres:15`, `qdrant:v1.19.2`, `neo4j:5.26.32`. Kho dữ liệu ghi bằng phiên bản nào thì mở bằng phiên bản đó, tránh lỗi định dạng khi image tự cập nhật.

![Biểu đồ triển khai](assets/vp/TK_trien_khai.png)

*Hình 6.1. Biểu đồ triển khai.*

b) Mười ba container và vai trò

| Container | Làm gì | Vì sao tách riêng | Giới hạn RAM | Dùng lúc rảnh |
| :--- | :--- | :--- | ---: | ---: |
| frontend | nginx phát giao diện React, chuyển `/api` tới gateway | Giao diện là tệp tĩnh, không cần Node.js khi chạy | 64 MB | 15 MB |
| api-gateway | Cửa vào duy nhất: định tuyến, kiểm tra tài khoản, ngắt mạch | Dịch vụ phía sau không phải mở cổng ra ngoài | 320 MB | 178 MB |
| identity-service | Tài khoản, phòng ban, cấp JWT | Chỉ một nơi giữ mật khẩu băm | 384 MB | 320 MB |
| document-service | Tài liệu, phiên bản, duyệt, hàng đợi nạp | Giữ tệp gốc; nạp tài liệu lâu không ảnh hưởng dịch vụ khác | 512 MB | 363 MB |
| assistant-service | Hội thoại, hạn mức, bộ đệm, nhật ký AI | Phần có trạng thái của hỏi đáp, để ai-service không phải giữ phiên | 384 MB | 320 MB |
| workplace-service | Nghỉ phép, yêu cầu IT, thông báo | Nghiệp vụ chạy được cả khi phần AI dừng | 384 MB | 335 MB |
| work-service | Công việc, giờ làm, đánh giá | Dữ liệu đánh giá con người ở cơ sở dữ liệu riêng | 384 MB | 335 MB |
| ai-service | OCR, nhúng, truy xuất, chấm lại, Agent, gọi LLM | Thư viện học sâu chỉ có trên Python; tốn RAM nhất | 3 GB | 1,3 GB |
| postgres | Năm cơ sở dữ liệu của năm dịch vụ Java | Giao dịch, ràng buộc khóa | 384 MB | 153 MB |
| redis | Bộ đếm hạn mức, bộ đệm câu trả lời | Dữ liệu ngắn hạn, đọc ghi nhanh, mất được | 128 MB | 7 MB |
| rabbitmq | Chuyển sự kiện giữa các dịch vụ | Người gửi không phải chờ người nhận | 384 MB | 138 MB |
| qdrant | Vector và nhãn của tài liệu tải lên | Tìm lân cận gần nhất có lọc quyền | 512 MB | 280 MB |
| neo4j | Đồ thị tri thức, luật, chỉ mục toàn văn | Truy vấn theo quan hệ bằng Cypher | 1,5 GB | 985 MB |

*Bảng 6.1. Vai trò và bộ nhớ của mười ba container.*

c) Dữ liệu nằm trong volume, không nằm trong container, nên xóa và dựng lại container không mất dữ liệu.

| Volume | Chứa gì | Kích thước | Mất thì sao |
| :--- | :--- | ---: | :--- |
| `backend_uploads` | Tệp gốc người dùng tải lên | 120 MB | Không dựng lại được, phải sao lưu |
| `postgres_data` | Tài khoản, tài liệu, đoạn, nghiệp vụ | 119 MB | Không dựng lại được, phải sao lưu |
| `neo4j_data` | Đồ thị, luật | 869 MB | Dựng lại được từ tệp xuất và PostgreSQL |
| `qdrant_data` | Vector | 930 MB | Dựng lại được bằng cách nhúng lại |
| `huggingface_cache` | Trọng số hai mô hình học sâu | 981 MB | Tải lại từ Hugging Face |
| `redis_data`, `rabbitmq_data`, `workplace_uploads` | Bộ đệm, sự kiện chưa nhận, tệp đính kèm | 1,2 MB | Mất bộ đệm, sự kiện chờ và tệp đính kèm |

*Bảng 6.2. Các volume dữ liệu.*

## 6.2. Chuẩn bị và cấu hình

a) Máy cài đặt: mọi thành phần chạy trong container nên không cần cài Java, Python, Node.js, Tesseract hay hệ quản trị cơ sở dữ liệu.

| Hạng mục | Yêu cầu |
| :--- | :--- |
| Hệ điều hành | Windows 10/11 (Docker Desktop trên WSL 2), macOS hoặc Linux 64 bit |
| Bộ xử lý | 4 nhân x86-64 trở lên; không cần GPU |
| Bộ nhớ | 16 GB, trong đó cấp cho Docker ít nhất 8 GB |
| Ổ đĩa trống | Khoảng 15 GB cho image, mô hình và dữ liệu; thêm 3 GB nếu chạy Ollama |
| Phần mềm | Docker có Compose v2; Git; trình duyệt bản mới |
| Mạng | Internet ở lần build đầu |

*Bảng 6.3. Cấu hình máy cài đặt.*

b) Tải dự án và tạo tệp `.env`

```shell
PS C:\> git clone https://github.com/tho179/enterprise-ai-platform.git
Cloning into 'enterprise-ai-platform'...
Updating files: 100% (812/812), done.
PS C:\> cd enterprise-ai-platform
PS C:\enterprise-ai-platform> cp .env.example .env
```

*Hình 6.2. Tải mã nguồn và tạo tệp .env trong PowerShell.*

c) Các nhóm cấu hình trong `.env`

| Nhóm | Biến chính | Ý nghĩa |
| :--- | :--- | :--- |
| Bí mật bắt buộc (11 biến) | Mật khẩu PostgreSQL, Neo4j, RabbitMQ; mật khẩu riêng của năm cơ sở dữ liệu; khóa Qdrant; `JWT_SECRET`; `INTERNAL_API_TOKEN` | Thiếu biến nào, Compose dừng ngay và nêu tên biến đó; tạo bằng `openssl rand -hex 48` |
| LLM | `LLM_CHAIN`, khóa API của từng nhà cung cấp, `LLM_BASE_URL` | Thứ tự các mô hình được thử; để trống thì hệ thống trả trích đoạn nguyên văn |
| Thời gian chờ LLM | `LLM_FAILOVER_S` = 8, `LLM_COOLDOWN_S` = 600 | Quá 8 giây thì chuyển mô hình kế tiếp; mô hình lỗi nghỉ 10 phút |
| Truy xuất | `EMBEDDING_MODEL`, `GRAPH_ENABLED`, `GRAPH_RRF_WEIGHT` = 0,2 | Đổi mô hình nhúng thì phải nhúng lại toàn bộ đoạn |
| Tài nguyên | `AI_SERVICE_MEM_LIMIT` = 3g, `AI_TORCH_THREADS` = 2 | Hai luồng cho mô hình nhỏ; nhiều hơn chỉ làm chậm các dịch vụ khác |
| An toàn | `AI_RATE_LIMIT_PER_MINUTE` = 30, `TICKET_EXTERNAL_AI` | Hạn mức mỗi người; cho phép hay cấm hỏi AI bên ngoài về yêu cầu IT |

*Bảng 6.4. Các nhóm cấu hình.*

d) Bật LLM: cách thứ nhất chạy cục bộ bằng Ollama (`docker compose --profile local-llm up -d`, mô hình `qwen2.5:3b`), là cách duy nhất LLM được đọc tài liệu mật; cách thứ hai đặt khóa API của một hay nhiều nhà cung cấp và thứ tự trong `LLM_CHAIN`. Sửa `.env` xong chạy `docker compose up -d ai-service`, chỉ ai-service khởi động lại.

## 6.3. Cài đặt và khởi động

a) Lệnh `docker compose up -d --build` build image rồi khởi động toàn bộ. Lần đầu mất 10–20 phút vì phải tải image, thư viện và mô hình; các lần sau chỉ mất khoảng hai phút.

b) Thứ tự khởi động: mỗi container chỉ được chạy khi những container nó cần đã báo `healthy`, không phải chỉ mới khởi động. Bảng 6.5 là thời gian đo ở một lần khởi động lại.

| Đợt | Container | Bắt đầu (giây) | Sẵn sàng (giây) | Phải chờ vì |
| :--- | :--- | ---: | ---: | :--- |
| 1 | postgres, redis, rabbitmq, qdrant, neo4j | 0 | 7–27 | Không chờ ai; Neo4j lâu nhất |
| 2 | identity-service | 8 | 29 | postgres, rabbitmq |
| 3 | ai-service | 27 | 47 | qdrant, neo4j |
| 3 | workplace-service | 29 | 55 | identity-service, để lấy danh bạ nhân viên |
| 4 | document-service, assistant-service | 48 | 85 | ai-service; assistant-service thêm redis |
| 5 | work-service | 56 | 92 | workplace-service, để lấy ngày nghỉ đã duyệt |
| 6 | api-gateway | 93 | 104 | cả năm dịch vụ Java |
| 7 | frontend | 104 | 108 | api-gateway |

*Bảng 6.5. Thứ tự và thời gian khởi động.*

c) Việc mỗi dịch vụ làm khi khởi động

- PostgreSQL, lần đầu: chạy tệp trong `deploy/postgres/init` để tạo năm cơ sở dữ liệu và năm tài khoản, mỗi tài khoản chỉ vào được cơ sở dữ liệu của mình.
- Dịch vụ Java: Flyway so phiên bản lược đồ và chạy các tệp di trú còn thiếu; identity-service tạo sáu tài khoản khởi tạo nếu bảng người dùng trống.
- ai-service: nạp mô hình nhúng và cross-encoder vào RAM, kiểm tra collection của Qdrant.
- api-gateway: khởi động sau cùng để không nhận yêu cầu khi phía sau chưa sẵn sàng.

d) Kiểm tra sau cài đặt

| Kiểm tra | Kết quả đúng |
| :--- | :--- |
| `docker compose ps` | 13 container, đều `healthy` |
| `GET /health/dependencies` của ai-service | Qdrant, Neo4j, LLM đều sẵn sàng |
| Đăng nhập `admin@congty.vn` tại `http://localhost:3000` | Vào trang Tổng quan; đổi mật khẩu khởi tạo trước khi dùng thật |
| Hỏi “Hội đồng Quản trị gồm bao nhiêu thành viên?” | Có câu trả lời và trích dẫn mở được PDF |

*Bảng 6.6. Bốn bước kiểm tra sau cài đặt.*

## 6.4. Nạp dữ liệu

a) Đồ thị KB1 và KB2: nạp tệp xuất `kb_export.cypher` bằng `cypher-shell`, rồi chạy `01_schema.cypher` để tạo chỉ mục vector. Mất khoảng 45 giây, được 2.205 nút và 8.632 cạnh, gồm cả bản thể và luật; không cần chạy Python.

b) Tài liệu tải lên: quản lý tải tệp qua giao diện, quản trị viên duyệt, document-service đưa vào hàng đợi nạp rồi gọi ai-service. Hàng đợi nằm trong PostgreSQL nên khởi động lại giữa chừng không mất việc.

c) Khi đổi mô hình nhúng hoặc bộ chia đoạn: chạy `14_reindex_uploads.py` để nạp lại mọi tài liệu đã duyệt. Không được trộn vector của hai mô hình trong cùng một collection vì khoảng cách giữa chúng không có nghĩa.

| Sau khi nạp | Số lượng |
| :--- | :--- |
| Tài liệu tải lên | 31 (8 của công ty, 23 tham khảo bên ngoài), 4.124 đoạn |
| KB1 và KB2 | 35 tệp PDF và 10 trang web |
| Đồ thị hợp nhất | 76 tài liệu (44 đang dùng), 5.420 đoạn, 7.097 nút, 27.563 cạnh |

*Bảng 6.7. Dữ liệu của hệ thống khi chụp ảnh và đo.*

## 6.5. Theo dõi một yêu cầu

Một câu hỏi đi qua năm container. Để biết nó chậm hay hỏng ở đâu, api-gateway gắn cho mỗi yêu cầu một mã `X-Request-Id` và một mã vết (trace); hai mã này có trong mọi dòng log của các dịch vụ, kể cả phần việc chạy sau qua RabbitMQ.

Hình 6.3 là vết thật của câu “Ai có quyền triệu tập họp Đại hội đồng cổ đông bất thường?”.

![Vết của một câu hỏi](assets/charts/H6_vet_yeu_cau.png)

*Hình 6.3. Một câu hỏi đi qua các dịch vụ.*

Cùng mã vết đó trong log của ai-service cho biết chuyện gì đã xảy ra ở từng thời điểm:

| Giây thứ | Dòng log | Ý nghĩa |
| ---: | :--- | :--- |
| 1,4 | `111 vector hits, 28 graph hits, 127 fused` | Hai nguồn cho 139 kết quả, trộn lại còn 127 đoạn khác nhau |
| 4,5 | `api.groq.com … 429 Too Many Requests` | Mô hình đầu chuỗi hết hạn mức theo phút |
| 4,5 | `qwen/qwen3.8-27b unavailable; resting 65 s` | Cho mô hình này nghỉ 65 giây, gọi mô hình kế tiếp |
| 5,9 | `generativelanguage.googleapis.com … 200 OK` | Gemini viết xong câu trả lời |
| 8,4 | `generativelanguage.googleapis.com … 200 OK` | Gemini kiểm định xong |

*Bảng 6.8. Log của ai-service theo cùng một mã vết.*

- Phần nghiệp vụ gần như không tốn thời gian: kiểm tra tài khoản 4 ms, Redis 2 ms; 99% thời gian nằm ở ai-service.
- Người dùng không biết mô hình đầu chuỗi đã hết hạn mức; việc chuyển mô hình chỉ tốn vài phần mười giây.
- Nhờ vết này, câu hỏi “vì sao chậm” có câu trả lời cụ thể: ở đây là bước chọn bằng chứng (2,2 giây) và hai lần gọi LLM (4,1 giây).

## 6.6. Vận hành

a) Container nào dừng thì phần nào ngừng. Thử trên một bản sao của hệ thống: lần lượt dừng từng container, gọi mỗi chức năng một lần, rồi khởi động lại container đó.

| Dừng container | Đăng nhập | Tài liệu | Hỏi đáp | Nghỉ phép, IT | Công việc | Sẵn sàng lại sau |
| :--- | :---: | :---: | :---: | :---: | :---: | ---: |
| redis | Chạy | Chạy | Chạy | Chạy | Chạy | 6 giây |
| rabbitmq | Chạy | Chạy | Chạy | Chạy | Chạy | 7 giây |
| qdrant | Chạy | Chạy | Lỗi 502 | Chạy | Chạy | 6 giây |
| neo4j | Chạy | Chạy | Lỗi 502 | Chạy | Chạy | 21 giây |
| ai-service | Chạy | Chạy | Lỗi 502 | Chạy | Chạy | 19 giây |
| assistant-service | Chạy | Chạy | Lỗi 503 | Chạy | Chạy | 22 giây |
| document-service | Chạy | Lỗi 503 | Chạy | Chạy | Chạy | 22 giây |
| workplace-service | Chạy | Chạy | Chạy | Lỗi 503 | Chạy | 22 giây |
| work-service | Chạy | Chạy | Chạy | Chạy | Lỗi 503 | 21 giây |
| identity-service | Lỗi 503 | Lỗi 503 | Lỗi 503 | Lỗi 503 | Lỗi 503 | 16 giây |
| postgres | Lỗi 500 | Lỗi 503 | Lỗi 503 | Lỗi 503 | Lỗi 503 | 6 giây |

*Bảng 6.9. Ảnh hưởng khi từng container dừng.*

- Container dừng chỉ làm ngừng phần cần nó. Lỗi được báo trong 2–5 giây nhờ giới hạn chờ và bộ ngắt mạch ở gateway, trừ hai trường hợp: đăng nhập khi PostgreSQL dừng (30 giây) và hỏi đáp khi Neo4j dừng. Không có Redis thì chỉ mất bộ đệm; không có RabbitMQ thì sự kiện nằm chờ trong bảng outbox.
- Hai điểm hỏng chung là PostgreSQL và identity-service, vì yêu cầu nào cũng phải kiểm tra tài khoản.
- Phép thử phát hiện một lỗi: Neo4j dừng thì câu hỏi chờ đủ 180 giây rồi mới báo lỗi, dù Agent đã có đường lùi sang tìm bằng vector. Trình kết nối Neo4j thử lại mỗi lệnh trong 30 giây và một câu hỏi gọi nhiều lệnh. Giảm thời gian thử lại xuống 1 giây trên bản sao, ba câu hỏi mới đều được trả lời có trích dẫn sau 9–41 giây. Bản sửa đã được đưa vào hệ thống đang chạy; thử lại trên đó, hai câu hỏi mới được trả lời sau 5 và 29 giây.

b) Sao lưu, khôi phục, cập nhật

Lệnh `data-volumes.ps1 backup` dừng hệ thống rồi chép mọi volume, được khoảng 70 MB nén; `data-volumes.ps1 restore` chép ngược lại trên máy mới. Cập nhật là sao lưu, `git pull` rồi build lại; Flyway tự nâng lược đồ cơ sở dữ liệu. Các việc vận hành khác ở Phụ lục D.1.

c) Sự cố đã gặp khi xây dựng và cách xử lý

| Hiện tượng | Nguyên nhân | Cách xử lý |
| :--- | :--- | :--- |
| ai-service tăng dần tới hơn 5 GB RAM rồi bị dừng | Mỗi luồng PyTorch giữ một vùng nhớ riêng của glibc | Đặt `MALLOC_ARENA_MAX=2`, hai luồng tính toán; đỉnh còn khoảng 1,8 GB |
| Qdrant hoặc Neo4j không mở được dữ liệu cũ | Image `latest` đã đổi phiên bản | Ghim đúng phiên bản đã ghi dữ liệu |
| Build lỗi chứng chỉ khi tải thư viện | Phần mềm diệt virus chặn và ký lại HTTPS | Thêm chứng chỉ gốc của máy vào thư mục `certs` |
| Câu hỏi chờ rất lâu hoặc lỗi 429 từ LLM | Gói miễn phí hết hạn mức | Chuỗi nhiều mô hình, quá 8 giây thì chuyển; hết chuỗi thì trả trích đoạn |
| Cổng 5432, 6379 đã bị dùng | Máy đã cài sẵn PostgreSQL, Redis | Đổi cổng trong `.env`, không sửa tệp Compose |
| Neo4j dừng làm hỏi đáp dừng theo | Trình kết nối thử lại mỗi lệnh tới 30 giây | Đặt `max_transaction_retry_time=1`; câu hỏi được trả lời bằng vector sau 5–41 giây |
| Câu trả lời cũ sau khi thay tài liệu | Bộ đệm còn giữ câu trả lời trước | Khóa bộ đệm gồm phiên bản chỉ mục, tăng sau mỗi lần nạp |

*Bảng 6.10. Sự cố đã gặp và cách xử lý.*

## 6.7. Kết quả chạy các chức năng

Ảnh được chụp trên hệ thống đang chạy với dữ liệu ở Bảng 6.7, LLM là mô hình `qwen/qwen3.8-27b` gọi qua Groq. Các màn hình khác ở Phụ lục D.3.

a) Hỏi đáp có trích dẫn

Câu “Hội đồng Quản trị gồm bao nhiêu thành viên?” được trả lời từ ba văn bản nội bộ cùng nêu 03–11 thành viên; quy định của Luật Doanh nghiệp ghi riêng ở dòng “Tham khảo thêm”. Vết xử lý của Agent chỉ hiện với quản trị viên.

![Hỏi đáp có trích dẫn {h=7.4}](assets/ui/07_hoi_dap_trich_dan.png)

*Hình 6.4. Hỏi đáp có trích dẫn.*

Bấm một trích dẫn sẽ mở đúng trang của tệp PDF gốc, các dòng dẫn chứng được tô vàng.

![Xem nguồn trên PDF {h=7.4}](assets/ui/08_xem_nguon_pdf.png)

*Hình 6.5. Xem nguồn trên PDF gốc.*

b) Agent trả lời từ cơ sở tri thức

Với “Vốn điều lệ hiện nay của công ty là bao nhiêu?”, luật R3 nhận ra thuộc tính một giá trị. Agent đọc giá trị đã phân định trong đồ thị, không qua LLM, và liệt kê các giá trị cũ đã bị thay.

![Agent trả lời vốn điều lệ {h=7.4}](assets/ui/09_tac_tu_von_dieu_le.png)

*Hình 6.6. Agent trả lời vốn điều lệ từ KB.*

c) Từ chối khi không đủ căn cứ

Câu ngoài phạm vi bị từ chối và không kèm trích dẫn; vết xử lý đi qua R5 → R6 → R8, cả hai lượt tìm đều không qua cổng bằng chứng.

![Từ chối câu hỏi ngoài phạm vi {h=7.4}](assets/ui/10_tu_choi.png)

*Hình 6.7. Từ chối câu hỏi ngoài phạm vi.*

d) Yêu cầu hỗ trợ IT

Nhân viên báo cả phòng không in được; AI đề xuất nhóm Phần cứng, mức Khẩn cấp với độ tin cậy 65%. Người gửi áp dụng hoặc sửa đề xuất trước khi gửi.

![Yêu cầu IT có AI phân loại {h=8.8}](assets/ui/32_yeu_cau_it.png)

*Hình 6.8. Tạo yêu cầu IT có AI đề xuất phân loại.*

## 6.8. KẾT LUẬN

Hệ thống cài được trên một máy mới bằng một tệp `.env` và một lệnh, khởi động theo đúng thứ tự phụ thuộc và tự kiểm tra sức khỏe. Mỗi container có lý do tồn tại, trần bộ nhớ và ảnh hưởng đã được thử khi dừng; mỗi yêu cầu lần theo được qua mọi dịch vụ; dữ liệu có cách sao lưu và khôi phục. Các chức năng chính chạy đầu–cuối trên dữ liệu thật.

<!-- PAGEBREAK -->


# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## Kết quả đạt được

Đồ án đã xây dựng EAKWP, hệ thống hỏi đáp tiếng Việt chỉ trả lời khi có căn cứ trong tài liệu nội bộ đã duyệt, chỉ ra đúng trang, tôn trọng quyền đọc và độ mật, và xử lý các nghiệp vụ văn phòng gắn với các quy định đó. Toàn bộ chạy trên một máy chủ không có GPU.

a) Đối chiếu bảy mục tiêu ở phần Mở đầu với kết quả:

| Mục tiêu | Kết quả đo được | Mức đạt |
| :--- | :--- | :--- |
| MT1. Hệ thống microservice | Năm dịch vụ Java, một dịch vụ AI, 13 container, 62 chức năng; khởi động bằng một lệnh trong khoảng hai phút | Đạt |
| MT2. Xử lý tài liệu | Sáu nhóm định dạng, kể cả PDF quét; 5.420 đoạn giữ đường dẫn mục và trang; cắt theo cấu trúc không trộn hai Điều | Đạt |
| MT3. Mô hình học sâu | So sánh bảy cách tìm trên 788 câu Zalo và 127 câu của hệ thống; E5-Small kèm cross-encoder đạt MRR@10 0,761, ngang BGE-M3; tinh chỉnh tăng 0,018 trên Zalo nhưng giảm 0,100 trên dữ liệu của hệ thống | Đạt; bản tinh chỉnh không được dùng |
| MT4. Đồ thị tri thức và GraphRAG | 76 tài liệu, 7.097 nút, 27.563 cạnh, 11 luật suy diễn; trích thực thể đúng 0,962; trên kho thật số câu đạt tăng từ 42 (chỉ vector) lên 94 | Đạt |
| MT5. Agent | 96/100 câu; từ chối đúng 12/13 câu ngoài phạm vi, từ chối nhầm 1/87 câu | Đạt |
| MT6. Nghiệp vụ văn phòng | Nghỉ phép, hỗ trợ IT, công việc, đánh giá: 25/25 ca chức năng đạt | Đạt |
| MT7. Kiểm thử và đánh giá | 823 ca tự động, 51 ca chức năng (49 đạt), 129 câu hỏi có đáp án; thời gian trả lời trung vị 1,3 giây không có LLM, 6,9 giây có LLM (yêu cầu 5 giây) | Đạt về chất lượng; chưa đạt về thời gian khi có LLM |

b) Hệ thống làm được gì cho từng người dùng. EAKWP có 62 chức năng trong bảy module, đều chạy đầu–cuối trên dữ liệu thật:

- Nhân viên hỏi bằng tiếng Việt và nhận câu trả lời kèm trích dẫn; bấm vào trích dẫn thì tệp gốc mở đúng trang, các dòng làm căn cứ được tô vàng. Câu hỏi không có căn cứ bị từ chối thay vì bị đoán. Trên cùng hệ thống, nhân viên gửi đơn nghỉ, báo sự cố IT với nhóm lỗi và mức khẩn do AI đề xuất, nhận việc, ghi giờ làm, tự đánh giá và nhận thông báo ngay khi có kết quả.
- Hỗ trợ IT có hàng đợi yêu cầu đã phân loại, phân loại lại khi cần, xử lý và đóng yêu cầu.
- Quản lý duyệt đơn nghỉ của nhân viên mình, giao và nghiệm thu việc, xác nhận giờ làm, đặt bộ tiêu chí và chấm điểm đánh giá. Số liệu về giờ làm và việc hoàn thành chỉ để tham khảo; AI không chấm điểm người.
- Quản trị viên quản lý tài khoản, phòng ban và nhập nhân viên từ Excel; duyệt từng tài liệu trước khi AI được dùng nó, gắn độ mật, tải phiên bản mới, ngừng hiệu lực bản cũ; xem lại mọi câu AI đã trả lời cùng vết xử lý của Agent.

c) Kết quả về kỹ thuật

- Kiến trúc: api-gateway, năm dịch vụ Spring Boot và ai-service bằng Python, mỗi dịch vụ một cơ sở dữ liệu; sự kiện qua outbox và RabbitMQ không mất khi một dịch vụ dừng.
- Xử lý tài liệu: đọc sáu nhóm định dạng, kể cả PDF quét và phông TCVN3, VNI; cắt đoạn theo Chương – Điều – Khoản, mỗi đoạn giữ đường dẫn mục, trang và tọa độ để trích dẫn.
- Học sâu: chọn E5-Small kèm cross-encoder vì đạt chất lượng ngang BGE-M3 với thời gian nhúng câu hỏi bằng một phần bảy.
- Đồ thị tri thức: bản thể, luật suy diễn và luật của Agent lưu trong Neo4j, sửa được mà không phải sửa chương trình; mỗi kết luận ghi lại luật đã sinh ra nó.
- An toàn: quyền đọc được lọc ngay trong truy vấn của cả ba kho; tài liệu mật không gửi ra LLM bên ngoài; mỗi người tối đa 30 câu hỏi mỗi phút.

- Triển khai: cài trên máy mới bằng một tệp cấu hình và một lệnh; mỗi yêu cầu lần theo được bằng một mã vết; dữ liệu có cách sao lưu và khôi phục.

Ba điều rút ra từ thực nghiệm:

- Lợi ích lớn nhất của đồ thị là đưa thêm nguồn tri thức và biết văn bản nào còn hiệu lực. Khi cho mọi cấu hình cùng dữ liệu, đồ thị không làm tăng số câu đạt, chỉ xếp đoạn đúng lên cao hơn (Recall@5 0,94 so với 0,89).
- Tinh chỉnh chỉ có lợi khi dữ liệu huấn luyện giống dữ liệu sử dụng. Học trên văn bản luật làm mô hình tốt hơn với luật nhưng kém đi với tài liệu của công ty; một mô hình nhỏ kèm bước chấm lại cho kết quả ngang mô hình lớn gấp năm.
- Khi dữ liệu phản hồi còn ít, bảng luật viết tay (0,757) tốt hơn chính sách học (0,680) và giải thích được từng quyết định.

## Hạn chế

- Đánh giá: bộ 100 câu do nhóm tự gán nhãn; 74 câu sinh theo mẫu nên dễ hơn câu tự nhiên; một phần tham số được chọn trên chính bộ này.
- Truy xuất: câu hỏi không dấu bị tìm lệch; chưa nối được một số cách nói đồng nghĩa (“mật khẩu” và “bí mật chứng thực”); bộ sửa dấu sau OCR chỉ sửa được lỗi đã gặp.
- Tài liệu mật: không có LLM cục bộ thì chỉ trả trích đoạn và dễ từ chối nhầm khi câu hỏi diễn đạt khác văn bản.
- Nghiệp vụ: phép năm chưa tính theo thâm niên, chưa có người duyệt thay; yêu cầu IT chưa có cam kết thời gian xử lý.
- Thời gian: có LLM thì trung vị 6,9 giây và p95 12 giây, vượt yêu cầu 5 và 10 giây, do cross-encoder chạy trên CPU và LLM dùng gói miễn phí.
- Vận hành: một máy, mỗi dịch vụ một bản sao, chưa thử tải nhiều người; Qdrant dừng thì hỏi đáp dừng, Neo4j dừng thì trả lời chậm tới 41 giây; quyền đọc chưa theo phòng ban.

## Hướng phát triển

1. Thêm lại dấu cho câu hỏi trước khi nhúng và mở rộng câu hỏi bằng tên gọi khác trong bản thể.
2. Lập bộ câu hỏi do người dùng thật đặt, hai người gán nhãn; tinh chỉnh tiếp mô hình nhúng bằng các cặp câu hỏi – đoạn đúng từ vòng phản hồi.
3. Chạy LLM cục bộ trên máy có GPU để trả lời tài liệu mật và giảm thời gian chờ.
4. Cho hỏi đáp chạy tiếp bằng đồ thị khi Qdrant dừng; chạy nhiều bản sao.
5. Phân quyền đọc theo phòng ban, đăng nhập qua Active Directory, thêm người duyệt thay.

<!-- PAGEBREAK -->
