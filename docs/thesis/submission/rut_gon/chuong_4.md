# CHƯƠNG 4. CƠ SỞ TRI THỨC ĐỒ THỊ VÀ GRAPHRAG

Chương này trình bày cơ sở tri thức (KB) của EAKWP và cách nó được nối với RAG. Chương đi từ pipeline biến tài liệu thành đoạn trích dẫn được và luồng truy xuất lai, tới mô hình đồ thị ba tầng trong Neo4j, bản thể và luật suy diễn viết bằng Cypher, các vấn đề khi gộp nhiều nguồn (trùng lặp, phiên bản, tên gọi khác nhau, mâu thuẫn, văn bản sửa đổi) và cách giải quyết, rồi kết thúc bằng cơ chế cập nhật và đánh giá KB trên dữ liệu thật. Mã nguồn chi tiết và các đồ thị minh họa thêm ở Phụ lục C.

## 4.1. Vấn đề đặt ra và phạm vi giải quyết

Để hỏi đáp có căn cứ, tri thức trong 35 tệp PDF (Điều lệ, các phụ lục sửa đổi, quy chế, quy trình, nội quy và thỏa ước lao động của một công ty đại chúng, lấy từ tài liệu công bố công khai và dùng cho mục đích học tập, đóng vai tài liệu nội bộ), 10 trang web công khai và các tài liệu người dùng tải lên phải được tổ chức thành một cơ sở tri thức (knowledge base, KB) có cấu trúc, truy vết được nguồn, cập nhật được và nối được vào luồng sinh câu trả lời có tăng cường truy xuất (RAG) [@rag]. Chương trả lời bảy câu hỏi ở Bảng 4.1.

| Mã | Câu hỏi | Mục |
| :--- | :--- | :--- |
| T1 | Biến PDF quét, văn bản pháp quy Chương/Điều/Khoản thành đoạn có ngữ cảnh và trích dẫn được thế nào? | 4.3 |
| T2 | KB biểu diễn dưới dạng nào, tri thức miền và luật viết ở đâu, KB lưu ở đâu? | 4.5, 4.6 |
| T3 | KB khai thác từ đâu, gộp nhiều nguồn gặp vấn đề gì: trùng lặp, phiên bản, văn bản sửa đổi một phần, song ngữ, nhiễu OCR, tên gọi khác nhau, mâu thuẫn? | 4.5, 4.7 |
| T4 | Phép trích xuất nào đáng tin hơn; hai tên gần giống có phải một thực thể? | 4.7 |
| T5 | KB nối với RAG thế nào? | 4.4, 4.8 |
| T6 | Tài liệu thêm, sửa, xóa thì KB cập nhật ra sao? | 4.9 |
| T7 | Đánh giá KB bằng chỉ số gì? | 4.10 |

*Bảng 4.1. Bảy câu hỏi của chương.*

Thực thể và quan hệ được trích xuất theo luật với độ tin cậy đo được; suy diễn là các truy vấn Cypher đọc luật được lưu trong KB.

## 4.2. Đồ thị tri thức và GraphRAG

### 4.2.1. Từ dữ liệu đến tri thức

Một tệp PDF là dữ liệu; chuỗi ký tự, số trang và tọa độ dòng bóc tách từ tệp là thông tin; thông tin thành tri thức khi được tổ chức theo cấu trúc (Chương, Điều, trang), gắn ngữ nghĩa (đây là quyền hạn của ai) và truy vết được (nguồn nào, phiên bản nào). Ví dụ: "Chủ tịch HĐQT có quyền triệu tập họp HĐQT — Điều 39, Chương VII, trang 12, Điều lệ 2026, đang hiệu lực".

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

RAG bổ sung cho LLM các đoạn văn bản truy xuất được, để câu trả lời dựa trên tài liệu thay vì trí nhớ của mô hình [@rag]. Kho vector trả lời tốt câu hỏi "đoạn nào nói về X", nhưng yếu ở bốn loại yêu cầu của văn bản quản trị: quan hệ giữa điều khoản ("Điều 27 dẫn chiếu điều nào"), thực thể xuyên tài liệu ("tài liệu nào quy định về Ủy ban Kiểm toán"), phiên bản ("vốn điều lệ hiện hành là bao nhiêu") và nguồn gốc ("thông tin từ văn bản chính thức hay trang web"). Đồ thị tri thức biểu diễn thực thể và quan hệ một cách tường minh [@kgsurvey], nên GraphRAG [@graphrag] kết hợp hai đường: vector tìm đoạn giống câu hỏi, đồ thị tìm đoạn có cùng thực thể, cùng quan hệ và biết đoạn nào còn hiệu lực. Trong EAKWP, cả hai đường đổ vào cùng một cổng bằng chứng trước khi gọi LLM.

## 4.3. Pipeline từ tài liệu đến đoạn trích dẫn được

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

Hình 4.3 lần theo một trích dẫn thật về tệp gốc. Với câu hỏi "Hội đồng Quản trị gồm bao nhiêu thành viên?" (Hình 6.4), trích dẫn số 1 trỏ tới Quy chế hoạt động Hội đồng Quản trị do người dùng tải lên, trang 5 (b). Trang này là bản quét (a); sau OCR và phân đoạn theo cấu trúc, Điều 6 thành một đoạn mang đường dẫn mục Chương II → Điều 6 và các thực thể được nhận ra trong đoạn (c). Cùng mã đoạn `doc-1cb5c2d8-…-v1-c11` có trong bảng `document_chunks` của PostgreSQL (kèm tọa độ các dòng cần tô sáng, ghép từ tọa độ từng từ do OCR trả về), trong Qdrant và trong Neo4j, nên bấm trích dẫn là mở đúng trang của tệp. Tệp này cũng có trong KB1, nhưng bản KB1 được đánh dấu là trùng với bản tải lên (mục 4.7.2) nên chỉ được trích một lần.

![Từ trang PDF đến trích dẫn](assets/du_lieu/trang_doan_trich_dan.png)

