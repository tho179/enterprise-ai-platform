# MỞ ĐẦU

Đồ án trình bày quá trình phân tích, thiết kế, xây dựng và đánh giá EAKWP, hệ thống chạy trong mạng nội bộ doanh nghiệp, trả lời câu hỏi tiếng Việt về tài liệu của công ty kèm trích dẫn nguồn và xử lý các nghiệp vụ văn phòng. Phần Mở đầu nêu bối cảnh, mục tiêu, đối tượng và phạm vi, phương pháp, đóng góp và bố cục của quyển.

## • Bối cảnh và lý do chọn đề tài

Tài liệu nội bộ (điều lệ, nội quy, quy chế, hướng dẫn) ngày càng nhiều và thay đổi theo từng phiên bản, nhưng việc tra cứu phần lớn vẫn là mở thư mục, tìm theo từ khóa và đọc lướt. Cách làm đó tốn thời gian, dễ dùng nhầm bản cũ và dồn câu hỏi lặp lại về bộ phận Nhân sự và IT. Xin nghỉ phép hay báo sự cố máy tính lại nằm ở nơi khác, tách khỏi chính các quy định liên quan.

Mô hình ngôn ngữ lớn (LLM) trả lời tự nhiên nhưng có ba trở ngại khi dùng trong doanh nghiệp: không biết tài liệu nội bộ, có thể bịa và không cho biết căn cứ. RAG (sinh có tăng cường truy xuất) [@rag] chỉ cho LLM trả lời từ những đoạn tài liệu đã tìm được; GraphRAG [@graphrag] thêm đồ thị tri thức để khai thác quan hệ giữa các văn bản, chẳng hạn văn bản nào thay thế văn bản nào. Từ nhu cầu đó, nhóm thực hiện đề tài “Hệ thống quản lý tri thức doanh nghiệp và xử lý yêu cầu nghiệp vụ ứng dụng RAG và AI tạo sinh”, gọi tắt là EAKWP (Enterprise AI Knowledge Workspace Platform).

## • Mục tiêu nghiên cứu

Mục tiêu tổng quát: xây dựng hệ thống hỏi đáp có trích dẫn trên tài liệu nội bộ tiếng Việt và xử lý yêu cầu nghiệp vụ, chạy được trong mạng nội bộ. Mục tiêu cụ thể:

- MT1. Phân tích, thiết kế và hiện thực hệ thống theo kiến trúc microservice, đóng gói bằng Docker Compose.
- MT2. Biến tài liệu nhiều định dạng, kể cả bản quét, thành các đoạn giữ cấu trúc Chương – Điều – Khoản và số trang.
- MT3. Chọn mô hình học sâu biểu diễn văn bản tiếng Việt bằng thực nghiệm, có thử tinh chỉnh trên dữ liệu tiếng Việt.
- MT4. Xây dựng cơ sở tri thức đồ thị trên Neo4j và kết hợp truy xuất vector với đồ thị (GraphRAG).
- MT5. Xây dựng Agent chọn cách truy xuất theo luật và từ chối khi không đủ căn cứ.
- MT6. Hỗ trợ đơn nghỉ phép, yêu cầu hỗ trợ IT, giao việc, ghi giờ làm và đánh giá định kỳ.
- MT7. Đánh giá hệ thống bằng bộ câu hỏi có đáp án và kiểm thử tự động.

## • Đối tượng và phạm vi nghiên cứu

Đối tượng nghiên cứu:

- Tài liệu nội bộ tiếng Việt: văn bản có lớp chữ, văn bản quét, văn bản chia Chương, Điều, Khoản.
- Các kỹ thuật OCR, nhúng văn bản, chấm lại, cơ sở dữ liệu vector, đồ thị tri thức, LLM và Agent.
- Kiến trúc microservice và quy trình nghiệp vụ văn phòng.

Phạm vi nghiên cứu:

- Hệ thống chạy trên một máy chủ, chỉ dùng CPU; tài liệu mật chỉ gửi tới mô hình cục bộ.
- Hỏi đáp trên tài liệu đã được quản trị viên duyệt; quyền đọc xét theo vai trò, chưa xét theo phòng ban.
- Không huấn luyện mô hình từ đầu, không tinh chỉnh LLM; không tính lương, không chấm công bằng thiết bị.

## • Phương pháp nghiên cứu

