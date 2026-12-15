# CHƯƠNG 3. HỌC SÂU CHO BIỂU DIỄN NGỮ NGHĨA VĂN BẢN TIẾNG VIỆT TRONG EAKWP

EAKWP chỉ trả lời đúng khi tìm đúng đoạn văn chứa đáp án, và việc tìm này do hai mô hình học sâu đảm nhận. Chương này giải thích hai mô hình đó làm việc thế nào bằng cách lần theo một câu hỏi thật qua từng tầng, mô tả dữ liệu, trình bày việc huấn luyện tinh chỉnh một mô hình cho văn bản pháp quy tiếng Việt, rồi so sánh bảy mô hình trên hai bộ câu hỏi.

## 3.1. Vấn đề đặt ra

Người dùng hỏi “Hội đồng Quản trị gồm bao nhiêu thành viên?”, còn tài liệu viết “có từ 03 đến 11 thành viên”. Hệ thống phải nhận ra hai câu này nói về cùng một việc trong số 4.495 đoạn. Công việc chia thành hai bước: mô hình nhúng (bi-encoder) biến mọi đoạn thành vector và lấy nhanh vài chục ứng viên; mô hình chấm lại (cross-encoder) đọc kỹ từng ứng viên để xếp lại.

| Mã | Câu hỏi | Mục |
| :--- | :--- | :--- |
| V1 | Mô hình học sâu hiểu một câu tiếng Việt bằng cách nào? | 3.2, 3.3 |
| V2 | Dùng dữ liệu nào để huấn luyện và để đo, làm sao không đo trên dữ liệu đã học? | 3.4 |
| V3 | Huấn luyện tinh chỉnh trên máy cá nhân có làm mô hình tốt hơn không? | 3.5 |
| V4 | Mô hình nào phù hợp nhất với hệ thống, xét cả chất lượng lẫn thời gian? | 3.6 |
| V5 | Mô hình sai ở đâu, vì sao? | 3.7 |

*Bảng 3.1. Năm câu hỏi của chương.*

## 3.2. Cơ sở lý thuyết

a) Mạng nơ-ron và cách nó học. Một tầng mạng nhận vector $h^{(l-1)}$ và tính $h^{(l)} = \sigma(W^{(l)} h^{(l-1)} + b^{(l)})$, với $\sigma$ là hàm phi tuyến; xếp nhiều tầng lên nhau thì được mạng sâu. Các số trong $W$ và $b$ gọi chung là tham số $\theta$. Lúc đầu mạng trả lời sai; hàm mất mát $\mathcal{L}$ đo mức sai, lan truyền ngược tính xem mỗi tham số góp bao nhiêu vào cái sai đó, rồi bộ tối ưu chỉnh từng tham số một bước nhỏ theo hướng làm giảm sai:

> **Công thức 3.1.** $\theta \leftarrow \theta - \eta\,\nabla_\theta \mathcal{L}(\theta)$

với $\eta$ là tốc độ học. Lặp lại hàng nghìn lần trên dữ liệu có đáp án, mạng học được.

b) Từ đếm từ đến vector ngữ nghĩa. Cách tìm cổ điển như BM25 đếm số từ trùng nhau, nên “nghỉ phép” và “số ngày nghỉ hằng năm” gần như không liên quan. Mô hình nhúng biến mỗi văn bản $x$ thành một vector $f_\theta(x)$ gồm vài trăm số, sao cho văn bản cùng nghĩa nằm gần nhau.

c) Transformer. Nghĩa của một từ phụ thuộc các từ quanh nó: “đồng” trong “hội đồng” khác “đồng” trong “10.000 đồng”. Transformer [@vaswani] giải quyết bằng cơ chế tự chú ý: mỗi token nhìn mọi token khác và lấy thông tin nhiều hơn từ những token liên quan. Từ ma trận $X$ gồm vector của $n$ token, mô hình tính ba ma trận bằng ba bộ trọng số học được:

> **Công thức 3.2.** $Q = XW_Q, \quad K = XW_K, \quad V = XW_V$

> **Công thức 3.3.** $\text{Attention}(Q, K, V) = \text{softmax}\left(\dfrac{QK^{T}}{\sqrt{d_k}}\right)V$

$Q$ là “token này đang cần gì”, $K$ là “token kia có gì”, tích $QK^T$ cho mức khớp giữa mọi cặp, softmax đổi mức khớp thành các trọng số có tổng bằng 1, và kết quả là trung bình có trọng số của $V$. Nhiều phép chú ý chạy song song (multi-head) để mỗi đầu để ý một kiểu quan hệ. Một khối encoder gồm phép chú ý và một mạng truyền thẳng (FFN), mỗi phần có đường nối tắt và chuẩn hóa tầng (LN):

> **Công thức 3.4.** $h' = \text{LN}\big(h + \text{MultiHead}(h)\big), \quad h'' = \text{LN}\big(h' + \text{FFN}(h')\big)$

Chi phí của phép chú ý tăng theo bình phương số token, nên tài liệu phải chia thành đoạn ngắn, mỗi đoạn khoảng 300 token.

d) Bi-encoder. Câu hỏi và đoạn văn đi qua cùng một encoder nhưng riêng rẽ [@sbert], rồi so bằng cosine. Vì hai bên tách rời, vector của mọi đoạn được tính một lần và cất sẵn; lúc hỏi chỉ phải tính một vector cho câu hỏi.