*Hình 4.3. Từ trang PDF đến đoạn và trích dẫn: Quy chế hoạt động Hội đồng Quản trị, trang 5, Điều 6 (Neo4j Browser, 05/12/2026).*

## 4.4. Truy xuất lai và chọn bằng chứng

Luồng truy xuất gồm năm bước (Hình 4.4).

1. Lấy ứng viên vector từ Qdrant, lọc quyền và nhãn ngay trong truy vấn; chỉ dùng đoạn của tài liệu đã được duyệt.
2. Lấy ứng viên đồ thị: từ thực thể trong câu hỏi, tìm toàn văn có gấp dấu, tìm vector trên các nút `Chunk`, và mở rộng từ các đoạn vector tốt nhất theo cạnh dẫn chiếu và thực thể chung. PDF của KB1 và trang web của KB2 chỉ có trong Neo4j.
3. Trộn hai danh sách bằng Reciprocal Rank Fusion (RRF); sau đó chấm lại 10 ứng viên đầu bằng cross-encoder.
4. Chọn bằng chứng: mỗi đoạn được cắt thành các cửa sổ 1–4 câu; mỗi cửa sổ phải đúng dạng thông tin câu hỏi cần (Bảng 4.5) và qua cổng điểm (Bảng 4.6).
5. Sinh và kiểm định: tối đa 5 đoạn được rào trong thẻ `<tai_lieu>` gửi cho LLM; một lời gọi thứ hai kiểm định câu trả lời với đoạn trích. Không có LLM thì hệ thống trả trích đoạn nguyên văn; không có bằng chứng thì từ chối.

![Pipeline truy xuất lai nhiều tầng](assets/vp/H4_4_truy_xuat_lai.png)

*Hình 4.4. Luồng truy xuất lai.*

| Dạng | Khi câu hỏi có | Cửa sổ phải có |
| :--- | :--- | :--- |
| `article` | "Điều N" | Đúng Điều N, kể cả lỗi OCR như "Điều l3" |
| `count` | "bao nhiêu" + danh từ, "mấy" + đơn vị | Số đứng ngay trước danh từ, hoặc "số lượng … là N" |
| `time` | "bao lâu", "khi nào", "thời hạn" | Số + đơn vị đúng câu hỏi gần từ neo |
| `ratio` | "tỷ lệ", "%" | Con số % gần hành động liên quan |
| `yesno` | "có … không", "được phép" | Động từ quy phạm ("phải", "không được") gần chủ thể |
| `who` | "ai", "người nào" | Chức danh gần hành động (ký, quyết định, bổ nhiệm) |
| `anchor` | Mốc ngày "10/6/2015" | Đúng mốc đó |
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

Đi cùng các cổng là hai luật ưu tiên: nếu trong ba ứng viên đầu có đoạn nội bộ qua cổng thì đoạn tham khảo bên ngoài không được dùng; câu hỏi "Theo Quy chế X, …" chỉ tìm trong Quy chế X. Ví dụ với câu "Công ty có bao nhiêu thành viên HĐQT?", đoạn "cổ đông sở hữu 10% … ủy quyền tối đa 03 người đại diện" có nhiều từ khóa nhưng không có số đứng trước "thành viên" nên bị loại; đoạn "HĐQT có từ 03 đến 11 thành viên" đúng dạng `count` và được chọn.

## 4.5. Đồ thị tri thức Neo4j: KB1, KB2 và KB hợp nhất

### 4.5.1. Kiến trúc và nguồn khai thác

![Kiến trúc KB1, KB2 và KB hợp nhất](assets/vp/H4_2_kien_truc_kb.png)

*Hình 4.5. Kiến trúc KB1, KB2 và KB hợp nhất.*

KB1 gồm 35 PDF nghiệp vụ (3 bản Điều lệ, 22 phụ lục sửa đổi 2012–2024, 3 tài liệu nhân sự, 7 quy chế và quy trình; 395 trang). KB2 gồm 10 trang web chính thức của doanh nghiệp (giới thiệu, quan hệ cổ đông, công bố thông tin, báo cáo thường niên, tài chính, phát triển bền vững). Tài liệu người dùng tải lên và đã được duyệt được đồng bộ vào KB khi nạp. KB hợp nhất gom tất cả dưới một nút `KnowledgeBase` bằng các cạnh `HAS_DOCUMENT`, không sao chép dữ liệu.

KB1 và KB2 không phải hai cơ sở dữ liệu riêng mà là hai phân vùng logic theo nguồn trong cùng một Neo4j; truy xuất luôn chạy trên KB hợp nhất. Ranh giới nguồn được giữ vì bốn lý do: độ tin cậy khác nhau (PDF nội bộ 1,0, web công khai 0,6 vì có thể lỗi thời; nút `SourceType`, Bảng 4.8); cách nạp khác nhau, nên mỗi nguồn được nạp lại riêng; trích dẫn khác nhau (đoạn KB2 mở trang web gốc, đoạn tải lên mở PDF có tô vàng); và các vấn đề ở mục 4.7 chỉ phát hiện được khi biết tài liệu đến từ nguồn nào, ví dụ Điều lệ 2021 có ở cả KB1 lẫn tài liệu tải lên, vốn điều lệ trên web khác Điều lệ 2026.

Trong Neo4j Browser, toàn cảnh ba KB gồm 3 nút `KnowledgeBase`, 52 nút `Document` và 99 cạnh (Hình 4.6).

![Toàn cảnh KB1, KB2 và KB hợp nhất](assets/neo4j/neo4j_g1_kb_toan_canh.png)

*Hình 4.6. Toàn cảnh KB1, KB2 và KB hợp nhất trong Neo4j Browser (28/11/2026).*

| Thành phần | Tài liệu | Đoạn | Ghi chú |
| :--- | ---: | ---: | :--- |
| KB1 (PDF nội bộ) | 35 | 1.313 | 28 bản đang dùng sau khi ẩn bản trùng và phiên bản cũ |
| KB2 (web) | 10 | 31 | Cả 10 trang đang dùng |
| Tài liệu tải lên | 15 | 651 | 14 bản đang dùng; quy chế, chính sách, hướng dẫn IT, tài liệu tham khảo marketing |
| KB hợp nhất | 60 | 1.995 | 52 tài liệu đang dùng (28 + 10 + 14); 396 thực thể; 2.723 nút, 10.188 cạnh |