- Lý thuyết: kiến trúc microservice [@richardson], Transformer [@vaswani], học tương phản cho biểu diễn câu [@sbert], RAG, đồ thị tri thức [@kgsurvey] và học tăng cường [@ucb].
- Phân tích và thiết kế hướng đối tượng bằng UML [@uml].
- Thực nghiệm: so sánh mô hình bằng Recall@k, MRR và độ trễ; đánh giá đầu–cuối trên bộ 100 câu hỏi có đáp án; so sánh Agent luật với chính sách học.
- Kỹ nghệ phần mềm: kiểm thử tự động cho từng dịch vụ và tích hợp liên tục.

## • Đóng góp của đề tài

- Một hệ thống hoàn chỉnh gồm 13 container, chạy bằng một lệnh, có 823 kiểm thử tự động.
- Một pipeline tài liệu tiếng Việt giữ cấu trúc Chương – Điều – Khoản, trích dẫn mở tới đúng vùng trên tệp gốc.
- Một cơ sở tri thức đồ thị trong đó bản thể, luật suy diễn và luật của Agent là dữ liệu viết bằng Cypher; mỗi kết luận ghi lại luật đã đưa ra nó.
- Các lựa chọn mô hình được quyết định bằng số đo trên dữ liệu thật, kể cả các phương án bị loại.

Về thực tiễn, trên bộ 100 câu hỏi Agent trả lời đạt 96 câu; đơn nghỉ, yêu cầu IT, công việc và đánh giá được xử lý trên cùng hệ thống.

## • Bố cục của quyển

- Chương 1. Tổng quan. Nêu bài toán quản lý tri thức và nghiệp vụ văn phòng trong doanh nghiệp, điểm lại sáu thế hệ hệ thống quản lý tri thức và khảo sát tám hệ thống đang được dùng. So sánh chúng với EAKWP để tìm khoảng trống, từ đó đề xuất giải pháp và điểm mới.
- Chương 2. Phân tích và thiết kế. Xác định sáu tác nhân và 62 chức năng trong bảy module, so sánh các kiểu kiến trúc để chọn microservice. Ba chức năng chính được phân tích bằng use case, kịch bản và biểu đồ tuần tự; phần thiết kế gồm lớp thực thể, cơ sở dữ liệu của từng dịch vụ, biểu đồ gói và lớp thiết kế.
- Chương 3. Học sâu cho biểu diễn ngữ nghĩa. Giải thích mô hình nhúng và cross-encoder qua một câu hỏi xuyên suốt, nêu nguồn dữ liệu và tinh chỉnh E5-Small trên bộ Zalo. So sánh bảy cách tìm trên hai bộ câu hỏi, chọn E5-Small kèm cross-encoder và phân tích vì sao bản tinh chỉnh kém đi trên tài liệu của doanh nghiệp.
- Chương 4. Cơ sở tri thức đồ thị và GraphRAG. Trình bày đường đi từ tệp PDF tới kho vector, sáu bước RAG trả lời một câu hỏi, cách dựng đồ thị tri thức bằng luật Cypher và cách GraphRAG dùng đồ thị. Đánh giá trên 100 câu hỏi cho thấy đồ thị đóng góp gì và chưa làm được gì.
- Chương 5. Tích hợp, Agent và đánh giá. Ghép các phần trên thành luồng hỏi đáp đầu–cuối qua các dịch vụ, có phân quyền và quản trị tài liệu; trình bày Agent theo luật và so sánh với học tăng cường. Nửa sau là kế hoạch và kết quả kiểm thử: 823 ca tự động, 51 ca chức năng, Agent đạt 96/100 câu.
- Chương 6. Cài đặt, triển khai và kết quả chạy. Mô tả 13 container và lý do của từng container, cách cài đặt, khởi động, nạp dữ liệu, theo dõi một yêu cầu, sao lưu và khôi phục; sau cùng là kết quả chạy các chức năng trên giao diện.

Phần Kết luận tổng kết kết quả, hạn chế và hướng phát triển; phụ lục chứa đặc tả chi tiết và các sơ đồ còn lại.

<!-- PAGEBREAK -->

# CHƯƠNG 1. TỔNG QUAN VỀ BÀI TOÁN QUẢN LÝ TRI THỨC DOANH NGHIỆP VÀ HỆ THỐNG EAKWP

Chương này nêu bài toán quản lý tri thức và nghiệp vụ văn phòng, điểm lại các thế hệ hệ thống đã được dùng, khảo sát tám hệ thống hiện có về chức năng, công nghệ và cách dùng AI, so sánh chúng để tìm khoảng trống, rồi đề xuất giải pháp EAKWP.

