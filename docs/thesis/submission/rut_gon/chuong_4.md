# CHƯƠNG 4. CƠ SỞ TRI THỨC ĐỒ THỊ VÀ GRAPHRAG CỦA EAKWP

## 4.1. Vấn đề đặt ra và phạm vi giải quyết

Chương 3 cho hệ thống khả năng biểu diễn văn bản bằng vector. Để hỏi đáp có căn cứ, tri thức trong 35 tệp PDF nội bộ, 10 trang web công khai và các tài liệu người dùng tải lên phải được tổ chức thành một **cơ sở tri thức (KB)** có cấu trúc, truy vết được nguồn, cập nhật được, và nối được vào luồng hỏi đáp (RAG). Chương trả lời bảy câu hỏi:

| Mã | Câu hỏi | Mục |
| :--- | :--- | :--- |
| T1 | Biến PDF quét, văn bản pháp quy Chương/Điều/Khoản thành đoạn có ngữ cảnh và trích dẫn được thế nào? | 4.3 |
| T2 | KB biểu diễn dưới dạng nào, tri thức miền và luật viết ở đâu, **KB lưu ở đâu**? | 4.5, 4.6 |
| T3 | **KB khai thác từ đâu**, gộp nhiều nguồn gặp vấn đề gì: trùng lặp, phiên bản, song ngữ, nhiễu OCR, tên gọi khác nhau, mâu thuẫn? | 4.5.3, 4.7 |
| T4 | Phép trích xuất nào đáng tin hơn; hai tên gần giống có phải một thực thể? | 4.7.4, 4.7.5 |
| T5 | **KB nối với RAG thế nào**, đoạn mã nào làm bước nào? | 4.4, 4.8 |
| T6 | Tài liệu thêm, sửa, xóa hoặc bộ trích xuất thay đổi thì KB cập nhật ra sao? | 4.9 |
| T7 | Đánh giá KB bằng chỉ số gì? | 4.10 |

*Bảng 4.1. Bảy câu hỏi của chương.*

Ngoài phạm vi: trích xuất quan hệ bằng LLM và bộ suy diễn OWL đầy đủ. Đồ án dùng trích xuất theo luật có độ tin cậy đo được; suy diễn là các truy vấn Cypher đọc luật lưu trong KB.

## 4.2. Đồ thị tri thức và GraphRAG

### 4.2.1. Từ dữ liệu đến tri thức

Một PDF là **dữ liệu**; bóc tách ra chuỗi ký tự, số trang, tọa độ dòng là **thông tin**; chỉ khi thông tin được tổ chức theo cấu trúc (Chương/Điều/trang), gắn ngữ nghĩa (đây là quyền hạn của ai) và truy vết (nguồn nào, phiên bản nào) mới thành **tri thức**. Ví dụ: "Chủ tịch HĐQT có quyền triệu tập họp HĐQT — Điều 39, Chương VII, trang 12, Điều lệ 2026, đang hiệu lực".

![Các lớp biểu diễn tri thức của EAKWP](assets/vp/H4_1_nam_lop_tri_thuc.png)

*Hình 4.1. Năm lớp biểu diễn tri thức, từ bản gốc đến tri thức thủ tục.*

| Lớp | Nội dung | Kho lưu |
| :--- | :--- | :--- |
| L0 Bản gốc | Tệp, hash, phiên bản | Kho tệp + PostgreSQL |
| L1 Cấu trúc | Chương, Điều, Khoản, trang | `section_path`, `page_start`, `page_end` |
| L2 Ngữ nghĩa | Đoạn + vector 384 chiều | Qdrant, `Chunk.embedding` trong Neo4j |
| L3 Quan hệ | Thực thể, quan hệ, dữ kiện, bản thể, luật | Neo4j (KB1, KB2, KB) |
| L4 Thủ tục | Chính sách chọn bằng chứng, trích dẫn, từ chối | `answer_policy`, tác tử (Chương 5) |

*Bảng 4.2. Năm lớp tri thức và nơi lưu.*

### 4.2.2. Vì sao RAG cần đồ thị

Kho vector trả lời tốt "đoạn nào nói về X", nhưng yếu ở bốn loại yêu cầu của văn bản quản trị: quan hệ giữa điều khoản ("Điều 27 dẫn chiếu điều nào"), thực thể xuyên tài liệu ("tài liệu nào quy định về Ủy ban Kiểm toán"), phiên bản ("vốn điều lệ hiện hành là bao nhiêu") và nguồn gốc ("thông tin từ văn bản chính thức hay trang web"). **GraphRAG** kết hợp hai đường: vector tìm đoạn giống câu hỏi, đồ thị tìm đoạn có cùng thực thể, cùng quan hệ và biết đoạn nào còn hiệu lực; cả hai đổ vào cùng một cổng bằng chứng trước khi gọi LLM.

## 4.3. Pipeline từ tài liệu đến đoạn trích dẫn được

![Pipeline xây dựng cơ sở tri thức](assets/vp/H4_2_pipeline_xay_kb.png)

*Hình 4.2. Pipeline sáu tầng: thu nhận, phân tích cấu trúc, phân đoạn, làm giàu metadata, nhúng vector, lập chỉ mục.*

| Tầng | Cơ chế chính | Mã nguồn |
| :--- | :--- | :--- |
| Thu nhận | PDF có lớp chữ đọc bằng PyMuPDF; trang quét render 300 DPI rồi Tesseract `vie`, lấy cả tọa độ từ để tô vàng; chuyển font TCVN3/VNI sang Unicode; sửa lỗi dấu theo cụm sau OCR. DOCX, XLSX, Markdown, HTML, TXT đọc theo cấu trúc có sẵn (Chương 5) | `document_parser.py`, `ocr_correction.py`, `office_parser.py` |
| Cấu trúc | Loại header/footer lặp ở ≥ max(2, 15% số trang); nối dòng bị ngắt; loại mục lục; nhận tiêu đề Phần/Chương/Mục/Điều, tiêu đề đánh số in hoa và mục con song ngữ "3. Mật khẩu/ Passwords"; dựng `section_path` bằng ngăn xếp theo cấp | `knowledge_graph/extract.py` (`pages_to_nodes`) |
| Phân đoạn | Gom theo `section_path`; quá 1.200 ký tự thì cắt theo đoạn văn, rồi theo câu, cuối cùng theo ký tự có chồng lấn 200; bỏ đoạn dưới 50 ký tự | `adaptive_chunker.py` |
| Metadata | `document_id`, `version_id`, trang, `section_path`, quyền đọc, nhãn quản trị, định dạng tệp | backend `AiIngestClient`, `extract.py` |
| Nhúng | E5-Small 384 chiều, giữ dấu (Chương 3) | `embedding_service.py` |
| Chỉ mục | Qdrant (point id = UUIDv5(`chunk_id`)); Neo4j `Chunk` cùng `chunk_id`, chỉ mục toàn văn `chunk_text` (gấp dấu) và chỉ mục vector `chunk_embedding` | `qdrant_service.py`, `02_ingest.cypher`, `01_schema.cypher` |

*Bảng 4.3. Các tầng của pipeline và cơ chế.*

Phân đoạn theo cấu trúc được so với cắt cố định trên cùng Điều lệ (152 đoạn):

| Phương pháp | Số đoạn | Đoạn trộn hai mục | Kết thúc giữa câu |
| :--- | ---: | ---: | ---: |
| **Theo cấu trúc** | 152 | **0 (0%)** | 11 (7,2%) |
| Cố định 1.200/200 | 112 | 36 (32,1%) | 110 (98,2%) |
| Cố định 1.000/200 | 140 | 42 (30,0%) | 130 (92,9%) |
| Cố định 1.500/200 | 86 | 35 (40,7%) | 76 (88,4%) |