e) Học tương phản. Không ai có thể viết tay “vector đúng” của một câu. Thay vào đó, mô hình được cho xem các cặp câu hỏi – đoạn đúng và được yêu cầu: kéo cặp đúng lại gần, đẩy cặp sai ra xa. Với một lô $N$ cặp $(q_i, d_i)$, đoạn của các câu hỏi khác trong lô đóng vai đáp án sai:

> **Công thức 3.5.** $\mathcal{L} = -\dfrac{1}{N}\sum_{i=1}^{N}\log\dfrac{\exp\big(\cos(e_{q_i}, e_{d_i})/\tau\big)}{\sum_{j=1}^{N}\exp\big(\cos(e_{q_i}, e_{d_j})/\tau\big)}$

Đây chính là bài toán phân loại “đoạn nào trong $N$ đoạn trả lời câu này”. Hệ số nhiệt độ $\tau$ càng nhỏ thì mô hình càng bị phạt nặng khi một đoạn sai có điểm gần bằng đoạn đúng. Họ mô hình E5 được tiền huấn luyện bằng hàm mất mát này trên dữ liệu đa ngữ [@me5].

f) Cross-encoder. Mô hình này đọc câu hỏi và đoạn văn cùng lúc, nối thành một chuỗi, và cho ra một điểm. Nó thấy được từng từ của câu hỏi đối chiếu với từng từ của đoạn nên chính xác hơn, nhưng phải chạy lại cho mỗi cặp, không cất sẵn được. Vì vậy nó chỉ dùng cho vài chục ứng viên đầu. EAKWP dùng bản MiniLM tinh chỉnh trên mMARCO [@mmarco].

![Bi-encoder và cross-encoder](assets/charts/H3_kien_truc.png)

*Hình 3.1. Bi-encoder và cross-encoder.*

## 3.3. Mô hình làm việc thế nào: một câu hỏi đi qua E5-Small

Mô hình nhúng của EAKWP là `intfloat/multilingual-e5-small` [@me5]. Các số trong mục này lấy từ chính mô hình khi chạy với câu “Hội đồng Quản trị gồm bao nhiêu thành viên?”.

| Tầng | Mô hình nhúng E5-Small | Mô hình chấm lại mMARCO-MiniLM |
| :--- | :--- | :--- |
| Đầu vào | `query: <câu hỏi>` hoặc `passage: <đoạn>` | câu hỏi và đoạn nối nhau, đoạn cắt ở 800 ký tự |
| Từ vựng | 250.037 token con đa ngữ | 250.002 token con đa ngữ |
| Nhúng token | 384 số mỗi token, cộng vector vị trí | 384 số mỗi token, cộng vector vị trí |
| Encoder | 12 khối, 12 đầu chú ý, FFN 1.536 | 12 khối, 12 đầu chú ý, FFN 1.536 |
| Gộp | Trung bình mọi token, chuẩn hóa độ dài 1 | Lấy vector của token đầu |
| Đầu ra | Vector 384 chiều | Một số: mức liên quan |
| Tham số | 117,7 triệu | 117,6 triệu |

*Bảng 3.2. Kiến trúc hai mô hình.*

a) Tách token. Câu hỏi được gắn tiền tố `query:` để mô hình biết đây là câu hỏi, không phải đoạn văn, rồi được cắt thành 15 token; mỗi token ứng với một số trong từ vựng.

| Token | `<s>` | `que` | `ry` | `:` | Hội | đồng | Quản | trị |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Mã | 0 | 41 | 1294 | 12 | 22394 | 4570 | 73184 | 7173 |
| Token | gồm | bao | nhiêu | thành | viên | ? | `</s>` | |
| Mã | 33256 | 8609 | 60649 | 2781 | 4603 | 32 | 2 | |

*Bảng 3.3. Câu hỏi sau khi tách token.*

b) Qua 12 tầng chú ý. Mỗi mã được đổi thành 384 số, tức câu hỏi thành ma trận 15 × 384, rồi đi qua 12 khối. Hình 3.2 là trọng số chú ý thật ở tầng đầu và tầng cuối, lấy trung bình 12 đầu; ô càng đậm, token ở hàng càng lấy nhiều thông tin từ token ở cột.

![Trọng số chú ý của E5-Small](assets/charts/H3_attention.png)

*Hình 3.2. Trọng số chú ý ở tầng 1 và tầng 12.*

Tầng 1 chủ yếu nhìn token kề bên: “trị” nhìn “Quản”, “viên” nhìn “thành”, tức là đang ghép âm tiết thành từ. Đến tầng 12, mọi token cùng dồn vào “Hội”, “Quản” và “thành”: mô hình đã rút ra câu này nói về Hội đồng Quản trị và thành viên. Hai token đánh dấu đầu và cuối câu nhận nhiều chú ý vì không mang nghĩa, mô hình dùng chúng làm chỗ “không cần nhìn đâu cả”.

c) Gộp thành một vector. Trung bình 15 vector của tầng cuối, chia cho độ dài của nó, cho vector của câu hỏi: $(0{,}103;\ -0{,}044;\ -0{,}064;\ 0{,}004;\ 0{,}039;\ \ldots)$, gồm 384 số và có độ dài 1. Từng số không có nghĩa riêng; nghĩa nằm ở hướng của cả vector.

d) Tìm đoạn gần nhất. Vì mọi vector có độ dài 1, cosine chỉ là tích vô hướng:

> **Công thức 3.6.** $\cos(e_q, e_d) = \displaystyle\sum_{k=1}^{384} e_{q,k}\, e_{d,k}$