*Bảng 4.7. Quy mô KB trong Neo4j, đo ngày 28/11/2026.*

Mã của các nút Document, Chunk và Entity được băm từ nội dung; một tài liệu thuộc cả KB1 lẫn KB chỉ có một nút.

### 4.5.2. Mô hình đồ thị ba tầng

KB dùng mô hình đồ thị thuộc tính có nhãn (labeled property graph) [@kgsurvey]; cạnh cũng mang thuộc tính, ví dụ độ tin cậy của phép trích xuất hay luật đã giải quyết mâu thuẫn. Theo cách chia của logic mô tả, KB có tầng dữ liệu (ABox), tầng bản thể (TBox) và thêm tầng luật, cả ba trong cùng một cơ sở dữ liệu (Bảng 4.8).

| Tầng | Nhãn nút | Ý nghĩa |
| :--- | :--- | :--- |
| Dữ liệu (ABox) | `KnowledgeBase`, `Document`, `Chunk`, `Entity`, `Claim`, `IngestRun` | Kho, tài liệu (nguồn, hash, phiên bản, `is_current`, độ tin cậy, quyền, nhãn, ngày hiệu lực), đoạn, thực thể, dữ kiện số, nhật ký cập nhật |
| Bản thể (TBox) | `EntityType`, `Concept`, `Alias`, `Attribute`, `SourceType`, `ExtractionMethod`, `Lexicon` | Lớp thực thể, khái niệm chuẩn (50), tên gọi khác (144), thuộc tính đơn trị, loại nguồn, độ tin cậy phương pháp, danh sách từ |
| Luật | `Rule`, `AgentRule` | 11 luật suy diễn, 9 luật Agent |

*Bảng 4.8. Ba tầng của KB.*

Lược đồ đầy đủ của cơ sở tri thức có 15 nhãn nút và 20 kiểu quan hệ (Hình 4.7); ý nghĩa của các kiểu cạnh chính ở Bảng C.2 (Phụ lục C.2).

![Lược đồ đồ thị trong Neo4j Browser](assets/neo4j/neo4j_schema_v3.png)

*Hình 4.7. Lược đồ cơ sở tri thức trong Neo4j.*

Trên Quy chế hoạt động HĐQT (54 nút, 122 cạnh), các thực thể được nhiều đoạn cùng nhắc như "Hội đồng Quản trị", "Đại hội đồng cổ đông", "Luật Doanh nghiệp" nằm ở giữa đồ thị tài liệu, còn các nút "Điều N" nằm ở rìa.

### 4.5.3. Lưu trữ cơ sở tri thức

Toàn bộ nút và cạnh của KB (dữ liệu, bản thể, luật) nằm trong một cơ sở dữ liệu Neo4j 5.26. Bản thể, luật và các truy vấn được viết trong 10 tệp `.cypher` và được nạp lại trong một giao dịch mỗi khi ai-service khởi động. KB được xuất thành một tệp Cypher bằng thủ tục `apoc.export.cypher.all`; chạy tệp này trên một Neo4j trống dựng lại được đúng số nút và cạnh của KB gốc. Vector của các đoạn nằm ở Qdrant và ở thuộc tính `Chunk.embedding`, đóng vai trò chỉ mục phụ cho truy xuất. Vị trí vật lý của KB và đoạn mã nối ai-service với Neo4j ở Phụ lục C.1.

## 4.6. Cơ sở tri thức viết bằng Cypher

Tri thức miền, luật và phép suy diễn được viết bằng ngôn ngữ truy vấn Cypher và trở thành nút trong Neo4j; phần Python đọc văn bản (OCR, biểu thức chính quy, chia đoạn) và đo đạc (độ chồng lấp, số tiền). Mã Cypher của KB chia thành mười tệp, từ `00_ontology` (bản thể) tới `09_inference` (suy diễn); nội dung từng tệp ở Bảng C.1 (Phụ lục C.2).

### 4.6.1. Bản thể (TBox)

Mỗi khái niệm là một nút `Concept` nối với lớp thực thể (`INSTANCE_OF`) và với các tên gọi khác (`Alias`) bằng tiếng Việt, viết tắt và tiếng Anh. Ví dụ, khái niệm "Hội đồng Quản trị" có tên viết tắt "HĐQT" và tên tiếng Anh "Board of Directors". Thuộc tính `excluded_after` ghi một hiểu biết về miền: "Cổ phần" trong "Công ty Cổ phần" là loại hình doanh nghiệp, không phải chủ đề cổ phần. Bộ trích xuất dựng biểu thức chính quy từ các nút `Alias` trong Neo4j.

Hình C.4 (Phụ lục C.3) là bản thể của lớp chức danh: tên gọi (`Alias`) trỏ tới khái niệm (`Concept`), khái niệm thuộc lớp `chuc_danh`; thực thể trong tài liệu nối với khái niệm bằng cạnh `REALIZES`.

### 4.6.2. Luật là dữ liệu, suy diễn là truy vấn

Luật được ghi thành nút `Rule`. Năm luật giải quyết mâu thuẫn (Hình 4.8) xếp theo thứ tự ưu tiên; mỗi luật so sánh một thuộc tính của hai khẳng định.

```src
ai-service/app/knowledge_graph/cypher/08_rules.cypher:26-40 | // :name RULES_CONFLICT
```

*Hình 4.8. Năm luật giải quyết mâu thuẫn (08_rules.cypher, dòng 26–40).*

Trong Neo4j Browser, mỗi nút `Rule` hiện loại luật, thứ tự ưu tiên, thuộc tính được so sánh và mô tả (Hình 4.9).

![Các luật suy diễn trong KB](assets/neo4j/neo4j_luat_suy_dien.png)

*Hình 4.9. Các nút luật suy diễn.*

