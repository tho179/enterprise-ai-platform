# CHƯƠNG 4. XÂY DỰNG VÀ QUẢN TRỊ CƠ SỞ TRI THỨC ĐỒ THỊ

## 4.1. Vấn đề đặt ra và phạm vi giải quyết

Chương 3 cho hệ thống khả năng biểu diễn văn bản bằng vector. Để hỏi đáp có căn cứ, tri thức trong 35 tệp PDF, 10 trang web và các tài liệu người dùng tải lên còn phải được tổ chức thành một cơ sở tri thức (Knowledge Base, KB) có cấu trúc, truy vết được nguồn và cập nhật được. Khi xây dựng KB, nhóm gặp các vấn đề sau:

| Mã | Vấn đề | Câu hỏi cần trả lời |
| :--- | :--- | :--- |
| T1 | Biến tài liệu thô thành tri thức | PDF quét, OCR lỗi, cấu trúc Chương/Điều/Khoản: làm sao thành các đoạn có ngữ cảnh và trích dẫn được? |
| T2 | Biểu diễn KB | Lưu tri thức dưới dạng nào để vừa tìm theo nghĩa (vector) vừa duyệt theo quan hệ (đồ thị)? Tri thức miền và luật viết ở đâu, KB lưu ở đâu? |
| T3 | Tích hợp nhiều nguồn (KB1 + KB2) | Trùng lặp, nhiều phiên bản, song ngữ Anh–Việt, nhiễu OCR, tên gọi khác nhau, dữ kiện mâu thuẫn được xử lý thế nào? |
| T4 | Không chắc chắn và mờ | Phép trích xuất nào đáng tin hơn? Hai tên gần giống nhau có phải một thực thể? |
| T5 | Nối KB với RAG | Câu hỏi đi qua KB như thế nào, đoạn mã nào thực hiện bước nào? |
| T6 | Cập nhật KB | Khi tài liệu được thêm, sửa, xóa, hoặc khi bộ trích xuất thay đổi thì làm gì? |
| T7 | Đánh giá KB | Mô hình có MRR và Recall@k; KB được đánh giá bằng gì? |

Chương này giải quyết lần lượt: T1 ở các mục 4.2–4.11 (pipeline thu nhận, cấu trúc, phân đoạn, metadata, vector, truy xuất, cổng trả lời); T2 ở mục 4.13–4.14 (đồ thị Neo4j ba tầng: dữ liệu, bản thể, luật; bản thể, luật và suy diễn viết bằng Cypher; nơi lưu KB); T3 và T4 ở mục 4.15; T5 ở mục 4.16; T6 ở mục 4.17; T7 ở mục 4.18. Ngoài phạm vi: trích xuất quan hệ bằng mô hình ngôn ngữ lớn và bộ suy diễn logic mô tả (OWL) đầy đủ. Đồ án dùng trích xuất theo luật có độ tin cậy đo được, còn suy diễn là các truy vấn Cypher đọc luật lưu trong KB.

---

## 4.2. Từ dữ liệu đến tri thức

### 4.2.1. Phân biệt dữ liệu, thông tin và tri thức

Một tài liệu PDF chỉ là **dữ liệu** ở dạng byte. Sau khi bóc tách, ta có **thông tin**: chuỗi ký tự, số trang, tọa độ dòng. Chỉ khi thông tin được tổ chức theo cấu trúc, gắn ngữ nghĩa và liên kết với bối cảnh sử dụng, ta mới có **tri thức**.

Ví dụ:

| Mức | Nội dung |
| :--- | :--- |
| Dữ liệu | Tệp `Dieu_le_cong_ty_2026.pdf`, 15 MB |
| Thông tin | Trang 12 có đoạn “Điều 39. Chủ tịch Hội đồng Quản trị có các quyền...” |
| Tri thức | “Chủ tịch HĐQT có quyền triệu tập họp HĐQT; quyền này thuộc Điều 39, Chương VII, trang 12, phiên bản 2026” |

Sự khác biệt nằm ở **cấu trúc** (điều/chương/trang), **ngữ nghĩa** (quyền hạn là gì), và **truy vết** (thông tin đến từ đâu, phiên bản nào). Một cơ sở tri thức tốt phải trả lời được cả ba.

### 4.2.2. Các lớp biểu diễn tri thức

EAKWP tổ chức tri thức thành năm lớp:

![Các lớp biểu diễn tri thức của EAKWP](assets/vp/H4_1_nam_lop_tri_thuc.png)

*Hình 4.1. Năm lớp biểu diễn tri thức, từ bản gốc đến tri thức thủ tục.*

| Lớp | Tên | Nội dung | Kho lưu |
| :--- | :--- | :--- | :--- |
| L0 | Bản gốc | PDF, hash, phiên bản | Filesystem + PostgreSQL |
| L1 | Cấu trúc | Chương, điều, khoản, trang, thứ tự | `section_path`, `document_sections` (mở rộng) |
| L2 | Ngữ nghĩa | Chunk + embedding 384 chiều | Qdrant + `document_chunks` |
| L3 | Quan hệ | Thực thể, quan hệ, đồ thị | Neo4j (KB1, KB2, KB); RAG đọc qua `graph_search` |
| L4 | Thủ tục | Quy tắc trả lời, trích dẫn, từ chối | RAG service + prompt |

Cách phân lớp này giúp tách biệt trách nhiệm:

- L0–L1 là **nguồn sự thật**; có thể kiểm tra bằng mắt.
- L2 là **chỉ mục**; có thể rebuild.
- L3 là **suy luận**; có thể mở rộng dần.
- L4 là **chính sách**; thay đổi mà không ảnh hưởng dữ liệu.

### 4.2.3. Yêu cầu của một KB doanh nghiệp

| Mã | Yêu cầu | Diễn giải |
| :--- | :--- | :--- |
| KB-01 | Đầy đủ | Không bỏ sót điều khoản do lỗi phân đoạn |
| KB-02 | Truy vết | Mỗi câu trả lời truy ngược được trang, mục, phiên bản |
| KB-03 | Nhất quán phiên bản | Không trộn nội dung của bản cũ và bản mới |
| KB-04 | Truy xuất ngữ nghĩa | Hiểu câu hỏi diễn đạt khác từ trong tài liệu |
| KB-05 | Chịu nhiễu OCR | Không sụp đổ khi tài liệu mất dấu hoặc sai ký tự |
| KB-06 | Chống ảo giác | Không trả lời khi không có căn cứ |
| KB-07 | Có trích dẫn | Mỗi khẳng định gắn với đoạn nguồn |
| KB-08 | Mở rộng | Thêm tài liệu, ngôn ngữ, miền mà không đổi kiến trúc |

Các yêu cầu này định hình toàn bộ pipeline bên dưới.

---

## 4.3. Kiến trúc tổng thể của cơ sở tri thức

### 4.3.1. Sơ đồ pipeline

![Pipeline xây dựng cơ sở tri thức](assets/vp/H4_2_pipeline_xay_kb.png)

*Hình 4.2. Pipeline sáu tầng: thu nhận, phân tích cấu trúc, phân đoạn, làm giàu metadata, nhúng vector, lập chỉ mục.*

Pipeline gồm sáu tầng:

1. **Thu nhận (Acquisition):** đọc PDF, phát hiện scan, OCR nếu cần, chuẩn hóa font.
2. **Phân tích cấu trúc (Structure Analysis):** tách dòng, loại header/footer, nhận diện heading, loại mục lục, xây cây phân cấp.
3. **Phân đoạn (Chunking):** gom theo section, fallback theo đoạn/câu/ký tự.
4. **Làm giàu metadata (Enrichment):** gắn document_id, version_id, trang, section_path, loại tài liệu, ngôn ngữ.
5. **Nhúng vector (Embedding):** mã hóa chunk thành vector 384 chiều, chuẩn hóa văn bản.
6. **Lập chỉ mục (Indexing):** upsert vào Qdrant với point ID xác định, payload metadata.

### 4.3.2. Nguyên tắc thiết kế

1. **Structure-first:** cấu trúc tài liệu được khai thác trước khi cắt chunk. Điều này giữ nguyên ranh giới điều khoản — yếu tố quyết định câu trả lời pháp lý đúng.
2. **Provenance-preserving:** mọi chunk giữ trang bắt đầu/kết thúc, section_path, document_id, version_id. Không có chunk “vô danh”.
3. **Idempotent:** chunk_id và point_id xác định; nạp lại không nhân bản.
4. **Hybrid by design:** không phụ thuộc một tín hiệu. Vector bắt ngữ nghĩa; lexical bắt từ khóa chốt; article boost bắt số điều; cross-encoder bắt tương tác.
5. **Grounding-first:** câu trả lời chỉ được sinh khi có đoạn nguồn vượt qua kiểm tra dạng và ngưỡng tin cậy; nếu không, từ chối.
6. **Separation of concerns:** pipeline xây KB tách khỏi pipeline trả lời; có thể thay mô hình nhúng, reranker, LLM mà không đổi dữ liệu.

### 4.3.3. Hai đường nạp: offline corpus và online upload

Trong mã nguồn hiện tại có hai đường nạp:

| Đường nạp | Thành phần | Đơn vị | Mục đích |
| :--- | :--- | :--- | :--- |
| Offline corpus | Python pipeline (`document_parser` → `adaptive_chunker` → `metadata_enricher` → `embedding` → Qdrant) | Section-aware chunk | Xây corpus thử nghiệm, benchmark, kho tri thức nền |
| Online upload | Spring Boot (`IngestionService` → `PdfProcessor` → AI ingest) | Page-based chunk | Người dùng tải PDF lên, xem highlight, cập nhật phiên bản |

Hai đường dùng chung collection Qdrant và cùng hợp đồng payload (`chunk_id`, `content`, `document_id`, `version_id`, `page_start`, `page_end`, `section_path`). Sự khác biệt nằm ở độ mịn:

- Offline chunk theo **section** (điều/khoản), giữ ngữ nghĩa pháp lý.
- Online chunk theo **trang**, thuận lợi cho việc tô vàng chính xác trên trình xem PDF.

Đây là đánh đổi có chủ đích trong giai đoạn prototype. Hướng hoàn thiện là thống nhất về chunk theo section, đồng thời lưu `highlight_json` theo tọa độ từng từ để vẫn tô vàng được. Chương này mô tả pipeline section-aware vì đây là kiến trúc đích và là cơ sở của corpus 152 chunk dùng trong đánh giá.

---

## 4.4. Tầng thu nhận và chuẩn hóa

### 4.4.1. Phân loại PDF native và PDF scan

Không phải PDF nào cũng chứa text layer. Một tài liệu scan chỉ là ảnh; nếu đọc trực tiếp sẽ nhận chuỗi rỗng. Pipeline kiểm tra:

1. Dùng PyMuPDF (`fitz`) mở tài liệu.
2. Với mỗi trang, lấy `page.get_text("text")`.
3. Nếu tổng số ký tự text quá thấp so với diện tích trang, đánh dấu là trang scan.
4. Trang scan được render ở 300 DPI và đưa qua Tesseract với ngôn ngữ `vie`.

Ngưỡng “quá thấp” cần hiệu chỉnh theo loại tài liệu; trong mã hiện tại dùng heuristic dựa trên độ dài text và số từ. Mục tiêu là không OCR nhầm trang native (làm chậm và mất cấu trúc) và không bỏ sót trang scan.

### 4.4.2. OCR và tọa độ từ

OCR không chỉ trả text. Tesseract trả về **word boxes**: từng từ với tọa độ `(x, y, width, height)` và độ tin cậy. Pipeline chuẩn hóa tọa độ về khoảng `[0,1]` theo chiều rộng/chiều cao trang:

> **Công thức 4.1.** $x' = \frac{x}{W_{page}}$, $y' = \frac{y}{H_{page}}$

Tọa độ tương đối này được lưu trong `highlight_json`. Nhờ đó, frontend có thể tô vàng đúng vị trí trên PDF bất kể độ phân giải hiển thị. Đây là cầu nối giữa **tri thức** (chunk) và **bằng chứng** (vị trí vật lý).

### 4.4.3. Chuẩn hóa font tiếng Việt

Nhiều văn bản cũ dùng font TCVN3/ABC, khi bóc tách bị lẫn ký tự Latin:

- `\xa1` → `Ă`, `\xa2` → `Â`, `\xb5` → `à`, …
- Hoặc chữ “Điều” thành “Diều”, “đ” thành “d”.

Module `font_converter.py` ánh xạ các ký tự TCVN3 sang Unicode. Nếu không chuẩn hóa, embedding và tìm kiếm từ khóa đều sai. Đây là bước “không nhìn thấy” nhưng ảnh hưởng lớn đến chất lượng.

Sau khi chuyển font, văn bản được chuẩn hóa:

- Unicode NFC/NFD thống nhất.
- Xóa ký tự điều khiển.
- Nén khoảng trắng.
- Giữ dấu câu làm ranh giới câu.

### 4.4.4. Vì sao giữ bounding box?

Nếu chỉ lưu text, người dùng không thể kiểm chứng câu trả lời. Giữ bounding box cho phép:

- Mở đúng trang PDF.
- Tô vàng đúng đoạn trích.
- Hiển thị “bằng chứng” trực quan.
- Tính toán lại chunk nếu cần.

Đây là yêu cầu KB-02 (truy vết) và là điểm khác biệt giữa một chatbot “nói theo trí nhớ” và một trợ lý tri thức có căn cứ.

---

## 4.5. Tầng phân tích cấu trúc

### 4.5.1. Loại header/footer bằng tần suất

Header/footer là dòng lặp lại ở đầu/cuối trang: tên công ty, số trang, ngày ban hành, “Mã số: ...”. Nếu giữ lại, chúng sẽ:

- Làm nhiễu embedding (mọi chunk đều giống nhau ở phần đầu).
- Chiếm chỗ trong ngữ cảnh LLM.
- Tạo chunk rác.

Pipeline huấn luyện bộ phát hiện bằng **tần suất lặp**:

1. Với mỗi trang, lấy hai dòng đầu và hai dòng cuối.
2. Đếm số trang mà mỗi dòng xuất hiện.
3. Ngưỡng: `max(2, 15% tổng số trang)`.
4. Dòng nằm trong vùng đầu/cuối và vượt ngưỡng bị loại.

Ngoài ra, các pattern đặc thù như “Mã số:”, “Lần ban hành:”, “Ngày hiệu lực:”, “Số trang:” bị loại nếu ngắn. Quy tắc `^\d+/\d+$` hoặc `^\d+$` loại số trang.

Công thức ngưỡng:

> **Công thức 4.2.** $T = \max\left(2, \lfloor 0.15 \times P \rfloor\right)$

với $P$ là số trang. Với 39 trang, $T = 5$; một dòng phải xuất hiện ít nhất 5 trang mới bị coi là header/footer.

### 4.5.2. Tái tạo dòng bị ngắt

PDF/OCR thường ngắt một câu thành nhiều dòng. Nếu mỗi dòng là một block, heading detection và chunking sẽ sai. `LineReconstructor` gộp dòng khi:

- Dòng trước là số/chữ đơn độc (ví dụ “2.4.” hoặc “Điều 39”) — luôn gộp dòng sau.
- Dòng hiện tại không bắt đầu bằng cấu trúc (chương, điều, mục, số thứ tự, bullet).
- Dòng trước không kết thúc bằng dấu câu (`.`, `:`, `;`, `!`).
- Hoặc dòng hiện tại bắt đầu bằng chữ thường.

Quy tắc này dựa trên quan sát: dòng mới của một đoạn văn thường bắt đầu bằng chữ hoa; dòng nối tiếp thường bắt đầu bằng chữ thường hoặc không có dấu câu kết thúc. Đây là heuristic, không phải parser ngữ pháp, nhưng hiệu quả với văn bản hành chính.

### 4.5.3. Phát hiện rác

`GarbageDetector` gắn cờ (không xóa ngay) khi:

- Có ký tự lặp quá 5 lần: `EEEEEE`, `......`.
- Tỷ lệ ký tự đặc biệt trên tổng ký tự > 40%.

Cờ `is_garbage` được dùng ở tầng chunking để loại bỏ. Việc “gắn cờ thay vì xóa” giúp debug: vẫn có thể xem lại dữ liệu gốc.

### 4.5.4. Nhận diện heading

Heading là neo của toàn bộ cấu trúc. Pipeline dùng regex cho các cấp:

| Loại | Regex | Depth |
| :--- | :--- | :---: |
| PART | `^phần\s+[ivxlcdm\d]+` | 1 |
| CHAPTER | `^chương\s+[ivxlcdm\d]+` | 1 |
| ARTICLE | `^(điều\|diều\|điẽu\|đieu)\s+\d+` | 2 |
| SECTION | `^mục\s+\d+` | 2 |
| NUMBERED | `^[IVXLCDM]+\|\d+(\.\d+)*[\.\:]` | 2+ |

Điểm tin cậy dựa trên độ dài:

> **Công thức 4.3.** $c = 0.5 + 0.5 \times \ell$
>
> **Công thức 4.4.** $\ell = \begin{cases}0.5 & \text{nếu số từ} < 2\\ \max(0, 1 - \frac{\text{số từ}}{30}) & \text{ngược lại}\end{cases}$

Nếu heading là `Điều` và dài hơn 30 từ, $\ell = -1$ (coi là trích dẫn luật, không phải tiêu đề). Chỉ chấp nhận khi $c > 0.6$.

Ví dụ:

- “Điều 39” (2 từ): $\ell = 1 - 2/30 = 0.933$, $c = 0.967$ → heading.
- “Điều 39. Chủ tịch Hội đồng Quản trị có các quyền và nghĩa vụ sau đây:” (14 từ): $\ell = 0.533$, $c = 0.767$ → heading.
- Một câu dài 40 từ bắt đầu bằng “Điều 39”: $\ell = -1$, $c = 0$ → không heading.

Điểm mạnh: đơn giản, nhanh, không cần model. Điểm yếu: bỏ sót heading không theo pattern (ví dụ tiêu đề in hoa không có số) và nhầm câu trích dẫn ngắn. Hướng cải tiến: kết hợp font size/bold từ PDF native, hoặc classifier nhỏ.

### 4.5.5. Loại mục lục

Mục lục là “bẫy” lớn nhất của RAG văn bản pháp lý: nó chứa đầy đủ tên chương/điều nhưng không chứa nội dung. Nếu đưa vào KB, câu hỏi “Điều 39 quy định gì?” có thể trả về dòng mục lục “Điều 39 ... 12” thay vì nội dung.

Pipeline phát hiện mục lục bằng:

- Dấu chấm/gạch kéo dài: `....`, `____`, `……`.
- Từ khóa “Mục lục”, “Table of Contents”.
- Trạng thái `in_toc` được giữ cho đến khi gặp heading nội dung thật (Chương/Phần/Điều 1) và dòng đó không có dấu mục lục.

Tất cả node `TOC` bị loại khỏi cây cấu trúc và không vào chunk. Đây là quyết định “loại sớm để bảo vệ RAG” — nếu để lại, mọi bước sau đều bị nhiễu.

### 4.5.6. Cây cấu trúc động

`HierarchyResolver` duyệt danh sách node theo thứ tự và duy trì một **stack đường dẫn**:

```text
current_path = []
for node in nodes:
    if node is TOC: skip
    if node is HEADING:
        current_path = [p for p in current_path if p.depth < node.depth]
        current_path.append((node.depth, node.text))
        node.section_path = [p.text for p in current_path]
    else:
        node.section_path = [p.text for p in current_path]
```

Ví dụ:

| Node | Depth | current_path sau khi xử lý | section_path |
| :--- | :---: | :--- | :--- |
| CHƯƠNG VII | 1 | [(1, “CHƯƠNG VII”)] | [“CHƯƠNG VII”] |
| Điều 39 | 2 | [(1, “CHƯƠNG VII”), (2, “Điều 39”)] | [“CHƯƠNG VII”, “Điều 39”] |
| Điều 40 | 2 | [(1, “CHƯƠNG VII”), (2, “Điều 40”)] | [“CHƯƠNG VII”, “Điều 40”] |
| CHƯƠNG VIII | 1 | [(1, “CHƯƠNG VIII”)] | [“CHƯƠNG VIII”] |

Quy tắc `p.depth < node.depth` đảm bảo khi gặp heading cùng cấp, các mục cũ bị loại; khi gặp heading cấp cao hơn, toàn bộ nhánh cũ bị loại. Độ phức tạp $O(n \cdot d)$ với $d$ là độ sâu tối đa (thường ≤ 4), tương đương $O(n)$.

### 4.5.7. Hạn chế của tầng cấu trúc

- **Không có font/style:** pipeline hiện dùng text thuần, không dùng font size/bold từ PDF native. Heading in hoa không số có thể bị bỏ sót.
- **Heading giả:** câu trích dẫn bắt đầu bằng “Điều X” nhưng không phải tiêu đề có thể bị nhận nhầm; ngưỡng độ dài giảm rủi ro nhưng không loại bỏ hoàn toàn.
- **Bảng biểu:** bảng được coi là text; cấu trúc hàng/cột không được giữ. Với biểu mẫu, cần parser riêng.
- **Đa cột:** PDF hai cột có thể bị đọc xen kẽ; cần phân tích layout nâng cao.

---

## 4.6. Tầng phân đoạn thích ứng

### 4.6.1. Vì sao không dùng fixed-size chunking

Cách phổ biến là cắt văn bản thành các đoạn cố định 1.000–1.500 ký tự với overlap. Cách này:

- Không biết ranh giới điều khoản.
- Cắt giữa câu, giữa khoản, giữa bảng.
- Trộn nội dung của hai điều vào một chunk.
- Tạo chunk bắt đầu bằng đại từ “Điều này...” mà không biết “điều này” là điều nào.

Với văn bản pháp lý, một chunk trộn hai điều có thể khiến LLM trả lời sai điều khoản. Vì vậy, pipeline ưu tiên **cấu trúc** trước, chỉ fallback khi quá dài.

### 4.6.2. Thuật toán bốn mức

`AdaptiveChunker` triển khai bốn mức:

1. **Structure-aware:** gom các node cùng `section_path`. Khi section thay đổi, đóng gói chunk.
2. **Paragraph-aware:** nếu section dài hơn `chunk_size`, cắt theo đoạn văn (`\n\n`).
3. **Sentence-aware:** nếu một đoạn văn dài hơn `chunk_size`, cắt theo câu (`.`, `!`, `?`, `。`, `！`, `？`).
4. **Character-aware:** nếu một câu dài hơn `chunk_size` (hiếm), cắt cứng theo ký tự với overlap.

Mã giả:

```text
for node in nodes:
    if node is TOC or garbage: skip
    if current_group and node.section_path != current_section_path:
        flush(current_group)
    current_group.append(node)
    if length(current_group) >= chunk_size:
        flush(current_group)

flush(current_group)

flush(group):
    text = join(group)
    if length(text) <= chunk_size:
        emit(text, section_path, page_start, page_end)
    else:
        for paragraph in split(text, "\n\n"):
            if length(paragraph) <= chunk_size:
                append to current
            else:
                for sentence in split(paragraph):
                    if length(sentence) <= chunk_size:
                        append
                    else:
                        character_split(sentence, chunk_size, overlap)
```

### 4.6.3. Tham số và lý do

| Tham số | Giá trị | Lý do |
| :--- | ---: | :--- |
| `chunk_size` | 1.200 ký tự | ~300 token, nằm trong giới hạn 512 token của encoder nhỏ; đủ chứa một điều khoản trung bình |
| `chunk_overlap` | 200 ký tự | ~50 token, giữ ngữ cảnh ở ranh giới fallback |
| `min_chunk_size` | 50 ký tự | Loại chunk rác/tiêu đề trống, tránh vector vô nghĩa |

1.200 ký tự không phải con số tùy ý:

- Quá nhỏ (< 500): mất ngữ cảnh, nhiều chunk, tăng chi phí vector.
- Quá lớn (> 2.000): vượt cửa sổ mô hình, pha loãng embedding, giảm precision.
- 1.200 là điểm cân bằng cho văn bản hành chính tiếng Việt, nơi một điều khoản thường 500–1.500 ký tự.

### 4.6.4. Thực nghiệm so sánh với fixed-size

Để chứng minh hiệu quả, nhóm chạy một thực nghiệm trên cùng corpus 152 chunk:

- **Structure-aware:** pipeline hiện tại.
- **Fixed-size 1.200/200:** nối toàn bộ text theo thứ tự, cắt cố định 1.200 ký tự, overlap 200.
- **Fixed-size 1.000/200** và **1.500/200:** kiểm tra độ nhạy.

Tiêu chí:

1. **Tỷ lệ chunk trộn section:** chunk chứa nội dung từ > 1 `section_path`.
2. **Tỷ lệ kết thúc giữa câu:** ký tự cuối không phải dấu kết câu và không phải ranh giới heading.

Kết quả:

| Phương pháp | Số chunk | Chunk trộn section | Kết thúc giữa câu |
| :--- | ---: | ---: | ---: |
| Structure-aware | 152 | **0 (0%)** | 11 (7,2%) |
| Fixed 1.200/200 | 112 | 36 (32,1%) | 110 (98,2%) |
| Fixed 1.000/200 | 140 | 42 (30,0%) | 130 (92,9%) |
| Fixed 1.500/200 | 86 | 35 (40,7%) | 76 (88,4%) |

![So sánh chất lượng phân đoạn](assets/kb_chunking.png)

*Hình 4.3. Structure-aware giữ nguyên ranh giới section; fixed-size cắt giữa câu và trộn điều khoản.*

### 4.6.5. Phân tích kết quả

Kết quả cho thấy một điều quan trọng: **ít chunk hơn không có nghĩa là tốt hơn**.

- Fixed 1.200 tạo 112 chunk, ít hơn 40 chunk so với structure-aware, nhưng 32,1% chunk trộn hai section và 98,2% kết thúc giữa câu. Mỗi chunk “tiết kiệm” được vài trăm ký tự nhưng mất tính toàn vẹn pháp lý.
- Structure-aware tạo 152 chunk, nhiều hơn, nhưng **0% trộn section**. 7,2% kết thúc không phải dấu câu thường là chunk kết thúc bằng số thứ tự hoặc tiêu đề danh sách — chấp nhận được vì chunk kế tiếp bắt đầu cùng section.
- Fixed 1.500 tệ hơn 1.200 về cả hai tiêu chí: chunk dài hơn, trộn nhiều section hơn, và vẫn cắt giữa câu.

Đánh đổi: structure-aware tăng số vector (152 vs 112, +36%), nhưng cải thiện độ tinh khiết của ngữ cảnh. Trong RAG, một chunk nhiễu có thể làm sai toàn bộ câu trả lời; chi phí thêm 36% vector là chấp nhận được.

### 4.6.6. Hạn chế của thực nghiệm

- Chỉ đo trên một tài liệu; cần mở rộng nhiều loại văn bản.
- Tiêu chí “kết thúc giữa câu” là heuristic, không đo trực tiếp chất lượng câu trả lời.
- Chưa đo end-to-end retrieval/answer với fixed-size; đây là hướng tiếp theo.
- Chưa có ablation cho từng mức fallback (paragraph/sentence/character).

---

## 4.7. Tầng làm giàu metadata

### 4.7.1. Mô hình metadata ba nhóm

`MetadataEnricher` gắn metadata theo ba nhóm:

| Nhóm | Trường | Mục đích |
| :--- | :--- | :--- |
| A — Định danh & phả hệ | `document_id`, `version_id`, `page_start`, `page_end`, `section_path`, `section_type`, `chunk_type`, `is_current` | Truy vết, trích dẫn, lọc phiên bản |
| B — RAG | `document_type`, `language`, `char_count`, `token_count` | Lọc, thống kê, chọn ngữ cảnh |
| C — Doanh nghiệp/RBAC | `access_level`, `allowed_roles` | Phân quyền (dự kiến) |

### 4.7.2. Quy ước chunk ID

Offline:

> `DOC-001-CHUNK-0001`

Online:

> `doc-{documentId}-v{version}-c{index}`

Chunk ID cần:

- **Ổn định:** cùng một chunk qua các lần chạy phải cùng ID.
- **Duy nhất:** không trùng giữa tài liệu/phiên bản.
- **Có thể đọc:** nhìn vào biết thuộc tài liệu/phiên bản nào.

Đánh đổi: ID dài tốn dung lượng; nhưng với Qdrant, `chunk_id` là payload, không phải khóa chính, nên không ảnh hưởng nhiều.

### 4.7.3. Chuỗi truy vết

Từ một câu trả lời, có thể truy ngược:

```text
Answer
  → Citation (index, chunk_id, pages, section_path)
    → Qdrant point (payload: document_id, version_id, page_start, page_end)
      → PostgreSQL document_chunks (content, highlight_json)
        → document_versions (file_hash, storage_path)
          → PDF gốc (trang, tọa độ)
```

Đây là **provenance chain** — yếu tố biến một câu trả lời thành bằng chứng. Nếu thiếu bất kỳ mắt xích nào, người dùng không thể kiểm chứng.

### 4.7.4. Metadata chưa được khai thác

Hiện tại:

- `access_level` luôn `null`, `allowed_roles` luôn rỗng.
- `is_current` có trong payload nhưng retriever không lọc.
- `section_type` có thể null.

Đây là các điểm cần hoàn thiện:

1. Gán `access_level` theo tài liệu (public/internal/confidential).
2. Truyền role của người dùng vào filter Qdrant.
3. Lọc `is_current = true` mặc định.
4. Phân loại `section_type` (definition, procedure, policy, penalty).

---

## 4.8. Tầng biểu diễn vector

### 4.8.1. Mô hình nhúng

Mỗi chunk được mã hóa bằng `Multilingual-E5-Small` (384 chiều). Trước khi nhúng, văn bản được chuẩn hóa bằng `fold_text`:

- Chuẩn hóa Unicode NFD, bỏ dấu thanh.
- Chuyển `đ` → `d`.
- Chữ thường, nén khoảng trắng.

Lý do: OCR tiếng Việt thường mất dấu; chuẩn hóa cả query và tài liệu giúp cosine ổn định hơn. Đánh đổi: mất phân biệt một số cặp từ (“mã”/“má”), nhưng trong miền văn bản pháp lý, lợi ích lớn hơn.

### 4.8.2. Batch encoding

`EmbeddingService.embed_documents(texts, batch_size=32)` mã hóa theo batch:

- Giảm overhead gọi model.
- Kiểm soát RAM.
- Có thể chạy song song ở mức pipeline (nhiều worker) nhưng cần giới hạn CPU.

Với 152 chunk, thời gian nhúng khoảng vài giây đến vài chục giây trên CPU. Với 1 triệu chunk, cần pipeline phân tán hoặc GPU.

### 4.8.3. Lưu vector và payload

Qdrant point gồm:

- `id`: UUIDv5 từ `chunk_id`.
- `vector`: mảng 384 float.
- `payload`: metadata + content.

Point ID xác định đảm bảo idempotency. Payload chứa đủ thông tin để trả citation mà không cần join ngay.

### 4.8.4. Toán học tìm kiếm

Cosine:

> **Công thức 4.5.** $\text{cos}(q, d) = \frac{\sum_{i=1}^{384} q_i d_i}{\sqrt{\sum q_i^2}\sqrt{\sum d_i^2}}$

Qdrant dùng HNSW để tìm top-N xấp xỉ. Với 152 point, kết quả gần như chính xác; với hàng triệu point, HNSW đánh đổi một phần recall để giảm latency.

---

## 4.9. Tầng truy xuất lai

### 4.9.1. Vì sao không dùng vector search thuần

Vector search giỏi bắt ngữ nghĩa nhưng có ba điểm yếu trong miền pháp lý:

1. **Số điều không được embedding tốt.** Câu hỏi “Điều 43 quy định gì?” gần như không có tín hiệu ngữ nghĩa; model nhỏ có thể xếp đoạn nói về “quy định” lên trước đoạn thật.
2. **Từ khóa chốt bị chìm.** “mật khẩu”, “cổ tức”, “trẻ em” là các từ hiếm, quyết định đáp án; cosine của model nhỏ có thể làm chúng nằm ngoài top-60.
3. **Nhiễu OCR làm lệch vector.** Mất dấu, sai ký tự khiến embedding của đoạn đúng xa câu hỏi.

Vì vậy, kiến trúc dùng **truy xuất lai nhiều tầng**:

```text
Query
  → Embedding
  → Qdrant top-N (N = min(1000, max(top_k*20, 300)))
  → Dedup
  → Combined score = cosine + 0.9 × lexical + 0.45 × article_match
  → Cross-encoder rerank top-10
  → Answer windows + shape gate
  → IDF/bigram coverage
  → Window rerank
  → Selection + citation
```

![Pipeline truy xuất lai nhiều tầng](assets/vp/H4_4_truy_xuat_lai.png)

*Hình 4.4. Truy xuất lai: vector lo phần ngữ nghĩa, lexical/article boost giữ từ khóa chốt, cross-encoder và shape gate siết precision.*

### 4.9.2. Sinh ứng viên

`VectorRetriever.search` lấy:

> **Công thức 4.6.** $N = \min\left(1000, \max(20 \times k, 300)\right)$

với $k$ là số kết quả mong muốn. Với $k=3$, $N=300$; với $k=50$, $N=1000$. Lý do lấy dư:

- Cosine của model nhỏ có thể xếp đoạn đúng ngoài top-$k$.
- Bước rerank phía sau mới là nơi quyết định.
- Chi phí lấy 300 thay vì 30 không lớn với kho nhỏ.

### 4.9.3. Khử trùng lặp

Khóa dedup:

> **Công thức 4.7.** $\text{key} = (\text{page\_start}, \text{content})$

Nếu hai point có cùng trang bắt đầu và cùng nội dung (do overlap hoặc hai phiên bản), chỉ giữ point đầu. Cách này rẻ và xử lý được triệu chứng “top-5 toàn cùng một đoạn”. Hạn chế: hai đoạn khác nhau có thể cùng trang và cùng nội dung rất ngắn; hiếm.

### 4.9.4. Điểm lexical

Lexical score đo tỷ lệ token của query xuất hiện trong chunk:

> **Công thức 4.8.** $\text{lex}(q, d) = \frac{|\{t \in T(q) : t \in T(d)\}|}{|T(q)|}$

Trong đó $T(\cdot)$ là tập token duy nhất sau `fold_text`, chỉ giữ token dài ≥ 2 ký tự. Đây là **coverage**, không phải TF-IDF; nó thưởng cho chunk chứa nhiều từ khóa của câu hỏi, nhưng không phạt chunk dài.

Ví dụ:

- Query: “thời giờ làm việc của người lao động”
- Tokens: `{thoi, gio, lam, viec, cua, nguoi, lao, dong}` (sau khi bỏ stopwords? Trong retriever, `_tokens` không loại stopwords, chỉ loại token <2 ký tự; vì vậy “cua” vẫn được tính. Đây là điểm có thể cải tiến.)
- Chunk chứa 6/8 token → lex = 0.75.

### 4.9.5. Article boost

Nếu query chứa “Điều N” và chunk chứa “Điều N”, cộng thêm 0.45:

> **Công thức 4.9.** $\text{combined} = \cos(q,d) + 0.9 \times \text{lex}(q,d) + 0.45 \times \mathbb{1}[\text{article}(q,d)]$

Hệ số 0.9 và 0.45 được chọn thực nghiệm:

- 0.9 đủ để lexical lật thứ hạng khi cosine chênh lệch nhỏ, nhưng không át hoàn toàn ngữ nghĩa.
- 0.45 đủ để chunk đúng “Điều 43” vượt lên khi cosine của nó rất thấp (câu hỏi số điều gần như không có tín hiệu ngữ nghĩa).

Đây là **hybrid ở mức chunk**, trước khi rerank. Nó rẻ (chỉ cộng số) và giải quyết đúng điểm yếu của embedding nhỏ.

### 4.9.6. Cross-encoder rerank

Sau khi sắp xếp theo combined, lấy 10 ứng viên đầu và chấm lại bằng cross-encoder:

> **Công thức 4.10.** $s_{rerank}(q,d) = \text{CrossEncoder}(q, d[:800])$

Kết quả được sắp xếp lại theo `rerank_score`. Điểm combined vẫn được giữ trong `score` để dùng cho ngưỡng và chọn ứng viên.

Lưu ý: cross-encoder ở đây chấm **cả chunk** (tối đa 800 ký tự). Ở tầng sau, `RAGService` chấm lại **cửa sổ câu** (1–4 câu) để tránh nhiễu từ các phần không liên quan trong chunk dài. Đây là hai tầng rerank có mục đích khác nhau:

- Tầng 1: chọn chunk liên quan.
- Tầng 2: chọn câu trả lời trong chunk.

### 4.9.7. Ví dụ tính điểm

Giả sử query “Điều 43 quy định gì về cổ tức?”:

- Qdrant trả về chunk A (chứa “Điều 43. Trả cổ tức...”) với cosine 0.72.
- Lexical = 4/6 = 0.667.
- Article match = 1.
- Combined = 0.72 + 0.9×0.667 + 0.45 = 1.77.

Chunk B (nói chung về “quy định”, không có Điều 43) cosine 0.78, lexical 0.5, article 0:

- Combined = 0.78 + 0.45 = 1.23.

Nhờ article boost và lexical, chunk đúng vượt lên dù cosine thấp hơn. Đây chính là mục tiêu thiết kế.

### 4.9.8. Độ phức tạp và độ trễ

- Embedding query: $O(d \cdot L)$ với $L$ là độ dài query; thực tế vài ms đến vài chục ms trên CPU.
- Qdrant HNSW: $O(\log N)$ trung bình.
- Lexical: $O(|T(q)| \cdot |T(d)|)$ cho mỗi ứng viên; với 300 ứng viên, vài ms.
- Rerank 10 cặp: $O(10 \cdot L_q \cdot L_d)$; cross-encoder là phần tốn nhất, có thể 50–200 ms trên CPU.
- Tổng: thường dưới 1 giây cho kho nhỏ.

---

## 4.10. Tầng hiểu ý định và trích xuất câu trả lời

### 4.10.1. Vì sao cần answer shape

Một chunk có thể chứa từ khóa của câu hỏi nhưng không trả lời đúng **loại thông tin**. Ví dụ:

- Hỏi “Công ty có bao nhiêu cổ đông?” — chunk nói “cổ đông sở hữu ít nhất 10% có quyền ủy quyền...” có nhiều từ “cổ đông” nhưng không nêu số lượng.
- Hỏi “Nhiệm kỳ HĐQT bao lâu?” — chunk nói “cuộc họp đầu tiên trong bảy ngày” có “nhiệm kỳ” và “bảy ngày” nhưng trả lời sai ý.

`_answer_shape(query, content)` kiểm tra **dạng** câu trả lời. Đây là lớp chặn false-positive rẻ nhưng hiệu quả.

### 4.10.2. Các intent

| Intent | Khi nào | Kiểm tra |
| :--- | :--- | :--- |
| `meeting` | Query có “lần thứ nhất/hai/ba...” | Content phải có đúng ordinal |
| `article` | Query có “Điều N” | Content phải có “Điều N” |
| `ratio` | Query có “tỷ lệ”, “phần trăm”, “%” | Content có % gần anchor (cổ đông, biểu quyết, …) |
| `count` | Query có “bao nhiêu” + thực thể | Số đứng trước thực thể hoặc “số lượng ... là N” |
| `time` | Query có “bao lâu”, “khi nào”, “thời hạn” | Số + đơn vị thời gian gần anchor, hoặc “vô thời hạn” |
| `yesno` | Query có “có ... không”, “có phải”, “bắt buộc” | Động từ/trạng thái gần thực thể |
| `who` | Query có “ai”, “người nào” | Vai trò gần hành động (ký, quyết định, bổ nhiệm) |
| `default` | Câu hỏi mở | Độ phủ token ≥ 0.3 và có ít nhất một từ dài ≥ 4 ký tự |

Các intent đặc biệt:

- **`ratio` với nghị quyết ĐHĐCĐ:** phải lấy tỷ lệ thông thường (50%/65%), không lấy ngoại lệ “100% ngay cả khi trình tự vi phạm” hoặc tỷ lệ đề cử ứng viên.
- **`time` với “thời hạn hoạt động”:** phải là “vô thời hạn” hoặc số năm/tháng, không phải mọi câu có chữ “thời hạn”.
- **`count` với “cuộc họp”:** phải có “ít nhất/mỗi quý/mỗi năm” gần “họp”.
- **`yesno` với “kiểm toán”:** phải có “phải/bắt buộc kiểm toán”, không phải “thành viên Ủy ban Kiểm toán phải có kiến thức...”.

### 4.10.3. Cửa sổ câu trả lời

Một chunk 1.200 ký tự có thể chứa nhiều quy định. Chấm cả chunk làm câu đúng bị pha loãng. `_answer_windows` sinh các cửa sổ 1–4 câu:

> **Công thức 4.11.** $W = \{s_i \oplus s_{i+1} \oplus ... \oplus s_j : 1 \le j-i+1 \le 4, |W| \le 800\}$

Trong đó $s_i$ là câu thứ $i$ sau khi tách theo `.`, `!`, `?`, `;`, `:`. Mỗi cửa sổ được kiểm tra shape và độ phủ.

Ngoài ra, `_list_windows` sinh cửa sổ bắt đầu tại tiêu đề danh sách (ví dụ “QUY TRÌNH ĐÁNH GIÁ NHÀ CUNG CẤP”) để câu trả lời không chỉ trúng mục cuối.

### 4.10.4. Độ phủ có trọng số IDF

Không phải từ nào cũng quan trọng. “công ty”, “quy định” xuất hiện khắp nơi; “mật khẩu”, “cổ tức” hiếm và quyết định. Pipeline tính IDF thô trên tập ứng viên:

> **Công thức 4.12.** $w(t) = \log\left(\frac{N+1}{df(t)+1}\right) + 1$

với $N$ là số ứng viên, $df(t)$ là số ứng viên chứa $t$. Độ phủ có trọng số:

> **Công thức 4.13.** $\text{cov}_w(q, W) = \frac{\sum_{t \in T(q) \cap T(W)} w(t)}{\sum_{t \in T(q)} w(t)}$

Tương tự cho bigram:

> **Công thức 4.14.** $\text{cov}_{bigram}(q, W) = \frac{\sum_{b \in B(q) \cap B(W)} w(b)}{\sum_{b \in B(q)} w(b)}$

Bigram giúp phân biệt “thời giờ” với “thời hạn”, “cổ tức” với “cổ phần”. Đây là tín hiệu quan trọng trong tiếng Việt, nơi nhiều cụm hai âm tiết mang nghĩa khác hẳn từng từ.