Phép tính này chạy với cả 4.495 đoạn của hệ thống.

| Hạng | Đoạn | Cosine |
| ---: | :--- | ---: |
| 1 | **Quy chế quản trị công ty, Điều 14. Nhiệm kỳ và số lượng thành viên HĐQT** | 0,904 |
| 2 | **Quy chế hoạt động HĐQT, Điều 6. Nhiệm kỳ và số lượng thành viên HĐQT** | 0,896 |
| 3 | Điều lệ 2026, Điều 26, phần ứng cử, đề cử thành viên HĐQT | 0,883 |
| 8 | Luật Doanh nghiệp, Điều 154. Nhiệm kỳ và số lượng thành viên HĐQT | 0,877 |
| 18 | Giáo trình quản trị doanh nghiệp, Chương 7 | 0,868 |
| 4.493 | Sổ tay Basecamp, mục Pet Insurance | 0,647 |
| 4.495 | NIST SP 800-63B, phần mở đầu | 0,636 |

*Bảng 3.4. Một số đoạn xếp theo cosine với câu hỏi.*

Hai đoạn chứa đáp án đứng đầu, đoạn tiếng Anh về bảo hiểm thú cưng đứng cuối. Nhưng toàn bộ cosine chỉ nằm trong khoảng 0,64–0,90: cosine dùng để xếp thứ tự trong một câu hỏi, không dùng để quyết định một đoạn có trả lời được câu hỏi hay không. Việc đó dành cho cross-encoder (mục 3.7).

e) Trong mã nguồn. Hai bước trên nằm trong hai lớp của ai-service.

```src
ai-service/app/embedding_service.py:67-84 | def _prepare(self, text: str, prefix: st
```

*Hình 3.3. Nhúng câu hỏi với tiền tố `query:`.*

```src
ai-service/app/reranker_service.py:61-70 | def rerank(self, query: str, hits: List[
```

*Hình 3.4. Chấm lại bằng cross-encoder.*

## 3.4. Dữ liệu

a) Dữ liệu huấn luyện: bộ Zalo. Đề tài không có sẵn đủ nhiều cặp câu hỏi – đoạn đúng cho tài liệu nội bộ, nên dùng một bộ dữ liệu công khai gần nhất với bài toán.

- Bộ này là gì: dữ liệu của hạng mục truy xuất văn bản pháp luật (Legal Text Retrieval) trong Zalo AI Challenge, cuộc thi trí tuệ nhân tạo do Zalo tổ chức. Đề bài: cho một câu hỏi pháp lý viết bằng lời thường, tìm Điều luật trả lời được câu hỏi đó. Mỗi cặp câu hỏi – Điều đúng do người gán nhãn.
- Lấy ở đâu: bản công khai do GreenNode đưa lên Hugging Face, giấy phép MIT [@zalo]. Bản này cũng là bài kiểm ZacLegalTextRetrieval trong bộ chuẩn đánh giá mô hình nhúng MTEB.
- Gồm gì: ba tệp. Tệp corpus có 61.425 Điều luật (tiêu đề và nội dung); tệp queries có 3.298 câu hỏi; tệp qrels ghi cặp câu hỏi – Điều đúng, 2.505 cặp ở phần huấn luyện và 793 cặp ở phần kiểm thử.
- Vì sao chọn: giống bài toán của hệ thống, người hỏi dùng lời thường còn đáp án là một Điều trong văn bản.

| Câu hỏi | Điều chứa đáp án |
| :--- | :--- |
| Đập phá biển báo “khu vực biên giới” bị phạt thế nào? | Nghị định 96/2020/NĐ-CP, Điều 10 |
| Thừa phát lại được tống đạt những giấy tờ, hồ sơ, tài liệu nào? | Nghị định 08/2020/NĐ-CP, Điều 32 |
| Hai công ty con chung công ty mẹ có được tham dự gói thầu của nhau không? | Nghị định 63/2014/NĐ-CP, Điều 2 |

*Bảng 3.5. Ba cặp thật trong bộ Zalo.*

b) Dữ liệu của hệ thống: bộ EAKWP. Gồm 4.495 đoạn đang được phép trích dẫn và 127 câu hỏi có gán đoạn đúng. Bộ này không dùng để huấn luyện, chỉ dùng để đo.

| Phần | Quy mô | Lấy ở đâu |
| :--- | :--- | :--- |
| KB1 | 35 tệp PDF | Điều lệ, quy chế, nội quy mà Công ty Cổ phần Hàng tiêu dùng Masan công bố ở mục Quan hệ cổ đông trên trang masanconsumer.com |
| KB2 | 10 trang web | Các trang công khai của masanconsumer.com |
| Tài liệu tải lên | 31 tài liệu | 8 văn bản của Masan; 9 luật và nghị định; 4 tài liệu phổ biến pháp luật của cơ quan nhà nước; 3 ấn phẩm an ninh thông tin của NIST; 7 sổ tay, hướng dẫn và giáo trình. Đều là tệp công khai, đưa vào qua chức năng tải lên |
| Câu hỏi đo | 127 câu | 87 câu có đáp án của bộ 100 câu (Chương 5); 40 câu nhóm soạn trên tài liệu tải lên, gồm văn bản pháp luật và các định dạng khác |

*Bảng 3.6. Nguồn gốc dữ liệu của hệ thống.*

c) Cách dùng từng phần