Sáu truy vấn suy diễn (độ tin cậy nguồn, trùng lặp, chuỗi phiên bản, hợp nhất thực thể, mâu thuẫn, chọn luật Agent) đọc các nút luật và ghi kết luận thành thuộc tính hoặc cạnh; cái đọc và cái ghi của từng truy vấn ở Bảng C.3 (Phụ lục C.2). Ngưỡng và thứ tự ưu tiên được đọc từ nút `Rule`, không viết cứng trong truy vấn. Suy diễn chạy lại được và không ghi đè quyết định của người duyệt.

### 4.6.3. Nạp PDF vào KB1, trang web vào KB2 và gộp

PDF và trang web đi qua cùng bộ phân đoạn và trích thực thể, chỉ khác bước lấy văn bản. Độ tin cậy và quyền đọc mặc định của tài liệu lấy từ nút `SourceType` của loại nguồn. KB2 dùng chung thực thể với KB1 ("Cổ phần", "Cổ tức", "Hội đồng Quản trị"); đồ thị của KB2 ở Hình C.5 (Phụ lục C.3).

Khi gộp, mỗi KB nguồn được nối tới KB đích bằng cạnh `MERGED_INTO`, và mọi tài liệu của nguồn được thêm cạnh `HAS_DOCUMENT` tới KB đích. Tài liệu mới nạp vào KB1 hoặc KB2 về sau tự xuất hiện trong KB. Quan hệ giữa các thực thể được biểu diễn bằng hai loại cạnh: `RELATES_TO` nối hai thực thể cùng xuất hiện trong một đoạn, trọng số là số đoạn chung; `REFERENCES` nối đoạn "theo quy định tại Điều N" tới đoạn của Điều N trong cùng văn bản. "Hội đồng Quản trị" là thực thể trung tâm, với 25 láng giềng mạnh nhất trải trên cả KB1 và KB2.

## 4.7. Các vấn đề khi gộp nhiều nguồn và cách giải quyết

| Vấn đề | Ví dụ thật | Cơ chế | Kết quả (28/11) |
| :--- | :--- | :--- | :--- |
| Trùng lặp | "Dieu le cong ty 2021" (PDF) và "Điều lệ công ty - 2021" (tải lên) | Đo độ chồng lấp shingle, quyết định theo hai ngưỡng | 7 bản trùng bị ẩn |
| Nhiều phiên bản | Điều lệ 2021, 2025, 2026 | Khóa chuỗi văn bản và ngày hiệu lực | 2 cạnh `NEW_VERSION_OF` |
| Song ngữ | "Board of Directors", "employees" | Tên tiếng Anh là `Alias` của khái niệm tiếng Việt | Một nút thực thể cho cả hai ngôn ngữ |
| Nhiễu OCR | "cô đông", "ủy quyên" | Sửa dấu theo cụm (mục 5.4.2); tìm toàn văn có gấp dấu; khớp không dấu với độ tin cậy thấp | 3.284 từ được sửa trong 705 đoạn |
| Không chắc chắn | "TGĐ", tiêu đề rút từ mục lục | Độ tin cậy theo phương pháp trích xuất | Mọi cạnh `MENTIONS` có `confidence` |
| Mờ | "Vẫn điều lệ, cổ phần…" và "Vôn điều lệ, cô phân…" | Hàm thuộc và ba luật rõ | 6 cặp `SAME_AS`, 6 cặp chờ duyệt |
| Mâu thuẫn | Vốn điều lệ: 13 giá trị 2012–2026 | Trích dữ kiện và 5 luật ưu tiên | Chọn đúng Điều lệ 2026; không còn dữ kiện chưa phân định |
| Sửa đổi một phần | "Sửa đổi, bổ sung Điều 13.3 và 13.4 Điều lệ như sau" | Đọc chỉ thị theo Điều, khoản; luật AM1, AM2 | 21 phụ lục 2012–2024 đã hợp nhất vào Điều lệ mới, thôi làm căn cứ (04/12) |

*Bảng 4.9. Tám vấn đề tích hợp và cách xử lý.*

Bảy vấn đề được trình bày ở các mục 4.7.1–4.7.7; nhiễu OCR được xử lý ngay ở bước đọc tài liệu nên trình bày ở mục 5.4.2.

### 4.7.1. Trùng lặp tài liệu

Cùng một văn bản vào KB hai lần (qua KB1 và qua tải lên) có mã tài liệu khác nhau. Mỗi tài liệu được biểu diễn bằng tập shingle gồm các dãy 5 từ liên tiếp sau khi bỏ dấu; độ chồng lấp của hai tài liệu $A$, $B$ với tập shingle $S(A)$, $S(B)$ là tỉ lệ shingle của tài liệu ngắn hơn có mặt trong tài liệu kia (Công thức 4.1).

> **Công thức 4.1.** $\text{overlap}(A, B) = \dfrac{|S(A) \cap S(B)|}{\min(|S(A)|, |S(B)|)}$

Hai tài liệu có độ chồng lấp từ 0,95 trở lên được coi là trùng (`DUPLICATE_OF`) và bản thừa bị ẩn khỏi truy xuất; thứ tự giữ lại là bản tải lên, bản hiện hành, nguồn tin cậy hơn, bản dài hơn. Độ chồng lấp từ 0,8 đến dưới 0,95 chỉ được ghi `SIMILAR_TO`; các bản Điều lệ khác năm có độ chồng lấp 0,86–0,89.

### 4.7.2. Nhiều phiên bản

