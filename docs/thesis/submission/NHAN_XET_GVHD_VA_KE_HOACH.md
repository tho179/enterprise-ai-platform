# Nhận xét của GVHD về bản Chương 2–5 và kế hoạch khắc phục

Ngày: 19/11/2026. Bản được nhận xét: `DO_AN_IN_CHUONG_2_5` (nộp 17/11/2026).

## 0. Nhận xét của thầy

- KB mà để dạng `.py` → **4đ**. Phải chuyển sang Cypher.
- Biểu đồ thiết kế layer không có chi tiết.
- Kết luận: **3,5đ**.
- Không thấy phân tích hợp thiết kế, KB (ghi là "LB") lưu ở đâu, RAG connect chỉ ra code → **4đ**.

Nguyên nhân chung: tài liệu mô tả "cái gì" kỹ, nhưng **tri thức, thiết kế và kết nối nằm trong mã Python** chứ không được thể hiện thành mô hình.

Ghi chú: "LB lưu ở đâu" được hiểu là gõ nhầm "KB lưu ở đâu" (K và L cạnh nhau trên bàn phím). Nếu thầy muốn hỏi về Load Balancer, xem mục 4d.

---

## 1. "KB để dạng .py" (4đ): lỗi nặng nhất

### Hiện trạng

Đã có 7 tệp `.cypher`, nhưng chúng chỉ **ghi dữ liệu**. **Tri thức** (luật, bản thể, ngưỡng) và **suy diễn** vẫn nằm trong Python:

| Tri thức | Đang nằm ở |
| :--- | :--- |
| Bản thể: chức danh, chủ đề, đồng nghĩa Anh–Việt | Từ điển `ROLE_ALIASES`, `TOPIC_ALIASES`, `ENGLISH_ALIASES` trong `ai-service/app/knowledge_graph/extract.py` (dòng 60–129) |
| Thuộc tính đơn trị (vốn điều lệ, mệnh giá) | `SINGLE_VALUED` trong `consistency.py` (dòng 143) |
| Độ tin cậy nguồn (pdf 1.0, web 0.6) | `SOURCE_TRUST` trong `extract.py` (dòng 434) |
| Luật giải quyết mâu thuẫn R1–R5 | Hàm `_priority` trong `consistency.py` (dòng 224) |
| Hợp nhất thực thể mờ, phát hiện trùng lặp | `resolve.py`, `find_duplicates`. Cypher chỉ ghi kết quả đã tính sẵn (`WRITE_CONFLICTS`, `WRITE_DUPLICATES`) |
| Luật tác tử R1–R9 | Các `lambda` trong `ai-service/app/agent/rules.py` |

Chương 4 có 18 khối code Python và chỉ 13 khối Cypher. Phần "hợp nhất mờ" và "song ngữ" được minh họa bằng Python.

### Vì sao bị trừ điểm

Môn KB yêu cầu tri thức được **biểu diễn** trong hệ quản trị tri thức và **suy diễn** bằng ngôn ngữ truy vấn của hệ đó. Hiện tại nếu xóa các tệp `.py` thì KB mất toàn bộ luật. Neo4j mới làm kho lưu, chưa phải cơ sở tri thức.

### Phương án

Chuyển tri thức thành node/cạnh và suy diễn thành Cypher. Python chỉ còn làm OCR, regex và I/O.

1. **`00_ontology.cypher`** (mới), là dữ liệu thuần Cypher:
   ```cypher
   MERGE (t:EntityType {name:'chuc_danh'})
   MERGE (e:Entity {name:'Hội đồng Quản trị'})-[:INSTANCE_OF]->(t)
   MERGE (:Alias {text:'HĐQT'})-[:ALIAS_OF]->(e)
   MERGE (:Alias {text:'Board of Directors', lang:'en'})-[:ALIAS_OF]->(e)
   MERGE (:Attribute {name:'Vốn điều lệ', single_valued:true, kind:'money'})
   MERGE (:SourceType {name:'web', trust:0.6})
   ```
   Sau đó `extract.py` đọc alias từ Neo4j (`MATCH (a:Alias)-[:ALIAS_OF]->(e)`), không dùng dict nữa.
2. **Luật thành node:** `(:Rule {id:'R2_hieu_luc_moi_hon', priority:2, kind:'conflict'})`. Giải quyết mâu thuẫn bằng **một truy vấn Cypher**: sắp các `Claim` của cùng `Attribute` theo `d.is_current`, `d.effective_date`, `st.trust`, `c.confidence`, đặt `status` và tạo `CONFLICTS_WITH {rule: r.id}`.
3. **Hợp nhất thực thể bằng Cypher:** dùng `db.index.vector.queryNodes` (đã có chỉ mục 384 chiều) cộng `apoc.text.sorensenDiceSimilarity` (thêm plugin APOC vào `docker-compose.yml`). Hàm thuộc mờ low/high viết bằng `CASE`.
4. **Luật tác tử thành node:** `(:AgentRule {name, priority, action, needs_attribute, needs_article, ...})`. Bước chọn luật trở thành truy vấn `MATCH (r:AgentRule) WHERE ... ORDER BY r.priority LIMIT 1`, với tham số là quan sát của câu hỏi.
5. **Sản phẩm nộp:** xuất toàn bộ KB thành `kb_export.cypher` (`apoc.export.cypher.all`). Chỉ cần chạy `cypher-shell -f` là dựng lại được KB mà không cần Python.
6. **Viết lại Chương 4:** mỗi mục (hợp nhất, mâu thuẫn, phiên bản, song ngữ) minh họa bằng Cypher kèm ảnh kết quả trên Neo4j Browser. Python đưa xuống phụ lục.

