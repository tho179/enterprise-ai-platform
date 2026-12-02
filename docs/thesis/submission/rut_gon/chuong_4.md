# CHƯƠNG 4. CƠ SỞ TRI THỨC ĐỒ THỊ VÀ GRAPHRAG CỦA EAKWP

## 4.1. Vấn đề đặt ra và phạm vi giải quyết

Để hỏi đáp có căn cứ, tri thức trong 35 tệp PDF nội bộ, 10 trang web công khai và các tài liệu người dùng tải lên phải được tổ chức thành một cơ sở tri thức (knowledge base, KB) có cấu trúc, truy vết được nguồn, cập nhật được và nối được vào luồng sinh câu trả lời có tăng cường truy xuất (RAG) [@rag]. Chương trả lời bảy câu hỏi ở Bảng 4.1.

| Mã | Câu hỏi | Mục |
| :--- | :--- | :--- |
| T1 | Biến PDF quét, văn bản pháp quy Chương/Điều/Khoản thành đoạn có ngữ cảnh và trích dẫn được thế nào? | 4.3 |
| T2 | KB biểu diễn dưới dạng nào, tri thức miền và luật viết ở đâu, KB lưu ở đâu? | 4.5, 4.6 |
| T3 | KB khai thác từ đâu, gộp nhiều nguồn gặp vấn đề gì: trùng lặp, phiên bản, song ngữ, nhiễu OCR, tên gọi khác nhau, mâu thuẫn? | 4.5, 4.7 |
| T4 | Phép trích xuất nào đáng tin hơn; hai tên gần giống có phải một thực thể? | 4.7 |
| T5 | KB nối với RAG thế nào? | 4.4, 4.8 |
| T6 | Tài liệu thêm, sửa, xóa thì KB cập nhật ra sao? | 4.9 |
| T7 | Đánh giá KB bằng chỉ số gì? | 4.10 |

*Bảng 4.1. Bảy câu hỏi của chương.*

Thực thể và quan hệ được trích xuất theo luật với độ tin cậy đo được; suy diễn là các truy vấn Cypher đọc luật được lưu trong KB.

## 4.2. Đồ thị tri thức và GraphRAG

### 4.2.1. Từ dữ liệu đến tri thức

Một tệp PDF là dữ liệu; chuỗi ký tự, số trang và tọa độ dòng bóc tách từ tệp là thông tin; thông tin thành tri thức khi được tổ chức theo cấu trúc (Chương, Điều, trang), gắn ngữ nghĩa (đây là quyền hạn của ai) và truy vết được (nguồn nào, phiên bản nào) [@aima]. Ví dụ: "Chủ tịch HĐQT có quyền triệu tập họp HĐQT — Điều 39, Chương VII, trang 12, Điều lệ 2026, đang hiệu lực".

![Các lớp biểu diễn tri thức của EAKWP](assets/vp/H4_1_nam_lop_tri_thuc.png)

*Hình 4.1. Năm lớp biểu diễn tri thức, từ bản gốc đến tri thức thủ tục.*

| Lớp | Nội dung | Kho lưu |
| :--- | :--- | :--- |
| L0 Bản gốc | Tệp, hash, phiên bản | Kho tệp, PostgreSQL |
| L1 Cấu trúc | Chương, Điều, Khoản, trang | `section_path`, `page_start`, `page_end` |
| L2 Ngữ nghĩa | Đoạn và vector 384 chiều | Qdrant, `Chunk.embedding` trong Neo4j |
| L3 Quan hệ | Thực thể, quan hệ, dữ kiện, bản thể, luật | Neo4j (KB1, KB2, KB) |
| L4 Thủ tục | Chọn bằng chứng, trích dẫn, từ chối | Chính sách trả lời và tác tử (Chương 5) |

*Bảng 4.2. Năm lớp tri thức và nơi lưu.*

### 4.2.2. RAG và đồ thị tri thức