### 4.10.5. Điểm trước rerank

> **Công thức 4.15.** $s_{pre} = 0.6 \times \text{cov}_w + 0.4 \times \text{cov}_{bigram} + 0.15 \times \min(\text{combined}, 1.2) + 0.10 \times \mathbb{1}[\text{shape} \ne \text{default}] + 0.20 \times \mathbb{1}[\text{list}]$

Ý nghĩa:

- 0.6/0.4: ưu tiên độ phủ từ và cụm từ.
- 0.15: tín hiệu vector/lexical, đã được chuẩn hóa.
- 0.10: thưởng cho câu trả lời đúng dạng (số, thời gian, có/không).
- 0.20: thưởng cho cửa sổ danh sách.

Mỗi chunk giữ tối đa 2 cửa sổ tốt nhất, cộng thêm cửa sổ danh sách. Sau đó lấy top 40 + tối đa 10 cửa sổ danh sách để rerank.

### 4.10.6. Điểm cuối và chọn lọc

Với câu hỏi có dạng rõ ràng (`intent != default`), điểm cuối là **rerank score**:

> **Công thức 4.16.** $s_{final} = s_{rerank}$

Với câu hỏi mở (`default`), cộng thêm tín hiệu cụm từ và vị trí:

> **Công thức 4.17.** $s_{final} = s_{rerank} + 1.2 \times \text{cov}_{bigram} + 0.4 \times \text{cov}_w + 1.5 \times \mathbb{1}[\text{list}] + 1.5 \times \mathbb{1}[\text{heading}]$

Trong đó `heading` = cửa sổ bắt đầu bằng “Điều/Chương/Mục + số”. Lý do: câu trả lời pháp lý thường bắt đầu bằng tiêu đề điều; ưu tiên cửa sổ này giúp citation đẹp và đúng ngữ cảnh.

Chọn lọc:

1. Nếu intent `default` và điểm tốt nhất < **-6.0** → không có ứng viên (từ chối).
2. Giới hạn số đoạn theo intent:

| Intent | Số đoạn tối đa |
| :--- | ---: |
| meeting, article, count, yesno, who | 1 |
| time, ratio | 2 |
| default | min(top_k, 3) |

3. “quyền hạn” → 1; “hoãn”/“thời hạn hoạt động” → 1.
4. Biên chọn: 2.5 cho default, 2.0 cho intent khác. Chỉ lấy các ứng viên có điểm ≥ best - margin.
5. Dedup theo `chunk_id`.

### 4.10.7. Ngưỡng và căn cứ thực nghiệm

Mã nguồn ghi nhận:

- Câu hỏi ngoài phạm vi có cosine 0.28–0.42; câu hỏi khớp thật thấp nhất ~0.53. Ngưỡng tham chiếu 0.5.
- Cross-encoder: câu hợp lệ -1.06..+9.86; câu ngoài phạm vi -1.68..-6.86. Ngưỡng -1.5 trong config; luồng `ask` dùng -6.0 cho câu mở.

Tuy nhiên, luồng hiện tại **không lọc cosine trước** (min_score=0.0) vì một đoạn đúng có thể chỉ đạt 0.24 nhưng khớp chính xác “cổ tức”. Thay vào đó:

- Lọc ứng viên yếu: `hit_score < 0.25` và không có article match → bỏ.
- Kiểm tra hình dạng câu trả lời.
- Kiểm tra độ phủ.
- Dùng rerank gate -6.0 cho câu mở.

Đây là triết lý **“recall trước, precision sau”**: lấy rộng ở tầng vector, siết ở tầng shape/rerank. Nếu lọc cosine sớm, đoạn đúng có cosine thấp sẽ mất trước khi có cơ hội được rerank.

### 4.10.8. Ví dụ: câu hỏi số lượng

Query: “Công ty có bao nhiêu thành viên Hội đồng Quản trị?”

1. Retrieval trả về nhiều chunk có “Hội đồng Quản trị”.
2. `_answer_shape` xác định `count`, yêu cầu số đứng trước “thành viên” hoặc “số lượng ... là N”.
3. Chunk đúng: “Hội đồng Quản trị có từ 03 đến 11 thành viên.” → count.
4. Chunk sai: “Cổ đông sở hữu ít nhất 10% ... có thể ủy quyền tối đa 03 Người đại diện.” → không có “thành viên” sau số → loại.
5. Cửa sổ đúng được chọn, citation trỏ đến điều khoản tương ứng.

Đây là ví dụ cho thấy **shape gate** giải quyết lỗi “đúng từ khóa, sai loại thông tin” mà vector search không giải quyết được.

---

## 4.11. Tầng sinh câu trả lời và trích dẫn

### 4.11.1. Prompt chống ảo giác

System prompt quy định:

1. Chỉ trả lời dựa trên ngữ cảnh được cung cấp.
2. Nếu không đủ thông tin, trả lời “chưa tìm thấy”.
3. Mọi khẳng định phải gắn nhãn `[1]`, `[2]` tương ứng đoạn nguồn.
4. Trình bày ngắn gọn, tiếng Việt chuẩn mực.

Prompt không đủ để chống ảo giác; nó chỉ là lớp cuối. Các lớp trước (retrieval gate, shape, rerank, extractive fallback) mới là yếu tố quyết định.

### 4.11.2. Định dạng ngữ cảnh

Mỗi đoạn trong context:

```text
[1] Vị trí: Trang 12 → 13 | Phả hệ: CHƯƠNG VII > Điều 39
Nội dung: ...
```

`Vị trí` giúp LLM biết trang; `Phả hệ` giúp biết điều/chương. Nếu section_path rỗng, dùng “Văn bản chung”.

### 4.11.3. Citation object

Mỗi citation gồm:

| Trường | Ý nghĩa |
| :--- | :--- |
| `index` | Số thứ tự [1], [2] |
| `chunk_id` | Mã chunk |
| `score` | Điểm chọn |
| `document_id` | Tài liệu |
| `section_path` | Đường dẫn mục |
| `pages` | “Trang X” hoặc “Trang X → Y” |
| `snippet` | Trích đoạn tối đa 500 ký tự |

Snippet được cắt tại khoảng trắng gần 500 ký tự nhất, thêm “…” để không cắt giữa từ.

### 4.11.4. Extractive fallback

Nếu không có LLM hoặc LLM lỗi:

- Nếu không có hit/citation → trả lời từ chối.
- Nếu có → trả về các đoạn trích tốt nhất, mỗi đoạn kèm vị trí và citation.

Ví dụ:

```text
Theo quy định tại **Trang 12** [1]:

> Điều 39. Chủ tịch Hội đồng Quản trị có các quyền...

*(Thông tin được trích xuất trực tiếp từ tài liệu đã lập chỉ mục)*
```

Fallback đảm bảo hệ thống vẫn hữu ích khi chưa cấu hình API key hoặc mất mạng. Nó cũng là “chốt an toàn” chống ảo giác: không có LLM thì không thể bịa.

### 4.11.5. Từ chối khi không đủ căn cứ

Điều kiện từ chối:

- Không có ứng viên sau shape/coverage.
- Câu mở có điểm < -6.0.
- Từ dài nhất của query không xuất hiện trong bất kỳ ứng viên nào (ví dụ “pizza”) → loại tất cả.
- Không có citation sau khi chọn.

Câu trả lời từ chối:

> “Dựa trên các tài liệu nội bộ hiện tại, tôi chưa tìm thấy thông tin phù hợp với câu hỏi này.”

Đây là hành vi đúng: thà từ chối còn hơn trả lời sai trong miền pháp lý.

---

## 4.12. Đánh giá truy xuất trên kho vector

### 4.12.1. Thống kê corpus

| Chỉ số | Giá trị |
| :--- | ---: |
| Tài liệu | Điều lệ Công ty (39 trang) |
| Số chunk | 152 |
| Tổng ký tự | 111.241 |
| Trung bình | 731,8 ký tự |
| Trung vị | 795 |
| Ngắn nhất | 52 |
| Dài nhất | 1.353 |
| Số section path | 33 |
| Khoảng trang | 4–40 |

Phân bố section path cho thấy chunk tập trung ở các chương lớn:

| Số chunk | Section path |
| ---: | :--- |
| 22 | CHƯƠNG VI CỔ ĐÔNG VÀ ĐẠI HỘI ĐỒNG CỔ ĐÔNG > Điều 39... |
| 21 | CHƯƠNG VII HỘI ĐỒNG QUẢN TRỊ... > Điều 39... |
| 16 | CHƯƠNG VI CỔ ĐÔNG VÀ ĐẠI HỘI ĐỒNG CỔ ĐÔNG |
| 15 | CHƯƠNG VI ... > C. Tạo điều kiện cho Cổ đông... |
| 11 | CHƯƠNG VII HỘI ĐỒNG QUẢN TRỊ... |

Điều này phản ánh đặc điểm văn bản: các chương về cổ đông và HĐQT dài, nhiều điều khoản; các chương khác ngắn hơn.

### 4.12.2. Kết quả truy xuất

Từ chương Học sâu:

| Mô hình | Recall@1 | Recall@3 | MRR |
| :--- | ---: | ---: | ---: |
| E5-Small | 80% | **100%** | **0,90** |
| Vietnamese-Bi-Encoder | 80% | 80% | 0,80 |
| MiniLM | 60% | 80% | 0,6667 |

Với 5 câu hỏi, E5 đưa đáp án vào top-3 cho cả 5. Đây là mức tối thiểu để RAG hoạt động: nếu đáp án ngoài top-3, LLM không có cơ hội thấy nó.

### 4.12.3. Kiểm thử answer gate

Bộ 15 test trong `tests/test_answer_gate.py` bao phủ:

- Từ chối khi không có hit.
- Trích xuất bắt đầu đúng câu, giữ tiêu đề điều, nối dòng OCR, dừng trước chương mới.
- Count: từ chối quyền cổ đông, chấp nhận số thành viên HĐQT.
- Time: chấp nhận nhiệm kỳ, từ chối thời hạn họp; chấp nhận thời gian hoãn đúng.
- Meeting: từ chối lần thứ hai khi hỏi lần thứ ba.
- Yes/no: từ chối kiểm toán ủy ban, chấp nhận bắt buộc kiểm toán; chấp nhận cho vay có phê duyệt.
- Who: chấp nhận Tổng Giám đốc ký hợp đồng.
- Default: từ chối câu ngoài phạm vi (“pizza”).

Các test này là **hồi quy logic**, không phải đánh giá end-to-end. Chúng đảm bảo các quy tắc shape không bị vô hiệu khi sửa code.

### 4.12.4. Phân tích lỗi

| Nhóm lỗi | Ví dụ | Nguyên nhân | Giảm thiểu |
| :--- | :--- | :--- | :--- |
| OCR mất dấu | “Điều” → “Diều” | Scan chất lượng thấp | Font converter, fold_text, regex biến thể |
| Section path sai | Điều 39 nằm dưới Chương VI thay vì VII | Heading detection nhầm | Cải thiện heading, kiểm tra thủ công |
| Trộn phiên bản | Hai bản cùng tài liệu | Chưa xóa vector cũ kịp | Dedup, filter is_current, alias |
| Cắt giữa câu | Chunk kết thúc “...trừ trường hợp” | Fallback character | Tăng chunk_size, ưu tiên sentence |
| Cosine nhiễu | Đoạn “quy định chung” điểm cao | Model nhỏ | Lexical, article boost, rerank |
| Intent sai | Hỏi “bao nhiêu” nhưng trả lời quyền | Shape gate chưa phủ | Bổ sung pattern, test |
| Cửa sổ cắt mất ngoại lệ | Chỉ lấy câu đầu | Max 4 câu/800 ký tự | Tăng cửa sổ, lấy câu sau |
| LLM bịa | Số liệu không có trong context | Prompt yếu | Temperature 0.2, extractive fallback, citation check |

### 4.12.5. Hạn chế của đánh giá

- **Mẫu nhỏ:** 5 câu hỏi, một tài liệu; chưa đủ kết luận thống kê.
- **Chưa có RAGAS/faithfulness:** chưa đo mức độ trung thành của câu trả lời với ngữ cảnh.
- **Chưa có người dùng thật:** chưa đo mức hài lòng, thời gian tiết kiệm.
- **Chưa có multi-hop:** câu hỏi cần tổng hợp nhiều điều khoản chưa được đánh giá.
- **Chưa có đánh giá đa ngôn ngữ:** corpus chỉ tiếng Việt.

---

## 4.13. Đồ thị tri thức Neo4j: KB1, KB2 và KB hợp nhất

### 4.13.1. Vì sao cần đồ thị tri thức

Kho vector trả lời tốt câu hỏi "đoạn nào nói về X". Nó yếu ở bốn loại yêu cầu mà văn bản quản trị doanh nghiệp đặt ra:

- **Quan hệ giữa điều khoản:** "Điều 27 dẫn chiếu những điều nào?"
- **Thực thể xuyên tài liệu:** "Những tài liệu nào quy định về Ủy ban Kiểm toán?"
- **Lịch sử và phiên bản:** "Vốn điều lệ thay đổi qua những lần sửa đổi nào, giá trị hiện hành là bao nhiêu?"
- **Nguồn gốc và độ tin cậy:** "Thông tin này đến từ văn bản chính thức hay trang web công khai, có mâu thuẫn với nguồn khác không?"

Đồ thị tri thức (Knowledge Graph, KG) biểu diễn thực thể và quan hệ một cách tường minh, nên trả lời được bốn loại yêu cầu trên bằng cách duyệt đường đi [Neo4j, *How to Build a Knowledge Graph*]. Trong EAKWP, đồ thị không thay thế kho vector mà là đường truy xuất thứ hai: vector tìm đoạn văn giống câu hỏi, đồ thị tìm đoạn văn có cùng thực thể, cùng quan hệ, và biết đoạn nào còn hiệu lực.

### 4.13.2. Kiến trúc KB1, KB2 và KB hợp nhất

Tri thức được chia thành hai kho nguồn và một kho hợp nhất:

- **KB1, kho tài liệu nghiệp vụ:** 35 tệp PDF (Điều lệ, phụ lục sửa đổi, quy chế, quy trình, chính sách nhân sự), nạp offline bằng script.
- **KB2, kho nguồn công khai:** 10 trang web chính thức của doanh nghiệp, nạp offline bằng script.
- **Tài liệu upload:** 7 tài liệu người dùng tải lên qua giao diện, đồng bộ trực tiếp vào KB khi nạp (mục 5.3.3).
- **KB, kho hợp nhất:** gom tất cả tài liệu trên dưới một nút `KnowledgeBase`. KB không sao chép dữ liệu, chỉ thêm cạnh thành viên `HAS_DOCUMENT`.

![Kiến trúc KB1, KB2 và KB hợp nhất](assets/vp/H4_2_kien_truc_kb.png)

*Hình 4.5. Hai đường nạp PDF/link vào KB1/KB2, tài liệu upload đồng bộ vào KB; KB1, KB2 gộp thành KB và nối vào RAG.*

Toàn cảnh ba kho trong Neo4j cho thấy đúng kiến trúc trên: KB1 giữ 35 tài liệu PDF, KB2 giữ 10 trang web, KB hợp nhất giữ 52 tài liệu (35 + 10 + 7 tài liệu tải lên qua backend). KB1 và KB2 nối vào KB bằng cạnh `MERGED_INTO` do truy vấn `MERGE_KBS` trong `03_merge_and_resolve.cypher` tạo ra.

```cypher
MATCH p=(:KnowledgeBase)-[:HAS_DOCUMENT]->(:Document) RETURN p
UNION
MATCH p=(:KnowledgeBase)-[:MERGED_INTO]->(:KnowledgeBase) RETURN p
```

![Toàn cảnh KB1, KB2 và KB hợp nhất](assets/neo4j/neo4j_g1_kb_toan_canh.png)

*Hình 4.6. Toàn cảnh KB1, KB2 và KB hợp nhất trong Neo4j Browser: 3 nút KnowledgeBase, 52 nút Document, 99 cạnh.*


| Thành phần | Nguồn | Tài liệu | Chunk | Ghi chú |
| :--- | :--- | ---: | ---: | :--- |
| KB1 | PDF nội bộ (395 trang, 112,2 MB) | 35 | 1.313 | Nạp bằng `10_build_neo4j_kb.py --pdf` |
| KB2 | 10 link công khai | 10 | 31 | Nạp bằng `10_build_neo4j_kb.py --links` |
| Upload | Tài liệu người dùng tải lên | 7 | 321 | Đồng bộ qua `POST /api/v1/ingest` |
| **KB** | **Hợp nhất** | **52** | **1.665** | 291 thực thể; đếm bằng `06_quality.cypher` ngày 15/11/2026 |

*Bảng 4.1. Quy mô các kho tri thức trong Neo4j.*

ID của Document, Chunk và Entity được sinh từ **nội dung** (băm SHA-1), không từ thứ tự nạp. Nạp lại cùng tài liệu không tạo node mới, và một tài liệu thuộc cả KB1 lẫn KB vẫn chỉ có một node.

### 4.13.3. Nguồn dữ liệu

#### a) Tổng hợp PDF theo nhóm

| Nhóm | Số tệp | Số trang | Dung lượng | Nội dung chính |
| :--- | ---: | ---: | ---: | :--- |
| Điều lệ công ty | 3 | 121 | 29,05 MB | Điều lệ 2021, 2025, 2026 |
| Phụ lục sửa đổi điều lệ | 22 | 72 | 9,41 MB | Các lần sửa đổi 2012–2024 |
| Nhân sự và lao động | 3 | 53 | 19,32 MB | Chính sách nhân quyền, nội quy, thỏa ước lao động |
| Quy chế và quy trình | 7 | 149 | 49,21 MB | Quản trị công ty, quản trị rủi ro, an ninh thông tin, HĐQT, nhà cung cấp, khiếu nại, xử lý vụ việc |
| **Tổng** | **35** | **395** | **112,2 MB** | |

*Bảng 4.2. Kho PDF của KB1. Danh mục đầy đủ 35 tệp ở Phụ lục và `assets/source_inventory.json`.*

#### b) Mười link của KB2

| # | Nhóm | Link |
| ---: | :--- | :--- |
| 1 | Doanh nghiệp | `masanconsumer.com/ve-masan-consumer/gioi-thieu-chung/` |
| 2 | Quản trị | `masanconsumer.com/quan-he-co-dong/gioi-thieu/` |
| 3 | Quản trị | `masanconsumer.com/quan-he-co-dong/cong-bo-thong-tin/thong-tin-cong-bo/` |
| 4 | Quản trị | `masanconsumer.com/quan-he-co-dong/bao-cao-thuong-nien/` |
| 5 | Quản trị | `masanconsumer.com/quan-he-co-dong/dai-hoi-dong-co-dong/` |
| 6 | Tài chính | `masanconsumer.com/quan-he-co-dong/thong-tin-tai-chinh/` |
| 7 | Tài liệu | `masanconsumer.com/tai-lieu-doanh-nghiep/` |
| 8 | Bền vững | `masanconsumer.com/phat-trien-ben-vung/quan-tri/` |
| 9 | Tin tức | `masanconsumer.com/tin-tuc/thong-cao-bao-chi/` |
| 10 | Tài liệu | `masanconsumer.com/tai-lieu/` |

*Bảng 4.3. Nguồn web của KB2 (`ai-service/data/kb_sources/links.json`).*

### 4.13.4. Mô hình đồ thị

Mô hình là **đồ thị thuộc tính có nhãn** (Labeled Property Graph, LPG): node có nhãn và thuộc tính, cạnh có kiểu, hướng và thuộc tính. So với RDF, LPG gắn được thuộc tính lên cạnh, nên lưu được trực tiếp độ tin cậy của một phép trích xuất (`MENTIONS.confidence`) hay luật đã giải quyết một mâu thuẫn (`CONFLICTS_WITH.reason`).

KB gồm ba tầng, cùng nằm trong một cơ sở dữ liệu Neo4j:

- **Tầng dữ liệu (ABox):** tài liệu, đoạn, thực thể, dữ kiện. Được sinh ra khi nạp tài liệu.
- **Tầng bản thể (TBox):** khái niệm, tên gọi khác, lớp thực thể, thuộc tính, loại nguồn, phương pháp trích xuất. Đây là tri thức miền, viết trong `00_ontology.cypher` (mục 4.14.2).
- **Tầng luật:** luật suy diễn (`Rule`) và luật của tác tử (`AgentRule`), viết trong `08_rules.cypher` (mục 4.14.3).