Khóa chuỗi văn bản là tên tài liệu đã bỏ năm và dấu câu ("Dieu le cong ty 2025" → "dieu le cong ty"). Các tài liệu cùng khóa được sắp theo ngày hiệu lực; bản sau nối `NEW_VERSION_OF` tới bản trước, bản trước có `is_current = false`. Hình 4.10 liệt kê các cạnh trùng lặp và phiên bản mà truy vấn suy diễn đã ghi; cột `con_dung` là điều kiện mà truy xuất dùng (hiện hành và không phải bản trùng). Bản Quy trình xử lý vụ việc trong KB1 trùng hoàn toàn bản tải lên (độ chồng lấp 1,0) nên bị ẩn. Điều lệ 2021 có ở cả KB1 lẫn tài liệu tải lên: bản KB1 là bản trùng, bản tải lên đứng đầu chuỗi 2021 → 2025 → 2026, và chỉ bản 2026 còn được dùng. Khi một bản cũ hơn là tài liệu tải lên, các đoạn của nó cũng được đánh dấu `superseded` trong Qdrant để tìm kiếm vector bỏ qua; đồ thị của các cạnh này ở Hình C.6 (Phụ lục C.3). Ngày hiệu lực lấy từ năm trong tên; nếu không có thì lấy ngày muộn nhất trong 5.000 ký tự đầu.

![Cạnh trùng lặp và phiên bản](assets/neo4j/neo4j_trung_lap_phien_ban.png)

*Hình 4.10. Các cạnh trùng lặp và phiên bản giữa các tài liệu (Neo4j Browser, 05/12/2026).*

### 4.7.3. Song ngữ và biến thể tên gọi

Mỗi tên tiếng Anh là một nút `Alias` trỏ về khái niệm tiếng Việt; "Board of Directors" và "Hội đồng Quản trị" dùng chung một nút. Tên gọi được khớp có ranh giới từ; chữ viết tắt, số có số 0 đầu ("Điều 07" → "Điều 7"), ngày ("05/03/2020" → "5/3/2020") và tên luật dài được chuẩn hóa về một dạng.

### 4.7.4. Không chắc chắn: độ tin cậy theo phương pháp trích xuất

| Phương pháp | Ví dụ | Độ tin cậy | Precision đo được |
| :--- | :--- | ---: | ---: |
| Biểu thức chính quy: Điều, ngày, nghị định | "Điều 15", "22/4/2013", "Nghị định 155/2020/NĐ-CP" | 0,95 | 1,000 |
| Tên đầy đủ, danh mục luật | "Hội đồng Quản trị", "Luật Doanh nghiệp" | 0,90 | 1,000 |
| Tên tiếng Anh | "Board of Directors" | 0,85 | 1,000 |
| Tên viết tắt | "HĐQT", "TGĐ" | 0,75 | 1,000 |
| Tên luật ngoài danh mục | "Luật Lao động" | 0,70 | 0,667 (3 mẫu) |
| Khớp không dấu; tiêu đề mục | "Vôn điều lệ"; tiêu đề mục | 0,60 | 1,000; 0,867 |

*Bảng 4.10. Độ tin cậy theo phương pháp trích xuất.*

Độ tin cậy được gán sẵn theo phương pháp; precision ở cột cuối đo trên một mẫu phân tầng gồm 127 lượt nhắc.

Độ chính xác (precision) chung, có trọng số theo số lượt nhắc, là 0,976. Độ tin cậy được dùng khi truy xuất (bỏ các cạnh dưới ngưỡng) và khi chấm dữ kiện; quan hệ đồng xuất hiện có độ tin cậy Jaccard $|C(a) \cap C(b)| / |C(a) \cup C(b)|$, với $C(x)$ là tập đoạn nhắc tới thực thể $x$.

Ba lỗi trong mẫu cho thấy chỗ yếu của trích xuất. Hai lỗi thuộc tiêu đề mục: tiêu đề chung "Nội dung" không mang chủ đề nào, và câu "Nghị quyết này có hiệu lực kể từ ngày ký" bị OCR dính vào Điều 5 nên bị nhận là tiêu đề. Lỗi thứ ba thuộc tên luật ngoài danh mục: "Bộ luật Nhân quyền Quốc tế" bị cắt còn "Bộ luật Nhân quyền". Các phương pháp khớp mẫu cố định (biểu thức chính quy, danh mục, tên gọi khác) không sai lần nào vì chỉ nhận đúng chuỗi đã biết; cái giá là chúng bỏ sót mọi tên không có trong danh mục, và độ phủ (recall) này chưa được đo. Ngưỡng truy xuất 0,7 loại hai phương pháp yếu nhất (khớp không dấu và tiêu đề mục, 0,6) khỏi bước tìm theo thực thể, còn tên luật ngoài danh mục nằm đúng ngưỡng; con số 0,667 của nhóm này chỉ dựa trên 3 mẫu nên chưa đủ để kết luận. Nhãn đúng/sai do nhóm gán với công cụ hỗ trợ, chưa có người gán thứ hai.

### 4.7.5. Mờ: hợp nhất thực thể bằng hàm thuộc

Tiêu đề mục là văn bản tự do nên cùng một khái niệm có nhiều dạng do OCR, cắt dòng hay dấu câu. Độ giống $s$ của hai tên đã bỏ dấu là giá trị lớn hơn giữa trung bình độ giống Dice và Levenshtein và độ giống Jaccard trên tập từ. Mức thuộc vào tập mờ "cùng một thực thể" được tính theo Công thức 4.2.

> **Công thức 4.2.** $\mu(s) = \begin{cases} 0 & \text{nếu }s \le 0{,}76 \\ \dfrac{s - 0{,}76}{0{,}14} & \text{nếu }0{,}76 < s < 0{,}90 \\ 1 & \text{nếu }s \ge 0{,}90 \end{cases}$

Khi $\mu = 1$, hệ thống tạo cạnh `SAME_AS` và hai tên được dùng thay nhau khi truy xuất; khi $0 < \mu < 1$, hệ thống tạo `POSSIBLY_SAME_AS` để người duyệt quyết định. Ba luật rõ đi kèm: khác số thì khác thực thể ("Nghị định 155/2020" khác "156/2020"); thực thể đánh số không được hợp nhất mờ ("Điều 7" và "Điều 17"); hai tên khác nhau ở từ phủ định ("chưa xác định" và "đã xác định") chỉ được đưa vào hàng chờ duyệt.