| Phần | Số câu hỏi | Kho phải tìm | Dùng để |
| :--- | ---: | ---: | :--- |
| Zalo, huấn luyện | 2.130 (2.182 cặp) | – | Cập nhật trọng số |
| Zalo, kiểm tra trong khi học | 262 | 10.189 Điều | Chọn epoch và cấu hình tốt nhất |
| Zalo, kiểm thử | 788 | 10.447 Điều; 61.425 Điều | Đo một lần, so các mô hình |
| EAKWP | 127 | 4.495 đoạn | Đo trên đúng dữ liệu của hệ thống |

*Bảng 3.7. Chia dữ liệu.*

d) Chống đo trên dữ liệu đã học

- Tập huấn luyện và tập kiểm tra được chia theo Điều, không theo câu hỏi: không Điều đáp án nào nằm ở cả hai phần; 16 câu có đáp án ở cả hai bên bị bỏ.
- Bộ gốc có 24 câu hỏi xuất hiện ở cả phần huấn luyện lẫn phần kiểm thử; 24 câu này bị loại khỏi phần huấn luyện. Không có Điều đáp án nào chung giữa hai phần.
- Mọi lựa chọn (số epoch, có dùng mẫu âm khó hay không) chỉ dựa vào 262 câu kiểm tra. Tập kiểm thử và bộ EAKWP chỉ được dùng sau khi đã chọn xong.

## 3.5. Huấn luyện tinh chỉnh

a) Cấu hình. Điểm xuất phát là E5-Small đã học trên dữ liệu đa ngữ; mục tiêu là dạy thêm cho mô hình cách người Việt hỏi và cách văn bản pháp quy trả lời. Toàn bộ chạy trên một máy xách tay có GPU Quadro T2000 4 GB, nên mỗi lựa chọn đều phải cân giữa chất lượng, bộ nhớ và thời gian.

| Thành phần | Giá trị | Lý do |
| :--- | :--- | :--- |
| Trọng số được học | 21,6 trong 117,7 triệu | 96 triệu tham số còn lại là bảng vector của 250.037 token; giữ nguyên để nhẹ máy và không làm lệch các từ ít gặp |
| Hàm mất mát | InfoNCE, $\tau = 0{,}05$ | Công thức 3.5 |
| Kích thước lô | 32 cặp | Mỗi câu hỏi có 31 đáp án sai để phân biệt |
| Độ dài | 256 token | Đủ cho phần chính của một Điều; dài hơn thì học chậm hơn nhiều |
| Bộ tối ưu | AdamW, tốc độ học $2 \times 10^{-5}$, suy giảm trọng số 0,01 | Bước nhỏ để không quên những gì đã học |
| Lịch tốc độ học | Tăng dần trong 10% số bước đầu, rồi giảm đều về 0 | Tránh cú nhảy lớn lúc đầu |
| Số vòng | 5 epoch, 340 bước | Giữ lại epoch có MRR@10 cao nhất trên tập kiểm tra |
| Tiết kiệm bộ nhớ | Số thực 16 bit, tính lại kết quả trung gian (gradient checkpointing) | Đỉnh bộ nhớ GPU 1,1–1,4 GB, đổi lại chậm hơn |

*Bảng 3.8. Cấu hình huấn luyện.*

b) Một bước học

1. Lấy 32 cặp câu hỏi – Điều chứa đáp án; gắn tiền tố `query:` và `passage:`.
2. Đưa 32 câu hỏi và 32 Điều qua mô hình, được hai ma trận 32 × 384.
3. Nhân hai ma trận, được bảng điểm 32 × 32. Đường chéo là các cặp đúng.
4. Hàm mất mát phạt mỗi hàng mà điểm trên đường chéo không vượt hẳn các ô còn lại.
5. Lan truyền ngược, cắt gradient ở độ lớn 1, cập nhật 21,6 triệu trọng số.

```src
ai-service/scripts/40_train_embedding.py:78-84 | def info_nce(questions, passages, tau, al
```

*Hình 3.5. Hàm mất mát InfoNCE.*

```src
ai-service/scripts/40_train_embedding.py:163-173 | also_gold = torch.tensor([[x in train[q
```

*Hình 3.6. Một bước huấn luyện.*

Một câu hỏi có thể có hai Điều đúng. Nếu Điều thứ hai tình cờ nằm trong cùng lô, tham số `also_gold` loại nó ra để mô hình không bị dạy rằng một đáp án đúng là sai.

c) Mẫu âm khó. Trong một lô ngẫu nhiên, 31 đáp án sai thường nói về chuyện khác hẳn nên quá dễ phân biệt. Cấu hình thứ hai thêm cho mỗi câu một mẫu âm khó: dùng E5-Small gốc tìm trên cả 61.425 Điều, lấy ngẫu nhiên một Điều sai nằm ở khoảng hạng 5–30. Bốn Điều sai đứng đầu bị bỏ vì có thể cũng trả lời được câu hỏi mà bộ dữ liệu chưa gán nhãn.

d) Kết quả trên tập kiểm tra

![Quá trình huấn luyện](assets/charts/H3_huan_luyen.png)

*Hình 3.7. Hàm mất mát và MRR@10 qua các epoch.*