---

## 2. "Biểu đồ thiết kế layer không có chi tiết"

### Hiện trạng

- `assets/vp/H2_13_lop_thiet_ke_backend.png`: 20 hộp tên lớp nối bằng nét đứt. Không có thuộc tính, phương thức, stereotype hay ranh giới tầng; không có Entity/DTO.
- `assets/vp/TK_goi.png`: các gói rỗng.
- **ai-service, nơi chứa toàn bộ RAG, KB và tác tử, không có biểu đồ lớp nào.** Mục 2.10 chỉ ghi "được trình bày ở Chương 3, 4, 5".

### Phương án (vẽ bằng Visual Paradigm theo quy trình XML hiện có)

- **Biểu đồ kiến trúc phân tầng**: Presentation → Application/Service → Domain → Infrastructure/Data access. Mỗi tầng ghi tên lớp thật của cả backend và ai-service.
- **Biểu đồ lớp chi tiết theo từng tầng**, có thuộc tính, phương thức và stereotype `«RestController»`, `«Service»`, `«Repository»`, `«Entity»`, `«DTO»`:
  - Backend: tách theo module Document, AI Gateway, Auth/User.
  - ai-service: `ChatRouter` → `RuleBasedAgent` → `RetrieveTool`/`KBAttributeTool` → `RAGService` → `Retriever`/`QdrantService`/`Neo4jStore`/`RerankerService`/`LLMClient`.
- **Bảng tầng → lớp → phương thức chính → phụ thuộc được phép**, kèm quy tắc "tầng trên chỉ gọi tầng dưới".

---

## 3. "Không thấy phân tích hợp thiết kế"

### Hiện trạng

Chương 2 đi thẳng từ use case và kịch bản sang biểu đồ tuần tự và lớp cài đặt. Không có mô hình lớp phân tích, không có bảng truy vết, không có lý do chọn thiết kế. Người đọc không thấy thiết kế sinh ra từ phân tích như thế nào.

### Phương án

- **Biểu đồ lớp phân tích BCE** (Boundary – Control – Entity) cho từng use case chính (Hỏi đáp, Nạp tài liệu, Quản trị KB). Chỉ gồm khái niệm, chưa có công nghệ.
- **Ma trận truy vết**: Use case → lớp phân tích → lớp thiết kế → API → bảng PostgreSQL / node Neo4j.
- **Mục quyết định thiết kế**: với mỗi quyết định (microservice, polyglot persistence, KB trên Neo4j, tác tử luật) nêu phương án thay thế, tiêu chí và lý do chọn.

---

## 4. "KB lưu ở đâu" và "RAG connect chỉ ra code" (4đ)

### 4a. KB lưu ở đâu

Tài liệu chỉ ghi "Neo4j". Thực tế KB đang nằm ở ba nơi:

- Dữ liệu nằm trong Neo4j, database `neo4j`, volume `neo4j_data`.
- KB1, KB2 và KB không phải ba CSDL riêng mà là ba node `KnowledgeBase` trong cùng một DB.
- Luật và bản thể nằm trong file `.py`.

**Phương án:** thêm mục riêng **"Lưu trữ KB"**, gồm:

- Sơ đồ đi từ artifact KB, qua database Neo4j và volume, xuống đĩa.
- Giải thích cách phân vùng logic KB1/KB2/KB bằng node `KnowledgeBase`.
- Vị trí tệp nguồn, tệp `.cypher` và bản export, cùng cách sao lưu và khôi phục.

Sau khi làm xong mục 1, câu trả lời gọn lại: **toàn bộ KB nằm trong Neo4j**.

### 4b. Lỗi thực chất: KB1/KB2 không được RAG của người dùng dùng

API chat mặc định `CHAT_GRAPH_SOURCE_TYPE="upload"` (`ai-service/app/config.py`, dòng 131). Vì vậy **KB1 (35 PDF) và KB2 (10 trang web) mà Chương 4 xây dựng không được RAG của người dùng sử dụng**; chỉ script đánh giá mới dùng chúng. Mục 5.4 có nhắc điều này nhưng đi ngược với thông điệp "RAG nối KB".

**Phương án:**

- Nạp 35 PDF qua backend để trích dẫn mở được, **hoặc**
- Cho phép trích dẫn dạng link với `source_type=web/pdf` (dùng `source_uri`), rồi bỏ bộ lọc `upload`.

### 4c. RAG connect: chỉ ra code

Code ở mục 4.16.2 và 5.3 đều "rút gọn" và dừng ở lời gọi hàm Python. Phần còn thiếu là **điểm kết nối thật**:

- Chuỗi env `NEO4J_URI` → `GraphDatabase.driver` (`knowledge_graph/store.py`, dòng 14) → `Neo4jStore.query` → truy vấn `GRAPH_CANDIDATES` (`cypher/05_retrieval.cypher`, dòng 15).
- Sau đó `_fuse_hits` trộn RRF → context của prompt.

**Phương án:**

- Viết mục **"Truy vết một câu hỏi"**: một câu hỏi thật → tham số Cypher đã gửi → các hàng Neo4j trả về → điểm RRF → đoạn đưa vào LLM → câu trả lời có trích dẫn.
- Code để nguyên văn với số dòng đúng (hiện có chỗ ghi "dòng 98-127" nhưng đã lệch).
- Biểu đồ tuần tự H4_7 ghi tên phương thức thật ở từng thông điệp.

### 4d. Nếu "LB" là Load Balancer