RAG bổ sung cho LLM các đoạn văn bản truy xuất được, để câu trả lời dựa trên tài liệu thay vì trí nhớ của mô hình [@rag]. Kho vector trả lời tốt câu hỏi "đoạn nào nói về X", nhưng yếu ở bốn loại yêu cầu của văn bản quản trị: quan hệ giữa điều khoản ("Điều 27 dẫn chiếu điều nào"), thực thể xuyên tài liệu ("tài liệu nào quy định về Ủy ban Kiểm toán"), phiên bản ("vốn điều lệ hiện hành là bao nhiêu") và nguồn gốc ("thông tin từ văn bản chính thức hay trang web"). Đồ thị tri thức biểu diễn thực thể và quan hệ một cách tường minh [@kgsurvey], nên GraphRAG kết hợp hai đường: vector tìm đoạn giống câu hỏi, đồ thị tìm đoạn có cùng thực thể, cùng quan hệ và biết đoạn nào còn hiệu lực. Trong EAKWP, cả hai đường đổ vào cùng một cổng bằng chứng trước khi gọi LLM.

## 4.3. Pipeline từ tài liệu đến đoạn trích dẫn được

![Pipeline xây dựng cơ sở tri thức](assets/vp/H4_2_pipeline_xay_kb.png)

*Hình 4.2. Pipeline sáu tầng: thu nhận, phân tích cấu trúc, phân đoạn, làm giàu metadata, nhúng vector, lập chỉ mục.*

| Tầng | Cơ chế chính |
| :--- | :--- |
| Thu nhận | PDF có lớp chữ được đọc bằng PyMuPDF; trang quét được render 300 DPI rồi nhận dạng bằng Tesseract với dữ liệu tiếng Việt, lấy cả tọa độ từ để tô sáng; font TCVN3/VNI được chuyển sang Unicode; lỗi dấu sau OCR được sửa theo cụm. DOCX, XLSX, Markdown, HTML, TXT được đọc theo cấu trúc có sẵn |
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

## 4.4. Truy xuất lai và chọn bằng chứng

![Pipeline truy xuất lai nhiều tầng](assets/vp/H4_4_truy_xuat_lai.png)

*Hình 4.3. Truy xuất lai: ứng viên từ Qdrant và Neo4j, trộn RRF, chấm lại, chọn bằng chứng và sinh câu trả lời.*

Luồng truy xuất gồm năm bước.

1. Lấy ứng viên vector từ Qdrant, lọc quyền, nhãn và tab ngay trong truy vấn; chỉ dùng đoạn của tài liệu đã được duyệt.
2. Lấy ứng viên đồ thị: từ thực thể trong câu hỏi, tìm toàn văn có gấp dấu, tìm vector trên các nút `Chunk`, và mở rộng từ các đoạn vector tốt nhất theo cạnh dẫn chiếu và thực thể chung. PDF của KB1 và trang web của KB2 chỉ có trong Neo4j.
3. Trộn hai danh sách bằng Reciprocal Rank Fusion (RRF); sau đó chấm lại 10 ứng viên đầu bằng cross-encoder.
4. Chọn bằng chứng: mỗi đoạn được cắt thành các cửa sổ 1–4 câu; mỗi cửa sổ phải đúng dạng thông tin câu hỏi cần (Bảng 4.5) và qua cổng điểm (Bảng 4.6).
5. Sinh và kiểm định: tối đa 5 đoạn được rào trong thẻ `<tai_lieu>` gửi cho LLM; một lời gọi thứ hai kiểm định câu trả lời với đoạn trích. Không có LLM thì hệ thống trả trích đoạn nguyên văn; không có bằng chứng thì từ chối.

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

*Hình 4.4. Hai đường nạp PDF và trang web vào KB1, KB2; tài liệu tải lên đồng bộ vào KB; KB1, KB2 gộp thành KB và nối vào RAG.*

KB1 gồm 35 PDF nghiệp vụ (3 bản Điều lệ, 22 phụ lục sửa đổi 2012–2024, 3 tài liệu nhân sự, 7 quy chế và quy trình; 395 trang). KB2 gồm 10 trang web chính thức của doanh nghiệp (giới thiệu, quan hệ cổ đông, công bố thông tin, báo cáo thường niên, tài chính, phát triển bền vững). Tài liệu người dùng tải lên và đã được duyệt được đồng bộ vào KB khi nạp. KB hợp nhất gom tất cả dưới một nút `KnowledgeBase` bằng các cạnh `HAS_DOCUMENT`, không sao chép dữ liệu.

![Toàn cảnh KB1, KB2 và KB hợp nhất](assets/neo4j/neo4j_g1_kb_toan_canh.png)

*Hình 4.5. Toàn cảnh KB1, KB2 và KB hợp nhất trong Neo4j Browser: 3 nút KnowledgeBase, 52 nút Document, 99 cạnh.*