| Epoch | Trong lô: mất mát | Trong lô: MRR@10 | Trong lô: R@10 | Âm khó: mất mát | Âm khó: MRR@10 | Âm khó: R@10 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 (gốc) | – | 0,784 | 0,924 | – | 0,784 | 0,924 |
| 1 | 0,608 | 0,773 | 0,939 | 1,021 | 0,809 | 0,943 |
| 2 | 0,074 | **0,813** | 0,939 | 0,249 | 0,831 | 0,958 |
| 3 | 0,048 | 0,812 | 0,954 | 0,186 | 0,839 | 0,958 |
| 4 | 0,031 | 0,808 | 0,947 | 0,137 | 0,839 | 0,958 |
| 5 | 0,026 | 0,809 | 0,947 | 0,124 | **0,842** | 0,958 |

*Bảng 3.9. Kết quả từng epoch trên 262 câu kiểm tra.*

- Chỉ dùng mẫu âm trong lô: từ epoch 2 hàm mất mát xuống dưới 0,08. Bài toán đã quá dễ, mô hình gần như không còn gì để học và MRR@10 dừng ở 0,81.
- Thêm mẫu âm khó: hàm mất mát cao hơn ở mọi epoch vì mô hình phải phân biệt các Điều gần giống nhau, và MRR@10 tăng đều tới 0,842. Mức tăng sau epoch 3 rất nhỏ (0,839 lên 0,842), nên không huấn luyện thêm.
- Thời gian: 49 phút và 71 phút trên GPU của máy xách tay.

Cấu hình thêm mẫu âm khó, epoch 5, được chọn để đo trên tập kiểm thử ở mục 3.6.

## 3.6. So sánh các mô hình

a) Các mô hình và cách đo. Bảy cách tìm được đo trên cùng câu hỏi, cùng kho và cùng một hàm tính điểm; mỗi mô hình được dùng đúng theo hướng dẫn của tác giả.

| Cách tìm | Số chiều | Tham số (triệu) | Cách dùng |
| :--- | ---: | ---: | :--- |
| BM25 | – | 0 | Đếm từ trùng, $k_1 = 1{,}2$, $b = 0{,}75$; mốc so sánh không dùng học sâu |
| MiniLM-L12 | 384 | 117,7 | Văn bản thô, đọc tối đa 128 token |
| BKAI | 768 | 135,0 | Tách từ tiếng Việt trước, 256 token |
| E5-Small | 384 | 117,7 | Tiền tố `query:`, `passage:`, 512 token |
| E5-Base | 768 | 278,0 | Như E5-Small |
| BGE-M3 | 1.024 | 567,8 | Văn bản thô, cắt ở 512 token |
| E5-Small tinh chỉnh | 384 | 117,7 | Như E5-Small, trọng số của mục 3.5 |

*Bảng 3.10. Bảy cách tìm được so sánh.*

Với $Q$ câu hỏi và $r_i$ là hạng của đoạn đúng đầu tiên của câu thứ $i$:

> **Công thức 3.7.** $\text{Recall@}k = \dfrac{1}{|Q|}\sum_{i} \mathbb{1}[r_i \le k]$

> **Công thức 3.8.** $\text{MRR@10} = \dfrac{1}{|Q|}\sum_{i} \dfrac{\mathbb{1}[r_i \le 10]}{r_i}$

- Recall@k, viết tắt R@k, trả lời câu “đoạn đúng có nằm trong $k$ đoạn đầu không”; quyết định cross-encoder có cơ hội thấy nó hay không.
- MRR@10 thưởng cho thứ hạng: đứng đầu được 1 điểm, đứng thứ hai 0,5, ngoài 10 hạng đầu được 0. Đây là chỉ số chính.
- nDCG@10 tính thêm trường hợp một câu có nhiều đoạn đúng.
- Khoảng tin cậy 95%: lấy mẫu lại 2.000 lần tập câu hỏi (bootstrap). Hai mô hình có khoảng chồng lên nhau nhiều thì chưa thể nói bên nào hơn.

Kho đo của Zalo ở bảng chung gồm các Điều chứa đáp án và 10.000 Điều lấy ngẫu nhiên, giống nhau cho mọi mô hình, vì mô hình lớn cần nhiều giờ để nhúng hết 61.425 Điều trên máy của đề tài. Ba cách tìm chính được đo thêm trên toàn bộ kho.

b) Kết quả trên bộ Zalo

| Cách tìm | MRR@10 | Khoảng tin cậy | nDCG | R@1 | R@5 | R@10 | R@20 |
| :--- | ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | 0,763 | 0,739–0,787 | 0,805 | 0,665 | 0,890 | 0,937 | 0,963 |
| MiniLM‑L12 | 0,519 | 0,490–0,547 | 0,581 | 0,407 | 0,690 | 0,780 | 0,844 |
| BKAI | 0,911 | 0,894–0,928 | 0,927 | 0,868 | 0,963 | 0,978 | 0,987 |
| E5‑Small | 0,731 | 0,706–0,756 | 0,780 | 0,632 | 0,876 | 0,935 | 0,973 |
| E5‑Base | 0,722 | 0,698–0,748 | 0,774 | 0,613 | 0,860 | 0,938 | 0,964 |
| BGE‑M3 | **0,823** | 0,801–0,845 | **0,856** | **0,736** | **0,934** | **0,958** | **0,981** |
| E5‑Small tinh chỉnh | 0,749 | 0,723–0,774 | 0,792 | 0,662 | 0,862 | 0,933 | 0,968 |

*Bảng 3.11. Kết quả trên bộ kiểm thử Zalo (788 câu, kho chung).*