*Bảng 4.4. Phân đoạn theo cấu trúc so với cắt cố định.*

![So sánh chất lượng phân đoạn](assets/kb_chunking.png)

*Hình 4.3. Structure-aware giữ nguyên ranh giới section; fixed-size cắt giữa câu và trộn điều khoản.*

Cắt cố định cho ít đoạn hơn nhưng một phần ba đoạn trộn hai điều khoản, điều khiến LLM trích sai điều. Phân đoạn theo cấu trúc tốn thêm 36% vector để không đoạn nào trộn mục. Mỗi câu trả lời vì vậy truy ngược được qua chuỗi: trích dẫn → `chunk_id` → `document_chunks` (nội dung, tọa độ) → `document_versions` (hash, tệp) → trang PDF.

## 4.4. Truy xuất lai và chọn bằng chứng

![Pipeline truy xuất lai nhiều tầng](assets/vp/H4_4_truy_xuat_lai.png)

*Hình 4.4. Truy xuất lai: vector lo phần ngữ nghĩa, lexical/article boost giữ từ khóa chốt, cross-encoder và shape gate siết precision.*

Vector đơn thuần có ba điểm yếu với văn bản pháp quy: số Điều gần như không có tín hiệu ngữ nghĩa; từ khóa hiếm quyết định đáp án ("mật khẩu", "cổ tức") bị chìm; nhiễu OCR làm lệch vector. Luồng truy xuất của `RAGService` vì vậy gồm năm bước:

1. **Ứng viên vector:** Qdrant, có lọc quyền, nhãn và tab ngay trong truy vấn; mọi điểm phải có `document_code`, tức đã nạp qua backend (ADR 0010).
2. **Ứng viên đồ thị:** từ thực thể trong câu hỏi (`GRAPH_CANDIDATES`), tìm toàn văn có gấp dấu (`TEXT_CANDIDATES`), tìm vector trên `Chunk.embedding` (`VECTOR_CANDIDATES`), và mở rộng từ các đoạn vector tốt nhất theo cạnh dẫn chiếu, thực thể chung (`EXPAND_REFERENCES`, `EXPAND_SHARED_ENTITIES`). Nhờ bước này, PDF KB1 và trang web KB2, vốn chỉ có trong Neo4j, mới đến được câu trả lời.
3. **Trộn** hai danh sách bằng Reciprocal Rank Fusion, chấm lại 10 ứng viên đầu bằng cross-encoder.
4. **Chọn bằng chứng** (`answer_policy.select_evidence`): mỗi đoạn được cắt thành các cửa sổ 1–4 câu, cửa sổ bắt đầu tại mốc ngày được hỏi, cửa sổ bắt đầu tại đầu danh sách; mỗi cửa sổ phải đúng **dạng thông tin** câu hỏi cần (Bảng 4.5) và qua **cổng điểm** (Bảng 4.6).
5. **Sinh và kiểm định:** tối đa 5 đoạn được rào trong thẻ `<tai_lieu>` gửi cho LLM; một lời gọi thứ hai kiểm định câu trả lời với đoạn trích; chỉ giữ trích dẫn mà câu trả lời thực sự dùng. Không có LLM thì trả trích đoạn nguyên văn; không có bằng chứng thì từ chối.

| Dạng | Khi câu hỏi có | Cửa sổ phải có |
| :--- | :--- | :--- |
| `article` | "Điều N" | Đúng Điều N (đọc cả lỗi OCR "Điều l3") |
| `count` | "bao nhiêu" + danh từ, "mấy" + đơn vị | Số đứng ngay trước danh từ, hoặc "số lượng … là N" |
| `time` | "bao lâu", "khi nào", "thời hạn" | Số + đơn vị đúng câu hỏi ("bao nhiêu ngày" cần ngày) gần từ neo |
| `ratio` | "tỷ lệ", "%" | Con số % gần hành động liên quan |
| `yesno` | "có … không", "được phép" | Động từ quy phạm ("phải", "không được") gần chủ thể |
| `who` | "ai", "người nào" | Chức danh gần hành động (ký, quyết định, bổ nhiệm) |
| `anchor` | Mốc ngày "10/6/2015" | Đúng mốc đó |
| `heading` | Tên của một mục ("đáp ứng những chuẩn nào") | Mục có tiêu đề (vế tiếng Việt) chứa mọi từ của tiêu đề |
| `default` | Câu hỏi mở | Độ phủ từ ≥ 0,3 và có từ ≥ 4 chữ, hoặc trùng ≥ 2 cụm hai âm tiết |

*Bảng 4.5. Dạng câu trả lời được kiểm tra trước khi chấm điểm.*

| Cổng (điểm cross-encoder) | Áp dụng cho | Lý do |
| :--- | :--- | :--- |
| −1,5 (`RERANK_GATE`) | Mặc định | Đặt từ bộ câu dò ban đầu: câu hợp lệ −1,06…+9,86, câu ngoài phạm vi −1,68…−6,86 |
| −4,0 (`ANCHOR_GATE`) | Bằng chứng cấu trúc: đúng mốc ngày, đúng Điều được hỏi, đúng mục được nêu tên | Khớp cấu trúc là bằng chứng; cross-encoder chấm thấp cặp "mốc ngày – sự kiện" và danh sách tên chuẩn |
| −1,0 (`EXTERNAL_GATE`, tạm thời) | Câu trả lời chỉ dựa trên tài liệu tham khảo ngoài | Trả lời nhầm bằng nguồn ngoài dễ bị hiểu là quy định công ty |
| −5,0 (`LLM_RESCUE_GATE`) | Khi các cổng trên từ chối nhưng có LLM | Chỉ giữ câu trả lời nếu bộ kiểm định xác nhận |

*Bảng 4.6. Các cổng bằng chứng.*

Hai luật ưu tiên đi cùng: **nội bộ trước** (có đoạn nội bộ qua cổng trong ba ứng viên đầu thì đoạn tham khảo ngoài không được dùng) và **phạm vi tài liệu** ("Theo Quy chế X, …" chỉ tìm trong Quy chế X). Ví dụ câu "Công ty có bao nhiêu thành viên HĐQT?": đoạn "cổ đông sở hữu 10% … ủy quyền tối đa 03 người đại diện" có nhiều từ khóa nhưng không có số đứng trước "thành viên" nên bị loại; đoạn "HĐQT có từ 03 đến 11 thành viên" đúng dạng `count` và được chọn. Câu "cách làm bánh pizza" không có từ nào của câu hỏi trong ứng viên nên bị từ chối mà không gọi LLM.

## 4.5. Đồ thị tri thức Neo4j: KB1, KB2 và KB hợp nhất

### 4.5.1. Kiến trúc và nguồn khai thác

![Kiến trúc KB1, KB2 và KB hợp nhất](assets/vp/H4_2_kien_truc_kb.png)

*Hình 4.5. Hai đường nạp PDF/link vào KB1/KB2, tài liệu upload đồng bộ vào KB; KB1, KB2 gộp thành KB và nối vào RAG.*

- **KB1 – tài liệu nghiệp vụ:** 35 PDF (3 Điều lệ 2021/2025/2026, 22 phụ lục sửa đổi 2012–2024, 3 tài liệu nhân sự, 7 quy chế và quy trình; 395 trang, 112,2 MB), nạp bằng `scripts/10_build_neo4j_kb.py --pdf`.
- **KB2 – nguồn công khai:** 10 trang web chính thức của doanh nghiệp (giới thiệu, quan hệ cổ đông, công bố thông tin, báo cáo thường niên, tài chính, bền vững; danh sách ở `data/kb_sources/links.json`), nạp bằng `--links`.
- **Tài liệu upload:** tài liệu người dùng tải lên và được duyệt, đồng bộ vào KB khi nạp (`POST /api/v1/ingest`).
- **KB – kho hợp nhất:** gom tất cả dưới một nút `KnowledgeBase`; không sao chép dữ liệu, chỉ thêm cạnh `HAS_DOCUMENT`.