Kiến trúc hiện không có cân bằng tải hay API gateway. Nginx chỉ phục vụ frontend, mỗi dịch vụ chạy một bản sao, và `@Async` chạy trong tiến trình nên không mở rộng ngang được.

**Phương án:** thêm mục giải thích Nginx/Traefik upstream trước backend, `deploy.replicas`, và điều kiện cần có (hàng đợi cho tác vụ nạp, backend không giữ trạng thái).

---

## 5. Các khiếm khuyết khác trong dự án và tài liệu

| # | Vấn đề | Đề xuất |
| :--- | :--- | :--- |
| 1 | Luật R6 (truy xuất lai theo thực thể) tắt mặc định, trọng số đồ thị chỉ 0,2. KB đóng góp ít mà không có số liệu chứng minh | Thêm bảng ablation có/không có KB trên cùng bộ câu hỏi, nêu rõ KB thắng ở loại câu hỏi nào |
| 2 | Bộ đánh giá chỉ có 26 câu | Mở rộng lên ≥ 100 câu, chia theo loại (thuộc tính, dẫn chiếu, phiên bản) |
| 3 | Không có khóa ngoại vật lý, không có hàng đợi, lịch sử chat nằm ở `localStorage` (đã tự nhận ở 2.14) | Làm ít nhất migration Flyway V3 thêm FOREIGN KEY, vì chi phí thấp |
| 4 | `qdrant/qdrant:latest` không cố định phiên bản | Ghim phiên bản cụ thể |
| 5 | Backend chỉ có 3 tệp test | Thêm test cho `DocumentService`, `IngestionService` và phân quyền |
| 6 | Thư mục `submission/` có khoảng 10 bản trùng (`bao_cao_3_chuong`, `in_chuong_3_4`, `do_an_chuong_3_6`…) | Dễ nộp nhầm bản. Chuyển bản cũ vào `archive/`, giữ một nguồn duy nhất |
| 7 | Chương 6 (`chuong_6_ket_qua.md`) chưa có trong bản in | Ghép vào bản in |

---

## 6. Thứ tự thực hiện

1. **Chuyển KB sang Cypher** (mục 1), phần mất điểm nhiều nhất. Ước tính 2–3 ngày: viết ontology và luật dạng node, chuyển suy diễn sang Cypher, xuất `kb_export.cypher`, chạy lại `scripts/18_evaluate_kb.py` để chứng minh kết quả không đổi.
2. **Sửa đường RAG ↔ KB1/KB2** (4b) và viết mục "Truy vết một câu hỏi" (4c).
3. **Vẽ lại biểu đồ phân tầng chi tiết và biểu đồ lớp ai-service** (mục 2), thêm lớp phân tích BCE và ma trận truy vết (mục 3).
4. Viết mục "Lưu trữ KB" và mục cân bằng tải, rồi dựng lại bản in.

## 7. Tiến độ

| Hạng mục | Trạng thái |
| :--- | :--- |
| 1. KB sang Cypher | **Xong (mã, 22/11/2026)**: xem mục 8. Chương 4 chưa viết lại (gộp vào hạng mục 4) |
| 2. RAG ↔ KB1/KB2, truy vết câu hỏi | **Xong (mã, 22/11/2026)**: xem mục 9. Mục "Truy vết một câu hỏi" trong luận văn và biểu đồ tuần tự H4_7 gộp vào hạng mục 3–4 |
| 3. Biểu đồ phân tầng, BCE, ma trận truy vết | **Xong (22/11/2026)**: xem mục 10. Mục 2.10 của `chuong_2_thiet_ke.md` đã viết lại; bản in dựng lại ở hạng mục 4 |
| 4. Lưu trữ KB, cân bằng tải, dựng lại bản in | **Xong (23/11/2026)**: xem mục 11. Bản nộp: `DO_AN_IN_CHUONG_2_6.pdf` |
| 5. Container, khóa ngoại, kiểm thử backend, bộ 100 câu và ablation | **Xong (23/11/2026)**: xem mục 12. Còn mở: chuỗi phiên bản upload–KB1, mốc tháng/năm KB2, "Kết luận 3.5đ" |

## 8. Kết quả hạng mục 1: KB đã chuyển sang Cypher (22/11/2026)

Nguyên tắc: **Python đo, Cypher quyết định.** Python chỉ còn OCR, regex và đo văn bản (độ chồng lấp shingle, giá trị số); mọi tri thức và mọi quyết định nằm trong Neo4j.

### Tệp mới

| Tệp | Nội dung |
| :--- | :--- |
| `ai-service/app/knowledge_graph/cypher/00_ontology.cypher` | Bản thể (TBox): `EntityType`, `Concept`, `Alias` (vi / viết tắt / en), `Attribute` đơn trị, `SourceType {trust}`, `ExtractionMethod {confidence}`, `Lexicon`; cạnh `Entity-[:REALIZES]->Concept` |
| `.../cypher/08_rules.cypher` | Luật dạng node: `Rule` R1–R5 (mâu thuẫn), hợp nhất mờ, trùng lặp, chuỗi phiên bản, độ tin cậy dữ kiện; `AgentRule` R1–R9 (điều kiện là thuộc tính node) |
| `.../cypher/09_inference.cypher` | Suy diễn bằng Cypher + APOC: `INFER_DUPLICATES`, `INFER_SERIES`, `INFER_ENTITY_RESOLUTION`, `INFER_CLAIM_FEATURES`, `INFER_CONFLICTS`, `SELECT_AGENT_RULE` |
| `ai-service/data/kb/kb_export.cypher` | Toàn bộ KB (2.205 node, 8.632 quan hệ), sinh bằng `scripts/22_export_kb.py` |

