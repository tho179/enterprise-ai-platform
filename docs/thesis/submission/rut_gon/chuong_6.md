# CHƯƠNG 6. KẾT QUẢ TRIỂN KHAI VÀ ĐÁNH GIÁ HỆ THỐNG

## 6.1. Môi trường triển khai và dữ liệu

Hệ thống chạy bằng Docker Compose trên một máy cá nhân (Windows 10, Docker Desktop, CPU, không GPU); mười hai container ở Bảng 2.4 khởi động bằng `docker compose up -d`, Ollama không được bật khi đo. Các phép đo chất lượng và độ trễ được thực hiện ngày 28/11/2026 trên dữ liệu thật của đồ án; Bảng 6.1 tóm tắt dữ liệu dùng khi đo.

| Thành phần | Quy mô |
| :--- | :--- |
| Tài liệu tải lên qua giao diện (đã duyệt) | 15: quy chế, chính sách, thỏa ước lao động, hướng dẫn IT (DOCX, Markdown), sổ tay tham khảo, tài liệu marketing và luật bảo vệ người tiêu dùng |
| KB hợp nhất trong Neo4j | 60 tài liệu (52 đang dùng), 1.995 đoạn, 2.723 nút, 10.188 cạnh (Bảng 4.7) |
| Qdrant | Vector 384 chiều của các đoạn tài liệu tải lên |
| Tài khoản | Tài khoản mẫu cho bốn vai trò |
| LLM | Chuỗi mô hình ở mục 5.7; trong ảnh chụp ngày 28/11, mô hình trả lời là `qwen/qwen3.8-27b` qua Groq |

*Bảng 6.1. Môi trường và dữ liệu khi chụp và đo.*

Giao diện có thanh điều hướng chia ba nhóm Làm việc, Quản trị và Tiện ích; mục quản trị chỉ hiện theo vai trò; chân thanh điều hướng hiện trạng thái dịch vụ AI.

## 6.2. Kết quả chạy các chức năng

### 6.2.1. Đăng nhập và quản lý tài liệu

![Màn hình đăng nhập](assets/ui/01_dang_nhap.png)

*Hình 6.1. Đăng nhập; mỗi vai trò được đưa tới trang chủ riêng.*

![Kho tài liệu](assets/ui/02_kho_tai_lieu.png)

*Hình 6.2. Kho tài liệu: loại, quyền truy cập, phiên bản và trạng thái lập chỉ mục.*

![Tải lên tài liệu](assets/ui/03_tai_len.png)

*Hình 6.3. Tải lên tài liệu mới (PDF, DOCX, XLSX, Markdown, HTML, TXT); sau khi được duyệt (Hình 5.1), tài liệu được nhúng và đồng bộ sang Qdrant, Neo4j.*

### 6.2.2. Hỏi đáp có trích dẫn

![Hỏi đáp có trích dẫn](assets/ui/07_hoi_dap_trich_dan.png)

*Hình 6.4. "Hội đồng Quản trị gồm bao nhiêu thành viên?": câu trả lời có số thứ tự nguồn, danh sách trích dẫn bên phải và vết xử lý của tác tử.*

![Xem nguồn trên PDF](assets/ui/08_xem_nguon_pdf.png)

*Hình 6.5. Bấm một trích dẫn mở đúng trang PDF gốc, đoạn dẫn chứng được tô sáng theo tọa độ OCR.*

### 6.2.3. Tác tử trả lời từ cơ sở tri thức

![Tác tử trả lời vốn điều lệ](assets/ui/09_tac_tu_von_dieu_le.png)

*Hình 6.6. "Vốn điều lệ hiện nay của công ty là bao nhiêu?": luật R3 nhận ra câu hỏi thuộc tính một giá trị, đọc giá trị đã giải quyết mâu thuẫn trong KB (`kb-attribute`, không qua LLM) và liệt kê các giá trị cũ đã bị thay thế.*

![Trả lời từ trang web KB2](assets/ui/11_tra_loi_kb2.png)

