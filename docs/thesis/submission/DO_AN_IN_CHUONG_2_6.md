<style>
@page { size: A4 portrait; margin: 25mm 20mm 25mm 30mm; }
@page wide { size: A4 landscape; margin: 12mm; }
.landscape { page: wide; break-before: page; break-after: page; }
.landscape table { font-size: 7.5pt; width: 100%; border-collapse: collapse; }
.landscape th, .landscape td { padding: 2px 3px; }
table { border-collapse: collapse; }
th, td { border: 1px solid #555; padding: 3px 6px; }
pre { white-space: pre-wrap; font-size: 8.5pt; }
img { max-width: 100%; }
body { font-family: "Times New Roman", serif; font-size: 13pt; }
.pb { break-after: page; }
</style>

<div align="center">

**BỘ KHOA HỌC VÀ CÔNG NGHỆ**

**HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG**

**KHOA CÔNG NGHỆ THÔNG TIN 1**

<img src="assets/vp/logo_ptit.png" alt="Logo PTIT" width="190">

## ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC

HỆ THỐNG QUẢN LÝ TRI THỨC DOANH NGHIỆP VÀ XỬ LÝ YÊU CẦU NGHIỆP VỤ ỨNG DỤNG RAG VÀ AI TẠO SINH

**Bản rút gọn Chương 2–6 (28/11/2026)**

</div>

| | |
| :--- | :--- |
| **Giảng viên hướng dẫn** | PGS.TS Trần Đình Quế |
| **Sinh viên thực hiện** | Nguyễn Quý Thọ – B22DCCN836 |
| | Nguyễn Xuân Đạt – B22DCCN200 |
| | Hoàng Lê Đức – B22DCCN224 |
| **Niên khóa** | 2022–2027 |
| **Hệ** | Đại học chính quy |

<div align="center">

*Hà Nội – 2026*

</div>

<!-- PAGEBREAK -->
<div class="pb"></div>

# MỞ ĐẦU

Đồ án trình bày quá trình phân tích, thiết kế, xây dựng và đánh giá EAKWP, một hệ thống chạy trong mạng nội bộ doanh nghiệp, trả lời câu hỏi tiếng Việt về tài liệu của công ty kèm trích dẫn nguồn và xử lý hai nghiệp vụ văn phòng là đơn nghỉ phép và yêu cầu hỗ trợ IT. Phần Mở đầu nêu bối cảnh và lý do chọn đề tài, mục tiêu, đối tượng và phạm vi, phương pháp nghiên cứu, đóng góp của đề tài và bố cục của quyển.

## • Bối cảnh và lý do chọn đề tài

Trong các doanh nghiệp, khối lượng tài liệu nội bộ (điều lệ, nội quy lao động, quy chế tài chính, chính sách, hướng dẫn kỹ thuật) ngày càng lớn và thay đổi theo từng phiên bản. Việc khai thác nguồn tri thức này phần lớn vẫn dựa vào thao tác thủ công: mở thư mục, tìm theo từ khóa, đọc lướt văn bản. Cách làm đó tốn thời gian, dễ dùng nhầm phiên bản cũ và dồn câu hỏi lặp lại về bộ phận Nhân sự và Công nghệ thông tin. Bên cạnh đó, các yêu cầu nghiệp vụ hằng ngày như xin nghỉ phép hay yêu cầu hỗ trợ kỹ thuật thường được xử lý tách rời khỏi việc tra cứu quy định liên quan.

Các mô hình ngôn ngữ lớn (LLM) hiểu và trả lời câu hỏi bằng ngôn ngữ tự nhiên rất tốt, nhưng khi dùng trực tiếp trong doanh nghiệp gặp ba trở ngại: mô hình không biết tài liệu nội bộ, có thể bịa ra câu trả lời nghe hợp lý (ảo giác), và không cho biết căn cứ của câu trả lời. Kỹ thuật sinh có tăng cường truy xuất (RAG) [1] giải quyết các trở ngại này bằng cách chỉ cho mô hình trả lời từ những đoạn tài liệu đã tìm được và kèm trích dẫn tới đúng đoạn đó; khi kết hợp thêm đồ thị tri thức (GraphRAG) [2], hệ thống còn khai thác được quan hệ giữa các văn bản, chẳng hạn văn bản nào sửa đổi hay thay thế văn bản nào.

Xuất phát từ nhu cầu đó, nhóm thực hiện đề tài “Hệ thống quản lý tri thức doanh nghiệp và xử lý yêu cầu nghiệp vụ ứng dụng RAG và AI tạo sinh”, gọi tắt là EAKWP (Enterprise AI Knowledge Workspace Platform): một nền tảng nội bộ vừa trả lời câu hỏi về tài liệu của công ty có trích dẫn nguồn, vừa xử lý hai nghiệp vụ văn phòng thường gặp trên cùng một giao diện.

## • Mục tiêu nghiên cứu

Mục tiêu tổng quát: xây dựng EAKWP, hệ thống quản lý tri thức doanh nghiệp hỏi đáp có trích dẫn trên tài liệu nội bộ tiếng Việt và xử lý yêu cầu nghiệp vụ, ứng dụng RAG, tìm kiếm vector, đồ thị tri thức và AI tạo sinh.

Mục tiêu cụ thể:

- Phân tích, thiết kế và hiện thực hệ thống theo kiến trúc microservice: bốn dịch vụ nghiệp vụ Spring Boot, một dịch vụ AI FastAPI, cổng API và các kho dữ liệu, đóng gói bằng Docker Compose.
- Xây dựng pipeline biến tài liệu (PDF có lớp chữ, PDF quét qua OCR, DOCX, XLSX, Markdown, HTML, TXT) thành các đoạn giữ nguyên cấu trúc Chương – Điều – Khoản, có số trang để trích dẫn.
- Chọn mô hình học sâu cho biểu diễn ngữ nghĩa văn bản tiếng Việt bằng thực nghiệm khi chỉ có CPU.
- Xây dựng cơ sở tri thức đồ thị trên Neo4j, trong đó tri thức miền và luật suy diễn được viết bằng Cypher; kết hợp truy xuất vector và đồ thị (GraphRAG).
- Xây dựng Agent hỏi đáp chọn chiến lược truy xuất theo luật và từ chối khi không đủ căn cứ.
- Hỗ trợ hai nghiệp vụ văn phòng: đơn nghỉ phép do quản lý trực tiếp duyệt; yêu cầu hỗ trợ IT được AI đề xuất phân loại và gợi ý cách xử lý từ kho tri thức.
- Đánh giá hệ thống bằng bộ câu hỏi có đáp án và kiểm thử tự động.

## • Đối tượng và phạm vi nghiên cứu

Đối tượng nghiên cứu:

- Tài liệu nội bộ doanh nghiệp bằng tiếng Việt: văn bản có lớp chữ và văn bản quét, văn bản pháp quy chia Chương, Điều, Khoản; một số trang web công khai làm nguồn tham khảo.
- Các kỹ thuật trích xuất văn bản và OCR, mô hình nhúng văn bản (bi-encoder) và mô hình chấm lại (cross-encoder), cơ sở dữ liệu vector Qdrant, cơ sở dữ liệu đồ thị Neo4j, LLM, Agent dựa trên luật.
- Kiến trúc microservice và các quy trình nghiệp vụ nghỉ phép, hỗ trợ IT.

Phạm vi nghiên cứu:

- Hệ thống chạy trong mạng nội bộ trên một máy chủ, chỉ dùng CPU; tài liệu mật chỉ được gửi tới mô hình chạy cục bộ.
- Hỏi đáp có trích dẫn (tài liệu, phiên bản, đường dẫn mục, trang) trên tài liệu đã được quản trị viên duyệt; quyền đọc tài liệu xét theo vai trò.
- Nghiệp vụ văn phòng giới hạn ở đơn nghỉ phép và yêu cầu hỗ trợ IT.
- Mô hình học sâu dùng trọng số có sẵn, được chọn bằng thực nghiệm; không tinh chỉnh.

## • Phương pháp nghiên cứu

- Phương pháp lý thuyết: nghiên cứu kiến trúc microservice và các mẫu thiết kế của nó [3], Transformer [4] và học tương phản cho biểu diễn câu [5], RAG và đồ thị tri thức [6], Agent và học tăng cường.
- Phương pháp phân tích và thiết kế hướng đối tượng: dùng UML [7] với biểu đồ use case, kịch bản, biểu đồ tuần tự, hoạt động, trạng thái, biểu đồ lớp phân tích và thiết kế, sơ đồ thực thể – quan hệ.
- Phương pháp thực nghiệm: so sánh các mô hình nhúng bằng Recall@k, MRR và độ trễ trên dữ liệu thật; đánh giá đầu–cuối trên bộ 100 câu hỏi có đáp án; so sánh Agent luật với chính sách học bằng bandit.
- Phương pháp kỹ nghệ phần mềm: kiểm thử tự động cho từng dịch vụ, chạy trong quy trình tích hợp liên tục trước mỗi lần hợp nhất mã.

## • Đóng góp của đề tài

Đề tài có bốn đóng góp chính:

- Một hệ thống hoàn chỉnh theo kiến trúc microservice (bốn dịch vụ Spring Boot, một dịch vụ AI, cổng API, năm kho dữ liệu), chạy được bằng một lệnh Docker Compose, có kiểm thử tự động cho từng dịch vụ.
- Một pipeline đưa tài liệu tiếng Việt nhiều định dạng (kể cả bản quét) thành các đoạn giữ cấu trúc Chương – Điều – Khoản, mỗi đoạn có số trang để trích dẫn mở tới đúng vùng trên tệp gốc.
- Một cơ sở tri thức đồ thị trong Neo4j, trong đó bản thể, luật suy diễn và luật của Agent là dữ liệu viết bằng Cypher; cơ sở tri thức gộp nhiều nguồn và xử lý trùng lặp, nhiều phiên bản, tên gọi khác nhau và mâu thuẫn dữ kiện.
- Các lựa chọn mô hình được quyết định bằng số đo trên dữ liệu thật: chọn mô hình nhúng và mô hình chấm lại cho tiếng Việt khi chỉ có CPU, so sánh Agent luật với chính sách học bằng bandit [8].

Về khoa học, đề tài cho thấy một cách tổ chức cơ sở tri thức trong đó bản thể, luật suy diễn và luật của Agent là dữ liệu trong Neo4j và được truy vấn bằng Cypher, mỗi kết luận ghi lại luật đã đưa ra nó; đồng thời so sánh bằng số đo các lựa chọn mô hình cho văn bản tiếng Việt, kể cả các phương án bị loại (bỏ dấu khi nhúng, học tăng cường thay cho luật).

Về thực tiễn, nhân viên hỏi bằng tiếng Việt và nhận câu trả lời kèm trích dẫn mở tới đúng vùng trên tệp gốc. Trên bộ 100 câu, hệ thống đạt 93 câu (14/18 câu hỏi tự nhiên có đáp án), phần truy xuất và Agent mất trung bình 0,78 giây mỗi câu, trả lời có LLM có trung vị 3,6 giây (mục 5.7). Đơn nghỉ phép và yêu cầu IT được xử lý ngay trên cùng hệ thống, yêu cầu IT được gợi ý cách xử lý từ kho tri thức.

## • Bố cục của quyển

Ngoài Mở đầu, Kết luận, Tài liệu tham khảo và Phụ lục, quyển gồm sáu chương:

- Chương 1. Tổng quan: bối cảnh, mục tiêu, phạm vi, yêu cầu, giải pháp tổng thể.
- Chương 2. Phân tích, thiết kế microservice: UML, cơ sở dữ liệu và API.
- Chương 3. Học sâu cho biểu diễn ngữ nghĩa: chọn mô hình nhúng và chấm lại.
- Chương 4. KB đồ thị và GraphRAG: pipeline tài liệu, KB Cypher, gộp nguồn.
- Chương 5. Tích hợp hệ thống, Agent hỏi đáp, học tăng cường; đánh giá đầu–cuối.
- Chương 6. Cài đặt, triển khai và kết quả chạy hệ thống.

Phụ lục chứa các biểu đồ, bảng và ảnh màn hình chi tiết của Chương 2, 4, 5 và 6 (use case chi tiết, kịch bản, biểu đồ hoạt động và trạng thái, biểu đồ thực thể theo từng dịch vụ, bảng ràng buộc dữ liệu và API, các bảng đo chi tiết).

<!-- PAGEBREAK -->

# CHƯƠNG 1. TỔNG QUAN VỀ BÀI TOÁN QUẢN LÝ TRI THỨC DOANH NGHIỆP VÀ HỆ THỐNG EAKWP

Chương này đặt bài toán mà EAKWP giải quyết: đặc điểm của tài liệu nội bộ và nghiệp vụ văn phòng trong doanh nghiệp, nguồn dữ liệu của đề tài, các nhóm người dùng và yêu cầu chính. Mục tiêu, đối tượng và phạm vi nghiên cứu đã nêu ở Mở đầu. Tiếp đó chương khảo sát các hướng giải pháp hỏi đáp trên tài liệu hiện có, giới thiệu giải pháp đề xuất và điểm mới của đề tài, làm cơ sở cho phần phân tích và thiết kế ở Chương 2.

## 1.1. Bối cảnh và nhu cầu thực tế

Tài liệu doanh nghiệp tồn tại ở nhiều định dạng: PDF có lớp chữ, PDF quét từ bản giấy (có khi dùng phông chữ cũ TCVN3, VNI), tệp Word, Excel, trang web. Văn bản pháp quy có cấu trúc Chương – Điều – Khoản; một câu trả lời đúng phải giữ được ngữ cảnh đó và chỉ ra được trang. Mỗi tài liệu lại có nhiều phiên bản; chỉ phiên bản hiện hành, đã được người có thẩm quyền duyệt, mới được dùng làm căn cứ.

Nhu cầu hỏi đáp trực tiếp với kho tri thức ngày càng lớn: thay vì tìm thủ công, người dùng đặt câu hỏi bằng tiếng Việt và nhận câu trả lời dựa trên tài liệu kèm nguồn để tự kiểm chứng. Đồng thời, doanh nghiệp đòi hỏi tài liệu chỉ đến đúng người có quyền đọc, kể cả khi đi qua câu trả lời của AI, và tài liệu mật không được gửi ra dịch vụ AI bên ngoài.

Bên cạnh tra cứu, doanh nghiệp còn có những nghiệp vụ lặp lại như xin nghỉ phép hay báo sự cố máy tính. Các nghiệp vụ này có người gửi, người duyệt hoặc người xử lý, trạng thái và lịch sử, và thường liên quan tới chính các quy định trong tài liệu (số ngày phép, quy trình xử lý sự cố). Vì vậy cần một nền tảng vừa khai thác được tri thức trong tài liệu, vừa xử lý được các nghiệp vụ đó.

## 1.2. Doanh nghiệp và nguồn dữ liệu của đề tài

Tài liệu nội bộ của doanh nghiệp thường không được công bố, nên đề tài dùng các văn bản mà Công ty Cổ phần Hàng tiêu dùng Masan (Masan Consumer) công bố công khai trên trang web của công ty, mục Quan hệ cổ đông – Công bố thông tin (https://masanconsumer.com/quan-he-co-dong/cong-bo-thong-tin/thong-tin-cong-bo/). Đây là những loại văn bản mà một doanh nghiệp vận hành hằng ngày: điều lệ và các lần sửa đổi, nội quy lao động, thỏa ước lao động tập thể, quy chế quản trị, quy trình nghiệp vụ. Trong đề tài, các văn bản này đóng vai tài liệu nội bộ của một doanh nghiệp giả định, được giữ nguyên, chỉ dùng cho mục đích học tập; đề tài không đại diện cho công ty. Bảng 1.1 tóm tắt nguồn dữ liệu.

| Nhóm | Số tệp | Số trang | Nội dung |
| :--- | ---: | ---: | :--- |
| Điều lệ công ty | 3 | 121 | Điều lệ các năm 2021, 2025, 2026 |
| Phụ lục sửa đổi điều lệ | 22 | 72 | Các lần sửa đổi, bổ sung điều lệ |
| Nhân sự và lao động | 3 | 53 | Nội quy lao động, thỏa ước lao động tập thể, chính sách nhân quyền |
| Quy chế và quy trình | 7 | 149 | Quy chế quản trị công ty, quy chế hoạt động Hội đồng quản trị, quản trị rủi ro, an ninh thông tin; quy trình đánh giá nhà cung cấp, giải quyết khiếu nại, xử lý vụ việc |
| Cộng (PDF) | 35 | 395 | 352 trang (89%) là ảnh quét, không có lớp chữ |
| Trang web công khai | 10 | – | Giới thiệu chung, quan hệ cổ đông, công bố thông tin, báo cáo thường niên, đại hội đồng cổ đông, thông tin tài chính, tài liệu doanh nghiệp, tài liệu, phát triển bền vững, thông cáo báo chí |

*Bảng 1.1. Nguồn dữ liệu của đề tài.*

Hình 1.1 là mục Tài liệu doanh nghiệp – Điều lệ công ty trên trang web đó, nơi lấy ba bản điều lệ. Riêng năm 2026, công ty đã công bố ba lần cập nhật điều lệ (21/01, 10/02 và 26/06), mỗi lần một tệp PDF. Đề tài lấy mỗi năm một bản; bản 2026 là bản cập nhật ngày 26/06/2026, sau đợt phát hành cổ phiếu cho người lao động. Trang Tài liệu doanh nghiệp cũng là một trong 10 trang web của KB2.

![Trang điều lệ công ty trên masanconsumer.com {h=6.5}](assets/du_lieu/trang_web_masan_dieu_le.png)

*Hình 1.1. Mục Điều lệ công ty trên masanconsumer.com.*

Dữ liệu này đặt ra đúng những khó khăn của tài liệu doanh nghiệp thật (Hình 1.2: bên trái là bản dự thảo điều lệ có lớp chữ, trang 4; bên phải là nội quy lao động dạng ảnh quét, trang 6). Chỉ 2 trong 35 tệp có lớp chữ trên mọi trang; các tệp còn lại là bản quét toàn bộ hoặc gần như toàn bộ, phải nhận dạng ký tự (OCR) trước khi dùng. Văn bản chia Chương – Điều – Khoản, có tiêu đề và mã hiệu lặp lại ở đầu mỗi trang. Cùng một điều lệ có ba bản theo năm và hơn hai mươi phụ lục sửa đổi, nên hệ thống phải biết bản nào đang có hiệu lực. 35 tệp PDF được nạp vào kho tài liệu và cơ sở tri thức KB1; 10 trang web tạo thành KB2 (mục 4.4.1).

![Hai trang tài liệu thật {h=10.5}](assets/du_lieu/trang_tai_lieu_masan.png)

*Hình 1.2. Trang có lớp chữ và trang ảnh quét.*

## 1.3. Bài toán cần giải quyết

Đề tài giải quyết hai nhóm bài toán.

Thứ nhất là quản lý và khai thác tri thức. Hệ thống tiếp nhận tài liệu do quản lý hoặc quản trị viên tải lên, chờ quản trị viên duyệt, rồi đưa qua pipeline: trích xuất văn bản (có OCR cho trang quét), nhận cấu trúc Chương – Điều – Khoản, chia đoạn, gắn metadata, nhúng vector và lập chỉ mục trong Qdrant và Neo4j. Khi có câu hỏi, hệ thống dùng hybrid retrieval (truy xuất kết hợp vector và đồ thị), chọn bằng chứng, sinh câu trả lời bằng LLM kèm trích dẫn, hoặc từ chối khi không đủ căn cứ.

Thứ hai là xử lý yêu cầu nghiệp vụ. Nhân viên gửi đơn nghỉ phép và yêu cầu hỗ trợ IT; đơn nghỉ được chuyển tới quản lý trực tiếp của người gửi; yêu cầu IT được AI đề xuất nhóm và mức ưu tiên, nhân viên hỗ trợ IT tiếp nhận và được gợi ý cách xử lý lấy từ kho tri thức. Người liên quan được thông báo ngay khi có việc hoặc có kết quả.

Ngoài phạm vi: quyền đọc theo phòng ban, tinh chỉnh mô hình trên dữ liệu doanh nghiệp, triển khai nhiều máy chủ; các hướng này được nêu ở phần Kết luận. Danh sách chức năng chi tiết theo sáu module ở mục 2.2.2.

## 1.4. Người dùng và yêu cầu nghiệp vụ

Hệ thống có bốn vai trò người dùng: Người dùng (nhân viên) xem tài liệu được phép, hỏi đáp, gửi đơn nghỉ và yêu cầu IT; Hỗ trợ IT xử lý yêu cầu IT; Quản lý duyệt đơn nghỉ của nhân viên mình quản lý trực tiếp và tải lên tài liệu mình phụ trách; Quản trị viên quản lý tài khoản, duyệt tài liệu và quản trị AI. Vai trò kế thừa nhau theo thứ tự đó; Dịch vụ AI và LLM là hai tác nhân hệ thống. Quyền chi tiết của từng tác nhân ở Bảng 2.2.

Yêu cầu chức năng được gom thành sáu module (M1 xác thực và người dùng, M2 quản lý tài liệu, M3 nạp và xử lý tài liệu, M4 hỏi đáp và tìm kiếm, M5 giám sát và tri thức, M6 nghiệp vụ văn phòng), mô hình hóa bằng use case ở mục 2.2.4 (phân rã chức năng và use case chi tiết ở Phụ lục A). Ba yêu cầu xuyên suốt là: câu trả lời phải dựa trên tài liệu đã duyệt, kèm trích dẫn tới tài liệu, phiên bản, mục và trang, không đủ căn cứ thì từ chối; mỗi người chỉ thấy tài liệu vai trò mình được đọc, kể cả trong câu trả lời của AI; đơn nghỉ đi tới đúng quản lý trực tiếp. Yêu cầu phi chức năng gồm bảo mật, an toàn AI, tin cậy, hiệu năng (trung vị thời gian trả lời không quá 5 giây, p95 không quá 10 giây) và triển khai bằng một lệnh; cách đáp ứng ở Bảng A.1.

## 1.5. Khảo sát các giải pháp hiện có

Các giải pháp hỏi đáp trên tài liệu doanh nghiệp hiện nay thuộc bốn hướng.

RAG truyền thống [1] cắt tài liệu thành đoạn, nhúng thành vector và đưa các đoạn gần câu hỏi nhất cho LLM sinh câu trả lời. Cách này đơn giản và là nền của hầu hết các hệ thống hiện có, nhưng chỉ dựa vào độ tương đồng ngữ nghĩa: hai phiên bản của cùng một quy định, hay một điều khoản đã bị sửa và văn bản sửa nó, đều trông “liên quan” như nhau, và đoạn cắt theo độ dài cố định có thể trộn hai điều khoản.

GraphRAG [2] và LightRAG bổ sung đồ thị tri thức. GraphRAG dùng LLM trích thực thể và quan hệ, gom đồ thị thành cộng đồng rồi tóm tắt sẵn, nhắm tới câu hỏi tổng quát; LightRAG truy xuất ở hai mức (thực thể và chủ đề) và cập nhật chỉ mục dần. Cả hai dựng đồ thị bằng LLM nên tốn chi phí, mỗi lần trích có thể khác nhau, và không mang tri thức về hiệu lực văn bản như bản nào đang được áp dụng.

Các nền tảng tri thức thương mại như Confluence với Rovo và Notion AI trả lời câu hỏi trên nội dung của chính nền tảng, chỉ dùng trang mà người hỏi có quyền xem và chỉ ra trang nguồn. Đổi lại, dữ liệu được xử lý trên đám mây của nhà cung cấp, và tài liệu phải nằm trong nền tảng đó.

Các nền tảng mã nguồn mở như Dify và AnythingLLM cho phép tự triển khai một trợ lý RAG trong mạng nội bộ: Dify có tìm kiếm lai vector và toàn văn kèm mô hình chấm lại, AnythingLLM tổ chức tài liệu theo không gian làm việc, có trích dẫn và phân quyền nhiều người dùng. Đây là bộ công cụ chung: phần hiểu cấu trúc văn bản pháp quy tiếng Việt, xác định bản đang hiệu lực hay quy trình duyệt tài liệu trước khi làm căn cứ, người dùng phải tự xây.

| Hướng | Điểm mạnh | Khoảng trống so với bài toán của đề tài |
| :--- | :--- | :--- |
| RAG truyền thống | Đơn giản, nhanh, dễ triển khai | Không phân biệt bản hiện hành với bản cũ; đoạn cắt cố định trộn điều khoản |
| GraphRAG, LightRAG | Đồ thị thực thể; trả lời câu hỏi tổng quát | Đồ thị do LLM dựng, tốn chi phí và khó kiểm tra; không xét hiệu lực văn bản |
| Confluence (Rovo), Notion AI | Theo quyền xem; có trang nguồn; tích hợp sẵn | Xử lý trên đám mây; chỉ nội dung trong nền tảng |
| Dify, AnythingLLM | Tự triển khai; tìm kiếm lai, chấm lại, trích dẫn | Công cụ chung, chưa có tri thức về văn bản pháp quy và quy trình duyệt |
| EAKWP | Chạy tại chỗ; trích dẫn tới trang; KB luật Cypher; duyệt trước khi nạp | Quy mô một máy; bộ đánh giá còn nhỏ (mục Kết luận) |

*Bảng 1.2. So sánh các hướng giải pháp.*

## 1.6. Giải pháp đề xuất và điểm mới

Giải pháp gồm bốn lớp (Hình 2.2): giao diện React 19; lớp nghiệp vụ gồm api-gateway và bốn dịch vụ Spring Boot (identity, document, assistant, workplace); lớp AI là ai-service (FastAPI) với pipeline tài liệu, mô hình nhúng E5-Small, cross-encoder, hybrid retrieval, KB đồ thị và Agent, LLM chọn theo độ mật của tài liệu; lớp lưu trữ gồm PostgreSQL, Redis, RabbitMQ, Qdrant và Neo4j, tất cả chạy bằng Docker Compose.

So với các hướng đã khảo sát ở mục 1.5, đề tài đi thêm ba bước:

- Tri thức và luật là dữ liệu trong cơ sở tri thức. Bản thể, luật giải quyết mâu thuẫn và luật của Agent được lưu trong Neo4j và suy diễn bằng truy vấn Cypher, không nằm rải rác trong mã chương trình. Cơ sở tri thức gộp tài liệu PDF nội bộ, trang web và tài liệu tải lên, xử lý trùng lặp, nhiều phiên bản, song ngữ, tên gọi khác nhau và mâu thuẫn dữ kiện.
- Câu trả lời phải có căn cứ. Hybrid retrieval vector và đồ thị, chấm lại bằng cross-encoder, rồi Agent dựa trên luật chọn chiến lược cho từng câu hỏi và từ chối khi bằng chứng không đạt ngưỡng. Pipeline chia đoạn theo cấu trúc Chương – Điều – Khoản thay vì theo độ dài cố định, nên đoạn trích không trộn hai điều khoản.
- Kiến trúc microservice sát với vận hành thực tế: mỗi dịch vụ một cơ sở dữ liệu, sự kiện qua RabbitMQ theo mẫu outbox, phần AI tách thành dịch vụ Python riêng; mọi lựa chọn mô hình và chính sách được kiểm chứng bằng số đo.

## 1.7. KẾT LUẬN

Chương 1 đã nêu bối cảnh, nguồn dữ liệu, bài toán, người dùng, yêu cầu và giải pháp đề xuất của EAKWP; Chương 2 phân tích và thiết kế chi tiết hệ thống đó.

<!-- PAGEBREAK -->

# CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG EAKWP THEO KIẾN TRÚC MICROSERVICE

Chương này phân tích yêu cầu và thiết kế EAKWP bằng UML. Trước hết chương xác định tác nhân, yêu cầu và kiến trúc microservice của hệ thống; tiếp đó mô hình hóa chức năng bằng biểu đồ use case; ba chức năng chính (Hỏi đáp có trích dẫn; Tải lên, nạp và duyệt tài liệu; Gửi và duyệt đơn nghỉ phép) được trình bày đủ từ kịch bản, biểu đồ lớp phân tích, trạng thái, lớp thiết kế chi tiết, hoạt động tới biểu đồ tuần tự và bảng truy vết tới mã nguồn, sau biểu đồ gói và biểu đồ lớp thực thể của toàn hệ thống; sau cùng là cơ sở dữ liệu và API. Hai chức năng chính còn lại, các biểu đồ của từng dịch vụ và bố cục giao diện được đặt ở Phụ lục A và B.

## 2.1. Vấn đề đặt ra và phạm vi giải quyết

EAKWP (Enterprise AI Knowledge Workspace Platform) là trợ lý tri thức nội bộ của doanh nghiệp. Nhân viên đặt câu hỏi bằng tiếng Việt; hệ thống trả lời dựa trên tài liệu của công ty và chỉ ra đúng đoạn, đúng trang làm căn cứ. Chương này phân tích yêu cầu và thiết kế hệ thống theo UML [7], xoay quanh sáu vấn đề ở Bảng 2.1.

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

Thứ hai, mỗi dịch vụ có cơ sở dữ liệu riêng (database per service) [3]. Bốn dịch vụ Java dùng bốn cơ sở dữ liệu `identity_db`, `document_db`, `assistant_db`, `workplace_db` trên cùng một máy chủ PostgreSQL; không dịch vụ nào đọc bảng của dịch vụ khác. Qdrant và Neo4j thuộc ai-service. Cần dữ liệu của dịch vụ khác thì gọi API hoặc giữ bản sao cập nhật bằng sự kiện.

Thứ ba, người dùng chỉ đi qua một cổng (API gateway) [3]. api-gateway chuyển yêu cầu tới đúng dịch vụ, kiểm tra tài khoản một lần ở cửa vào và gắn mã yêu cầu để truy vết.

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

Sự kiện được gửi theo mẫu transactional outbox [3]: sự kiện được ghi thành một dòng của bảng `outbox_events` trong cùng giao dịch với thay đổi nghiệp vụ; `OutboxRelay` mỗi giây đọc tối đa 100 dòng chưa gửi theo thứ tự tạo và chuyển lên RabbitMQ. Mỗi bên nhận ghi mã sự kiện vào bảng `processed_events` trong cùng giao dịch xử lý và bỏ qua sự kiện đã có (idempotent consumer). Bộ xử lý lỗi được thử lại 5 lần với khoảng chờ tăng gấp đôi từ 1 giây; vẫn lỗi thì thông điệp chuyển sang hàng `.dlq` của hàng đợi đó để xem lại.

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

# CHƯƠNG 3. HỌC SÂU CHO BIỂU DIỄN NGỮ NGHĨA VĂN BẢN TIẾNG VIỆT TRONG EAKWP

Chương này trình bày phần học sâu của EAKWP: hai mô hình biến câu hỏi và đoạn tài liệu tiếng Việt thành vector để tìm đúng đoạn chứa câu trả lời. Chương nêu cơ sở lý thuyết (Transformer, bi-encoder, học tương phản, cross-encoder), kiến trúc mô hình trong hệ thống, rồi chọn mô hình nhúng và mô hình chấm lại bằng thực nghiệm trên tài liệu thật khi chỉ có CPU, và cho biết kết quả được tích hợp vào hệ thống thế nào.

## 3.1. Vấn đề đặt ra và phạm vi giải quyết

EAKWP chỉ trả lời đúng khi tìm đúng đoạn chứa câu trả lời. Việc tìm này do hai mô hình học sâu đảm nhận: mô hình nhúng (bi-encoder, gọi là mô hình A) chọn ứng viên, mô hình chấm lại (cross-encoder, gọi là mô hình B) sắp xếp lại các ứng viên đó. Chương giải quyết bốn vấn đề ở Bảng 3.1.

| Mã | Vấn đề | Cách giải quyết |
| :--- | :--- | :--- |
| V1 | Chọn mô hình nhúng nào cho tiếng Việt khi chỉ có CPU | So sánh bốn mô hình trên cùng 321 đoạn và 18 câu hỏi có nhãn (mục 3.5) |
| V2 | Một bi-encoder chưa đủ chính xác: đoạn nhiễu có cosine cao hơn đoạn đúng | Ghép thêm cross-encoder thành mô hình AB, đo trên cả bốn mô hình A (mục 3.5.2) |
| V3 | Văn bản quét mất dấu: nên bỏ dấu hay giữ dấu khi nhúng | Đo hai cách tiền xử lý (mục 3.5.3) |
| V4 | Tự huấn luyện hay dùng mô hình có sẵn | Không có đủ cặp câu hỏi – đoạn để tinh chỉnh; dùng trọng số có sẵn, chọn bằng thực nghiệm (phần Kết luận và hướng phát triển) |

*Bảng 3.1. Bốn vấn đề của chương.*

## 3.2. Cơ sở lý thuyết

### 3.2.1. Từ vector thưa đến biểu diễn học được

Mô hình không gian vector cổ điển như TF-IDF hay BM25 biểu diễn văn bản bằng vector thưa, mỗi chiều là một từ. Với cách biểu diễn này, “nghỉ phép” và “số ngày nghỉ hằng năm” gần như trực giao dù cùng nghĩa. Học sâu ánh xạ văn bản vào vector đặc $f_\theta(x) \in \mathbb{R}^m$ sao cho các câu cùng nghĩa nằm gần nhau. Một tầng mạng có dạng $h^{(l)} = \sigma(W^{(l)} h^{(l-1)} + b^{(l)})$; tham số $\theta$ được học bằng cách cực tiểu hàm mất mát qua lan truyền ngược với bộ tối ưu Adam.

### 3.2.2. Transformer encoder

Transformer [4] thay mạng hồi quy bằng cơ chế tự chú ý (self-attention): mỗi token nhìn trực tiếp mọi token khác và các phép tính chạy song song. Với ma trận $X \in \mathbb{R}^{n \times d}$ gồm vector của $n$ token, ba ma trận truy vấn, khóa và giá trị được tính theo Công thức 3.1, trong đó $W_Q, W_K, W_V$ là tham số học được.

> Công thức 3.1. $Q = XW_Q, \quad K = XW_K, \quad V = XW_V$

Phép chú ý tính trọng số giữa mọi cặp token rồi lấy tổng có trọng số của các vector giá trị; $d_k$ là số chiều của vector khóa:

> Công thức 3.2. $\text{Attention}(Q, K, V) = \text{softmax}\left(\dfrac{QK^{T}}{\sqrt{d_k}}\right)V$

Multi-head attention chạy $h$ phép chú ý song song rồi nối kết quả lại. Mỗi khối encoder gồm một tầng multi-head attention và một mạng truyền thẳng (FFN), mỗi tầng có kết nối tắt và chuẩn hóa LayerNorm (LN):

> Công thức 3.3. $h' = \text{LN}\big(h + \text{MultiHead}(h)\big)$

> Công thức 3.4. $h'' = \text{LN}\big(h' + \text{FFN}(h')\big)$

Độ phức tạp của phép chú ý là $O(n^2 d)$ theo số token $n$; vì vậy tài liệu được chia thành đoạn khoảng 1.200 ký tự (xấp xỉ 300 token), nằm trong giới hạn 512 token của các mô hình dùng ở đây. EAKWP dùng kiến trúc chỉ có encoder, theo cách tiền huấn luyện của BERT, cho việc nhúng và chấm lại; còn kiến trúc chỉ có decoder (LLM gọi qua API) dùng để viết câu trả lời.

### 3.2.3. Bi-encoder và học tương phản

Bi-encoder [5] mã hóa độc lập câu hỏi và đoạn bằng cùng một encoder, $e_q = f_\theta(q)$, $e_d = f_\theta(d)$, rồi so sánh bằng cosine trên vector đã chuẩn hóa L2. Vector của mọi đoạn được tính trước và lưu trong Qdrant.

![Kiến trúc bi-encoder](assets/vp/H3_1_bi_encoder.png)

*Hình 3.1. Kiến trúc bi-encoder.*

Mô hình được huấn luyện bằng hàm mất mát tương phản InfoNCE (Công thức 3.5): trong một lô gồm $N$ cặp câu hỏi – đoạn đúng $(q_i, d_i^+)$, với câu hỏi $q_i$ thì đoạn $d_i^+$ là lớp mục tiêu, còn đoạn đúng của $N-1$ câu hỏi khác trong lô là mẫu âm; $\tau$ là hệ số nhiệt độ. Họ mô hình E5 dùng đúng hàm mất mát này, tiền huấn luyện trên các cặp văn bản thu thập từ web rồi tinh chỉnh trên dữ liệu có nhãn [9].

> Công thức 3.5. $\mathcal{L} = -\dfrac{1}{N}\sum_{i=1}^{N}\log\dfrac{\exp\big(\cos(e_{q_i}, e_{d_i^+})/\tau\big)}{\sum_{j=1}^{N}\exp\big(\cos(e_{q_i}, e_{d_j^+})/\tau\big)}$

### 3.2.4. Cross-encoder

Cross-encoder nhận đồng thời câu hỏi và đoạn dưới dạng `[CLS] q [SEP] d` và cho ra một điểm liên quan $s(q,d) = W \cdot f_\theta([q; d]) + b$. Vì thấy được tương tác giữa từng từ của hai bên nên mô hình này chính xác hơn bi-encoder, nhưng phải chạy cho từng cặp và không tính trước được. Do đó truy xuất thường được tổ chức thành hai tầng: bi-encoder lấy nhiều ứng viên một cách nhanh chóng, cross-encoder chấm lại vài chục ứng viên đầu, chậm hơn nhưng chính xác hơn.

## 3.3. Kiến trúc mô hình và các tầng xử lý trong EAKWP

Hai mô hình được chọn ở mục 3.5 có cấu trúc tầng như Bảng 3.2. Mô hình nhúng là bản đa ngữ của E5 [9], dùng bộ tách từ SentencePiece và từ vựng của XLM-R; mô hình chấm lại là MiniLM tinh chỉnh trên mMARCO, bản đa ngữ của tập MS MARCO [10].

| Tầng | Mô hình nhúng `intfloat/multilingual-e5-small` | Mô hình chấm lại `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` |
| :--- | :--- | :--- |
| Đầu vào | `query: <câu hỏi>` hoặc `passage: <đoạn>`, tối đa 512 token | `[CLS] câu hỏi [SEP] đoạn (≤ 800 ký tự)` |
| Tách từ | SentencePiece của XLM-R, 250k từ vựng | SentencePiece đa ngữ |
| Nhúng token | 384 chiều + vị trí | 384 chiều + vị trí |
| Encoder | 12 khối Transformer, 12 đầu chú ý, FFN 1.536 | 12 khối, 12 đầu, FFN 1.536 |
| Gộp | Trung bình các token (mean pooling), chuẩn hóa L2 | Vector `[CLS]` |
| Đầu ra | Vector 384 chiều, so bằng cosine | Một số thực (logit liên quan) |
| Tham số | ~118 triệu | ~118 triệu |

*Bảng 3.2. Kiến trúc tầng của hai mô hình dùng trong EAKWP.*

Trước khi nhúng, câu hỏi được gắn tiền tố `query:`, đoạn văn gắn tiền tố `passage:`, và văn bản giữ nguyên dấu tiếng Việt (mục 3.5.3). Bước chấm lại xét tối đa 10 đoạn đầu, mỗi đoạn cắt còn 800 ký tự. Điểm của cross-encoder còn được dùng làm cổng bằng chứng: đoạn có điểm dưới −1,5 không được dùng để trả lời (mục 4.3.2).

Hai bước này nằm trong hai lớp của ai-service. `EmbeddingService` gắn tiền tố, giữ dấu rồi gọi mô hình nhúng (Hình 3.2); `RerankerService` ghép câu hỏi với 800 ký tự đầu của từng đoạn, chấm cả cặp và sắp lại theo điểm (Hình 3.3).

```src
ai-service/app/embedding_service.py:58-75 | def _prepare(self, text: str, prefix: st
```

*Hình 3.2. Nhúng câu hỏi với tiền tố `query:`.*

```src
ai-service/app/reranker_service.py:57-66 | def rerank(self, query: str, hits: List[
```

*Hình 3.3. Chấm lại bằng cross-encoder.*

## 3.4. Thiết kế thực nghiệm

| Thành phần | Mô tả |
| :--- | :--- |
| Dữ liệu | 321 đoạn của 7 tài liệu thật đã tải lên (Điều lệ, Quy chế hoạt động HĐQT, Thỏa ước lao động tập thể, Chính sách an ninh thông tin, ...), qua cùng pipeline chia đoạn của Chương 4; có trang quét bằng OCR |
| Câu hỏi | 18 câu, mỗi câu được gán tay một hoặc nhiều đoạn chứa đáp án |
| Mô hình A | MiniLM-L12 đa ngữ (384 chiều), BKAI Vietnamese bi-encoder dựa trên PhoBERT [11] (768), Multilingual-E5-Small (384), Multilingual-E5-Base (768) |
| Mô hình B | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, chấm lại 20 đoạn đầu của A |
| Chỉ số | MRR, Recall@1, @3, @10, thời gian mỗi câu |
| Môi trường | Docker, CPU, cùng thư viện; chỉ đổi mô hình |

*Bảng 3.3. Thiết kế thực nghiệm chọn mô hình.*

Thực nghiệm chạy bằng script `scripts/21_benchmark_models_ab.py`; kết quả ghi vào `data/eval/results/models_ab.json`. Với mỗi câu hỏi, mô hình A xếp toàn bộ 321 đoạn theo cosine; mô hình AB đưa 20 đoạn đầu của A cho cross-encoder chấm lại; thời gian của hai giai đoạn được đo riêng (Hình 3.4).

```src
ai-service/scripts/21_benchmark_models_ab.py:76-93 | ranks_a, ranks_ab, ms_a, ms_ab = [], [],
```

*Hình 3.4. Vòng đo mô hình A và AB cho mỗi câu hỏi.*

Hai chỉ số Recall@k và MRR được tính theo Công thức 3.6 và 3.7, trong đó $Q$ là tập câu hỏi, $\text{rank}_i$ là hạng của đoạn đúng đầu tiên với câu hỏi thứ $i$, và $1/\text{rank}_i = 0$ khi không tìm thấy đoạn đúng.

> Công thức 3.6. $\text{Recall@}k = \dfrac{1}{|Q|}\sum_{i=1}^{|Q|} \mathbb{1}\left[\text{rank}_i \le k\right]$

> Công thức 3.7. $\text{MRR} = \dfrac{1}{|Q|}\sum_{i=1}^{|Q|} \dfrac{1}{\text{rank}_i}$

MRR là chỉ số chính: đáp án ở hạng 1 được 1 điểm, ở hạng 2 được 0,5. Mọi mô hình được đo bằng cùng một hàm cosine và cùng cách xác định hạng.

## 3.5. Kết quả và phân tích

### 3.5.1. So sánh bốn mô hình nhúng (mô hình A)

| Mô hình A | Chiều | Tham số | MRR | R@1 | R@3 | R@10 | Truy vấn (ms) | Nhúng (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MiniLM-L12 (đa ngữ) | 384 | 118 M | 0,556 | 0,389 | 0,722 | 0,778 | 67 | 15,9 |
| BKAI Vietnamese bi-encoder | 768 | 135 M | 0,631 | 0,500 | 0,778 | 0,833 | 138 | 86,8 |
| Multilingual-E5-Small | 384 | 118 M | 0,806 | 0,722 | 0,889 | 1,000 | 59 | 38,0 |
| Multilingual-E5-Base | 768 | 278 M | 0,787 | 0,722 | 0,833 | 0,944 | 152 | 118,9 |

*Bảng 3.4. So sánh bốn mô hình nhúng.*

Trong Bảng 3.4, R@k là Recall@k; cột Truy vấn là thời gian cho mỗi câu, cột Nhúng là thời gian nhúng cả 321 đoạn; đo trên 321 đoạn và 18 câu hỏi.

Hình 3.5 đặt chất lượng cạnh chi phí của bốn mô hình, vẽ từ `models_ab.json`.

![Chất lượng và thời gian truy vấn của bốn mô hình nhúng](assets/charts/H3_chon_mo_hinh.png)

*Hình 3.5. Recall@k và thời gian truy vấn của bốn mô hình.*

E5-Small dẫn đầu mọi chỉ số chất lượng và nhanh nhất khi truy vấn; Recall@10 = 1 nên đáp án luôn nằm trong 10 ứng viên đưa sang bước chấm lại. Chênh lệch với E5-Base (0,019 MRR) nhỏ hơn mức một câu đổi hạng, nên chi phí quyết định lựa chọn: trọng số khoảng 0,5 GB so với 1,1 GB, truy vấn 59 so với 152 ms, vector 384 chiều chiếm một nửa dung lượng Qdrant so với 768 chiều. Điểm của BKAI có thể thấp hơn khả năng thật vì mô hình dựa trên PhoBERT cần văn bản đã tách từ, còn thí nghiệm đưa văn bản thô như với các mô hình khác.

### 3.5.2. Cải tiến A thành AB bằng cross-encoder

| Mô hình A | MRR (A → AB) | Recall@1 (A → AB) | Recall@3 (A → AB) | ms/câu (A → AB) |
| :--- | :---: | :---: | :---: | :---: |
| MiniLM-L12 | 0,556 → 0,713 | 0,389 → 0,611 | 0,722 → 0,778 | 67 → 1.995 |
| BKAI | 0,631 → 0,732 | 0,500 → 0,611 | 0,778 → 0,778 | 138 → 2.163 |
| E5-Small | 0,806 → 0,829 | 0,722 → 0,722 | 0,889 → 0,944 | 59 → 1.926 |
| E5-Base | 0,787 → 0,770 | 0,722 → 0,667 | 0,833 → 0,778 | 152 → 2.156 |

*Bảng 3.5. So sánh mô hình A và mô hình AB.*

Mô hình B cải thiện mạnh các mô hình A yếu (MiniLM tăng 0,157 MRR, BKAI tăng 0,100) và kéo chúng lên gần nhau (Hình 3.6). Với E5-Small, B chỉ thêm 0,023 MRR, dưới mức một câu đổi hạng (~0,03), nên chưa chứng minh được B xếp hạng tốt hơn; với E5-Base, MRR còn giảm từ 0,787 xuống 0,770. Hệ thống giữ B vì cần một điểm dùng chung cho mọi câu hỏi để quyết định trả lời hay từ chối: cosine chỉ so được các đoạn trong cùng một câu hỏi, còn điểm của B chấm trên cặp câu hỏi – đoạn nên làm được cổng bằng chứng (mục 4.3.2). Cái giá là độ trễ tăng khoảng 30 lần, nên hệ thống chỉ chấm 10 đoạn, cắt 800 ký tự và nhớ điểm đã chấm.

![MRR của mô hình A và AB](assets/charts/H3_mrr_a_ab.png)

*Hình 3.6. MRR trước và sau khi chấm lại.*

### 3.5.3. Bỏ dấu hay giữ dấu khi nhúng

| Tiền xử lý (E5-Small, 321 đoạn, 18 câu) | MRR | Recall@1 | Recall@3 | Recall@10 |
| :--- | ---: | ---: | ---: | ---: |
| Bỏ dấu trước khi nhúng | 0,169 | 0,056 | 0,222 | 0,389 |
| Giữ dấu | 0,806 | 0,722 | 0,889 | 1,000 |

*Bảng 3.6. Ảnh hưởng của việc bỏ dấu tiếng Việt.*

Bỏ dấu làm MRR giảm từ 0,806 xuống 0,169: “Hội đồng” và “hội đông”, “cổ phần” và “có phần” trở thành cùng một chuỗi, trong khi E5 được huấn luyện trên văn bản có dấu. Hệ thống giữ dấu khi nhúng; lỗi dấu do OCR được sửa ở bước đọc tài liệu (mục 5.4.2).

### 3.5.4. Một câu hỏi trên kho tài liệu đang chạy

Bảng 3.7 là năm đoạn đầu của câu “Nhiệm kỳ của thành viên Hội đồng Quản trị là bao lâu?” trên kho đang chạy (đo ngày 05/12/2026), trước và sau bước chấm lại, lấy bằng chính `VectorRetriever.search` và `RerankerService.rerank` của ai-service. Ở hệ thống, điểm xếp hạng giai đoạn 1 là cosine cộng điểm khớp từ khóa có trọng số, nên thứ tự không trùng hẳn với cosine.

Đoạn chứa đáp án có cosine cao nhất (0,909) nhưng chỉ đứng thứ năm vì ít từ khóa trùng hơn các đoạn khác; cross-encoder đọc cả cặp câu hỏi – đoạn, đưa nó lên đầu với điểm 6,20, còn mọi đoạn khác đều dưới 0. Đoạn thứ năm (−2,15) dưới ngưỡng −1,5 nên không được dùng làm bằng chứng. Với câu ngoài phạm vi “Cách làm bánh pizza hải sản phô mai?”, điểm cao nhất sau chấm lại chỉ là −4,95, nên hệ thống từ chối trả lời.

| Hạng | Giai đoạn 1: đoạn | Cosine | Sau chấm lại: đoạn (hạng cũ) | Điểm cross-encoder |
| ---: | :--- | ---: | :--- | ---: |
| 1 | Luật Doanh nghiệp 2020, Điều 155 (tiêu chuẩn thành viên HĐQT) | 0,874 | Luật Doanh nghiệp 2020, Điều 154 (nhiệm kỳ và số lượng thành viên HĐQT) (5) | 6,20 |
| 2 | Quy chế hoạt động HĐQT, Điều 14 (phê duyệt hợp đồng) | 0,873 | Luật Doanh nghiệp 2020, Điều 155 (1) | −0,23 |
| 3 | Luật Doanh nghiệp 2020, Điều 55 (Hội đồng thành viên) | 0,848 | Luật Doanh nghiệp 2020, Điều 162 (Giám đốc, Tổng giám đốc) (10) | −0,32 |
| 4 | Nghị định 155/2020, Điều 109 (niêm yết cổ phiếu) | 0,839 | Quy chế hoạt động HĐQT, Điều 16 (cuộc họp HĐQT) (6) | −1,15 |
| 5 | Luật Doanh nghiệp 2020, Điều 154 (nhiệm kỳ và số lượng thành viên HĐQT) | 0,909 | Quy chế hoạt động HĐQT, Điều 16, phần tiếp (8) | −2,15 |

*Bảng 3.7. Năm đoạn đầu trước và sau chấm lại.*

## 3.6. Tích hợp vào hệ thống

Vector 384 chiều được lưu trong Qdrant và đo bằng cosine trên chỉ mục HNSW; payload mang quyền đọc và nhãn để lọc ngay trong truy vấn (Bảng B.5, Phụ lục B.5). Cùng vector đó được ghi vào thuộc tính `Chunk.embedding` của Neo4j.

## 3.7. KẾT LUẬN

Với V1, thực nghiệm trên 321 đoạn thật và 18 câu hỏi có nhãn cho thấy Multilingual-E5-Small là mô hình nhúng tốt nhất (MRR 0,806, Recall@10 = 1; Bảng 3.4). Với V2, cross-encoder nâng mạnh các mô hình nhúng yếu; với E5-Small, mức tăng (0,806 lên 0,829) nằm trong sai số, giá trị chính là điểm làm cổng bằng chứng. Với V3, giữ dấu khi nhúng là bắt buộc: bỏ dấu làm MRR giảm còn 0,169. Với V4, mô hình có sẵn được chọn bằng thực nghiệm; tinh chỉnh là hướng phát triển.

<!-- PAGEBREAK -->

# CHƯƠNG 4. CƠ SỞ TRI THỨC ĐỒ THỊ VÀ GRAPHRAG

Chương này trình bày cơ sở tri thức (KB) của EAKWP và cách nó được nối với RAG. Chương đi từ pipeline biến tài liệu thành đoạn trích dẫn được và luồng hybrid retrieval, tới mô hình đồ thị ba tầng trong Neo4j, bản thể và luật suy diễn viết bằng Cypher, các vấn đề khi gộp nhiều nguồn (trùng lặp, phiên bản, tên gọi khác nhau, mâu thuẫn, văn bản sửa đổi) và cách giải quyết, rồi kết thúc bằng cơ chế cập nhật và đánh giá KB trên dữ liệu thật. Mã nguồn chi tiết và các đồ thị minh họa thêm ở Phụ lục C.

## 4.1. Vấn đề đặt ra và phạm vi giải quyết

Để hỏi đáp có căn cứ, tri thức trong 35 tệp PDF (Điều lệ, các phụ lục sửa đổi, quy chế, quy trình, nội quy và thỏa ước lao động của một công ty đại chúng, lấy từ tài liệu công bố công khai và dùng cho mục đích học tập, đóng vai tài liệu nội bộ), 10 trang web công khai và các tài liệu người dùng tải lên phải được tổ chức thành một cơ sở tri thức (knowledge base, KB) có cấu trúc, truy vết được nguồn, cập nhật được và nối được vào luồng sinh câu trả lời có tăng cường truy xuất (RAG) [1]. Chương trả lời bảy câu hỏi ở Bảng 4.1.

| Mã | Câu hỏi | Mục |
| :--- | :--- | :--- |
| T1 | Biến PDF quét, văn bản pháp quy Chương/Điều/Khoản thành đoạn có ngữ cảnh và trích dẫn được thế nào? | 4.3.1 |
| T2 | KB biểu diễn dưới dạng nào, tri thức miền và luật viết ở đâu, KB lưu ở đâu? | 4.4 |
| T3 | KB khai thác từ đâu, gộp nhiều nguồn gặp vấn đề gì: trùng lặp, phiên bản, văn bản sửa đổi một phần, song ngữ, nhiễu OCR, tên gọi khác nhau, mâu thuẫn? | 4.4, 4.5 |
| T4 | Phép trích xuất nào đáng tin hơn; hai tên gần giống có phải một thực thể? | 4.5 |
| T5 | KB nối với RAG thế nào? | 4.3.2, 4.6 |
| T6 | Tài liệu thêm, sửa, xóa thì KB cập nhật ra sao? | 4.7.1 |
| T7 | Đánh giá KB bằng chỉ số gì? | 4.7.2 |

*Bảng 4.1. Bảy câu hỏi của chương.*

Thực thể và quan hệ được trích xuất theo luật với độ tin cậy đo được; suy diễn là các truy vấn Cypher đọc luật được lưu trong KB.

## 4.2. Đồ thị tri thức và GraphRAG

### 4.2.1. Từ dữ liệu đến tri thức

Một tệp PDF là dữ liệu; chuỗi ký tự, số trang và tọa độ dòng bóc tách từ tệp là thông tin; thông tin thành tri thức khi được tổ chức theo cấu trúc (Chương, Điều, trang), gắn ngữ nghĩa (đây là quyền hạn của ai) và truy vết được (nguồn nào, phiên bản nào). Ví dụ: “Chủ tịch HĐQT có quyền triệu tập họp HĐQT — Điều 39, Chương VII, trang 12, Điều lệ 2026, đang hiệu lực”.

![Các lớp biểu diễn tri thức của EAKWP](assets/vp/H4_1_nam_lop_tri_thuc.png)

*Hình 4.1. Năm lớp biểu diễn tri thức.*

| Lớp | Nội dung | Kho lưu |
| :--- | :--- | :--- |
| L0 Bản gốc | Tệp, hash, phiên bản | Kho tệp, PostgreSQL |
| L1 Cấu trúc | Chương, Điều, Khoản, trang | `section_path`, `page_start`, `page_end` |
| L2 Ngữ nghĩa | Đoạn và vector 384 chiều | Qdrant, `Chunk.embedding` trong Neo4j |
| L3 Quan hệ | Thực thể, quan hệ, dữ kiện, bản thể, luật | Neo4j (KB1, KB2, KB) |
| L4 Thủ tục | Chọn bằng chứng, trích dẫn, từ chối | Chính sách trả lời và Agent (Chương 5) |

*Bảng 4.2. Năm lớp tri thức và nơi lưu.*

### 4.2.2. RAG và đồ thị tri thức

RAG bổ sung cho LLM các đoạn văn bản truy xuất được, để câu trả lời dựa trên tài liệu thay vì trí nhớ của mô hình [1]. Kho vector trả lời tốt câu hỏi “đoạn nào nói về X”, nhưng yếu ở bốn loại yêu cầu của văn bản quản trị: quan hệ giữa điều khoản (“Điều 27 dẫn chiếu điều nào”), thực thể xuyên tài liệu (“tài liệu nào quy định về Ủy ban Kiểm toán”), phiên bản (“vốn điều lệ hiện hành là bao nhiêu”) và nguồn gốc (“thông tin từ văn bản chính thức hay trang web”). Đồ thị tri thức biểu diễn thực thể và quan hệ một cách tường minh [6], nên GraphRAG [2] kết hợp hai đường: vector tìm đoạn giống câu hỏi, đồ thị tìm đoạn có cùng thực thể, cùng quan hệ và biết đoạn nào còn hiệu lực. Trong EAKWP, cả hai đường đổ vào cùng một cổng bằng chứng trước khi gọi LLM.

## 4.3. Pipeline tài liệu và hybrid retrieval

### 4.3.1. Pipeline từ tài liệu đến đoạn trích dẫn được

![Pipeline xây dựng cơ sở tri thức](assets/vp/H4_2_pipeline_xay_kb.png)

*Hình 4.2. Pipeline sáu tầng xử lý tài liệu.*

Sáu tầng là cách chia theo chức năng xử lý trong ai-service; năm bước của nhiệm vụ nạp ở Phụ lục A.4 là cách chia theo trạng thái lưu trong document-service. Bước đọc tệp gồm tầng thu nhận và tầng phân tích cấu trúc; bước chia đoạn ứng với tầng phân đoạn; bước lưu `document_chunks` ghi cả metadata của tầng làm giàu; bước ghi kho vector và đồ thị gồm tầng nhúng và tầng lập chỉ mục; bước cuối đánh dấu `INGESTED`.

| Tầng | Cơ chế chính |
| :--- | :--- |
| Thu nhận | PDF có lớp chữ được đọc bằng PyMuPDF; trang quét được render 300 DPI rồi nhận dạng bằng Tesseract OCR với dữ liệu tiếng Việt; cả hai nhánh lấy tọa độ từng từ để tô sáng; font TCVN3/VNI được chuyển sang Unicode; lỗi dấu sau OCR được sửa theo cụm. DOCX, XLSX, Markdown, HTML, TXT được đọc theo cấu trúc có sẵn |
| Cấu trúc | Loại header, footer lặp lại; nối dòng bị ngắt; loại mục lục; nhận tiêu đề Phần, Chương, Mục, Điều và mục con song ngữ; dựng đường dẫn mục `section_path` |
| Phân đoạn | Gom theo `section_path`; quá 1.200 ký tự thì cắt theo đoạn văn, rồi theo câu, cuối cùng theo ký tự với chồng lấn 200; bỏ đoạn dưới 50 ký tự |
| Metadata | Mã tài liệu, mã phiên bản, trang, đường dẫn mục, quyền đọc, nhãn quản trị, định dạng tệp |
| Nhúng | Multilingual-E5-Small 384 chiều, giữ dấu (Chương 3) |
| Chỉ mục | Qdrant; nút `Chunk` trong Neo4j với cùng `chunk_id`, chỉ mục toàn văn có gấp dấu và chỉ mục vector |

*Bảng 4.3. Các tầng của pipeline và cơ chế.*

Phân đoạn theo cấu trúc được so sánh với cách cắt cố định trên cùng bản Điều lệ (Bảng 4.4).

| Phương pháp | Số đoạn | Đoạn trộn hai mục | Kết thúc giữa câu |
| :--- | ---: | ---: | ---: |
| Theo cấu trúc | 152 | 0 (0%) | 11 (7,2%) |
| Cố định 1.200/200 | 112 | 36 (32,1%) | 110 (98,2%) |
| Cố định 1.000/200 | 140 | 42 (30,0%) | 130 (92,9%) |
| Cố định 1.500/200 | 86 | 35 (40,7%) | 76 (88,4%) |

*Bảng 4.4. Phân đoạn theo cấu trúc so với cắt cố định.*

Cắt cố định cho ít đoạn hơn nhưng khoảng một phần ba số đoạn trộn hai điều khoản, khiến LLM dễ trích sai điều. Phân đoạn theo cấu trúc tốn thêm 36% số vector nhưng không đoạn nào trộn mục, và mỗi trích dẫn truy ngược được tới phiên bản, trang và vị trí trên tệp gốc.

Hình 4.3 (chụp ngày 05/12/2026) lần theo một trích dẫn thật về tệp gốc. Với câu hỏi “Hội đồng Quản trị gồm bao nhiêu thành viên?” (Hình 6.3), trích dẫn số 1 trỏ tới Quy chế hoạt động Hội đồng Quản trị do người dùng tải lên, trang 5 (b). Trang này là bản quét (a); sau OCR và phân đoạn theo cấu trúc, Điều 6 thành một đoạn mang đường dẫn mục Chương II → Điều 6 và các thực thể được nhận ra trong đoạn (c). Cùng mã đoạn `doc-1cb5c2d8-…-v1-c11` có trong bảng `document_chunks` của PostgreSQL (kèm tọa độ các dòng cần tô sáng, ghép từ tọa độ từng từ do OCR trả về), trong Qdrant và trong Neo4j, nên bấm trích dẫn là mở đúng trang của tệp. Tệp này cũng có trong KB1, nhưng bản KB1 được đánh dấu là trùng với bản tải lên (mục 4.5.2) nên chỉ được trích một lần.

![Từ trang PDF đến trích dẫn](assets/du_lieu/trang_doan_trich_dan.png)

*Hình 4.3. Từ trang PDF đến đoạn và trích dẫn.*

### 4.3.2. Hybrid retrieval và chọn bằng chứng

Luồng hybrid retrieval (truy xuất kết hợp vector và đồ thị) gồm năm bước (Hình 4.4).

1. Lấy ứng viên vector từ Qdrant, lọc quyền và nhãn ngay trong truy vấn; chỉ dùng đoạn của tài liệu đã được duyệt.
2. Lấy ứng viên đồ thị: từ thực thể trong câu hỏi, tìm toàn văn có gấp dấu, tìm vector trên các nút `Chunk`, và mở rộng từ các đoạn vector tốt nhất theo cạnh dẫn chiếu và thực thể chung. PDF của KB1 và trang web của KB2 chỉ có trong Neo4j.
3. Trộn hai danh sách bằng Reciprocal Rank Fusion (RRF); sau đó chấm lại 10 ứng viên đầu bằng cross-encoder.
4. Chọn bằng chứng: mỗi đoạn được cắt thành các cửa sổ 1–4 câu; mỗi cửa sổ phải đúng dạng thông tin câu hỏi cần (Bảng 4.5) và qua cổng điểm (Bảng 4.6).
5. Sinh và kiểm định: tối đa 5 đoạn được rào trong thẻ `<tai_lieu>` gửi cho LLM; một lời gọi thứ hai kiểm định câu trả lời với đoạn trích. Không có LLM thì hệ thống trả trích đoạn nguyên văn; không có bằng chứng thì từ chối.

| Dạng | Khi câu hỏi có | Cửa sổ phải có |
| :--- | :--- | :--- |
| `article` | “Điều N” | Đúng Điều N, kể cả lỗi OCR như “Điều l3” |
| `count` | “bao nhiêu” + danh từ, “mấy” + đơn vị | Số đứng ngay trước danh từ, hoặc “số lượng … là N” |
| `time` | “bao lâu”, “khi nào”, “thời hạn” | Số + đơn vị đúng câu hỏi gần từ neo |
| `ratio` | “tỷ lệ”, “%” | Con số % gần hành động liên quan |
| `yesno` | “có … không”, “được phép” | Động từ quy phạm (“phải”, “không được”) gần chủ thể |
| `who` | “ai”, “người nào” | Chức danh gần hành động (ký, quyết định, bổ nhiệm) |
| `anchor` | Mốc ngày “10/6/2015” | Đúng mốc đó |
| `heading` | Tên của một mục | Mục có tiêu đề chứa mọi từ của tiêu đề được hỏi |
| `default` | Câu hỏi mở | Độ phủ từ ≥ 0,3 và có từ ≥ 4 chữ, hoặc trùng ≥ 2 cụm hai âm tiết |

*Bảng 4.5. Dạng câu trả lời được kiểm tra trước khi chấm điểm.*

| Cổng (điểm cross-encoder) | Áp dụng cho |
| :--- | :--- |
| −1,5 | Mặc định |
| −4,0 | Bằng chứng cấu trúc: đúng mốc ngày, đúng Điều được hỏi, đúng mục được nêu tên |
| −1,0 | Câu trả lời chỉ dựa trên tài liệu tham khảo bên ngoài |
| −5,0 | Khi các cổng trên từ chối nhưng có LLM; chỉ giữ câu trả lời nếu bộ kiểm định xác nhận |

*Bảng 4.6. Các cổng bằng chứng.*

Đi cùng các cổng là hai luật ưu tiên: nếu trong ba ứng viên đầu có đoạn nội bộ qua cổng thì đoạn tham khảo bên ngoài không được dùng; câu hỏi “Theo Quy chế X, …” chỉ tìm trong Quy chế X. Ví dụ với câu “Công ty có bao nhiêu thành viên HĐQT?”, đoạn “cổ đông sở hữu 10% … ủy quyền tối đa 03 người đại diện” có nhiều từ khóa nhưng không có số đứng trước “thành viên” nên bị loại; đoạn “HĐQT có từ 03 đến 11 thành viên” đúng dạng `count` và được chọn.

![Pipeline hybrid retrieval nhiều tầng](assets/vp/H4_4_truy_xuat_lai.png)

*Hình 4.4. Luồng hybrid retrieval.*

## 4.4. Cơ sở tri thức trên Neo4j viết bằng Cypher

Tri thức miền, luật và phép suy diễn được viết bằng ngôn ngữ truy vấn Cypher và trở thành nút trong Neo4j; phần Python đọc văn bản (OCR, biểu thức chính quy, chia đoạn) và đo đạc (độ chồng lấp, số tiền). Mã Cypher của KB chia thành mười tệp, từ `00_ontology` (bản thể) tới `09_inference` (suy diễn); nội dung từng tệp ở Bảng C.1 (Phụ lục C.2).

### 4.4.1. Kiến trúc và nguồn khai thác

![Kiến trúc KB1, KB2 và KB hợp nhất](assets/vp/H4_2_kien_truc_kb.png)

*Hình 4.5. Kiến trúc KB1, KB2 và KB hợp nhất.*

KB1 gồm 35 PDF nghiệp vụ (3 bản Điều lệ, 22 phụ lục sửa đổi 2012–2024, 3 tài liệu nhân sự, 7 quy chế và quy trình; 395 trang). KB2 gồm 10 trang web chính thức của doanh nghiệp (giới thiệu, quan hệ cổ đông, công bố thông tin, báo cáo thường niên, tài chính, phát triển bền vững). Tài liệu người dùng tải lên và đã được duyệt được đồng bộ vào KB khi nạp. KB hợp nhất gom tất cả dưới một nút `KnowledgeBase` bằng các cạnh `HAS_DOCUMENT`, không sao chép dữ liệu.

KB1 và KB2 không phải hai cơ sở dữ liệu riêng mà là hai phân vùng logic theo nguồn trong cùng một Neo4j; truy xuất luôn chạy trên KB hợp nhất. Ranh giới nguồn được giữ vì bốn lý do: độ tin cậy khác nhau (PDF nội bộ 1,0, web công khai 0,6 vì có thể lỗi thời; nút `SourceType`, Bảng 4.8); cách nạp khác nhau, nên mỗi nguồn được nạp lại riêng; trích dẫn khác nhau (đoạn KB2 mở trang web gốc, đoạn tải lên mở PDF có tô vàng); và các vấn đề ở mục 4.5 chỉ phát hiện được khi biết tài liệu đến từ nguồn nào, ví dụ Điều lệ 2021 có ở cả KB1 lẫn tài liệu tải lên, vốn điều lệ trên web khác Điều lệ 2026.

Trong Neo4j Browser, toàn cảnh ba KB gồm 3 nút `KnowledgeBase`, 52 nút `Document` và 99 cạnh (Hình 4.6, chụp ngày 28/11/2026).

![Toàn cảnh KB1, KB2 và KB hợp nhất](assets/neo4j/neo4j_g1_kb_toan_canh.png)

*Hình 4.6. Toàn cảnh KB1, KB2 và KB hợp nhất trong Neo4j.*

| Thành phần | Tài liệu | Đoạn | Ghi chú |
| :--- | ---: | ---: | :--- |
| KB1 (PDF nội bộ) | 35 | 1.313 | 28 bản đang dùng sau khi ẩn bản trùng và phiên bản cũ |
| KB2 (web) | 10 | 31 | Cả 10 trang đang dùng |
| Tài liệu tải lên | 15 | 651 | 14 bản đang dùng; quy chế, chính sách, hướng dẫn IT, tài liệu tham khảo marketing |
| KB hợp nhất | 60 | 1.995 | 52 tài liệu đang dùng (28 + 10 + 14); 396 thực thể; 2.723 nút, 10.188 cạnh |

*Bảng 4.7. Quy mô KB trong Neo4j.*

Các số ở Bảng 4.7 đo ngày 28/11/2026.

Mã của các nút Document, Chunk và Entity được băm từ nội dung; một tài liệu thuộc cả KB1 lẫn KB chỉ có một nút.

### 4.4.2. Mô hình đồ thị ba tầng

KB dùng mô hình đồ thị thuộc tính có nhãn (labeled property graph) [6]; cạnh cũng mang thuộc tính, ví dụ độ tin cậy của phép trích xuất hay luật đã giải quyết mâu thuẫn. Theo cách chia của logic mô tả, KB có tầng dữ liệu (ABox), tầng bản thể (TBox) và thêm tầng luật, cả ba trong cùng một cơ sở dữ liệu (Bảng 4.8).

| Tầng | Nhãn nút | Ý nghĩa |
| :--- | :--- | :--- |
| Dữ liệu (ABox) | `KnowledgeBase`, `Document`, `Chunk`, `Entity`, `Claim`, `IngestRun` | Kho, tài liệu (nguồn, hash, phiên bản, `is_current`, độ tin cậy, quyền, nhãn, ngày hiệu lực), đoạn, thực thể, dữ kiện số, nhật ký cập nhật |
| Bản thể (TBox) | `EntityType`, `Concept`, `Alias`, `Attribute`, `SourceType`, `ExtractionMethod`, `Lexicon` | Lớp thực thể, khái niệm chuẩn (50), tên gọi khác (144), thuộc tính đơn trị, loại nguồn, độ tin cậy phương pháp, danh sách từ |
| Luật | `Rule`, `AgentRule` | 11 luật suy diễn, 9 luật Agent |

*Bảng 4.8. Ba tầng của KB.*

Lược đồ đầy đủ của cơ sở tri thức có 15 nhãn nút và 20 kiểu quan hệ (Hình 4.7); ý nghĩa của các kiểu cạnh chính ở Bảng C.2 (Phụ lục C.2).

![Lược đồ đồ thị trong Neo4j Browser](assets/neo4j/neo4j_schema_v3.png)

*Hình 4.7. Lược đồ cơ sở tri thức trong Neo4j.*

Trên Quy chế hoạt động HĐQT (54 nút, 122 cạnh), các thực thể được nhiều đoạn cùng nhắc như “Hội đồng Quản trị”, “Đại hội đồng cổ đông”, “Luật Doanh nghiệp” nằm ở giữa đồ thị tài liệu, còn các nút “Điều N” nằm ở rìa.

### 4.4.3. Lưu trữ cơ sở tri thức

Toàn bộ nút và cạnh của KB (dữ liệu, bản thể, luật) nằm trong một cơ sở dữ liệu Neo4j 5.26. Bản thể, luật và các truy vấn được viết trong 10 tệp `.cypher` và được nạp lại trong một giao dịch mỗi khi ai-service khởi động. KB được xuất thành một tệp Cypher bằng thủ tục `apoc.export.cypher.all`; chạy tệp này trên một Neo4j trống dựng lại được đúng số nút và cạnh của KB gốc. Vector của các đoạn nằm ở Qdrant và ở thuộc tính `Chunk.embedding`, đóng vai trò chỉ mục phụ cho truy xuất. Vị trí vật lý của KB và đoạn mã nối ai-service với Neo4j ở Phụ lục C.1.

### 4.4.4. Bản thể (TBox)

Mỗi khái niệm là một nút `Concept` nối với lớp thực thể (`INSTANCE_OF`) và với các tên gọi khác (`Alias`) bằng tiếng Việt, viết tắt và tiếng Anh. Ví dụ, khái niệm “Hội đồng Quản trị” có tên viết tắt “HĐQT” và tên tiếng Anh “Board of Directors”. Thuộc tính `excluded_after` ghi một hiểu biết về miền: “Cổ phần” trong “Công ty Cổ phần” là loại hình doanh nghiệp, không phải chủ đề cổ phần. Bộ trích xuất dựng biểu thức chính quy từ các nút `Alias` trong Neo4j.

Hình C.4 (Phụ lục C.3) là bản thể của lớp chức danh: tên gọi (`Alias`) trỏ tới khái niệm (`Concept`), khái niệm thuộc lớp `chuc_danh`; thực thể trong tài liệu nối với khái niệm bằng cạnh `REALIZES`.

### 4.4.5. Luật là dữ liệu, suy diễn là truy vấn

Luật được ghi thành nút `Rule`. Năm luật giải quyết mâu thuẫn (Hình 4.8) xếp theo thứ tự ưu tiên; mỗi luật so sánh một thuộc tính của hai khẳng định.

```src
ai-service/app/knowledge_graph/cypher/08_rules.cypher:26-40 | // :name RULES_CONFLICT
```

*Hình 4.8. Năm luật giải quyết mâu thuẫn.*

Trong Neo4j Browser, mỗi nút `Rule` hiện loại luật, thứ tự ưu tiên, thuộc tính được so sánh và mô tả (Hình 4.9).

![Các luật suy diễn trong KB](assets/neo4j/neo4j_luat_suy_dien.png)

*Hình 4.9. Các nút luật suy diễn.*

Sáu truy vấn suy diễn (độ tin cậy nguồn, trùng lặp, chuỗi phiên bản, hợp nhất thực thể, mâu thuẫn, chọn luật Agent) đọc các nút luật và ghi kết luận thành thuộc tính hoặc cạnh; cái đọc và cái ghi của từng truy vấn ở Bảng C.3 (Phụ lục C.2). Ngưỡng và thứ tự ưu tiên được đọc từ nút `Rule`, không viết cứng trong truy vấn. Suy diễn chạy lại được và không ghi đè quyết định của người duyệt.

### 4.4.6. Nạp PDF vào KB1, trang web vào KB2 và gộp

PDF và trang web đi qua cùng bộ phân đoạn và trích thực thể, chỉ khác bước lấy văn bản. Độ tin cậy và quyền đọc mặc định của tài liệu lấy từ nút `SourceType` của loại nguồn. KB2 dùng chung thực thể với KB1 (“Cổ phần”, “Cổ tức”, “Hội đồng Quản trị”); đồ thị của KB2 ở Hình C.5 (Phụ lục C.3).

Khi gộp, mỗi KB nguồn được nối tới KB đích bằng cạnh `MERGED_INTO`, và mọi tài liệu của nguồn được thêm cạnh `HAS_DOCUMENT` tới KB đích. Tài liệu mới nạp vào KB1 hoặc KB2 về sau tự xuất hiện trong KB. Quan hệ giữa các thực thể được biểu diễn bằng hai loại cạnh: `RELATES_TO` nối hai thực thể cùng xuất hiện trong một đoạn, trọng số là số đoạn chung; `REFERENCES` nối đoạn “theo quy định tại Điều N” tới đoạn của Điều N trong cùng văn bản. “Hội đồng Quản trị” là thực thể trung tâm, với 25 láng giềng mạnh nhất trải trên cả KB1 và KB2.

## 4.5. Gộp nhiều nguồn tri thức: vấn đề và cách giải quyết

| Vấn đề | Ví dụ thật | Cơ chế | Kết quả (28/11) |
| :--- | :--- | :--- | :--- |
| Trùng lặp | “Dieu le cong ty 2021” (PDF) và “Điều lệ công ty - 2021” (tải lên) | Đo độ chồng lấp shingle, quyết định theo hai ngưỡng | 7 bản trùng bị ẩn |
| Nhiều phiên bản | Điều lệ 2021, 2025, 2026 | Khóa chuỗi văn bản và ngày hiệu lực | 2 cạnh `NEW_VERSION_OF` |
| Song ngữ | “Board of Directors”, “employees” | Tên tiếng Anh là `Alias` của khái niệm tiếng Việt | Một nút thực thể cho cả hai ngôn ngữ |
| Nhiễu OCR | “cô đông”, “ủy quyên” | Sửa dấu theo cụm (mục 5.4.2); tìm toàn văn có gấp dấu; khớp không dấu với độ tin cậy thấp | 3.284 từ được sửa trong 705 đoạn |
| Không chắc chắn | “TGĐ”, tiêu đề rút từ mục lục | Độ tin cậy theo phương pháp trích xuất | Mọi cạnh `MENTIONS` có `confidence` |
| Mờ | “Vẫn điều lệ, cổ phần…” và “Vôn điều lệ, cô phân…” | Hàm thuộc và ba luật rõ | 6 cặp `SAME_AS`, 6 cặp chờ duyệt |
| Mâu thuẫn | Vốn điều lệ: 13 giá trị 2012–2026 | Trích dữ kiện và 5 luật ưu tiên | Chọn đúng Điều lệ 2026; không còn dữ kiện chưa phân định |
| Sửa đổi một phần | “Sửa đổi, bổ sung Điều 13.3 và 13.4 Điều lệ như sau” | Đọc chỉ thị theo Điều, khoản; luật AM1, AM2 | 21 phụ lục 2012–2024 đã hợp nhất vào Điều lệ mới, thôi làm căn cứ (04/12) |

*Bảng 4.9. Tám vấn đề tích hợp và cách xử lý.*

Bảy vấn đề được trình bày ở các mục 4.5.1–4.5.7; nhiễu OCR được xử lý ngay ở bước đọc tài liệu nên trình bày ở mục 5.4.2.

### 4.5.1. Trùng lặp tài liệu

Cùng một văn bản vào KB hai lần (qua KB1 và qua tải lên) có mã tài liệu khác nhau. Mỗi tài liệu được biểu diễn bằng tập shingle gồm các dãy 5 từ liên tiếp sau khi bỏ dấu; độ chồng lấp của hai tài liệu $A$, $B$ với tập shingle $S(A)$, $S(B)$ là tỉ lệ shingle của tài liệu ngắn hơn có mặt trong tài liệu kia (Công thức 4.1).

> Công thức 4.1. $\text{overlap}(A, B) = \dfrac{|S(A) \cap S(B)|}{\min(|S(A)|, |S(B)|)}$

Hai tài liệu có độ chồng lấp từ 0,95 trở lên được coi là trùng (`DUPLICATE_OF`) và bản thừa bị ẩn khỏi truy xuất; thứ tự giữ lại là bản tải lên, bản hiện hành, nguồn tin cậy hơn, bản dài hơn. Độ chồng lấp từ 0,8 đến dưới 0,95 chỉ được ghi `SIMILAR_TO`; các bản Điều lệ khác năm có độ chồng lấp 0,86–0,89.

### 4.5.2. Nhiều phiên bản

Khóa chuỗi văn bản là tên tài liệu đã bỏ năm và dấu câu (“Dieu le cong ty 2025” → “dieu le cong ty”). Các tài liệu cùng khóa được sắp theo ngày hiệu lực; bản sau nối `NEW_VERSION_OF` tới bản trước, bản trước có `is_current = false`. Hình 4.10 (chụp ngày 05/12/2026) liệt kê các cạnh trùng lặp và phiên bản mà truy vấn suy diễn đã ghi; cột `con_dung` là điều kiện mà truy xuất dùng (hiện hành và không phải bản trùng). Bản Quy trình xử lý vụ việc trong KB1 trùng hoàn toàn bản tải lên (độ chồng lấp 1,0) nên bị ẩn. Điều lệ 2021 có ở cả KB1 lẫn tài liệu tải lên: bản KB1 là bản trùng, bản tải lên đứng đầu chuỗi 2021 → 2025 → 2026, và chỉ bản 2026 còn được dùng. Khi một bản cũ hơn là tài liệu tải lên, các đoạn của nó cũng được đánh dấu `superseded` trong Qdrant để tìm kiếm vector bỏ qua; đồ thị của các cạnh này ở Hình C.6 (Phụ lục C.3). Ngày hiệu lực lấy từ năm trong tên; nếu không có thì lấy ngày muộn nhất trong 5.000 ký tự đầu.

![Cạnh trùng lặp và phiên bản](assets/neo4j/neo4j_trung_lap_phien_ban.png)

*Hình 4.10. Cạnh trùng lặp và phiên bản giữa các tài liệu.*

### 4.5.3. Song ngữ và biến thể tên gọi

Mỗi tên tiếng Anh là một nút `Alias` trỏ về khái niệm tiếng Việt; “Board of Directors” và “Hội đồng Quản trị” dùng chung một nút. Tên gọi được khớp có ranh giới từ; chữ viết tắt, số có số 0 đầu (“Điều 07” → “Điều 7”), ngày (“05/03/2020” → “5/3/2020”) và tên luật dài được chuẩn hóa về một dạng.

### 4.5.4. Không chắc chắn: độ tin cậy theo phương pháp trích xuất

| Phương pháp | Ví dụ | Độ tin cậy | Precision đo được |
| :--- | :--- | ---: | ---: |
| Biểu thức chính quy: Điều, ngày, nghị định | “Điều 15”, “22/4/2013”, “Nghị định 155/2020/NĐ-CP” | 0,95 | 1,000 |
| Tên đầy đủ, danh mục luật | “Hội đồng Quản trị”, “Luật Doanh nghiệp” | 0,90 | 1,000 |
| Tên tiếng Anh | “Board of Directors” | 0,85 | 1,000 |
| Tên viết tắt | “HĐQT”, “TGĐ” | 0,75 | 1,000 |
| Tên luật ngoài danh mục | “Luật Lao động” | 0,70 | 0,667 (3 mẫu) |
| Khớp không dấu; tiêu đề mục | “Vôn điều lệ”; tiêu đề mục | 0,60 | 1,000; 0,867 |

*Bảng 4.10. Độ tin cậy theo phương pháp trích xuất.*

Độ tin cậy được gán sẵn theo phương pháp; precision ở cột cuối đo trên một mẫu phân tầng gồm 127 lượt nhắc.

Độ chính xác (precision) chung, có trọng số theo số lượt nhắc, là 0,976. Độ tin cậy được dùng khi truy xuất (bỏ các cạnh dưới ngưỡng) và khi chấm dữ kiện; quan hệ đồng xuất hiện có độ tin cậy Jaccard $|C(a) \cap C(b)| / |C(a) \cup C(b)|$, với $C(x)$ là tập đoạn nhắc tới thực thể $x$.

Ba lỗi trong mẫu cho thấy chỗ yếu của trích xuất. Hai lỗi thuộc tiêu đề mục: tiêu đề chung “Nội dung” không mang chủ đề nào, và câu “Nghị quyết này có hiệu lực kể từ ngày ký” bị OCR dính vào Điều 5 nên bị nhận là tiêu đề. Lỗi thứ ba thuộc tên luật ngoài danh mục: “Bộ luật Nhân quyền Quốc tế” bị cắt còn “Bộ luật Nhân quyền”. Các phương pháp khớp mẫu cố định (biểu thức chính quy, danh mục, tên gọi khác) không sai lần nào vì chỉ nhận đúng chuỗi đã biết; cái giá là chúng bỏ sót mọi tên không có trong danh mục, và độ phủ (recall) này chưa được đo. Ngưỡng truy xuất 0,7 loại hai phương pháp yếu nhất (khớp không dấu và tiêu đề mục, 0,6) khỏi bước tìm theo thực thể, còn tên luật ngoài danh mục nằm đúng ngưỡng; con số 0,667 của nhóm này chỉ dựa trên 3 mẫu nên chưa đủ để kết luận. Nhãn đúng/sai do nhóm gán với công cụ hỗ trợ, chưa có người gán thứ hai.

### 4.5.5. Mờ: hợp nhất thực thể bằng hàm thuộc

Tiêu đề mục là văn bản tự do nên cùng một khái niệm có nhiều dạng do OCR, cắt dòng hay dấu câu. Độ giống $s$ của hai tên đã bỏ dấu là giá trị lớn hơn giữa trung bình độ giống Dice và Levenshtein và độ giống Jaccard trên tập từ. Mức thuộc vào tập mờ “cùng một thực thể” được tính theo Công thức 4.2.

> Công thức 4.2. $\mu(s) = \begin{cases} 0 & \text{nếu }s \le 0{,}76 \\ \dfrac{s - 0{,}76}{0{,}14} & \text{nếu }0{,}76 < s < 0{,}90 \\ 1 & \text{nếu }s \ge 0{,}90 \end{cases}$

Khi $\mu = 1$, hệ thống tạo cạnh `SAME_AS` và hai tên được dùng thay nhau khi truy xuất; khi $0 < \mu < 1$, hệ thống tạo `POSSIBLY_SAME_AS` để người duyệt quyết định. Ba luật rõ đi kèm: khác số thì khác thực thể (“Nghị định 155/2020” khác “156/2020”); thực thể đánh số không được hợp nhất mờ (“Điều 7” và “Điều 17”); hai tên khác nhau ở từ phủ định (“chưa xác định” và “đã xác định”) chỉ được đưa vào hàng chờ duyệt.

Bảng C.4 (Phụ lục C.5) nêu năm cặp tên đo được trước bước sửa dấu, kể cả cặp chỉ khác nhau một từ phủ định. Các thực thể đã hợp nhất cùng đoạn và tài liệu nguồn được minh họa ở Hình C.7 (Phụ lục C.3).

### 4.5.6. Mâu thuẫn dữ kiện

Kho có 13 giá trị khác nhau về vốn điều lệ. Bộ trích dữ kiện tìm câu chứa tên thuộc tính, lấy số tiền đứng sau và tạo nút `Claim` nối về đoạn nguồn bằng cạnh `ASSERTS`. Nếu cùng đoạn có số cổ phần và mệnh giá thì kiểm tra vốn bằng số cổ phần nhân mệnh giá; phép kiểm tra này phát hiện một lỗi OCR ở phụ lục lần 5.1. Các khẳng định được xếp theo năm luật R1–R5; lý do loại một giá trị là luật quyết định đầu tiên.

Bảng C.5 (Phụ lục C.5) tóm tắt bảy giá trị tiêu biểu: sáu giá trị cũ bị thay theo luật R1 hoặc R2, giá trị của Điều lệ 2026 được chấp nhận. Giá trị được chọn kiểm tra chéo được: Điều lệ 2026 (trang 8) ghi 1.307.404.949 cổ phần × 10.000 đồng = 13.074.049.490.000 đồng. Câu “Vốn điều lệ hiện nay là bao nhiêu?” được Agent trả lời từ khẳng định đã chấp nhận, kèm trích dẫn và các giá trị cũ (Chương 5).

Mỗi khẳng định ở Hình 4.11 ghi nguồn, ngày hiệu lực, giá trị, trạng thái, độ tin cậy và luật đã quyết định.

![Mâu thuẫn vốn điều lệ trong Neo4j Browser {h=8.1}](assets/neo4j/neo4j_von_dieu_le.png)

*Hình 4.11. Các khẳng định về vốn điều lệ.*

### 4.5.7. Văn bản sửa đổi một phần

Văn bản sửa đổi không chép lại văn bản gốc mà chỉ liệt kê chỉ thị, ví dụ: “1.2. Sửa đổi, bổ sung Điều 13.3 và 13.4 Điều lệ như sau: ‘Điều 13. …’”. Cơ chế phiên bản ở mục 4.5.2 không xử lý được trường hợp này: bản sửa đổi có tên khác nên không cùng chuỗi với văn bản gốc, Điều đã bị sửa vẫn được coi là hiện hành; còn nếu tải bản sửa đổi lên làm phiên bản mới thì nó thay toàn bộ văn bản gốc và các Điều không được nhắc tới biến mất khỏi câu trả lời.

Python đọc, trên văn bản đã bỏ dấu (nên vẫn khớp chữ bị OCR làm sai như “Sửa đôi, bô sung”), hai số đo: các chỉ thị (hành động sửa đổi, bãi bỏ hoặc bổ sung, số Điều, các khoản), chỉ tính khi theo sau là “như sau” hoặc dấu hai chấm để câu dẫn chiếu “được sửa đổi tại Điều 2 của Luật số …” không bị nhận nhầm; và văn bản gốc, tức tài liệu có khóa chuỗi (mục 4.5.2) xuất hiện trong phần mở đầu, ví dụ “Căn cứ Điều lệ Công ty … ký ngày 01/4/2021”. Hai nút `Rule` quyết định phần còn lại:

- AM2 (đã hợp nhất): nếu chuỗi văn bản gốc có bản mới hơn bản sửa đổi, bản mới nối cạnh `CONSOLIDATES` tới bản sửa đổi, và bản sửa đổi thôi hiện hành.
- AM1 (sửa từng Điều): nếu bản sửa đổi mới hơn bản gốc hiện hành, mỗi chỉ thị nối cạnh `AMENDS` tới các đoạn của Điều bị sửa. Sửa hoặc bãi bỏ cả Điều thì đoạn gốc bị thay và không còn được truy xuất; sửa từng khoản thì đoạn gốc được giữ kèm ghi chú “Điều 13 (khoản 3, 4) đã được sửa đổi bởi … hiệu lực …”, hiện trong trích dẫn và cuối câu trả lời.

Hai luật chạy lại sau mỗi lần nạp hoặc xóa tài liệu tải lên, và quyết định trên đoạn tải lên được chép sang Qdrant để truy xuất vector cũng bỏ qua đoạn đã bị thay. Trên KB thật (04/12/2026), bộ đọc nhận 21 phụ lục sửa đổi Điều lệ (2012–2024, 39 chỉ thị); phụ lục thứ 22 thực chất là toàn văn Điều lệ 2021 nên không bị coi là bản sửa đổi. Luật AM2 xác định cả 21 đã hợp nhất vào Điều lệ mới hơn, và 97 đoạn của chúng thôi làm căn cứ. Trước đó hai câu trong bộ 100 câu từng trích chúng làm nguồn phụ, nhưng không câu nào sai vì vậy, nên tỷ lệ đạt không đổi (Agent 93/100). AM1 chưa có trường hợp thật vì chưa có văn bản nào sửa Điều lệ 2026; luật này được kiểm chứng bằng các ca kiểm thử trên Neo4j.

## 4.6. Luồng RAG kết nối cơ sở tri thức

Khi nhận câu hỏi, RAG gọi song song Qdrant và đồ thị, trộn hai danh sách bằng RRF [12] rồi chấm lại. Phía đồ thị gom tên thực thể từ bản thể, từ các thực thể có trong KB, từ thực thể gần nghĩa theo vector và từ tên đồng nghĩa `SAME_AS`, rồi gọi truy vấn `GRAPH_CANDIDATES`. Truy vấn này áp dụng các kết quả xử lý tích hợp ngay trong điều kiện lọc: độ tin cậy, bản hiện hành, bản trùng, quyền đọc và mức ràng buộc (mã ở Phụ lục C.4).

![RAG kết nối KB: IN và OUT](assets/vp/H4_7_rag_noi_kb.png)

*Hình 4.12. Biểu đồ tuần tự RAG nối KB.*

Phía Python, luồng này (Hình 4.12) nằm trong hai hàm `RAGService.retrieve_hits` và `graph_search`; mã rút gọn của chúng ở Phụ lục C.4.

Phía Cypher, bước mở rộng theo dẫn chiếu là truy vấn `EXPAND_REFERENCES` (Hình 4.13). Từ các đoạn mà tìm kiếm vector vừa trả về (`$seed_ids`), truy vấn đi theo cạnh `REFERENCES` một hoặc hai bước, theo cả hai chiều, để lấy các Điều được dẫn chiếu hoặc dẫn chiếu tới các đoạn đó. Điều kiện `WHERE` loại tài liệu hết hiệu lực, bản trùng, đoạn đã bị văn bản sửa đổi thay thế và tài liệu mà vai trò người hỏi không được đọc; đoạn được nhiều đoạn hạt giống cùng dẫn tới (`matched`) đứng trước.

```src
ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:48-58 | // :name EXPAND_REFERENCES
```

*Hình 4.13. Truy vấn mở rộng theo cạnh dẫn chiếu.*

Mỗi trích dẫn mang loại nguồn và địa chỉ nguồn (PDF có tô sáng hoặc liên kết trang web gốc). Khi Neo4j không chạy hoặc câu hỏi không có thực thể, RAG chạy bằng vector; đoạn từ đồ thị qua cùng cổng bằng chứng như đoạn từ vector.

Ví dụ, đáp án của câu “Ngày 10/6/2015 công ty đổi tên thành gì?” chỉ có trên một trang của KB2. Lần truy xuất vector đầu không có đoạn qua cổng; lần thử lại bằng hybrid retrieval tìm được trang “Giới thiệu chung” qua thực thể ngày 10/6/2015, và câu trả lời “công ty đổi tên thành ‘Công ty Cổ phần Hàng tiêu dùng Masan’” kèm trích dẫn tới trang đó.

## 4.7. Cập nhật và đánh giá cơ sở tri thức

### 4.7.1. Cập nhật cơ sở tri thức

| Tình huống | Phát hiện | Hành động |
| :--- | :--- | :--- |
| Nguồn mới | Không có tài liệu hiện hành cùng địa chỉ nguồn | Ghi mới |
| Không đổi | Cùng địa chỉ nguồn, cùng hash nội dung | Bỏ qua |
| Bị sửa | Cùng địa chỉ nguồn, khác hash | Bản cũ thôi hiện hành; bản mới tăng số phiên bản, nối `NEW_VERSION_OF` |
| Bị xóa | Có trong KB, không còn trong nguồn | Thôi hiện hành, giữ lịch sử |
| Bộ trích xuất đổi | Người vận hành chạy lại | Dựng lại thực thể và cạnh từ đoạn đã lưu, không OCR lại |
| Bản thể hoặc luật đổi | Sửa tệp Cypher | Nạp lại khi khởi động; chạy lại suy diễn |
| Văn bản đã lưu cần sửa | Ví dụ sửa dấu sau OCR | Sửa tại chỗ, giữ `chunk_id`, lưu bản gốc, nhúng lại đoạn đổi |

*Bảng 4.11. Cơ chế cập nhật KB.*

Hash được tính trên văn bản đã trích; mỗi lần nạp ghi một nút IngestRun với số tài liệu thêm, bỏ qua, phiên bản mới, bị loại và lỗi. Bốn tình huống đầu đã chạy trên một KB thử (nạp mới, nạp lại, thay phụ lục lần 5.1 tạo phiên bản 2, xóa tệp) và cho đúng kết quả ở bảng, lịch sử phiên bản vẫn còn.

### 4.7.2. Đánh giá cơ sở tri thức

| Nhóm | Chỉ số | Kết quả |
| :--- | :--- | :--- |
| Quy mô | Số nút, cạnh theo nhãn | 2.723 nút, 10.188 cạnh (Bảng 4.7) |
| Độ phủ | Tỷ lệ đoạn có ít nhất một thực thể | KB1 81,7%, tài liệu tải lên 84,4%, web 54,8% |
| Toàn vẹn | Đoạn mồ côi, tài liệu rỗng, dẫn chiếu chéo tài liệu, bản cũ vẫn hiện hành | Đều bằng 0 |
| Nhất quán | Bản trùng; cặp hợp nhất / chờ duyệt; dữ kiện chấp nhận / thay thế / chưa phân định | 7; 6 / 6; 18 / 12 / 0 |
| Độ chính xác | Precision trích xuất | 0,976 (Bảng 4.10) |
| Hữu ích | Tỷ lệ trả lời đúng có và không có KB | Bảng 4.13 |

*Bảng 4.12. Khung và kết quả đánh giá KB.*

Các chỉ số ở Bảng 4.12 đo ngày 28/11/2026.

Để đo tác dụng của KB, thí nghiệm loại bỏ (ablation) được chạy ngày 28/11/2026 trên bộ 100 câu của Bảng 5.12: 26 câu gốc gán nhãn thủ công (18 câu có đáp án, 8 câu ngoài phạm vi) và 74 câu sinh từ cấu trúc KB (30 câu về điều khoản của tài liệu tải lên, 20 câu về điều khoản của PDF trong KB1, 15 câu về mốc thời gian trên web KB2, 2 câu về thuộc tính một giá trị, 7 câu ngoài phạm vi). Các lần chạy không dùng LLM. Bốn cấu hình chỉ khác nhau ở nguồn ứng viên: Không KB (`flat_rag`) chỉ tìm vector trong Qdrant, nơi chỉ có đoạn của tài liệu tải lên, nên không thấy 35 PDF của KB1 và 10 trang web của KB2; Chỉ KB (`graph_rag`) chỉ truy xuất qua đồ thị Neo4j (mục 4.3.2, bước 2); Hybrid (`hybrid_rag`) trộn hai nguồn bằng RRF; Agent chọn một trong ba chiến lược cho từng câu hỏi bằng luật (Chương 5).

| Nhóm câu hỏi | Số câu | Không KB | Chỉ KB | Hybrid | Agent |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Câu gốc (có đáp án) | 18 | 0,78 / 72% | 0,67 / 39% | 0,89 / 39% | 0,83 / 78% |
| Điều khoản, tài liệu tải lên | 30 | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% |
| Điều khoản, PDF của KB1 | 20 | 0,00 / 0% | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% |
| Mốc thời gian, web KB2 | 15 | 0,00 / 0% | 0,93 / 100% | 0,93 / 100% | 0,93 / 100% |
| Thuộc tính một giá trị | 2 | 0,50 / 50% | 1,00 / 50% | 0,50 / 50% | 0,00 / 100% |
| Ngoài phạm vi (phải từ chối) | 15 | – / 87% | – / 87% | – / 87% | – / 80% |
| Toàn bộ | 100 | 0,53 / 57% | 0,92 / 86% | 0,95 / 86% | 0,93 / 93% |

*Bảng 4.13. So sánh có và không có KB.*

Một câu đạt khi trích dẫn đúng đoạn và đủ dữ kiện, hoặc từ chối đúng câu ngoài phạm vi. Ở nhóm thuộc tính một giá trị, Agent có Recall@5 = 0 nhưng đạt 100% vì nó trả lời từ dữ kiện đã phân định (nút `Claim`, luật R3 → R4) mà không truy xuất đoạn văn nào. Ở hai nhóm KB1 và KB2 (35 câu), cấu hình Không KB đạt 0% vì đáp án nằm trong tài liệu mà Qdrant không chứa. Con số này đo việc KB đưa thêm nguồn tri thức, chưa đo giá trị của cấu trúc đồ thị (phép đo công bằng ở cuối mục).

Trên 18 câu gốc (câu hỏi tự nhiên), Hybrid và Chỉ KB chỉ đạt 39% so với 72% của Không KB, dù Recall@5 của Hybrid cao hơn. Sáu câu chênh lệch trượt vì trích một đoạn cùng nội dung trong KB (như Quy chế quản trị của KB1) thay cho đoạn vàng của tài liệu tải lên (Điều lệ). Agent chọn chiến lược theo từng câu hỏi nên đạt 78% (14/18), hơn Không KB một câu; 3/15 câu ngoài phạm vi vẫn được nó trả lời từ đoạn gần chủ đề (mục 5.7.4).

Phép đo công bằng nhúng cả 45 nguồn của KB1 và KB2 cùng tài liệu tải lên vào một collection Qdrant riêng rồi chạy lại bộ 100 câu, để mọi cấu hình thấy cùng dữ liệu (Bảng 4.14, đo ngày 04/12/2026).

| Chỉ số | Vector (cả 45 nguồn) | Chỉ KB | Hybrid | Agent |
| :--- | ---: | ---: | ---: | ---: |
| Tỷ lệ đạt, 100 câu | 85% | 85% | 84% | 88% |
| Tỷ lệ đạt, 18 câu gốc | 39% | 33% | 33% | 50% |
| Recall@5 / MRR | 0,87 / 0,80 | 0,95 / 0,87 | 0,92 / 0,82 | 0,87 / 0,80 |
| Độ trễ trung bình (ms) | 1.791 | 821 | 979 | 1.172 |

*Bảng 4.14. Phép đo khi mọi nguồn cùng có trong Qdrant.*

Khi có cùng dữ liệu, cấu trúc đồ thị không làm tăng tỷ lệ đạt (85%, ngang Chỉ KB) nhưng xếp hạng tốt hơn (Recall@5 0,95 so với 0,87; MRR 0,87 so với 0,80) với độ trễ khoảng một nửa. Có bản sao KB1 trong Qdrant thì nhánh vector trích bản sao thay cho tài liệu tải lên (18 câu gốc giảm từ 72% xuống 39%, Agent còn 88%), nên Qdrant chỉ chứa tài liệu tải lên, KB1 và KB2 chỉ nằm trong Neo4j.

## 4.8. KẾT LUẬN

Pipeline sáu tầng tạo đoạn có đường dẫn mục và số trang (T1). KB Neo4j ba tầng viết bằng Cypher (T2), khai thác từ 35 PDF, 10 trang web và tài liệu tải lên, xử lý tám vấn đề tích hợp bằng luật (T3, T4). KB đưa KB1, KB2 vào câu trả lời, xếp hạng tốt hơn vector (T5), cập nhật theo hash (T6) và đạt các chỉ số ở Bảng 4.12 (T7).

<!-- PAGEBREAK -->

# CHƯƠNG 5. TÍCH HỢP HỆ THỐNG, AGENT HỎI ĐÁP VÀ ĐÁNH GIÁ

Chương này ghép mô hình học sâu (Chương 3) và cơ sở tri thức (Chương 4) vào hệ thống đã thiết kế ở Chương 2. Chương mô tả luồng hỏi đáp đầu–cuối, bảo mật và phân quyền, quản trị tài liệu khi vận hành AI, Agent hỏi đáp dựa trên luật và phép so sánh với chính sách học bằng học tăng cường, cách chạy nhiều mô hình, rồi đánh giá toàn hệ thống trên bộ 100 câu hỏi có đáp án và bằng kiểm thử tự động.

## 5.1. Vấn đề đặt ra và phạm vi giải quyết

Việc tích hợp được tổ chức theo bảy vấn đề ở Bảng 5.1.

| Mã | Vấn đề | Mục |
| :--- | :--- | :--- |
| K1 | Một câu hỏi đi qua các thành phần của hệ thống như thế nào? | 5.2 |
| K2 | Ai được hỏi, được xem tài liệu nào; dịch vụ nội bộ được bảo vệ ra sao; hệ thống mở rộng ngang thế nào? | 5.3 |
| K3 | Tài liệu nào được phép làm căn cứ trả lời; tài liệu không phải PDF và PDF quét lỗi dấu xử lý thế nào; vì sao chỉ có một phạm vi hỏi đáp; hệ thống học từ phản hồi thế nào? | 5.4 |
| K4 | Mỗi câu hỏi nên dùng vector, đồ thị, đọc thẳng dữ kiện trong KB hay từ chối? | 5.5 |
| K5 | Chính sách chọn chiến lược nên viết bằng luật hay học từ dữ liệu? | 5.6 |
| K6 | Chạy nhiều mô hình cùng lúc và thay mô hình như thế nào? | 5.4.5 |
| K7 | Toàn hệ thống trả lời đúng đến đâu, nhanh đến đâu và được kiểm thử thế nào? | 5.7 |

*Bảng 5.1. Các vấn đề của chương.*

## 5.2. Luồng hỏi đáp đầu–cuối

Giao diện gửi câu hỏi và mã phiên hội thoại tới `/api/ai/chat`; giao diện không gửi quyền của người dùng. api-gateway kiểm tra tài khoản (mục 2.3.3) rồi chuyển yêu cầu tới assistant-service. Tại đây, lịch sử hội thoại được đọc từ cơ sở dữ liệu và vai trò của người hỏi được lấy từ claim của JWT trước khi gọi ai-service. Mọi lời gọi, kể cả bị chặn hay lỗi, đều được ghi vào nhật ký AI; email, số điện thoại và số căn cước trong câu hỏi được che trước khi lưu (Bảng 5.2).

| Bước | Thành phần | Việc làm |
| ---: | :--- | :--- |
| 1 | Frontend | Gửi câu hỏi, phiên |
| 2 | api-gateway | Kiểm tra tài khoản với identity-service; gắn mã yêu cầu; chuyển tới assistant-service |
| 3 | assistant-service | Dựng ngữ cảnh từ phiên; giới hạn tần suất; tra bộ đệm; gắn quyền |
| 4 | ai-service: kiểm soát đầu vào | Kiểm tra độ dài, mẫu chèn lệnh |
| 5 | ai-service: Agent | Nhận diện câu hỏi; chọn luật trong KB |
| 6 | ai-service: công cụ KB | Với câu hỏi thuộc tính: đọc dữ kiện đã được chấp nhận |
| 7 | ai-service: RAG | Nhúng câu hỏi; truy vấn Qdrant và Neo4j có lọc quyền, nhãn; trộn RRF; chấm lại |
| 8 | ai-service: RAG | Cổng bằng chứng; chọn nhà cung cấp LLM theo độ mật; sinh và kiểm định |
| 9 | ai-service: Agent | Quan sát kết quả: trả lời, thử lại hay từ chối |
| 10 | assistant-service | Ghi nhật ký, lưu bộ đệm; lưu câu hỏi, câu trả lời, trích dẫn |
| 11 | Frontend | Hiện câu trả lời, trích dẫn, vết Agent; mở tệp gốc tại vùng tô sáng |

*Bảng 5.2. Luồng hỏi đáp đầu–cuối.*

Các hình mã dưới đây là các chỗ nối của luồng trên, gồm nguyên văn các dòng của tệp nguồn với số dòng thật. Ở bước 2, bộ lọc của api-gateway hỏi identity-service trước khi chuyển yêu cầu; tài khoản bị khóa hay đã đổi vai trò bị chặn ngay ở cửa vào.

```src
backend/api-gateway/src/main/java/com/tho/enterpriseai/gateway/AccountCheckFilter.java:82-110 | String path = request.getURI().getPath()
```

*Hình 5.1. Bộ lọc kiểm tra tài khoản của api-gateway.*

Ở bước 3 và 10, assistant-service giới hạn tần suất, tra bộ đệm, tự gắn quyền đọc theo vai trò rồi gọi ai-service bằng REST và ghi nhật ký (Hình 5.2; khối trả kết quả từ bộ đệm được thu gọn trong hình).

```src
backend/assistant-service/src/main/java/com/tho/enterpriseai/ai/AiGatewayService.java:192-232 fold 202-209 | if (!rateLimiter.allow(email)) {
```

*Hình 5.2. assistant-service chuyển câu hỏi sang ai-service.*

Ở bước 4 đến 9, ai-service giao câu hỏi cho Agent; Agent chọn luật trong KB rồi gọi công cụ KB hoặc RAG (mục 5.5).

```src
ai-service/app/api/v1/chat.py:71-82 | answerer = get_agent() if settings.AGENT
```

*Hình 5.3. ai-service giao câu hỏi cho Agent.*

```src
ai-service/app/agent/agent.py:63-100 | rule_store = self._rule_store() if graph
```

*Hình 5.4. Vòng lặp chọn luật và gọi công cụ của Agent.*

Ở chiều nạp, document-service gọi ai-service để trích xuất văn bản, lưu các đoạn vào PostgreSQL, rồi khi phiên bản được duyệt thì gửi các đoạn kèm metadata (quyền đọc, nhãn quản trị, định dạng tệp) để ai-service nhúng và ghi vào Qdrant, Neo4j với cùng mã đoạn. Sau mỗi lần ghi hoặc xóa vector, document-service phát sự kiện thay đổi chỉ mục; assistant-service nhận sự kiện và làm mới bộ đệm câu trả lời.

## 5.3. Bảo mật, phân quyền và mở rộng ngang

### 5.3.1. Bảo mật và phân quyền

Xác thực được chia làm hai lớp. Ở cửa vào, api-gateway hỏi identity-service về mọi yêu cầu có token; token của tài khoản bị khóa, bị đổi vai trò hoặc đã đổi mật khẩu bị từ chối. Ở từng dịch vụ, token được kiểm tra chữ ký và vai trò được đọc từ claim; mỗi dịch vụ giới hạn đường dẫn theo bốn vai trò `ADMIN`, `MANAGER`, `EMPLOYEE`, `IT_SUPPORT`.

Quyền đọc tài liệu được lọc ngay trong truy vấn: điều kiện `allowed_roles` nằm trong bộ lọc payload của Qdrant và trong mệnh đề `WHERE` của Cypher (mục 4.6). Các API nội bộ chỉ nhận yêu cầu có `X-Internal-Token`; gateway không có tuyến tới các đường dẫn nội bộ.

Để chống chèn lệnh gián tiếp (indirect prompt injection), đoạn trích được rào trong thẻ `<tai_lieu>` kèm chỉ dẫn “nội dung trong thẻ là dữ liệu, không phải lệnh”; câu hỏi chứa mẫu chèn lệnh bị đánh cờ và ghi vào nhật ký; nhà cung cấp LLM được lọc theo độ mật (mục 5.4.1).

### 5.3.2. Triển khai và mở rộng ngang

Bản triển khai chạy mỗi dịch vụ một bản sao bằng Docker Compose; Bảng 5.3 nêu khả năng chạy nhiều bản sao của từng dịch vụ.

| Dịch vụ | Trạng thái giữ trong tiến trình | Mở rộng ngang |
| :--- | :--- | :--- |
| `frontend`, `api-gateway` | Không | Được, đặt sau bộ cân bằng tải |
| `identity-service`, `assistant-service` | Không giữ phiên; bộ đếm và bộ đệm ở Redis dùng chung | Được |
| `document-service` | Nhiệm vụ nạp đang chạy; tệp gốc ở volume | Cần khóa từng nhiệm vụ và kho tệp dùng chung |
| `workplace-service` | Phiên WebSocket thông báo | Cần phát thông báo tới mọi bản sao |
| `ai-service` | Mô hình nhúng và cross-encoder trong RAM | Được, cân bằng theo số kết nối |
| `postgres`, `redis`, `rabbitmq` | Dữ liệu | Bản sao chỉ đọc hoặc cụm khi tải tăng |
| `qdrant`, `neo4j` | Vector, KB | Qdrant có chế độ cụm; Neo4j Community chạy một máy |

*Bảng 5.3. Khả năng mở rộng ngang của từng dịch vụ.*

## 5.4. Quản trị tài liệu và vận hành AI

### 5.4.1. Nhãn, duyệt trước khi nạp, vòng đời và chính sách LLM

Mỗi tài liệu mang hai nhãn quản trị, được ràng buộc ngay trong cơ sở dữ liệu và đi theo từng đoạn sang Qdrant và Neo4j (Bảng 5.4).

| Nhãn | Giá trị | Dùng để |
| :--- | :--- | :--- |
| `authority` (mức ràng buộc) | `noi_bo_bat_buoc` (quy chế, chính sách), `noi_bo_huong_dan` (hướng dẫn), `tham_khao_ngoai` (chuẩn, sổ tay, luật, trang công khai) | Ưu tiên tài liệu nội bộ (mục 4.3.2); cảnh báo “không phải quy định công ty” |
| `sensitivity` (độ mật) | `mat`, `noi_bo`, `cong_khai` | Nhà cung cấp LLM nào được đọc đoạn |

*Bảng 5.4. Hai nhãn quản trị tài liệu.*

Phiên bản mới được trích xuất và chia đoạn nhưng chờ duyệt, chưa vào Qdrant và Neo4j. Bản do quản lý tải lên luôn chờ quản trị viên, quản lý được báo khi bản đó được duyệt hoặc bị từ chối (kèm lý do); quản trị viên được tự duyệt bản mình tải lên sau khi xác nhận, lịch sử ghi rõ “Tự duyệt”. Mỗi tài liệu có người phụ trách và ngày rà soát (mặc định sau 12 tháng).

Sửa nhãn và cho hết hiệu lực tác động lên cả ba kho (Bảng 5.5). Sửa nhãn không đổi nội dung đoạn: nhãn mới được ghi vào PostgreSQL rồi phiên bản hiện hành được nạp lại để nhãn đi kèm từng vector và từng nút đồ thị; trợ lý dùng nhãn mới sau vài giây.

| Thao tác | PostgreSQL (`document_db`) | Qdrant | Neo4j |
| :--- | :--- | :--- | :--- |
| Sửa nhãn | Cập nhật `documents` | Ghi lại payload của mọi điểm của bản hiện hành | Đồng bộ lại nút tài liệu và đoạn |
| Cho hết hiệu lực | `lifecycle_status = RETIRED`; giữ phiên bản, đoạn, tệp gốc | Xóa mọi điểm của tài liệu | Xóa đồ thị của tài liệu |
| Khôi phục | `lifecycle_status = ACTIVE` | Nạp lại bản đã duyệt | Nạp lại |
| Xóa tài liệu | Xóa mọi bản ghi và tệp gốc | Xóa mọi điểm | Xóa đồ thị |

*Bảng 5.5. Tác động của thao tác quản trị lên ba kho.*

Trước khi gửi đoạn cho LLM, hệ thống lấy nhãn độ mật nghiêm nhất trong các đoạn được chọn và chỉ giữ các nhà cung cấp mà nhãn đó cho phép. Tài liệu mật chỉ được mô hình cục bộ (Ollama) đọc; không có mô hình cục bộ thì hệ thống trả trích đoạn nguyên văn. Các gói miễn phí và các nhà cung cấp chưa được đánh giá về việc chuyển dữ liệu ra nước ngoài chỉ được đọc tài liệu công khai.

### 5.4.2. Nhiều định dạng tệp và sửa lỗi dấu sau OCR

Ngoài PDF, hệ thống nhận DOCX, XLSX, Markdown, HTML và TXT; phần mở rộng và chữ ký đầu tệp đều được kiểm tra. Các định dạng này được đọc theo cấu trúc sẵn có thay vì OCR (Bảng D.1, Phụ lục D.1).

Tệp không phải PDF không có trình xem tô sáng: trích dẫn hiện đoạn văn và nút tải tệp gốc. Tệp tải về được gửi dạng `attachment` kèm `Content-Security-Policy: sandbox`.

Tesseract với dữ liệu tiếng Việt hay làm mất hoặc đổi dấu chồng; trong KB, dạng sai “cô đông” xuất hiện nhiều hơn dạng đúng “cổ đông”. Bộ sửa dấu làm việc theo cụm từ với 33 luật như “cô đông” → “cổ đông”, “ủy quyên” → “ủy quyền”, “tông giám đốc” → “tổng giám đốc”, và chỉ đổi dấu. Mỗi phép thay giữ nguyên số âm tiết và độ dài từng âm tiết để hộp tọa độ từ của OCR và vùng tô sáng vẫn khớp. Áp dụng cho dữ liệu đã có, 3.284 từ được sửa trong 705 đoạn; bản gốc được giữ lại và các đoạn thay đổi được nhúng lại.

### 5.4.3. Một phạm vi hỏi đáp

Người dùng hỏi ở một chỗ, không phải chọn tab. Mọi câu hỏi tìm trong toàn bộ tài liệu người hỏi được đọc, và thứ tự ưu tiên do nhãn mức ràng buộc quyết định (mục 4.3.2): một lượt tìm riêng trong tài liệu nội bộ giữ chúng trong tập ứng viên; quy định bắt buộc đứng trước hướng dẫn, hướng dẫn đứng trước tài liệu bên ngoài; câu hỏi về chính công ty mà chỉ có căn cứ bên ngoài thì bị từ chối. Ở Hình 5.5, câu trả lời chỉ dựa trên Luật Bảo vệ quyền lợi người tiêu dùng 2023 nên được đánh dấu “Trả lời từ tài liệu tham khảo bên ngoài — không phải quy định của công ty” ở đầu câu trả lời và ở khung nguồn.

![Câu trả lời từ tài liệu tham khảo bên ngoài {h=7.7}](assets/ui/14_tab_tham_khao.png)

*Hình 5.5. Câu trả lời từ tài liệu tham khảo bên ngoài.*

### 5.4.4. Lịch sử hội thoại, bộ đệm, giám sát và vòng phản hồi

Mỗi câu hỏi, câu trả lời và từng đoạn đã trích (kèm phiên bản tài liệu tại thời điểm trả lời) được lưu thành phiên, tin nhắn và trích dẫn trong cơ sở dữ liệu của assistant-service. Người dùng chỉ đọc, đánh giá và xóa được hội thoại của chính mình.

Bộ đệm câu trả lời chỉ phục vụ câu hỏi lặp lại đúng nguyên văn sau khi chuẩn hóa. Khóa bộ đệm là giá trị băm SHA-256 của phiên bản chỉ mục, vai trò, câu hỏi đã chuẩn hóa và phạm vi tài liệu. Mỗi lần nạp, xóa hay cho hết hiệu lực tài liệu, phiên bản chỉ mục tăng thêm một. Chỉ câu hỏi đứng một mình, có trích dẫn và không bị đánh cờ mới được lưu.

Trang giám sát của quản trị viên (Hình D.1, Phụ lục D.1) hiển thị số câu hỏi, tỷ lệ từ chối, độ trễ trung bình và p95, lượt trả từ bộ đệm, lỗi và số đánh giá tốt, chưa tốt, cùng danh sách câu hỏi chưa trả lời được để biết tài liệu nào cần bổ sung. Hình chụp trên hệ thống đang chạy, trong 7 ngày có 106 lượt hỏi, 90 lượt trả lời có trích dẫn và 16 lượt từ chối vì không đủ căn cứ.

Câu trả lời được người dùng đánh giá tốt trở thành một đề xuất. Người duyệt (quản lý hoặc quản trị viên, không phải người hỏi) nhận đề xuất thành câu hỏi kiểm thử với đáp án chuẩn là các đoạn đã trích, hoặc loại bỏ. Đề xuất chỉ dùng để kiểm thử trợ lý, không được trích dẫn như tri thức. Hình D.2, Phụ lục D.1 là hàng đợi đề xuất với hai câu trả lời được người dùng đánh giá hữu ích, mỗi câu kèm nguồn đã trích.

### 5.4.5. Triển khai nhiều mô hình

| Tầng | Đang dùng | Đã đo hoặc dự phòng |
| :--- | :--- | :--- |
| Nhúng | `intfloat/multilingual-e5-small` | E5-Base, BKAI bi-encoder, MiniLM-L12 (Chương 3) |
| Chấm lại | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | Tắt chấm lại (Chương 3) |
| Sinh | Chuỗi dự phòng Groq → Gemini → OpenRouter → DeepSeek → Claude | Ollama cục bộ cho tài liệu mật; trích đoạn không LLM |

*Bảng 5.6. Các mô hình được triển khai.*

Mô hình ở cả ba tầng được chọn bằng cấu hình. Tầng sinh dùng một chuỗi mô hình: mô hình đang lỗi hoặc hết hạn mức bị tạm bỏ qua và yêu cầu chuyển sang mô hình kế tiếp trong chuỗi. Khi không còn mô hình nào dùng được, hoặc bộ kiểm định không xác nhận câu trả lời, hệ thống trả trích đoạn nguyên văn có trích dẫn. Đo trên hệ thống thật, mỗi câu hỏi trung bình dùng 2 lần gọi, khoảng 790 token vào và 70 token ra; việc nạp tài liệu không gọi LLM.

## 5.5. Agent hỏi đáp dựa trên luật

### 5.5.1. Agent trong EAKWP

Agent chọn cách xử lý theo từng câu hỏi: câu “Vốn điều lệ hiện nay là bao nhiêu?” được trả lời bằng dữ kiện đã phân định trong KB (mục 4.5.6); câu nêu “Điều N” dùng đồ thị dẫn chiếu; câu bị cổng bằng chứng từ chối ở đường vector được thử lại bằng hybrid retrieval. Agent là thực thể cảm nhận môi trường, chọn hành động theo một chính sách và quan sát kết quả để quyết định bước tiếp theo. Ở đây môi trường là câu hỏi và KB, hành động là các công cụ truy xuất, còn chính sách là một bảng luật. Agent của EAKWP chọn công cụ bằng luật, không gọi LLM ở bước chọn.

### 5.5.2. Kiến trúc Agent

| Thành phần | Vai trò |
| :--- | :--- |
| Nhận thức | Biến câu hỏi thành quan sát: dạng câu (đếm, thời gian, có/không, liệt kê, điều khoản), số Điều, thuộc tính một giá trị, thực thể KB |
| Chính sách | 9 luật NẾU–THÌ có ưu tiên, lưu thành nút `AgentRule` trong KB |
| Công cụ | Đọc dữ kiện trong KB, truy xuất vector, hybrid retrieval, từ chối |
| Vòng lặp | Nhận thức → chọn luật → hành động → quan sát, tối đa 4 bước, ghi vết từng bước |

*Bảng 5.7. Thành phần của Agent.*

![Kiến trúc Agent hỏi đáp](assets/vp/H5_1_kien_truc_tac_tu.png)

*Hình 5.6. Kiến trúc Agent.*

Bước nhận thức dùng bộ trích thực thể và bản thể của KB.

### 5.5.3. Bảng luật trong KB

Mỗi luật là một nút `AgentRule`; mỗi điều kiện là một thuộc tính, thuộc tính vắng nghĩa là không xét. Ở mỗi bước, Agent gửi quan sát và trạng thái làm tham số; truy vấn (Hình 5.7) trả về luật có độ ưu tiên cao nhất mà mọi điều kiện đều đúng.

```src
ai-service/app/knowledge_graph/cypher/09_inference.cypher:252-269 | // :name SELECT_AGENT_RULE
```

*Hình 5.7. Truy vấn chọn luật của Agent.*

| Ưu tiên | Luật | NẾU | THÌ |
| ---: | :--- | :--- | :--- |
| 1 | R1_cau_hoi_rong | Dưới 2 từ có nghĩa | từ chối |
| 2 | R2_tra_loi_xong | Lần truy xuất trước đã qua cổng bằng chứng | trả lời |
| 3 | R3_thuoc_tinh_mot_gia_tri | Hỏi giá trị thuộc tính một giá trị, đồ thị khả dụng, chưa tra | đọc dữ kiện trong KB |
| 4 | R4_thuoc_tinh_da_co | KB có giá trị được chấp nhận | trả lời |
| 5 | R5_dan_chieu_dieu_khoan | Câu nêu “Điều N”, đồ thị khả dụng | hybrid retrieval |
| 6 | R6_co_thuc_the_trong_kb | Có thực thể KB, cờ bật (mặc định tắt, mục 5.6) | hybrid retrieval |
| 7 | R7_mac_dinh_vector | Chưa thử công cụ nào | truy xuất vector |
| 8 | R8_thu_lai_mo_rong | Lần trước bị cổng từ chối, chưa thử hybrid retrieval | hybrid retrieval |
| 9 | R9_tu_choi | Mọi trường hợp còn lại | từ chối |

*Bảng 5.8. Chính sách của Agent.*

Hình 5.8 là chín nút `AgentRule` truy vấn trực tiếp trong Neo4j Browser: độ ưu tiên, tên luật, các điều kiện và hành động khớp với Bảng 5.8, vì bảng được lập từ chính các nút này (tệp `08_rules.cypher`).

![Luật Agent trong Neo4j](assets/neo4j/neo4j_luat_tac_tu.png)

*Hình 5.8. Các luật của Agent lưu thành nút AgentRule trong Neo4j.*

Luật R9 áp dụng cho mọi trường hợp còn lại; khi Neo4j không khả dụng, Agent không chọn công cụ cần đồ thị.

### 5.5.4. Vòng lặp và ghi vết

Mỗi bước được ghi vào vết xử lý. Vết được lưu cùng câu trả lời và hiện dưới câu trả lời trong mục “Cách hệ thống xử lý” cho quản trị viên; nhân viên không thấy mục này vì mã luật và thời gian từng bước chỉ có ý nghĩa khi vận hành, kiểm tra Agent. Bảng 5.9 nêu ba vết điển hình.

![Vòng lặp của Agent {h=9}](assets/vp/H5_2_vong_lap_tac_tu.png)

*Hình 5.9. Vòng lặp nhận thức – chọn luật – hành động – quan sát.*

| Câu hỏi | Chuỗi luật | Diễn giải |
| :--- | :--- | :--- |
| “Vốn điều lệ hiện nay của công ty là bao nhiêu?” | R3 → R4 | Không truy xuất văn bản; đọc dữ kiện được chấp nhận: 13.074.049.490.000 đồng theo Điều lệ 2026, kèm giá trị cũ đã bị thay thế |
| “Ngày 10/6/2015 công ty đổi tên thành gì?” | R7 → R8 → R2 | Qdrant không có đoạn qua cổng; hybrid retrieval tìm trang web của KB2 qua thực thể ngày (mục 4.6) |
| “Giá vàng hôm nay là bao nhiêu?” | R7 → R8 → R9 | Cả hai lần đều bị cổng từ chối; Agent từ chối thay vì đoán |

*Bảng 5.9. Vết xử lý của ba câu hỏi.*

Trên bộ 100 câu ở mục 5.7 (chạy không LLM), Agent đi theo các chuỗi luật ở Bảng 5.10, trung bình 0,78 giây mỗi câu (Bảng 5.14).

| Chuỗi luật | Số câu | Nhóm câu hỏi chủ yếu |
| :--- | ---: | :--- |
| R5 → R2 | 51 | 50 câu điều khoản (tài liệu tải lên, KB1) và 1 câu gốc |
| R7 → R2 | 17 | 15 câu gốc; 2 câu ngoài phạm vi bị trả lời nhầm |
| R7 → R8 → R2 | 17 | 15 câu web KB2; 1 câu gốc; 1 câu ngoài phạm vi |
| R7 → R8 → R9 | 13 | 12 câu ngoài phạm vi; 1 câu gốc |
| R3 → R4 | 2 | 2 câu thuộc tính một giá trị |

*Bảng 5.10. Chuỗi luật của Agent trên 100 câu.*

Cả 15 câu có đáp án chỉ nằm trên web KB2 được trả lời nhờ lần thử lại theo luật R8; đồng thời luật này cũng làm 1 câu ngoài phạm vi tìm được đoạn vượt cổng.

## 5.6. Học chính sách bằng học tăng cường

Việc chọn chiến lược truy xuất được mô hình hóa thành bài toán máy đánh bạc nhiều tay có ngữ cảnh (contextual multi-armed bandit):

- Ngữ cảnh $x$: dạng câu hỏi, có thực thể KB hay không, có số Điều hay không.
- Hành động $a$: một trong ba chiến lược truy xuất `flat_rag`, `graph_rag`, `hybrid_rag`.
- Phần thưởng $r = \mathbb{1}[\text{đạt}] - \lambda t$, với $t$ là độ trễ tính bằng giây và $\lambda = 0{,}02$.

> Công thức 5.1. $a_t = \arg\max_{a} \left[\, \bar{r}_{x,a} + \sqrt{\dfrac{2 \ln(n_x)}{n_{x,a}}} \,\right]$

Công thức 5.1 là quy tắc UCB1 [8], trong đó $\bar{r}_{x,a}$ là phần thưởng trung bình của hành động $a$ trong ngữ cảnh $x$, $n_x$ là số lần gặp ngữ cảnh $x$ và $n_{x,a}$ là số lần đã chọn $a$ trong ngữ cảnh đó. Phần thưởng lấy từ lần chạy thật trên bộ 26 câu gốc, mỗi câu đã được trả lời bằng cả ba chiến lược; UCB1 học qua 200 lượt và được đánh giá theo cách bỏ-một (leave-one-out).

| Chính sách | Phần thưởng trung bình |
| :--- | ---: |
| Luôn dùng vector | 0,595 |
| Luôn dùng đồ thị | 0,458 |
| Luôn dùng hybrid retrieval | 0,599 |
| Agent luật | 0,618 |
| Bandit UCB1, leave-one-out | 0,432 |
| Cận trên: biết trước nhánh tốt nhất | 0,749 |

*Bảng 5.11. Phần thưởng của các chính sách (26 câu, 200 lượt học).*

Agent luật đạt phần thưởng cao nhất trong các chính sách áp dụng được thực tế. Bandit đạt 0,432 do 26 câu chia vào 11 ngữ cảnh, nhiều ngữ cảnh chỉ có 1–2 câu. Câu có thực thể không được lợi rõ từ hybrid retrieval (bật R6 cho tỷ lệ đạt 69,2%, tắt R6 cho 73,1%); R6 được giữ trong bảng nhưng tắt mặc định.

## 5.7. Đánh giá đầu–cuối

### 5.7.1. Bộ câu hỏi và cách chấm

| Bộ | Số câu | Nội dung |
| :--- | ---: | :--- |
| Bộ toàn hệ thống | 100 | 26 câu gốc gán nhãn thủ công (18 có đáp án, 8 ngoài phạm vi) và 74 câu sinh từ cấu trúc KB: 30 điều khoản tài liệu tải lên, 20 điều khoản PDF của KB1, 15 mốc thời gian trên web KB2, 2 thuộc tính, 7 ngoài phạm vi |

*Bảng 5.12. Bộ đánh giá.*

Một câu được tính là đạt khi câu trả lời trích đúng đoạn chuẩn (đoạn vàng) và chứa đủ dữ kiện bắt buộc; với câu ngoài phạm vi, câu đạt khi hệ thống từ chối. Mọi lần đo chạy không có LLM, hệ thống trả trích đoạn nguyên văn; các con số phản ánh chất lượng truy xuất, Agent và chính sách bằng chứng. Các chỉ số xếp hạng MRR và Recall@k được tính theo Công thức 3.6 và 3.7. Tỷ lệ đạt của từng nhóm được so với một ngưỡng sàn; có nhóm dưới sàn thì bản phát hành bị chặn. Ngưỡng sàn là chốt chống thụt lùi chứ không phải chỉ tiêu: các ngưỡng được đặt từ lần chạy ngày 27/11 (92/100) trừ đi một khoảng nhỏ, chỉ được nâng lên khi kết quả tốt hơn và không bao giờ hạ xuống để một thay đổi được đi qua.

Bộ câu này không hoàn toàn độc lập với quá trình xây dựng. Cổng điểm mặc định −1,5 được đặt từ một bộ câu hỏi thử ban đầu và không dò lại trên bộ đánh giá. Ngược lại, cổng −1,0 cho tài liệu tham khảo bên ngoài và một số quyết định khác (giữ dấu, tắt luật chủ đề, áp ngưỡng từ chối) được đưa ra sau khi xem kết quả trên chính bộ này. Vì vậy, kết quả dưới đây là ước lượng lạc quan; muốn có số liệu tổng quát hóa cần một bộ câu hỏi độc lập (phần Kết luận).

### 5.7.2. Kết quả trên bộ 100 câu

Bảng 5.13 nêu chỉ số, đo ngày 28/11/2026, của cấu hình đang triển khai là Agent; so sánh bốn cấu hình theo nhóm câu hỏi ở Bảng 4.13.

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

*Bảng 5.13. Kết quả của Agent trên bộ 100 câu.*

Hình 5.10 so tỷ lệ đạt của từng nhóm với ngưỡng sàn (vạch đen). Ba nhóm sinh từ cấu trúc KB và nhóm thuộc tính đạt tuyệt đối; câu gốc đạt 14/18 (0,78, sàn 0,70), câu ngoài phạm vi đạt 12/15 (0,80), đúng bằng sàn; toàn bộ đạt 93/100, trên sàn 0,90. Con số 93/100 cần được đọc cùng thành phần của bộ câu: 67 câu có đáp án sinh theo mẫu đều đạt, còn trên 18 câu tự nhiên có đáp án, hệ thống đạt 14 câu.

Hai chỉ số từ chối cho thấy các cổng bằng chứng đang nghiêng về phía trả lời: chỉ 1/85 câu có đáp án bị từ chối nhầm, nhưng 3/15 câu ngoài phạm vi vẫn được trả lời từ đoạn gần chủ đề (mục 5.7.4). Với trợ lý nội bộ, đánh đổi này chấp nhận được vì mỗi câu trả lời kèm trích dẫn để người dùng tự kiểm tra; nâng ngưỡng sẽ giảm trả lời sai nhưng làm tăng từ chối nhầm. Bảng 5.13 cũng chỉ đo truy xuất và trích dẫn: các lần chạy tắt LLM để kết quả lặp lại được, nên chất lượng câu văn do LLM viết chưa được chấm, mà chỉ được bước kiểm định (mục 4.3.2) giữ lại.

![Tỷ lệ đạt theo nhóm](assets/charts/H6_ty_le_dat_nhom.png)

*Hình 5.10. Tỷ lệ đạt theo nhóm so với ngưỡng sàn.*

### 5.7.3. Độ trễ

Yêu cầu phi chức năng của dự án là thời gian trả lời có trung vị không quá 5 s và p95 không quá 10 s; Bảng 5.14 là số đo thực tế.

| Phép đo | Thời gian | p95 |
| :--- | ---: | ---: |
| Không LLM, bộ 100 câu | 0,78 s (trung bình) | — |
| Có LLM, người dùng thật, ngày 28/11 (21 câu) | 3,6 s (trung vị) | 5,8 s |

*Bảng 5.14. Độ trễ đo được.*

Phần lớn thời gian là chờ LLM; truy xuất, chấm lại và Agent tốn dưới 1 giây. Các số đo lấy trên CPU của máy cá nhân.

### 5.7.4. Phân tích bảy câu chưa đạt

Bảy câu chưa đạt gồm ba câu ngoài phạm vi bị trả lời nhầm (q003, q004, q009), ba câu trích sai đoạn (q013, q014, q020) và một câu bị từ chối nhầm (q017); từng câu và nguyên nhân ở Bảng D.2 (Phụ lục D.2). Ba câu ngoài phạm vi đều là câu gần chủ đề: đoạn được chọn đúng dạng thông tin (số lượng, tỷ lệ, thời hạn) và cùng từ vựng quản trị công ty, nhưng nói về một đối tượng khác với câu hỏi. Hướng khắc phục là cho bộ kiểm định LLM xét “tài liệu có trả lời đúng câu này không”. Hai câu q014, q020 cần mở rộng truy vấn bằng tên gọi khác trong bản thể (“mật khẩu” ↔ “bí mật chứng thực”) hoặc mô hình nhúng lớn hơn.

### 5.7.5. Kiểm thử phần mềm

Kiểm thử tự động gồm 640 ca trên bảy thành phần (JUnit 5 và Spring Boot Test cho api-gateway và bốn dịch vụ Java, pytest cho ai-service, Vitest cho frontend), tất cả đạt ở lần chạy ngày 04/12/2026; số ca của từng thành phần ở Bảng D.3 (Phụ lục D.2). Kiểm thử của các dịch vụ Java, ai-service và frontend chạy tự động ở mỗi lần đẩy mã; đánh giá toàn hệ thống chạy trước mỗi lần phát hành.

## 5.8. KẾT LUẬN

Chương đã trình bày luồng hỏi đáp qua các thành phần của hệ thống, trong đó một mã đoạn dùng chung xuyên qua PostgreSQL, Qdrant và Neo4j (K1). Quyền được kiểm tra ở cửa vào, tài liệu được lọc ngay trong truy vấn, và phần lớn dịch vụ chạy được nhiều bản sao (K2). Chỉ tài liệu đã được duyệt mới làm căn cứ trả lời; nhãn quản trị quyết định thứ tự ưu tiên, cảnh báo nguồn bên ngoài và nhà cung cấp LLM; hệ thống nhận sáu định dạng tệp và sửa 3.284 lỗi dấu OCR (K3). Agent dùng 9 luật lưu trong KB và ghi vết từng quyết định (K4). Bandit UCB1 đạt 0,432 so với 0,618 của Agent luật trên 26 câu (K5). Tầng sinh dùng chuỗi mô hình lọc theo độ mật và luôn có đường trả trích đoạn (K6). Trên bộ 100 câu, Agent đạt 93/100, mọi nhóm qua ngưỡng sàn, trên 18 câu tự nhiên đạt 14 câu; 640 ca kiểm thử tự động chạy ở mỗi lần đẩy mã (K7).

<!-- PAGEBREAK -->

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

Bảng KL.1. Đối chiếu mục tiêu và kết quả.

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

# TÀI LIỆU THAM KHẢO

[1] P. Lewis et al., *Retrieval-augmented generation for knowledge-intensive NLP tasks*, in Advances in Neural Information Processing Systems 33 (NeurIPS 2020), 2020, pp. 9459–9474. [Trực tuyến]. Địa chỉ: https://arxiv.org/abs/2005.11401 (truy cập ngày 05/12/2026).

[2] D. Edge et al., *From local to global: A graph RAG approach to query-focused summarization*, arXiv:2404.16130, 2024. [Trực tuyến]. Địa chỉ: https://arxiv.org/abs/2404.16130 (truy cập ngày 05/12/2026).

[3] C. Richardson, *A pattern language for microservices* (các mẫu Database per service, API gateway, Transactional outbox), Microservice Architecture. [Trực tuyến]. Địa chỉ: https://microservices.io/patterns/index.html (truy cập ngày 05/12/2026).

[4] A. Vaswani et al., *Attention is all you need*, in Advances in Neural Information Processing Systems 30 (NIPS 2017), Long Beach, CA, USA, 2017, pp. 5998–6008. [Trực tuyến]. Địa chỉ: https://papers.nips.cc/paper/7181-attention-is-all-you-need.pdf (truy cập ngày 05/12/2026).

[5] N. Reimers and I. Gurevych, *Sentence-BERT: Sentence embeddings using Siamese BERT-networks*, in Proc. EMNLP-IJCNLP 2019, Hong Kong, China, 2019, pp. 3982–3992. [Trực tuyến]. Địa chỉ: https://aclanthology.org/D19-1410.pdf (truy cập ngày 05/12/2026).

[6] A. Hogan et al., *Knowledge graphs*, ACM Computing Surveys, vol. 54, no. 4, Art. no. 71, 2021. [Trực tuyến]. Địa chỉ: https://arxiv.org/abs/2003.02320 (truy cập ngày 05/12/2026).

[7] Object Management Group, *OMG Unified Modeling Language (OMG UML), Version 2.5.1*, tài liệu số formal/2017-12-05, Needham, MA, USA: OMG, 2017. [Trực tuyến]. Địa chỉ: https://www.omg.org/spec/UML/2.5.1/PDF (truy cập ngày 05/12/2026).

[8] P. Auer, N. Cesa-Bianchi, and P. Fischer, *Finite-time analysis of the multiarmed bandit problem*, Machine Learning, vol. 47, no. 2–3, pp. 235–256, 2002. [Trực tuyến]. Địa chỉ: https://homes.di.unimi.it/~cesabian/Pubblicazioni/ml-02.pdf (truy cập ngày 05/12/2026).

[9] L. Wang, N. Yang, X. Huang, L. Yang, R. Majumder, and F. Wei, *Multilingual E5 text embeddings: A technical report*, arXiv:2402.05672, 2024. [Trực tuyến]. Địa chỉ: https://arxiv.org/abs/2402.05672 (truy cập ngày 05/12/2026).

[10] L. Bonifacio, V. Jeronymo, H. Q. Abonizio, I. Campiotti, M. Fadaee, R. Lotufo, and R. Nogueira, *mMARCO: A multilingual version of the MS MARCO passage ranking dataset*, arXiv:2108.13897, 2021. [Trực tuyến]. Địa chỉ: https://arxiv.org/abs/2108.13897 (truy cập ngày 05/12/2026).

[11] BKAI Research Center, Đại học Bách khoa Hà Nội, *vietnamese-bi-encoder* (thẻ mô hình), Hugging Face. [Trực tuyến]. Địa chỉ: https://huggingface.co/bkai-foundation-models/vietnamese-bi-encoder (truy cập ngày 05/12/2026).

[12] G. V. Cormack, C. L. A. Clarke, and S. Büttcher, *Reciprocal rank fusion outperforms Condorcet and individual rank learning methods*, in Proc. 32nd Int. ACM SIGIR Conf. Research and Development in Information Retrieval, Boston, MA, USA, 2009, pp. 758–759. [Trực tuyến]. Địa chỉ: https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf (truy cập ngày 05/12/2026).

<!-- PAGEBREAK -->

# PHỤ LỤC

Phụ lục gồm các biểu đồ và bảng chi tiết bổ sung cho chính văn: Phụ lục A cho phần phân tích ở Chương 2 (yêu cầu phi chức năng, triển khai, use case chi tiết, kịch bản, biểu đồ tuần tự, hoạt động, trạng thái và lớp phân tích của bốn chức năng chính còn lại), Phụ lục B cho phần thiết kế ở Chương 2 (tầng, lớp thực thể và sơ đồ thực thể – quan hệ của từng dịch vụ, ràng buộc dữ liệu, API), Phụ lục C cho Chương 4 (vị trí lưu trữ và mã nối với KB, các tệp Cypher, đồ thị minh họa, mã luồng RAG, ví dụ hợp nhất mờ và mâu thuẫn vốn điều lệ), Phụ lục D cho Chương 5 và 6 (đọc tệp không phải PDF, trang giám sát AI, hàng đợi đề xuất, các câu chưa đạt, kiểm thử tự động, ảnh màn hình bổ sung). Mọi biểu đồ UML được vẽ bằng Visual Paradigm; tệp dự án nằm trong thư mục `assets/vp` của mã nguồn đồ án.

## A. BỔ SUNG CHO PHẦN PHÂN TÍCH

### A.1. Yêu cầu phi chức năng

| Nhóm | Yêu cầu | Cách đáp ứng |
| :--- | :--- | :--- |
| Bảo mật | Chỉ người đã xác thực được gọi API; mật khẩu không lưu dạng rõ; khóa tài khoản hay đổi vai trò có hiệu lực ngay | JWT ký HMAC, hạn 1 giờ; mật khẩu băm BCrypt, mật khẩu tạm phải đổi ở lần đăng nhập đầu; api-gateway hỏi identity-service trước mỗi yêu cầu có token (mục 2.3.3) |
| Bảo mật | Quên mật khẩu không làm lộ email; dịch vụ nội bộ không bị gọi từ ngoài | Trang “Quên mật khẩu” luôn trả cùng một câu, tối đa 3 yêu cầu/giờ; chỉ frontend và api-gateway mở cổng, đường dẫn nội bộ đòi hỏi `X-Internal-Token` |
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
| `ai-service` | FastAPI, Python 3.11 | 8001 | Qdrant, Neo4j, mô hình nhúng | Trích xuất, nhúng, truy xuất, Agent |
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

Trên Hình 2.1, module này gồm ba use case: Giám sát truy vấn AI, Quản trị cơ sở tri thức đồ thị (trong đó có chạy bộ đánh giá truy xuất với bốn cấu hình) và Duyệt câu hỏi đề xuất do người dùng đánh giá tốt. Chúng không thuộc năm chức năng chính nên không vẽ biểu đồ riêng.

#### M6. Nghiệp vụ văn phòng

![Use case M6](assets/vp/H2_8b_uc_van_phong.png)

*Hình A.8. Use case module Nghiệp vụ văn phòng.*

Người dùng gửi đơn nghỉ phép (chỉ đếm ngày làm việc, phép năm mặc định 12 ngày, phần vượt số dư là nghỉ không lương), xem số dư và hủy đơn còn chờ; quản lý trực tiếp duyệt hoặc từ chối, không ai tự duyệt đơn của mình. Người dùng gửi yêu cầu IT kèm tệp đến 10 MB và được AI đề xuất nhóm, mức ưu tiên; Hỗ trợ IT tiếp nhận, xử lý với gợi ý các bước từ kho tri thức; người gửi xác nhận đóng hoặc mở lại. Thông báo được đẩy qua WebSocket; quản lý xem thống kê nghỉ phép và yêu cầu IT của nhân viên mình.

### A.5. Kịch bản của hai chức năng chính còn lại

#### Kịch bản Đăng nhập

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng |
| Trước / sau | Có tài khoản do quản trị viên cấp, chưa đăng nhập / Trình duyệt giữ JWT hạn 1 giờ, mở trang Tổng quan (mọi vai trò); tải lại trang thì ở nguyên trang đang xem |
| Luồng chuẩn | 1. Nhập email, mật khẩu.<br>2. `POST /api/auth/login` qua gateway tới identity-service.<br>3. `AuthService` tìm người dùng theo email.<br>4. So khớp BCrypt.<br>5. Kiểm tra tài khoản còn hoạt động.<br>6. `JwtService` sinh JWT.<br>7. Trả `token`, `role`, `fullName`, `mustChangePassword`.<br>8. Giao diện lưu phiên và mở trang Tổng quan, không quay lại trang của phiên trước (phiên đó có thể thuộc vai trò khác). |
| Ngoại lệ | 3a/4a. Sai email hoặc mật khẩu: `401` “Email hoặc mật khẩu không đúng.”<br>5a. Tài khoản bị khóa: `403` “Tài khoản đã bị khóa.”<br>8a. `mustChangePassword = true`: chuyển tới trang đổi mật khẩu; mọi API khác trả `403 PASSWORD_CHANGE_REQUIRED`.<br>8b. Token hết hạn hoặc cấp trước lần đổi mật khẩu gần nhất: `401`, về trang đăng nhập.<br>Quên mật khẩu: bấm “Quên mật khẩu?”, gửi email (`POST /api/auth/forgot-password`, luôn `202`); quản trị viên xác minh và cấp mật khẩu tạm, người dùng đăng nhập theo nhánh 8a. |

*Bảng A.3. Kịch bản chức năng đăng nhập.*

#### Kịch bản Gửi và xử lý yêu cầu IT

| Mục | Nội dung |
| :--- | :--- |
| Tác nhân | Người dùng (gửi); Hỗ trợ IT (xử lý); Dịch vụ AI |
| Trước / sau | Đăng nhập / Yêu cầu có mã `IT-<năm>-<số>`, đi qua `OPEN → IN_PROGRESS → RESOLVED → CLOSED`; mỗi bước ghi `approvals` và báo người liên quan |
| Luồng chuẩn | 1. Mở Yêu cầu IT, tab Tạo yêu cầu; nhập tiêu đề, mô tả, có thể đính kèm tệp.<br>2. Bấm Phân tích bằng AI: `POST /api/it-requests/classify-preview`; ai-service chấm theo từ khóa, độ tin cậy dưới 0,6 thì hỏi LLM; trả nhóm, mức ưu tiên, độ tin cậy.<br>3. Người gửi áp dụng hoặc sửa đề xuất, bấm Gửi (`POST /api/it-requests`); đề xuất của AI được lưu kèm để đo độ chính xác.<br>4. Lưu yêu cầu `OPEN`, báo nhóm Hỗ trợ IT.<br>5. Hỗ trợ IT bấm Tiếp nhận (`PATCH .../assign`): `IN_PROGRESS`, người gửi được báo.<br>6. Bấm Gợi ý xử lý: Agent hỏi đáp tìm các bước trong kho tri thức, có trích dẫn.<br>7. Ghi cách xử lý, bấm Xử lý xong (`.../resolve`): `RESOLVED`, người gửi được báo.<br>8. Người gửi xác nhận đóng (`CLOSED`) hoặc mở lại (`REOPENED`). |
| Ngoại lệ | 2a. AI không phản hồi: trả `UNCLASSIFIED`, người gửi tự chọn.<br>3a. Thiếu tiêu đề, mô tả hoặc nhóm sai: `400`.<br>3b. Tệp đính kèm quá 10 MB: yêu cầu vẫn được tạo, giao diện báo chưa tải được tệp.<br>5a. Yêu cầu đã có người khác nhận: `409`.<br>6a. Kho tri thức không có nội dung phù hợp: danh sách kiểm tra theo nhóm, ghi rõ không có trích dẫn.<br>7a. Người xử lý không phải người đã nhận: `403`. |

*Bảng A.4. Kịch bản chức năng yêu cầu IT.*

### A.6. Biểu đồ lớp phân tích của hai chức năng chính còn lại

Ở chức năng đăng nhập, `LoginPage` có ô nhập email, mật khẩu và ghi chú khi quên mật khẩu (`inEmail`, `inPassword`, `inNote`); tài khoản còn mật khẩu tạm được chuyển sang `ChangePasswordForm`. Đăng nhập, tạo và kiểm tra token, kiểm tra mật khẩu và đổi mật khẩu là phương thức của `User`; yêu cầu khi quên mật khẩu là `PasswordResetRequest.request()`.

![Biểu đồ lớp phân tích của chức năng Đăng nhập](assets/vp/PT_5_bce_dang_nhap.png)

*Hình A.9. Biểu đồ lớp phân tích chức năng đăng nhập.*

Ở chức năng yêu cầu IT, người dùng tạo và theo dõi yêu cầu ở `TicketsPage`, nơi AI đề xuất nhóm và mức ưu tiên (`outClassification`); nhân viên hỗ trợ IT tiếp nhận, phân loại lại, giải quyết và đóng yêu cầu ở `TicketQueuePage`. Các phương thức về yêu cầu nằm ở `Ticket`; mỗi quyết định được ghi bằng `Approval.record()` và báo bằng `Notification.notifyUser()`.

![Biểu đồ lớp phân tích của chức năng Gửi và xử lý yêu cầu IT](assets/vp/PT_7_bce_yeu_cau_it.png)

*Hình A.10. Biểu đồ lớp phân tích chức năng yêu cầu IT.*

### A.7. Biểu đồ hoạt động và biểu đồ trạng thái của hai chức năng chính còn lại

#### Đăng nhập

![Hoạt động đăng nhập](assets/vp/HD_dang_nhap.png)

*Hình A.11. Biểu đồ hoạt động chức năng đăng nhập.*

#### Gửi và xử lý yêu cầu IT

![Hoạt động yêu cầu IT](assets/vp/HD_yeu_cau_it.png)

*Hình A.12. Biểu đồ hoạt động chức năng yêu cầu IT.*

Đề xuất của AI chỉ là gợi ý: người gửi quyết định nhóm và mức ưu tiên cuối cùng, đề xuất được lưu kèm yêu cầu để đo độ chính xác.

Yêu cầu IT (Hình A.13) có vòng mở lại: yêu cầu đã xử lý hoặc đã đóng được người gửi mở lại thì quay về hàng đợi.

![Trạng thái yêu cầu IT](assets/vp/TT_yeu_cau_it.png)

*Hình A.13. Biểu đồ trạng thái của yêu cầu IT (`it_tickets`).*

### A.8. Biểu đồ tuần tự của hai chức năng chính còn lại

#### Đăng nhập

![Tuần tự đăng nhập](assets/vp/H2_9_tuan_tu_dang_nhap.png)

*Hình A.14. Biểu đồ tuần tự chức năng đăng nhập.*

#### Gửi và xử lý yêu cầu IT

![Tuần tự gửi yêu cầu IT](assets/vp/SQ_yeu_cau_it_gui.png)

*Hình A.15. Biểu đồ tuần tự chức năng yêu cầu IT (1): gửi yêu cầu.*

![Tuần tự xử lý yêu cầu IT {xoay}](assets/vp/SQ_yeu_cau_it_xu_ly.png)

*Hình A.16. Biểu đồ tuần tự chức năng yêu cầu IT (2): xử lý.*

## B. BỔ SUNG CHO PHẦN THIẾT KẾ

### B.1. Tầng, lớp và phụ thuộc

| Tầng | Lớp (dịch vụ Java / ai-service) | Phương thức chính | Phụ thuộc được phép |
| :--- | :--- | :--- | :--- |
| 1. Trình bày | `LoginPage`, `ChatPage`, `SearchPage`, `DocumentsPage`, `UploadPage`, `UsersPage`, `LeavePage`, `ApprovalsPage`, `TicketsPage`, `TicketQueuePage` (React) | `chatApi.ask`, `documentsApi.*`, `leaveApi.*`, `ticketsApi.*` | Chỉ REST và WebSocket qua api-gateway |
| 2. API | api-gateway; `AuthController`, `UserController`, `DocumentController`, `AiGatewayController`, `LeaveController`, `TicketController`, `NotificationController` / router `chat`, `search`, `extract`, `ingest`, `tickets`, `knowledge_graph` | `login`, `upload`, `setCurrent`, `chat`, `approve`, `assign` / `ask_document_question`, `ingest_chunks`, `classify` | Tầng 3; quyền qua cấu hình bảo mật, `X-Internal-Token` |
| 3. Nghiệp vụ | `AuthService`, `UserService`, `DocumentService`, `DocumentReviewService`, `IngestionQueue`, `IngestionService`, `AiGatewayService`, `LeaveService`, `TicketService`, `NotificationService` / `RuleBasedAgent`, `RAGService`, `answer_policy`, `tickets` | `upload`, `approve`, `process`, `chat`, `create`, `approversOf` / `ask`, `retrieve_hits`, `classify`, `suggest` | Tầng 4 |
| 4. Truy cập dữ liệu, tích hợp | `*Repository`, `AiParseClient`, `AiIngestClient`, `AiGatewayClient`, `AiRateLimiter`, `PdfProcessor`, `EventPublisher`, `OutboxRelay`, `UserDirectorySync` / `VectorRetriever`, `EmbeddingService`, `RerankerService`, `QdrantService`, `Neo4jStore`, `llm_client` | `parse`, `ingest`, `allow`, `publish` / `search`, `rerank`, `graph_candidates`, `chat_completion` | Tầng 5 |
| 5. Lưu trữ | PostgreSQL (4 CSDL), Redis, RabbitMQ, kho tệp / Qdrant, Neo4j, API LLM | JPA, `INCR`, AMQP / HTTP, Bolt + Cypher, HTTPS | Không phụ thuộc ngược |

*Bảng B.1. Tầng, lớp, phương thức chính và phụ thuộc được phép.*

### B.2. Biểu đồ lớp thiết kế bổ sung

Các biểu đồ dưới đây theo quy ước của mục 2.3.6: màn hình, controller, lớp truy cập dữ liệu và lớp thực thể; lớp nghiệp vụ không được vẽ, đường gọi qua nó ở Bảng B.2, Bảng B.3 và các biểu đồ tuần tự. Hình B.1 là phần còn lại của chức năng hỏi đáp (mục 2.4): `ChatPage` gọi `ChatHistoryController` để xem, xóa phiên và đánh giá câu trả lời, dùng `ChatSessionRepository` và `ChatMessageRepository`; `CitationModal` lấy trang có tô sáng từ `DocumentController.chunkHighlightedPdf` của document-service, dùng repository của tài liệu và phiên bản.

![Biểu đồ lớp thiết kế lịch sử hỏi đáp và trích dẫn](assets/vp/TK2_6_lop_backend_lich_su_hoi_dap.png)

*Hình B.1. Biểu đồ lớp thiết kế lịch sử hỏi đáp và trích dẫn.*

Hình B.2 là phần duyệt của chức năng tải lên, nạp và duyệt tài liệu (mục 2.5): `ReviewQueuePage` và `GovernancePanel` gọi `DocumentReviewController` để xem hàng chờ, phê duyệt hoặc từ chối một phiên bản. Phê duyệt gửi nhiệm vụ vào hàng đợi nạp, nên controller cũng phụ thuộc đủ bốn repository và hai client gọi ai-service như Hình 2.14.

![Biểu đồ lớp thiết kế duyệt tài liệu {xoay}](assets/vp/TK2_3_lop_backend_duyet_tai_lieu.png)

*Hình B.2. Biểu đồ lớp thiết kế duyệt tài liệu.*

Ở chức năng đăng nhập (Hình B.3), `LoginPage` gọi `AuthController` để đăng nhập và gửi yêu cầu cấp lại mật khẩu, `ChangePasswordForm` gọi `MeController.changePassword`. Các controller dùng `UserRepository` để tìm và lưu người dùng, `PasswordResetRequestRepository` để giới hạn số yêu cầu (`countByUserIdAndRequestedAtAfter`) và tìm yêu cầu đang chờ; việc so mật khẩu, cấp token và kiểm tra mật khẩu mới nằm ở `AuthService`, `JwtService`, `ProfileService` và `PasswordPolicy`.

![Biểu đồ lớp thiết kế đăng nhập](assets/vp/TK2_5_lop_backend_dang_nhap.png)

*Hình B.3. Biểu đồ lớp thiết kế chức năng đăng nhập.*

Ở chức năng yêu cầu IT (Hình B.4), `TicketsPage` và `TicketQueuePage` gửi yêu cầu tới `TicketController`. Controller dùng `TicketAttachmentStore` để lưu và mở tệp đính kèm, `AiGatewayClient` để gọi ai-service đề xuất nhóm, mức ưu tiên (`/api/v1/tickets/classify`) và gợi ý cách xử lý (`/api/v1/tickets/suggest`), cùng bốn repository của yêu cầu, quyết định, thông báo và người dùng. Quy tắc `readable` (chỉ người gửi và bộ phận IT xem yêu cầu) và `requireHandler` (chỉ bộ phận IT xử lý) nằm ở `TicketService`.

![Biểu đồ lớp thiết kế yêu cầu IT](assets/vp/TK2_9_lop_backend_yeu_cau_it.png)

*Hình B.4. Biểu đồ lớp thiết kế chức năng yêu cầu IT.*

### B.3. Truy vết từ chức năng sang thiết kế

| Chức năng | Lớp phân tích (biên; điều khiển; thực thể) | Lớp thiết kế (giao diện → controller → service → truy cập dữ liệu) | API | Dữ liệu |
| :--- | :--- | :--- | :--- | :--- |
| Hỏi đáp có trích dẫn | `ChatPage`, `CitationModal`, `llm_client`; `ChatHistoryService`, `AiGatewayService`, `RuleBasedAgent`, `RAGService`, `DocumentService`; `ChatSession`, `ChatMessage`, `ChatCitation`, `AiAuditLog`, `Document`, `Chunk`, `Claim`, `AgentRule` | `ChatPage` → `AiGatewayController` → `AiGatewayService`, `ChatHistoryService` → `AiGatewayClient`, `AiAuditLogRepository`; ai-service: `RuleBasedAgent` → `RAGService` → `VectorRetriever`, `Neo4jStore` | `POST /api/ai/chat` → `/api/v1/chat/ask` | `chat_sessions`, `chat_messages`, `chat_citations`, `ai_audit_logs`; Qdrant, Neo4j |
| Tải lên, nạp và duyệt tài liệu | `UploadPage`, `ReviewQueuePage`, `GovernancePanel`, `AiParseClient`, `AiIngestClient`; `DocumentService`, `DocumentReviewService`, `IngestionQueue`, `IngestionService`; `Document`, `DocumentVersion`, `DocumentChunk`, `IngestionTask` | `UploadPage`, `ReviewQueuePage` → `DocumentController`, `DocumentReviewController`, `IngestionController` → `DocumentService`, `DocumentReviewService`, `IngestionService` → các repository tài liệu, `AiParseClient`, `AiIngestClient` | `POST /api/documents/upload`; `POST /versions/{id}/approve`, `/reject`; `GET /api/ai/status/{taskId}` | `documents`, `document_versions`, `ingestion_tasks`, `document_chunks`; Qdrant, Neo4j |
| Gửi và duyệt đơn nghỉ phép | `LeavePage`, `ApprovalsPage`; `LeaveService`, `ApprovalLog`, `NotificationService`; `User`, `LeaveRequest`, `Approval`, `Notification` | `LeavePage`, `ApprovalsPage` → `LeaveController` → `LeaveService`, `NotificationService` → `LeaveRequestRepository`, `ApprovalRepository`, `NotificationRepository` | `POST /api/leave-requests`; `PATCH /{id}/approve`, `/reject`, `/cancel` | `leave_requests`, `approvals`, `notifications`, `user_directory` |

*Bảng B.2. Truy vết ba chức năng của Chương 2.*

| Chức năng | Lớp phân tích (biên; điều khiển; thực thể) | Lớp thiết kế (giao diện → controller → service → truy cập dữ liệu) | API | Dữ liệu |
| :--- | :--- | :--- | :--- | :--- |
| Đăng nhập | `LoginPage`, `ChangePasswordForm`; `AuthService`, `JwtService`, `AccountCheckController`, `ProfileService`, `PasswordPolicy`, `PasswordResetService`; `User`, `PasswordResetRequest` | `LoginPage`, `ChangePasswordPage` → `AuthController`, `MeController` → `AuthService`, `ProfileService`, `PasswordResetService`, `JwtService` → `UserRepository`, `PasswordResetRequestRepository` | `POST /api/auth/login`, `/forgot-password`; `PATCH /api/me/password` | `users`, `password_reset_requests` |
| Gửi và xử lý yêu cầu IT | `TicketsPage`, `TicketQueuePage`, `AiGatewayClient`; `TicketService`, `TicketAttachmentStore`, `ApprovalLog`, `NotificationService`; `User`, `Ticket`, `Approval`, `Notification` | `TicketsPage`, `TicketQueuePage` → `TicketController` → `TicketService`, `NotificationService` → `TicketRepository`, `ApprovalRepository`; ai-service phân loại và gợi ý xử lý | `POST /api/it-requests`, `/classify-preview`; `PATCH /{id}/assign`, `/resolve`, `/close`, `/reopen` | `it_tickets`, `approvals`, `notifications` |

*Bảng B.3. Truy vết hai chức năng ở Phụ lục A.*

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
| `document_chunks`, `ingestion_tasks` | `chunk_id` UNIQUE; FK → phiên bản | `chunk_id` dùng chung ở ba kho; `section_path` ví dụ “Chương IV > Điều 16”; `kind` ∈ {PROCESS, REINDEX, PUBLISH}, `step` từ 0 đến 5 |
| `ai_audit_logs` | — | `action` ∈ {CHAT, SEARCH}; `status` ∈ {OK, ERROR, RATE_LIMITED}; câu hỏi đã che dữ liệu cá nhân |
| `chat_messages`, `chat_citations`, `qa_suggestions` | FK CASCADE; `message_id` của đề xuất UNIQUE | `status` ∈ {ANSWERED, REFUSED}; `feedback` ∈ {−1, 1}; trích dẫn lưu đoạn như lúc trả lời |
| `leave_requests` | `CHECK end_date ≥ start_date`, `total_days > 0`, `0 ≤ unpaid_days ≤ total_days` | `status` ∈ {PENDING, APPROVED, REJECTED, CANCELLED}; `version` chống hai người quyết định cùng lúc |
| `it_tickets` | `ticket_code` UNIQUE; `CHECK` mức ưu tiên, trạng thái | Mã `IT-<năm>-<số>` lấy từ sequence; `ai_*` giữ đề xuất của AI để so với lựa chọn cuối |

*Bảng B.4. Ràng buộc và miền giá trị của các bảng.*

#### Cấu trúc dữ liệu trong Qdrant, Redis và Neo4j

| Trường payload | Nguồn | Dùng để |
| :--- | :--- | :--- |
| `chunk_id`, `content` | `document_chunks` | Trả về đoạn, nối lại PostgreSQL |
| `document_id`, `document_code`, `title`, `document_type` | `documents` | Lọc theo tài liệu, hiển thị nguồn |
| `version_id`, `version_number` | `document_versions` | Xóa vector của một phiên bản |
| `allowed_roles`, `authority`, `domain`, `sensitivity` | `documents` | Lọc quyền, ưu tiên nội bộ, chọn nhà cung cấp LLM |
| `file_format`, `page_start`, `page_end`, `chunk_index`, `section_path` | `document_versions`, `document_chunks` | Trích dẫn theo trang (PDF) hoặc theo mục (định dạng khác) |

*Bảng B.5. Payload của một điểm trong Qdrant.*

![Cấu trúc Qdrant và Redis](assets/vp/CSDL_qdrant_redis.png)

*Hình B.9. Cấu trúc dữ liệu trong Qdrant và Redis.*

Redis giữ ba loại khóa. `ai:rate:{email}:{phút}` đếm số yêu cầu của một người trong một phút và tự hết hạn sau hai phút. `ai:answers:{sha256}` lưu câu trả lời trong 24 giờ; giá trị băm được tính từ phiên bản chỉ mục, vai trò, câu hỏi đã chuẩn hóa và phạm vi tài liệu. `ai:answers:version` là số phiên bản chỉ mục, tăng lên mỗi khi có sự kiện `document.index-changed`.

Lược đồ đồ thị của Neo4j (các loại nút, quan hệ và ba tầng dữ liệu, bản thể, luật) được trình bày ở mục 4.4.2.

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

*Bảng B.6. API công khai qua api-gateway (1): identity-service và document-service.*

| Nhóm | Phương thức và đường dẫn | Dịch vụ | Quyền |
| :--- | :--- | :--- | :--- |
| AI | `POST /api/ai/chat`, `/api/ai/search`; `GET /api/ai/scopes`, `/api/ai/health` | assistant | Đăng nhập, 30 lần/phút |
| | `GET /api/ai/audit`, `/api/ai/monitoring` | assistant | ADMIN |
| Lịch sử | `GET`, `DELETE /api/chat/sessions[/{id}]`; `POST /api/chat/messages/{id}/feedback` | assistant | Chủ hội thoại |
| Đề xuất | `GET /api/knowledge/suggestions`; `POST /{id}/accept`, `/reject`; `GET /export` | assistant | MANAGER, ADMIN |
| Nghỉ phép | `GET`, `POST /api/leave-requests`; `GET /balance`, `/{id}/history`; `PATCH /{id}/cancel` | workplace | Đăng nhập (đơn của mình) |
| | `PATCH /api/leave-requests/{id}/approve`, `/reject` | workplace | MANAGER (quản lý trực tiếp), ADMIN |
| Yêu cầu IT | `GET`, `POST /api/it-requests`; `POST /classify-preview`, `/{id}/attachment`; `PATCH /{id}/close`, `/reopen`; `GET /{id}/history` | workplace | Đăng nhập (yêu cầu của mình) |
| | `PATCH /api/it-requests/{id}/assign`, `/resolve`, `/classify`; `GET /{id}/suggestions` | workplace | IT_SUPPORT, ADMIN |
| Thông báo, thống kê | `GET /api/notifications`, `PATCH /{id}/read`, `/read-all`, WebSocket `/ws/notifications`; `GET /api/reports/summary` | workplace | Đăng nhập; MANAGER, ADMIN |

*Bảng B.7. API công khai qua api-gateway (2): assistant-service và workplace-service.*

### B.7. Bố cục giao diện

Giao diện là ứng dụng trang đơn viết bằng React, gồm thanh điều hướng bên trái theo vai trò, thanh tiêu đề, vùng nội dung và thanh trạng thái dịch vụ AI (Hình B.10). Mọi vai trò có Tổng quan, Trợ lý AI, Tìm kiếm, Kho tài liệu, Nghỉ phép, Yêu cầu IT và Hồ sơ; Quản lý có thêm Tải tài liệu, Phê duyệt nghỉ phép, Đề xuất và Thống kê; Hỗ trợ IT có Hàng đợi IT; Quản trị viên có thêm Duyệt tài liệu, Người dùng và Giám sát AI. Màn hình của năm chức năng chính được trình bày ở mục 6.4.

![Bố cục chung {h=9}](assets/ui/06_tong_quan.png)

*Hình B.10. Bố cục chung của giao diện.*

Quyền theo vai trò của giao diện được khai báo một lần (`ROLE_RULES` trong `permissions.ts`) và dùng chung cho bộ định tuyến, thanh điều hướng và các nút; dịch vụ phía sau vẫn kiểm tra vai trò ở mỗi yêu cầu.

### B.8. Đối chiếu biểu đồ với mã nguồn

Bảng B.8 là kết quả lần chạy `verify_diagrams.py` (mục 2.3.6) trên bản mã nộp kèm đồ án. Ở biểu đồ lớp thiết kế, tên lớp, thuộc tính và phương thức do công cụ sinh đọc thẳng từ tệp Java, Python, nên dòng cuối của bảng chỉ đếm những gì được vẽ thêm: kiểu thuộc tính của màn hình, liên kết, tổng quát hóa, phụ thuộc của repository vào lớp thực thể và nhãn phụ thuộc.

| Biểu đồ | Đối chiếu với | Số mục | Lệch |
| :--- | :--- | ---: | ---: |
| Lớp phân tích: màn hình, thuộc tính, phương thức | Tệp React; trường JPA, thuộc tính Neo4j; phương thức Java, Python | 214 | 0 |
| Lớp phân tích: quan hệ giữa lớp thực thể | Trường, quan hệ Neo4j; biểu đồ lớp thực thể toàn hệ thống | 70 | 0 |
| Biểu đồ gói | Tuyến api-gateway, client REST, hàng đợi, import | 18 | 0 |
| Kiến trúc phân tầng (Hình 2.3) | Lớp Java, mô-đun Python | 50 | 0 |
| Tuần tự (8 biểu đồ) | Phương thức của lớp nhận thông điệp | 27 | 0 |
| Trạng thái | Hằng trạng thái trong mã | 18 | 0 |
| Thực thể – quan hệ | Bảng, cột sau các migration Flyway | 200 | 0 |
| Bảng truy vết 2.5, 2.7, 2.9 | Phương thức trên đường gọi | 66 | 0 |
| Lớp thiết kế (8 biểu đồ) | Thẻ JSX, kiểu TypeScript; trường, kiểu cha, thực thể của repository, đường dẫn trong mã | 208 | 0 |

*Bảng B.8. Kết quả đối chiếu biểu đồ với mã nguồn.*

## C. BỔ SUNG CHO CHƯƠNG 4

### C.1. Vị trí lưu trữ và mã nối ai-service với KB

Về vị trí vật lý, KB là cơ sở dữ liệu `neo4j` trong container `neo4j` (ảnh `neo4j:5.26.32-community`), dữ liệu nằm ở Docker volume `neo4j_data`; ai-service kết nối qua Bolt theo các biến `NEO4J_URI` (`bolt://neo4j:7687` trong Docker Compose), `NEO4J_USER`, `NEO4J_PASSWORD`, `NEO4J_DATABASE`. Mười tệp Cypher nằm ở `ai-service/app/knowledge_graph/cypher/`, bản xuất tự chứa ở `ai-service/data/kb/kb_export.cypher`. Ba hình mã dưới đây là chỗ nối giữa ai-service và KB: mỗi khối `// :name …` trong tệp Cypher thành một truy vấn có tên, và một driver Bolt dùng chung chạy các truy vấn đó.

```src
ai-service/app/knowledge_graph/cypher_loader.py:43-51 | @lru_cache(maxsize=1)
```

*Hình C.1. Nạp các truy vấn có tên từ tệp Cypher.*

`schema.py` gọi hàm này một lần: `QUERIES = load_queries()`.

```src
ai-service/app/knowledge_graph/store.py:9-38 | class Neo4jStore:
```

*Hình C.2. Lớp Neo4jStore dùng chung một driver Bolt.*

```src
ai-service/app/knowledge_graph/service.py:30-48 | def get_store() -> Neo4jStore:
```

*Hình C.3. Hàm get_store() tạo driver từ cấu hình.*

### C.2. Các tệp Cypher, kiểu cạnh và truy vấn suy diễn

| Tệp | Nội dung |
| :--- | :--- |
| `00_ontology` | Bản thể: 6 lớp thực thể, 50 khái niệm, 144 tên gọi khác, 2 thuộc tính đơn trị, 4 loại nguồn, 12 phương pháp trích xuất |
| `01_schema` | Ràng buộc duy nhất; chỉ mục toàn văn có gấp dấu; chỉ mục vector 384 chiều |
| `02_ingest` | Ghi Document, Chunk, Entity và các cạnh; lan truyền sang KB đã gộp |
| `03_merge_and_resolve`, `04_update` | Gộp KB, tên đồng nghĩa; bản hiện hành, thay thế, nối phiên bản, xóa |
| `05_retrieval` | Truy xuất cho RAG, tra dữ kiện, đếm tài liệu được đọc |
| `06_quality`, `07_explore` | Chỉ số đánh giá KB; truy vấn minh họa |
| `08_rules` | 11 luật suy diễn: 5 luật mâu thuẫn, luật độ tin cậy dữ kiện, hợp nhất mờ, trùng lặp, chuỗi phiên bản, 2 luật văn bản sửa đổi; 9 luật Agent |
| `09_inference` | Suy diễn: độ tin cậy nguồn, trùng lặp, phiên bản, hợp nhất thực thể, mâu thuẫn, chọn luật Agent |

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
| `SELECT_AGENT_RULE` | `AgentRule`, quan sát của Agent | Luật được kích hoạt |

*Bảng C.3. Các truy vấn suy diễn.*

### C.3. Đồ thị minh họa trong Neo4j Browser

Các hình dưới được chụp từ Neo4j Browser trên KB thật: bản thể lớp chức danh, KB2 dựng từ trang web công khai, các cạnh trùng lặp và phiên bản trên KB hợp nhất, và các thực thể đã hợp nhất cùng nguồn của chúng.

![Bản thể lớp chức danh](assets/neo4j/neo4j_g10_ban_the.png)

*Hình C.4. Bản thể lớp chức danh.*

![KB2 từ trang web công khai](assets/neo4j/neo4j_g8_kb2_web.png)

*Hình C.5. KB2 từ trang web công khai.*

Hình C.6 cho thấy các cạnh `DUPLICATE_OF`, `SIMILAR_TO` và `NEW_VERSION_OF` trên KB hợp nhất (53 nút, 71 cạnh).

![Trùng lặp và phiên bản trên toàn KB](assets/neo4j/neo4j_g5_phien_ban.png)

*Hình C.6. Trùng lặp và phiên bản trên toàn KB.*

Hình C.7 cho thấy các thực thể đã hợp nhất bằng `SAME_AS`, `POSSIBLY_SAME_AS` cùng đoạn và tài liệu nguồn (93 nút, 133 cạnh).

![Hợp nhất thực thể nối các nguồn](assets/neo4j/neo4j_g7_hop_nhat_thuc_the.png)

*Hình C.7. Thực thể đã hợp nhất và nguồn.*

### C.4. Mã luồng RAG nối KB

Truy vấn `GRAPH_CANDIDATES` áp dụng các kết quả xử lý tích hợp ngay trong điều kiện lọc (Hình C.8).

```src
ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:16-29 | // :name GRAPH_CANDIDATES
```

*Hình C.8. Điều kiện lọc của GRAPH_CANDIDATES.*

Phía Python, luồng này (Hình 4.12) nằm trong hai hàm: `RAGService.retrieve_hits` gọi Qdrant và KB rồi trộn, `graph_search` gom tên thực thể và gọi `GRAPH_CANDIDATES`. Năm đoạn đầu của Qdrant (`GRAPH_EXPAND_SEEDS`) làm hạt giống để đồ thị đi thêm một đến hai bước nhảy; cả hai phía nhận cùng bộ lọc quyền.

```src
ai-service/app/rag_service.py:204-274 fold 223-243 | with timer.step("embed"):
```

*Hình C.9. Hàm retrieve_hits: truy xuất và trộn kết quả.*

Trong Hình C.9, khối tìm thêm trong tài liệu nội bộ được thu gọn.

```src
ai-service/app/knowledge_graph/service.py:296-330 fold 302-312 | names = {entity["name"]
```

*Hình C.10. Hàm graph_search gom thực thể rồi gọi GRAPH_CANDIDATES.*

Trong Hình C.10, khối so tên thực thể với câu hỏi được thu gọn.

### C.5. Ví dụ hợp nhất mờ và mâu thuẫn vốn điều lệ

Hai bảng dưới đây là số liệu chi tiết của mục 4.5.5 và 4.5.6.

| Quan hệ | $s$ | $\mu$ | Thực thể A | Thực thể B |
| :--- | ---: | ---: | :--- | :--- |
| `SAME_AS` | 0,954 | 1 | Vẫn điều lệ, cổ phần, các loại chứng khoán khác | Vôn điều lệ, cô phân, các loại chứng khoán khác |
| `SAME_AS` | 0,924 | 1 | Ngưửi nhụ trách quản trị Công ty và Thư ký Công ty | Người phụ trách quản trị Công ty và Thư ký Công ty |
| `POSSIBLY_SAME_AS` | 0,934 | 1 → chờ duyệt | Quy trình xử lý vụ việc chưa xác định người vi phạm | … đã xác định … |
| `POSSIBLY_SAME_AS` | 0,877 | 0,83 | Bộ luật Lao động | Luật Lao Động |
| `POSSIBLY_SAME_AS` | 0,821 | 0,44 | Quyền và nghĩa vụ của HĐQT | Quyền và nghĩa vụ của thành viên HĐQT |

*Bảng C.4. Ví dụ hợp nhất mờ, đo trước bước sửa dấu.*

| Ngày hiệu lực | Nguồn | Vốn điều lệ (đồng) | Trạng thái | Luật |
| :--- | :--- | ---: | :--- | :--- |
| (không có) | Trang web “Giới thiệu chung” | 28.500.000.000 | superseded | R2 |
| 12/06/2012 | Phụ lục lần 1.2 | 5.025.000.000.000 | superseded | R2 |
| 27/06/2014 | Phụ lục lần 6 | 5.313.263.220.000 | superseded | R2 |
| 28/08/2019 | Phụ lục lần 8.1 | 7.229.246.040.000 | superseded | R2 |
| 05/09/2024 | Phụ lục lần 5.1 | 7.355.531.790.000 | superseded | R2 (cờ lệch) |
| 2025 | Điều lệ 2025 | 10.623.648.220.000 | superseded | R1 |
| 2026 | Điều lệ 2026 | 13.074.049.490.000 | accepted | |

*Bảng C.5. Một phần các khẳng định về vốn điều lệ và kết quả.*

## D. BỔ SUNG CHO CHƯƠNG 5 VÀ CHƯƠNG 6

### D.1. Quản trị tài liệu và vận hành AI

| Định dạng | Cách đọc | Vị trí ghi trong trích dẫn |
| :--- | :--- | :--- |
| DOCX | XML trong gói zip; cấp tiêu đề lấy từ style `Heading N` hoặc đoạn ngắn in đậm; bảng thành dòng “cột: giá trị” | “Tệp DOCX” và đường dẫn mục |
| XLSX | Mỗi sheet một trang; dòng đầu là tên cột | “Sheet N” |
| Markdown, HTML | Tiêu đề `#`, `<h1>`–`<h6>` thành mục; bỏ script, style | “Tệp MD/HTML” và đường dẫn mục |
| TXT | Nhận UTF-8 và cp1258, chuẩn hóa NFC; từ chối tệp chứa byte nhị phân | “Tệp TXT” |

*Bảng D.1. Đọc tài liệu không phải PDF.*

![Trang Giám sát AI {h=8.6}](assets/ui/17_giam_sat_ai.png)

*Hình D.1. Trang Giám sát AI của quản trị viên.*

![Hàng đợi đề xuất từ người dùng {h=8.6}](assets/ui/16_hang_doi_goi_y.png)

*Hình D.2. Hàng đợi đề xuất câu hỏi kiểm thử.*

### D.2. Đánh giá đầu–cuối và kiểm thử

| Câu | Nhóm | Lỗi | Nguyên nhân |
| :--- | :--- | :--- | :--- |
| q003 “Số lượng thành viên Ban Kiểm soát …” | Ngoài phạm vi | Trả lời nhầm | Công ty không có Ban Kiểm soát; đoạn Điều 32 “Ủy ban Kiểm toán có từ 02 thành viên trở lên” đúng dạng `count` và vượt cổng |
| q004 “Nghị quyết ĐHĐCĐ thông qua khi đạt tỷ lệ …” | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 36 (Tổng Giám đốc) có “nghị quyết … thông qua” và “1% tổng giá trị tài sản” nên khớp dạng `ratio` |
| q009 “Cổ tức phải thanh toán trong thời hạn …” | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 23 “trong thời hạn hai mươi bốn giờ kể từ ngày cuộc họp ĐHĐCĐ kết thúc” (công bố biên bản) khớp dạng `time` |
| q013 “Công ty có thể mua lại cổ phần …” | Câu gốc | Trích sai đoạn | Đoạn vàng đứng hạng 1 nhưng cửa sổ được chọn là khoản 8 Điều 5 (“Công ty có thể mua cổ phần do chính Công ty đã phát hành…”): đúng chủ đề, thiếu dữ kiện “không quá 10%” |
| q014 “Nhân viên có được chia sẻ mật khẩu …” | Câu gốc | Trích sai đoạn | Khoảng cách từ vựng: tài liệu viết “bí mật chứng thực”, E5-Small không nối được hai cách nói |
| q017 “Quy trình xử lý vụ việc gây rối …” | Câu gốc | Từ chối nhầm | Đoạn đúng ở hạng ≤ 10 nhưng điểm cross-encoder dưới cổng |
| q020 “Quy định về bảo mật và quản lý mật khẩu …” | Câu gốc | Trích sai đoạn | Cùng nguyên nhân với q014 |

*Bảng D.2. Các câu chưa đạt và nguyên nhân.*

| Thành phần | Công cụ | Số ca | Kết quả |
| :--- | :--- | ---: | :--- |
| api-gateway, platform-common | JUnit 5, Spring Boot Test | 12 | Đạt |
| identity-service | JUnit 5, Spring Boot Test, MockMvc | 36 | Đạt |
| document-service | JUnit 5, Spring Boot Test, MockMvc | 71 | Đạt |
| assistant-service | JUnit 5, Spring Boot Test, MockMvc | 40 | Đạt |
| workplace-service | JUnit 5, Spring Boot Test, MockMvc | 54 | Đạt |
| ai-service | pytest | 357 | Đạt |
| frontend | Vitest, Testing Library | 70 | Đạt |
| Toàn hệ thống | Bộ 100 câu | 100 lượt | Đạt ngưỡng sàn mọi nhóm |

*Bảng D.3. Kiểm thử tự động theo thành phần.*

### D.3. Ảnh màn hình bổ sung

![Màn hình đăng nhập {h=7.6}](assets/ui/01_dang_nhap.png)

*Hình D.3. Giao diện đăng nhập.*

![Phê duyệt nghỉ phép {h=7.6}](assets/ui/31_phe_duyet.png)

*Hình D.4. Phê duyệt nghỉ phép của quản lý.*

![Hàng đợi IT {h=7.6}](assets/ui/33_hang_doi_it.png)

*Hình D.5. Hàng đợi yêu cầu IT.*
