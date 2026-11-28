# CHƯƠNG 3. HỌC SÂU CHO BIỂU DIỄN NGỮ NGHĨA VĂN BẢN TIẾNG VIỆT TRONG EAKWP

## 3.1. Vấn đề đặt ra và phạm vi giải quyết

EAKWP chỉ trả lời đúng khi tìm đúng đoạn chứa câu trả lời. Việc tìm này do hai mô hình học sâu đảm nhận: **mô hình nhúng** (bi-encoder, gọi là mô hình A) chọn ứng viên, **mô hình chấm lại** (cross-encoder, mô hình B) sắp xếp lại ứng viên. Chương giải quyết bốn vấn đề:

| Mã | Vấn đề | Cách giải quyết |
| :--- | :--- | :--- |
| V1 | Chọn mô hình nhúng nào cho tiếng Việt khi chỉ có CPU | So sánh bốn mô hình trên cùng 321 đoạn và 18 câu hỏi có nhãn (mục 3.5) |
| V2 | Một bi-encoder chưa đủ chính xác: đoạn nhiễu có cosine cao hơn đoạn đúng | Ghép thêm cross-encoder thành mô hình AB, đo trên cả bốn mô hình A (mục 3.5.2) |
| V3 | Văn bản quét mất dấu: nên bỏ dấu hay giữ dấu khi nhúng | Đo hai cách tiền xử lý (mục 3.5.3) |
| V4 | Tự huấn luyện hay dùng mô hình có sẵn | Không có đủ cặp câu hỏi – đoạn để tinh chỉnh; dùng trọng số có sẵn, chọn bằng thực nghiệm (mục 3.7) |

*Bảng 3.1. Bốn vấn đề của chương.*

## 3.2. Cơ sở lý thuyết

### 3.2.1. Từ vector thưa đến biểu diễn học được

TF-IDF hay túi từ biểu diễn văn bản bằng vector thưa, mỗi chiều là một từ: "nghỉ phép" và "số ngày nghỉ hằng năm" gần như trực giao dù cùng nghĩa. Học sâu ánh xạ văn bản vào vector đặc $f_\theta(x) \in \mathbb{R}^m$ sao cho câu cùng nghĩa nằm gần nhau. Một tầng mạng là $h^{(l)} = \sigma(W^{(l)} h^{(l-1)} + b^{(l)})$; tham số $\theta$ được học bằng cực tiểu hàm mất mát qua lan truyền ngược và bộ tối ưu Adam.

### 3.2.2. Transformer encoder

Transformer thay RNN bằng **self-attention**: mỗi token nhìn trực tiếp mọi token khác, tính song song.

> **Công thức 3.1.** $Q = XW_Q,\; K = XW_K,\; V = XW_V$, $\;\text{Attention}(Q,K,V) = \text{softmax}\!\left(\frac{QK^T}{\sqrt{d_k}}\right)V$

Multi-head attention chạy $h$ phép chú ý song song rồi nối lại; mỗi khối có thêm mạng truyền thẳng (FFN), kết nối tắt và LayerNorm:

> **Công thức 3.2.** $h' = \text{LN}(h + \text{MultiHead}(h))$, $\;h'' = \text{LN}(h' + \text{FFN}(h'))$

Độ phức tạp $O(n^2 d)$ theo số token $n$; vì vậy tài liệu được chia đoạn khoảng 1.200 ký tự (~300 token), trong giới hạn 512 token của các mô hình dùng ở đây. EAKWP dùng kiến trúc **encoder-only** cho nhúng và chấm lại, **decoder-only** (LLM qua API) cho viết câu trả lời.

### 3.2.3. Bi-encoder và học tương phản

Bi-encoder mã hóa độc lập câu hỏi và đoạn bằng cùng một encoder, $e_q = f_\theta(q)$, $e_d = f_\theta(d)$, rồi so sánh bằng cosine trên vector đã chuẩn hóa L2. Mọi đoạn được mã hóa trước và lưu trong Qdrant, nên chi phí trả lời một câu hỏi không phụ thuộc số tài liệu.

![Kiến trúc bi-encoder](assets/vp/H3_1_bi_encoder.png)

*Hình 3.1. Bi-encoder dùng chung encoder cho câu hỏi và đoạn văn, so sánh bằng cosine.*

Mô hình được huấn luyện bằng hàm mất mát tương phản InfoNCE: trong một lô $N$ cặp, đoạn đúng $d_i^+$ là lớp mục tiêu, các đoạn khác là mẫu âm:

> **Công thức 3.3.** $\mathcal{L} = -\frac{1}{N}\sum_{i=1}^{N}\log\frac{\exp(\cos(e_{q_i}, e_{d_i^+})/\tau)}{\sum_{j=1}^{N}\exp(\cos(e_{q_i}, e_{d_j})/\tau)}$

### 3.2.4. Cross-encoder

Cross-encoder nhận đồng thời câu hỏi và đoạn `[CLS] q [SEP] d`, cho ra một điểm liên quan $s(q,d) = W \cdot f_\theta([q; d]) + b$. Vì thấy tương tác từng từ nên chính xác hơn bi-encoder, nhưng phải chạy cho từng cặp và không tính trước được. Kiến trúc hai tầng chuẩn: bi-encoder lấy nhiều ứng viên (nhanh), cross-encoder chấm lại vài chục ứng viên đầu (chậm, chính xác).

## 3.3. Kiến trúc mô hình và các tầng xử lý trong EAKWP

![So sánh MRR và Recall@3 của ba mô hình trong thăm dò ban đầu](assets/dl_benchmark.png)

*Hình 3.2. Kết quả thăm dò ban đầu của ba mô hình nhúng trên 152 đoạn Điều lệ (5 câu hỏi), dùng để thu hẹp ứng viên trước thực nghiệm chính.*

Mô hình được chọn (mục 3.5) gồm các tầng sau; cấu hình lấy từ `config.json` của mô hình, phiên bản được ghim theo mã commit trong `PINNED_MODEL_REVISIONS` (`app/config.py`) để kết quả lặp lại được:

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

Trong hệ thống, hai mô hình là hai lớp ở tầng truy cập dữ liệu của ai-service (Hình 2.30): `EmbeddingService` và `RerankerService`. `EmbeddingService` gắn tiền tố và **giữ nguyên dấu** trước khi nhúng (lý do ở mục 3.5.3):

```python
def _prepare(self, text: str, prefix: str) -> str:
    # Giữ dấu: bỏ dấu làm E5 mất phần lớn tín hiệu tiếng Việt.
    prepared = fold_text(text) if settings.EMBEDDING_FOLD_TEXT else " ".join(text.split())
    return f"{prefix}{prepared}" if prefix else prepared

def embed_query(self, query: str) -> List[float]:
    if not query or not query.strip():
        return [0.0] * self.vector_dim
    vector = self.model.encode(self._prepare(query, self.query_prefix), convert_to_numpy=True)
    return vector.tolist()
```

`RerankerService` chấm lại tối đa `RERANK_CANDIDATES = 10` đoạn, cắt mỗi đoạn còn `RERANK_PASSAGE_CHARS = 800` ký tự và nhớ điểm của các cặp đã chấm (bộ đệm LRU 4.096 cặp):

```python
def rerank(self, query: str, hits: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not self.enabled or not hits:
        return hits
    pairs = [(query, hit["content"][: settings.RERANK_PASSAGE_CHARS]) for hit in hits]
    for hit, score in zip(hits, self._predict(pairs)):
        hit["rerank_score"] = round(score, 4)
    return sorted(hits, key=lambda hit: hit["rerank_score"], reverse=True)
```

Điểm cross-encoder còn là **cổng bằng chứng**: đoạn có điểm dưới `RERANK_GATE = -1.5` không được dùng để trả lời (Chương 4, mục 4.4).

## 3.4. Thiết kế thực nghiệm

| Thành phần | Mô tả |
| :--- | :--- |
| Dữ liệu | 321 đoạn của 7 tài liệu thật đã tải lên (Điều lệ, Quy chế hoạt động HĐQT, Thỏa ước lao động tập thể, Chính sách an ninh thông tin, ...), qua cùng pipeline chia đoạn của Chương 4; có trang quét bằng OCR |
| Câu hỏi | 18 câu, mỗi câu được gán tay một hoặc nhiều đoạn chứa đáp án |
| Mô hình A | MiniLM-L12 đa ngữ (384 chiều), BKAI Vietnamese bi-encoder (768), Multilingual-E5-Small (384), Multilingual-E5-Base (768) |
| Mô hình B | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, chấm lại 20 đoạn đầu của A |
| Chỉ số | MRR, Recall@1, @3, @10, thời gian mỗi câu |
| Môi trường | Docker, CPU, cùng thư viện; chỉ đổi mô hình |
| Chạy lại | `scripts/21_benchmark_models_ab.py` → `data/eval/results/models_ab.json`; `scripts/17_benchmark_folding.py` → `embedding_folding.json` |

*Bảng 3.3. Thiết kế thực nghiệm chọn mô hình.*

> **Công thức 3.4.** $\text{Recall}@k = \frac{1}{|Q|}\sum_i \mathbb{1}[\text{rank}_i \le k]$, $\quad \text{MRR} = \frac{1}{|Q|}\sum_i \frac{1}{\text{rank}_i}$

MRR được ưu tiên vì LLM chỉ nhận vài đoạn đầu: đáp án ở hạng 1 được 1 điểm, hạng 2 được 0,5. Vòng đo dùng cùng một hàm cosine và cùng cách xác định hạng cho mọi mô hình:

```python
doc_vectors = model.encode([cfg["prefix_passage"] + c["content"] for c in chunks],
                           batch_size=32, convert_to_numpy=True)
for tc in TEST_CASES:
    query_vector = model.encode(cfg["prefix_query"] + tc["query"], convert_to_numpy=True)
    scores = compute_cosine_similarity(query_vector, doc_vectors)
    top = np.argsort(scores)[::-1]
    rank = next((r for r, i in enumerate(top, 1) if chunk_ids[i] in tc["ground_truth_chunks"]), None)
    mrr_scores.append(1.0 / rank if rank else 0.0)
```

## 3.5. Kết quả và phân tích

### 3.5.1. So sánh bốn mô hình nhúng (mô hình A)

| Mô hình A | Chiều | Tham số | MRR | Recall@1 | Recall@3 | Recall@10 | ms/câu | Nhúng 321 đoạn (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MiniLM-L12 (đa ngữ) | 384 | 118 M | 0,556 | 0,389 | 0,722 | 0,778 | 67 | 15,9 |
| BKAI Vietnamese bi-encoder | 768 | 135 M | 0,631 | 0,500 | 0,778 | 0,833 | 138 | 86,8 |
| **Multilingual-E5-Small** | 384 | 118 M | **0,806** | **0,722** | **0,889** | **1,000** | **59** | 38,0 |
| Multilingual-E5-Base | 768 | 278 M | 0,787 | 0,722 | 0,833 | 0,944 | 152 | 118,9 |

*Bảng 3.4. Bốn mô hình nhúng trên 321 đoạn, 18 câu hỏi.*

E5-Small dẫn đầu mọi chỉ số chất lượng và nhanh nhất khi truy vấn: Recall@10 = 1 nghĩa là đáp án luôn nằm trong 10 ứng viên đưa sang bước chấm lại. Mô hình chuyên tiếng Việt BKAI thua E5 ở cả MRR lẫn tốc độ; E5-Base gấp đôi tham số và số chiều nhưng không tốt hơn E5-Small. Với hệ thống chạy CPU, 384 chiều còn giảm một nửa dung lượng Qdrant so với 768.

### 3.5.2. Cải tiến A thành AB bằng cross-encoder

| Mô hình A | MRR (A → AB) | Recall@1 (A → AB) | Recall@3 (A → AB) | ms/câu (A → AB) |
| :--- | :---: | :---: | :---: | :---: |
| MiniLM-L12 | 0,556 → 0,713 | 0,389 → 0,611 | 0,722 → 0,778 | 67 → 1.995 |
| BKAI | 0,631 → 0,732 | 0,500 → 0,611 | 0,778 → 0,778 | 138 → 2.163 |
| **E5-Small** | **0,806 → 0,829** | 0,722 → 0,722 | 0,889 → **0,944** | 59 → 1.926 |
| E5-Base | 0,787 → 0,770 | 0,722 → 0,667 | 0,833 → 0,778 | 152 → 2.156 |

*Bảng 3.5. Mô hình A so với mô hình AB (thêm cross-encoder chấm lại 20 đoạn).*

B cải thiện mạnh các mô hình A yếu (MiniLM +0,157 MRR, BKAI +0,100) vì sửa được đoạn nhiễu bị xếp nhầm lên đầu. Với E5-Small, B thêm ít hơn nhưng vẫn đưa Recall@3 lên 0,944; **AB với E5-Small** là cấu hình tốt nhất và là cấu hình hệ thống dùng. Cái giá là khoảng 2 giây mỗi câu khi chấm 20 đoạn trên CPU; hệ thống chỉ chấm 10 đoạn, cắt 800 ký tự và nhớ điểm đã chấm. Với 18 câu, chênh lệch dưới ~0,03 MRR (một câu đổi hạng) chưa đủ để kết luận.

### 3.5.3. Bỏ dấu hay giữ dấu khi nhúng

| Tiền xử lý (E5-Small, 321 đoạn, 18 câu) | MRR | Recall@1 | Recall@3 | Recall@10 |
| :--- | ---: | ---: | ---: | ---: |
| Bỏ dấu trước khi nhúng (cách cũ) | 0,169 | 0,056 | 0,222 | 0,389 |
| **Giữ dấu (hiện tại)** | **0,806** | **0,722** | **0,889** | **1,000** |

*Bảng 3.6. Ảnh hưởng của việc bỏ dấu tiếng Việt.*

Giả thuyết ban đầu "OCR hay mất dấu nên bỏ dấu cho đồng đều" sai: bỏ dấu biến "Hội đồng" và "hội đông", "cổ phần" và "có phần" thành một chuỗi, còn E5 được huấn luyện trên văn bản có dấu nên mất gần hết tín hiệu. Hệ thống giữ dấu khi nhúng; nhiễu OCR được xử lý ở chỗ khác: tìm toàn văn có gấp dấu (Chương 4) và sửa lỗi dấu sau OCR (Chương 5, mục 5.4.2).

## 3.6. Tích hợp vào hệ thống

- **Qdrant:** vector 384 chiều trong collection `enterprise_documents`, cosine, chỉ mục HNSW; payload mang quyền đọc và nhãn để lọc ngay trong truy vấn (Bảng 2.27).
- **Neo4j:** cùng vector được ghi vào thuộc tính `Chunk.embedding` với chỉ mục vector `chunk_embedding` (384 chiều, cosine), nên tài liệu KB1, KB2 chỉ có trong đồ thị cũng tìm được theo nghĩa (Chương 4).
- **Vận hành:** mô hình chọn bằng biến `EMBEDDING_MODEL`, tải một lần vào volume `huggingface_cache`, khởi động nóng bằng một câu ngắn; phiên bản mô hình ghim theo commit.

## 3.7. Hạn chế và hướng phát triển

- Bộ 18 câu còn nhỏ; bộ đánh giá toàn hệ thống ở Chương 6 có 100 câu và 28 câu theo tab.
- Mô hình dùng nguyên trọng số có sẵn (zero-shot). Hướng tinh chỉnh: lấy các câu được người dùng 👍 và người duyệt chấp nhận (Chương 5, mục 5.4.4) làm cặp dương, đoạn bị chấm nhầm làm mẫu âm khó, huấn luyện InfoNCE với LR 2e-5, 3–5 epoch.
- E5-Small không bắc được cầu một số cặp đồng nghĩa chuyên ngành: hỏi "mật khẩu", tài liệu viết "bí mật chứng thực". Thử ghép đường dẫn mục vào đoạn trước khi nhúng không cải thiện (ADR 0010); hướng tiếp theo là mô hình nhúng lớn hơn hoặc mở rộng truy vấn bằng bí danh của bản thể (Chương 4).
- Lượng tử hóa và ONNX để giảm độ trễ cross-encoder trên CPU.

## 3.8. KẾT LUẬN

- **V1:** so sánh bốn mô hình nhúng trên 321 đoạn thật và 18 câu hỏi có nhãn; **Multilingual-E5-Small** tốt nhất (MRR 0,806, Recall@10 = 1, 59 ms/câu, 384 chiều).
- **V2:** ghép cross-encoder thành AB; với E5-Small, MRR 0,806 → 0,829, Recall@3 0,889 → 0,944.
- **V3:** giữ dấu khi nhúng (MRR 0,806 so với 0,169 khi bỏ dấu).
- **V4:** chọn mô hình có sẵn bằng thực nghiệm có thể chạy lại; tinh chỉnh là hướng phát triển.

Hai mô hình là hai lớp ở tầng truy cập dữ liệu của ai-service; Chương 4 tổ chức các vector này thành cơ sở tri thức đồ thị và luồng truy xuất lai.

<!-- PAGEBREAK -->