## 1.1. Bài toán và nhu cầu thực tế

a) Đặc điểm của tài liệu nội bộ

- Nhiều định dạng: PDF có lớp chữ, PDF quét từ bản giấy, phông chữ cũ TCVN3 và VNI, Word, Excel, trang web.
- Có cấu trúc Chương – Điều – Khoản: câu trả lời đúng phải chỉ ra được điều nào, trang nào.
- Nhiều phiên bản: chỉ bản hiện hành, đã được người có thẩm quyền duyệt, mới là căn cứ.
- Nhiều mức mật: có tài liệu không được gửi ra dịch vụ bên ngoài.

b) Hai câu hỏi minh họa

- “Hội đồng Quản trị gồm bao nhiêu thành viên?”. Đáp án “từ 03 đến 11 thành viên” nằm trong hai bản điều lệ, hai quy chế nội bộ và Luật Doanh nghiệp. Cụm “Hội đồng Quản trị” có ở hàng trăm đoạn, bên cạnh là những con số khác rất dễ nhầm, như Ủy ban Kiểm toán “từ 02 thành viên” hay Hội đồng thành viên “từ 03 đến 07 thành viên”. Trả lời đúng là tìm ra đúng điều khoản và dẫn văn bản nội bộ đang áp dụng.
- “Vốn điều lệ hiện nay là bao nhiêu?”. Tài liệu qua các năm ghi mười hai con số khác nhau, chỉ một con số là hiện hành. Tìm đúng đoạn chưa đủ, hệ thống còn phải biết bản nào thay thế bản nào.

Câu thứ nhất được theo dõi xuyên suốt Chương 3 và Chương 4.

c) Nghiệp vụ đi kèm

Xin nghỉ phép, báo sự cố máy tính, giao việc và đánh giá đều có người gửi, người duyệt, trạng thái, lịch sử và thường cần chính các quy định trong tài liệu (số ngày phép, quy trình xử lý sự cố). Vì vậy cần một nền tảng vừa khai thác tri thức vừa xử lý nghiệp vụ.

d) Người dùng và yêu cầu chính

| Người dùng | Cần gì ở hệ thống |
| :--- | :--- |
| Nhân viên | Hỏi bằng tiếng Việt, nhận câu trả lời có nguồn; gửi đơn nghỉ, yêu cầu IT; xem việc được giao |
| Hỗ trợ IT | Hàng đợi yêu cầu đã phân loại sẵn, có gợi ý cách xử lý |
| Quản lý | Duyệt đơn của nhân viên mình; giao việc, xác nhận giờ, đánh giá trên số liệu |
| Quản trị viên | Kiểm soát tài liệu nào được dùng để trả lời, ai được đọc, AI đã trả lời gì |

*Bảng 1.1. Nhu cầu của bốn nhóm người dùng.*

Ba yêu cầu xuyên suốt: trả lời phải có căn cứ, không đủ căn cứ thì từ chối; mỗi người chỉ thấy nội dung mình được đọc, kể cả trong câu trả lời của AI; tài liệu mật không rời mạng nội bộ. Đề tài dùng các văn bản Công ty Cổ phần Hàng tiêu dùng Masan công bố trên trang web của công ty làm tài liệu nội bộ của một doanh nghiệp giả định, chỉ cho mục đích học tập.

## 1.2. Các thế hệ hệ thống quản lý tri thức

Trước khi có trợ lý AI, doanh nghiệp đã dùng nhiều loại hệ thống để lưu và tìm tài liệu. Mỗi thế hệ giải quyết được một điểm yếu của thế hệ trước và để lại một điểm yếu mới.

Xét câu hỏi “Vốn điều lệ hiện nay là bao nhiêu?”:

- Thư mục dùng chung, wiki và phần mềm quản lý tài liệu trả về danh sách tệp hoặc trang; người hỏi tự mở từng bản để đối chiếu.
- Chatbot theo kịch bản trả lời đúng nếu đã có người soạn sẵn câu này và nhớ sửa mỗi lần vốn thay đổi.
- Trợ lý RAG trả lời được ngay, nhưng đoạn giống câu hỏi nhất có thể nằm trong bản điều lệ đã hết hiệu lực.
- Trợ lý GraphRAG biết các bản điều lệ là những phiên bản của cùng một văn bản, nếu đồ thị có ghi quan hệ đó.