*Hình 6.7. "Ngày 10/6/2015 công ty đổi tên thành gì?" của một nhân viên: đáp án chỉ có trên trang web "Giới thiệu chung" của KB2; tác tử thử vector rồi truy xuất lai (R7 → R8 → R2).*

![Trích dẫn trang web](assets/ui/12_trich_dan_web.png)

*Hình 6.8. Trích dẫn từ KB2 ghi nguồn "KB2 · Web" và mở trang gốc bằng liên kết.*

### 6.2.4. Từ chối khi không đủ căn cứ

![Từ chối câu hỏi ngoài phạm vi](assets/ui/10_tu_choi.png)

*Hình 6.9. Câu hỏi ngoài phạm vi bị từ chối, không trích dẫn; vết xử lý R7 → R8 → R9.*

### 6.2.5. Tìm kiếm và quản trị

![Tìm kiếm ngữ nghĩa](assets/ui/04_tim_kiem.png)

*Hình 6.10. Tìm kiếm ngữ nghĩa trên kho tài liệu.*

![Quản lý người dùng](assets/ui/05_nguoi_dung.png)

*Hình 6.11. Quản lý người dùng và vai trò (chỉ quản trị viên).*

## 6.3. Đánh giá đầu–cuối

### 6.3.1. Bộ câu hỏi và cách chấm

| Bộ | Số câu | Nội dung |
| :--- | ---: | :--- |
| Bộ toàn hệ thống | 100 | 26 câu gốc gán nhãn thủ công (18 có đáp án, 8 ngoài phạm vi) và 74 câu sinh từ cấu trúc KB: 30 điều khoản tài liệu tải lên, 20 điều khoản PDF của KB1, 15 mốc thời gian trên web KB2, 2 thuộc tính, 7 ngoài phạm vi |
| Bộ theo tab | 28 | 14 câu về tài liệu DOCX/Markdown (IT, nhân sự), 10 câu marketing, 4 câu luật người tiêu dùng |

*Bảng 6.2. Hai bộ đánh giá.*

Một câu được tính là đạt khi câu trả lời trích đúng đoạn chuẩn (đoạn vàng) và chứa đủ dữ kiện bắt buộc; với câu ngoài phạm vi, câu đạt khi hệ thống từ chối. Mọi lần đo chạy không có LLM, hệ thống trả trích đoạn nguyên văn; các con số phản ánh chất lượng truy xuất, tác tử và chính sách bằng chứng. Các chỉ số xếp hạng MRR và Recall@k được tính theo Công thức 3.6 và 3.7. Tỷ lệ đạt của từng nhóm được so với một ngưỡng sàn; có nhóm dưới sàn thì bản phát hành bị chặn. Chất lượng câu trả lời do LLM viết chưa được đánh giá đầy đủ.

### 6.3.2. Kết quả trên bộ 100 câu

Bảng 6.3 nêu chỉ số của cấu hình đang triển khai là tác tử; so sánh bốn cấu hình theo nhóm câu hỏi ở Bảng 4.18.

| Chỉ số | Giá trị |
| :--- | ---: |
| Tỷ lệ đạt | 93/100 |
| MRR (85 câu có nhãn) | 0,885 |
| Recall@1 / @3 / @5 / @10 | 0,859 / 0,906 / 0,929 / 0,941 |
| Trích dẫn trúng đoạn vàng | 95,2% |
| Độ phủ dữ kiện của câu trả lời | 91,4% |
| Từ chối đúng câu ngoài phạm vi | 80,0% (12/15) |
| Từ chối nhầm câu có đáp án | 1,2% (1/85) |
| Thời gian trung bình mỗi câu (không LLM) | 0,78 s |

*Bảng 6.3. Tác tử trên bộ 100 câu (28/11/2026).*

| Nhóm | Đạt | Tỷ lệ | Ngưỡng sàn |
| :--- | ---: | ---: | ---: |
| Điều khoản PDF KB1 | 20/20 | 1,00 | 0,95 |
| Điều khoản tài liệu tải lên | 30/30 | 1,00 | 0,95 |
| 26 câu gốc (có đáp án) | 14/18 | 0,78 | 0,70 |
| Mốc thời gian web KB2 | 15/15 | 1,00 | 0,90 |
| Ngoài phạm vi | 12/15 | 0,80 | 0,80 |
| Thuộc tính một giá trị | 2/2 | 1,00 | 1,00 |
| Toàn bộ | 93/100 | 0,93 | 0,90 |