### Tri thức đã rời khỏi Python

| Trước (Python) | Sau (Neo4j) |
| :--- | :--- |
| `ROLE_ALIASES`, `TOPIC_ALIASES`, `ENGLISH_ALIASES`, `LAW_GAZETTEER` (`extract.py`) | `Concept`, `Alias`, `Concept {gazetteer: true}` |
| `SOURCE_TRUST`, `CONFIDENCE` | `SourceType.trust`, `ExtractionMethod.confidence` |
| `SINGLE_VALUED` (`consistency.py`) | `Attribute {single_valued: true}` |
| `_priority`, `_reason`, `resolve_conflicts` | `Rule {kind: 'conflict'}` + `INFER_CONFLICTS` |
| `resolve.py` (cả tệp, đã xóa) | `Rule ER_hop_nhat_mo` + `INFER_ENTITY_RESOLUTION` |
| `find_duplicates`, `find_series` | `INFER_DUPLICATES`, `INFER_SERIES` |
| `RULES` gồm 9 `lambda` (`agent/rules.py`) | `AgentRule` + `SELECT_AGENT_RULE` |

Python đọc bản thể từ Neo4j (`ontology.py`). Khi Neo4j không chạy, nó đọc trực tiếp cùng tệp `00_ontology.cypher` / `08_rules.cypher`, nên vẫn chỉ có một nguồn tri thức. Có kiểm thử bảo đảm hai đường cho kết quả giống nhau.

### Bằng chứng

- **Dựng lại KB không cần Python.** Neo4j trống, chạy `cypher-shell -f kb_export.cypher` rồi `-f 01_schema.cypher`: được đúng 2.205 node và 8.632 quan hệ trong 45 giây; nội dung (bản thể, luật, kết quả suy diễn) trùng khớp KB gốc. Chạy suy diễn chỉ bằng cypher-shell trên KB dựng lại cho cùng kết quả (8 SAME_AS, 7 POSSIBLY_SAME_AS, 19 chấp nhận / 13 bị thay thế).
- **Kết quả không đổi so với bản Python** (cùng dữ liệu, chạy lại `maintain()`): tài liệu trùng 7/7, SIMILAR_TO 10/10, chuỗi phiên bản 2/2, trạng thái 52 tài liệu, 32 dữ kiện (giá trị, trạng thái, độ tin cậy), 13 cạnh mâu thuẫn (kể cả luật được dẫn làm lý do). Độ chính xác trích xuất (`18_evaluate_kb.py`) vẫn 0,915.
- **Khác biệt duy nhất: hợp nhất mờ.** Cypher không có `difflib.SequenceMatcher`, nên độ giống ký tự đổi sang trung bình Dice + Levenshtein (APOC), ngưỡng 0,76 / 0,90. Kết quả: 8 SAME_AS giữ nguyên; cặp chờ duyệt giảm từ 13 xuống 7. Cả 6 cặp bị bỏ đều là hai tiêu đề khác nhau (ví dụ "Mối quan hệ với Ban điều hành" và "Mối quan hệ với Ủy ban Kiểm toán"), tức là bớt 6 báo động giả cho người duyệt.
- **Kiểm thử:** 169/169 qua (trước đó 150). Kiểm thử mới `tests/test_kb_inference.py` chạy truy vấn suy diễn thật trên Neo4j trong một giao dịch được rollback. Có một kiểm thử đổi thứ tự ưu tiên R2/R3 ngay trong KB và thấy kết luận đổi theo, chứng minh luật là dữ liệu chứ không nằm trong mã.

### Truy vấn minh họa cho Chương 4 (Neo4j Browser)

Cuối tệp `07_explore.cypher` có các truy vấn: đồ thị bản thể, bảng luật mâu thuẫn, **"vì sao một giá trị vốn điều lệ bị loại"** (giá trị bị loại, nguồn, giá trị được chọn, luật R1/R2 và lý do), và bảng luật tác tử IF/THEN.

### Còn lại, chuyển sang các hạng mục khác

- Viết lại Chương 4 bằng Cypher kèm ảnh Neo4j Browser (hạng mục 4).
- Phát hiện lại khi chạy thử: tác tử hỏi "vốn điều lệ" vẫn trả `not_found` vì `CHAT_GRAPH_SOURCE_TYPE=upload` lọc mất dữ kiện của KB1. Đây đúng là lỗi 4b, thuộc hạng mục 2.

## 9. Kết quả hạng mục 2: RAG dùng toàn bộ KB (22/11/2026)

### Trước khi sửa: hai chặn khiến KB1/KB2 không tới được người dùng

1. `CHAT_GRAPH_SOURCE_TYPE="upload"`: truy xuất đồ thị chỉ trả đoạn của tài liệu upload.
2. Tài liệu KB1/KB2 có `allowed_roles = null`, nên bộ lọc quyền trong `05_retrieval.cypher` loại chúng với mọi vai trò trừ ADMIN. Lỗi này bị chặn 1 che mất, chỉ lộ ra khi gỡ chặn 1.

Ngoài ra Qdrant chỉ chứa 7 tài liệu upload (321 đoạn). KB1 (35 PDF) và KB2 (10 trang web) chỉ nằm trong Neo4j, nên **đường duy nhất để chúng vào câu trả lời là đồ thị**: luật R3 (thuộc tính), R5 (Điều N) và R8 (thử lại lai).

### Thay đổi