| Quan hệ | $s$ | $\mu$ | Thực thể A | Thực thể B |
| :--- | ---: | ---: | :--- | :--- |
| `SAME_AS` | 0,954 | 1 | Vẫn điều lệ, cổ phần, các loại chứng khoán khác | Vôn điều lệ, cô phân, các loại chứng khoán khác |
| `SAME_AS` | 0,924 | 1 | Ngưửi nhụ trách quản trị Công ty và Thư ký Công ty | Người phụ trách quản trị Công ty và Thư ký Công ty |
| `POSSIBLY_SAME_AS` | 0,934 | 1 → chờ duyệt | Quy trình xử lý vụ việc chưa xác định người vi phạm | … đã xác định … |
| `POSSIBLY_SAME_AS` | 0,877 | 0,83 | Bộ luật Lao động | Luật Lao Động |
| `POSSIBLY_SAME_AS` | 0,821 | 0,44 | Quyền và nghĩa vụ của HĐQT | Quyền và nghĩa vụ của thành viên HĐQT |

*Bảng 4.11. Ví dụ hợp nhất mờ, đo trước bước sửa dấu.*

Các thực thể đã hợp nhất cùng đoạn và tài liệu nguồn được minh họa ở Hình C.7 (Phụ lục C.3).

### 4.7.6. Mâu thuẫn dữ kiện

Kho có 13 giá trị khác nhau về vốn điều lệ. Bộ trích dữ kiện tìm câu chứa tên thuộc tính, lấy số tiền đứng sau và tạo nút `Claim` nối về đoạn nguồn bằng cạnh `ASSERTS`. Nếu cùng đoạn có số cổ phần và mệnh giá thì kiểm tra vốn bằng số cổ phần nhân mệnh giá; phép kiểm tra này phát hiện một lỗi OCR ở phụ lục lần 5.1. Các khẳng định được xếp theo năm luật R1–R5; lý do loại một giá trị là luật quyết định đầu tiên.

| Ngày hiệu lực | Nguồn | Vốn điều lệ (đồng) | Trạng thái | Luật |
| :--- | :--- | ---: | :--- | :--- |
| (không có) | Trang web "Giới thiệu chung" | 28.500.000.000 | superseded | R2 |
| 12/06/2012 | Phụ lục lần 1.2 | 5.025.000.000.000 | superseded | R2 |
| 27/06/2014 | Phụ lục lần 6 | 5.313.263.220.000 | superseded | R2 |
| 28/08/2019 | Phụ lục lần 8.1 | 7.229.246.040.000 | superseded | R2 |
| 05/09/2024 | Phụ lục lần 5.1 | 7.355.531.790.000 | superseded | R2 (cờ lệch) |
| 2025 | Điều lệ 2025 | 10.623.648.220.000 | superseded | R1 |
| 2026 | Điều lệ 2026 | 13.074.049.490.000 | accepted | |

*Bảng 4.12. Một phần các khẳng định về vốn điều lệ và kết quả.*

Giá trị được chọn kiểm tra chéo được: Điều lệ 2026 (trang 8) ghi 1.307.404.949 cổ phần × 10.000 đồng = 13.074.049.490.000 đồng. Câu "Vốn điều lệ hiện nay là bao nhiêu?" được Agent trả lời từ khẳng định đã chấp nhận, kèm trích dẫn và các giá trị cũ (Chương 5).

Mỗi khẳng định ở Hình 4.11 ghi nguồn, ngày hiệu lực, giá trị, trạng thái, độ tin cậy và luật đã quyết định.

![Mâu thuẫn vốn điều lệ trong Neo4j Browser {h=8.1}](assets/neo4j/neo4j_von_dieu_le.png)

*Hình 4.11. Các khẳng định về vốn điều lệ.*

### 4.7.7. Văn bản sửa đổi một phần

Văn bản sửa đổi không chép lại văn bản gốc mà chỉ liệt kê chỉ thị, ví dụ: "1.2. Sửa đổi, bổ sung Điều 13.3 và 13.4 Điều lệ như sau: “Điều 13. …”". Cơ chế phiên bản ở mục 4.7.2 không xử lý được trường hợp này: bản sửa đổi có tên khác nên không cùng chuỗi với văn bản gốc, Điều đã bị sửa vẫn được coi là hiện hành; còn nếu tải bản sửa đổi lên làm phiên bản mới thì nó thay toàn bộ văn bản gốc và các Điều không được nhắc tới biến mất khỏi câu trả lời.

Python đọc, trên văn bản đã bỏ dấu (nên vẫn khớp chữ bị OCR làm sai như "Sửa đôi, bô sung"), hai số đo: các chỉ thị (hành động sửa đổi, bãi bỏ hoặc bổ sung, số Điều, các khoản), chỉ tính khi theo sau là "như sau" hoặc dấu hai chấm để câu dẫn chiếu "được sửa đổi tại Điều 2 của Luật số …" không bị nhận nhầm; và văn bản gốc, tức tài liệu có khóa chuỗi (mục 4.7.2) xuất hiện trong phần mở đầu, ví dụ "Căn cứ Điều lệ Công ty … ký ngày 01/4/2021". Hai nút `Rule` quyết định phần còn lại:

- AM2 (đã hợp nhất): nếu chuỗi văn bản gốc có bản mới hơn bản sửa đổi, bản mới nối cạnh `CONSOLIDATES` tới bản sửa đổi, và bản sửa đổi thôi hiện hành.
- AM1 (sửa từng Điều): nếu bản sửa đổi mới hơn bản gốc hiện hành, mỗi chỉ thị nối cạnh `AMENDS` tới các đoạn của Điều bị sửa. Sửa hoặc bãi bỏ cả Điều thì đoạn gốc bị thay và không còn được truy xuất; sửa từng khoản thì đoạn gốc được giữ kèm ghi chú "Điều 13 (khoản 3, 4) đã được sửa đổi bởi … hiệu lực …", hiện trong trích dẫn và cuối câu trả lời.