| Tầng | Nhãn node | Thuộc tính chính | Ý nghĩa |
| :--- | :--- | :--- | :--- |
| Dữ liệu | `KnowledgeBase` | `kb_id`, `name`, `updated_at` | KB1, KB2, KB |
| Dữ liệu | `Document` | `doc_id`, `title`, `source_uri`, `source_type`, `content_hash`, `version`, `is_current`, `source_trust`, `allowed_roles`, `effective_date`, `duplicate_of` | Một tệp PDF, một trang web hoặc một tài liệu upload |
| Dữ liệu | `Chunk` | `chunk_id`, `text`, `page_start`, `page_end`, `section_path`, `content_hash` | Đơn vị truy xuất và trích dẫn |
| Dữ liệu | `Entity` | `entity_id`, `name`, `type`, `description`, `embedding` | Điều khoản, chức danh, chủ đề, văn bản pháp luật, mốc thời gian, tiêu đề mục |
| Dữ liệu | `Claim` | `attribute`, `value`, `status`, `confidence`, `flags` | Một dữ kiện số do một đoạn văn khẳng định |
| Dữ liệu | `IngestRun` | `run_id`, `source`, `inserted`, `skipped`, `new_version`, `retired` | Nhật ký một lần cập nhật KB |
| Bản thể | `EntityType` | `name`, `label`, `local` | Lớp thực thể; `local = true` là loại đánh số (Điều N, ngày) không dùng làm cầu nối giữa tài liệu |
| Bản thể | `Concept` | `name`, `type`, `gazetteer`, `excluded_after` | Thực thể chuẩn (26 khái niệm) và danh mục tên luật (9 tên) |
| Bản thể | `Alias` | `text`, `lang`, `kind` | Tên gọi khác: tiếng Việt, viết tắt, tiếng Anh (82 tên) |
| Bản thể | `Attribute` | `name`, `phrase`, `kind`, `keywords`, `check` | Thuộc tính chỉ có một giá trị tại một thời điểm (vốn điều lệ, mệnh giá) |
| Bản thể | `SourceType` | `name`, `trust`, `default_roles`, `citation` | Loại nguồn: độ tin cậy, quyền đọc mặc định, cách mở trích dẫn |
| Bản thể | `ExtractionMethod` | `name`, `confidence` | Độ tin cậy của từng phương pháp trích xuất (mục 4.15.5) |
| Bản thể | `Lexicon` | `name`, `words` | Danh sách từ: từ dừng, từ phủ định |
| Luật | `Rule` | `id`, `kind`, `priority`, `property`, `decisive`, ngưỡng | Luật suy diễn: mâu thuẫn, hợp nhất, trùng lặp, phiên bản, độ tin cậy dữ kiện |
| Luật | `AgentRule` | `id`, `priority`, `action`, điều kiện | Luật IF–THEN của tác tử hỏi đáp (Chương 5) |

*Bảng 4.4. Các nhãn node theo ba tầng của KB.*

| Cạnh | Từ → Đến | Ý nghĩa |
| :--- | :--- | :--- |
| `HAS_DOCUMENT`, `HAS_CHUNK` | KB → Document → Chunk | Cấu trúc chứa |
| `MERGED_INTO` | KB nguồn → KB đích | Nguồn gốc của kho hợp nhất |
| `MENTIONS {confidence, method}` | Chunk → Entity | Đoạn nhắc thực thể, kèm độ tin cậy |
| `APPLIES_TO` | Chunk → Entity | Thực thể là chủ đề của mục chứa đoạn |
| `REFERENCES` | Chunk → Chunk | Điều khoản dẫn chiếu điều khoản khác |
| `RELATES_TO {weight, confidence}` | Entity – Entity | Hai thực thể cùng xuất hiện trong đoạn |
| `SAME_AS`, `POSSIBLY_SAME_AS {score, membership, rule}` | Entity – Entity | Hợp nhất thực thể mờ (mục 4.15.6) |
| `NEW_VERSION_OF` | Document → Document | Phiên bản mới thay bản cũ |
| `DUPLICATE_OF`, `SIMILAR_TO {overlap}` | Document → Document | Trùng lặp, gần trùng (mục 4.15.2) |
| `ASSERTS`, `CONFLICTS_WITH {reason}` | Chunk → Claim, Claim → Claim | Dữ kiện và mâu thuẫn; `reason` là `id` của luật đã quyết định (mục 4.15.7) |
| `UPDATED` | IngestRun → KB | Lần cập nhật nào đã sửa kho nào |
| `ALIAS_OF`, `INSTANCE_OF` | Alias → Concept → EntityType | Bản thể: tên gọi và lớp của khái niệm |
| `REALIZES` | Entity → Concept | Thực thể trong tài liệu là thể hiện của một khái niệm |
| `DESCRIBES`, `OF_ATTRIBUTE` | Attribute → Concept, Claim → Attribute | Thuộc tính mô tả khái niệm nào; dữ kiện nói về thuộc tính nào |
| `FROM_SOURCE` | Document → SourceType | Loại nguồn quyết định độ tin cậy và quyền đọc |

*Bảng 4.5. Các kiểu cạnh.*

Hình 4.7 là lược đồ do chính Neo4j sinh ra (`CALL db.schema.visualization()`). Tầng dữ liệu nằm ở trên, tầng bản thể ở dưới, hai tầng nối nhau qua `REALIZES`, `OF_ATTRIBUTE` và `FROM_SOURCE`. `Rule` và `AgentRule` đứng riêng vì luật không nối cạnh vào dữ liệu: truy vấn suy diễn đọc thuộc tính của chúng (mục 4.14.4).

![Lược đồ đồ thị trong Neo4j Browser](assets/neo4j/neo4j_schema_v3.png)

*Hình 4.7. Lược đồ cơ sở tri thức trong Neo4j Browser: 15 nhãn node, 20 kiểu quan hệ.*

Áp lược đồ này lên một tài liệu cụ thể: Quy chế hoạt động Hội đồng Quản trị (tài liệu tải lên) có 53 chunk, 194 cạnh `MENTIONS` tới 51 thực thể. Hình dưới lấy 24 chunk đầu; các thực thể như "Hội đồng Quản trị", "Đại hội đồng cổ đông", "Luật Doanh nghiệp" nằm giữa vì được nhiều chunk cùng nhắc tới, còn các nút "Điều N" nằm ở rìa vì mỗi điều chỉ được một hai chunk dẫn chiếu.

```cypher
MATCH p=(d:Document {doc_id:'1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7'})-[:HAS_CHUNK]->(c:Chunk)-[:MENTIONS]->(e:Entity)
WHERE c.chunk_index < 24 AND NOT e.type IN ['moc_thoi_gian']
RETURN p
```

![Đồ thị tài liệu Quy chế HĐQT](assets/neo4j/neo4j_g9_tai_lieu_hdqt.png)

*Hình 4.8. Document → Chunk → Entity của Quy chế hoạt động HĐQT: 54 nút, 122 cạnh.*

## 4.14. Cơ sở tri thức viết bằng Cypher

Nguyên tắc thiết kế là **Python đo, Cypher quyết định**:

- Toàn bộ tri thức miền (bản thể), luật và phép suy diễn được viết trong các tệp `.cypher` và nạp thành node trong Neo4j.
- Python chỉ làm hai việc mà Cypher không làm được: đọc văn bản (OCR, biểu thức chính quy, chia đoạn) và đo (độ chồng lấp shingle, giá trị số).

Vì vậy KB dựng lại được chỉ bằng `cypher-shell`, không cần Python (mục 4.14.9). Đổi một luật cũng chỉ là sửa dữ liệu, không phải sửa mã.

### 4.14.1. Tổ chức mã Cypher thành tệp .cypher

| Tệp | Số khối | Nội dung |
| :--- | ---: | :--- |
| `00_ontology.cypher` | 11 | Bản thể: 6 lớp thực thể, 26 khái niệm, 82 tên gọi khác, 9 tên luật, 2 thuộc tính đơn trị, 4 loại nguồn, 12 phương pháp trích xuất, 3 danh sách từ |
| `01_schema.cypher` | 3 | 15 ràng buộc duy nhất và các chỉ mục, gồm chỉ mục vector 384 chiều cho `Entity` |
| `02_ingest.cypher` | 5 | Ghi Document, Chunk, Entity, MENTIONS, REFERENCES, APPLIES_TO; gắn loại nguồn; lan truyền sang KB đã gộp |
| `03_merge_and_resolve.cypher` | 9 | Gộp KB, tra tên đồng nghĩa, trọng số quan hệ, đọc văn bản tài liệu cho phép đo |
| `04_update.cypher` | 10 | Tìm bản hiện hành, thay thế, nối phiên bản, loại nguồn đã xóa, nhật ký, xóa |
| `05_retrieval.cypher` | 9 | Truy xuất cho RAG, tra dữ kiện, thống kê |
| `06_quality.cypher` | 7 | Chỉ số đánh giá KB (mục 4.18) |
| `07_explore.cypher` | (không đặt tên) | Truy vấn minh họa để chạy trong Neo4j Browser, gồm "vì sao một giá trị bị loại" |
| `08_rules.cypher` | 7 | Luật: 5 luật mâu thuẫn, hợp nhất mờ, trùng lặp, chuỗi phiên bản, độ tin cậy dữ kiện, 9 luật tác tử |
| `09_inference.cypher` | 13 | Suy diễn: độ tin cậy nguồn, trùng lặp, phiên bản, hợp nhất thực thể, dữ kiện và mâu thuẫn, chọn luật tác tử, đọc bản thể |

*Bảng 4.6. Các tệp Cypher trong `ai-service/app/knowledge_graph/cypher/`.*

Mỗi truy vấn mở đầu bằng dòng đánh dấu tên và kết thúc bằng dấu `;`. Nhờ vậy cùng một tệp vừa chạy được trong `cypher-shell` hay Neo4j Browser, vừa được Python nạp theo tên:

```cypher
// ai-service/app/knowledge_graph/cypher/01_schema.cypher (CONSTRAINTS, dòng 27-33: 6 trong 15 ràng buộc)
// :name CONSTRAINTS
CREATE CONSTRAINT kb_id IF NOT EXISTS FOR (k:KnowledgeBase) REQUIRE k.kb_id IS UNIQUE;
CREATE CONSTRAINT doc_id IF NOT EXISTS FOR (d:Document) REQUIRE d.doc_id IS UNIQUE;
CREATE CONSTRAINT chunk_id IF NOT EXISTS FOR (c:Chunk) REQUIRE c.chunk_id IS UNIQUE;
CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.entity_id IS UNIQUE;
CREATE CONSTRAINT claim_id IF NOT EXISTS FOR (c:Claim) REQUIRE c.claim_id IS UNIQUE;
CREATE CONSTRAINT run_id IF NOT EXISTS FOR (r:IngestRun) REQUIRE r.run_id IS UNIQUE;
```

Bộ nạp đọc các khối theo dòng đánh dấu. Một tên trùng hoặc một truy vấn bắt buộc bị thiếu sẽ làm dịch vụ dừng ngay khi khởi động, thay vì lỗi lúc chạy:

```python
# ai-service/app/knowledge_graph/cypher_loader.py (hàm parse, dòng 27-34)
markers = list(_MARKER.finditer(text))                  # "// :name TEN_TRUY_VAN"
for index, marker in enumerate(markers):
    end = markers[index + 1].start() if index + 1 < len(markers) else len(text)
    body = _strip_comments(text[marker.end():end])
    name = marker.group(1)
    if name in queries:
        raise ValueError(f"Duplicate Cypher query name: {name}")
    queries[name] = body.rstrip().rstrip(";").rstrip()
```

### 4.14.2. Bản thể (TBox)

Bản thể ghi những gì nhóm biết về miền văn bản quản trị doanh nghiệp:

- có những chức danh và chủ đề nào, mỗi khái niệm được gọi bằng những tên nào (tiếng Việt, viết tắt, tiếng Anh);
- thuộc tính nào chỉ có một giá trị;
- nguồn nào đáng tin đến đâu.

Mỗi khái niệm là một dòng dữ liệu trong `00_ontology.cypher`; truy vấn tạo node `Concept`, nối nó với lớp (`INSTANCE_OF`) và với từng tên gọi (`ALIAS_OF`):

```cypher
// ai-service/app/knowledge_graph/cypher/00_ontology.cypher (ONTOLOGY_CONCEPTS, dòng 52-99, rút gọn)
WITH [
  {name: 'Hội đồng Quản trị', type: 'chuc_danh', vi: ['Hội đồng Quản trị'], abbr: ['HĐQT'],
   en: ['Board of Directors'], excluded_after: []},
  {name: 'Cổ phần', type: 'chu_de', vi: ['cổ phần', 'cổ phiếu'], abbr: [],
   en: ['shares', 'share capital'], excluded_after: ['cong ty']},
  ...
] AS rows
UNWIND range(0, size(rows) - 1) AS ord
WITH rows[ord] AS row, ord
MATCH (t:EntityType {name: row.type})
MERGE (c:Concept {name: row.name})
SET c.type = row.type, c.ord = ord, c.excluded_after = row.excluded_after, c.gazetteer = false
MERGE (c)-[:INSTANCE_OF]->(t)
FOREACH (i IN range(0, size(row.en) - 1) |
  MERGE (a:Alias {text: row.en[i], lang: 'en'})
  SET a.ord = i, a.kind = 'full'
  MERGE (a)-[:ALIAS_OF]->(c));
```

Trường `excluded_after` ghi một hiểu biết miền: "Công ty **Cổ phần**" là loại hình doanh nghiệp, không phải chủ đề cổ phần. Bộ trích xuất không còn từ điển hay hằng số nào. Nó gọi `ontology.get()`, hàm này chạy truy vấn `ONTOLOGY_READ` và dựng biểu thức chính quy từ các node `Alias`. Khi Neo4j không chạy (kiểm thử đơn vị, chế độ không đồ thị), `ontology.from_files()` đọc thẳng danh sách dữ liệu trong cùng tệp `.cypher`. Một kiểm thử bảo đảm hai đường cho cùng một bản thể, nên tri thức vẫn chỉ có một nguồn.

Mỗi thực thể trích từ tài liệu được nối với khái niệm của nó bằng `REALIZES`. Hình 4.9 cho thấy lớp chức danh: tên tiếng Anh "Board of Directors", viết tắt "HĐQT" và tên đầy đủ cùng trỏ về một khái niệm "Hội đồng Quản trị", và thực thể "Hội đồng Quản trị" trong tài liệu là thể hiện của khái niệm đó.

```cypher
MATCH p=(:Alias)-[:ALIAS_OF]->(c:Concept {type:'chuc_danh'})-[:INSTANCE_OF]->(:EntityType) RETURN p
UNION
MATCH p=(:Entity)-[:REALIZES]->(:Concept {type:'chuc_danh'}) RETURN p
```

![Bản thể lớp chức danh](assets/neo4j/neo4j_g10_ban_the.png)

*Hình 4.9. Bản thể lớp chức danh trong Neo4j Browser: tên gọi (Alias, hồng) → khái niệm (Concept, xanh lá) → lớp `chuc_danh`; thực thể trong tài liệu (Entity, nâu) → REALIZES: 63 nút, 62 cạnh.*

### 4.14.3. Luật là dữ liệu

Mọi luật dùng để suy diễn trên KB là node `Rule`. Mỗi luật có `kind` (loại luật), `priority` (thứ tự ưu tiên) và các tham số như ngưỡng hay thuộc tính được so sánh. Ví dụ, năm luật giải quyết mâu thuẫn dữ kiện:

```cypher
// ai-service/app/knowledge_graph/cypher/08_rules.cypher (RULES_CONFLICT, dòng 26-40)
UNWIND [
  {id: 'R1_ban_hien_hanh', priority: 1, property: 'is_current', decisive: true,
   description: 'Văn bản hiện hành thắng văn bản đã bị thay thế'},
  {id: 'R2_hieu_luc_moi_hon', priority: 2, property: 'effective_date', decisive: true,
   description: 'Ngày hiệu lực mới hơn thắng'},
  {id: 'R3_nguon_tin_cay_hon', priority: 3, property: 'source_trust', decisive: true,
   description: 'Nguồn chính thức (PDF, tệp tải lên) thắng trang web tóm tắt'},
  {id: 'R4_gia_tri_hop_ly_hon', priority: 4, property: 'plausible', decisive: true,
   description: 'Giá trị khớp số cổ phần x mệnh giá thắng giá trị lệch'},
  {id: 'R5_do_tin_cay_trich_xuat', priority: 5, property: 'confidence', decisive: false,
   description: 'Độ tin cậy trích xuất cao hơn được xếp trước (không đủ để loại bên kia)'}
] AS row
MERGE (r:Rule {id: row.id})
SET r += row, r.kind = 'conflict';
```

![Các luật suy diễn trong KB](assets/neo4j/neo4j_luat_suy_dien.png)

*Hình 4.10. Chín node `Rule` trong Neo4j Browser: loại luật, thứ tự ưu tiên, thuộc tính được so sánh và mô tả.*

Các truy vấn suy diễn (mục 4.14.4) không chứa ngưỡng hay thứ tự nào. Chúng đọc từ các node này. Hệ quả có thể kiểm chứng: kiểm thử `test_changing_a_rule_in_the_kb_changes_the_decision` đổi ưu tiên của R2 và R3 ngay trong KB, và kết luận về cùng một cặp dữ kiện đổi theo mà không sửa dòng mã nào. Chín luật của tác tử hỏi đáp cũng là node (`AgentRule`), trình bày ở Chương 5.

### 4.14.4. Suy diễn bằng truy vấn Cypher

| Truy vấn (`09_inference.cypher`) | Đọc | Ghi |
| :--- | :--- | :--- |
| `INFER_SOURCE_TRUST` | `SourceType.trust`, `default_roles` | `Document.source_trust`, `allowed_roles`, cạnh `FROM_SOURCE` |
| `INFER_DUPLICATES` | Độ chồng lấp do Python đo; `Rule DUP_trung_lap` | `DUPLICATE_OF`, `SIMILAR_TO`, `Document.duplicate_of` |
| `INFER_SERIES` | Tiêu đề, ngày hiệu lực; `Rule VS_chuoi_phien_ban` | `NEW_VERSION_OF`, `Document.is_current` |
| `INFER_ENTITY_RESOLUTION` | Tên thực thể; `Rule ER_hop_nhat_mo`, `Lexicon` | `SAME_AS`, `POSSIBLY_SAME_AS` |
| `INFER_CLAIM_FEATURES` | `ExtractionMethod`, `SourceType`, `Rule CF_do_tin_cay_du_kien` | `Claim.confidence`, `is_current`, `effective_date` |
| `INFER_CONFLICTS`, `INFER_UNRESOLVED_WINNERS` | Các `Rule {kind:'conflict'}` theo `priority` | `Claim.status`, `CONFLICTS_WITH {reason}` |
| `SELECT_AGENT_RULE` | `AgentRule`, quan sát của tác tử | (chỉ đọc) luật được kích hoạt |
| `ONTOLOGY_READ` | Toàn bộ tầng bản thể | (chỉ đọc) bản thể cho bộ trích xuất |

*Bảng 4.7. Các truy vấn suy diễn: dữ kiện và luật đầu vào, kết quả ghi lại.*

Toàn bộ bước suy diễn chạy bằng một hàm, có thể chạy lại nhiều lần. Mỗi truy vấn xóa kết luận máy đã ghi lần trước rồi ghi lại, nhưng không động vào quyết định của người duyệt. Python chỉ góp hai phép đo:

```python
# ai-service/app/knowledge_graph/pipeline.py (hàm maintain, dòng 119-136)
store.infer_source_trust()
overlaps = consistency.measure_overlaps(store.document_texts())   # đo: shingle 5 từ
duplicates = store.infer_duplicates(overlaps)                     # quyết định: Cypher
series = store.infer_series()
pairs = store.infer_entity_resolution()
weights = store.recompute_relation_weights()
attributes = ontology.get().attributes
claims = [claim
          for chunk in store.claim_source_chunks()
          for claim in consistency.extract_claims(chunk, attributes)]  # đo: số tiền
result = store.infer_claims(claims)                               # độ tin cậy + mâu thuẫn
```

Lệnh chạy: `python scripts/10_build_neo4j_kb.py --maintain`.

### 4.14.5. Nạp PDF vào KB1

Đường nạp PDF gồm bốn bước: trích văn bản (lớp văn bản, OCR khi là bản quét), dựng cây mục theo Chương/Điều, phân đoạn bằng `AdaptiveChunker` (mục 4.6), rồi trích thực thể theo bản thể (mục 4.14.2) và ghi vào Neo4j.

```python
# ai-service/app/knowledge_graph/extract.py (build_record_from_pages, rút gọn)
full_text = "\n".join(p.get("text", "") for p in pages)
content_hash = sha1_text(full_text)                       # nhận diện phiên bản
doc_id = document_id(content_hash, title)                 # ID theo nội dung
date, date_source = effective_date(title, full_text)      # ngày hiệu lực (mục 4.15.3)
chunks = chunker.chunk_nodes(pages_to_nodes(pages))       # cây mục -> chunk
for index, chunk in enumerate(chunks, start=1):
    entities = extract_entities(chunk.content)            # kèm confidence, method
link_chunks(chunk_records)                                # APPLIES_TO, REFERENCES
```

Mỗi tài liệu được ghi bằng một truy vấn `MERGE`, nên nạp lại không tạo node trùng. Độ tin cậy và quyền đọc của tài liệu không do Python gán mà lấy từ node `SourceType` của bản thể:

```cypher
// ai-service/app/knowledge_graph/cypher/02_ingest.cypher (UPSERT_DOCUMENT, rút gọn)
MERGE (kb:KnowledgeBase {kb_id: $kb_id})
MERGE (d:Document {doc_id: $doc.doc_id}) ON CREATE SET d.ingested_at = datetime()
SET d += $doc
MERGE (kb)-[:HAS_DOCUMENT]->(d)
WITH d
OPTIONAL MATCH (st:SourceType {name: d.source_type})
OPTIONAL MATCH (fallback:SourceType {name: 'unknown'})
WITH d, coalesce(st, fallback) AS source
SET d.source_trust = coalesce(source.trust, 0.5),
    d.allowed_roles = coalesce($doc.allowed_roles, source.default_roles, [])
FOREACH (_ IN CASE WHEN source IS NULL THEN [] ELSE [1] END | MERGE (d)-[:FROM_SOURCE]->(source))
WITH d UNWIND $chunks AS c
MERGE (ch:Chunk {chunk_id: c.chunk_id})
SET ch.text = c.text, ch.page_start = c.page_start, ch.section_path = c.section_path
MERGE (d)-[:HAS_CHUNK]->(ch);
```