- BGE-M3, mô hình lớn nhất, dẫn đầu. E5-Base lớn gấp hơn hai lần E5-Small nhưng không tốt hơn.
- BKAI có điểm cao bất thường. Theo thẻ mô hình, BKAI đã được huấn luyện trên chính dữ liệu cuộc thi Zalo, nên có thể đã thấy các câu kiểm thử; con số này không dùng để so sánh.
- BM25 cao hơn E5-Small vì câu hỏi Zalo dùng nhiều từ của chính Điều luật. Đây là lý do hệ thống cộng thêm điểm từ khóa vào cosine (Chương 4).
- Tinh chỉnh nâng MRR@10 từ 0,731 lên 0,749. Khoảng tin cậy của mức tăng là −0,003 đến 0,039, có chứa số 0, nên chưa đủ để khẳng định.

| Cách tìm, trên 61.425 Điều | MRR@10 | Khoảng tin cậy | R@1 | R@10 | Sau chấm lại |
| :--- | ---: | :---: | ---: | ---: | ---: |
| BM25 | 0,578 | 0,550–0,605 | 0,445 | 0,825 | 0,576 |
| E5-Small | 0,562 | 0,533–0,591 | 0,452 | 0,793 | 0,577 |
| E5-Small tinh chỉnh | 0,585 | 0,556–0,615 | 0,484 | 0,789 | 0,590 |

*Bảng 3.12. Ba cách tìm trên toàn bộ kho Zalo.*

Kho lớn gấp sáu lần thì có thêm nhiều Điều gần giống đáp án, nên mọi con số đều thấp hơn. BM25 không còn dẫn trước bản tinh chỉnh, mô hình gốc vẫn thấp nhất trong ba. Tinh chỉnh tăng MRR@10 từ 0,562 lên 0,585; khoảng tin cậy của mức tăng là 0,000 đến 0,046, tức vừa chạm ngưỡng có ý nghĩa.

c) Kết quả trên dữ liệu của hệ thống

| Cách tìm | MRR@10 | Khoảng tin cậy | nDCG | R@1 | R@5 | R@10 | R@20 |
| :--- | ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | 0,585 | 0,513–0,654 | 0,561 | 0,465 | 0,764 | 0,811 | 0,898 |
| MiniLM‑L12 | 0,340 | 0,269–0,416 | 0,343 | 0,268 | 0,449 | 0,520 | 0,567 |
| BKAI | 0,607 | 0,538–0,673 | 0,588 | 0,472 | 0,795 | 0,858 | 0,921 |
| E5‑Small | 0,647 | 0,577–0,715 | 0,625 | 0,535 | 0,780 | 0,890 | **0,929** |
| E5‑Base | 0,620 | 0,549–0,693 | 0,591 | 0,520 | 0,787 | 0,827 | 0,890 |
| BGE‑M3 | **0,764** | 0,699–0,827 | **0,698** | **0,685** | **0,850** | **0,898** | 0,906 |
| E5‑Small tinh chỉnh | 0,547 | 0,473–0,625 | 0,540 | 0,441 | 0,693 | 0,780 | 0,835 |

*Bảng 3.13. Kết quả trên bộ EAKWP (127 câu, 4.495 đoạn).*

![MRR@10 của bảy cách tìm](assets/charts/H3_mrr_ci.png)

*Hình 3.8. MRR@10 và khoảng tin cậy 95% trên hai bộ câu hỏi.*

- BGE-M3 tốt hơn E5-Small 0,117 và khoảng tin cậy của mức chênh (0,063 đến 0,174) không chứa 0: hơn thật.
- E5-Small đứng thứ hai, nhưng chênh lệch với E5-Base, BKAI và BM25 nằm trong sai số của 127 câu.
- Bản tinh chỉnh kém mô hình gốc 0,100 (khoảng tin cậy −0,164 đến −0,036): kém thật. Nguyên nhân ở mục 3.7.
- Thứ tự trên hai bộ khác nhau. Một mô hình tốt trên bộ dữ liệu công khai chưa chắc tốt trên tài liệu của doanh nghiệp, nên phải đo trên chính dữ liệu sẽ dùng.

Hình 3.9 cho thấy phần đoạn đúng lọt vào $k$ hạng đầu; E5-Small có dấu sao là bản tinh chỉnh.

![Recall@k của bảy cách tìm](assets/charts/H3_recall_k.png)

*Hình 3.9. Recall@k trên hai bộ câu hỏi.*

d) Thêm bước chấm lại

| Cách tìm | Zalo: trước → sau | EAKWP: trước → sau | EAKWP: Recall@1 trước → sau |
| :--- | :---: | :---: | :---: |
| BM25 | 0,763 → 0,731 | 0,585 → 0,736 | 0,465 → 0,654 |
| MiniLM-L12 | 0,519 → 0,645 | 0,340 → 0,498 | 0,268 → 0,457 |
| BKAI | 0,911 → 0,755 | 0,607 → 0,727 | 0,472 → 0,638 |
| E5-Small | 0,731 → 0,724 | 0,647 → 0,761 | 0,535 → 0,669 |
| E5-Base | 0,722 → 0,717 | 0,620 → 0,735 | 0,520 → 0,661 |
| BGE-M3 | 0,823 → 0,715 | 0,764 → 0,754 | 0,685 → 0,677 |
| E5-Small tinh chỉnh | 0,749 → 0,728 | 0,547 → 0,696 | 0,441 → 0,622 |

*Bảng 3.14. MRR@10 trước và sau khi cross-encoder chấm lại 20 đoạn đầu.*