| Tầng | Thay đổi |
| :--- | :--- |
| Bản thể (`00_ontology.cypher`) | `SourceType` có thêm `default_roles` (pdf/web: `['*']`, vì là tài liệu công bố công khai; upload: do backend đặt; unknown: `[]`, chỉ ADMIN) và `citation` (cách mở: `pdf_viewer` / `link` / `file_path`). Quyền đọc là tri thức trong KB, không nằm trong Python |
| Nạp và suy diễn | `UPSERT_DOCUMENT` và `INFER_SOURCE_TRUST` gán `allowed_roles` từ `SourceType`. Tài liệu cũ được gán lại mỗi khi khởi động |
| Truy xuất (`05_retrieval.cypher`) | `GRAPH_CANDIDATES` / `EXPAND_*` trả thêm `source_uri`; `ATTRIBUTE_VALUES` lọc theo vai trò (trước đây công cụ thuộc tính của tác tử không lọc quyền) |
| Cấu hình | `CHAT_GRAPH_SOURCE_TYPE` mặc định rỗng, tức toàn bộ KB. Đặt `upload` để quay lại hành vi cũ |
| Trích dẫn (`CitationItem`) | Thêm `title`, `source_type`, `source_uri`. Ngữ cảnh gửi LLM ghi tên tài liệu ở mỗi đoạn |
| Giao diện | Thẻ trích dẫn ghi nguồn ("Tài liệu nội bộ" / "KB1 · PDF" / "KB2 · Web"). Upload mở PDF tô vàng như cũ; KB2 mở trang web gốc (chỉ chấp nhận `http(s)`); KB1 hiện tên và đường dẫn tệp |

### Bằng chứng (API thật, vai trò EMPLOYEE)

| Câu hỏi | Trước | Sau |
| :--- | :--- | :--- |
| Vốn điều lệ của công ty là bao nhiêu? | R3 `not_found` → vector, không trả lời được giá trị hiện hành | R3 `found`: **13.074.049.490.000 đồng** theo Điều lệ 2026 (KB1), kèm hai giá trị cũ bị thay thế (2025, phụ lục sửa đổi lần 5), cả ba có trích dẫn PDF |
| Ngày 10/6/2015 công ty đổi tên thành gì? | Từ chối (không có trong upload) | R7 bị cổng từ chối → R8 lai → `GRAPH_CANDIDATES` tìm trang "Giới thiệu chung - Masan Consumer" (KB2). Trả lời "Công ty Cổ phần Hàng tiêu dùng Masan", trích dẫn mở được link |
| Hội đồng Quản trị gồm bao nhiêu thành viên? | 03–11 thành viên (upload) | Không đổi |
| Điều 15 của Điều lệ quy định gì? | Điều 15 (upload) | Không đổi; đồ thị nay trả thêm ứng viên từ KB1 |

Kiểm thử:
- **ai-service:** thêm `tests/test_kb_rag_sources.py` (6 ca; tổng ai-service 175/175). Các ca kiểm tra quyền suy từ `SourceType`; EMPLOYEE thấy KB1/KB2 nhưng không thấy upload giới hạn MANAGER; `ATTRIBUTE_VALUES` lọc vai trò; trích dẫn mang nguồn.
- **Frontend:** thêm `CitationList.test.tsx` (4 ca; tổng frontend 30/30).
- Các script đánh giá (`15_run_eval.py`, `18_evaluate_kb.py`) vốn đã chạy với toàn bộ đồ thị và không truyền vai trò, nên số liệu không đổi.

### Truy vết một câu hỏi (mục 4c)

`ai-service/scripts/23_trace_question.py` chạy câu hỏi qua đúng các đối tượng mà API dùng (`chat.get_agent()`). Script bọc `Neo4jStore._run` để ghi lại, không sửa gì. Kết quả ở `ai-service/data/eval/results/trace/trace_question.md` (kèm `.json`) gồm:

- bảng vị trí mã của từng bước, **số dòng đọc từ mã nguồn lúc chạy** nên không lệch như bản cũ: `NEO4J_URI` → `GraphDatabase.driver` → `Neo4jStore._run` → các truy vấn trong `05_retrieval.cypher` → `rrf_fuse` → `_build_context_and_citations`;
- luật tác tử được chọn ở từng bước, kèm truy vấn `SELECT_AGENT_RULE` và tham số;
- mọi truy vấn Cypher theo tên, kèm tham số và các hàng Neo4j trả về;
- hit vector (Qdrant), hit đồ thị (Neo4j), thứ hạng sau RRF;
- đoạn qua cổng bằng chứng, ngữ cảnh đưa vào LLM, câu trả lời và trích dẫn.

Đây là nguyên liệu cho mục "Truy vết một câu hỏi" trong luận văn và cho biểu đồ tuần tự H4_7 với tên phương thức thật.

### Phát hiện từ bản truy vết (nên nêu trung thực trong luận văn)

1. **Đồ thị đóng góp qua cổng bằng chứng, không qua RRF.** Với câu hỏi KB2, đoạn web đứng hạng 61/72 sau RRF, vì `GRAPH_RRF_WEIGHT = 0,2` và các đoạn upload chiếm đầu bảng. Nó vẫn được chọn vì `select_evidence` khớp chính xác "10/6/2015". Điều này khớp với mục 5.1 (cần bảng ablation có/không KB).
2. **Phiên bản upload cũ vẫn được coi là hiện hành.** Rule `VS_chuoi_phien_ban` chỉ xét `pdf`/`web`, nên "Điều lệ công ty - 2021" (upload) không bị Điều lệ 2026 (KB1) thay thế. Hỏi "Điều 15" vẫn trích bản 2021. Có hai cách sửa:
   - đưa `upload` vào chuỗi phiên bản; cần cân nhắc vì Qdrant không biết `is_current`;
   - hoặc ghi rõ phạm vi này trong luận văn.