Lệnh chạy: `python scripts/10_build_neo4j_kb.py --pdf data/documents --kb KB1 --update --prune`.

### 4.14.6. Nạp link vào KB2

Trang web đi qua cùng bộ phân đoạn và trích thực thể như PDF, nên hai nguồn có **cùng một lược đồ đầu ra**. Khác biệt duy nhất là bước lấy văn bản:

```python
# ai-service/app/knowledge_graph/extract.py (build_link_record)
def build_link_record(url, html=None, title=None):
    html = html if html is not None else fetch_html(url)   # requests + header trình duyệt
    page_title, text = html_to_text(html)                  # bỏ nav, header, footer, script
    if not text:
        raise ValueError(f"Trang không có nội dung văn bản: {url}")
    return build_record_from_pages(title=title or page_title, source_uri=url,
                                   source_type="web", pages=[{"page": 1, "text": text}])
```

Trang `masanconsumer.com` chặn thư viện `httpx` và User-Agent đơn lẻ (HTTP 403), nên `fetch_html` dùng `requests` với bộ header trình duyệt đầy đủ. Lần nạp đầu khai báo nén `br` mà `requests` không giải mã được, khiến 267 chunk KB2 là dữ liệu nhị phân. Lỗi được phát hiện nhờ đọc thử nội dung chunk sau khi nạp, không phải nhờ đếm số lượng. Lệnh chạy: `python scripts/10_build_neo4j_kb.py --links data/kb_sources/links.json --kb KB2`.

Trong Neo4j, KB2 gồm 10 trang web, 31 chunk và 11 thực thể. Dù nhỏ, KB2 dùng chung thực thể với KB1: "Cổ phần", "Cổ tức", "Hội đồng Quản trị" trên trang quan hệ cổ đông chính là các nút đã có từ Điều lệ, vì `entity_id` được băm từ tên đã chuẩn hóa (`ids.entity_id`).

```cypher
MATCH p=(:KnowledgeBase {kb_id:'KB2'})-[:HAS_DOCUMENT]->(:Document)-[:HAS_CHUNK]->(:Chunk)-[:MENTIONS]->(:Entity)
RETURN p
```

![KB2 từ trang web công khai](assets/neo4j/neo4j_g8_kb2_web.png)

*Hình 4.11. KB2 trong Neo4j Browser: trang web → chunk → thực thể dùng chung với KB1.*

### 4.14.7. Gộp KB1 và KB2 thành KB

Gộp không sao chép node mà chỉ thêm cạnh thành viên. Vì ID theo nội dung, một tài liệu có trong cả KB1 và KB2 vẫn chỉ có một cạnh tới KB:

```cypher
// ai-service/app/knowledge_graph/cypher/03_merge_and_resolve.cypher (MERGE_KBS)
MERGE (target:KnowledgeBase {kb_id: $target})
WITH target UNWIND $sources AS sid
MATCH (src:KnowledgeBase {kb_id: sid})
MERGE (src)-[:MERGED_INTO]->(target)
WITH DISTINCT target
MATCH (src:KnowledgeBase)-[:HAS_DOCUMENT]->(d:Document) WHERE src.kb_id IN $sources
MERGE (target)-[:HAS_DOCUMENT]->(d)
RETURN count(DISTINCT d) AS documents;
```

Sau khi gộp, tài liệu mới nạp vào KB1 hoặc KB2 tự xuất hiện trong KB nhờ truy vấn `PROPAGATE_TO_MERGED` chạy cuối mỗi lần ghi: nó đi theo cạnh `MERGED_INTO` để nối tài liệu vào mọi KB đích. Không cần chạy gộp lại sau mỗi lần cập nhật.

### 4.14.8. Trực quan hóa trên Neo4j Browser

Kết quả gộp được kiểm tra trực tiếp trên Neo4j Browser. Hình 4.12 cho thấy KB hợp nhất có 52 tài liệu, trong đó 44 tài liệu đang được truy xuất (đã loại 7 bản trùng và 1 phiên bản cũ của Điều lệ). Cột `dang_dung` là kết quả của các bước xử lý ở mục 4.15.

![KB1, KB2 và KB trong Neo4j Browser](assets/neo4j/neo4j_kb_tong_quan.png)

*Hình 4.12. Số tài liệu và chunk của KB1, KB2 và KB hợp nhất (truy vấn trên Neo4j Browser).*

Ba hình tiếp theo cho thấy phần "đồ thị" thực sự của KB: quan hệ giữa các thực thể. Bước nạp tạo cạnh `RELATES_TO` giữa hai thực thể cùng xuất hiện trong một chunk, trọng số là số chunk chung (truy vấn `LINK_ENTITIES` trong `02_ingest.cypher`). KB có 581 cạnh như vậy, trọng số lớn nhất 281. Lọc các cạnh có trọng số từ 6 trở lên, bỏ mốc thời gian và số điều, còn 53 thực thể và 167 quan hệ; hai cụm hiện rõ là quản trị công ty (Hội đồng Quản trị, Đại hội đồng cổ đông, Cổ phần, Vốn điều lệ) và lao động (Người lao động, Hợp đồng lao động, Tiền lương, Kỷ luật), nối nhau qua Tổng Giám đốc.

```cypher
MATCH (a:Entity)-[r:RELATES_TO]->(b:Entity)
WHERE r.weight >= 6
  AND NOT a.type IN ['moc_thoi_gian','dieu_khoan'] AND NOT b.type IN ['moc_thoi_gian','dieu_khoan']
RETURN a, r, b
```

![Mạng quan hệ thực thể](assets/neo4j/neo4j_g2_mang_thuc_the.png)

*Hình 4.13. Mạng quan hệ RELATES_TO giữa các thực thể có trọng số ≥ 6: 53 nút, 167 cạnh.*

"Hội đồng Quản trị" là thực thể trung tâm của KB: được 612 chunk nhắc tới và có 76 cạnh `RELATES_TO`. Hình dưới lấy 25 quan hệ mạnh nhất của nó, rồi lần ngược mỗi thực thể láng giềng về 2 chunk và tài liệu chứa chunk đó. Đây chính là đường mà `graph_search` đi khi mở rộng một câu hỏi về Hội đồng Quản trị sang các đoạn liên quan (mục 4.16).

```cypher
MATCH p1=(e:Entity {name:'Hội đồng Quản trị'})-[r:RELATES_TO]-(n:Entity)
WITH p1, n, r ORDER BY r.weight DESC LIMIT 25
MATCH p2=(:Document)-[:HAS_CHUNK]->(:Chunk)-[:MENTIONS]->(n)
WITH p1, n, collect(p2)[0..2] AS ps UNWIND ps AS p2
RETURN p1, p2
```

![Thực thể trung tâm Hội đồng Quản trị](assets/neo4j/neo4j_g3_hub_hdqt.png)

*Hình 4.14. Thực thể "Hội đồng Quản trị", 25 láng giềng mạnh nhất và chunk, tài liệu nguồn: 86 nút, 122 cạnh.*

Cạnh `REFERENCES` nối chunk chứa câu "theo quy định tại Điều N" tới chunk của Điều N trong cùng văn bản (truy vấn `LINK_REFERENCES`, chỉ nối trong cùng tài liệu nên chỉ số dẫn chiếu chéo tài liệu bằng 0 ở Bảng 4.21). KB có 204 cạnh như vậy; riêng Điều lệ 2021 (tải lên) có 23 và Điều lệ 2025 có 35. Các nút "Điều N" là thực thể loại `dieu_khoan` mà chunk nhắc tới.

```cypher
MATCH p=(d:Document)-[:HAS_CHUNK]->(:Chunk)-[:REFERENCES]->(:Chunk)
WHERE d.doc_id = '84202bc4-4a22-46fa-8e7c-2ba11e857b68' OR d.title = 'Dieu le cong ty 2025'
RETURN p
UNION
MATCH (d:Document)-[:HAS_CHUNK]->(a:Chunk)-[:REFERENCES]->(:Chunk)
WHERE d.doc_id = '84202bc4-4a22-46fa-8e7c-2ba11e857b68' OR d.title = 'Dieu le cong ty 2025'
MATCH p=(a)-[:MENTIONS]->(:Entity {type:'dieu_khoan'})
RETURN p
```

![Dẫn chiếu Điều N giữa các chunk](assets/neo4j/neo4j_g4_dan_chieu_dieu.png)

*Hình 4.15. Dẫn chiếu REFERENCES giữa các chunk của Điều lệ 2021 và 2025: 71 nút, 131 cạnh.*

### 4.14.9. Lưu trữ cơ sở tri thức

Toàn bộ KB, gồm dữ liệu, bản thể và luật, nằm trong **một cơ sở dữ liệu Neo4j**. KB1, KB2 và KB không phải ba cơ sở dữ liệu riêng mà là ba node `KnowledgeBase` trong cùng cơ sở dữ liệu `neo4j`. Một tài liệu thuộc kho nào là do cạnh `HAS_DOCUMENT` quyết định, nên một tài liệu có thể thuộc cả KB1 lẫn KB mà chỉ có một node.

| Thành phần | Nơi lưu | Tạo ra và khôi phục |
| :--- | :--- | :--- |
| Node và cạnh của KB (dữ liệu, bản thể, luật) | Neo4j 5.26, database `neo4j`, thư mục `/data` của container, gắn vào volume Docker `neo4j_data` | Nạp bằng pipeline (mục 4.14.5–4.14.7) và `maintain` |
| Phân vùng KB1, KB2, KB | Ba node `KnowledgeBase` trong cùng database | `MERGE_KBS`, `PROPAGATE_TO_MERGED` |
| Mã nguồn của bản thể, luật, suy diễn | `ai-service/app/knowledge_graph/cypher/*.cypher`, quản lý bằng git | Nạp lại mỗi khi ai-service khởi động (`init_schema` → `seed_knowledge`, một giao dịch) |
| Bản xuất toàn KB | `ai-service/data/kb/kb_export.cypher` (4,9 MB) | `scripts/22_export_kb.py` (`apoc.export.cypher.all`) |
| Tài liệu nguồn | `ai-service/data/documents/` (35 PDF), `ai-service/data/kb_sources/links.json` (10 URL) | Đầu vào của KB1, KB2 |
| Vector của đoạn văn | Qdrant, collection `enterprise_documents` | Chỉ mục phụ cho truy xuất, không thuộc đồ thị tri thức |

*Bảng 4.8. Nơi lưu từng thành phần của KB.*

Bản thể và luật được nạp lại khi khởi động, trong một giao dịch: xóa node bản thể và luật cũ rồi tạo lại từ tệp. Người đọc KB vì vậy luôn thấy trọn bộ tri thức cũ hoặc trọn bộ tri thức mới, không bao giờ thấy trạng thái nạp dở. Muốn sửa tri thức thì sửa tệp `.cypher` rồi khởi động lại dịch vụ. Sửa trực tiếp trong Neo4j Browser sẽ bị ghi đè ở lần khởi động sau.

Sao lưu và khôi phục:

```bash
# Xuất toàn bộ KB thành một tệp Cypher (schema, bản thể, luật, dữ liệu)
docker compose exec ai-service python scripts/22_export_kb.py
# Dựng lại trong một Neo4j trống, không cần Python
cypher-shell -u neo4j -p <mật khẩu> -f ai-service/data/kb/kb_export.cypher
cypher-shell -u neo4j -p <mật khẩu> -f ai-service/app/knowledge_graph/cypher/01_schema.cypher
```

Quy trình này đã được chạy thử trên một container Neo4j trống. Việc dựng lại mất 45 giây và cho đúng 2.205 nút, 8.632 cạnh, trùng khớp KB gốc. Chạy các truy vấn suy diễn chỉ bằng `cypher-shell` trên KB dựng lại cho cùng kết luận (8 cặp `SAME_AS`, 7 cặp chờ duyệt, 19 dữ kiện được chấp nhận và 13 bị thay thế).

## 4.15. Các vấn đề khi tích hợp nhiều nguồn và cách đồ án xử lý

### 4.15.1. Tổng quan

Khi gộp 35 PDF, 10 trang web và 7 tài liệu upload vào một KB, nhóm gặp bảy vấn đề. Cả bảy đều được phát hiện trên dữ liệu thật, không phải giả định:

| Vấn đề | Ví dụ thật trong kho | Cơ chế xử lý | Tri thức và suy diễn trong KB | Kết quả |
| :--- | :--- | :--- | :--- | :--- |
| Trùng lặp tài liệu | `Dieu le cong ty 2021` (PDF) và `Điều lệ công ty - 2021` (upload) | Python đo độ chồng lấp shingle; Cypher quyết định theo hai ngưỡng | `Rule DUP_trung_lap`, `INFER_DUPLICATES` | 7 bản trùng bị ẩn, 10 cặp gần trùng được ghi nhận |
| Nhiều phiên bản | Điều lệ 2021, 2025, 2026 là ba tệp riêng | Khóa chuỗi văn bản + ngày hiệu lực | `Rule VS_chuoi_phien_ban`, `INFER_SERIES` | 2 cạnh `NEW_VERSION_OF`, 2 bản cũ hết hiệu lực |
| Song ngữ Anh–Việt | "Board of Directors", "employees", "Information Security" trong chính sách an ninh thông tin | Tên tiếng Anh là `Alias` của khái niệm tiếng Việt | `Alias {lang: 'en'}` → `Concept` | 47 lượt nhắc tiếng Anh, 9 thực thể |
| Nhiễu OCR | "Vôn Điều Lệ", "cô phân", "Tông Giám đốc" | Khớp không dấu, độ tin cậy thấp hơn | `ExtractionMethod alias_folded` | 558 lượt nhắc khớp không dấu, độ tin cậy 0,6 |
| Không chắc chắn | Viết tắt "TGĐ", tiêu đề rút từ mục lục | Độ tin cậy theo phương pháp trích xuất | 12 node `ExtractionMethod` | Mọi cạnh `MENTIONS` có `confidence` |
| Mờ | "Vẫn điều lệ, cổ phần…" và "Vôn điều lệ, cô phân…" | Hợp nhất thực thể bằng hàm thuộc | `Rule ER_hop_nhat_mo`, `INFER_ENTITY_RESOLUTION` | 8 cặp `SAME_AS`, 7 cặp chờ duyệt |
| Mâu thuẫn | Vốn điều lệ: 13 giá trị khác nhau từ 2012 đến 2026 | Trích dữ kiện + 5 luật ưu tiên | `Rule R1`–`R5`, `INFER_CONFLICTS` | Chọn đúng giá trị Điều lệ 2026, 0 dữ kiện chưa phân định |

*Bảng 4.9. Bảy vấn đề tích hợp và cách xử lý.*

Cả bảy cơ chế chạy trong hàm `maintain` đã trình bày ở mục 4.14.4. Báo cáo chi tiết được ghi ra `debug/kb_maintenance.json`.

### 4.15.2. Trùng lặp tài liệu

Cùng một văn bản có thể vào KB hai lần: một lần qua kho PDF offline (KB1), một lần do người dùng tải lên. Hai bản có `doc_id` khác nhau vì đi qua hai bộ phân tích khác nhau, nên ID theo nội dung không phát hiện được.

Mỗi tài liệu được biểu diễn bằng tập **shingle**, tức các cụm 5 từ liên tiếp sau khi bỏ dấu. Độ chồng lấn đo bằng tỷ lệ chứa của tập nhỏ hơn:

> **Công thức 4.10.** $\text{overlap}(A, B) = \dfrac{|S(A) \cap S(B)|}{\min(|S(A)|, |S(B)|)}$

Python chỉ tính độ chồng lấp cho từng cặp tài liệu. Việc phân loại do truy vấn `INFER_DUPLICATES` làm, với hai ngưỡng đọc từ node `Rule {id: 'DUP_trung_lap'}`:

- $\text{overlap} \ge 0{,}95$: **trùng lặp** (`DUPLICATE_OF`). Bản bị trùng được ẩn khỏi truy xuất (`duplicate_of` khác rỗng). Bản được giữ lại theo thứ tự: bản upload (mở được trong trình xem PDF) → bản hiện hành → nguồn tin cậy hơn → bản dài hơn.
- $0{,}8 \le \text{overlap} < 0{,}95$: **gần trùng** (`SIMILAR_TO`). Chỉ ghi nhận, hai tài liệu vẫn được truy xuất.

Ngưỡng 0,95 được chọn sau một lần chạy sai: với ngưỡng đơn 0,8, Điều lệ 2025 (0,884) và Điều lệ 2026 (0,861) bị coi là bản trùng của Điều lệ 2021 và bị ẩn. Thực ra đây là các phiên bản khác nhau, chung phần lớn điều khoản. Hậu quả là vốn điều lệ 10.623 tỷ của Điều lệ 2025 không được trích ra. Tách thành hai ngưỡng sửa được lỗi này.

Kết quả trên KB: 7 cặp trùng lặp, đều là cặp "PDF offline – bản upload" của cùng một văn bản, độ chồng lấn từ 0,989 đến 1,0. Ngoài ra có 10 cặp gần trùng, đều thuộc nhóm Điều lệ và phụ lục (0,83–0,91).

![Trùng lặp và phiên bản trong Neo4j Browser](assets/neo4j/neo4j_phien_ban_trung_lap.png)

*Hình 4.16. Các cạnh `DUPLICATE_OF` và `NEW_VERSION_OF` sau bước xử lý tích hợp.*

### 4.15.3. Nhiều phiên bản của cùng một văn bản

Điều lệ 2021, 2025, 2026 là ba tệp có `source_uri` khác nhau, nên cơ chế phiên bản theo nguồn (mục 4.17) không nhận ra chúng là một văn bản. Đồ án dùng **khóa chuỗi văn bản**: tên tài liệu bỏ năm và dấu câu (`Dieu le cong ty 2025` → `dieu le cong ty`). Các tài liệu cùng khóa được sắp theo **ngày hiệu lực**, bản sau nối tới bản trước bằng `NEW_VERSION_OF`, bản trước được đánh dấu `is_current = false` (truy vấn `INFER_SERIES`). Luật `VS_chuoi_phien_ban` chỉ áp dụng cho nguồn `pdf` và `web`. Vì vậy bản upload "Điều lệ công ty - 2021" không bị Điều lệ 2026 thay thế, và câu hỏi về một điều khoản của Điều lệ có thể vẫn trích bản 2021. Đây là giới hạn đã biết, ghi ở mục 4.18.5.

Ngày hiệu lực lấy từ năm trong tên tài liệu nếu có. Nếu không có, nó là **ngày muộn nhất** trong 5.000 ký tự đầu. Quy tắc "muộn nhất" có lý do: một phụ lục sửa đổi luôn mở đầu bằng việc liệt kê các lần sửa đổi trước theo thứ tự thời gian ("Điều lệ ký ngày 23/4/2012, Bản điều chỉnh lần thứ hai ký ngày 18/02/2013… Hôm nay, ngày 22 tháng 4 năm 2013"). Lần chạy đầu dùng ngày đầu tiên tìm thấy nên gán ngày 23/4/2012 cho gần một nửa số phụ lục. Đổi sang ngày muộn nhất cho kết quả nhất quán, và được kiểm chứng ở mục 4.15.7: dãy vốn điều lệ theo ngày hiệu lực tăng đều qua các năm.

```python
# ai-service/app/knowledge_graph/extract.py (effective_date, rút gọn)
match = YEAR_RE.search(title or "")
if match:
    return f"{match.group(1)}-01-01", "title"
dates = [f"{y:04d}-{m:02d}-{d:02d}" for pattern in (LONG_DATE_RE, DATE_RE)
         for d, m, y in (map(int, f.groups()) for f in pattern.finditer(text[:5000]))
         if 1 <= m <= 12 and 1 <= d <= 31]
return (max(dates), "text") if dates else (None, None)
```

Kết quả xử lý trùng lặp và phiên bản nhìn trên toàn KB: 7 cạnh `DUPLICATE_OF` (bản PDF trùng bản tải lên), 10 cạnh `SIMILAR_TO` (độ chồng lấn cao nhưng chưa đủ ngưỡng trùng) và 2 cạnh `NEW_VERSION_OF` trong chuỗi Điều lệ 2021 → 2025 → 2026, cùng 52 tài liệu treo vào KB hợp nhất.

```cypher
MATCH p=(:Document)-[:NEW_VERSION_OF|DUPLICATE_OF|SIMILAR_TO]->(:Document) RETURN p
UNION
MATCH p=(:KnowledgeBase {kb_id:'KB'})-[:HAS_DOCUMENT]->(:Document) RETURN p
```

![Trùng lặp và phiên bản trên toàn KB](assets/neo4j/neo4j_g5_phien_ban.png)

*Hình 4.17. KB hợp nhất với các cạnh DUPLICATE_OF, SIMILAR_TO, NEW_VERSION_OF: 53 nút, 71 cạnh.*

### 4.15.4. Song ngữ Anh–Việt và biến thể tên gọi

Chính sách an ninh thông tin là văn bản song ngữ, trang web có cả thuật ngữ tiếng Anh. Nếu không xử lý, "Board of Directors" và "Hội đồng Quản trị" thành hai thực thể rời nhau, và câu hỏi tiếng Việt không đến được đoạn tiếng Anh. Trong bản thể, mỗi tên tiếng Anh là một node `Alias {lang: 'en'}` trỏ về **khái niệm chuẩn tiếng Việt** (mục 4.14.2), nên hai cách gọi dùng chung một node thực thể:

```cypher
MATCH (c:Concept {gazetteer:false})-[:INSTANCE_OF]->(t:EntityType)
OPTIONAL MATCH (a:Alias)-[:ALIAS_OF]->(c)
WITH c, t, a ORDER BY a.lang DESC, a.ord
WITH t.name AS lop, c.ord AS thu_tu, c.name AS khai_niem, collect(a.text + ' (' + a.lang + ')') AS ten_goi_khac
RETURN lop, khai_niem, ten_goi_khac ORDER BY lop, thu_tu LIMIT 14
```

![Khái niệm và tên gọi khác](assets/neo4j/neo4j_ban_the_bang.png)

*Hình 4.18. Các khái niệm chủ đề và tên gọi tiếng Việt, viết tắt, tiếng Anh của chúng trong bản thể.*

Mọi alias được khớp có ranh giới từ (`(?<!\w)…(?!\w)`), nên "bond" không khớp nhầm trong "bonding". Các biến thể khác cũng được chuẩn hóa về một tên: viết tắt ("HĐQT", "TGĐ", "BHXH"), số có số 0 đứng đầu ("Điều 07" thành "Điều 7"), ngày ("05/03/2020" thành "5/3/2020"), và tên văn bản pháp luật dài theo một danh mục (gazetteer). Danh mục này giúp "Luật An toàn thông tin mạng" không bị cắt thành "Luật An toàn".

### 4.15.5. Không chắc chắn: độ tin cậy của mỗi phép trích xuất

Trích xuất theo luật không đúng như nhau. "Điều 15" gần như chắc chắn là một điều khoản, còn "cong doan" sau khi bỏ dấu có thể là "Công đoàn" nhưng cũng có thể là "công đoạn". Đồ án biểu diễn sự không chắc chắn này bằng **độ tin cậy gắn trên cạnh** `MENTIONS`, theo phương pháp đã trích ra nó:

| Phương pháp | Ví dụ | Độ tin cậy | Lý do |
| :--- | :--- | ---: | :--- |
| `regex_article`, `regex_date`, `regex_decree` | "Điều 15", "ngày 22/4/2013", "Nghị định 155/2020/NĐ-CP" | 0,95 | Mẫu có số, gần như không mơ hồ |
| `alias_full`, `gazetteer_law` | "Hội đồng Quản trị", "Luật Doanh nghiệp" | 0,90 | Khớp nguyên cụm có dấu |
| `alias_en` | "Board of Directors" | 0,85 | Khớp đúng nhưng qua ánh xạ ngôn ngữ |
| `alias_abbrev` | "HĐQT", "TGĐ" | 0,75 | Viết tắt có thể trùng ý khác |
| `regex_law` | "Luật Lao động" ngoài danh mục | 0,70 | Ranh giới tên dựa vào heuristic |
| `alias_folded` | "Vôn điều lệ" → Vốn điều lệ | 0,60 | Khớp sau khi bỏ dấu, có thể nhầm từ khác |
| `heading` | Tiêu đề mục làm chủ đề | 0,60 | Tiêu đề có thể là rác OCR hoặc mục lục |

*Bảng 4.10. Độ tin cậy theo phương pháp trích xuất.*

Bảy giá trị này là node `ExtractionMethod` trong bản thể (`ONTOLOGY_EXTRACTION_METHODS`, dòng 164-180 của `00_ontology.cypher`). Bộ trích xuất đọc chúng qua `ontology.get()` khi ghi cạnh `MENTIONS`. Đây là các giá trị tiên nghiệm do nhóm đặt. Mục 4.18 đo độ chính xác thực tế của từng phương pháp, và kết quả đo khớp với thứ tự này: các phương pháp có độ tin cậy cao cũng có độ chính xác cao. Khi một thực thể được tìm thấy bằng nhiều phương pháp, độ tin cậy cao nhất được giữ.

Độ tin cậy được dùng ở hai chỗ. Khi truy xuất, cạnh có độ tin cậy dưới `GRAPH_MIN_MENTION_CONFIDENCE` bị bỏ qua (`05_retrieval.cypher`). Khi đánh giá dữ kiện, dữ kiện trích từ chữ bị mất dấu có độ tin cậy thấp hơn và mang cờ `khop_khong_dau`.

Với quan hệ đồng xuất hiện `RELATES_TO`, độ tin cậy là hệ số Jaccard giữa tập chunk nhắc hai thực thể:

> **Công thức 4.11.** $\text{conf}(a, b) = \dfrac{|C(a) \cap C(b)|}{|C(a) \cup C(b)|}$

Quan hệ chỉ xuất hiện một lần trong một đoạn dài có độ tin cậy gần 0; quan hệ luôn đi cùng nhau có độ tin cậy gần 1.

### 4.15.6. Mờ: hợp nhất thực thể bằng hàm thuộc

Tiêu đề mục là văn bản tự do, nên cùng một khái niệm có thể xuất hiện dưới nhiều dạng: khác nhau vì lỗi OCR ("Ngưửi nhụ trách quản trị Công ty" và "Người phụ trách quản trị Công ty"), vì bị cắt dòng ("Nghị định 155/2020/NĐ-" và "Nghị định 155/2020/NĐ-CP"), vì dấu câu. So khớp chính xác coi chúng là các thực thể khác nhau; so khớp theo một ngưỡng cứng lại dễ gộp nhầm.

Đồ án dùng **logic mờ**. Độ giống $s \in [0, 1]$ tính trên tên đã bỏ dấu, là giá trị lớn hơn giữa hai đại lượng: trung bình hệ số Dice và độ giống Levenshtein của chuỗi ký tự (hai hàm của thư viện APOC), và hệ số Jaccard của các từ nội dung. Mức độ thuộc về tập "cùng một thực thể" được cho bởi hàm thuộc tuyến tính từng khúc, với hai ngưỡng là thuộc tính `low`, `high` của node `Rule {id: 'ER_hop_nhat_mo'}`:

> **Công thức 4.12.** $\mu(s) = \begin{cases} 0 & s \le 0{,}76 \\ \dfrac{s - 0{,}76}{0{,}14} & 0{,}76 < s < 0{,}90 \\ 1 & s \ge 0{,}90 \end{cases}$

- $\mu = 1$: tạo cạnh `SAME_AS`. Khi truy xuất, tên đồng nghĩa được dùng thay cho nhau (`ALIASES_OF`).
- $0 < \mu < 1$: tạo cạnh `POSSIBLY_SAME_AS` với giá trị $\mu$. Hai thực thể vẫn tách rời, cặp này được đưa vào danh sách chờ người duyệt.
- $\mu = 0$: hai thực thể khác nhau.

Ba luật rõ (crisp) đi cùng hàm thuộc, vì hai chuỗi giống nhau chưa chắc cùng nghĩa:

1. **Khác số thì khác thực thể:** "Nghị định 155/2020" và "Nghị định 156/2020" giống nhau 96% về ký tự nhưng có $s = 0$.
2. **Thực thể đánh số không được hợp nhất mờ:** chỉ các lớp ghi trong `Rule.types` (tiêu đề, chủ đề, chức danh, văn bản) được so; "Điều 7" và "Điều 17" không bao giờ được so.
3. **Khác nhau ở từ phủ định thì phải người duyệt:** "Quy trình xử lý vụ việc **chưa** xác định người vi phạm" và "…**đã** xác định…" có $\mu = 1$ nhưng bị hạ xuống `POSSIBLY_SAME_AS`, vì từ khác nhau nằm trong `Lexicon {name: 'polarity'}`. Luật này được thêm sau khi lần chạy đầu gộp nhầm đúng cặp này.

```cypher
// ai-service/app/knowledge_graph/cypher/09_inference.cypher (INFER_ENTITY_RESOLUTION, dòng 136-156, rút gọn)
WITH rule, pol, a, b, ea, eb,
     CASE WHEN size(a.toks) = 0 OR size(b.toks) = 0 THEN 0.0
          ELSE toFloat(shared) / (size(a.toks) + size(b.toks) - shared) END AS jaccard,
     (apoc.text.sorensenDiceSimilarity(a.f, b.f) + apoc.text.levenshteinSimilarity(a.f, b.f)) / 2.0 AS chars
WITH rule, pol, a, b, ea, eb,
     CASE WHEN a.f = b.f THEN 1.0
          WHEN a.nums <> b.nums THEN 0.0                       // luật 1: khác số
          ELSE round(CASE WHEN chars > jaccard THEN chars ELSE jaccard END, 4) END AS score
WITH rule, pol, a, b, ea, eb, score,
     CASE WHEN score <= rule.low THEN 0.0                     // hàm thuộc μ(s)
          WHEN score >= rule.high THEN 1.0
          ELSE round((score - rule.low) / (rule.high - rule.low), 4) END AS mu
WHERE mu > 0
WITH rule, ea, eb, score, mu,
     any(t IN [x IN a.toks WHERE NOT x IN b.toks] + [x IN b.toks WHERE NOT x IN a.toks]
         WHERE t IN pol.words) AS polarity                     // luật 3: từ phủ định
```

Quyết định của người duyệt được lưu thành cạnh có `method = 'manual'` (truy vấn mẫu trong `07_explore.cypher`). `INFER_ENTITY_RESOLUTION` bỏ qua các cặp đã có quyết định thủ công, nên máy không bao giờ ghi đè người duyệt.

Kết quả trên 184 thực thể thuộc bốn loại được phép hợp nhất (145 tiêu đề, 14 chủ đề, 12 chức danh, 13 văn bản pháp luật):

| Quan hệ | Độ giống $s$ | Mức thuộc $\mu$ | Thực thể A | Thực thể B | Nguyên nhân khác biệt |
| :--- | ---: | ---: | :--- | :--- | :--- |
| `SAME_AS` | 0,954 | 1 | Vẫn điều lệ, cổ phần, các loại chứng khoán khác | Vôn điều lệ, cô phân, các loại chứng khoán khác | OCR sai dấu ở hai bản Điều lệ |
| `SAME_AS` | 0,924 | 1 | Ngưửi nhụ trách quản trị Công ty và Thư ký Công ty | Người phụ trách quản trị Công ty và Thư ký Công ty | OCR |
| `SAME_AS` | 0,919 | 1 | Công nhãn viên và cũng đoàn | Công nhân viên và công đoàn | OCR |
| `SAME_AS` | 0,910 | 1 | Báo cáo tài chính, báo cáo thường niên và trách | Báo cáo tài chính, báo cáo thường niên và trách nhiệm | Tiêu đề bị cắt dòng |
| `POSSIBLY_SAME_AS` | 0,934 | 1 | Quy trình xử lý vụ việc chưa xác định người vi phạm | Quy trình xử lý vụ việc đã xác định người vi phạm | Luật phủ định chặn gộp tự động |
| `POSSIBLY_SAME_AS` | 0,877 | 0,83 | Bộ luật Lao động | Luật Lao Động | Tên chính thức và tên gọi tắt; cần người xác nhận |
| `POSSIBLY_SAME_AS` | 0,821 | 0,44 | Quyền và nghĩa vụ của Hội đồng Quản trị | Quyền và nghĩa vụ của thành viên Hội đồng Quản trị | Hai khái niệm khác nhau; người duyệt nên bác bỏ |
| `POSSIBLY_SAME_AS` | 0,764 | 0,03 | Phạm vi điều chỉnh và đối tượng áp dụng | Phạm vi và đối tượng áp dụng | Sát ngưỡng dưới |

*Bảng 4.11. Một số cặp hợp nhất mờ trên KB (đầy đủ ở Hình 4.19).*

Cả 8 cặp `SAME_AS` đều đúng khi kiểm tra bằng mắt. Trong 7 cặp chờ duyệt có cả cặp nên gộp ("Bộ luật Lao động") lẫn cặp nên bác bỏ (HĐQT và thành viên HĐQT). Đây là lý do vùng giữa của hàm thuộc phải giao cho người quyết định, không để máy gộp.

Độ giống ký tự ban đầu được tính bằng `difflib.SequenceMatcher` của Python, ngưỡng 0,80/0,92, và cho 13 cặp chờ duyệt. Khi chuyển phép suy diễn sang Cypher, độ giống đổi sang trung bình Dice và Levenshtein của APOC, ngưỡng hiệu chỉnh lại thành 0,76/0,90. Cả 8 cặp `SAME_AS` được giữ nguyên. 6 cặp chờ duyệt bị loại, và kiểm tra bằng mắt cho thấy đều là hai tiêu đề khác nhau (ví dụ "Mối quan hệ với Ban điều hành" và "Mối quan hệ với Ủy ban Kiểm toán"). Danh sách chờ duyệt vì vậy bớt 6 báo động giả.

![Hợp nhất mờ trong Neo4j Browser](assets/neo4j/neo4j_hop_nhat_mo.png)

*Hình 4.19. Mười lăm cạnh `SAME_AS` và `POSSIBLY_SAME_AS` với độ giống và mức thuộc.*

Hình dưới đặt các cặp hợp nhất vào ngữ cảnh: mỗi thực thể có cạnh `SAME_AS` hoặc `POSSIBLY_SAME_AS` được lần về tối đa 3 chunk nhắc tới nó và tài liệu chứa chunk. Hai tên gọi được hợp nhất thường đến từ hai tài liệu khác nhau (bản PDF có lỗi OCR và bản tải lên sạch), nên cạnh hợp nhất chính là cầu nối giữa các nguồn.

```cypher
MATCH p=(:Entity)-[:SAME_AS|POSSIBLY_SAME_AS]->(:Entity) RETURN p
UNION
MATCH (e:Entity) WHERE EXISTS { (e)-[:SAME_AS|POSSIBLY_SAME_AS]-() }
MATCH p=(:Document)-[:HAS_CHUNK]->(:Chunk)-[:MENTIONS]->(e)
WITH e, collect(p)[0..3] AS ps UNWIND ps AS p
RETURN p
```

![Hợp nhất thực thể nối các nguồn](assets/neo4j/neo4j_g7_hop_nhat_thuc_the.png)

*Hình 4.20. Thực thể đã hợp nhất (SAME_AS, POSSIBLY_SAME_AS) cùng chunk và tài liệu nguồn: 93 nút, 133 cạnh.*

### 4.15.7. Mâu thuẫn dữ kiện

Văn bản cũ không mất đi khi có văn bản mới, nên kho chứa nhiều khẳng định khác nhau về cùng một thuộc tính. Thuộc tính khó nhất là **vốn điều lệ**: tại một thời điểm công ty chỉ có một giá trị, nhưng kho có mười ba con số.

**Trích dữ kiện.** Với mỗi thuộc tính chỉ có một giá trị (vốn điều lệ, mệnh giá cổ phần), hàm `extract_claims` tìm câu chứa tên thuộc tính, khớp không dấu để không bỏ sót "Vôn Điều Lệ", rồi lấy số tiền đứng sau trong vòng 160 ký tự. Mỗi khẳng định thành một node `Claim`, nối về đoạn nguồn bằng `ASSERTS` để vẫn trích dẫn được.

**Kiểm tra tính hợp lý.** Nếu trong cùng đoạn có số cổ phần và mệnh giá, hệ thống kiểm tra *vốn = số cổ phần × mệnh giá*. Phép kiểm tra này bắt được một lỗi OCR thật trong phụ lục lần 5.1: "7.355.531.790.000 đồng chia thành 135.553.179 cổ phần × 10.000 đồng". Tích bằng 1.355 tỷ, không khớp. Số tiền viết bằng chữ xác nhận 7.355 tỷ là đúng, còn số cổ phần bị OCR đọc sai chữ số đầu. Dữ kiện mang cờ `lech_so_co_phan_x_menh_gia` và bị giảm một nửa độ tin cậy.

**Giải quyết.** Các khẳng định khác giá trị được xếp hạng theo năm luật ưu tiên. Đây là năm node `Rule {kind: 'conflict'}` ở mục 4.14.3; luật trước quan trọng hơn luật sau:

| Luật | Nội dung | Thuộc tính so sánh | Lý do |
| :--- | :--- | :--- | :--- |
| `R1_ban_hien_hanh` | Tài liệu hiện hành thắng tài liệu đã bị thay thế | `is_current` | Phiên bản cũ không còn hiệu lực pháp lý |
| `R2_hieu_luc_moi_hon` | Ngày hiệu lực mới hơn thắng | `effective_date` | Văn bản sau sửa đổi văn bản trước |
| `R3_nguon_tin_cay_hon` | Nguồn tin cậy hơn thắng (PDF nội bộ, upload 1,0; web 0,6) | `source_trust` | Văn bản gốc có giá trị pháp lý, trang web chỉ tóm tắt |
| `R4_gia_tri_hop_ly_hon` | Giá trị hợp lý thắng giá trị bị gắn cờ | `plausible` | Ưu tiên số liệu nhất quán nội tại |
| `R5_do_tin_cay_trich_xuat` | Độ tin cậy trích xuất cao hơn xếp trước, nhưng không đủ để loại bên kia | `confidence` | Chỉ dùng để xếp thứ tự |

*Bảng 4.12. Luật giải quyết mâu thuẫn.*

Truy vấn `INFER_CONFLICTS` hiện thực thứ tự ưu tiên bằng phép so sánh theo thứ tự từ điển. Mỗi dữ kiện có một khóa là danh sách giá trị của các thuộc tính trên, xếp theo `priority` của luật. Dữ kiện có khóa lớn nhất thắng. Lý do loại một dữ kiện là luật quyết định đầu tiên mà bên thắng hơn hẳn bên thua:

```cypher
// ai-service/app/knowledge_graph/cypher/09_inference.cypher (INFER_CONFLICTS, dòng 210-228)
MATCH (r:Rule {kind: 'conflict'})
WITH r ORDER BY r.priority
WITH collect(r) AS rules
MATCH (x:Claim)
WITH rules, x, [r IN rules | coalesce(x[r.property], '')] AS rank
ORDER BY x.attribute, rank DESC, x.claim_id
WITH rules, x.attribute AS attribute, collect(x) AS ranked
WITH rules, ranked, head(ranked) AS winner
UNWIND ranked AS x
WITH winner, x,
     head([r IN rules WHERE r.decisive
           AND coalesce(winner[r.property], '') > coalesce(x[r.property], '')]) AS decided_by
SET x.status = CASE WHEN x.value = winner.value THEN 'accepted'
                    WHEN decided_by IS NULL THEN 'unresolved'
                    ELSE 'superseded' END
WITH winner, x, decided_by
WHERE x.value <> winner.value
MERGE (x)-[c:CONFLICTS_WITH]->(winner)
SET c.resolution = x.status, c.reason = coalesce(decided_by.id, 'khong_phan_dinh_duoc')
```

Giá trị thắng có trạng thái `accepted`. Giá trị thua có trạng thái `superseded` và một cạnh `CONFLICTS_WITH` ghi luật đã quyết định. Khi không luật nào phân định được, cả hai có trạng thái `unresolved` và được đưa ra cho người duyệt. Câu trả lời không bao giờ tự chọn ngẫu nhiên.

| Ngày hiệu lực | Nguồn | Vốn điều lệ (đồng) | Trạng thái | Luật quyết định | Cờ |
| :--- | :--- | ---: | :--- | :--- | :--- |
| (không có) | Trang web "Giới thiệu chung" | 28.500.000.000 | superseded | `R2_hieu_luc_moi_hon` | |
| 12/06/2012 | Phụ lục sửa đổi lần 1.2 | 5.025.000.000.000 | superseded | `R2_hieu_luc_moi_hon` | |
| 18/02/2013 | Phụ lục sửa đổi lần 2.2 | 5.253.409.090.000 | superseded | `R2_hieu_luc_moi_hon` | khớp không dấu |
| 27/06/2014 | Phụ lục sửa đổi lần 6 | 5.313.263.220.000 | superseded | `R2_hieu_luc_moi_hon` | |
| 26/04/2016 | Phụ lục sửa đổi lần 1.1 | 5.381.601.170.000 | superseded | `R2_hieu_luc_moi_hon` | khớp không dấu |
| 23/06/2017 | Phụ lục sửa đổi lần 3.2 | 5.431.327.770.000 | superseded | `R2_hieu_luc_moi_hon` | |
| 28/08/2019 | Phụ lục sửa đổi lần 8.1 | 7.229.246.040.000 | superseded | `R2_hieu_luc_moi_hon` | |
| 17/06/2020 | Phụ lục sửa đổi (lần khác) | 7.267.938.180.000 | superseded | `R2_hieu_luc_moi_hon` | |
| 2021 | Điều lệ công ty 2021 (upload) | 7.267.938.180.000 | superseded | `R2_hieu_luc_moi_hon` | |
| 15/08/2022 | Phụ lục sửa đổi lần 2 | 7.274.618.790.000 | superseded | `R2_hieu_luc_moi_hon` | |
| 05/09/2024 | Phụ lục sửa đổi lần 5.1 | 7.355.531.790.000 | superseded | `R2_hieu_luc_moi_hon` | lệch số cổ phần × mệnh giá |
| 2025 | Điều lệ công ty 2025 | 10.623.648.220.000 | superseded | `R1_ban_hien_hanh` | |
| **2026** | **Điều lệ công ty 2026** | **13.074.049.490.000** | **accepted** | | |