![Toàn cảnh KB1, KB2 và KB hợp nhất](assets/neo4j/neo4j_g1_kb_toan_canh.png)

*Hình 4.6. Toàn cảnh KB1, KB2 và KB hợp nhất trong Neo4j Browser: 3 nút KnowledgeBase, 52 nút Document, 99 cạnh.*

| Thành phần | Tài liệu | Đoạn | Ghi chú |
| :--- | ---: | ---: | :--- |
| KB1 (PDF nội bộ) | 35 | 1.313 | 28 bản đang dùng sau khi ẩn bản trùng và phiên bản cũ |
| KB2 (web) | 10 | 31 | |
| Upload | 15 | 651 | Quy chế, chính sách, hướng dẫn IT, tài liệu tham khảo marketing |
| **KB hợp nhất** | **60** | **1.995** | 52 tài liệu đang dùng; 396 thực thể; 2.723 nút, 10.188 cạnh |

*Bảng 4.7. Quy mô KB trong Neo4j, đo ngày 28/11/2026. Các ảnh Neo4j Browser trong chương chụp ngày 15–23/11, trước khi bổ sung tài liệu thí điểm.*

ID của Document, Chunk và Entity được băm từ **nội dung** (SHA-1), nên nạp lại không tạo nút mới và một tài liệu thuộc cả KB1 lẫn KB chỉ có một nút.

### 4.5.2. Mô hình đồ thị ba tầng

Mô hình là đồ thị thuộc tính có nhãn (LPG): cạnh mang được thuộc tính, nên lưu trực tiếp độ tin cậy của một phép trích xuất (`MENTIONS.confidence`) hay luật đã giải quyết một mâu thuẫn (`CONFLICTS_WITH.reason`). KB có ba tầng trong cùng một cơ sở dữ liệu:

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
| `ASSERTS`, `CONFLICTS_WITH {reason}` | Dữ kiện và mâu thuẫn; `reason` là `id` của luật đã quyết định |
| `ALIAS_OF`, `INSTANCE_OF`, `REALIZES`, `DESCRIBES`, `OF_ATTRIBUTE`, `FROM_SOURCE`, `UPDATED` | Nối dữ liệu với bản thể và nhật ký |

*Bảng 4.9. Các kiểu cạnh chính.*

![Lược đồ đồ thị trong Neo4j Browser](assets/neo4j/neo4j_schema_v3.png)

*Hình 4.7. Lược đồ cơ sở tri thức trong Neo4j Browser: 15 nhãn node, 20 kiểu quan hệ.*

Áp lên một tài liệu: Quy chế hoạt động HĐQT có các đoạn nối tới "Hội đồng Quản trị", "Đại hội đồng cổ đông", "Luật Doanh nghiệp" ở giữa đồ thị (nhiều đoạn cùng nhắc), các nút "Điều N" ở rìa.

![Đồ thị tài liệu Quy chế HĐQT](assets/neo4j/neo4j_g9_tai_lieu_hdqt.png)

*Hình 4.8. Document → Chunk → Entity của Quy chế hoạt động HĐQT: 54 nút, 122 cạnh.*

### 4.5.3. Lưu trữ cơ sở tri thức

| Thành phần | Nơi lưu | Tạo ra và khôi phục |
| :--- | :--- | :--- |
| Nút và cạnh của KB (dữ liệu, bản thể, luật) | Neo4j 5.26, database `neo4j`, thư mục `/data` của container, volume Docker `neo4j_data` | Pipeline nạp (mục 4.6.4) và `maintain` |
| KB1, KB2, KB | Ba nút `KnowledgeBase` trong cùng database | `MERGE_KBS`, `PROPAGATE_TO_MERGED` |
| Mã bản thể, luật, suy diễn | `ai-service/app/knowledge_graph/cypher/*.cypher` (git) | Nạp lại khi ai-service khởi động, trong một giao dịch |
| Bản xuất toàn KB | `ai-service/data/kb/kb_export.cypher` | `scripts/22_export_kb.py` (`apoc.export.cypher.all`) |
| Tài liệu nguồn | `ai-service/data/documents/` (35 PDF), `data/kb_sources/links.json` | Đầu vào KB1, KB2 |
| Vector đoạn | Qdrant `enterprise_documents` và `Chunk.embedding` | Chỉ mục phụ cho truy xuất |

*Bảng 4.10. Nơi lưu từng thành phần của KB.*

Bản xuất dựng lại được KB chỉ bằng `cypher-shell -f kb_export.cypher` trên một Neo4j trống (đã chạy thử: 45 giây, đúng số nút và cạnh của KB gốc), và chạy các truy vấn suy diễn trên bản dựng lại cho cùng kết luận.

## 4.6. Cơ sở tri thức viết bằng Cypher

Nguyên tắc **Python đo, Cypher quyết định**: tri thức miền, luật và phép suy diễn nằm trong các tệp `.cypher` và thành nút trong Neo4j; Python chỉ đọc văn bản (OCR, biểu thức chính quy, chia đoạn) và đo (chồng lấp shingle, số tiền). Đổi luật là sửa dữ liệu, không sửa mã.

### 4.6.1. Tổ chức tệp Cypher

| Tệp | Nội dung |
| :--- | :--- |
| `00_ontology.cypher` | Bản thể: 6 lớp thực thể, 50 khái niệm (quản trị, nhân sự, IT, marketing), 144 tên gọi khác, danh mục tên luật, 2 thuộc tính đơn trị, 4 loại nguồn, 12 phương pháp trích xuất, 3 danh sách từ |
| `01_schema.cypher` | Ràng buộc duy nhất; chỉ mục toàn văn `chunk_text` (gấp dấu); chỉ mục vector `chunk_embedding`, `entity_embedding` 384 chiều |
| `02_ingest.cypher` | Ghi Document, Chunk, Entity, MENTIONS, REFERENCES, APPLIES_TO; gắn loại nguồn; lan truyền sang KB đã gộp |
| `03_merge_and_resolve.cypher`, `04_update.cypher` | Gộp KB, tên đồng nghĩa, trọng số; bản hiện hành, thay thế, nối phiên bản, nhật ký, xóa, đồng bộ nhãn |
| `05_retrieval.cypher` | Truy xuất cho RAG, tra dữ kiện, đếm tài liệu theo tab |
| `06_quality.cypher`, `07_explore.cypher` | Chỉ số đánh giá KB; truy vấn minh họa cho Neo4j Browser |
| `08_rules.cypher` | 5 luật mâu thuẫn, hợp nhất mờ, trùng lặp, chuỗi phiên bản, độ tin cậy dữ kiện; 9 luật tác tử |
| `09_inference.cypher` | Suy diễn: độ tin cậy nguồn, trùng lặp, phiên bản, hợp nhất thực thể, dữ kiện và mâu thuẫn, chọn luật tác tử |

*Bảng 4.11. Các tệp Cypher trong `ai-service/app/knowledge_graph/cypher/`.*

Mỗi truy vấn mở đầu bằng dòng `// :name TEN` và kết thúc bằng `;`: cùng một tệp chạy được trong `cypher-shell` và được `cypher_loader` nạp theo tên. Tên trùng hoặc thiếu truy vấn bắt buộc làm dịch vụ dừng ngay khi khởi động.

### 4.6.2. Bản thể (TBox)

Mỗi khái niệm là một dòng dữ liệu; truy vấn tạo nút `Concept`, nối với lớp và với từng tên gọi:

```cypher
// 00_ontology.cypher (ONTOLOGY_CONCEPTS, rút gọn)
WITH [
  {name: 'Hội đồng Quản trị', type: 'chuc_danh', vi: ['Hội đồng Quản trị'], abbr: ['HĐQT'],
   en: ['Board of Directors'], excluded_after: []},
  {name: 'Cổ phần', type: 'chu_de', vi: ['cổ phần', 'cổ phiếu'], abbr: [],
   en: ['shares', 'share capital'], excluded_after: ['cong ty']},
  {name: 'Xác thực đa yếu tố', type: 'chu_de', vi: ['xác thực đa yếu tố'], abbr: ['MFA', '2FA'],
   en: ['multi-factor authentication'], excluded_after: []},
  ...
] AS rows
UNWIND range(0, size(rows) - 1) AS ord
WITH rows[ord] AS row, ord
MATCH (t:EntityType {name: row.type})
MERGE (c:Concept {name: row.name})
SET c.type = row.type, c.ord = ord, c.excluded_after = row.excluded_after
MERGE (c)-[:INSTANCE_OF]->(t)
FOREACH (i IN range(0, size(row.en) - 1) |
  MERGE (a:Alias {text: row.en[i], lang: 'en'}) SET a.kind = 'full'
  MERGE (a)-[:ALIAS_OF]->(c));
```

`excluded_after` ghi một hiểu biết miền: "Công ty **Cổ phần**" là loại hình doanh nghiệp, không phải chủ đề cổ phần. Bộ trích xuất không có từ điển nào trong mã: `ontology.get()` chạy `ONTOLOGY_READ` và dựng biểu thức chính quy từ các nút `Alias`; khi không có Neo4j, `ontology.from_files()` đọc thẳng tệp `.cypher`, một kiểm thử bảo đảm hai đường cho cùng bản thể.

![Bản thể lớp chức danh](assets/neo4j/neo4j_g10_ban_the.png)

*Hình 4.9. Bản thể lớp chức danh trong Neo4j Browser: tên gọi (Alias, hồng) → khái niệm (Concept, xanh lá) → lớp `chuc_danh`; thực thể trong tài liệu (Entity, nâu) → REALIZES: 63 nút, 62 cạnh.*

### 4.6.3. Luật là dữ liệu, suy diễn là truy vấn

```cypher
// 08_rules.cypher (RULES_CONFLICT)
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

*Hình 4.10. Chín node `Rule` trong Neo4j Browser: loại luật, thứ tự ưu tiên, thuộc tính được so sánh và mô tả.*

| Truy vấn (`09_inference.cypher`) | Đọc | Ghi |
| :--- | :--- | :--- |
| `INFER_SOURCE_TRUST` | `SourceType.trust`, `default_roles` | `Document.source_trust`, `allowed_roles` |
| `INFER_DUPLICATES` | Độ chồng lấp (Python đo); `Rule DUP_trung_lap` | `DUPLICATE_OF`, `SIMILAR_TO` |
| `INFER_SERIES` | Tiêu đề, ngày hiệu lực; `Rule VS_chuoi_phien_ban` | `NEW_VERSION_OF`, `is_current` |
| `INFER_ENTITY_RESOLUTION` | Tên thực thể; `Rule ER_hop_nhat_mo`, `Lexicon` | `SAME_AS`, `POSSIBLY_SAME_AS` |
| `INFER_CLAIM_FEATURES`, `INFER_CONFLICTS` | `ExtractionMethod`, `Rule {kind:'conflict'}` theo `priority` | `Claim.confidence`, `status`, `CONFLICTS_WITH {reason}` |
| `SELECT_AGENT_RULE` | `AgentRule`, quan sát của tác tử | (chỉ đọc) luật được kích hoạt |

*Bảng 4.12. Các truy vấn suy diễn.*

Các truy vấn không chứa ngưỡng hay thứ tự nào; chúng đọc từ nút `Rule`. Kiểm thử `test_changing_a_rule_in_the_kb_changes_the_decision` đổi ưu tiên R2 và R3 ngay trong KB, và kết luận về cùng một cặp dữ kiện đổi theo mà không sửa dòng mã nào. Toàn bộ suy diễn chạy bằng một hàm, chạy lại được, không đè quyết định của người duyệt:

```python
# knowledge_graph/pipeline.py (maintain)
store.infer_source_trust()
overlaps = consistency.measure_overlaps(store.document_texts())   # đo: shingle 5 từ
store.infer_duplicates(overlaps)                                  # quyết định: Cypher
store.infer_series()
store.infer_entity_resolution()
claims = [c for chunk in store.claim_source_chunks()
          for c in consistency.extract_claims(chunk, ontology.get().attributes)]  # đo: số tiền
store.infer_claims(claims)                                        # độ tin cậy + mâu thuẫn
```

### 4.6.4. Nạp PDF vào KB1, trang web vào KB2 và gộp

PDF và trang web đi qua cùng bộ phân đoạn và trích thực thể, chỉ khác bước lấy văn bản (`build_record_from_pages`, `build_link_record`), nên hai nguồn có **cùng lược đồ đầu ra**. Độ tin cậy và quyền đọc của tài liệu lấy từ nút `SourceType`, không do Python gán:

```cypher
// 02_ingest.cypher (UPSERT_DOCUMENT, rút gọn)
MERGE (kb:KnowledgeBase {kb_id: $kb_id})
MERGE (d:Document {doc_id: $doc.doc_id}) SET d += $doc
MERGE (kb)-[:HAS_DOCUMENT]->(d)
WITH d
OPTIONAL MATCH (st:SourceType {name: d.source_type})
SET d.source_trust = coalesce(st.trust, 0.5),
    d.allowed_roles = coalesce($doc.allowed_roles, st.default_roles, [])