*Bảng 6.4. Tỷ lệ đạt theo nhóm so với ngưỡng sàn.*

### 6.3.3. Theo tab hỏi đáp

Với mỗi tab, câu hỏi được gửi kèm đúng bộ lọc mà assistant-service đặt cho tab đó. Ba chỉ số được đo: tính toàn vẹn (mọi trích dẫn nằm trong tab, yêu cầu 100%), trích đúng (câu có đoạn vàng thuộc tab trích được đoạn đó) và từ chối (15 câu ngoài phạm vi hỏi trong tab đều bị từ chối).

| Tab | Trích dẫn nằm trong tab | Câu có đáp án trong tab: trích đúng | Câu ngoài phạm vi: từ chối |
| :--- | :--- | ---: | ---: |
| Quy chế – Quy định | 100% (79) | 65/70 (93%) | 12/15 (80%) |
| Nhân sự | 100% (23) | 22/22 (100%) | 15/15 (100%) |
| IT | 100% (13) | 11/12 (92%) | 15/15 (100%) |
| Marketing – Kinh doanh | 100% (20) | 13/14 (93%) | 15/15 (100%) |
| Tham khảo bên ngoài | 100% (50) | 42/43 (98%) | 15/15 (100%) |

*Bảng 6.5. Đánh giá theo tab (28/11/2026). Tab Chung trùng với Bảng 6.3.*

Không trích dẫn nào nằm ngoài tab. Trong bốn tab hẹp, câu ngoài phạm vi bị từ chối 100%; tab Quy chế còn 3 câu trả lời nhầm như tab Chung.

### 6.3.4. Độ trễ

| Phép đo | Trung vị | p95 |
| :--- | ---: | ---: |
| Không LLM, bộ 100 câu | 0,78 s (trung bình) | — |
| Có LLM, người dùng thật, ngày 28/11 (21 câu) | 3,6 s | 5,8 s |

*Bảng 6.6. Độ trễ, so với yêu cầu phi chức năng của dự án: trung vị không quá 5 s, p95 không quá 10 s.*

Phần lớn thời gian là chờ LLM; truy xuất, chấm lại và tác tử tốn dưới 1 giây. Các số đo lấy trên CPU của máy cá nhân.

### 6.3.5. Phân tích bảy câu chưa đạt

| Câu | Nhóm | Lỗi | Nguyên nhân |
| :--- | :--- | :--- | :--- |
| q003 "Số lượng thành viên Ban Kiểm soát …" | Ngoài phạm vi | Trả lời nhầm | Công ty không có Ban Kiểm soát; đoạn Điều 32 "Ủy ban Kiểm toán có từ 02 thành viên trở lên" đúng dạng `count` và vượt cổng |
| q004 "Nghị quyết ĐHĐCĐ thông qua khi đạt tỷ lệ …" | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 36 (Tổng Giám đốc) có "nghị quyết … thông qua" và "1% tổng giá trị tài sản" nên khớp dạng `ratio` |
| q009 "Cổ tức phải thanh toán trong thời hạn …" | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 23 "trong thời hạn hai mươi bốn giờ kể từ ngày cuộc họp ĐHĐCĐ kết thúc" (công bố biên bản) khớp dạng `time` |
| q013 "Công ty có thể mua lại cổ phần …" | Câu gốc | Trích sai đoạn | Đoạn vàng đứng hạng 1 nhưng cửa sổ được chọn là khoản 8 Điều 5 ("Công ty có thể mua cổ phần do chính Công ty đã phát hành…"): đúng chủ đề, thiếu dữ kiện "không quá 10%" |
| q014 "Nhân viên có được chia sẻ mật khẩu …" | Câu gốc | Trích sai đoạn | Khoảng cách từ vựng: tài liệu viết "bí mật chứng thực", E5-Small không nối được hai cách nói |
| q017 "Quy trình xử lý vụ việc gây rối …" | Câu gốc | Từ chối nhầm | Đoạn đúng ở hạng ≤ 10 nhưng điểm cross-encoder dưới cổng |
| q020 "Quy định về bảo mật và quản lý mật khẩu …" | Câu gốc | Trích sai đoạn | Cùng nguyên nhân với q014 |