| Thành phần | Tài liệu | Đoạn | Ghi chú |
| :--- | ---: | ---: | :--- |
| KB1 (PDF nội bộ) | 35 | 1.313 | 28 bản đang dùng sau khi ẩn bản trùng và phiên bản cũ |
| KB2 (web) | 10 | 31 | |
| Tài liệu tải lên | 15 | 651 | Quy chế, chính sách, hướng dẫn IT, tài liệu tham khảo marketing |
| KB hợp nhất | 60 | 1.995 | 52 tài liệu đang dùng; 396 thực thể; 2.723 nút, 10.188 cạnh |

*Bảng 4.7. Quy mô KB trong Neo4j, đo ngày 28/11/2026.*

Mã của các nút Document, Chunk và Entity được băm từ nội dung; một tài liệu thuộc cả KB1 lẫn KB chỉ có một nút.

### 4.5.2. Mô hình đồ thị ba tầng

KB dùng mô hình đồ thị thuộc tính có nhãn (labeled property graph) [@kgsurvey]; cạnh cũng mang thuộc tính, ví dụ độ tin cậy của phép trích xuất hay luật đã giải quyết mâu thuẫn. Theo cách chia của logic mô tả, KB có tầng dữ liệu (ABox), tầng bản thể (TBox) và thêm tầng luật, cả ba trong cùng một cơ sở dữ liệu (Bảng 4.8).

| Tầng | Nhãn nút | Ý nghĩa |
| :--- | :--- | :--- |
| Dữ liệu (ABox) | `KnowledgeBase`, `Document`, `Chunk`, `Entity`, `Claim`, `IngestRun` | Kho, tài liệu (nguồn, hash, phiên bản, `is_current`, độ tin cậy, quyền, nhãn, ngày hiệu lực), đoạn, thực thể, dữ kiện số, nhật ký cập nhật |
| Bản thể (TBox) | `EntityType`, `Concept`, `Alias`, `Attribute`, `SourceType`, `ExtractionMethod`, `Lexicon` | Lớp thực thể, khái niệm chuẩn (50), tên gọi khác (144), thuộc tính đơn trị, loại nguồn, độ tin cậy phương pháp, danh sách từ |
| Luật | `Rule`, `AgentRule` | 9 luật suy diễn, 9 luật tác tử |

*Bảng 4.8. Ba tầng của KB.*

| Cạnh | Ý nghĩa |
| :--- | :--- |
| `HAS_DOCUMENT`, `HAS_CHUNK`, `MERGED_INTO` | Cấu trúc chứa; nguồn gốc của kho hợp nhất |
| `MENTIONS {confidence, method}`, `APPLIES_TO` | Đoạn nhắc thực thể kèm độ tin cậy; thực thể là chủ đề của mục |
| `REFERENCES`, `RELATES_TO {weight, confidence}` | Điều khoản dẫn chiếu điều khoản; hai thực thể cùng xuất hiện |
| `SAME_AS`, `POSSIBLY_SAME_AS {score, membership}` | Hợp nhất thực thể mờ |
| `NEW_VERSION_OF`, `DUPLICATE_OF`, `SIMILAR_TO {overlap}` | Phiên bản, trùng lặp, gần trùng |
| `ASSERTS`, `CONFLICTS_WITH {reason}` | Dữ kiện và mâu thuẫn; `reason` là mã của luật đã quyết định |
| `ALIAS_OF`, `INSTANCE_OF`, `REALIZES`, `DESCRIBES`, `OF_ATTRIBUTE`, `FROM_SOURCE`, `UPDATED` | Nối dữ liệu với bản thể và nhật ký |

*Bảng 4.9. Các kiểu cạnh chính.*

![Lược đồ đồ thị trong Neo4j Browser](assets/neo4j/neo4j_schema_v3.png)

*Hình 4.6. Lược đồ cơ sở tri thức trong Neo4j Browser: 15 nhãn nút, 20 kiểu quan hệ.*

Hình 4.7 minh họa mô hình này trên Quy chế hoạt động HĐQT: các thực thể được nhiều đoạn cùng nhắc như "Hội đồng Quản trị", "Đại hội đồng cổ đông", "Luật Doanh nghiệp" nằm ở giữa đồ thị, còn các nút "Điều N" nằm ở rìa.

![Đồ thị tài liệu Quy chế HĐQT](assets/neo4j/neo4j_g9_tai_lieu_hdqt.png)

*Hình 4.7. Document → Chunk → Entity của Quy chế hoạt động HĐQT: 54 nút, 122 cạnh.*