WITH d UNWIND $chunks AS c
MERGE (ch:Chunk {chunk_id: c.chunk_id})
SET ch.text = c.text, ch.page_start = c.page_start, ch.section_path = c.section_path
MERGE (d)-[:HAS_CHUNK]->(ch);
```

Trang web của doanh nghiệp chặn thư viện `httpx` (HTTP 403), nên `fetch_html` dùng `requests` với bộ header trình duyệt; lần nạp đầu khai báo nén `br` mà `requests` không giải mã được, làm 267 đoạn KB2 thành nhị phân — lỗi được phát hiện nhờ đọc thử nội dung sau khi nạp. KB2 dùng chung thực thể với KB1 ("Cổ phần", "Cổ tức", "Hội đồng Quản trị") vì `entity_id` băm từ tên đã chuẩn hóa.

![KB2 từ trang web công khai](assets/neo4j/neo4j_g8_kb2_web.png)

*Hình 4.11. KB2 trong Neo4j Browser: trang web → chunk → thực thể dùng chung với KB1.*

```cypher
// 03_merge_and_resolve.cypher (MERGE_KBS)
MERGE (target:KnowledgeBase {kb_id: $target})
WITH target UNWIND $sources AS sid
MATCH (src:KnowledgeBase {kb_id: sid})
MERGE (src)-[:MERGED_INTO]->(target)
WITH DISTINCT target
MATCH (src:KnowledgeBase)-[:HAS_DOCUMENT]->(d:Document) WHERE src.kb_id IN $sources
MERGE (target)-[:HAS_DOCUMENT]->(d)
RETURN count(DISTINCT d) AS documents;
```

Sau khi gộp, tài liệu mới nạp vào KB1 hoặc KB2 tự xuất hiện trong KB nhờ `PROPAGATE_TO_MERGED` chạy cuối mỗi lần ghi.

![KB1, KB2 và KB trong Neo4j Browser](assets/neo4j/neo4j_kb_tong_quan.png)

*Hình 4.12. Số tài liệu và chunk của KB1, KB2 và KB hợp nhất (truy vấn trên Neo4j Browser).*

Phần "đồ thị" thực sự là quan hệ giữa thực thể: `RELATES_TO` nối hai thực thể cùng xuất hiện trong một đoạn (trọng số là số đoạn chung). Lọc trọng số ≥ 6 hiện rõ hai cụm quản trị công ty và lao động, nối nhau qua Tổng Giám đốc; "Hội đồng Quản trị" là thực thể trung tâm, và đường từ nó qua láng giềng về đoạn nguồn chính là đường `graph_search` đi khi mở rộng một câu hỏi. Cạnh `REFERENCES` nối đoạn "theo quy định tại Điều N" tới đoạn của Điều N trong cùng văn bản. Các truy vấn vẽ hình có trong `07_explore.cypher`.

![Mạng quan hệ thực thể](assets/neo4j/neo4j_g2_mang_thuc_the.png)

*Hình 4.13. Mạng quan hệ RELATES_TO giữa các thực thể có trọng số ≥ 6: 53 nút, 167 cạnh.*

![Thực thể trung tâm Hội đồng Quản trị](assets/neo4j/neo4j_g3_hub_hdqt.png)

*Hình 4.14. Thực thể "Hội đồng Quản trị", 25 láng giềng mạnh nhất và chunk, tài liệu nguồn: 86 nút, 122 cạnh.*

![Dẫn chiếu Điều N giữa các chunk](assets/neo4j/neo4j_g4_dan_chieu_dieu.png)

*Hình 4.15. Dẫn chiếu REFERENCES giữa các chunk của Điều lệ 2021 và 2025: 71 nút, 131 cạnh.*

## 4.7. Các vấn đề khi gộp nhiều nguồn và cách giải quyết

| Vấn đề | Ví dụ thật | Cơ chế | Tri thức trong KB | Kết quả (28/11) |
| :--- | :--- | :--- | :--- | :--- |
| Trùng lặp | "Dieu le cong ty 2021" (PDF) và "Điều lệ công ty - 2021" (upload) | Python đo shingle, Cypher quyết định theo hai ngưỡng | `DUP_trung_lap`, `INFER_DUPLICATES` | 7 bản trùng bị ẩn |
| Nhiều phiên bản | Điều lệ 2021, 2025, 2026 | Khóa chuỗi văn bản + ngày hiệu lực | `VS_chuoi_phien_ban`, `INFER_SERIES` | 2 cạnh `NEW_VERSION_OF` |
| Song ngữ | "Board of Directors", "employees" | Tên tiếng Anh là `Alias` của khái niệm tiếng Việt; mục con song ngữ thành mục riêng | `Alias {lang:'en'}` | Một nút thực thể cho cả hai ngôn ngữ |
| Nhiễu OCR | "cô đông" (1.100 lần, nhiều hơn "cổ đông" đúng), "ủy quyên" | Sửa dấu theo cụm (Chương 5); tìm toàn văn gấp dấu; khớp không dấu với độ tin cậy thấp | `ExtractionMethod alias_folded` | 3.284 từ được sửa trong 705 đoạn |
| Không chắc chắn | "TGĐ", tiêu đề rút từ mục lục | Độ tin cậy theo phương pháp | 12 nút `ExtractionMethod` | Mọi `MENTIONS` có `confidence` |
| Mờ | "Vẫn điều lệ, cổ phần…" và "Vôn điều lệ, cô phân…" | Hàm thuộc + ba luật rõ | `ER_hop_nhat_mo` | 6 cặp `SAME_AS`, 6 cặp chờ duyệt |
| Mâu thuẫn | Vốn điều lệ: 13 giá trị 2012–2026 | Trích dữ kiện + 5 luật ưu tiên | `R1`–`R5`, `INFER_CONFLICTS` | Chọn đúng Điều lệ 2026; 0 dữ kiện chưa phân định |

*Bảng 4.13. Bảy vấn đề tích hợp và cách xử lý.*

### 4.7.1. Trùng lặp tài liệu

Cùng văn bản vào KB hai lần (KB1 và upload) có `doc_id` khác nhau vì qua hai bộ phân tích. Mỗi tài liệu là tập **shingle** 5 từ sau khi bỏ dấu:

> **Công thức 4.1.** $\text{overlap}(A, B) = \dfrac{|S(A) \cap S(B)|}{\min(|S(A)|, |S(B)|)}$

$\text{overlap} \ge 0{,}95$ là trùng (`DUPLICATE_OF`, bản thừa bị ẩn khỏi truy xuất; giữ bản upload, rồi bản hiện hành, nguồn tin cậy hơn, bản dài hơn); $0{,}8 \le \text{overlap} < 0{,}95$ chỉ ghi `SIMILAR_TO`. Ngưỡng hai mức có sau một lần chạy sai: với ngưỡng đơn 0,8, Điều lệ 2025 (0,884) và 2026 (0,861) bị coi là bản trùng của Điều lệ 2021 và bị ẩn, làm mất vốn điều lệ 10.623 tỷ của bản 2025.

![Trùng lặp và phiên bản trong Neo4j Browser](assets/neo4j/neo4j_phien_ban_trung_lap.png)

*Hình 4.16. Các cạnh `DUPLICATE_OF` và `NEW_VERSION_OF` sau bước xử lý tích hợp.*

### 4.7.2. Nhiều phiên bản

Điều lệ 2021, 2025, 2026 là ba tệp khác nguồn. **Khóa chuỗi văn bản** là tên bỏ năm và dấu câu ("Dieu le cong ty 2025" → "dieu le cong ty"); cùng khóa thì sắp theo **ngày hiệu lực**, bản sau nối `NEW_VERSION_OF` tới bản trước, bản trước `is_current = false`. Ngày hiệu lực lấy từ năm trong tên; không có thì là **ngày muộn nhất** trong 5.000 ký tự đầu, vì phụ lục sửa đổi luôn mở đầu bằng danh sách các lần sửa trước ("ký ngày 23/4/2012, … điều chỉnh ngày 18/02/2013 … Hôm nay, ngày 22/4/2013"). Lấy ngày đầu tiên đã gán nhầm 23/4/2012 cho gần nửa số phụ lục.

![Trùng lặp và phiên bản trên toàn KB](assets/neo4j/neo4j_g5_phien_ban.png)

*Hình 4.17. KB hợp nhất với các cạnh DUPLICATE_OF, SIMILAR_TO, NEW_VERSION_OF: 53 nút, 71 cạnh.*

### 4.7.3. Song ngữ và biến thể tên gọi

Mỗi tên tiếng Anh là `Alias {lang:'en'}` trỏ về khái niệm tiếng Việt, nên "Board of Directors" và "Hội đồng Quản trị" dùng chung một nút. Alias khớp có ranh giới từ ("bond" không khớp trong "bonding"); viết tắt, số có số 0 đầu ("Điều 07" → "Điều 7"), ngày ("05/03/2020" → "5/3/2020") và tên luật dài theo danh mục được chuẩn hóa về một tên.

![Khái niệm và tên gọi khác](assets/neo4j/neo4j_ban_the_bang.png)

*Hình 4.18. Các khái niệm chủ đề và tên gọi tiếng Việt, viết tắt, tiếng Anh của chúng trong bản thể.*

### 4.7.4. Không chắc chắn: độ tin cậy theo phương pháp trích xuất

| Phương pháp | Ví dụ | Độ tin cậy | Precision đo được |
| :--- | :--- | ---: | ---: |
| `regex_article`, `regex_date`, `regex_decree` | "Điều 15", "22/4/2013", "Nghị định 155/2020/NĐ-CP" | 0,95 | 1,000 |
| `alias_full`, `gazetteer_law` | "Hội đồng Quản trị", "Luật Doanh nghiệp" | 0,90 | 1,000 |
| `alias_en` | "Board of Directors" | 0,85 | 1,000 |
| `alias_abbrev` | "HĐQT", "TGĐ" | 0,75 | 1,000 |
| `regex_law` | "Luật Lao động" ngoài danh mục | 0,70 | 0,667 (3 mẫu) |
| `alias_folded`, `heading` | "Vôn điều lệ"; tiêu đề mục | 0,60 | 1,000; 0,867 |

*Bảng 4.14. Độ tin cậy gán sẵn (nút `ExtractionMethod`) và precision đo trên mẫu phân tầng 127 lượt nhắc.*

Precision chung có trọng số theo số lượt nhắc là **0,976** (lần gán nhãn đầu 0,911; mười lỗi tìm được đã sửa rồi rút mẫu mới). Độ tin cậy được dùng khi truy xuất (bỏ cạnh dưới `GRAPH_MIN_MENTION_CONFIDENCE`) và khi chấm dữ kiện; quan hệ đồng xuất hiện có độ tin cậy Jaccard $|C(a) \cap C(b)| / |C(a) \cup C(b)|$.

### 4.7.5. Mờ: hợp nhất thực thể bằng hàm thuộc

Tiêu đề mục là văn bản tự do nên cùng khái niệm có nhiều dạng do OCR, cắt dòng, dấu câu. Độ giống $s$ trên tên đã bỏ dấu là giá trị lớn hơn giữa trung bình Dice–Levenshtein (APOC) và Jaccard từ; mức thuộc "cùng một thực thể":

> **Công thức 4.2.** $\mu(s) = \begin{cases} 0 & \text{nếu }s \le 0{,}76 \\ \dfrac{s - 0{,}76}{0{,}14} & \text{nếu }0{,}76 < s < 0{,}90 \\ 1 & \text{nếu }s \ge 0{,}90 \end{cases}$

$\mu = 1$ tạo `SAME_AS` (tên dùng thay nhau khi truy xuất); $0 < \mu < 1$ tạo `POSSIBLY_SAME_AS` chờ người duyệt. Ba luật rõ đi kèm: khác số thì khác thực thể ("Nghị định 155/2020" ≠ "156/2020"); thực thể đánh số không hợp nhất mờ ("Điều 7" và "Điều 17" không được so); khác nhau ở từ phủ định ("**chưa** xác định" / "**đã** xác định") thì hạ xuống chờ duyệt.

```cypher
// 09_inference.cypher (INFER_ENTITY_RESOLUTION, rút gọn)
WITH rule, pol, a, b, ea, eb,
     CASE WHEN a.f = b.f THEN 1.0
          WHEN a.nums <> b.nums THEN 0.0                                   // khác số
          ELSE round(CASE WHEN chars > jaccard THEN chars ELSE jaccard END, 4) END AS score
