# CHƯƠNG 3. HỌC SÂU CHO BIỂU DIỄN NGỮ NGHĨA VĂN BẢN TIẾNG VIỆT TRONG EAKWP

Chương này trình bày phần học sâu của EAKWP: hai mô hình biến câu hỏi và đoạn tài liệu tiếng Việt thành vector để tìm đúng đoạn chứa câu trả lời. Chương nêu cơ sở lý thuyết (Transformer, bi-encoder, học tương phản, cross-encoder), kiến trúc mô hình trong hệ thống, rồi chọn mô hình nhúng và mô hình chấm lại bằng thực nghiệm trên tài liệu thật khi chỉ có CPU, và cho biết kết quả được tích hợp vào hệ thống thế nào.

## 3.1. Vấn đề đặt ra và phạm vi giải quyết

EAKWP chỉ trả lời đúng khi tìm đúng đoạn chứa câu trả lời. Việc tìm này do hai mô hình học sâu đảm nhận: mô hình nhúng (bi-encoder, gọi là mô hình A) chọn ứng viên, mô hình chấm lại (cross-encoder, gọi là mô hình B) sắp xếp lại các ứng viên đó. Chương giải quyết bốn vấn đề ở Bảng 3.1.

| Mã | Vấn đề | Cách giải quyết |
| :--- | :--- | :--- |
| V1 | Chọn mô hình nhúng nào cho tiếng Việt khi chỉ có CPU | So sánh bốn mô hình trên cùng 321 đoạn và 18 câu hỏi có nhãn (mục 3.5) |
| V2 | Một bi-encoder chưa đủ chính xác: đoạn nhiễu có cosine cao hơn đoạn đúng | Ghép thêm cross-encoder thành mô hình AB, đo trên cả bốn mô hình A (mục 3.5.2) |
| V3 | Văn bản quét mất dấu: nên bỏ dấu hay giữ dấu khi nhúng | Đo hai cách tiền xử lý (mục 3.5.3) |
| V4 | Tự huấn luyện hay dùng mô hình có sẵn | Không có đủ cặp câu hỏi – đoạn để tinh chỉnh; dùng trọng số có sẵn, chọn bằng thực nghiệm (mục 3.7) |

*Bảng 3.1. Bốn vấn đề của chương.*

## 3.2. Cơ sở lý thuyết

### 3.2.1. Từ vector thưa đến biểu diễn học được

Mô hình không gian vector cổ điển như TF-IDF hay BM25 biểu diễn văn bản bằng vector thưa, mỗi chiều là một từ. Với cách biểu diễn này, "nghỉ phép" và "số ngày nghỉ hằng năm" gần như trực giao dù cùng nghĩa. Học sâu ánh xạ văn bản vào vector đặc $f_\theta(x) \in \mathbb{R}^m$ sao cho các câu cùng nghĩa nằm gần nhau. Một tầng mạng có dạng $h^{(l)} = \sigma(W^{(l)} h^{(l-1)} + b^{(l)})$; tham số $\theta$ được học bằng cách cực tiểu hàm mất mát qua lan truyền ngược với bộ tối ưu Adam.

### 3.2.2. Transformer encoder

Transformer [@vaswani] thay mạng hồi quy bằng cơ chế tự chú ý (self-attention): mỗi token nhìn trực tiếp mọi token khác và các phép tính chạy song song. Với ma trận $X \in \mathbb{R}^{n \times d}$ gồm vector của $n$ token, ba ma trận truy vấn, khóa và giá trị được tính theo Công thức 3.1, trong đó $W_Q, W_K, W_V$ là tham số học được.

> **Công thức 3.1.** $Q = XW_Q, \quad K = XW_K, \quad V = XW_V$

Phép chú ý tính trọng số giữa mọi cặp token rồi lấy tổng có trọng số của các vector giá trị; $d_k$ là số chiều của vector khóa:

> **Công thức 3.2.** $\text{Attention}(Q, K, V) = \text{softmax}\left(\dfrac{QK^{T}}{\sqrt{d_k}}\right)V$

Multi-head attention chạy $h$ phép chú ý song song rồi nối kết quả lại. Mỗi khối encoder gồm một tầng multi-head attention và một mạng truyền thẳng (FFN), mỗi tầng có kết nối tắt và chuẩn hóa LayerNorm (LN):

> **Công thức 3.3.** $h' = \text{LN}\big(h + \text{MultiHead}(h)\big)$