| Thế hệ | Cách lưu và tìm | Giải quyết được | Còn thiếu |
| :--- | :--- | :--- | :--- |
| 1. Thư mục dùng chung | Tệp trong thư mục mạng; tìm theo tên tệp | Mọi người lấy được cùng một tệp | Không biết bản nào mới; phải nhớ tệp ở đâu |
| 2. Wiki nội bộ | Trang web do nhân viên viết; tìm theo từ khóa | Dễ viết, dễ liên kết, có lịch sử sửa | Nội dung tự do, ít kiểm duyệt; tệp gốc nằm ngoài |
| 3. Quản lý tài liệu (DMS) | Tệp kèm phiên bản, quyền, luồng duyệt; tìm toàn văn | Kiểm soát phiên bản và quyền đọc | Trả về cả tệp, người dùng tự đọc để tìm ý |
| 4. Chatbot theo kịch bản | Câu hỏi mẫu gắn câu trả lời soạn sẵn | Trả lời ngay bằng hội thoại | Chỉ trả lời câu đã soạn; tốn công cập nhật |
| 5. Trợ lý RAG | Đoạn văn bản và vector; LLM viết câu trả lời | Hiểu câu hỏi tự nhiên, trả lời kèm nguồn | Không phân biệt bản cũ với bản hiện hành; khó giải thích |
| 6. Trợ lý GraphRAG | Thêm đồ thị các thực thể và quan hệ | Dùng được quan hệ giữa văn bản | Dựng đồ thị bằng LLM tốn kém, khó kiểm tra |

*Bảng 1.2. Sáu thế hệ hệ thống quản lý tri thức.*

Các hệ thống hiện nay phần lớn thuộc thế hệ 5 và đang thêm đồ thị hoặc Agent. Mục 1.3 khảo sát tám hệ thống đại diện.

## 1.3. Khảo sát các hệ thống hiện có

Tám hệ thống được chọn gồm bốn nhóm: nền tảng làm việc quốc tế (Confluence với Rovo, Microsoft 365 Copilot, Notion AI), nền tảng quản trị của Việt Nam (MISA AMIS), công cụ chuyên hỏi đáp tài liệu (Glean, Gemini Notebook) và mã nguồn mở tự cài (Dify, AnythingLLM). Mỗi hệ thống được xét theo bốn mục: a) giới thiệu, b) chức năng, c) công nghệ và cách dùng AI, d) ưu, nhược điểm. Thông tin lấy từ trang web và tài liệu chính thức của hãng; điều hãng không công bố được ghi “không nêu”.

### 1.3.1. Confluence với Rovo

a) Giới thiệu: Confluence là nơi soạn và lưu tài liệu nội bộ của Atlassian; Rovo là phần AI dùng chung cho Confluence và Jira (support.atlassian.com/rovo).

![Rovo trả lời kèm nguồn {h=5.0}](assets/khao_sat/ks_rovo.png)

*Hình 1.1. Rovo trả lời câu hỏi kèm nguồn (ảnh của hãng).*

b) Chức năng: tìm kiếm và hỏi đáp trên Confluence, Jira và ứng dụng ngoài; Agent tự cấu hình. Gói Premium có luồng duyệt trang trước khi xuất bản; yêu cầu hỗ trợ IT nằm ở sản phẩm riêng là Jira Service Management.

c) Công nghệ và cách dùng AI: Teamwork Graph nối nội dung, con người và công việc, làm ngữ cảnh cho tìm kiếm; bộ nối đưa Google Drive, SharePoint, GitHub… vào cùng chỉ mục. LLM do Atlassian tự chạy hoặc của OpenAI, Anthropic, Google; câu trả lời chỉ lấy từ nội dung người hỏi được xem và kèm nguồn.

d) Ưu, nhược điểm. Ưu: đồ thị có sẵn từ dữ liệu làm việc, nhiều bộ nối, giữ quyền đọc khi hỏi AI. Nhược: chỉ chạy trên đám mây; không nêu cách xử lý văn bản hết hiệu lực.

### 1.3.2. Microsoft 365 Copilot

a) Giới thiệu: trợ lý AI trong bộ Microsoft 365, làm việc trên thư, tệp, cuộc họp và đoạn chat của tổ chức (learn.microsoft.com/copilot).

![Copilot Search {h=5.0}](assets/khao_sat/ks_copilot.png)