3. **Thực thể rác do OCR.** `SIMILAR_ENTITIES` trả cả tên thực thể có chuỗi ký tự OCR lỗi (ví dụ "Người đại diện theo ủy quyền š8469…"). Nên lọc thực thể có tỷ lệ ký tự lạ cao khi nạp.
4. LLM trong container đang lỗi kết nối (SSL/mạng), nên câu trả lời trong bản truy vết là bản trích xuất (`*-fallback`). Cần chạy lại script khi có mạng để có câu trả lời sinh bởi LLM.
5. KB1 chưa mở được PDF gốc từ giao diện: tệp nằm trong `ai-service/data/documents`, mà backend không phục vụ tệp này. Muốn mở được cần thêm endpoint đọc tệp qua gateway.

## 10. Kết quả hạng mục 3: phân tích, phân tầng và lớp thiết kế (22/11/2026)

Mục 2.10 của `chuong_2_thiet_ke.md` được viết lại thành **"Từ phân tích đến thiết kế lớp"**, thay hai hình cũ (`H2_13_lop_thiet_ke_backend`, `TK_goi`) và Bảng 2.19 cũ.

| Nhận xét của thầy | Nội dung mới |
| :--- | :--- |
| "Không thấy phân tích hợp thiết kế" | **2.10.1** Ba biểu đồ lớp phân tích BCE (Hình 2.27–2.29) cho Hỏi đáp, Nạp tài liệu, Quản trị KB, vẽ đúng quy tắc robustness. **2.10.4** Ma trận truy vết 13 use case → lớp phân tích → lớp thiết kế → API → bảng PostgreSQL / Qdrant / node và khối Cypher của Neo4j (Bảng 2.20). **2.10.5** Sáu quyết định thiết kế, mỗi quyết định có phương án đã xét, tiêu chí và lý do (Bảng 2.21) |
| "Biểu đồ thiết kế layer không có chi tiết" | **2.10.2** Kiến trúc 5 tầng × 3 dịch vụ với tên lớp thật (Hình 2.30) và bảng tầng → lớp → phương thức → phụ thuộc được phép, nêu cả ngoại lệ (Bảng 2.19). **2.10.3** Sáu biểu đồ lớp chi tiết có ngăn thuộc tính và phương thức, stereotype `«RestController»`, `«Service»`, `«Repository»`, `«Entity»`, `«DTO»`, `«module»`, `«Cypher»`, mỗi lớp đặt trong gói tầng của nó (Hình 2.31–2.36): backend tài liệu, backend nạp tài liệu, AI Gateway, xác thực, ai-service hỏi đáp, ai-service tri thức |

Cách làm:

- **Hình là Visual Paradigm thật.** VP chạy headless trước đây không vẽ được ngăn thuộc tính và phương thức. Sau khi thử, đã tìm ra điều kiện:
  - thành viên phải là model con `composite`;
  - shape của lớp phải có `requestFitSize`.

  Bộ sinh nằm ở `tools/vp_gen/classgen.py`; project là `assets/vp/du_an/EAKWP_lop_phan_tich_thiet_ke.vpp`.
- **Không chép tay thành viên lớp.** `tools/vp_gen/code_model.py` đọc thuộc tính và phương thức từ mã Java (annotation Spring, record DTO, interface Repository) và Python (AST, hàm của module, khối `// :name` của tệp `.cypher`). Nếu chọn một thành viên không có trong mã, bộ sinh báo lỗi. Hình vì vậy luôn khớp mã; khi đổi mã chỉ cần chạy lại `tools/vp_gen/build_tk.py`.
- Đã đối chiếu từng mũi tên phụ thuộc với trường và lời gọi thật trong mã. Ví dụ: `JwtAuthenticationFilter` (không phải `JwtService`) đọc `UserRepository`; `AiRateLimiter` đếm theo cửa sổ 1 phút.
- Đánh lại số trong Chương 2: hình phía sau 2.10 tăng thêm 8 (ERD thành Hình 2.37), bảng phía sau tăng thêm 2. Hiện có 40 hình và 33 bảng, liên tục, không trùng.

Còn lại cho hạng mục 4: dựng lại bản in, ghép Chương 6, viết mục "Lưu trữ KB" và mục cân bằng tải, chụp ảnh Neo4j Browser cho Chương 4.

## 11. Kết quả hạng mục 4: viết lại Chương 4–6 và dựng bản in (23/11/2026)

Bản nộp mới là **`DO_AN_IN_CHUONG_2_6.pdf`**: Chương 2–6, 260 trang, 81 hình, 71 bảng.