> **Công thức 3.4.** $h'' = \text{LN}\big(h' + \text{FFN}(h')\big)$

Độ phức tạp của phép chú ý là $O(n^2 d)$ theo số token $n$; vì vậy tài liệu được chia thành đoạn khoảng 1.200 ký tự (xấp xỉ 300 token), nằm trong giới hạn 512 token của các mô hình dùng ở đây. EAKWP dùng kiến trúc chỉ có encoder, theo cách tiền huấn luyện của BERT, cho việc nhúng và chấm lại; còn kiến trúc chỉ có decoder (LLM gọi qua API) dùng để viết câu trả lời.

### 3.2.3. Bi-encoder và học tương phản

Bi-encoder [@sbert] mã hóa độc lập câu hỏi và đoạn bằng cùng một encoder, $e_q = f_\theta(q)$, $e_d = f_\theta(d)$, rồi so sánh bằng cosine trên vector đã chuẩn hóa L2. Vector của mọi đoạn được tính trước và lưu trong Qdrant.

![Kiến trúc bi-encoder](assets/vp/H3_1_bi_encoder.png)

*Hình 3.1. Kiến trúc bi-encoder.*

Mô hình được huấn luyện bằng hàm mất mát tương phản InfoNCE (Công thức 3.5): trong một lô gồm $N$ cặp câu hỏi – đoạn đúng $(q_i, d_i^+)$, với câu hỏi $q_i$ thì đoạn $d_i^+$ là lớp mục tiêu, còn đoạn đúng của $N-1$ câu hỏi khác trong lô là mẫu âm; $\tau$ là hệ số nhiệt độ. Họ mô hình E5 dùng đúng hàm mất mát này, tiền huấn luyện trên các cặp văn bản thu thập từ web rồi tinh chỉnh trên dữ liệu có nhãn [@me5].

> **Công thức 3.5.** $\mathcal{L} = -\dfrac{1}{N}\sum_{i=1}^{N}\log\dfrac{\exp\big(\cos(e_{q_i}, e_{d_i^+})/\tau\big)}{\sum_{j=1}^{N}\exp\big(\cos(e_{q_i}, e_{d_j^+})/\tau\big)}$

### 3.2.4. Cross-encoder

Cross-encoder nhận đồng thời câu hỏi và đoạn dưới dạng `[CLS] q [SEP] d` và cho ra một điểm liên quan $s(q,d) = W \cdot f_\theta([q; d]) + b$. Vì thấy được tương tác giữa từng từ của hai bên nên mô hình này chính xác hơn bi-encoder, nhưng phải chạy cho từng cặp và không tính trước được. Do đó truy xuất thường được tổ chức thành hai tầng: bi-encoder lấy nhiều ứng viên một cách nhanh chóng, cross-encoder chấm lại vài chục ứng viên đầu, chậm hơn nhưng chính xác hơn.

## 3.3. Kiến trúc mô hình và các tầng xử lý trong EAKWP

Hai mô hình được chọn ở mục 3.5 có cấu trúc tầng như Bảng 3.2. Mô hình nhúng là bản đa ngữ của E5 [@me5], dùng bộ tách từ SentencePiece và từ vựng của XLM-R; mô hình chấm lại là MiniLM tinh chỉnh trên mMARCO, bản đa ngữ của tập MS MARCO [@mmarco].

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

Trước khi nhúng, câu hỏi được gắn tiền tố `query:`, đoạn văn gắn tiền tố `passage:`, và văn bản giữ nguyên dấu tiếng Việt (mục 3.5.3). Bước chấm lại xét tối đa 10 đoạn đầu, mỗi đoạn cắt còn 800 ký tự. Điểm của cross-encoder còn được dùng làm cổng bằng chứng: đoạn có điểm dưới −1,5 không được dùng để trả lời (mục 4.4).

Hai bước này nằm trong hai lớp của ai-service. `EmbeddingService` gắn tiền tố, giữ dấu rồi gọi mô hình nhúng (Hình 3.2); `RerankerService` ghép câu hỏi với 800 ký tự đầu của từng đoạn, chấm cả cặp và sắp lại theo điểm (Hình 3.3).

```src
ai-service/app/embedding_service.py:58-75 | def _prepare(self, text: str, prefix: st
```

*Hình 3.2. Nhúng câu hỏi: tiền tố `query:` và giữ dấu (embedding_service.py, dòng 58–75).*