### 4.5.3. Lưu trữ cơ sở tri thức

Toàn bộ nút và cạnh của KB (dữ liệu, bản thể, luật) nằm trong một cơ sở dữ liệu Neo4j 5.26; KB1, KB2 và KB là ba nút `KnowledgeBase` trong cùng cơ sở dữ liệu. Bản thể, luật và các truy vấn được viết trong 10 tệp `.cypher` và được nạp lại trong một giao dịch mỗi khi ai-service khởi động. KB được xuất thành một tệp Cypher bằng thủ tục `apoc.export.cypher.all`; chạy tệp này trên một Neo4j trống dựng lại được đúng số nút và cạnh của KB gốc. Vector của các đoạn nằm ở Qdrant và ở thuộc tính `Chunk.embedding`, đóng vai trò chỉ mục phụ cho truy xuất.

## 4.6. Cơ sở tri thức viết bằng Cypher

Tri thức miền, luật và phép suy diễn được viết bằng ngôn ngữ truy vấn Cypher [@cypher] và trở thành nút trong Neo4j; phần Python đọc văn bản (OCR, biểu thức chính quy, chia đoạn) và đo đạc (độ chồng lấp, số tiền).

### 4.6.1. Tổ chức tệp Cypher

| Tệp | Nội dung |
| :--- | :--- |
| `00_ontology` | Bản thể: 6 lớp thực thể, 50 khái niệm, 144 tên gọi khác, 2 thuộc tính đơn trị, 4 loại nguồn, 12 phương pháp trích xuất |
| `01_schema` | Ràng buộc duy nhất; chỉ mục toàn văn có gấp dấu; chỉ mục vector 384 chiều |
| `02_ingest` | Ghi Document, Chunk, Entity và các cạnh; lan truyền sang KB đã gộp |
| `03_merge_and_resolve`, `04_update` | Gộp KB, tên đồng nghĩa; bản hiện hành, thay thế, nối phiên bản, xóa |
| `05_retrieval` | Truy xuất cho RAG, tra dữ kiện, đếm tài liệu theo tab |
| `06_quality`, `07_explore` | Chỉ số đánh giá KB; truy vấn minh họa |
| `08_rules` | 5 luật mâu thuẫn, luật hợp nhất mờ, trùng lặp, chuỗi phiên bản; 9 luật tác tử |
| `09_inference` | Suy diễn: độ tin cậy nguồn, trùng lặp, phiên bản, hợp nhất thực thể, mâu thuẫn, chọn luật tác tử |

*Bảng 4.10. Các tệp Cypher của KB.*

### 4.6.2. Bản thể (TBox)

Mỗi khái niệm là một nút `Concept` nối với lớp thực thể (`INSTANCE_OF`) và với các tên gọi khác (`Alias`) bằng tiếng Việt, viết tắt và tiếng Anh. Ví dụ, khái niệm "Hội đồng Quản trị" có tên viết tắt "HĐQT" và tên tiếng Anh "Board of Directors". Thuộc tính `excluded_after` ghi một hiểu biết về miền: "Cổ phần" trong "Công ty Cổ phần" là loại hình doanh nghiệp, không phải chủ đề cổ phần. Bộ trích xuất dựng biểu thức chính quy từ các nút `Alias` trong Neo4j.

![Bản thể lớp chức danh](assets/neo4j/neo4j_g10_ban_the.png)

*Hình 4.8. Bản thể lớp chức danh trong Neo4j Browser: tên gọi (Alias) → khái niệm (Concept) → lớp `chuc_danh`; thực thể trong tài liệu nối với khái niệm bằng REALIZES.*

### 4.6.3. Luật là dữ liệu, suy diễn là truy vấn

Luật được ghi thành nút `Rule`. Năm luật giải quyết mâu thuẫn dưới đây xếp theo thứ tự ưu tiên; mỗi luật so sánh một thuộc tính của hai khẳng định.

```cypher
// Năm luật giải quyết mâu thuẫn
UNWIND [
  {id: 'R1_ban_hien_hanh',        priority: 1, property: 'is_current',     decisive: true},
  {id: 'R2_hieu_luc_moi_hon',     priority: 2, property: 'effective_date', decisive: true},
  {id: 'R3_nguon_tin_cay_hon',    priority: 3, property: 'source_trust',   decisive: true},
  {id: 'R4_gia_tri_hop_ly_hon',   priority: 4, property: 'plausible',      decisive: true},
  {id: 'R5_do_tin_cay_trich_xuat', priority: 5, property: 'confidence',    decisive: false}
] AS row
MERGE (r:Rule {id: row.id})
SET r += row, r.kind = 'conflict';
```

