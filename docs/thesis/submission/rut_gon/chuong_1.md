# MỞ ĐẦU

Đồ án trình bày quá trình phân tích, thiết kế, xây dựng và đánh giá EAKWP, một hệ thống chạy trong mạng nội bộ doanh nghiệp, trả lời câu hỏi tiếng Việt về tài liệu của công ty kèm trích dẫn nguồn và xử lý hai nghiệp vụ văn phòng là đơn nghỉ phép và yêu cầu hỗ trợ IT. Phần Mở đầu nêu bối cảnh và lý do chọn đề tài, mục tiêu, đối tượng và phạm vi, phương pháp nghiên cứu, đóng góp của đề tài và bố cục của quyển.

## 1. Bối cảnh và lý do chọn đề tài

Trong các doanh nghiệp, khối lượng tài liệu nội bộ (điều lệ, nội quy lao động, quy chế tài chính, chính sách, hướng dẫn kỹ thuật) ngày càng lớn và thay đổi theo từng phiên bản. Việc khai thác nguồn tri thức này phần lớn vẫn dựa vào thao tác thủ công: mở thư mục, tìm theo từ khóa, đọc lướt văn bản. Cách làm đó tốn thời gian, dễ dùng nhầm phiên bản cũ và dồn câu hỏi lặp lại về bộ phận Nhân sự và Công nghệ thông tin. Bên cạnh đó, các yêu cầu nghiệp vụ hằng ngày như xin nghỉ phép hay yêu cầu hỗ trợ kỹ thuật thường được xử lý tách rời khỏi việc tra cứu quy định liên quan.

Các mô hình ngôn ngữ lớn (LLM) hiểu và trả lời câu hỏi bằng ngôn ngữ tự nhiên rất tốt, nhưng khi dùng trực tiếp trong doanh nghiệp gặp ba trở ngại: mô hình không biết tài liệu nội bộ, có thể bịa ra câu trả lời nghe hợp lý (ảo giác), và không cho biết căn cứ của câu trả lời. Kỹ thuật sinh có tăng cường truy xuất (RAG) [@rag] giải quyết các trở ngại này bằng cách chỉ cho mô hình trả lời từ những đoạn tài liệu đã tìm được và kèm trích dẫn tới đúng đoạn đó; khi kết hợp thêm đồ thị tri thức (GraphRAG) [@graphrag], hệ thống còn khai thác được quan hệ giữa các văn bản, chẳng hạn văn bản nào sửa đổi hay thay thế văn bản nào.

Xuất phát từ nhu cầu đó, nhóm thực hiện đề tài "Hệ thống quản lý tri thức doanh nghiệp và xử lý yêu cầu nghiệp vụ ứng dụng RAG và AI tạo sinh", gọi tắt là EAKWP (Enterprise AI Knowledge Workspace Platform): một nền tảng nội bộ vừa trả lời câu hỏi về tài liệu của công ty có trích dẫn nguồn, vừa xử lý hai nghiệp vụ văn phòng thường gặp trên cùng một giao diện.

## 2. Mục tiêu nghiên cứu

Mục tiêu tổng quát: xây dựng EAKWP, hệ thống quản lý tri thức doanh nghiệp hỏi đáp có trích dẫn trên tài liệu nội bộ tiếng Việt và xử lý yêu cầu nghiệp vụ, ứng dụng RAG, tìm kiếm vector, đồ thị tri thức và AI tạo sinh.

Mục tiêu cụ thể:

- Phân tích, thiết kế và hiện thực hệ thống theo kiến trúc microservice: bốn dịch vụ nghiệp vụ Spring Boot, một dịch vụ AI FastAPI, cổng API và các kho dữ liệu, đóng gói bằng Docker Compose.
- Xây dựng pipeline biến tài liệu (PDF có lớp chữ, PDF quét qua OCR, DOCX, XLSX, Markdown, HTML, TXT) thành các đoạn giữ nguyên cấu trúc Chương – Điều – Khoản, có số trang để trích dẫn.
- Chọn mô hình học sâu cho biểu diễn ngữ nghĩa văn bản tiếng Việt bằng thực nghiệm khi chỉ có CPU.
- Xây dựng cơ sở tri thức đồ thị trên Neo4j, trong đó tri thức miền và luật suy diễn được viết bằng Cypher; kết hợp truy xuất vector và đồ thị (GraphRAG).
- Xây dựng tác tử hỏi đáp chọn chiến lược truy xuất theo luật và từ chối khi không đủ căn cứ.
- Hỗ trợ hai nghiệp vụ văn phòng: đơn nghỉ phép do quản lý trực tiếp duyệt; yêu cầu hỗ trợ IT được AI đề xuất phân loại và gợi ý cách xử lý từ kho tri thức.
- Đánh giá hệ thống bằng bộ câu hỏi có đáp án và kiểm thử tự động.