| Nhận xét của thầy | Đã sửa ở đâu |
| :--- | :--- |
| "KB mà để dạng .py" | **Chương 4, mục 4.13.4 và 4.14** viết lại. KB có ba tầng (dữ liệu, bản thể, luật) trong một database Neo4j. Mục 4.14.2 trình bày bản thể bằng Cypher, kèm ảnh đồ thị bản thể. Mục 4.14.3 trình bày luật là dữ liệu, kèm ảnh 9 node `Rule`. Mục 4.14.4 trình bày suy diễn bằng truy vấn: bảng truy vấn → luật đọc → kết quả ghi, và hàm `maintain`. Mục 4.15 thay mọi đoạn mã Python cũ (`ENGLISH_ALIASES`, `resolve.py`, luật ưu tiên) bằng Cypher thật, thêm ảnh "vì sao một giá trị bị loại". Mục 4.15.6 cập nhật số liệu hợp nhất mờ (7 cặp chờ duyệt). Phần mở đầu chương bỏ câu "ngoài phạm vi: ontology, luật suy diễn" |
| "LB lưu ở đâu" (KB) | **Mục 4.14.9 Lưu trữ cơ sở tri thức**: bảng thành phần → nơi lưu → cách tạo và khôi phục; lệnh xuất và dựng lại bằng `cypher-shell`, kèm kết quả chạy thử (45 giây, 2.205 nút, 8.632 cạnh) |
| "LB" (nếu là cân bằng tải) | **Mục 5.4.2 Triển khai, mở rộng và cân bằng tải**: hiện trạng một bản sao mỗi dịch vụ; bảng từng dịch vụ có mở rộng ngang được không và điều kiện cần (hàng đợi bền cho `@Async`, kho tệp dùng chung); cấu hình Nginx upstream mẫu |
| "RAG connect chỉ ra code" | **Mục 4.16.2**: chuỗi `NEO4J_URI` → `get_store` → `GraphDatabase.driver` → `Neo4jStore._run` → truy vấn có tên, kèm số dòng đúng. Mã trích nguyên văn có số dòng. **Mục 4.16.3 Truy vết một câu hỏi**: câu hỏi KB2 thật đi qua 9 bước (luật tác tử, Qdrant, 6 truy vấn Cypher, RRF, cổng bằng chứng) |
| (phát sinh từ hạng mục 2) | Chương 5 bỏ câu "API chỉ trích dẫn tài liệu tải lên". Luật tác tử được trình bày là node `AgentRule` cùng truy vấn `SELECT_AGENT_RULE` và ảnh Neo4j. Chương 6 được ghép vào bản in, thêm 2 hình nhân viên hỏi và mở trích dẫn trang web KB2 |

Chi tiết kỹ thuật:

- **Ảnh Neo4j Browser.** Browser đã đổi sang giao diện mới, nên viết script chụp mới `tools/neo4j_capture/capture_kb_v3.cjs`. Ảnh mới gồm: lược đồ 15 nhãn và 20 quan hệ, bản thể, khái niệm và tên gọi, 9 luật, 9 luật tác tử, giải thích mâu thuẫn. Ảnh hợp nhất mờ và vốn điều lệ được chụp lại theo dữ liệu hiện tại.
- **Ảnh giao diện.** Build container frontend thất bại vì `npm ci` không xác thực được chứng chỉ TLS (cùng lỗi mạng với LLM và Hugging Face trong Docker). Lúc đó ảnh được chụp từ Vite dev server trên máy host. Lỗi này đã được sửa ở mục 12, và ảnh Chương 6 đã được chụp lại từ container.
- **Đánh số.** Bảng Chương 4 trước đây bắt đầu từ 4.10 (hở 4.1–4.9 ngay từ bản lần 2), nay đánh lại từ 4.1. Hình và bảng của Chương 2, 4, 5, 6 đều liên tục, không trùng.
- Các bản in cũ (`DO_AN_IN_CHUONG_2_5.*`) được giữ để đối chiếu.


## 12. Kết quả hạng mục 5: container, kiểm thử và đánh giá mở rộng (23/11/2026)

### 12.1. Container chạy được đầy đủ

| Vấn đề | Nguyên nhân | Cách sửa |
| :--- | :--- | :--- |
| Build `frontend` lỗi ở `npm ci`; LLM, Hugging Face và maven không gọi được từ container | Norton Web/Mail Shield chặn TLS và ký lại chứng chỉ bằng CA riêng, container không tin CA đó | Xuất CA gốc ra `certs/extra-ca.pem` (`certs/export_windows_ca.ps1`, tệp bị gitignore). Lúc build: BuildKit secret `extra_ca` (không bắt buộc), cho `npm ci` (`NODE_EXTRA_CA_CERTS`) và maven (`keytool`). Lúc chạy: `ai-service/app/_extra_ca.py` ghép certifi với CA này và đặt `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE`, `CURL_CA_BUNDLE`. Máy không có Norton thì bỏ trống `EXTRA_CA_FILE`, mọi thứ chạy như cũ |
| Container treo ở "health: starting", `docker exec` hết thời gian | Máy host hết RAM; Neo4j không giới hạn pagecache | `NEO4J_server_memory_pagecache_size: 256m` |
| Sau khi backend khởi động lại, giao diện trả 504 | Nginx phân giải tên `backend` một lần lúc khởi động và giữ IP cũ | `frontend/nginx.conf` dùng `resolver 127.0.0.11` và biến trong `proxy_pass`, nên tên được phân giải lại (đã thử: khởi động lại backend, đăng nhập qua cổng 3000 vẫn trả 200) |
| Phiên bản Qdrant trôi theo `latest` | Ảnh không ghim phiên bản | Ghim `qdrant/qdrant:v1.19.2` |

Kết quả: cả 7 dịch vụ ở trạng thái healthy; giao diện trong container là bản mới (có trích dẫn "KB2 · Web"); LLM `gemini-3.5-flash` trả lời từ trong container.

### 12.2. Cơ sở dữ liệu và kiểm thử backend