*Hình 1.2. Tìm kiếm trên dữ liệu của tổ chức bằng Copilot (ảnh của hãng).*

b) Chức năng: hỏi đáp, tóm tắt, soạn thảo ngay trong Word, Excel, Outlook, Teams. SharePoint giữ phiên bản tệp và có thể bắt buộc duyệt; giao việc bằng Planner; đơn nghỉ hay hỗ trợ IT phải tự dựng bằng Power Automate.

c) Công nghệ và cách dùng AI: semantic index là chỉ mục từ vựng và vector của mọi tệp trong SharePoint. Câu hỏi được ghép với dữ liệu lấy từ Microsoft Graph và chỉ mục, gửi tới LLM (OpenAI, Anthropic hoặc mô hình của Microsoft), rồi trả lời kèm nguồn; chỉ dùng dữ liệu người hỏi có quyền xem.

d) Ưu, nhược điểm. Ưu: gắn với công cụ văn phòng quen thuộc, tìm cả từ khóa lẫn ngữ nghĩa, phân quyền chặt. Nhược: dữ liệu nằm trên đám mây của Microsoft; nghiệp vụ phải tự dựng; không chọn được mô hình nhúng hay ngưỡng truy xuất.

### 1.3.3. Notion AI

a) Giới thiệu: Notion là không gian làm việc gồm trang, bảng và dự án; Notion AI thêm hỏi đáp và soạn thảo (notion.com/help/enterprise-search).

![Notion AI {h=5.0}](assets/khao_sat/ks_notion.png)

*Hình 1.3. Chọn phạm vi nguồn khi hỏi Notion AI (ảnh của hãng).*

b) Chức năng: Enterprise Search trả lời từ không gian làm việc và các ứng dụng đã nối (Slack, Teams, Google Drive, Jira), người hỏi chọn phạm vi nguồn. Có quản lý dự án bằng bảng, không có nghiệp vụ nghỉ phép hay hỗ trợ IT.

c) Công nghệ và cách dùng AI: nội dung được nhúng vào cơ sở dữ liệu vector, quyền được kiểm tra lúc hỏi; LLM của OpenAI, Anthropic, Google; câu trả lời ghi nguồn.

d) Ưu, nhược điểm. Ưu: viết, lưu và hỏi trên cùng một nơi; nối được nhiều ứng dụng. Nhược: chỉ có trên đám mây, tìm kiếm doanh nghiệp chỉ ở gói cao; không duyệt tài liệu trước khi AI dùng.

### 1.3.4. MISA AMIS

a) Giới thiệu: nền tảng quản trị doanh nghiệp của Việt Nam với hơn 40 ứng dụng về tài chính, bán hàng, nhân sự, văn phòng số, sản xuất (amis.misa.vn); gần nhất với phần nghiệp vụ của đề tài.

![MISA AMIS OneAI {h=5.0}](assets/khao_sat/ks_misa.png)

*Hình 1.4. Nạp tài liệu cho trợ lý của AMIS OneAI (ảnh của hãng).*

b) Chức năng: AMIS Chấm công tạo và duyệt đơn nghỉ; AMIS Công việc giao việc, theo dõi tiến độ; AMIS Đánh giá chạy kỳ đánh giá theo tiêu chí. AMIS OneAI tạo trợ lý trả lời theo tệp Word, Excel, PDF hoặc liên kết do doanh nghiệp tải lên.

c) Công nghệ và cách dùng AI: chọn giữa GPT, Gemini, Claude, Grok và MISA AI, có lớp che tên công ty, số điện thoại, email trước khi gửi đi. Hãng không nêu cách truy xuất, việc trích dẫn nguồn và lọc theo quyền.

d) Ưu, nhược điểm. Ưu: nghiệp vụ đầy đủ, giao diện tiếng Việt, hợp quy định trong nước. Nhược: chạy hoàn toàn trên đám mây; hỏi đáp tài liệu là công cụ riêng, không nêu cách kiểm chứng câu trả lời.

### 1.3.5. Glean

a) Giới thiệu: nền tảng tìm kiếm và trợ lý AI đặt trên các ứng dụng sẵn có của tổ chức thay vì thay thế chúng (glean.com/enterprise-search).

b) Chức năng: một ô tìm kiếm cho mọi ứng dụng đã nối, trợ lý trả lời có trích dẫn, Agent làm việc nhiều bước; không có nghiệp vụ dựng sẵn.