- Trên dữ liệu của hệ thống, cross-encoder nâng E5-Small từ 0,647 lên 0,761; khoảng tin cậy của mức tăng là 0,059 đến 0,173. Bước này đáng với thời gian nó tốn.
- Sau khi chấm lại, E5-Small (0,761) ngang BGE-M3 (0,754). Mô hình nhỏ chỉ cần đưa được đoạn đúng vào 20 ứng viên, việc xếp hạng để cross-encoder làm.
- Trên Zalo, cross-encoder không giúp các mô hình mạnh, còn làm giảm điểm của BGE-M3 và BKAI: nó học từ câu hỏi tìm kiếm chung trên web, không phải văn bản luật, và chỉ đọc 800 ký tự đầu của mỗi Điều.

e) Thời gian

![Thời gian nhúng một câu hỏi](assets/charts/H3_thoi_gian.png)

*Hình 3.10. Thời gian nhúng một câu hỏi trên CPU.*

E5-Small nhanh nhất: 23 ms một câu, so với 54 ms của E5-Base và 163 ms của BGE-M3. Khi nạp tài liệu chênh lệch còn lớn hơn: trên cùng GPU, E5-Small nhúng 26 đoạn mỗi giây, BGE-M3 chỉ 2,3 đoạn, tức nhúng lại 4.495 đoạn mất khoảng 3 phút so với 33 phút. BM25 trả lời dưới 1 ms.

f) Lựa chọn

| Tiêu chí | E5-Small + cross-encoder | BGE-M3 | E5-Small tinh chỉnh + cross-encoder |
| :--- | :--- | :--- | :--- |
| MRR@10 trên dữ liệu của hệ thống | 0,761 | 0,764 (0,754 nếu chấm lại) | 0,696 |
| Tham số | 118 triệu, thêm 118 triệu để chấm lại | 568 triệu | 118 triệu, thêm 118 triệu |
| Nhúng câu hỏi trên CPU | 23 ms | 163 ms | 26 ms |
| Có điểm để từ chối câu không có đáp án | Có | Không, chỉ có cosine | Có |
| Kết luận | **Đang dùng** | Hướng nâng cấp khi có GPU | Không dùng |

*Bảng 3.15. So sánh ba phương án.*

Hệ thống chạy trên máy chủ không có GPU, nên chọn E5-Small gốc kèm cross-encoder: chất lượng ngang BGE-M3, nhẹ hơn và có sẵn điểm để quyết định từ chối.

## 3.7. Phân tích lỗi

a) Vì sao tinh chỉnh tốt hơn trên Zalo nhưng kém hơn trên dữ liệu của hệ thống

| Nhóm câu hỏi của bộ EAKWP | Số câu | Gốc | Tinh chỉnh |
| :--- | ---: | ---: | ---: |
| Câu tự nhiên viết tay | 20 | 0,392 | **0,497** |
| Câu về luật tham khảo | 12 | 0,686 | **0,741** |
| Câu về tài liệu hướng dẫn và tiếp thị | 28 | 0,804 | **0,848** |
| Câu nêu tên tài liệu và số Điều | 50 | **0,778** | 0,483 |
| Câu về trang web KB2 và thuộc tính | 17 | **0,277** | 0,161 |

*Bảng 3.16. MRR@10 theo nhóm câu hỏi.*

- Với câu hỏi nói theo lời thường, mô hình tinh chỉnh tốt hơn, đúng với điều nó đã học: “Nhân viên có được phép chia sẻ mật khẩu tài khoản nội bộ cho đồng nghiệp không?” từ hạng 22 lên hạng 1.
- Với câu hỏi nêu đích danh tài liệu, nó kém hẳn. Trong 50 câu này, kết quả đứng đầu nằm đúng tài liệu ở 38 câu với mô hình gốc, chỉ còn 19 câu sau tinh chỉnh.

| Câu hỏi | Hạng đoạn đúng: gốc → tinh chỉnh | Tinh chỉnh đưa lên đầu |
| :--- | :---: | :--- |
| Theo Thỏa ước lao động tập thể, Điều 10 (Các khoản hỗ trợ và phụ cấp) quy định những gì? | 1 → 17 | Bộ luật Lao động, Điều 75. Thỏa ước lao động tập thể |
| Theo Quy chế hoạt động Hội đồng Quản trị, Điều 17 (Biên bản họp) quy định những gì? | 1 → 5 | Luật Doanh nghiệp, Điều 153. Hội đồng quản trị |
| Quy định về bảo mật và quản lý mật khẩu của nhân viên? | 29 → 1 | Chính sách an ninh thông tin, mục 3. Mật khẩu (đúng) |

*Bảng 3.17. Ba câu hỏi trước và sau tinh chỉnh.*

Nguyên nhân nằm ở dữ liệu huấn luyện. Bộ Zalo chỉ có văn bản luật; trong 3.298 câu hỏi, không câu nào nêu số Điều và chỉ 8 câu nhắc tên văn bản. Mô hình học rằng “thỏa ước lao động tập thể” là một chủ đề, đáp án là Điều luật nói về chủ đề đó; nó không biết đây còn có thể là tên một tài liệu của công ty. Tinh chỉnh chỉ có lợi khi dữ liệu huấn luyện giống dữ liệu sẽ dùng.

Một cách chữa đơn giản là lấy trung bình trọng số của mô hình gốc và mô hình tinh chỉnh, mỗi bên một nửa. Tỷ lệ này chọn trước khi đo.