Hai luật chạy lại sau mỗi lần nạp hoặc xóa tài liệu tải lên, và quyết định trên đoạn tải lên được chép sang Qdrant để truy xuất vector cũng bỏ qua đoạn đã bị thay. Trên KB thật (04/12/2026), bộ đọc nhận 21 phụ lục sửa đổi Điều lệ (2012–2024, 39 chỉ thị); phụ lục thứ 22 thực chất là toàn văn Điều lệ 2021 nên không bị coi là bản sửa đổi. Luật AM2 xác định cả 21 đã hợp nhất vào Điều lệ mới hơn, và 97 đoạn của chúng thôi làm căn cứ. Trước đó hai câu trong bộ 100 câu từng trích chúng làm nguồn phụ, nhưng không câu nào sai vì vậy, nên tỷ lệ đạt không đổi (Agent 93/100). AM1 chưa có trường hợp thật vì chưa có văn bản nào sửa Điều lệ 2026; luật này được kiểm chứng bằng các ca kiểm thử trên Neo4j.

## 4.8. Luồng RAG kết nối KB

Khi nhận câu hỏi, RAG gọi song song Qdrant và đồ thị, trộn hai danh sách bằng RRF [@rrf] rồi chấm lại. Phía đồ thị gom tên thực thể từ bản thể, từ các thực thể có trong KB, từ thực thể gần nghĩa theo vector và từ tên đồng nghĩa `SAME_AS`, rồi gọi truy vấn `GRAPH_CANDIDATES`. Truy vấn này áp dụng các kết quả xử lý tích hợp ngay trong điều kiện lọc: độ tin cậy, bản hiện hành, bản trùng, quyền đọc và mức ràng buộc (mã ở Phụ lục C.4).

![RAG kết nối KB: IN và OUT](assets/vp/H4_7_rag_noi_kb.png)

*Hình 4.12. Biểu đồ tuần tự RAG nối KB.*

Phía Python, luồng này (Hình 4.12) nằm trong hai hàm `RAGService.retrieve_hits` và `graph_search`; mã rút gọn của chúng ở Phụ lục C.4.

Phía Cypher, bước mở rộng theo dẫn chiếu là truy vấn `EXPAND_REFERENCES` (Hình 4.13). Từ các đoạn mà tìm kiếm vector vừa trả về (`$seed_ids`), truy vấn đi theo cạnh `REFERENCES` một hoặc hai bước, theo cả hai chiều, để lấy các Điều được dẫn chiếu hoặc dẫn chiếu tới các đoạn đó. Điều kiện `WHERE` loại tài liệu hết hiệu lực, bản trùng, đoạn đã bị văn bản sửa đổi thay thế và tài liệu mà vai trò người hỏi không được đọc; đoạn được nhiều đoạn hạt giống cùng dẫn tới (`matched`) đứng trước.

```src
ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:48-58 | // :name EXPAND_REFERENCES
```

*Hình 4.13. Truy vấn mở rộng theo cạnh dẫn chiếu (05_retrieval.cypher, EXPAND_REFERENCES, dòng 48–58).*

Mỗi trích dẫn mang loại nguồn và địa chỉ nguồn (PDF có tô sáng hoặc liên kết trang web gốc). Khi Neo4j không chạy hoặc câu hỏi không có thực thể, RAG chạy bằng vector; đoạn từ đồ thị qua cùng cổng bằng chứng như đoạn từ vector.

Ví dụ, đáp án của câu "Ngày 10/6/2015 công ty đổi tên thành gì?" chỉ có trên một trang của KB2. Lần truy xuất vector đầu không có đoạn qua cổng; lần thử lại bằng truy xuất lai tìm được trang "Giới thiệu chung" qua thực thể ngày 10/6/2015, và câu trả lời "công ty đổi tên thành 'Công ty Cổ phần Hàng tiêu dùng Masan'" kèm trích dẫn tới trang đó.

## 4.9. Cập nhật KB

| Tình huống | Phát hiện | Hành động |
| :--- | :--- | :--- |
| Nguồn mới | Không có tài liệu hiện hành cùng địa chỉ nguồn | Ghi mới |
| Không đổi | Cùng địa chỉ nguồn, cùng hash nội dung | Bỏ qua |
| Bị sửa | Cùng địa chỉ nguồn, khác hash | Bản cũ thôi hiện hành; bản mới tăng số phiên bản, nối `NEW_VERSION_OF` |
| Bị xóa | Có trong KB, không còn trong nguồn | Thôi hiện hành, giữ lịch sử |
| Bộ trích xuất đổi | Người vận hành chạy lại | Dựng lại thực thể và cạnh từ đoạn đã lưu, không OCR lại |
| Bản thể hoặc luật đổi | Sửa tệp Cypher | Nạp lại khi khởi động; chạy lại suy diễn |
| Văn bản đã lưu cần sửa | Ví dụ sửa dấu sau OCR | Sửa tại chỗ, giữ `chunk_id`, lưu bản gốc, nhúng lại đoạn đổi |

*Bảng 4.13. Cơ chế cập nhật KB.*

Hash được tính trên văn bản đã trích; mỗi lần nạp ghi một nút IngestRun với số tài liệu thêm, bỏ qua, phiên bản mới, bị loại và lỗi. Bốn tình huống đầu đã chạy trên một KB thử (nạp mới, nạp lại, thay phụ lục lần 5.1 tạo phiên bản 2, xóa tệp) và cho đúng kết quả ở bảng, lịch sử phiên bản vẫn còn.

## 4.10. Đánh giá cơ sở tri thức

| Nhóm | Chỉ số | Kết quả |
| :--- | :--- | :--- |
| Quy mô | Số nút, cạnh theo nhãn | 2.723 nút, 10.188 cạnh (Bảng 4.7) |
| Độ phủ | Tỷ lệ đoạn có ít nhất một thực thể | KB1 81,7%, tài liệu tải lên 84,4%, web 54,8% |
| Toàn vẹn | Đoạn mồ côi, tài liệu rỗng, dẫn chiếu chéo tài liệu, bản cũ vẫn hiện hành | Đều bằng 0 |
| Nhất quán | Bản trùng; cặp hợp nhất / chờ duyệt; dữ kiện chấp nhận / thay thế / chưa phân định | 7; 6 / 6; 18 / 12 / 0 |
| Độ chính xác | Precision trích xuất | 0,976 (Bảng 4.10) |
| Hữu ích | Tỷ lệ trả lời đúng có và không có KB | Bảng 4.15 |