c) Công nghệ và cách dùng AI: bộ nối đưa nội dung, quyền và thông tin con người vào đồ thị Enterprise Graph; tìm kiếm lai từ khóa và ngữ nghĩa, xếp hạng theo người hỏi, rồi đưa cho LLM viết câu trả lời.

d) Ưu, nhược điểm. Ưu: gần nhất với GraphRAG trong các sản phẩm thương mại; phủ nhiều nguồn dữ liệu. Nhược: phụ thuộc bộ nối của hệ thống nguồn; không nêu cách biết văn bản nào còn hiệu lực.

### 1.3.6. Gemini Notebook

a) Giới thiệu: Gemini Notebook, trước đây là NotebookLM, là công cụ nghiên cứu tài liệu của Google; mỗi sổ là một tập nguồn do người dùng tự thêm (workspace.google.com/products/notebooklm).

![Gemini Notebook {h=5.0}](assets/khao_sat/ks_gemini_notebook.png)

*Hình 1.5. Ba vùng Nguồn, Hỏi đáp và Studio của Gemini Notebook (ảnh của hãng).*

b) Chức năng: hỏi đáp và tóm tắt chỉ trong các nguồn của sổ, bấm số trích dẫn để mở đoạn gốc; Studio tạo bản tóm tắt âm thanh, sơ đồ tư duy, bài kiểm tra từ cùng nguồn.

c) Công nghệ và cách dùng AI: dùng mô hình Gemini, câu trả lời bám vào nguồn đã chọn; cách cắt đoạn và truy xuất không nêu. Dữ liệu bản doanh nghiệp nằm trong dự án Google Cloud của khách hàng.

d) Ưu, nhược điểm. Ưu: trích dẫn tới đúng đoạn rất rõ, đọc tài liệu dài tốt, dễ dùng. Nhược: nguồn là bản sao lúc thêm, không tự cập nhật; làm việc theo sổ, không phải kho chung có duyệt và phiên bản; không có nghiệp vụ.

### 1.3.7. Dify

a) Giới thiệu: nền tảng mã nguồn mở để tự dựng ứng dụng LLM, từ chatbot tới Agent, bằng cách nối các khối trên màn hình (docs.dify.ai).

![Dify {h=5.0}](assets/khao_sat/ks_dify.png)

*Hình 1.6. Chọn cách truy xuất cho kho tri thức của Dify (ảnh của hãng).*

b) Chức năng: tạo kho tri thức từ tệp, dựng luồng xử lý và Agent, xuất thành trang web hoặc API; nghiệp vụ và luồng duyệt tài liệu phải tự dựng.

c) Công nghệ và cách dùng AI: cắt đoạn kiểu chung hoặc cha–con; tìm theo vector, toàn văn hoặc lai, mặc định lấy 3 đoạn, mô hình chấm lại tắt. Bản tự cài dùng Docker Compose với PostgreSQL, Redis, Weaviate.

d) Ưu, nhược điểm. Ưu: chạy được trong mạng nội bộ, thấy và chỉnh được từng bước của RAG. Nhược: là bộ công cụ chứ chưa phải hệ thống dùng ngay; cắt đoạn theo độ dài, không hiểu Điều, Khoản.

### 1.3.8. AnythingLLM

a) Giới thiệu: trợ lý tài liệu mã nguồn mở (giấy phép MIT), có bản cài trên máy cá nhân và bản Docker cho nhiều người (docs.anythingllm.com).

![AnythingLLM {h=5.0}](assets/khao_sat/ks_anythingllm.png)

*Hình 1.7. AnythingLLM tóm tắt một tệp PDF và nêu nguồn (ảnh của hãng).*

b) Chức năng: tài liệu nhóm theo không gian làm việc, hỏi đáp có trích dẫn; bản Docker có ba vai trò, người dùng thường chỉ hỏi trong không gian được thêm vào.

c) Công nghệ và cách dùng AI: mô hình nhúng chạy trên CPU, vector lưu trong LanceDB, mỗi câu hỏi lấy 4 đến 6 đoạn; LLM chạy cục bộ (Ollama) hoặc gọi dịch vụ ngoài.

d) Ưu, nhược điểm. Ưu: cài nhanh, nhẹ (2 GB RAM), giữ được dữ liệu tại chỗ. Nhược: chỉ tìm theo độ giống vector; không có phiên bản, duyệt tài liệu hay nghiệp vụ.