![Các luật suy diễn trong KB](assets/neo4j/neo4j_luat_suy_dien.png)

*Hình 4.9. Chín nút `Rule` trong Neo4j Browser: loại luật, thứ tự ưu tiên, thuộc tính được so sánh và mô tả.*

| Truy vấn suy diễn | Đọc | Ghi |
| :--- | :--- | :--- |
| `INFER_SOURCE_TRUST` | `SourceType.trust`, `default_roles` | `Document.source_trust`, `allowed_roles` |
| `INFER_DUPLICATES` | Độ chồng lấp; luật `DUP_trung_lap` | `DUPLICATE_OF`, `SIMILAR_TO` |
| `INFER_SERIES` | Tiêu đề, ngày hiệu lực; luật `VS_chuoi_phien_ban` | `NEW_VERSION_OF`, `is_current` |
| `INFER_ENTITY_RESOLUTION` | Tên thực thể; luật `ER_hop_nhat_mo` | `SAME_AS`, `POSSIBLY_SAME_AS` |
| `INFER_CLAIM_FEATURES`, `INFER_CONFLICTS` | `ExtractionMethod`, các luật mâu thuẫn theo ưu tiên | `Claim.confidence`, `status`, `CONFLICTS_WITH {reason}` |
| `SELECT_AGENT_RULE` | `AgentRule`, quan sát của tác tử | Luật được kích hoạt |

*Bảng 4.11. Các truy vấn suy diễn.*

Ngưỡng và thứ tự ưu tiên được đọc từ nút `Rule`, không viết cứng trong truy vấn. Suy diễn chạy lại được và không ghi đè quyết định của người duyệt.

### 4.6.4. Nạp PDF vào KB1, trang web vào KB2 và gộp

PDF và trang web đi qua cùng bộ phân đoạn và trích thực thể, chỉ khác bước lấy văn bản. Độ tin cậy và quyền đọc mặc định của tài liệu lấy từ nút `SourceType` của loại nguồn. KB2 dùng chung thực thể với KB1 ("Cổ phần", "Cổ tức", "Hội đồng Quản trị").

![KB2 từ trang web công khai](assets/neo4j/neo4j_g8_kb2_web.png)

*Hình 4.10. KB2 trong Neo4j Browser: trang web → đoạn → thực thể dùng chung với KB1.*

Khi gộp, mỗi KB nguồn được nối tới KB đích bằng cạnh `MERGED_INTO`, và mọi tài liệu của nguồn được thêm cạnh `HAS_DOCUMENT` tới KB đích. Tài liệu mới nạp vào KB1 hoặc KB2 về sau tự xuất hiện trong KB. Quan hệ giữa các thực thể được biểu diễn bằng hai loại cạnh: `RELATES_TO` nối hai thực thể cùng xuất hiện trong một đoạn, trọng số là số đoạn chung; `REFERENCES` nối đoạn "theo quy định tại Điều N" tới đoạn của Điều N trong cùng văn bản. "Hội đồng Quản trị" là thực thể trung tâm (Hình 4.11).

![Thực thể trung tâm Hội đồng Quản trị](assets/neo4j/neo4j_g3_hub_hdqt.png)

*Hình 4.11. Thực thể "Hội đồng Quản trị", 25 láng giềng mạnh nhất cùng đoạn và tài liệu nguồn: 86 nút, 122 cạnh.*

## 4.7. Các vấn đề khi gộp nhiều nguồn và cách giải quyết