## 3. Đối tượng và phạm vi nghiên cứu

Đối tượng nghiên cứu:

- Tài liệu nội bộ doanh nghiệp bằng tiếng Việt: văn bản có lớp chữ và văn bản quét, văn bản pháp quy chia Chương, Điều, Khoản; một số trang web công khai làm nguồn tham khảo.
- Các kỹ thuật trích xuất văn bản và OCR, mô hình nhúng văn bản (bi-encoder) và mô hình chấm lại (cross-encoder), cơ sở dữ liệu vector Qdrant, cơ sở dữ liệu đồ thị Neo4j, LLM, tác tử dựa trên luật.
- Kiến trúc microservice và các quy trình nghiệp vụ nghỉ phép, hỗ trợ IT.

Phạm vi nghiên cứu:

- Hệ thống chạy trong mạng nội bộ trên một máy chủ, chỉ dùng CPU; tài liệu mật chỉ được gửi tới mô hình chạy cục bộ.
- Hỏi đáp có trích dẫn (tài liệu, phiên bản, đường dẫn mục, trang) trên tài liệu đã được quản trị viên duyệt; quyền đọc tài liệu xét theo vai trò.
- Nghiệp vụ văn phòng giới hạn ở đơn nghỉ phép và yêu cầu hỗ trợ IT.
- Mô hình học sâu dùng trọng số có sẵn, được chọn bằng thực nghiệm; không tinh chỉnh.

## 4. Phương pháp nghiên cứu

- Phương pháp lý thuyết: nghiên cứu kiến trúc microservice và các mẫu thiết kế của nó [@richardson], Transformer [@vaswani] và học tương phản cho biểu diễn câu [@sbert], RAG và đồ thị tri thức [@kgsurvey], tác tử và học tăng cường.
- Phương pháp phân tích và thiết kế hướng đối tượng: dùng UML [@uml] với biểu đồ use case, kịch bản, biểu đồ tuần tự, hoạt động, trạng thái, biểu đồ lớp phân tích và thiết kế, sơ đồ thực thể – quan hệ.
- Phương pháp thực nghiệm: so sánh các mô hình nhúng bằng Recall@k, MRR và độ trễ trên dữ liệu thật; đánh giá đầu–cuối trên bộ 100 câu hỏi có đáp án; so sánh tác tử luật với chính sách học bằng bandit.
- Phương pháp kỹ nghệ phần mềm: kiểm thử tự động cho từng dịch vụ, chạy trong quy trình tích hợp liên tục trước mỗi lần hợp nhất mã.

## 5. Đóng góp của đề tài

Đề tài có bốn đóng góp chính:

- Một hệ thống hoàn chỉnh theo kiến trúc microservice (bốn dịch vụ Spring Boot, một dịch vụ AI, cổng API, năm kho dữ liệu), chạy được bằng một lệnh Docker Compose, có kiểm thử tự động cho từng dịch vụ.
- Một pipeline đưa tài liệu tiếng Việt nhiều định dạng (kể cả bản quét) thành các đoạn giữ cấu trúc Chương – Điều – Khoản, mỗi đoạn có số trang để trích dẫn mở tới đúng vùng trên tệp gốc.
- Một cơ sở tri thức đồ thị trong Neo4j, trong đó bản thể, luật suy diễn và luật của tác tử là dữ liệu viết bằng Cypher; cơ sở tri thức gộp nhiều nguồn và xử lý trùng lặp, nhiều phiên bản, tên gọi khác nhau và mâu thuẫn dữ kiện.
- Các lựa chọn mô hình được quyết định bằng số đo trên dữ liệu thật: chọn mô hình nhúng và mô hình chấm lại cho tiếng Việt khi chỉ có CPU, so sánh tác tử luật với chính sách học bằng bandit [@ucb].