## 1.4. So sánh và khoảng trống

Mục này đặt EAKWP cạnh tám hệ thống của mục 1.3 theo ba mặt: chức năng người dùng thấy, công nghệ và cách triển khai, cách dùng AI. Thông tin về tám hệ thống lấy từ tài liệu công khai của hãng, nên ô “–” hay “không nêu” nghĩa là hãng không có hoặc không công bố, chưa chắc là không làm được. Khoảng trống là nhu cầu đã nêu ở mục 1.1 mà chưa hệ thống nào đáp ứng đủ.

a) So sánh chức năng

| Hệ thống | Kèm nguồn | Lọc theo quyền | Duyệt tài liệu | Biết hiệu lực | Nghỉ phép | Hỗ trợ IT | Giao việc | Đánh giá |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Confluence, Rovo | Có | Có | Gói Premium | – | – | Sản phẩm riêng | Jira | – |
| Microsoft 365 Copilot | Có | Có | Qua SharePoint | Bản mới nhất | Tự dựng | Tự dựng | Planner | – |
| Notion AI | Có | Có | – | – | – | – | Có | – |
| MISA AMIS | – | – | – | – | Có | Tự dựng | Có | Có |
| Glean | Có | Có | – | – | – | – | – | – |
| Gemini Notebook | Có | Theo sổ | – | – | – | – | – | – |
| Dify | Có | Một phần | – | – | Tự dựng | Tự dựng | – | – |
| AnythingLLM | Có | Theo nhóm | – | – | – | – | – | – |
| EAKWP | Có | Có | Có | Có | Có | Có | Có | Có |

*Bảng 1.3. So sánh chức năng (–: không có hoặc hãng không nêu).*

b) So sánh công nghệ và triển khai

| Hệ thống | Nơi chạy | Kho tìm kiếm | Nguồn dữ liệu | Mã nguồn |
| :--- | :--- | :--- | :--- | :--- |
| Confluence, Rovo | Đám mây Atlassian | Teamwork Graph và chỉ mục | Confluence, Jira, bộ nối | Đóng |
| Microsoft 365 Copilot | Đám mây Microsoft | Semantic index, Microsoft Graph | Thư, tệp, chat của tổ chức | Đóng |
| Notion AI | Đám mây Notion | Cơ sở dữ liệu vector | Trang Notion, bộ nối | Đóng |
| MISA AMIS | Đám mây MISA | Không nêu | Tệp tải lên, liên kết | Đóng |
| Glean | Không nêu | Chỉ mục lai, Enterprise Graph | Bộ nối tới ứng dụng | Đóng |
| Gemini Notebook | Đám mây Google | Không nêu | Nguồn thêm vào từng sổ | Đóng |
| Dify | Đám mây hoặc tự cài | Weaviate (mặc định) | Tệp tải lên | Mở |
| AnythingLLM | Máy cá nhân, Docker | LanceDB (mặc định) | Tệp tải lên, trang web | Mở (MIT) |
| EAKWP | Docker Compose nội bộ | Qdrant và Neo4j | Tài liệu đã duyệt, trang web tin cậy | Tự xây dựng |

*Bảng 1.4. So sánh công nghệ và cách triển khai.*

c) So sánh cách dùng AI

| Hệ thống | Cách tìm đoạn | Dùng đồ thị | LLM | Khi không đủ căn cứ |
| :--- | :--- | :--- | :--- | :--- |
| Confluence, Rovo | Không nêu chi tiết | Đồ thị công việc | Atlassian tự chạy, OpenAI, Anthropic, Google | Không nêu |
| Microsoft 365 Copilot | Từ vựng và vector | Microsoft Graph | OpenAI, Anthropic, Microsoft | Không nêu |
| Notion AI | Vector | Không | OpenAI, Anthropic, Google | Không nêu |
| MISA AMIS | Không nêu | Không nêu | GPT, Gemini, Claude, Grok, MISA AI | Không nêu |
| Glean | Lai từ khóa và ngữ nghĩa | Enterprise Graph | Không nêu | Không nêu |
| Gemini Notebook | Không nêu | Không nêu | Gemini | Chỉ dựa trên nguồn của sổ |
| Dify | Vector, toàn văn hoặc lai; chấm lại tùy chọn | Không | Tự chọn | Tự cấu hình ngưỡng |
| AnythingLLM | Vector | Không | Tự chọn, có cục bộ | Lọc đoạn có điểm thấp |
| EAKWP | Vector, từ khóa và đồ thị; luôn chấm lại | Đồ thị văn bản có phiên bản, luật suy diễn | Tự chọn; tài liệu mật chỉ dùng LLM cục bộ | Cổng điểm và luật từ chối, kiểm tra lại câu trả lời |