*Bảng 6.7. Các câu chưa đạt và nguyên nhân.*

Ba câu ngoài phạm vi đều là câu gần chủ đề: đoạn được chọn đúng dạng thông tin (số lượng, tỷ lệ, thời hạn) và cùng từ vựng quản trị công ty, nhưng nói về một đối tượng khác với câu hỏi. Hướng khắc phục là cho bộ kiểm định LLM xét "tài liệu có trả lời đúng câu này không". Hai câu q014, q020 cần mở rộng truy vấn bằng tên gọi khác trong bản thể ("mật khẩu" ↔ "bí mật chứng thực") hoặc mô hình nhúng lớn hơn.

### 6.3.6. Kiểm thử phần mềm

| Thành phần | Công cụ | Số ca | Kết quả |
| :--- | :--- | ---: | :--- |
| api-gateway, platform-common | JUnit 5, Spring Boot Test | 9 | Đạt |
| identity-service | JUnit 5, Spring Boot Test, MockMvc | 24 | Đạt |
| document-service | JUnit 5, Spring Boot Test, MockMvc | 59 | Đạt |
| assistant-service | JUnit 5, Spring Boot Test, MockMvc | 36 | Đạt |
| workplace-service | JUnit 5, Spring Boot Test, MockMvc | 54 | Đạt |
| ai-service | pytest | 331 | Đạt |
| frontend | Vitest, Testing Library | 62 | Đạt |
| Toàn hệ thống | Bộ 100 câu và 128 lượt theo tab | 228 lượt | Đạt ngưỡng sàn, toàn vẹn tab 100% |

*Bảng 6.8. Kiểm thử tự động trên bản microservice (29/11/2026).*

Kiểm thử của các dịch vụ Java, ai-service và frontend chạy tự động ở mỗi lần đẩy mã; đánh giá toàn hệ thống chạy trước mỗi lần phát hành.

## 6.4. KẾT LUẬN

Hệ thống chạy đầu–cuối trên dữ liệu thật: tài liệu sáu định dạng phải được duyệt rồi mới vào trợ lý; câu trả lời có trích dẫn mở tới đúng vùng trên tệp gốc; dữ kiện có nhiều phiên bản được trả lời từ giá trị đã giải quyết mâu thuẫn; đáp án chỉ có trên web KB2 vẫn tìm được; câu ngoài phạm vi bị từ chối có kiểm soát. Trên 100 câu, tác tử đạt 93%, mọi nhóm qua ngưỡng sàn; theo tab, 100% trích dẫn nằm trong tab. Hạn chế còn lại là câu hỏi gần chủ đề (từ chối đúng 80% ở tab Chung) và khoảng cách từ vựng của mô hình nhúng nhỏ; bộ đánh giá do nhóm tự gán nhãn và chưa có lượt đo đầy đủ với LLM.

<!-- PAGEBREAK -->

# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## Kết quả đạt được

Đồ án đã xây dựng EAKWP, hệ thống quản lý tri thức doanh nghiệp hỏi đáp có trích dẫn trên tài liệu nội bộ tiếng Việt, gồm api-gateway, bốn dịch vụ Java, một dịch vụ AI và các kho dữ liệu chạy bằng Docker Compose. Bảng KL.1 đối chiếu kết quả với mục tiêu.