| Vấn đề | Ví dụ thật | Cơ chế | Kết quả (28/11) |
| :--- | :--- | :--- | :--- |
| Trùng lặp | "Dieu le cong ty 2021" (PDF) và "Điều lệ công ty - 2021" (tải lên) | Đo độ chồng lấp shingle, quyết định theo hai ngưỡng | 7 bản trùng bị ẩn |
| Nhiều phiên bản | Điều lệ 2021, 2025, 2026 | Khóa chuỗi văn bản và ngày hiệu lực | 2 cạnh `NEW_VERSION_OF` |
| Song ngữ | "Board of Directors", "employees" | Tên tiếng Anh là `Alias` của khái niệm tiếng Việt | Một nút thực thể cho cả hai ngôn ngữ |
| Nhiễu OCR | "cô đông", "ủy quyên" | Sửa dấu theo cụm; tìm toàn văn có gấp dấu; khớp không dấu với độ tin cậy thấp | 3.284 từ được sửa trong 705 đoạn |
| Không chắc chắn | "TGĐ", tiêu đề rút từ mục lục | Độ tin cậy theo phương pháp trích xuất | Mọi cạnh `MENTIONS` có `confidence` |
| Mờ | "Vẫn điều lệ, cổ phần…" và "Vôn điều lệ, cô phân…" | Hàm thuộc và ba luật rõ | 6 cặp `SAME_AS`, 6 cặp chờ duyệt |
| Mâu thuẫn | Vốn điều lệ: 13 giá trị 2012–2026 | Trích dữ kiện và 5 luật ưu tiên | Chọn đúng Điều lệ 2026; không còn dữ kiện chưa phân định |

*Bảng 4.12. Bảy vấn đề tích hợp và cách xử lý.*

### 4.7.1. Trùng lặp tài liệu

Cùng một văn bản vào KB hai lần (qua KB1 và qua tải lên) có mã tài liệu khác nhau. Mỗi tài liệu được biểu diễn bằng tập shingle gồm các dãy 5 từ liên tiếp sau khi bỏ dấu; độ chồng lấp của hai tài liệu $A$, $B$ với tập shingle $S(A)$, $S(B)$ là tỉ lệ shingle của tài liệu ngắn hơn có mặt trong tài liệu kia (Công thức 4.1).

> **Công thức 4.1.** $\text{overlap}(A, B) = \dfrac{|S(A) \cap S(B)|}{\min(|S(A)|, |S(B)|)}$

Hai tài liệu có độ chồng lấp từ 0,95 trở lên được coi là trùng (`DUPLICATE_OF`) và bản thừa bị ẩn khỏi truy xuất; thứ tự giữ lại là bản tải lên, bản hiện hành, nguồn tin cậy hơn, bản dài hơn. Độ chồng lấp từ 0,8 đến dưới 0,95 chỉ được ghi `SIMILAR_TO`; các bản Điều lệ khác năm có độ chồng lấp 0,86–0,88.

### 4.7.2. Nhiều phiên bản

Khóa chuỗi văn bản là tên tài liệu đã bỏ năm và dấu câu ("Dieu le cong ty 2025" → "dieu le cong ty"). Các tài liệu cùng khóa được sắp theo ngày hiệu lực; bản sau nối `NEW_VERSION_OF` tới bản trước, bản trước có `is_current = false`. Ngày hiệu lực lấy từ năm trong tên; nếu không có thì lấy ngày muộn nhất trong 5.000 ký tự đầu.

![Trùng lặp và phiên bản trên toàn KB](assets/neo4j/neo4j_g5_phien_ban.png)

*Hình 4.12. KB hợp nhất với các cạnh DUPLICATE_OF, SIMILAR_TO, NEW_VERSION_OF: 53 nút, 71 cạnh.*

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

*Bảng 4.13. Độ tin cậy gán sẵn theo phương pháp và precision đo trên mẫu phân tầng 127 lượt nhắc.*

Độ chính xác (precision) [@manning] chung, có trọng số theo số lượt nhắc, là 0,976. Độ tin cậy được dùng khi truy xuất (bỏ các cạnh dưới ngưỡng) và khi chấm dữ kiện; quan hệ đồng xuất hiện có độ tin cậy Jaccard $|C(a) \cap C(b)| / |C(a) \cup C(b)|$, với $C(x)$ là tập đoạn nhắc tới thực thể $x$.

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

*Bảng 4.14. Ví dụ hợp nhất mờ, đo trước bước sửa dấu.*

![Hợp nhất thực thể nối các nguồn](assets/neo4j/neo4j_g7_hop_nhat_thuc_the.png)

*Hình 4.13. Thực thể đã hợp nhất (SAME_AS, POSSIBLY_SAME_AS) cùng đoạn và tài liệu nguồn: 93 nút, 133 cạnh.*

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

*Bảng 4.15. Một phần các khẳng định về vốn điều lệ và kết quả.*

Giá trị được chọn kiểm tra chéo được: Điều lệ 2026 (trang 8) ghi 1.307.404.949 cổ phần × 10.000 đồng = 13.074.049.490.000 đồng. Câu "Vốn điều lệ hiện nay là bao nhiêu?" được tác tử trả lời từ khẳng định đã chấp nhận, kèm trích dẫn và các giá trị cũ (Chương 5).