- **Khóa ngoại.** Flyway `V3__foreign_keys.sql` thêm 5 khóa ngoại giữa `documents`, `document_versions`, `document_chunks`, `ingestion_tasks`, đều `ON DELETE CASCADE`. Trước khi thêm đã kiểm tra: không có bản ghi mồ côi. `users` và `ai_audit_logs` cố ý không nối, để nhật ký vẫn giữ e-mail người gọi sau khi tài khoản bị xóa.
- **Kiểm thử backend.** Thêm 22 kiểm thử, tổng 34/34 đạt:
  - `DocumentServiceTest` (12): tải lên, phiên bản, đặt bản hiện hành, xóa, lọc theo vai trò;
  - `IngestionServiceTest` (5): dự phòng PDFBox, các trạng thái lỗi, lập chỉ mục lại;
  - `SecurityConfigTest` (5): phân quyền theo vai trò đi qua `JwtAuthenticationFilter` thật.

### 12.3. Bản in và bản nháp

Các bản in cũ (`DO_AN_IN_CHUONG_2_5`, `DO_AN_IN_CHUONG_3_4`) và các bản nháp chương được chuyển vào `archive/` (kèm `archive/README.md`). Thư mục nộp chỉ còn một bản in: `DO_AN_IN_CHUONG_2_6`.

### 12.4. Ảnh và truy vết có câu trả lời của LLM

- Ảnh Chương 6 được chụp lại từ container (cổng 3000). Câu trả lời trong ảnh do `gemini-3.5-flash` sinh; câu hỏi thuộc tính vẫn được trả lời thẳng từ KB (`kb-attribute`).
- `23_trace_question.py` chạy lại: câu hỏi KB2 nay có câu trả lời sinh bằng LLM thay cho câu trả lời trích đoạn; mục 4.16.3 đã cập nhật.

### 12.5. Bộ câu hỏi mở rộng và ablation có/không KB

- Bộ câu hỏi mở rộng lên **100 câu** (`ai-service/data/eval/eval_questions_kb.json`, sinh bằng `scripts/24_build_kb_questions.py`). Bộ gồm 26 câu cũ và 74 câu sinh từ cấu trúc KB, chia 6 nhóm: điều khoản upload, điều khoản PDF KB1, mốc thời gian web KB2, thuộc tính, ngoài phạm vi. Đoạn đúng của câu sinh thêm biết được ngay khi sinh, không gán tay.
- `scripts/25_eval_by_group.py` chạy ablation có/không KB, chia theo nhóm. Kết quả ở `data/eval/results/kb_ablation.md`, đưa vào **Bảng 4.24 (mục 4.18.4)** và **mục 5.8.3**:
  - Không KB (`flat_rag`): 0% câu PDF KB1. Có KB: 70%.
  - Tỷ lệ đạt chung: 56% (không KB) lên 66% (tác tử). Từ chối nhầm: 29% xuống 15%.
- Bảng nêu cả chỗ KB làm kết quả tệ hơn:
  - Câu điều khoản upload: 97% xuống 77%. Đoạn upload đúng vẫn đứng hạng 1, nhưng cổng bằng chứng trích dẫn điều cùng tên trong Điều lệ 2026 của KB1. Đây là hạn chế chuỗi phiên bản (mục 4.18.5).
  - Câu mốc tháng/năm trên web KB2: 0%, vì chỉ ngày đầy đủ mới thành thực thể `DATE`.

### 12.6. Giao diện, chuỗi LLM dự phòng và bộ nhớ ai-service

- **Giao diện làm lại.**
  - Một thanh điều hướng duy nhất có chữ, chia nhóm, có số đếm, thay cho thanh icon cộng cột thứ hai lặp lại các mục. Trạng thái dịch vụ AI chuyển xuống chân thanh, thay cho thanh trạng thái kỹ thuật dưới đáy.
  - Chat hiện sẵn cột lịch sử. Nhãn trạng thái tài liệu có màu rõ (sửa trong theme antd).
  - Sửa lỗi Tổng quan báo "Không phản hồi" trong lúc còn đang kiểm tra.
  - Nginx phân giải lại địa chỉ backend sau khi backend khởi động lại (trước đó trả 504).
  - Ảnh Chương 6 đã chụp lại.
- **Chuỗi LLM dự phòng (`LLM_CHAIN`, mục 5.7).** Gói miễn phí của Gemini chỉ cho 20 yêu cầu mỗi ngày cho mỗi model. Chuỗi thử lần lượt 4 model Gemini miễn phí, rồi Groq, OpenRouter, DeepSeek và Claude (Claude qua SDK `anthropic`). Model hết hạn mức được cho nghỉ, model sau trả lời thay. Thêm 10 kiểm thử dùng client giả.
- **Token thật mỗi câu hỏi:** 2 lần gọi, khoảng 790 token vào và 70 token ra. Nạp tài liệu tốn 0 token. Chi phí ước tính theo model ở Bảng 5.11.
- **Bộ nhớ ai-service.** Trước đây ai-service phình tới 5,6 GB, làm Docker treo hai lần. Nguyên nhân là mỗi luồng PyTorch được glibc cấp một vùng nhớ riêng. Đã đặt `MALLOC_ARENA_MAX=2` và giới hạn `mem_limit: 5g`; đo lại, đỉnh còn 1,8 GB qua cả lượt chụp ảnh.

### 12.7. Còn mở

- **Chuỗi phiên bản giữa upload và KB1** (Điều lệ 2021 tải lên chưa bị Điều lệ 2026 thay thế): giữ là hạn chế. Sửa cần thêm trạng thái hiện hành theo KB vào Qdrant; chưa làm.
- **Mốc tháng/năm của KB2** chưa thành thực thể. Hướng sửa ở mục 4.18.4.
- **"Kết luận: 3.5đ"** cần hỏi lại thầy muốn bổ sung gì cho phần kết luận.