WITH rule, pol, ea, eb, a, b, score,
     CASE WHEN score <= rule.low THEN 0.0 WHEN score >= rule.high THEN 1.0
          ELSE round((score - rule.low) / (rule.high - rule.low), 4) END AS mu    // μ(s)
WHERE mu > 0
WITH rule, ea, eb, score, mu,
     any(t IN [x IN a.toks WHERE NOT x IN b.toks] + [x IN b.toks WHERE NOT x IN a.toks]
         WHERE t IN pol.words) AS polarity                                       // phủ định
```

| Quan hệ | $s$ | $\mu$ | Thực thể A | Thực thể B |
| :--- | ---: | ---: | :--- | :--- |
| `SAME_AS` | 0,954 | 1 | Vẫn điều lệ, cổ phần, các loại chứng khoán khác | Vôn điều lệ, cô phân, các loại chứng khoán khác |
| `SAME_AS` | 0,924 | 1 | Ngưửi nhụ trách quản trị Công ty và Thư ký Công ty | Người phụ trách quản trị Công ty và Thư ký Công ty |
| `POSSIBLY_SAME_AS` | 0,934 | 1 → chờ duyệt | Quy trình xử lý vụ việc **chưa** xác định người vi phạm | … **đã** xác định … |
| `POSSIBLY_SAME_AS` | 0,877 | 0,83 | Bộ luật Lao động | Luật Lao Động |
| `POSSIBLY_SAME_AS` | 0,821 | 0,44 | Quyền và nghĩa vụ của HĐQT | Quyền và nghĩa vụ của thành viên HĐQT |

*Bảng 4.15. Ví dụ hợp nhất mờ (đo 22/11, trước bước sửa dấu; sau khi sửa dấu nhiều cặp OCR trở thành cùng một tên).*

Mọi cặp `SAME_AS` đều đúng khi kiểm tra bằng mắt; vùng giữa có cả cặp nên gộp lẫn cặp nên bác bỏ, nên được giao cho người duyệt. Quyết định thủ công lưu với `method = 'manual'` và không bao giờ bị máy ghi đè.

![Hợp nhất mờ trong Neo4j Browser](assets/neo4j/neo4j_hop_nhat_mo.png)

*Hình 4.19. Mười lăm cạnh `SAME_AS` và `POSSIBLY_SAME_AS` với độ giống và mức thuộc.*

![Hợp nhất thực thể nối các nguồn](assets/neo4j/neo4j_g7_hop_nhat_thuc_the.png)

*Hình 4.20. Thực thể đã hợp nhất (SAME_AS, POSSIBLY_SAME_AS) cùng chunk và tài liệu nguồn: 93 nút, 133 cạnh.*

### 4.7.6. Mâu thuẫn dữ kiện

Kho có mười ba con số khác nhau về **vốn điều lệ**. `extract_claims` tìm câu chứa tên thuộc tính (khớp không dấu), lấy số tiền đứng sau trong 160 ký tự, tạo nút `Claim` nối về đoạn nguồn bằng `ASSERTS`. Nếu cùng đoạn có số cổ phần và mệnh giá thì kiểm tra *vốn = số cổ phần × mệnh giá*; phép kiểm tra bắt được một lỗi OCR thật ở phụ lục lần 5.1 (số cổ phần bị đọc sai chữ số đầu, cờ `lech_so_co_phan_x_menh_gia`). Các khẳng định được xếp theo năm luật R1–R5 bằng phép so sánh thứ tự từ điển; lý do loại là luật quyết định đầu tiên:

```cypher
// 09_inference.cypher (INFER_CONFLICTS)
MATCH (r:Rule {kind: 'conflict'}) WITH r ORDER BY r.priority
WITH collect(r) AS rules
MATCH (x:Claim)
WITH rules, x, [r IN rules | coalesce(x[r.property], '')] AS rank
ORDER BY x.attribute, rank DESC, x.claim_id
WITH rules, x.attribute AS attribute, collect(x) AS ranked
WITH rules, ranked, head(ranked) AS winner
UNWIND ranked AS x
WITH winner, x, head([r IN rules WHERE r.decisive
       AND coalesce(winner[r.property], '') > coalesce(x[r.property], '')]) AS decided_by
SET x.status = CASE WHEN x.value = winner.value THEN 'accepted'
                    WHEN decided_by IS NULL THEN 'unresolved' ELSE 'superseded' END