![Mâu thuẫn vốn điều lệ trong Neo4j Browser](assets/neo4j/neo4j_von_dieu_le.png)

*Hình 4.14. Các khẳng định về vốn điều lệ: nguồn, ngày hiệu lực, giá trị, trạng thái, độ tin cậy và luật đã quyết định.*

## 4.8. Luồng RAG kết nối KB

![RAG kết nối KB: IN và OUT](assets/vp/H4_7_rag_noi_kb.png)

*Hình 4.15. Biểu đồ tuần tự RAG nối KB: truy xuất vector và đồ thị, trộn RRF, chấm lại, cổng bằng chứng.*

Khi nhận câu hỏi, RAG gọi song song Qdrant và đồ thị, trộn hai danh sách bằng RRF rồi chấm lại. Phía đồ thị gom tên thực thể từ bản thể, từ các thực thể có trong KB, từ thực thể gần nghĩa theo vector và từ tên đồng nghĩa `SAME_AS`, rồi gọi truy vấn `GRAPH_CANDIDATES`. Truy vấn này áp dụng các kết quả xử lý tích hợp ngay trong điều kiện lọc: độ tin cậy, bản hiện hành, bản trùng, quyền đọc, tab và mức ràng buộc.

```cypher
// GRAPH_CANDIDATES (rút gọn)
MATCH (seed:Entity) WHERE seed.name IN $names
MATCH (seed)-[:RELATES_TO*0..1]-(e:Entity)<-[m:MENTIONS]-(c:Chunk)<-[:HAS_CHUNK]-(d:Document)
MATCH (kb:KnowledgeBase)-[:HAS_DOCUMENT]->(d)
WHERE kb.kb_id IN $kb_ids
  AND coalesce(m.confidence, 1.0) >= $min_confidence             // không chắc chắn
  AND coalesce(d.is_current, true) AND d.duplicate_of IS NULL     // phiên bản, trùng lặp
  AND ($roles IS NULL OR any(role IN coalesce(d.allowed_roles, []) WHERE role IN $roles OR role = '*'))
  AND ($domains IS NULL OR coalesce(d.domain, 'chung') IN $domains)            // tab hỏi đáp
  AND ($authorities IS NULL OR coalesce(d.authority, 'noi_bo_bat_buoc') IN $authorities)
```

Mỗi trích dẫn mang loại nguồn và địa chỉ nguồn: tài liệu tải lên mở bằng trình xem PDF có tô sáng, trang web của KB2 mở bằng liên kết gốc. Khi Neo4j không chạy hoặc câu hỏi không có thực thể, phía đồ thị trả về rỗng và RAG chạy bằng vector. Đoạn từ đồ thị phải qua cùng cổng bằng chứng như đoạn từ vector.

Với câu "Ngày 10/6/2015 công ty đổi tên thành gì?", đáp án chỉ có trên một trang của KB2. Lần truy xuất vector đầu tiên không có đoạn qua cổng; lần thử lại bằng truy xuất lai tìm được trang "Giới thiệu chung" qua thực thể ngày `10/6/2015`, và đoạn này được giữ vì khớp đúng mốc ngày. Câu trả lời là "Ngày 10/6/2015, công ty đổi tên thành 'Công ty Cổ phần Hàng tiêu dùng Masan'", kèm một trích dẫn tới trang web đó.

![Dạng KB output một trang](assets/vp/H4_6_kb_output_mot_trang.png)

*Hình 4.16. Bản ghi KB của một tài liệu dạng đối tượng: KnowledgeBase → Document → Chunk → Entity và các quan hệ.*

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

*Bảng 4.16. Cơ chế cập nhật KB.*

Hash được tính trên văn bản đã trích. Mỗi lần nạp ghi một nút `IngestRun` với số tài liệu thêm, bỏ qua, phiên bản mới, bị loại và lỗi. Bốn tình huống đầu đã được chạy trên một KB thử: nạp phụ lục lần 2 cho kết quả thêm mới; nạp lại cho kết quả bỏ qua; thay bằng phụ lục lần 5.1 tạo phiên bản 2 hiện hành, nối với phiên bản 1; xóa tệp thì phiên bản 2 bị loại và lịch sử vẫn còn.

## 4.10. Đánh giá cơ sở tri thức