| Mô hình | Zalo | EAKWP | EAKWP: câu tự nhiên | EAKWP: câu nêu số Điều | EAKWP: sau chấm lại |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Gốc | 0,731 | 0,647 | 0,392 | 0,778 | 0,761 |
| Tinh chỉnh | 0,749 | 0,547 | 0,497 | 0,483 | 0,696 |
| Trung bình trọng số | 0,757 | 0,571 | 0,483 | 0,576 | 0,746 |

*Bảng 3.18. MRR@10 khi lấy trung bình trọng số.*

- Trên Zalo, bản trung bình tốt nhất trong ba bản và hơn mô hình gốc 0,026, khoảng tin cậy 0,010 đến 0,041 không chứa 0.
- Trên dữ liệu của hệ thống, nó giữ được gần hết lợi ích ở câu tự nhiên (0,483) và lấy lại một phần ở câu nêu số Điều, nhưng tính chung vẫn kém mô hình gốc 0,076. Vì vậy hệ thống vẫn dùng mô hình gốc.
- Muốn hơn mô hình gốc thì cần cặp câu hỏi – đoạn đúng lấy từ chính tài liệu của doanh nghiệp. Vòng phản hồi ở Chương 5 thu thập dần loại dữ liệu này.

b) Bỏ dấu tiếng Việt

| Mô hình E5-Small | MRR@10 | Recall@1 | Recall@10 |
| :--- | ---: | ---: | ---: |
| Câu hỏi và tài liệu đều có dấu | 0,647 | 0,535 | 0,890 |
| Câu hỏi và tài liệu đều bỏ dấu | 0,232 | 0,197 | 0,339 |
| Chỉ câu hỏi bỏ dấu | 0,146 | 0,126 | 0,205 |

*Bảng 3.19. Ảnh hưởng của dấu tiếng Việt.*

Không có dấu, “cổ phần” và “có phần” thành một chuỗi, còn token con tách ra khác hẳn lúc mô hình học. Vì vậy hệ thống luôn giữ dấu khi nhúng và sửa lỗi dấu do OCR ở bước đọc tệp. Người dùng gõ câu hỏi không dấu vẫn là điểm yếu: đây là nguyên nhân ca kiểm thử HD-07 không đạt ở Chương 5.

c) Vì sao không dùng cosine để từ chối

![Điểm cao nhất của câu có và không có đáp án](assets/charts/H3_diem_tu_choi.png)

*Hình 3.11. Cosine và điểm cross-encoder của câu có và không có đáp án.*

- Cosine: câu “Cách làm bánh pizza hải sản phô mai?” vẫn được 0,83, sát các câu có đáp án (từ 0,84). Không có ngưỡng nào tách được hai nhóm.
- Điểm cross-encoder: đặt ngưỡng ở −1,5 thì 125/127 câu có đáp án qua cổng và 11/13 câu không có đáp án bị chặn.
- Hai câu lọt cổng là “Công ty có bao nhiêu nhân viên?” và “Số lượng thành viên Ban Kiểm soát của công ty là bao nhiêu?”. Kho có đoạn rất giống về dạng câu nhưng nói về đối tượng khác. Những câu này phải nhờ các bước sau của Agent và LLM (Chương 5).

d) Nhìn không gian vector

![Bản đồ vector của bảy tài liệu](assets/charts/H3_ban_do_vector.png)

*Hình 3.12. Vector của bảy tài liệu chiếu xuống hai chiều bằng t-SNE.*

Mô hình chưa từng thấy các tài liệu này mà vẫn xếp chúng theo chủ đề: Điều lệ và Quy chế HĐQT nằm lẫn nhau vì cùng nói về quản trị công ty; Nội quy lao động giáp Bộ luật Lao động; tài liệu NIST tiếng Anh đứng riêng. Hình cũng cho thấy vì sao hệ thống khó chọn đúng tài liệu: ở những vùng lẫn nhau, vector không cho biết đoạn nào thuộc văn bản của công ty, đoạn nào là luật. Phần này do đồ thị tri thức giải quyết ở Chương 4.

## 3.8. KẾT LUẬN

- V1: mô hình nhúng biến câu hỏi và đoạn văn thành vector 384 số qua 12 tầng chú ý; đoạn cùng nghĩa có cosine cao hơn, như ví dụ xuyên suốt đã cho thấy.
- V2: huấn luyện trên 2.130 câu, chọn cấu hình trên 262 câu, đo trên 788 câu Zalo và 127 câu của hệ thống; các phần không chung đáp án.
- V3: tinh chỉnh trên máy cá nhân chạy được trong 71 phút và tăng nhẹ trên văn bản luật (MRR@10 từ 0,731 lên 0,749, chưa vượt sai số), nhưng làm kém đi trên tài liệu của doanh nghiệp (0,647 xuống 0,547) vì dữ liệu huấn luyện khác dữ liệu sử dụng.
- V4: BGE-M3 là mô hình nhúng tốt nhất, nhưng E5-Small kèm cross-encoder đạt chất lượng ngang nó (0,761 và 0,754) với thời gian nhúng câu hỏi bằng một phần bảy. Hệ thống dùng phương án này.
- V5: mô hình yếu nhất ở câu hỏi không dấu và ở việc phân biệt tài liệu cùng chủ đề. Điểm thứ hai là lý do cần đồ thị tri thức ở Chương 4.

<!-- PAGEBREAK -->