*Bảng 1.5. So sánh cách dùng AI.*

d) Khoảng trống. Đọc ba bảng theo nhu cầu của mục 1.1, có bốn chỗ chưa hệ thống nào đáp ứng:

- Chạy tại chỗ mà vẫn có nghiệp vụ. Doanh nghiệp cần giữ tài liệu mật trong mạng nội bộ và xử lý đơn nghỉ, yêu cầu IT trên cùng hệ thống. Bảng 1.3 và 1.4 cho thấy hệ thống có nghiệp vụ hoặc phân quyền tốt (AMIS, Copilot, Rovo) đều chạy trên đám mây; hai hệ thống tự cài được (Dify, AnythingLLM) chỉ hỏi đáp.
- Biết văn bản nào còn hiệu lực. Cột “Biết hiệu lực” của Bảng 1.3 gần như trống: Copilot chỉ đưa bản mới nhất của cùng một tệp. Đồ thị của Rovo, Copilot và Glean nối người với công việc, không nối văn bản cũ với văn bản thay thế nó, nên câu hỏi về vốn điều lệ ở mục 1.1 vẫn có thể nhận con số cũ.
- Giữ cấu trúc Chương, Điều, Khoản. Các hệ thống có công bố cách cắt đoạn (Bảng 1.5) đều cắt theo độ dài như văn bản thường, nên một đoạn trích dễ lẫn hai Điều và trích dẫn không chỉ đúng điều khoản.
- Kiểm chứng và từ chối. Cột cuối của Bảng 1.5 phần lớn là “không nêu”; không hệ thống nào công bố số đo chất lượng truy xuất trên tiếng Việt hay luật quyết định khi nào từ chối.

## 1.5. Giải pháp đề xuất và điểm mới

EAKWP lấp các khoảng trống trên bằng một hệ thống chạy hoàn toàn trong mạng nội bộ: giao diện React, năm dịch vụ nghiệp vụ Spring Boot sau một api-gateway, một dịch vụ AI bằng Python và năm kho dữ liệu.

| Khoảng trống | EAKWP làm gì | Trình bày ở |
| :--- | :--- | :--- |
| Tại chỗ và có nghiệp vụ | Một lệnh Docker Compose; nghỉ phép, hỗ trợ IT, công việc, đánh giá dùng chung tài khoản và kho tri thức | Chương 2, 6 |
| Hiệu lực văn bản | Tài liệu phải được duyệt; đồ thị ghi phiên bản, quan hệ thay thế, trùng lặp và mâu thuẫn | Chương 4 |
| Cấu trúc Chương, Điều, Khoản | Cắt đoạn theo cấu trúc văn bản; mỗi đoạn giữ đường dẫn mục và trang | Chương 4 |
| Chất lượng trên tiếng Việt | So sánh và tinh chỉnh mô hình nhúng, công bố số đo | Chương 3 |
| Kiểm chứng và từ chối | Agent theo luật lưu trong đồ thị; từ chối khi bằng chứng yếu; ghi vết từng bước | Chương 5 |

*Bảng 1.6. Khoảng trống và giải pháp của EAKWP.*

Ba điểm mới so với các hệ thống đã khảo sát:

- Luật là dữ liệu. Bản thể, luật giải quyết mâu thuẫn và luật của Agent nằm trong Neo4j và chạy bằng Cypher, sửa được mà không cần sửa chương trình.
- Đồ thị được dựng từ cấu trúc văn bản và luật, không nhờ LLM đoán quan hệ, nên dựng nhanh, lặp lại được và kiểm tra được.
- Mỗi lựa chọn có số đo: mô hình nhúng, mô hình chấm lại, cách truy xuất và chính sách của Agent đều được so sánh.

## 1.6. KẾT LUẬN

Chương đã nêu bài toán, sáu thế hệ hệ thống quản lý tri thức và tám hệ thống hiện có. Không hệ thống nào có đủ hỏi đáp có căn cứ, quản trị hiệu lực tài liệu và nghiệp vụ văn phòng trên một nền tảng chạy tại chỗ. Đó là mục tiêu của EAKWP.

<!-- PAGEBREAK -->