| Nhóm | Chỉ số | Kết quả |
| :--- | :--- | :--- |
| Quy mô | Số nút, cạnh theo nhãn | 2.723 nút, 10.188 cạnh (Bảng 4.7) |
| Độ phủ | Tỷ lệ đoạn có ít nhất một thực thể | KB1 81,7%, tài liệu tải lên 84,4%, web 54,8% |
| Toàn vẹn | Đoạn mồ côi, tài liệu rỗng, dẫn chiếu chéo tài liệu, bản cũ vẫn hiện hành | Đều bằng 0 |
| Nhất quán | Bản trùng; cặp hợp nhất / chờ duyệt; dữ kiện chấp nhận / thay thế / chưa phân định | 7; 6 / 6; 18 / 12 / 0 |
| Độ chính xác | Precision trích xuất | 0,976 (Bảng 4.13) |
| Hữu ích | Tỷ lệ trả lời đúng có và không có KB | Bảng 4.18 |

*Bảng 4.17. Khung và kết quả đánh giá KB (28/11/2026).*

Để đo tác dụng của KB, thí nghiệm loại bỏ (ablation) được chạy trên 100 câu: 26 câu gốc và 74 câu sinh từ cấu trúc KB, gồm 30 câu về điều khoản của tài liệu tải lên, 20 câu về điều khoản của PDF trong KB1, 15 câu về mốc thời gian trên web KB2, 2 câu về thuộc tính một giá trị và 15 câu ngoài phạm vi phải từ chối. Các lần chạy không dùng LLM.

| Nhóm câu hỏi | Số câu | Không KB | Chỉ KB | Lai | Tác tử |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Câu gốc (có đáp án) | 18 | 0,78 / 72% | 0,67 / 39% | 0,89 / 39% | 0,83 / 78% |
| Điều khoản, tài liệu tải lên | 30 | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% |
| Điều khoản, PDF của KB1 | 20 | 0,00 / 0% | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% |
| Mốc thời gian, web KB2 | 15 | 0,00 / 0% | 0,93 / 100% | 0,93 / 100% | 0,93 / 100% |
| Thuộc tính một giá trị | 2 | 0,50 / 50% | 1,00 / 50% | 0,50 / 50% | 0,00 / 100% |
| Ngoài phạm vi (phải từ chối) | 15 | – / 87% | – / 87% | – / 87% | – / 80% |
| Toàn bộ | 100 | 0,53 / 57% | 0,92 / 86% | 0,95 / 86% | 0,93 / 93% |

*Bảng 4.18. Ablation có và không có KB (28/11/2026). Mỗi ô: Recall@5 / tỷ lệ đạt; đạt là trích dẫn đúng đoạn và đủ dữ kiện, hoặc từ chối đúng câu ngoài phạm vi.*

Không có KB, cả 35 câu về PDF của KB1 và web của KB2 đều trượt; có KB, các cấu hình dùng đồ thị đều đạt 100% ở hai nhóm này. Tác tử đạt tỷ lệ cao nhất (93%) vì chọn chiến lược theo câu hỏi: với hai câu thuộc tính, tác tử đọc thẳng dữ kiện đã phân định. Tuy vậy, 3/15 câu ngoài phạm vi vẫn được trả lời từ đoạn gần chủ đề. Bộ nhãn do nhóm tự gán và 74 câu sinh theo mẫu dễ hơn câu tự nhiên.

## 4.11. KẾT LUẬN

Chương đã trả lời bảy câu hỏi ở Bảng 4.1. Pipeline sáu tầng biến PDF quét và văn bản pháp quy thành các đoạn có đường dẫn mục và số trang; phân đoạn theo cấu trúc không trộn điều khoản (T1). KB là một cơ sở dữ liệu Neo4j ba tầng gồm dữ liệu, bản thể và luật, viết bằng Cypher và dựng lại được từ tệp xuất (T2). KB được khai thác từ 35 PDF, 10 trang web và tài liệu tải lên; trùng lặp, phiên bản, song ngữ, nhiễu OCR, không chắc chắn, mờ và mâu thuẫn đều được xử lý bằng luật trong KB (T3, T4). Truy xuất lai cùng cổng bằng chứng đưa tỷ lệ đạt từ 57% khi không có KB lên 93% với tác tử trên 100 câu (T5). KB được cập nhật theo hash nội dung (T6); mọi chỉ số toàn vẹn bằng 0 và precision trích xuất đạt 0,976 (T7).

<!-- PAGEBREAK -->