*Bảng 4.14. Khung và kết quả đánh giá KB (28/11/2026).*

Để đo tác dụng của KB, thí nghiệm loại bỏ (ablation) được chạy trên bộ 100 câu của Bảng 5.13: 26 câu gốc gán nhãn thủ công (18 câu có đáp án, 8 câu ngoài phạm vi) và 74 câu sinh từ cấu trúc KB (30 câu về điều khoản của tài liệu tải lên, 20 câu về điều khoản của PDF trong KB1, 15 câu về mốc thời gian trên web KB2, 2 câu về thuộc tính một giá trị, 7 câu ngoài phạm vi). Các lần chạy không dùng LLM. Bốn cấu hình chỉ khác nhau ở nguồn ứng viên: Không KB (`flat_rag`) chỉ tìm vector trong Qdrant, nơi chỉ có đoạn của tài liệu tải lên, nên không thấy 35 PDF của KB1 và 10 trang web của KB2; Chỉ KB (`graph_rag`) chỉ truy xuất qua đồ thị Neo4j (mục 4.4, bước 2); Lai (`hybrid_rag`) trộn hai nguồn bằng RRF; Agent chọn một trong ba chiến lược cho từng câu hỏi bằng luật (Chương 5).

| Nhóm câu hỏi | Số câu | Không KB | Chỉ KB | Lai | Agent |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Câu gốc (có đáp án) | 18 | 0,78 / 72% | 0,67 / 39% | 0,89 / 39% | 0,83 / 78% |
| Điều khoản, tài liệu tải lên | 30 | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% |
| Điều khoản, PDF của KB1 | 20 | 0,00 / 0% | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% |
| Mốc thời gian, web KB2 | 15 | 0,00 / 0% | 0,93 / 100% | 0,93 / 100% | 0,93 / 100% |
| Thuộc tính một giá trị | 2 | 0,50 / 50% | 1,00 / 50% | 0,50 / 50% | 0,00 / 100% |
| Ngoài phạm vi (phải từ chối) | 15 | – / 87% | – / 87% | – / 87% | – / 80% |
| Toàn bộ | 100 | 0,53 / 57% | 0,92 / 86% | 0,95 / 86% | 0,93 / 93% |

*Bảng 4.15. So sánh có và không có KB: Recall@5 / tỷ lệ đạt (28/11/2026).*

Một câu đạt khi trích dẫn đúng đoạn và đủ dữ kiện, hoặc từ chối đúng câu ngoài phạm vi. Ở nhóm thuộc tính một giá trị, Agent có Recall@5 = 0 nhưng đạt 100% vì nó trả lời từ dữ kiện đã phân định (nút `Claim`, luật R3 → R4) mà không truy xuất đoạn văn nào. Ở hai nhóm KB1 và KB2 (35 câu), cấu hình Không KB đạt 0% vì đáp án nằm trong tài liệu mà Qdrant không chứa. Con số này đo việc KB đưa thêm nguồn tri thức, chưa đo giá trị của cấu trúc đồ thị (phép đo công bằng ở cuối mục).

Trên 18 câu gốc (câu hỏi tự nhiên), Lai và Chỉ KB chỉ đạt 39% so với 72% của Không KB, dù Recall@5 của Lai cao hơn. Sáu câu chênh lệch trượt vì trích một đoạn cùng nội dung trong KB (như Quy chế quản trị của KB1) thay cho đoạn vàng của tài liệu tải lên (Điều lệ). Agent chọn chiến lược theo từng câu hỏi nên đạt 78% (14/18), hơn Không KB một câu; 3/15 câu ngoài phạm vi vẫn được nó trả lời từ đoạn gần chủ đề (mục 5.8.4).

Phép đo công bằng nhúng cả 45 nguồn của KB1 và KB2 cùng tài liệu tải lên vào một collection Qdrant riêng rồi chạy lại bộ 100 câu, để mọi cấu hình thấy cùng dữ liệu (Bảng 4.16).

| Chỉ số | Vector (cả 45 nguồn) | Chỉ KB | Lai | Agent |
| :--- | ---: | ---: | ---: | ---: |
| Tỷ lệ đạt, 100 câu | 85% | 85% | 84% | 88% |
| Tỷ lệ đạt, 18 câu gốc | 39% | 33% | 33% | 50% |
| Recall@5 / MRR | 0,87 / 0,80 | 0,95 / 0,87 | 0,92 / 0,82 | 0,87 / 0,80 |
| Độ trễ trung bình (ms) | 1.791 | 821 | 979 | 1.172 |

*Bảng 4.16. Phép đo công bằng: mọi nguồn cùng có trong Qdrant (04/12/2026).*

Khi có cùng dữ liệu, cấu trúc đồ thị không làm tăng tỷ lệ đạt (85%, ngang Chỉ KB) nhưng xếp hạng tốt hơn (Recall@5 0,95 so với 0,87; MRR 0,87 so với 0,80) với độ trễ khoảng một nửa. Có bản sao KB1 trong Qdrant thì nhánh vector trích bản sao thay cho tài liệu tải lên (18 câu gốc giảm từ 72% xuống 39%, Agent còn 88%), nên Qdrant chỉ chứa tài liệu tải lên, KB1 và KB2 chỉ nằm trong Neo4j.

## 4.11. KẾT LUẬN

Pipeline sáu tầng tạo đoạn có đường dẫn mục và số trang (T1). KB Neo4j ba tầng viết bằng Cypher (T2), khai thác từ 35 PDF, 10 trang web và tài liệu tải lên, xử lý tám vấn đề tích hợp bằng luật (T3, T4). KB đưa KB1, KB2 vào câu trả lời, xếp hạng tốt hơn vector (T5), cập nhật theo hash (T6) và đạt các chỉ số ở Bảng 4.14 (T7).

<!-- PAGEBREAK -->