Về khoa học, đề tài cho thấy một cách tổ chức cơ sở tri thức trong đó bản thể, luật suy diễn và luật của tác tử là dữ liệu trong Neo4j và được truy vấn bằng Cypher, mỗi kết luận ghi lại luật đã đưa ra nó; đồng thời so sánh bằng số đo các lựa chọn mô hình cho văn bản tiếng Việt, kể cả các phương án bị loại (bỏ dấu khi nhúng, học tăng cường thay cho luật).

Về thực tiễn, nhân viên hỏi bằng tiếng Việt và nhận câu trả lời kèm trích dẫn mở tới đúng vùng trên tệp gốc. Trên bộ 100 câu, hệ thống đạt 93 câu (14/18 câu hỏi tự nhiên có đáp án), phần truy xuất và tác tử mất trung bình 0,78 giây mỗi câu, trả lời có LLM có trung vị 3,6 giây (mục 5.8). Đơn nghỉ phép và yêu cầu IT được xử lý ngay trên cùng hệ thống, yêu cầu IT được gợi ý cách xử lý từ kho tri thức.

## 6. Bố cục của quyển

Ngoài Mở đầu, Kết luận, Tài liệu tham khảo và Phụ lục, quyển gồm sáu chương:

- Chương 1. Tổng quan: bối cảnh, mục tiêu, phạm vi, yêu cầu, giải pháp tổng thể.
- Chương 2. Phân tích, thiết kế microservice: UML, cơ sở dữ liệu, API và giao diện.
- Chương 3. Học sâu cho biểu diễn ngữ nghĩa: chọn mô hình nhúng và chấm lại.
- Chương 4. KB đồ thị và GraphRAG: pipeline tài liệu, KB Cypher, gộp nguồn.
- Chương 5. Tích hợp hệ thống, tác tử hỏi đáp, học tăng cường; đánh giá đầu–cuối.
- Chương 6. Cài đặt, triển khai và kết quả chạy hệ thống.

Phụ lục chứa các biểu đồ và bảng chi tiết của Chương 2 và Chương 4 (use case chi tiết, kịch bản, biểu đồ hoạt động và trạng thái, biểu đồ thực thể theo từng dịch vụ, bảng ràng buộc dữ liệu và API).

<!-- PAGEBREAK -->

# CHƯƠNG 1. TỔNG QUAN VỀ BÀI TOÁN VÀ HỆ THỐNG

Chương này đặt bài toán mà EAKWP giải quyết: bối cảnh tài liệu nội bộ và nghiệp vụ văn phòng trong doanh nghiệp, mục tiêu và phạm vi của đề tài, các nhóm người dùng và yêu cầu chính. Tiếp đó chương khảo sát các hướng giải pháp hỏi đáp trên tài liệu hiện có, nêu điểm mới của đề tài và giới thiệu kiến trúc tổng thể, làm cơ sở cho phần phân tích và thiết kế ở Chương 2.

## 1.1. Đặt vấn đề

Tài liệu nội bộ của một doanh nghiệp (nội quy lao động, điều lệ, quy chế, chính sách, quy trình, hướng dẫn) chứa phần lớn thông tin nhân viên cần trong công việc hằng ngày. Khi cần một quy định cụ thể, nhân viên phải mở nhiều tệp, xác định phiên bản đang có hiệu lực, tìm đoạn liên quan rồi tự tổng hợp câu trả lời. Việc này tốn thời gian và dễ dẫn tới dùng thông tin không đầy đủ hoặc đã hết hiệu lực.

Bên cạnh tra cứu, doanh nghiệp còn có những nghiệp vụ lặp lại như xin nghỉ phép hay báo sự cố máy tính. Các nghiệp vụ này có người gửi, người duyệt hoặc người xử lý, trạng thái và lịch sử, và thường liên quan tới chính các quy định trong tài liệu (số ngày phép, quy trình xử lý sự cố). Vì vậy cần một nền tảng vừa khai thác được tri thức trong tài liệu, vừa xử lý được các nghiệp vụ đó.

## 1.2. Bối cảnh và nhu cầu thực tế