*Bảng 4.13. Mười bốn khẳng định về vốn điều lệ trong KB và kết quả giải quyết mâu thuẫn.*

Điều lệ 2025 bị loại theo R1 vì đã bị Điều lệ 2026 thay thế ở bước chuỗi phiên bản (mục 4.15.3). Các khẳng định còn lại bị loại theo R2. Giá trị được chọn có thể kiểm tra chéo: Điều lệ 2026 (trang 8) ghi 1.307.404.949 cổ phần × 10.000 đồng = 13.074.049.490.000 đồng, khớp đúng.

![Mâu thuẫn vốn điều lệ trong Neo4j Browser](assets/neo4j/neo4j_von_dieu_le.png)

*Hình 4.21. Các khẳng định về vốn điều lệ: nguồn, ngày hiệu lực, giá trị, trạng thái, độ tin cậy và luật đã quyết định.*

Vì lý do loại là `id` của một node `Rule`, KB tự giải thích được kết luận của mình. Truy vấn dưới đây (trong `07_explore.cypher`) trả lời câu hỏi "vì sao giá trị này bị loại" bằng cách nối từng dữ kiện thua tới luật đã loại nó:

```cypher
MATCH (ld:Document)-[:HAS_CHUNK]->(:Chunk)-[:ASSERTS]->(loser:Claim)-[c:CONFLICTS_WITH]->(winner:Claim)
MATCH (rule:Rule {id: c.reason})
RETURN DISTINCT loser.value AS gia_tri_bi_loai, ld.title AS nguon_bi_loai, ld.effective_date AS hieu_luc,
       winner.value AS gia_tri_duoc_chon, rule.id AS luat ORDER BY coalesce(hieu_luc, '')
```

![Vì sao các giá trị vốn điều lệ bị loại](assets/neo4j/neo4j_vi_sao_bi_loai.png)

*Hình 4.22. Giải thích kết luận: mỗi giá trị vốn điều lệ bị loại, nguồn, giá trị được chọn và luật đã loại nó.*

Nhìn dưới dạng đồ thị, 14 khẳng định về vốn điều lệ tạo thành một hình sao: khẳng định được chấp nhận (Điều lệ 2026) ở giữa, 13 khẳng định cũ hơn nối vào bằng cạnh `CONFLICTS_WITH`, và mỗi khẳng định lần ngược được về chunk (`ASSERTS`) và tài liệu (`HAS_CHUNK`) đã nêu ra nó. Đây là bằng chứng truy vết mà công cụ `kb_attribute` của tác tử dùng để trích dẫn (Chương 5).

```cypher
MATCH p=(:Document)-[:HAS_CHUNK]->(:Chunk)-[:ASSERTS]->(:Claim {attribute:'Vốn điều lệ'}) RETURN p
UNION
MATCH p=(:Claim {attribute:'Vốn điều lệ'})-[:CONFLICTS_WITH]->(:Claim) RETURN p
```

![Mâu thuẫn vốn điều lệ dạng đồ thị](assets/neo4j/neo4j_g6_khang_dinh_von.png)

*Hình 4.23. Khẳng định vốn điều lệ: Claim, chunk, tài liệu và cạnh CONFLICTS_WITH: 41 nút, 41 cạnh.*


Dãy giá trị tăng đều theo ngày hiệu lực là bằng chứng độc lập cho thấy quy tắc ngày hiệu lực ở mục 4.15.3 đúng. Nếu ngày bị gán sai, dãy sẽ không đơn điệu. Giá trị 28,5 tỷ trên trang giới thiệu là dữ kiện lịch sử năm 2003 nằm trong một đoạn kể lại quá trình hình thành công ty. Khẳng định này không có ngày hiệu lực nên được xếp cũ nhất và bị loại theo R2. Nếu không bị R2 loại, nó cũng thua theo R3 vì đến từ nguồn web. Mệnh giá cổ phần (10.000 đồng) xuất hiện ở 18 đoạn và không có mâu thuẫn, nên mọi khẳng định đều được chấp nhận.

Tác tử hỏi đáp (Chương 5) dùng trực tiếp kết quả này. Câu hỏi "Vốn điều lệ hiện nay là bao nhiêu?" được trả lời từ `Claim` đã chấp nhận, kèm trích dẫn và các giá trị cũ đã bị thay thế, thay vì để truy xuất văn bản chọn ngẫu nhiên một phụ lục cũ.

## 4.16. Luồng RAG kết hợp KB

### 4.16.1. Ba bước

RAG kết nối KB qua ba bước, cài trong `RAGService.retrieve_hits` (`ai-service/app/rag_service.py`, dòng 83-149):

1. **Truy xuất vector:** câu hỏi được nhúng (E5-Small), tìm 60 ứng viên trong Qdrant.
2. **Truy xuất đồ thị:** tìm thực thể trong câu hỏi, cộng tên đồng nghĩa (`SAME_AS`) và thực thể gần nghĩa theo vector; lấy các đoạn nhắc đến chúng; mở rộng từ 5 đoạn vector tốt nhất theo cạnh `REFERENCES` và thực thể chung.
3. **Trộn và lọc:** trộn hai danh sách bằng Reciprocal Rank Fusion (RRF, trọng số đồ thị 0,2), chấm lại bằng cross-encoder, rồi qua cổng bằng chứng. Không đủ căn cứ thì từ chối.

![RAG kết nối KB: IN và OUT](assets/vp/H4_7_rag_noi_kb.png)

*Hình 4.24. Biểu đồ tuần tự RAG nối KB: truy xuất vector và đồ thị, trộn RRF, chấm lại, cổng bằng chứng.*

### 4.16.2. Mã nguồn gắn với luồng

**Điểm nối giữa ai-service và Neo4j.** Toàn bộ truy xuất đồ thị đi qua một chuỗi đối tượng duy nhất:

| Bước | Vị trí trong mã | Việc làm |
| ---: | :--- | :--- |
| 1 | `ai-service/app/config.py:109` | Đọc `NEO4J_URI` (compose đặt `bolt://neo4j:7687`), `NEO4J_USER`, `NEO4J_PASSWORD` |
| 2 | `ai-service/app/knowledge_graph/service.py:28-46` (`get_store`) | Tạo một `Neo4jStore` dùng chung, kiểm tra kết nối, nạp lược đồ, bản thể và luật |
| 3 | `ai-service/app/knowledge_graph/store.py:14` | Mở driver Bolt bằng `GraphDatabase.driver` |
| 4 | `ai-service/app/knowledge_graph/store.py:28-30` (`Neo4jStore._run`) | Mọi truy vấn chạy trong một giao dịch `execute_write` |
| 5 | `ai-service/app/knowledge_graph/schema.py` | Ánh xạ tên truy vấn sang câu Cypher đọc từ các tệp `.cypher` |
| 6 | `ai-service/app/rag_service.py:83-149` (`RAGService.retrieve_hits`) | Gọi Qdrant và đồ thị, trộn RRF, chấm lại |

*Bảng 4.14. Chuỗi kết nối từ cấu hình đến truy vấn Cypher.*

Trong `retrieve_hits`, câu hỏi đi song song vào hai kho rồi được trộn:

```python
# ai-service/app/rag_service.py (retrieve_hits, dòng 109-141, rút gọn)
vector_hits = self.retriever.search(query=cleaned_query, top_k=candidate_k, document_id=document_id,
                                    min_score=0.0, use_reranker=False,
                                    query_vector=query_vector, allowed_roles=allowed_roles)
graph_hits = graph_search(cleaned_query, limit=max(settings.GRAPH_SEARCH_LIMIT, top_k * 4),
                          document_id=document_id, source_type=self.graph_source_type,
                          query_vector=query_vector,
                          seed_chunk_ids=[hit["chunk_id"] for hit in vector_hits[: settings.GRAPH_EXPAND_SEEDS]
                                          if hit.get("chunk_id")],
                          allowed_roles=allowed_roles)
hits = self._fuse_hits(vector_hits, graph_hits, graph_weight=graph_weight)        # RRF
head = reranker.rerank(cleaned_query, hits[: settings.RERANK_CANDIDATES])         # cross-encoder
```

Phía đồ thị, `graph_search` gom tên thực thể từ bốn nguồn rồi gọi truy vấn `GRAPH_CANDIDATES`:

```python
# ai-service/app/knowledge_graph/service.py (graph_search, dòng 196-230, rút gọn)
names = {entity["name"] for entity in extract_entities(question)}           # theo bản thể
for name in lookup(KB):                                                      # ENTITY_NAMES
    if re.search(rf"(?<!\w){re.escape(fold_text(name))}(?!\w)", fold_text(question)):
        names.add(name)
names.update(similar(query_vector, settings.GRAPH_ENTITY_MIN_SCORE))         # SIMILAR_ENTITIES
names.update(aliases(sorted(names)))                                         # ALIASES_OF (SAME_AS)
rows.extend(store.graph_candidates(names=sorted(names), kb_ids=(KB,), limit=limit,
                                   min_confidence=settings.GRAPH_MIN_MENTION_CONFIDENCE, **filters))
```

Truy vấn `GRAPH_CANDIDATES` áp dụng mọi kết quả xử lý tích hợp ở mục 4.15 ngay trong điều kiện lọc:

```cypher
// ai-service/app/knowledge_graph/cypher/05_retrieval.cypher (GRAPH_CANDIDATES, dòng 16-26, lược dòng 25)
MATCH (seed:Entity) WHERE seed.name IN $names
MATCH (seed)-[:RELATES_TO*0..1]-(e:Entity)<-[m:MENTIONS]-(c:Chunk)<-[:HAS_CHUNK]-(d:Document)
MATCH (kb:KnowledgeBase)-[:HAS_DOCUMENT]->(d)
WHERE kb.kb_id IN $kb_ids
  AND coalesce(m.confidence, 1.0) >= $min_confidence          // không chắc chắn
  AND (seed = e OR NOT EXISTS { MATCH (:EntityType {name: seed.type, local: true}) })  // bản thể
  AND coalesce(d.is_current, true) AND d.duplicate_of IS NULL  // phiên bản, trùng lặp
  AND ($source_type IS NULL OR d.source_type = $source_type)
  AND ($roles IS NULL OR any(role IN coalesce(d.allowed_roles, [])
       WHERE role IN $roles OR role = '*'))                    // phân quyền theo SourceType
```

RAG dùng toàn bộ KB: tài liệu tải lên, KB1 và KB2. Quyền đọc của KB1 và KB2 lấy từ `SourceType.default_roles` (tài liệu công khai, mọi vai trò đều đọc được). Mỗi trích dẫn mang `source_type` và `source_uri`: tài liệu tải lên mở bằng trình xem PDF có tô vàng, trang web KB2 mở bằng liên kết gốc, PDF của KB1 hiện tên và đường dẫn tệp.

Đồ thị là kênh bổ sung. Khi Neo4j không chạy hoặc câu hỏi không có thực thể nào, `graph_search` trả về danh sách rỗng và RAG chạy bằng vector (graceful degradation). Đoạn nào lấy từ đồ thị cũng phải qua cùng cổng bằng chứng như đoạn lấy từ vector: **có trích dẫn mới trả lời, không có thì từ chối**.

### 4.16.3. Truy vết một câu hỏi

Script `ai-service/scripts/23_trace_question.py` chạy câu hỏi qua đúng các đối tượng mà API `POST /api/v1/chat/ask` dùng, với vai trò `EMPLOYEE`. Script ghi lại mọi truy vấn Cypher đã gửi, tham số và các hàng Neo4j trả về; kết quả đầy đủ ở `ai-service/data/eval/results/trace/trace_question.md`. Bảng dưới tóm tắt câu hỏi "Ngày 10/6/2015 công ty đổi tên thành gì?". Đáp án chỉ có trên một trang web của KB2, không có trong tài liệu tải lên nào.

| # | Thành phần | Truy vấn / lời gọi | Tham số chính | Kết quả |
| ---: | :--- | :--- | :--- | :--- |
| 1 | Tác tử | `SELECT_AGENT_RULE` | câu hỏi 9 từ có nghĩa, không thực thể, chưa thử công cụ | `R7_mac_dinh_vector` |
| 2 | RAG, vector | `VectorRetriever.search` (Qdrant) | 60 ứng viên | Không đoạn nào qua cổng bằng chứng |
| 3 | Tác tử | `SELECT_AGENT_RULE` | `last_answered = false`, đã thử `flat_rag` | `R8_thu_lai_mo_rong` |
| 4 | Đồ thị | `ENTITY_NAMES`, `SIMILAR_ENTITIES`, `ALIASES_OF` | tên thực thể của KB, vector câu hỏi | 291 tên để so; 5 thực thể gần nghĩa; 3 tên đồng nghĩa |
| 5 | Đồ thị | `GRAPH_CANDIDATES` | `names` gồm `10/6/2015`, `roles = ['EMPLOYEE']` | 12 đoạn; đoạn đầu là trang "Giới thiệu chung – Masan Consumer" (KB2) |
| 6 | Đồ thị | `EXPAND_REFERENCES`, `EXPAND_SHARED_ENTITIES` | 5 đoạn vector tốt nhất | 2 và 0 đoạn |
| 7 | RAG | `_fuse_hits` (RRF), cross-encoder | 60 đoạn vector + 14 đoạn đồ thị | 72 ứng viên |
| 8 | RAG | `select_evidence` | | Chọn đoạn KB2 (hạng 61/72) vì khớp đúng mốc "10/6/2015" |
| 9 | Tác tử | `SELECT_AGENT_RULE` | `last_answered = true` | `R2_tra_loi_xong` |

*Bảng 4.15. Truy vết câu hỏi "Ngày 10/6/2015 công ty đổi tên thành gì?" qua tác tử, Qdrant và Neo4j.*

Đoạn được chọn được đưa cho LLM (`gemini-3.5-flash`), và câu trả lời sinh ra là "Ngày 10/6/2015, công ty thay đổi tên thành 'CÔNG TY CỔ PHẦN HÀNG TIÊU DÙNG MASAN' [1]", với [1] trỏ tới trang web nguồn. Bản truy vết cũng cho thấy một điểm cần nói rõ: đoạn đúng đứng hạng 61 sau RRF, vì trọng số đồ thị chỉ 0,2 và các đoạn upload chiếm đầu bảng. Đoạn đó được giữ là nhờ cổng bằng chứng nhận ra mốc thời gian khớp đúng. Như vậy đóng góp của đồ thị ở câu hỏi này nằm ở việc **đưa đoạn đúng vào tập ứng viên**, không phải ở thứ hạng.

Với câu "Vốn điều lệ của công ty là bao nhiêu?", tác tử không truy xuất văn bản. Luật `R3_thuoc_tinh_mot_gia_tri` gọi `ATTRIBUTE_VALUES`, truy vấn trả 14 dữ kiện kèm trạng thái và luật đã quyết định. Câu trả lời là giá trị được chấp nhận 13.074.049.490.000 đồng theo Điều lệ 2026 (KB1), kèm các giá trị cũ bị thay thế, mỗi giá trị có trích dẫn trang PDF.

### 4.16.4. Dạng đầu ra của KB

![Dạng KB output một trang](assets/vp/H4_6_kb_output_mot_trang.png)

*Hình 4.25. Bản ghi KB của một tài liệu dạng đối tượng: KnowledgeBase → Document → Chunk → Entity và các quan hệ.*

Bản ghi này là hợp đồng dữ liệu giữa tầng nạp và tầng RAG. Mọi trường cần cho trích dẫn (`page_start`, `page_end`, `section_path`, `source_uri`) và cho kiểm soát chất lượng (`content_hash`, `version`, `is_current`, `confidence`) đều nằm trong cùng một bản ghi.

## 4.17. Cơ chế cập nhật KB

### 4.17.1. Bốn tình huống

KB thay đổi theo hai cách: **nguồn thay đổi** (tài liệu mới, sửa, xóa) và **bộ trích xuất thay đổi** (sửa luật, thêm alias). Đồ án xử lý cả hai:

| Tình huống | Phát hiện | Hành động trên đồ thị | Mã nguồn |
| :--- | :--- | :--- | :--- |
| Nguồn mới | Không có `Document` hiện hành cùng `source_uri` | Ghi mới (`insert`) | `pipeline.apply_record` |
| Nguồn không đổi | Cùng `source_uri`, cùng `content_hash` | Bỏ qua (`skip`), không ghi gì | `pipeline.plan_update` |
| Nguồn bị sửa | Cùng `source_uri`, khác `content_hash` | Bản cũ `is_current=false`; bản mới `version+1`, cạnh `NEW_VERSION_OF` | `SUPERSEDE_DOCUMENT`, `LINK_VERSION` |
| Nguồn bị xóa | Có trong KB nhưng không còn trong thư mục | `is_current=false`, `superseded_reason='source_removed'`; giữ lịch sử | `RETIRE_MISSING` |
| Bộ trích xuất thay đổi | Người vận hành chạy lại | Dựng lại mọi thực thể và cạnh dẫn xuất từ chunk đã lưu, không OCR lại; giữ quyết định thủ công | `scripts/13_reindex_graph_entities.py` |
| Tri thức hoặc luật thay đổi | Sửa tệp `00_ontology.cypher` hoặc `08_rules.cypher` | Nạp lại bản thể và luật trong một giao dịch khi khởi động; chạy lại suy diễn | `seed_knowledge`, `maintain` |

*Bảng 4.16. Cơ chế cập nhật KB.*

Hash được tính trên **văn bản đã trích**, không trên byte của tệp. Một PDF được quét lại nhưng nội dung không đổi không tạo phiên bản mới.

```python
# ai-service/app/knowledge_graph/pipeline.py (apply_record, dòng 23-36)
current = store.find_current(doc["source_uri"]) if update else None
action = plan_update(current, doc["content_hash"]) if update else "insert"
if action == "skip":
    return {"action": "skip", "doc_id": current["doc_id"], "chunks": 0}
if action == "new_version":
    old_id = store.supersede(doc["source_uri"])        # bản cũ: is_current = false
    doc["version"] = int(current.get("version", 1)) + 1
store.upsert_record(kb_id, f"Kho {kb_id}", record)      # + lan truyền sang KB đã gộp
if old_id:
    store.link_version(old_id, doc["doc_id"])          # (mới)-[:NEW_VERSION_OF]->(cũ)
```

Sau mỗi lần nạp, hệ thống ghi một node `IngestRun` (số tài liệu thêm mới, bỏ qua, phiên bản mới, bị loại, lỗi). Đây là nhật ký kiểm toán của KB. Các bước xử lý tích hợp ở mục 4.15 chạy lại sau mỗi lần cập nhật bằng `--maintain`, vì một tài liệu mới có thể tạo trùng lặp hoặc mâu thuẫn mới.

Một lần cập nhật đầy đủ là một lệnh: `python scripts/10_build_neo4j_kb.py --pdf data/documents --kb KB1 --update --prune --maintain`.

### 4.17.2. Kiểm chứng trên Neo4j thật

Script `ai-service/scripts/19_demo_kb_update.py` chạy đủ bốn tình huống trên một KB thử (`KB_DEMO`, không gộp vào KB chính) với một tệp `Phu_luc_demo.pdf` có nội dung thay đổi theo thời gian:

| Bước | Thao tác | Kết quả ghi nhận trên Neo4j |
| ---: | :--- | :--- |
| 1 | Đặt tệp = phụ lục lần 2 (2022), nạp | `insert`; v1 hiện hành, 2 chunk |
| 2 | Nạp lại, không đổi tệp | `skip`; không có node mới |
| 3 | Thay tệp bằng phụ lục lần 5.1 (2024), nạp | `new_version`; v1 `is_current=false` (`content_changed`), v2 hiện hành, cạnh v2 → v1 |
| 4 | Truy xuất "Vốn điều lệ" trên `KB_DEMO` | Chỉ trả về chunk của v2 |
| 5 | Xóa tệp, nạp với `--prune` | v2 `is_current=false` (`source_removed`); lịch sử v1, v2 vẫn còn |
| | Nhật ký | 4 node `IngestRun`: (1,0,0,0), (0,1,0,0), (0,0,1,0), (0,0,0,1) theo thứ tự thêm mới, bỏ qua, phiên bản mới, bị loại |

*Bảng 4.17. Kết quả chạy thử cơ chế cập nhật ngày 15/11/2026.*

Khi bộ trích xuất được sửa sau đánh giá ở mục 4.18, script 13 dựng lại toàn bộ thực thể và cạnh của 1.665 chunk mà không cần OCR lại 395 trang PDF.

## 4.18. Đánh giá cơ sở tri thức

### 4.18.1. Đánh giá KB khác đánh giá mô hình thế nào

Mô hình nhúng được đánh giá bằng một con số trên một bộ câu hỏi (MRR, Recall@k). KB là một cấu trúc dữ liệu, nên cần nhiều góc nhìn. Đồ án đánh giá KB theo sáu nhóm chỉ số, đều tính được bằng truy vấn Cypher trong `06_quality.cypher` hoặc bằng nhãn thủ công:

| Nhóm | Câu hỏi | Chỉ số | Cách đo |
| :--- | :--- | :--- | :--- |
| Quy mô | KB có những gì? | Số node theo nhãn, số cạnh theo kiểu | `Q_SIZE` |
| Độ phủ | Tri thức có được trích ra không? | Tỷ lệ chunk có ít nhất một thực thể | `Q_COVERAGE` |
| Toàn vẹn | Cấu trúc có hỏng không? | Chunk mồ côi, tài liệu rỗng, dẫn chiếu chéo tài liệu, phiên bản cũ vẫn hiện hành | `Q_INTEGRITY` |
| Nhất quán | Các nguồn có khớp nhau không? | Số bản trùng, cặp hợp nhất, cặp chờ duyệt, dữ kiện chưa phân định | `Q_CONSISTENCY` |
| Độ chính xác | Thực thể trích ra có đúng không? | Precision theo phương pháp trích xuất | Mẫu phân tầng, gán nhãn thủ công |
| Hữu ích | KB có giúp trả lời tốt hơn không? | MRR, Recall@k, tỷ lệ đạt của RAG có và không có đồ thị | `15_run_eval.py` |

*Bảng 4.18. Khung đánh giá KB.*

Lệnh chạy: `python scripts/18_evaluate_kb.py`. Kết quả ghi ra `data/eval/results/kb_quality.json`.

### 4.18.2. Quy mô, độ phủ, toàn vẹn và nhất quán

**Quy mô.** KB có 2.205 nút và 8.632 cạnh thuộc 20 kiểu. Tầng dữ liệu gồm 1.665 nút `Chunk`, 291 nút `Entity`, 52 nút `Document`, 32 nút `Claim` và 3 nút `KnowledgeBase`. Tầng bản thể và luật gồm 82 `Alias`, 35 `Concept`, 12 `ExtractionMethod`, 9 `Rule`, 9 `AgentRule`, 6 `EntityType`, 4 `SourceType`, 3 `Lexicon` và 2 `Attribute`.

| Kiểu cạnh | Số lượng | Kiểu cạnh | Số lượng |
| :--- | ---: | :--- | ---: |
| `MENTIONS` | 4.374 | `OF_ATTRIBUTE` | 32 |
| `HAS_CHUNK` | 1.665 | `CONFLICTS_WITH` | 13 |
| `APPLIES_TO` | 1.394 | `SIMILAR_TO` | 10 |
| `RELATES_TO` | 581 | `SAME_AS` | 8 |
| `REFERENCES` | 204 | `DUPLICATE_OF` | 7 |
| `HAS_DOCUMENT` | 97 | `POSSIBLY_SAME_AS` | 7 |
| `ALIAS_OF` | 82 | `MERGED_INTO` | 2 |
| `FROM_SOURCE` | 52 | `NEW_VERSION_OF` | 2 |
| `INSTANCE_OF` | 35 | `DESCRIBES` | 2 |
| `REALIZES` | 33 | `ASSERTS` | 32 |

*Bảng 4.19. Quy mô KB (đếm bằng `Q_SIZE`, 22/11/2026).*

**Độ phủ theo nguồn.** Độ phủ thực thể là tỷ lệ chunk có ít nhất một cạnh `MENTIONS`; độ phủ ngữ nghĩa chỉ tính thực thể mang nghĩa (bỏ số điều, ngày tháng).

| Nguồn | Tài liệu | Chunk | Độ phủ thực thể | Độ phủ ngữ nghĩa | Thực thể/chunk |
| :--- | ---: | ---: | ---: | ---: | ---: |
| PDF nội bộ (KB1) | 35 | 1.313 | 81,7% | 77,9% | 2,63 |
| Trang web (KB2) | 10 | 31 | 54,8% | 41,9% | 0,94 |
| Tài liệu tải lên | 7 | 321 | 84,4% | 83,8% | 2,78 |

*Bảng 4.20. Độ phủ thực thể theo nguồn (`Q_COVERAGE`).*

Nguồn web có độ phủ thấp nhất (54,8%) vì các trang giới thiệu viết văn xuôi, ít dẫn chiếu "Điều N", ít chức danh và tên văn bản mà bộ trích xuất theo luật nhận ra. Hai nguồn văn bản quy phạm đạt trên 80%.

**Toàn vẹn và nhất quán.**

| Chỉ số | Giá trị | Ý nghĩa |
| :--- | ---: | :--- |
| Chunk mồ côi, tài liệu rỗng, tài liệu không thuộc KB nào | 0, 0, 0 | Cấu trúc tài liệu → chunk → KB không đứt gãy |
| Thực thể mồ côi, dữ kiện mồ côi | 0, 0 | Mọi thực thể và dữ kiện đều có chunk làm nguồn |
| Dẫn chiếu `REFERENCES` sang tài liệu khác | 0 | "Điều 11" chỉ nối tới Điều 11 của cùng văn bản |
| Phiên bản cũ vẫn hiện hành | 0 | Cơ chế cập nhật (mục 4.17) không để sót bản cũ |
| Tài liệu trùng (`DUPLICATE_OF`) | 7 | Bản PDF trùng bản upload, chỉ giữ một bản cho truy xuất |
| Cặp thực thể đã hợp nhất (`SAME_AS`) / chờ duyệt (`POSSIBLY_SAME_AS`) | 8 / 7 | Hợp nhất mờ, mục 4.15.6 |
| Dữ kiện: chấp nhận / bị thay thế / nghi vấn / chưa phân định | 19 / 13 / 0 / 0 | Mọi mâu thuẫn số liệu đều đã có kết luận, mục 4.15.7 |

*Bảng 4.21. Toàn vẹn và nhất quán của KB (`Q_INTEGRITY`, `Q_CONSISTENCY`).*

Một điểm cần lưu ý: trong 581 cạnh `RELATES_TO` giữa các thực thể, 553 cạnh (95,2%) có độ tin cậy dưới 0,2, tức chỉ dựa trên một hai lần cùng xuất hiện. Đây là lý do truy xuất đồ thị dùng ngưỡng độ tin cậy (`GRAPH_MIN_MENTION_CONFIDENCE`) thay vì đi theo mọi cạnh.

### 4.18.3. Độ chính xác trích xuất

Precision được đo trên **mẫu phân tầng**: rút ngẫu nhiên tối đa 15 cạnh `MENTIONS` cho mỗi phương pháp trích xuất (hạt giống 13), kèm 140 ký tự ngữ cảnh quanh vị trí khớp. Mỗi mẫu được gán nhãn đúng hoặc sai. Precision chung được tính có trọng số theo số lượng cạnh của từng phương pháp trong KB, vì phương pháp phổ biến ảnh hưởng nhiều hơn.

| Phương pháp | Cách nhận | Độ tin cậy gán | Lượt nhắc trong KB | Mẫu gán nhãn | Precision |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `alias_full` | Khớp đủ tên hoặc bí danh có dấu | 0,90 | 1.994 | 15 | 1,000 |
| `heading` | Tiêu đề mục (Chương, Điều có tên) | 0,60 | 768 | 15 | 0,867 |
| `regex_article` | Mẫu "Điều N" | 0,95 | 654 | 15 | 1,000 |
| `alias_folded` | Khớp không dấu (chữ OCR lỗi) | 0,60 | 558 | 15 | 1,000 |
| `gazetteer_law` | Danh mục tên luật | 0,90 | 208 | 15 | 1,000 |
| `regex_date` | Ngày tháng | 0,95 | 78 | 15 | 1,000 |
| `alias_abbrev` | Từ viết tắt (HĐQT, ĐHĐCĐ) | 0,75 | 55 | 15 | 1,000 |
| `alias_en` | Bí danh tiếng Anh | 0,85 | 47 | 15 | 1,000 |
| `regex_decree` | Số hiệu nghị định | 0,95 | 7 | 4 | 1,000 |
| `regex_law` | Số hiệu luật | 0,70 | 5 | 3 | 0,667 |
| **Tổng** | | | **4.374** | **127** | **0,976** |

*Bảng 4.22. Precision trích xuất theo phương pháp (mẫu `kb_entity_sample_v2.json`, precision chung có trọng số).*

Precision chung đạt **0,976**. Lần gán nhãn đầu (trước khi sửa bộ trích xuất) cho 0,911; mười lỗi tìm được khi gán nhãn đã được sửa (ví dụ "Công ty Cổ phần" bị nhận nhầm là chủ đề cổ phần, "Kỷ luật lao động" bị nhận là tên luật, tiêu đề rác từ mục lục), rồi rút một mẫu mới để đo lại. Trên mẫu mới, 127 lượt nhắc được gán nhãn; sau khi sửa vẫn trích ra đủ 127, không mất lượt nhắc đúng nào (0).

Hai phương pháp dưới mức tuyệt đối có lý do rõ ràng. `heading` đạt 0,867: còn sót tiêu đề chung chung như "Nội dung" và câu văn bị nhận nhầm thành tiêu đề. `regex_law` đạt 0,667 nhưng chỉ có 3 lượt nhắc, nên một lỗi đã kéo con số xuống. Độ tin cậy gán sẵn cho từng phương pháp phản ánh đúng thứ tự này: `heading` và `alias_folded` được gán 0,6, thấp hơn các phương pháp theo mẫu cứng (0,9–0,95). Riêng `alias_folded` (khớp không dấu cho chữ OCR lỗi) đạt precision 1,0 trên mẫu, cho thấy hạ độ tin cậy để thận trọng là đúng nhưng chưa cần loại bỏ phương pháp này.

### 4.18.4. Đóng góp của KB cho hỏi đáp

Bộ 26 câu hỏi (18 câu có đoạn đúng, 8 câu phải từ chối) được chạy với ba chiến lược truy xuất, ở hai ngưỡng độ tin cậy lượt nhắc của đồ thị:

| Cấu hình | Ngưỡng tin cậy | MRR | Recall@1 | Recall@3 | Tỷ lệ đạt |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Chỉ vector (`flat_rag`) | — | 0,676 | 0,611 | 0,778 | 73,1% |
| Chỉ đồ thị (`graph_rag`) | 0 | 0,222 | 0,167 | 0,278 | 38,5% |
| Chỉ đồ thị (`graph_rag`) | 0,7 | 0,296 | 0,222 | 0,389 | 50,0% |
| Lai vector + đồ thị (`hybrid_rag`) | 0 | 0,668 | 0,611 | 0,722 | 69,2% |
| Lai vector + đồ thị (`hybrid_rag`) | 0,7 | 0,745 | 0,667 | 0,833 | 69,2% |

*Bảng 4.23. Đóng góp của đồ thị cho truy xuất (`15_run_eval.py`, 15/11/2026, chế độ trích đoạn không LLM).*

Ba nhận xét. Thứ nhất, **đồ thị đứng một mình yếu** (MRR 0,296): truy xuất qua thực thể bỏ lỡ các câu hỏi không chứa thực thể, và nhãn đoạn đúng chỉ trỏ vào tài liệu upload (mục 4.18.5). Thứ hai, **ghép đồ thị với vector có ích cho xếp hạng**: MRR tăng từ 0,676 lên 0,745, Recall@1 từ 0,611 lên 0,667, Recall@3 từ 0,778 lên 0,833. Tỷ lệ đạt đầu–cuối của cấu hình lai (69,2%) vẫn thấp hơn vector (73,1%) một câu, nên lợi ích chủ yếu nằm ở thứ hạng đoạn đúng. Thứ ba, **xử lý không chắc chắn có tác dụng đo được**: chỉ dùng lượt nhắc có độ tin cậy từ 0,7 nâng MRR của đồ thị từ 0,222 lên 0,296 và của cấu hình lai từ 0,668 lên 0,745. Đây là bằng chứng định lượng cho việc gắn độ tin cậy vào từng phép trích xuất ở mục 4.15.5.

**Ablation có/không có KB trên bộ 100 câu.** Bộ 26 câu chỉ có nhãn trỏ vào tài liệu upload, nên không đo được phần tri thức chỉ có trong KB. Bộ mở rộng `eval_questions_kb.json` (script `24_build_kb_questions.py`) giữ nguyên 26 câu cũ và sinh thêm 74 câu từ cấu trúc KB. Đoạn đúng của các câu sinh thêm được biết ngay khi sinh, không phải gán tay:

- `dieu_khoan_upload` (30 câu): "Theo <tài liệu>, Điều N (<tên điều>) quy định những gì?", với tài liệu upload; đoạn đúng là các chunk của điều đó.
- `dieu_khoan_kb1` (20 câu): cùng mẫu, với 35 PDF của KB1, vốn chỉ có trong Neo4j, không có trong Qdrant.
- `kb2_web` (15 câu): sự kiện theo mốc thời gian trên trang web KB2.
- `thuoc_tinh` (2 câu): vốn điều lệ và mệnh giá cổ phần, đoạn đúng là đoạn của dữ kiện được chấp nhận.
- `out_of_scope` (15 câu, gồm 8 câu cũ): phải từ chối.

Cấu hình "không có KB" là `flat_rag`: chỉ vector Qdrant của tài liệu upload. Cả bốn cấu hình chạy không LLM (`25_eval_by_group.py`, 23/11/2026).

| Nhóm câu hỏi | Số câu | Không KB (`flat_rag`) | Chỉ KB (`graph_rag`) | Lai (`hybrid_rag`) | Tác tử |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 26 câu gốc (có đáp án) | 18 | 0,78 / 72% | 0,39 / 33% | 0,89 / 72% | 0,83 / **78%** |
| Điều khoản, tài liệu upload | 30 | 1,00 / **97%** | 1,00 / 77% | 1,00 / 77% | 1,00 / 80% |
| Điều khoản, PDF của KB1 | 20 | 0,00 / 0% | 0,95 / **70%** | 0,00 / **70%** | 0,00 / **70%** |
| Mốc thời gian, web KB2 | 15 | 0,00 / 0% | 0,07 / 0% | 0,00 / 0% | 0,00 / 0% |
| Thuộc tính một giá trị | 2 | 0,50 / 50% | 1,00 / 50% | 0,50 / 50% | 0,00 / **100%** |
| Ngoài phạm vi (phải từ chối) | 15 | – / 87% | – / **93%** | – / 87% | – / 80% |
| **Toàn bộ** | **100** | 0,53 / 56% | 0,69 / 58% | 0,55 / 64% | 0,53 / **66%** |

*Bảng 4.24. Ablation có/không có KB trên 100 câu. Mỗi ô ghi Recall@5 / tỷ lệ đạt. Một câu đạt khi trích dẫn đúng đoạn và chứa đủ dữ kiện cần có; câu ngoài phạm vi đạt khi bị từ chối.*

Bảng cho thấy KB thắng ở đâu và thua ở đâu:

- **KB thắng ở tri thức chỉ có trong KB.** Không có KB, 20 câu về PDF của KB1 đều trượt (0%), vì các PDF này không có trong Qdrant. Có KB, cả ba cấu hình dùng đồ thị trả lời đúng 70%. Tác tử đạt cả hai câu thuộc tính nhờ đọc dữ kiện đã phân định (luật R3), trong khi truy xuất văn bản chỉ đạt một câu. Tính trên toàn bộ, tác tử đạt 66% so với 56% của cấu hình không KB, và từ chối nhầm câu có đáp án giảm từ 29% xuống 15%.
- **Recall@5 thấp không có nghĩa là không tìm thấy.** Ở cấu hình lai, đoạn đúng của KB1 không nằm trong top 5 sau RRF (trọng số đồ thị 0,2, các đoạn upload chiếm đầu bảng), nhưng cổng bằng chứng vẫn chọn được nó, nên tỷ lệ đạt bằng cấu hình chỉ đồ thị. Hiện tượng này giống ở bản truy vết (mục 4.16.3, đoạn đúng đứng hạng 61).
- **KB làm giảm điểm ở câu hỏi về tài liệu upload: 97% xuống 77%.** Ở 6 trong 6 câu bị mất, đoạn upload đúng vẫn đứng hạng 1, nhưng cổng bằng chứng trích dẫn điều cùng số và cùng tên trong Điều lệ 2026 hoặc phụ lục sửa đổi của KB1. Đó là văn bản mới hơn, nhưng nhãn chỉ chấp nhận bản 2021 đã tải lên. Đây là biểu hiện bằng số của hạn chế chuỗi phiên bản ở mục 4.18.5.
- **Câu hỏi mốc thời gian trên web KB2 chưa trả lời được (0%).** Bộ trích xuất chỉ nhận ngày đầy đủ (`10/6/2015`) làm thực thể. Mốc tháng/năm (`4/1996`, `12/2015`) không thành thực thể, nên đường đồ thị không có gì để khớp; đoạn web cũng không có trong Qdrant. Câu tự viết về ngày 10/6/2015 vẫn được trả lời (mục 4.16.3, Hình 6.7), nhưng chưa tổng quát. Khắc phục: trích xuất mốc tháng/năm thành thực thể `DATE`, hoặc nhúng các đoạn KB1/KB2 vào một collection Qdrant riêng.

### 4.18.5. Hạn chế của đánh giá

- **Nhãn do nhóm tự gán.** Nhãn precision và nhãn đoạn đúng của bộ câu hỏi do nhóm gán, chưa có người gán thứ hai để đo độ đồng thuận.
- **Mẫu nhỏ.** 15 mẫu mỗi phương pháp cho khoảng tin cậy rộng (±15–25 điểm phần trăm).
- **Chưa đo độ bao phủ (recall) của trích xuất.** Đo recall cần gán nhãn toàn bộ thực thể trong một tập đoạn, chưa làm.
- **Nhãn chỉ chấp nhận một tài liệu.** Bộ 100 câu đã có nhãn trỏ vào KB1 và KB2, nhưng mỗi câu chỉ chấp nhận đoạn của đúng tài liệu được hỏi. Đoạn cùng nội dung trong một văn bản khác (bản sửa đổi, bản mới hơn) vẫn bị tính là sai, như 6 câu upload ở Bảng 4.24.
- **Câu hỏi sinh theo mẫu.** 74 câu sinh thêm đọc như một tiêu đề ("Điều N (...) quy định những gì?"), không giống câu người dùng thật, và dễ hơn câu tự nhiên ở nhóm điều khoản. Tiêu đề điều lấy từ OCR nên còn lỗi chính tả ("Cỗ đông"). Bộ lọc đã loại tiêu đề lẫn nội dung điều khoản, nhưng không loại được hết lỗi OCR.
- **Phiên bản của tài liệu upload.** Luật chuỗi phiên bản chỉ xét nguồn `pdf` và `web` (mục 4.15.3), nên một bản upload cũ (Điều lệ 2021) vẫn được coi là hiện hành dù KB1 đã có bản 2026. Đánh dấu bản upload là cũ thì phải loại nó khỏi Qdrant, nơi chưa có trường `is_current` theo chuỗi phiên bản của KB, nên việc này để lại.

## 4.19. KẾT LUẬN

Chương 4 đã trả lời bảy vấn đề đặt ra ở mục 4.1:

- **T1 (tài liệu thô thành tri thức):** pipeline thu nhận, phân tích cấu trúc, phân đoạn thích ứng, làm giàu metadata và nhúng (mục 4.2–4.8) biến PDF quét và văn bản pháp quy thành chunk có đường dẫn mục và trang để trích dẫn.
- **T2 (biểu diễn):** KB là một cơ sở dữ liệu Neo4j gồm ba tầng: dữ liệu (52 tài liệu, 1.665 chunk, 291 thực thể), bản thể (35 khái niệm, 82 tên gọi khác) và luật (9 luật suy diễn, 9 luật tác tử). Bản thể, luật và suy diễn đều viết bằng Cypher trong 10 tệp `.cypher`, Python chỉ đọc văn bản và đo. KB dựng lại được chỉ bằng `cypher-shell` từ bản xuất (mục 4.13–4.14).
- **T3, T4 (tích hợp, không chắc chắn, mờ):** 7 tài liệu trùng được đánh dấu `DUPLICATE_OF`; 8 cặp thực thể được hợp nhất và 7 cặp chờ duyệt bằng hàm thuộc; 32 dữ kiện số được phân định thành 19 chấp nhận và 13 bị thay thế, không còn dữ kiện chưa phân định. Mọi kết luận ghi lại luật đã đưa ra nó (mục 4.15).
- **T5 (nối KB với RAG):** RAG dùng toàn bộ KB (tài liệu tải lên, KB1, KB2) qua chuỗi `get_store` → `Neo4jStore` → truy vấn có tên; truy xuất lai vector + đồ thị nâng MRR từ 0,676 lên 0,745 trên cùng bộ câu hỏi, và một câu hỏi thật đã được truy vết qua từng truy vấn Cypher (mục 4.16, Bảng 4.23). Trên bộ 100 câu, KB nâng tỷ lệ đạt của câu hỏi về PDF KB1 từ 0% lên 70% và tỷ lệ đạt chung từ 56% lên 66% (tác tử, Bảng 4.24).
- **T6 (cập nhật):** cập nhật theo hash nội dung với bốn tình huống thêm, sửa, xóa và trích xuất lại, đã chạy thật trên Neo4j (mục 4.17, Bảng 4.17).
- **T7 (đánh giá):** KB được đánh giá theo sáu nhóm chỉ số; mọi chỉ số toàn vẹn bằng 0 và precision trích xuất đạt 0,976 (mục 4.18).

Hạn chế chính là truy xuất chỉ bằng đồ thị còn yếu, câu hỏi theo mốc tháng/năm trên web KB2 chưa trả lời được, bản upload cũ chưa bị bản KB1 mới hơn thay thế, bộ trích xuất theo luật chưa đo được độ bao phủ, và nhãn đánh giá do nhóm tự gán. Kết quả của chương là một cơ sở tri thức có nguồn gốc rõ ràng, nhất quán và cập nhật được; Chương 5 trình bày cách tác tử khai thác nó, chẳng hạn đọc thẳng giá trị vốn điều lệ hiện hành đã được phân định thay vì đoán từ văn bản.

---

<!-- PAGEBREAK -->