| Mục tiêu | Kết quả | Bằng chứng |
| :--- | :--- | :--- |
| Phân tích, thiết kế hệ thống microservice | Bốn dịch vụ Java theo ngữ cảnh nghiệp vụ và một dịch vụ AI, mỗi dịch vụ một cơ sở dữ liệu, sự kiện qua RabbitMQ với outbox; 5 module, 36 chức năng; use case, kịch bản, tuần tự, hoạt động, trạng thái; lớp phân tích, lớp thiết kế; PostgreSQL, Qdrant, Redis, Neo4j | Chương 2, Chương 5 |
| Chọn mô hình học sâu bằng thực nghiệm | 4 mô hình nhúng trên 321 đoạn, 18 câu; E5-Small kết hợp cross-encoder; giữ dấu khi nhúng | Chương 3 |
| Cơ sở tri thức đồ thị và GraphRAG | KB 3 tầng viết bằng Cypher (10 tệp), 60 tài liệu từ PDF, web, tài liệu tải lên; 7 vấn đề tích hợp xử lý bằng luật trong KB; precision trích xuất 0,976; truy xuất lai vector và đồ thị | Chương 4 |
| Tác tử hỏi đáp và vận hành | 9 luật tác tử trong KB; so sánh với học tăng cường; duyệt trước khi nạp (tự duyệt có ghi vết), nhãn, chính sách LLM theo độ mật, 6 tab, lịch sử, bộ đệm, giám sát, vòng phản hồi | Chương 5 |
| Kiểm chứng | 93/100 câu, 100% toàn vẹn tab, p95 5,8 s; 575 ca kiểm thử tự động | Chương 6 |

*Bảng KL.1. Đối chiếu mục tiêu và kết quả.*

Ba đóng góp chính:

1. Tri thức và luật được lưu như dữ liệu trong KB: bản thể, 9 luật suy diễn và 9 luật tác tử nằm trong Neo4j và được truy vấn bằng Cypher; mỗi kết luận ghi lại luật đã đưa ra nó.
2. Câu trả lời phải có căn cứ, nếu không thì hệ thống từ chối. Chỉ tài liệu đã được duyệt mới làm căn cứ; mỗi đoạn phải đúng dạng thông tin câu hỏi cần và qua cổng điểm; quy định nội bộ đứng trước tài liệu tham khảo; tài liệu mật không rời máy chủ.
3. Các lựa chọn mô hình và chính sách được kiểm chứng bằng số đo, kể cả các phương án bị loại như bỏ dấu khi nhúng hay học tăng cường thay cho luật.

## Hạn chế

- Bộ đánh giá do nhóm tự gán nhãn, chưa có người gán thứ hai; 74/100 câu sinh theo mẫu dễ hơn câu tự nhiên; chưa có lượt đo đầy đủ chất lượng câu trả lời của LLM.
- Từ chối đúng câu ngoài phạm vi ở tab Chung mới đạt 80%; mô hình nhúng nhỏ chưa nối được một số cặp đồng nghĩa chuyên ngành.
- Mô hình dùng nguyên trọng số có sẵn, chưa tinh chỉnh trên dữ liệu doanh nghiệp.
- Mỗi dịch vụ đang chạy một bản sao trên một máy; document-service và workplace-service còn hai điều kiện trước khi chạy được nhiều bản sao (mục 5.3.2).
- Tài liệu marketing nội bộ thật chưa có; tab Marketing đang dùng tài liệu tham khảo công khai.

## Hướng phát triển

1. Thu thập dữ liệu đánh giá từ người dùng thật qua vòng phản hồi có người duyệt (mục 5.4.4) để mở rộng bộ câu kiểm thử, rồi tinh chỉnh mô hình nhúng bằng InfoNCE trên các cặp đã duyệt và học chính sách tác tử từ dữ liệu đó.
2. Kiểm định theo câu hỏi: để bộ kiểm định LLM quyết định tài liệu có trả lời đúng câu hỏi hay không, nhằm từ chối các câu gần chủ đề; mở rộng truy vấn bằng các tên gọi khác trong bản thể.
3. Mở rộng ngang: khóa nhiệm vụ nạp theo dòng, kho tệp dùng chung, phát thông báo tới mọi bản sao; chạy nhiều bản sao của các dịch vụ sau bộ cân bằng tải.
4. Hệ đa tác tử: tách tác tử truy xuất, kiểm định và cập nhật KB, giao tiếp qua RabbitMQ.

<!-- PAGEBREAK -->