WITH winner, x, decided_by WHERE x.value <> winner.value
MERGE (x)-[c:CONFLICTS_WITH]->(winner)
SET c.reason = coalesce(decided_by.id, 'khong_phan_dinh_duoc')
```

| Ngày hiệu lực | Nguồn | Vốn điều lệ (đồng) | Trạng thái | Luật |
| :--- | :--- | ---: | :--- | :--- |
| (không có) | Trang web "Giới thiệu chung" | 28.500.000.000 | superseded | R2 |
| 12/06/2012 | Phụ lục lần 1.2 | 5.025.000.000.000 | superseded | R2 |
| 27/06/2014 | Phụ lục lần 6 | 5.313.263.220.000 | superseded | R2 |
| 28/08/2019 | Phụ lục lần 8.1 | 7.229.246.040.000 | superseded | R2 |
| 05/09/2024 | Phụ lục lần 5.1 | 7.355.531.790.000 | superseded | R2 (cờ lệch) |
| 2025 | Điều lệ 2025 | 10.623.648.220.000 | superseded | R1 |
| **2026** | **Điều lệ 2026** | **13.074.049.490.000** | **accepted** | |

*Bảng 4.16. Một phần các khẳng định về vốn điều lệ và kết quả (đủ 14 khẳng định ở Hình 4.21).*

Giá trị được chọn kiểm tra chéo được: Điều lệ 2026 (trang 8) ghi 1.307.404.949 cổ phần × 10.000 đồng = 13.074.049.490.000 đồng. Dãy giá trị tăng đều theo ngày hiệu lực là bằng chứng độc lập rằng quy tắc ngày hiệu lực đúng. Vì lý do loại là `id` của một nút `Rule`, KB tự giải thích kết luận (Hình 4.22); câu "Vốn điều lệ hiện nay là bao nhiêu?" được tác tử trả lời từ `Claim` đã chấp nhận, kèm trích dẫn và các giá trị cũ (Chương 5).

![Mâu thuẫn vốn điều lệ trong Neo4j Browser](assets/neo4j/neo4j_von_dieu_le.png)

*Hình 4.21. Các khẳng định về vốn điều lệ: nguồn, ngày hiệu lực, giá trị, trạng thái, độ tin cậy và luật đã quyết định.*

![Vì sao các giá trị vốn điều lệ bị loại](assets/neo4j/neo4j_vi_sao_bi_loai.png)

*Hình 4.22. Giải thích kết luận: mỗi giá trị vốn điều lệ bị loại, nguồn, giá trị được chọn và luật đã loại nó.*

![Mâu thuẫn vốn điều lệ dạng đồ thị](assets/neo4j/neo4j_g6_khang_dinh_von.png)

*Hình 4.23. Khẳng định vốn điều lệ: Claim, chunk, tài liệu và cạnh CONFLICTS_WITH: 41 nút, 41 cạnh.*

## 4.8. Luồng RAG kết nối KB và mã nguồn tương ứng

![RAG kết nối KB: IN và OUT](assets/vp/H4_7_rag_noi_kb.png)

*Hình 4.24. Biểu đồ tuần tự RAG nối KB: truy xuất vector và đồ thị, trộn RRF, chấm lại, cổng bằng chứng.*

| Bước | Vị trí trong mã | Việc làm |
| ---: | :--- | :--- |
| 1 | `app/config.py` | Đọc `NEO4J_URI` (`bolt://neo4j:7687`), `NEO4J_USER`, `NEO4J_PASSWORD` (hoặc Docker secret) |
| 2 | `knowledge_graph/service.py` (`get_store`) | Tạo một `Neo4jStore` dùng chung, nạp lược đồ, bản thể, luật |
| 3 | `knowledge_graph/store.py` (`Neo4jStore._run`) | Mở driver Bolt; mọi truy vấn chạy trong một giao dịch |
| 4 | `knowledge_graph/schema.py` | Ánh xạ tên truy vấn sang câu Cypher đọc từ tệp `.cypher` |
| 5 | `rag_service.py` (`RAGService.retrieve_hits`) | Gọi Qdrant và đồ thị song song, trộn RRF, chấm lại |

*Bảng 4.17. Chuỗi kết nối từ cấu hình đến truy vấn Cypher.*

```python
# rag_service.py (retrieve_hits, rút gọn)
vector_hits = self.retriever.search(query=cleaned_query, top_k=candidate_k, document_id=document_id,
                                    query_vector=query_vector, allowed_roles=allowed_roles,
                                    domains=domains, authorities=authorities)
graph_hits = graph_search(cleaned_query, limit=max(settings.GRAPH_SEARCH_LIMIT, top_k * 4),
                          document_id=document_id, query_vector=query_vector,
                          seed_chunk_ids=[h["chunk_id"] for h in vector_hits[: settings.GRAPH_EXPAND_SEEDS]],
                          allowed_roles=allowed_roles, domains=domains, authorities=authorities)
hits = self._fuse_hits(vector_hits, graph_hits, graph_weight=graph_weight)   # RRF
head = reranker.rerank(cleaned_query, hits[: settings.RERANK_CANDIDATES])    # cross-encoder
```

`graph_search` gom tên thực thể từ bốn nguồn (bản thể, tên thực thể có trong KB, thực thể gần nghĩa theo vector, tên đồng nghĩa `SAME_AS`) rồi gọi `GRAPH_CANDIDATES`; truy vấn này áp dụng mọi kết quả xử lý tích hợp ngay trong điều kiện lọc:

```cypher
// 05_retrieval.cypher (GRAPH_CANDIDATES, rút gọn)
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

Mỗi trích dẫn mang `source_type` và `source_uri`: tài liệu upload mở bằng trình xem PDF có tô vàng, trang web KB2 mở bằng liên kết gốc, PDF của KB1 hiện tên tệp. Khi Neo4j không chạy hoặc câu hỏi không có thực thể, `graph_search` trả rỗng và RAG chạy bằng vector. Đoạn từ đồ thị phải qua cùng cổng bằng chứng như đoạn từ vector.

**Truy vết một câu hỏi.** `scripts/23_trace_question.py` chạy câu hỏi qua đúng các đối tượng của API với vai trò `EMPLOYEE` và ghi mọi truy vấn Cypher, tham số, hàng trả về (`data/eval/results/trace/trace_question.md`). Với câu "Ngày 10/6/2015 công ty đổi tên thành gì?" (đáp án chỉ có trên một trang KB2): luật `R7_mac_dinh_vector` → Qdrant không có đoạn qua cổng → `R8_thu_lai_mo_rong` → `GRAPH_CANDIDATES` với thực thể ngày `10/6/2015` trả 12 đoạn, đầu là trang "Giới thiệu chung" → trộn RRF (đoạn đúng hạng 61/72) → `select_evidence` giữ đoạn này vì khớp đúng mốc → `R2_tra_loi_xong`; câu trả lời "Ngày 10/6/2015, công ty đổi tên thành 'Công ty Cổ phần Hàng tiêu dùng Masan' [1]". Đóng góp của đồ thị ở câu này là **đưa đoạn đúng vào tập ứng viên**, không phải thứ hạng.

![Dạng KB output một trang](assets/vp/H4_6_kb_output_mot_trang.png)

*Hình 4.25. Bản ghi KB của một tài liệu dạng đối tượng: KnowledgeBase → Document → Chunk → Entity và các quan hệ.*

Bản ghi này là hợp đồng dữ liệu giữa tầng nạp và tầng RAG: mọi trường cho trích dẫn (`page_start`, `page_end`, `section_path`, `source_uri`) và kiểm soát chất lượng (`content_hash`, `version`, `is_current`, `confidence`) nằm trong cùng một bản ghi.

## 4.9. Cập nhật KB

| Tình huống | Phát hiện | Hành động | Mã nguồn |
| :--- | :--- | :--- | :--- |
| Nguồn mới | Không có `Document` hiện hành cùng `source_uri` | Ghi mới | `pipeline.apply_record` |
| Không đổi | Cùng `source_uri`, cùng `content_hash` | Bỏ qua | `plan_update` |
| Bị sửa | Cùng `source_uri`, khác `content_hash` | Bản cũ `is_current=false`; bản mới `version+1`, `NEW_VERSION_OF` | `SUPERSEDE_DOCUMENT`, `LINK_VERSION` |
| Bị xóa | Có trong KB, không còn trong nguồn | `is_current=false`, giữ lịch sử | `RETIRE_MISSING` |
| Bộ trích xuất đổi | Người vận hành chạy lại | Dựng lại thực thể và cạnh từ đoạn đã lưu, không OCR lại | `13_reindex_graph_entities.py` |
| Bản thể hoặc luật đổi | Sửa `00_ontology.cypher`, `08_rules.cypher` | Nạp lại trong một giao dịch khi khởi động; chạy lại suy diễn | `seed_knowledge`, `maintain` |
| Văn bản đã lưu cần sửa | Ví dụ sửa dấu sau OCR | Sửa `text` tại chỗ, giữ `chunk_id`, lưu bản gốc `text_raw`, nhúng lại đoạn đổi | `29_fix_ocr_text.py` |

*Bảng 4.18. Cơ chế cập nhật KB.*

Hash tính trên **văn bản đã trích**, nên quét lại một PDF mà nội dung không đổi không tạo phiên bản mới. Mỗi lần nạp ghi một nút `IngestRun` (thêm, bỏ qua, phiên bản mới, bị loại, lỗi). Bốn tình huống đầu đã chạy thật bằng `scripts/19_demo_kb_update.py` trên kho thử `KB_DEMO`: nạp phụ lục lần 2 → `insert`; nạp lại → `skip`; thay bằng phụ lục lần 5.1 → `new_version` (v2 hiện hành, cạnh v2 → v1, truy vấn "Vốn điều lệ" chỉ trả đoạn của v2); xóa tệp và chạy `--prune` → v2 bị loại, lịch sử còn nguyên; bốn nút `IngestRun` ghi đúng (1,0,0,0), (0,1,0,0), (0,0,1,0), (0,0,0,1).

## 4.10. Đánh giá cơ sở tri thức

KB là cấu trúc dữ liệu nên được đánh giá theo sáu nhóm, tính bằng truy vấn trong `06_quality.cypher` hoặc nhãn thủ công:

| Nhóm | Chỉ số | Kết quả |
| :--- | :--- | :--- |
| Quy mô | Số nút, cạnh theo nhãn | 2.723 nút, 10.188 cạnh (Bảng 4.7) |
| Độ phủ | Tỷ lệ đoạn có ít nhất một thực thể | KB1 81,7%, upload 84,4%, web 54,8% (đo 22/11) |
| Toàn vẹn | Đoạn mồ côi, tài liệu rỗng, dẫn chiếu chéo tài liệu, bản cũ vẫn hiện hành | Đều bằng 0 |
| Nhất quán | Bản trùng; cặp hợp nhất / chờ duyệt; dữ kiện chấp nhận / thay thế / chưa phân định | 7; 6 / 6; 18 / 12 / 0 |
| Độ chính xác | Precision trích xuất theo phương pháp | 0,976 (Bảng 4.14) |
| Hữu ích | Tỷ lệ trả lời đúng có và không có KB | Bảng 4.20 |

*Bảng 4.19. Khung và kết quả đánh giá KB (28/11/2026 trừ khi ghi khác).*

**Ablation có/không có KB trên 100 câu.** Bộ `eval_questions_kb.json` gồm 26 câu gốc và 74 câu sinh từ cấu trúc KB, đoạn đúng biết ngay khi sinh: 30 câu điều khoản của tài liệu upload, 20 câu điều khoản của PDF KB1 (chỉ có trong Neo4j), 15 câu mốc thời gian trên web KB2, 2 câu thuộc tính đơn trị, 15 câu ngoài phạm vi phải từ chối. Chạy không LLM để chỉ so truy xuất và chính sách bằng chứng (`scripts/25_eval_by_group.py`):

| Nhóm câu hỏi | Số câu | Không KB (`flat_rag`) | Chỉ KB (`graph_rag`) | Lai (`hybrid_rag`) | Tác tử |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 26 câu gốc (có đáp án) | 18 | 0,78 / 72% | 0,67 / 39% | 0,89 / 39% | 0,83 / **78%** |
| Điều khoản, tài liệu upload | 30 | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% |
| Điều khoản, PDF của KB1 | 20 | 0,00 / 0% | 1,00 / 100% | 1,00 / 100% | 1,00 / 100% |
| Mốc thời gian, web KB2 | 15 | 0,00 / 0% | 0,93 / 100% | 0,93 / 100% | 0,93 / 100% |
| Thuộc tính một giá trị | 2 | 0,50 / 50% | 1,00 / 50% | 0,50 / 50% | 0,00 / **100%** |
| Ngoài phạm vi (phải từ chối) | 15 | – / 87% | – / 87% | – / 87% | – / 80% |
| **Toàn bộ** | **100** | 0,53 / 57% | 0,92 / 86% | 0,95 / 86% | 0,93 / **93%** |

*Bảng 4.20. Ablation có/không có KB (28/11/2026). Mỗi ô: Recall@5 / tỷ lệ đạt; đạt là trích dẫn đúng đoạn và đủ dữ kiện, hoặc từ chối đúng câu ngoài phạm vi.*

- **KB quyết định ở tri thức chỉ có trong KB:** không có KB, 35 câu về PDF KB1 và web KB2 đều trượt; có KB, cả ba cấu hình dùng đồ thị đều đạt 100%. So với lần đo 23/11 (KB1 70%, KB2 0%), mức tăng đến từ chỉ mục toàn văn gấp dấu và chỉ mục vector trên chính các đoạn trong Neo4j, giúp tìm được đoạn không có thực thể nào khớp.
- **Tác tử tốt nhất toàn cục (93%)** vì chọn chiến lược theo câu hỏi: đọc thẳng dữ kiện đã phân định cho hai câu thuộc tính (cấu hình truy xuất văn bản chỉ đạt một câu).
- **Còn lại:** 3/15 câu ngoài phạm vi vẫn được trả lời từ đoạn gần chủ đề (từ chối đúng 80%); trong các tab hẹp tỷ lệ này là 100% (Chương 6).

Hạn chế: nhãn do nhóm tự gán, chưa có người gán thứ hai; 74 câu sinh theo mẫu dễ hơn câu tự nhiên; chưa đo độ bao phủ (recall) của trích xuất; bản upload cũ (Điều lệ 2021) chưa bị bản KB1 mới hơn thay thế vì luật chuỗi phiên bản chỉ xét nguồn `pdf` và `web`.

## 4.11. KẾT LUẬN

- **T1:** pipeline sáu tầng biến PDF quét và văn bản pháp quy thành đoạn có đường dẫn mục và trang; phân đoạn theo cấu trúc không trộn điều khoản (0% so với 32% khi cắt cố định).
- **T2:** KB là một cơ sở dữ liệu Neo4j ba tầng (dữ liệu, bản thể, luật), viết bằng Cypher trong 10 tệp `.cypher`; lưu ở volume `neo4j_data`, dựng lại được chỉ bằng `cypher-shell`.
- **T3, T4:** KB khai thác từ 35 PDF, 10 trang web và tài liệu upload; trùng lặp, phiên bản, song ngữ, nhiễu OCR, không chắc chắn, mờ và mâu thuẫn đều được xử lý bằng luật trong KB, mỗi kết luận ghi lại luật đã đưa ra nó.
- **T5:** RAG nối KB qua chuỗi `get_store` → `Neo4jStore` → truy vấn có tên; truy xuất lai cộng cổng bằng chứng đưa tỷ lệ đạt từ 57% (không KB) lên 93% (tác tử) trên 100 câu.
- **T6:** cập nhật theo hash nội dung với các tình huống thêm, sửa, xóa, trích xuất lại, sửa văn bản tại chỗ — đã chạy thật trên Neo4j.
- **T7:** mọi chỉ số toàn vẹn bằng 0, precision trích xuất 0,976.

Chương 5 trình bày cách tác tử khai thác KB và cách các module được nối với nhau bằng mã nguồn.

<!-- PAGEBREAK -->