Tài liệu doanh nghiệp tồn tại ở nhiều định dạng: PDF có lớp chữ, PDF quét từ bản giấy (có khi dùng phông chữ cũ TCVN3, VNI), tệp Word, Excel, trang web. Văn bản pháp quy có cấu trúc Chương – Điều – Khoản; một câu trả lời đúng phải giữ được ngữ cảnh đó và chỉ ra được trang. Mỗi tài liệu lại có nhiều phiên bản; chỉ phiên bản hiện hành, đã được người có thẩm quyền duyệt, mới được dùng làm căn cứ.

Nhu cầu hỏi đáp trực tiếp với kho tri thức ngày càng lớn: thay vì tìm thủ công, người dùng đặt câu hỏi bằng tiếng Việt và nhận câu trả lời dựa trên tài liệu kèm nguồn để tự kiểm chứng. Đồng thời, doanh nghiệp đòi hỏi tài liệu chỉ đến đúng người có quyền đọc, kể cả khi đi qua câu trả lời của AI, và tài liệu mật không được gửi ra dịch vụ AI bên ngoài.

## 1.3. Doanh nghiệp và dữ liệu của đề tài

Tài liệu nội bộ của doanh nghiệp thường không được công bố, nên đề tài dùng các văn bản mà Công ty Cổ phần Hàng tiêu dùng Masan (Masan Consumer) công bố công khai trên trang web của công ty, mục Quan hệ cổ đông – Công bố thông tin (https://masanconsumer.com/quan-he-co-dong/cong-bo-thong-tin/thong-tin-cong-bo/). Đây là những loại văn bản mà một doanh nghiệp vận hành hằng ngày: điều lệ và các lần sửa đổi, nội quy lao động, thỏa ước lao động tập thể, quy chế quản trị, quy trình nghiệp vụ. Trong đề tài, các văn bản này đóng vai tài liệu nội bộ của một doanh nghiệp giả định, được giữ nguyên, chỉ dùng cho mục đích học tập; đề tài không đại diện cho công ty. Bảng 1.1 tóm tắt nguồn dữ liệu.

| Nhóm | Số tệp | Số trang | Nội dung |
| :--- | ---: | ---: | :--- |
| Điều lệ công ty | 3 | 121 | Điều lệ các năm 2021, 2025, 2026 |
| Phụ lục sửa đổi điều lệ | 22 | 72 | Các lần sửa đổi, bổ sung điều lệ |
| Nhân sự và lao động | 3 | 53 | Nội quy lao động, thỏa ước lao động tập thể, chính sách nhân quyền |
| Quy chế và quy trình | 7 | 149 | Quy chế quản trị công ty, quy chế hoạt động Hội đồng quản trị, quản trị rủi ro, an ninh thông tin; quy trình đánh giá nhà cung cấp, giải quyết khiếu nại, xử lý vụ việc |
| Cộng (PDF) | 35 | 395 | 352 trang (89%) là ảnh quét, không có lớp chữ |
| Trang web công khai | 10 | – | Giới thiệu chung, quan hệ cổ đông, công bố thông tin, báo cáo thường niên, đại hội đồng cổ đông, thông tin tài chính, tài liệu doanh nghiệp, tài liệu, phát triển bền vững, thông cáo báo chí |

*Bảng 1.1. Nguồn dữ liệu của đề tài: tài liệu công bố công khai của Masan Consumer.*

Hình 1.1 là mục Tài liệu doanh nghiệp – Điều lệ công ty trên trang web đó, nơi lấy ba bản điều lệ. Riêng năm 2026, công ty đã công bố ba lần cập nhật điều lệ (21/01, 10/02 và 26/06), mỗi lần một tệp PDF. Đề tài lấy mỗi năm một bản; bản 2026 là bản cập nhật ngày 26/06/2026, sau đợt phát hành cổ phiếu cho người lao động. Trang Tài liệu doanh nghiệp cũng là một trong 10 trang web của KB2.

![Trang điều lệ công ty trên masanconsumer.com {h=6.5}](assets/du_lieu/trang_web_masan_dieu_le.png)

*Hình 1.1. Mục Điều lệ công ty trong Quan hệ cổ đông – Tài liệu doanh nghiệp trên masanconsumer.com (chụp ngày 05/12/2026).*

Dữ liệu này đặt ra đúng những khó khăn của tài liệu doanh nghiệp thật (Hình 1.2). Chỉ 2 trong 35 tệp có lớp chữ trên mọi trang; các tệp còn lại là bản quét toàn bộ hoặc gần như toàn bộ, phải nhận dạng ký tự (OCR) trước khi dùng. Văn bản chia Chương – Điều – Khoản, có tiêu đề và mã hiệu lặp lại ở đầu mỗi trang. Cùng một điều lệ có ba bản theo năm và hơn hai mươi phụ lục sửa đổi, nên hệ thống phải biết bản nào đang có hiệu lực. 35 tệp PDF được nạp vào kho tài liệu và cơ sở tri thức KB1; 10 trang web tạo thành KB2 (mục 4.5.1).

![Hai trang tài liệu thật {h=10.5}](assets/du_lieu/trang_tai_lieu_masan.png)

*Hình 1.2. Trang tài liệu thật: bên trái là bản dự thảo điều lệ có lớp chữ (trang 4), bên phải là nội quy lao động dạng ảnh quét (trang 6).*

## 1.4. Bài toán cần giải quyết

Đề tài giải quyết hai nhóm bài toán.

Thứ nhất là quản lý và khai thác tri thức. Hệ thống tiếp nhận tài liệu do quản lý hoặc quản trị viên tải lên, chờ quản trị viên duyệt, rồi đưa qua pipeline: trích xuất văn bản (có OCR cho trang quét), nhận cấu trúc Chương – Điều – Khoản, chia đoạn, gắn metadata, nhúng vector và lập chỉ mục trong Qdrant và Neo4j. Khi có câu hỏi, hệ thống truy xuất lai trên vector và đồ thị, chọn bằng chứng, sinh câu trả lời bằng LLM kèm trích dẫn, hoặc từ chối khi không đủ căn cứ.

Thứ hai là xử lý yêu cầu nghiệp vụ. Nhân viên gửi đơn nghỉ phép và yêu cầu hỗ trợ IT; đơn nghỉ được chuyển tới quản lý trực tiếp của người gửi; yêu cầu IT được AI đề xuất nhóm và mức ưu tiên, nhân viên hỗ trợ IT tiếp nhận và được gợi ý cách xử lý lấy từ kho tri thức. Người liên quan được thông báo ngay khi có việc hoặc có kết quả.

## 1.5. Mục tiêu của đề tài

Mục tiêu tổng quát là xây dựng một nền tảng quản lý tri thức và xử lý yêu cầu nghiệp vụ, trong đó AI hỗ trợ khai thác thông tin từ tài liệu nội bộ và hỗ trợ xử lý nghiệp vụ. Bảng 1.2 nêu các mục tiêu cụ thể và nơi mỗi mục tiêu được giải quyết.

| Mục tiêu | Nội dung | Chương |
| :--- | :--- | :--- |
| Phân tích, thiết kế hệ thống | Tác nhân, 6 module và 47 chức năng; kiến trúc microservice; UML; cơ sở dữ liệu; API | 2 |
| Mô hình học sâu | Chọn mô hình nhúng và mô hình chấm lại cho tiếng Việt bằng thực nghiệm | 3 |
| Cơ sở tri thức và GraphRAG | Pipeline tài liệu; KB đồ thị viết bằng Cypher; truy xuất lai vector và đồ thị | 4 |
| Tích hợp và tác tử | Luồng hỏi đáp đầu–cuối, bảo mật, quản trị tài liệu, tác tử dựa trên luật | 5 |
| Kiểm chứng | Chạy trên dữ liệu thật, đánh giá trên bộ 100 câu, kiểm thử tự động | 6 |

*Bảng 1.2. Mục tiêu cụ thể và chương giải quyết.*

## 1.6. Phạm vi của đề tài

Về chức năng, hệ thống gồm:

- Xác thực và quản lý người dùng: đăng nhập, đổi mật khẩu, gửi yêu cầu khi quên mật khẩu; quản trị viên cấp tài khoản với email công ty, phân vai trò, gán quản lý trực tiếp.
- Quản lý tài liệu: tải lên tài liệu và phiên bản mới, duyệt phiên bản, đặt phiên bản hiện hành, gắn nhãn, ngừng hiệu lực, xóa.
- Nạp và xử lý tài liệu: sáu định dạng tệp, OCR tiếng Việt, chia đoạn theo cấu trúc, nhúng và lập chỉ mục; theo dõi tiến trình, thử lại, nạp lại.
- Hỏi đáp và tìm kiếm: hỏi đáp có trích dẫn trên mọi tài liệu được phép đọc, quy định nội bộ được ưu tiên; tìm kiếm ngữ nghĩa; xem trích dẫn trên tệp gốc; lịch sử hội thoại.
- Giám sát và quản trị tri thức: nhật ký và giám sát truy vấn AI, quản trị cơ sở tri thức đồ thị, đánh giá truy xuất.
- Nghiệp vụ văn phòng: đơn nghỉ phép, yêu cầu hỗ trợ IT, thông báo thời gian thực, thống kê đội ngũ.

Ngoài phạm vi: quyền đọc theo phòng ban, tinh chỉnh mô hình trên dữ liệu doanh nghiệp, triển khai nhiều máy chủ; các hướng này được nêu ở phần Kết luận.

## 1.7. Đối tượng sử dụng

Hệ thống có bốn vai trò người dùng: Người dùng (nhân viên) xem tài liệu được phép, hỏi đáp, gửi đơn nghỉ và yêu cầu IT; Hỗ trợ IT xử lý yêu cầu IT; Quản lý duyệt đơn nghỉ của nhân viên mình quản lý trực tiếp và tải lên tài liệu mình phụ trách; Quản trị viên quản lý tài khoản, duyệt tài liệu và quản trị AI. Vai trò kế thừa nhau theo thứ tự đó; Dịch vụ AI và LLM là hai tác nhân hệ thống. Quyền chi tiết của từng tác nhân ở Bảng 2.2.

## 1.8. Phân tích yêu cầu

Yêu cầu chức năng được gom thành sáu module (M1 xác thực và người dùng, M2 quản lý tài liệu, M3 nạp và xử lý tài liệu, M4 hỏi đáp và tìm kiếm, M5 giám sát và tri thức, M6 nghiệp vụ văn phòng), mô hình hóa bằng use case ở mục 2.4 (phân rã chức năng và use case chi tiết ở Phụ lục A). Ba yêu cầu xuyên suốt là: câu trả lời phải dựa trên tài liệu đã duyệt, kèm trích dẫn tới tài liệu, phiên bản, mục và trang, không đủ căn cứ thì từ chối; mỗi người chỉ thấy tài liệu vai trò mình được đọc, kể cả trong câu trả lời của AI; đơn nghỉ đi tới đúng quản lý trực tiếp. Yêu cầu phi chức năng gồm bảo mật, an toàn AI, tin cậy, hiệu năng (trung vị thời gian trả lời không quá 5 giây, p95 không quá 10 giây) và triển khai bằng một lệnh; cách đáp ứng ở Bảng A.1.

## 1.9. Khảo sát các giải pháp liên quan

Các giải pháp hỏi đáp trên tài liệu doanh nghiệp hiện nay thuộc bốn hướng.

RAG truyền thống [@rag] cắt tài liệu thành đoạn, nhúng thành vector và đưa các đoạn gần câu hỏi nhất cho LLM sinh câu trả lời. Cách này đơn giản và là nền của hầu hết các hệ thống hiện có, nhưng chỉ dựa vào độ tương đồng ngữ nghĩa: hai phiên bản của cùng một quy định, hay một điều khoản đã bị sửa và văn bản sửa nó, đều trông "liên quan" như nhau, và đoạn cắt theo độ dài cố định có thể trộn hai điều khoản.

GraphRAG [@graphrag] và LightRAG bổ sung đồ thị tri thức. GraphRAG dùng LLM trích thực thể và quan hệ, gom đồ thị thành cộng đồng rồi tóm tắt sẵn, nhắm tới câu hỏi tổng quát; LightRAG truy xuất ở hai mức (thực thể và chủ đề) và cập nhật chỉ mục dần. Cả hai dựng đồ thị bằng LLM nên tốn chi phí, mỗi lần trích có thể khác nhau, và không mang tri thức về hiệu lực văn bản như bản nào đang được áp dụng.

Các nền tảng tri thức thương mại như Confluence với Rovo và Notion AI trả lời câu hỏi trên nội dung của chính nền tảng, chỉ dùng trang mà người hỏi có quyền xem và chỉ ra trang nguồn. Đổi lại, dữ liệu được xử lý trên đám mây của nhà cung cấp, và tài liệu phải nằm trong nền tảng đó.

Các nền tảng mã nguồn mở như Dify và AnythingLLM cho phép tự triển khai một trợ lý RAG trong mạng nội bộ: Dify có tìm kiếm lai vector và toàn văn kèm mô hình chấm lại, AnythingLLM tổ chức tài liệu theo không gian làm việc, có trích dẫn và phân quyền nhiều người dùng. Đây là bộ công cụ chung: phần hiểu cấu trúc văn bản pháp quy tiếng Việt, xác định bản đang hiệu lực hay quy trình duyệt tài liệu trước khi làm căn cứ, người dùng phải tự xây.

| Hướng | Điểm mạnh | Khoảng trống so với bài toán của đề tài |
| :--- | :--- | :--- |
| RAG truyền thống | Đơn giản, nhanh, dễ triển khai | Không phân biệt bản hiện hành với bản cũ; đoạn cắt cố định trộn điều khoản |
| GraphRAG, LightRAG | Đồ thị thực thể; trả lời câu hỏi tổng quát | Đồ thị do LLM dựng, tốn chi phí và khó kiểm tra; không xét hiệu lực văn bản |
| Confluence (Rovo), Notion AI | Theo quyền xem; có trang nguồn; tích hợp sẵn | Xử lý trên đám mây; chỉ nội dung trong nền tảng |
| Dify, AnythingLLM | Tự triển khai; tìm kiếm lai, chấm lại, trích dẫn | Công cụ chung, chưa có tri thức về văn bản pháp quy và quy trình duyệt |
| EAKWP | Chạy tại chỗ; trích dẫn tới trang; KB luật Cypher; duyệt trước khi nạp | Quy mô một máy; bộ đánh giá còn nhỏ (mục Kết luận) |

*Bảng 1.3. So sánh các hướng giải pháp hỏi đáp trên tài liệu doanh nghiệp.*

## 1.10. Ý tưởng và điểm mới của đề tài

So với các hướng trên, đề tài đi thêm ba bước:

- Tri thức và luật là dữ liệu trong cơ sở tri thức. Bản thể, luật giải quyết mâu thuẫn và luật của tác tử được lưu trong Neo4j và suy diễn bằng truy vấn Cypher, không nằm rải rác trong mã chương trình. Cơ sở tri thức gộp tài liệu PDF nội bộ, trang web và tài liệu tải lên, xử lý trùng lặp, nhiều phiên bản, song ngữ, tên gọi khác nhau và mâu thuẫn dữ kiện.
- Câu trả lời phải có căn cứ. Truy xuất lai vector và đồ thị, chấm lại bằng cross-encoder, rồi tác tử dựa trên luật chọn chiến lược cho từng câu hỏi và từ chối khi bằng chứng không đạt ngưỡng. Pipeline chia đoạn theo cấu trúc Chương – Điều – Khoản thay vì theo độ dài cố định, nên đoạn trích không trộn hai điều khoản.
- Kiến trúc microservice sát với vận hành thực tế: mỗi dịch vụ một cơ sở dữ liệu, sự kiện qua RabbitMQ theo mẫu outbox, phần AI tách thành dịch vụ Python riêng; mọi lựa chọn mô hình và chính sách được kiểm chứng bằng số đo.

## 1.11. Tổng quan giải pháp

Giải pháp gồm bốn lớp (Hình 2.1): giao diện React 19; lớp nghiệp vụ gồm api-gateway và bốn dịch vụ Spring Boot (identity, document, assistant, workplace); lớp AI là ai-service (FastAPI) với pipeline tài liệu, mô hình nhúng E5-Small, cross-encoder, truy xuất lai, KB đồ thị và tác tử, LLM chọn theo độ mật của tài liệu; lớp lưu trữ gồm PostgreSQL, Redis, RabbitMQ, Qdrant và Neo4j, tất cả chạy bằng Docker Compose.

## 1.12. KẾT LUẬN

Chương 1 đã nêu bài toán, mục tiêu, phạm vi, tác nhân, yêu cầu và giải pháp tổng thể của EAKWP; Chương 2 phân tích và thiết kế chi tiết hệ thống đó.

<!-- PAGEBREAK -->