```src
ai-service/app/reranker_service.py:57-66 | def rerank(self, query: str, hits: List[
```

*Hình 3.3. Chấm lại bằng cross-encoder (reranker_service.py, dòng 57–66).*

## 3.4. Thiết kế thực nghiệm

| Thành phần | Mô tả |
| :--- | :--- |
| Dữ liệu | 321 đoạn của 7 tài liệu thật đã tải lên (Điều lệ, Quy chế hoạt động HĐQT, Thỏa ước lao động tập thể, Chính sách an ninh thông tin, ...), qua cùng pipeline chia đoạn của Chương 4; có trang quét bằng OCR |
| Câu hỏi | 18 câu, mỗi câu được gán tay một hoặc nhiều đoạn chứa đáp án |
| Mô hình A | MiniLM-L12 đa ngữ (384 chiều), BKAI Vietnamese bi-encoder dựa trên PhoBERT [@bkai] (768), Multilingual-E5-Small (384), Multilingual-E5-Base (768) |
| Mô hình B | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, chấm lại 20 đoạn đầu của A |
| Chỉ số | MRR, Recall@1, @3, @10, thời gian mỗi câu |
| Môi trường | Docker, CPU, cùng thư viện; chỉ đổi mô hình |

*Bảng 3.3. Thiết kế thực nghiệm chọn mô hình.*

Thực nghiệm chạy bằng script `scripts/21_benchmark_models_ab.py`; kết quả ghi vào `data/eval/results/models_ab.json`. Với mỗi câu hỏi, mô hình A xếp toàn bộ 321 đoạn theo cosine; mô hình AB đưa 20 đoạn đầu của A cho cross-encoder chấm lại; thời gian của hai giai đoạn được đo riêng (Hình 3.4).

```src
ai-service/scripts/21_benchmark_models_ab.py:76-93 | ranks_a, ranks_ab, ms_a, ms_ab = [], [],
```

*Hình 3.4. Vòng đo mô hình A và AB cho mỗi câu hỏi (21_benchmark_models_ab.py, dòng 76–93).*

Hai chỉ số Recall@k và MRR được tính theo Công thức 3.6 và 3.7, trong đó $Q$ là tập câu hỏi, $\text{rank}_i$ là hạng của đoạn đúng đầu tiên với câu hỏi thứ $i$, và $1/\text{rank}_i = 0$ khi không tìm thấy đoạn đúng.

> **Công thức 3.6.** $\text{Recall@}k = \dfrac{1}{|Q|}\sum_{i=1}^{|Q|} \mathbb{1}\left[\text{rank}_i \le k\right]$

> **Công thức 3.7.** $\text{MRR} = \dfrac{1}{|Q|}\sum_{i=1}^{|Q|} \dfrac{1}{\text{rank}_i}$

MRR là chỉ số chính: đáp án ở hạng 1 được 1 điểm, ở hạng 2 được 0,5. Mọi mô hình được đo bằng cùng một hàm cosine và cùng cách xác định hạng.

## 3.5. Kết quả và phân tích

### 3.5.1. So sánh bốn mô hình nhúng (mô hình A)

| Mô hình A | Chiều | Tham số | MRR | R@1 | R@3 | R@10 | Truy vấn (ms) | Nhúng (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MiniLM-L12 (đa ngữ) | 384 | 118 M | 0,556 | 0,389 | 0,722 | 0,778 | 67 | 15,9 |
| BKAI Vietnamese bi-encoder | 768 | 135 M | 0,631 | 0,500 | 0,778 | 0,833 | 138 | 86,8 |
| **Multilingual-E5-Small** | 384 | 118 M | **0,806** | **0,722** | **0,889** | **1,000** | **59** | 38,0 |
| Multilingual-E5-Base | 768 | 278 M | 0,787 | 0,722 | 0,833 | 0,944 | 152 | 118,9 |

*Bảng 3.4. Bốn mô hình nhúng trên 321 đoạn, 18 câu hỏi (R@k là Recall@k; Truy vấn là thời gian mỗi câu, Nhúng là thời gian nhúng 321 đoạn).*

Hình 3.5 đặt chất lượng cạnh chi phí của bốn mô hình, vẽ từ `models_ab.json`.

![Chất lượng và thời gian truy vấn của bốn mô hình nhúng](assets/charts/H3_chon_mo_hinh.png)

*Hình 3.5. Recall@1, Recall@10 và thời gian truy vấn của bốn mô hình nhúng (mô hình A).*

E5-Small dẫn đầu mọi chỉ số chất lượng và nhanh nhất khi truy vấn; Recall@10 = 1 nên đáp án luôn nằm trong 10 ứng viên đưa sang bước chấm lại. Chênh lệch với E5-Base (0,019 MRR) nhỏ hơn mức một câu đổi hạng, nên chi phí quyết định lựa chọn: trọng số khoảng 0,5 GB so với 1,1 GB, truy vấn 59 so với 152 ms, vector 384 chiều chiếm một nửa dung lượng Qdrant so với 768 chiều. Điểm của BKAI có thể thấp hơn khả năng thật vì mô hình dựa trên PhoBERT cần văn bản đã tách từ, còn thí nghiệm đưa văn bản thô như với các mô hình khác.

### 3.5.2. Cải tiến A thành AB bằng cross-encoder

| Mô hình A | MRR (A → AB) | Recall@1 (A → AB) | Recall@3 (A → AB) | ms/câu (A → AB) |
| :--- | :---: | :---: | :---: | :---: |
| MiniLM-L12 | 0,556 → 0,713 | 0,389 → 0,611 | 0,722 → 0,778 | 67 → 1.995 |
| BKAI | 0,631 → 0,732 | 0,500 → 0,611 | 0,778 → 0,778 | 138 → 2.163 |
| **E5-Small** | **0,806 → 0,829** | 0,722 → 0,722 | 0,889 → **0,944** | 59 → 1.926 |
| E5-Base | 0,787 → 0,770 | 0,722 → 0,667 | 0,833 → 0,778 | 152 → 2.156 |

*Bảng 3.5. So sánh mô hình A và mô hình AB.*

Mô hình B cải thiện mạnh các mô hình A yếu (MiniLM tăng 0,157 MRR, BKAI tăng 0,100) và kéo chúng lên gần nhau (Hình 3.6). Với E5-Small, B chỉ thêm 0,023 MRR, dưới mức một câu đổi hạng (~0,03), nên chưa chứng minh được B xếp hạng tốt hơn; với E5-Base, MRR còn giảm từ 0,787 xuống 0,770. Hệ thống giữ B vì cần một điểm dùng chung cho mọi câu hỏi để quyết định trả lời hay từ chối: cosine chỉ so được các đoạn trong cùng một câu hỏi, còn điểm của B chấm trên cặp câu hỏi – đoạn nên làm được cổng bằng chứng (mục 4.4). Cái giá là độ trễ tăng khoảng 30 lần, nên hệ thống chỉ chấm 10 đoạn, cắt 800 ký tự và nhớ điểm đã chấm.

![MRR của mô hình A và AB](assets/charts/H3_mrr_a_ab.png)

*Hình 3.6. MRR trước và sau khi chấm lại.*

### 3.5.3. Bỏ dấu hay giữ dấu khi nhúng

| Tiền xử lý (E5-Small, 321 đoạn, 18 câu) | MRR | Recall@1 | Recall@3 | Recall@10 |
| :--- | ---: | ---: | ---: | ---: |
| Bỏ dấu trước khi nhúng | 0,169 | 0,056 | 0,222 | 0,389 |
| **Giữ dấu** | **0,806** | **0,722** | **0,889** | **1,000** |

*Bảng 3.6. Ảnh hưởng của việc bỏ dấu tiếng Việt.*

Bỏ dấu làm MRR giảm từ 0,806 xuống 0,169: "Hội đồng" và "hội đông", "cổ phần" và "có phần" trở thành cùng một chuỗi, trong khi E5 được huấn luyện trên văn bản có dấu. Hệ thống giữ dấu khi nhúng; lỗi dấu do OCR được sửa ở bước đọc tài liệu (mục 5.4.2).

### 3.5.4. Một câu hỏi trên kho tài liệu đang chạy

Bảng 3.7 là năm đoạn đầu của câu "Nhiệm kỳ của thành viên Hội đồng Quản trị là bao lâu?" trên kho đang chạy (đo ngày 05/12/2026), trước và sau bước chấm lại, lấy bằng chính `VectorRetriever.search` và `RerankerService.rerank` của ai-service. Ở hệ thống, điểm xếp hạng giai đoạn 1 là cosine cộng điểm khớp từ khóa có trọng số, nên thứ tự không trùng hẳn với cosine.

| Hạng | Giai đoạn 1: đoạn | Cosine | Sau chấm lại: đoạn (hạng cũ) | Điểm cross-encoder |
| ---: | :--- | ---: | :--- | ---: |
| 1 | Luật Doanh nghiệp 2020, Điều 155 (tiêu chuẩn thành viên HĐQT) | 0,874 | **Luật Doanh nghiệp 2020, Điều 154 (nhiệm kỳ và số lượng thành viên HĐQT)** (5) | **6,20** |
| 2 | Quy chế hoạt động HĐQT, Điều 14 (phê duyệt hợp đồng) | 0,873 | Luật Doanh nghiệp 2020, Điều 155 (1) | −0,23 |
| 3 | Luật Doanh nghiệp 2020, Điều 55 (Hội đồng thành viên) | 0,848 | Luật Doanh nghiệp 2020, Điều 162 (Giám đốc, Tổng giám đốc) (10) | −0,32 |
| 4 | Nghị định 155/2020, Điều 109 (niêm yết cổ phiếu) | 0,839 | Quy chế hoạt động HĐQT, Điều 16 (cuộc họp HĐQT) (6) | −1,15 |
| 5 | **Luật Doanh nghiệp 2020, Điều 154 (nhiệm kỳ và số lượng thành viên HĐQT)** | **0,909** | Quy chế hoạt động HĐQT, Điều 16, phần tiếp (8) | −2,15 |

*Bảng 3.7. Năm đoạn đầu trước và sau chấm lại cho một câu hỏi (kho đang chạy, 05/12/2026).*

Đoạn chứa đáp án có cosine cao nhất (0,909) nhưng chỉ đứng thứ năm vì ít từ khóa trùng hơn các đoạn khác; cross-encoder đọc cả cặp câu hỏi – đoạn, đưa nó lên đầu với điểm 6,20, còn mọi đoạn khác đều dưới 0. Đoạn thứ năm (−2,15) dưới ngưỡng −1,5 nên không được dùng làm bằng chứng. Với câu ngoài phạm vi "Cách làm bánh pizza hải sản phô mai?", điểm cao nhất sau chấm lại chỉ là −4,95, nên hệ thống từ chối trả lời.

## 3.6. Tích hợp vào hệ thống

Vector 384 chiều được lưu trong Qdrant và đo bằng cosine trên chỉ mục HNSW; payload mang quyền đọc và nhãn để lọc ngay trong truy vấn (Bảng B.5, Phụ lục B.5). Cùng vector đó được ghi vào thuộc tính `Chunk.embedding` của Neo4j.

## 3.7. Hạn chế và hướng phát triển

- Bộ 18 câu còn nhỏ; bộ đánh giá toàn hệ thống ở mục 5.8 có 100 câu.
- Mô hình dùng nguyên trọng số có sẵn, chưa tinh chỉnh. Hướng tinh chỉnh: lấy các câu trả lời được người dùng đánh giá tốt và được người duyệt chấp nhận (mục 5.4.4) làm cặp dương, đoạn bị chấm nhầm làm mẫu âm khó, huấn luyện bằng InfoNCE với tốc độ học 2e-5 trong 3–5 epoch.
- E5-Small chưa nối được một số cặp đồng nghĩa chuyên ngành, ví dụ "mật khẩu" và "bí mật chứng thực"; hướng xử lý là mô hình nhúng lớn hơn hoặc mở rộng truy vấn bằng tên gọi khác trong bản thể (Chương 4).

## 3.8. KẾT LUẬN

Với V1, thực nghiệm trên 321 đoạn thật và 18 câu hỏi có nhãn cho thấy Multilingual-E5-Small là mô hình nhúng tốt nhất (MRR 0,806, Recall@10 = 1, 59 ms mỗi câu, 384 chiều). Với V2, cross-encoder nâng mạnh các mô hình nhúng yếu; với E5-Small, mức tăng (0,806 lên 0,829) nằm trong sai số, giá trị chính là điểm làm cổng bằng chứng. Với V3, giữ dấu khi nhúng là bắt buộc: bỏ dấu làm MRR giảm còn 0,169. Với V4, mô hình có sẵn được chọn bằng thực nghiệm; tinh chỉnh trên dữ liệu doanh nghiệp là hướng phát triển.

<!-- PAGEBREAK -->
