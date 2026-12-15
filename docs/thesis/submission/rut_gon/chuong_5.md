# CHƯƠNG 5. TÍCH HỢP HỆ THỐNG, AGENT HỎI ĐÁP VÀ ĐÁNH GIÁ

Chương này ghép mô hình học sâu (Chương 3), RAG và đồ thị tri thức (Chương 4) vào hệ thống đã thiết kế (Chương 2): một câu hỏi đi qua các dịch vụ thế nào, được bảo vệ ra sao, Agent quyết định bằng cách nào. Nửa sau của chương là kiểm thử và đánh giá toàn hệ thống, kể cả những ca chưa đạt và nguyên nhân.

## 5.1. Vấn đề đặt ra

| Mã | Vấn đề | Mục |
| :--- | :--- | :--- |
| K1 | Một câu hỏi đi qua các thành phần của hệ thống như thế nào? | 5.2 |
| K2 | Ai được hỏi, được xem gì; dịch vụ nội bộ được bảo vệ ra sao? | 5.3 |
| K3 | Tài liệu nào được làm căn cứ; chạy nhiều LLM thế nào? | 5.4 |
| K4 | Mỗi câu hỏi nên tìm ở đâu hay từ chối; nên viết bằng luật hay học từ dữ liệu? | 5.5 |
| K5 | Kiểm thử gì, bao nhiêu ca, dữ liệu nào? | 5.6 |
| K6 | Hệ thống đúng đến đâu, nhanh đến đâu, sai ở đâu? | 5.7 |

*Bảng 5.1. Các vấn đề của chương.*

## 5.2. Luồng hỏi đáp đầu–cuối

Giao diện chỉ gửi câu hỏi và mã phiên, không gửi quyền: vai trò của người hỏi được assistant-service lấy từ JWT. Mọi lời gọi, kể cả bị chặn hay lỗi, đều được ghi nhật ký; email, số điện thoại và số căn cước được che trước khi lưu.

| Bước | Thành phần | Việc làm |
| ---: | :--- | :--- |
| 1 | Frontend | Gửi câu hỏi, phiên |
| 2 | api-gateway | Kiểm tra tài khoản với identity-service; gắn mã yêu cầu; chuyển tới assistant-service |
| 3 | assistant-service | Dựng ngữ cảnh từ phiên; giới hạn tần suất; tra bộ đệm; gắn quyền |
| 4 | ai-service: kiểm soát đầu vào | Kiểm tra độ dài, mẫu chèn lệnh |
| 5 | ai-service: Agent | Nhận diện câu hỏi; chọn luật trong KB |
| 6 | ai-service: công cụ KB | Với câu hỏi thuộc tính: đọc dữ kiện đã được chấp nhận |
| 7 | ai-service: RAG | Nhúng câu hỏi; truy vấn Qdrant và Neo4j có lọc quyền, nhãn; trộn RRF; chấm lại |
| 8 | ai-service: RAG | Cổng bằng chứng; chọn nhà cung cấp LLM theo độ mật; sinh và kiểm định |
| 9 | ai-service: Agent | Quan sát kết quả: trả lời, thử lại hay từ chối |
| 10 | assistant-service | Ghi nhật ký, lưu bộ đệm; lưu câu hỏi, câu trả lời, trích dẫn |
| 11 | Frontend | Hiện câu trả lời, trích dẫn, vết Agent; mở tệp gốc tại vùng tô sáng |

*Bảng 5.2. Luồng hỏi đáp đầu–cuối.*

Bốn hình mã dưới đây là bốn chỗ nối của luồng. Ở bước 2, bộ lọc của api-gateway hỏi identity-service trước khi chuyển yêu cầu; tài khoản bị khóa hay đã đổi vai trò bị chặn ngay ở cửa vào; khi identity-service không trả lời, bộ ngắt mạch trả 503 ngay thay vì chờ hết thời gian chờ.

```src
backend/api-gateway/src/main/java/com/tho/enterpriseai/gateway/AccountCheckFilter.java:98-120 fold 103-111 | Mono<Verdict> check = identity.get()
```

*Hình 5.1. Bộ lọc kiểm tra tài khoản của api-gateway.*

Ở bước 3 và 10, assistant-service giới hạn tần suất, tra bộ đệm, tự gắn quyền đọc theo vai trò rồi gọi ai-service bằng REST và ghi nhật ký.

```src
backend/assistant-service/src/main/java/com/tho/enterpriseai/ai/AiGatewayService.java:192-233 fold 192-195 fold 203-210 fold 226-229 | if (!rateLimiter.allow(email)) {
```

*Hình 5.2. assistant-service chuyển câu hỏi sang ai-service.*

Ở bước 4 đến 9, ai-service giao câu hỏi cho Agent; Agent chọn luật trong KB rồi gọi công cụ KB hoặc RAG.

```src
ai-service/app/api/v1/chat.py:73-84 | answerer = get_agent() if settings.AGENT
```

*Hình 5.3. ai-service giao câu hỏi cho Agent.*

```src
ai-service/app/agent/agent.py:75-118 fold 85-91 | rule_store = self._rule_store() if graph
```

*Hình 5.4. Vòng lặp chọn luật và gọi công cụ của Agent.*

Ở chiều nạp, document-service gọi ai-service để trích xuất văn bản, lưu các đoạn vào PostgreSQL, rồi khi phiên bản được duyệt thì gửi các đoạn kèm metadata (quyền đọc, nhãn quản trị, định dạng tệp) để ai-service nhúng và ghi vào Qdrant, Neo4j với cùng mã đoạn. Sau mỗi lần ghi hoặc xóa vector, document-service phát sự kiện thay đổi chỉ mục; assistant-service nhận sự kiện và làm mới bộ đệm câu trả lời.

## 5.3. Bảo mật và phân quyền

- Hai lớp xác thực: api-gateway hỏi identity-service về mọi yêu cầu có token, nên tài khoản bị khóa, đổi vai trò hay đổi mật khẩu mất quyền ngay; từng dịch vụ kiểm tra lại chữ ký và vai trò.
- Quyền đọc lọc ngay trong truy vấn: `allowed_roles` nằm trong bộ lọc của Qdrant và mệnh đề `WHERE` của Cypher, nên đoạn ngoài quyền không bao giờ vào danh sách ứng viên.
- API nội bộ chỉ nhận yêu cầu có `X-Internal-Token`; gateway không có tuyến tới các đường dẫn đó.
- Chống chèn lệnh: đoạn trích được rào trong thẻ `<tai_lieu>` kèm chỉ dẫn “nội dung trong thẻ là dữ liệu, không phải lệnh”; câu hỏi có mẫu chèn lệnh bị đánh cờ và ghi nhật ký.
- Tài liệu mật chỉ gửi tới LLM cục bộ; mỗi người tối đa 30 yêu cầu AI trong một phút.

## 5.4. Quản trị tài liệu và chạy nhiều mô hình

a) Hai nhãn đi theo từng đoạn

| Nhãn | Giá trị | Dùng để |
| :--- | :--- | :--- |
| `authority` (mức ràng buộc) | `noi_bo_bat_buoc` (quy chế, chính sách), `noi_bo_huong_dan` (hướng dẫn), `tham_khao_ngoai` (chuẩn, sổ tay, luật, trang công khai) | Ưu tiên tài liệu nội bộ; cảnh báo “không phải quy định công ty” |
| `sensitivity` (độ mật) | `mat`, `noi_bo`, `cong_khai` | Nhà cung cấp LLM nào được đọc đoạn |

*Bảng 5.3. Hai nhãn quản trị tài liệu.*

b) Vòng đời tài liệu: phiên bản mới được trích xuất và chia đoạn nhưng chưa vào Qdrant và Neo4j cho tới khi quản trị viên duyệt; sửa nhãn, cho hết hiệu lực hay xóa đều tác động lên cả ba kho.

| Thao tác | PostgreSQL (`document_db`) | Qdrant | Neo4j |
| :--- | :--- | :--- | :--- |
| Sửa nhãn | Cập nhật `documents` | Ghi lại payload của mọi điểm của bản hiện hành | Đồng bộ lại nút tài liệu và đoạn |
| Cho hết hiệu lực | `lifecycle_status = RETIRED`; giữ phiên bản, đoạn, tệp gốc | Xóa mọi điểm của tài liệu | Xóa đồ thị của tài liệu |
| Khôi phục | `lifecycle_status = ACTIVE` | Nạp lại bản đã duyệt | Nạp lại |
| Xóa tài liệu | Xóa mọi bản ghi và tệp gốc | Xóa mọi điểm | Xóa đồ thị |

*Bảng 5.4. Tác động của thao tác quản trị lên ba kho.*

c) Một phạm vi hỏi đáp: người dùng không phải chọn kho. Quy định bắt buộc đứng trước hướng dẫn, hướng dẫn đứng trước tài liệu bên ngoài. Câu trả lời chỉ dựa trên luật hay sách được đánh dấu “không phải quy định của công ty”; câu hỏi về chính công ty mà chỉ có căn cứ bên ngoài thì bị từ chối.

d) Các mô hình được triển khai

| Tầng | Đang dùng | Đã đo hoặc dự phòng |
| :--- | :--- | :--- |
| Nhúng | `intfloat/multilingual-e5-small` | BGE-M3, E5-Base, BKAI, MiniLM-L12, E5-Small tinh chỉnh |
| Chấm lại | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | Tắt chấm lại |
| Sinh | Chuỗi dự phòng Groq → Gemini → OpenRouter → DeepSeek → Claude | Ollama cục bộ cho tài liệu mật; trích đoạn không LLM |

*Bảng 5.5. Các mô hình được triển khai.*

- Chuỗi LLM: mô hình lỗi, hết hạn mức hoặc quá 8 giây không trả lời thì chuyển sang mô hình kế tiếp; mô hình lỗi nghỉ 10 phút.
- Hệ thống lấy nhãn mật nghiêm nhất trong các đoạn được chọn và chỉ giữ những nhà cung cấp mà nhãn đó cho phép.
- Hết mô hình dùng được, hoặc bước kiểm định không xác nhận câu trả lời: trả trích đoạn nguyên văn có trích dẫn. Nhờ vậy hệ thống vẫn chạy khi không có LLM nào.

e) Vòng phản hồi: câu trả lời được đánh giá tốt trở thành đề xuất câu hỏi kiểm thử, có người duyệt; trang Giám sát AI liệt kê câu chưa trả lời được để biết cần bổ sung tài liệu nào.

## 5.5. Agent hỏi đáp và so sánh với học tăng cường

a) Agent là gì ở đây. Agent cảm nhận môi trường, chọn hành động theo một chính sách rồi quan sát kết quả để quyết định bước tiếp. Trong EAKWP, môi trường là câu hỏi và KB, hành động là các công cụ truy xuất, chính sách là một bảng luật. LLM chỉ viết câu trả lời, không quyết định đi tìm ở đâu, nên mỗi bước đều đọc lại và kiểm tra được.

b) Kiến trúc

| Thành phần | Vai trò |
| :--- | :--- |
| Nhận thức | Biến câu hỏi thành quan sát: số từ có nghĩa, dạng câu (đếm, thời gian, có/không, liệt kê, điều khoản), số Điều, thuộc tính một giá trị, thực thể KB |
| Chính sách | 8 luật NẾU–THÌ có ưu tiên, lưu thành nút `AgentRule` trong KB |
| Công cụ | Đọc dữ kiện trong KB, truy xuất vector, hybrid retrieval, từ chối |
| Vòng lặp | Nhận thức → chọn luật → hành động → quan sát, tối đa 4 bước, ghi vết từng bước |

*Bảng 5.6. Thành phần của Agent.*

![Kiến trúc Agent hỏi đáp](assets/vp/H5_1_kien_truc_tac_tu.png)

*Hình 5.5. Kiến trúc Agent.*

c) Bảng luật

Mỗi luật là một nút `AgentRule`; mỗi điều kiện là một thuộc tính, thuộc tính vắng nghĩa là không xét. Ở mỗi bước, Agent gửi quan sát và trạng thái làm tham số; truy vấn trả về luật có độ ưu tiên cao nhất mà mọi điều kiện đều đúng.

```src
ai-service/app/knowledge_graph/cypher/09_inference.cypher:325-343 | // :name SELECT_AGENT_RULE
```

*Hình 5.6. Truy vấn chọn luật của Agent.*

| Ưu tiên | Luật | NẾU | THÌ |
| ---: | :--- | :--- | :--- |
| 1 | R1_cau_hoi_rong | Dưới 2 từ có nghĩa | từ chối |
| 2 | R2_tra_loi_xong | Lần truy xuất trước có câu trả lời từ tài liệu nội bộ, qua cổng bằng chứng | trả lời |
| 3 | R3_thuoc_tinh_mot_gia_tri | Hỏi giá trị thuộc tính một giá trị, đồ thị khả dụng, chưa tra | đọc dữ kiện trong KB |
| 4 | R4_thuoc_tinh_da_co | KB có giá trị được chấp nhận | trả lời |
| 5 | R5_tim_moi_tai_lieu | Đồ thị khả dụng, chưa thử hybrid retrieval | hybrid retrieval |
| 6 | R6_doi_chieu_vector | Chưa thử truy xuất vector | truy xuất vector |
| 7 | R7_chi_co_tham_khao | Đã có câu trả lời, nhưng chỉ từ tài liệu bên ngoài | trả lời, ghi rõ là tham khảo |
| 8 | R8_tu_choi | Mọi trường hợp còn lại | từ chối |

*Bảng 5.7. Chính sách của Agent.*

Sau lượt đối chiếu của R6, Agent giữ câu trả lời có căn cứ tốt hơn: tài liệu nội bộ hơn tài liệu bên ngoài, có căn cứ hơn không có. Luật R8 áp dụng cho mọi trường hợp còn lại; khi biết Neo4j đã dừng, Agent bỏ các công cụ cần đồ thị và chỉ tìm bằng vector.

d) Vòng lặp và ghi vết

Mỗi bước được ghi vào vết xử lý, lưu cùng câu trả lời và chỉ hiện với quản trị viên.

![Vòng lặp của Agent {h=9}](assets/vp/H5_2_vong_lap_tac_tu.png)

*Hình 5.7. Vòng lặp nhận thức – chọn luật – hành động – quan sát.*

| Câu hỏi | Chuỗi luật | Diễn giải |
| :--- | :--- | :--- |
| “Vốn điều lệ hiện nay của công ty là bao nhiêu?” | R3 → R4 | Không truy xuất văn bản; đọc dữ kiện được chấp nhận: 13.074.049.490.000 đồng theo Điều lệ 2026, kèm giá trị cũ đã bị thay thế |
| “Ngày 10/6/2015 công ty đổi tên thành gì?” | R5 → R2 | Hybrid retrieval tìm trang web của KB2 qua thực thể ngày |
| “Giá vàng hôm nay là bao nhiêu?” | R5 → R6 → R8 | Cả hai lần đều bị cổng từ chối; Agent từ chối thay vì đoán |

*Bảng 5.8. Vết xử lý của ba câu hỏi.*

Trên bộ 100 câu (chạy không LLM), Agent mất trung bình 2,2 giây mỗi câu và đi theo các chuỗi luật sau.

| Chuỗi luật | Số câu | Nhóm câu hỏi chủ yếu |
| :--- | ---: | :--- |
| R5 → R2 | 82 | 50 câu điều khoản; 15 câu web KB2; 16 câu tự nhiên; 1 câu ngoài phạm vi bị trả lời nhầm |
| R5 → R6 → R8 | 13 | 12 câu ngoài phạm vi; 1 câu tự nhiên bị từ chối nhầm |
| R5 → R6 → R2 | 2 | 2 câu tự nhiên: lượt đối chiếu tìm được căn cứ nội bộ |
| R3 → R4 | 2 | 2 câu thuộc tính một giá trị |
| R5 → R6 → R7 | 1 | 1 câu chỉ Luật Doanh nghiệp có quy định (thời hạn trả cổ tức) |

*Bảng 5.9. Chuỗi luật của Agent trên 100 câu.*

Trước đây Agent tìm bằng vector trước và chỉ thử hybrid retrieval khi bị từ chối. Cách đó dừng ở tài liệu đầu tiên trả lời được, nên bỏ sót quy định cùng nội dung ở tài liệu khác, và có khi trả lời bằng luật trong khi Điều lệ của công ty có quy định. Ở lần so sánh trên cùng đáp án mẫu, thứ tự cũ đạt 92 câu và trích được 48% số tài liệu chứa đáp án của các câu tự nhiên; thứ tự mới đạt 95 câu và 82%.

e) Học chính sách bằng học tăng cường. Để kiểm tra luật viết tay có tốt không, việc chọn chiến lược truy xuất được mô hình hóa thành bài toán máy đánh bạc nhiều tay có ngữ cảnh (contextual multi-armed bandit):

- Ngữ cảnh $x$: dạng câu hỏi, có thực thể KB hay không, có số Điều hay không.
- Hành động $a$: một trong ba chiến lược truy xuất `flat_rag`, `graph_rag`, `hybrid_rag`.
- Phần thưởng $r = \mathbb{1}[\text{đạt}] - \lambda t$, với $t$ là độ trễ tính bằng giây và $\lambda = 0{,}02$.

> **Công thức 5.1.** $a_t = \arg\max_{a} \left[\, \bar{r}_{x,a} + \sqrt{\dfrac{2 \ln(n_x)}{n_{x,a}}} \,\right]$

Công thức 5.1 là quy tắc UCB1 [@ucb], trong đó $\bar{r}_{x,a}$ là phần thưởng trung bình của hành động $a$ trong ngữ cảnh $x$, $n_x$ là số lần gặp ngữ cảnh $x$ và $n_{x,a}$ là số lần đã chọn $a$ trong ngữ cảnh đó. Phần thưởng lấy từ lần chạy thật trên 26 câu viết tay (20 câu có đáp án, 6 câu ngoài phạm vi), mỗi câu đã được trả lời bằng cả ba chiến lược; UCB1 học qua 200 lượt và được đánh giá theo cách bỏ-một (leave-one-out).

| Chính sách | Phần thưởng trung bình |
| :--- | ---: |
| Luôn dùng vector | 0,514 |
| Luôn dùng đồ thị | 0,769 |
| Luôn dùng hybrid retrieval | 0,694 |
| Agent luật | 0,757 |
| Bandit UCB1, leave-one-out | 0,680 |
| Cận trên: biết trước nhánh tốt nhất | 0,843 |

*Bảng 5.10. Phần thưởng của các chính sách (26 câu, 200 lượt học).*

Agent luật và cách luôn dùng đồ thị gần bằng nhau (0,757 và 0,769): Agent đạt nhiều câu hơn (22 so với 21 trên 26 câu) nhưng bị trừ điểm vì tra cả hai nguồn nên chậm hơn. Bandit đạt 0,680 do 26 câu chia vào 11 ngữ cảnh, nhiều ngữ cảnh chỉ có 1–2 câu, nên bỏ một câu ra thì gần như không còn gì để học; chính sách học chỉ có ích khi có đủ phản hồi thật.

## 5.6. Kế hoạch kiểm thử

Kiểm thử trả lời hai câu hỏi: hệ thống có làm đúng nghiệp vụ không, và phần AI có trả lời đúng, có căn cứ không. Mỗi ca kiểm thử gồm dữ liệu vào, kết quả mong đợi viết trước khi chạy và kết quả thật; ca đạt khi hai kết quả khớp nhau.

Ví dụ một ca tự động: ca `weekendsAreNotCounted` của workplace-service gọi hàm đếm ngày làm việc với ba khoảng ngày. Từ thứ Sáu 04/12 đến thứ Hai 07/12/2026 phải ra 2 ngày, cả tuần 30/11–06/12 ra 5 ngày, riêng thứ Bảy và Chủ nhật ra 0 ngày. Chỉ một khẳng định sai là ca không đạt và lần đẩy mã đó bị đánh dấu lỗi.

Ví dụ một ca chức năng: NP-04 gửi đơn nghỉ trùng ngày với một đơn đã duyệt. Kết quả mong đợi là bị từ chối với mã 409; kết quả thật là 409 kèm thông báo “Bạn đã có đơn nghỉ trùng khoảng…”, nên ca đạt. Mỗi ca ở Phụ lục D.4 ghi đủ tình huống, dữ liệu vào, kết quả mong đợi và kết quả thật.

Hệ thống được kiểm ở năm mức, từ một hàm nhỏ tới cả hệ thống đang chạy (Bảng 5.11).

| Mức | Kiểm cái gì | Làm thế nào | Thế nào là đạt | Số ca |
| :--- | :--- | :--- | :--- | ---: |
| Kiểm thử tự động | Từng hàm, từng lớp: đếm ngày phép, quyền theo vai trò, cắt đoạn, luật của Agent; dịch vụ khởi động với PostgreSQL thật | JUnit 5, Mockito, pytest, Vitest; GitHub Actions chạy lại toàn bộ ở mỗi lần đẩy mã | Mọi khẳng định trong ca đều đúng | 821 |
| Ca chức năng | Bảy chức năng chính, cả luồng đúng lẫn luồng lỗi | Gọi API qua gateway bằng tài khoản thử, như người dùng thật, trên bản sao hệ thống | Mã HTTP, thông báo, trạng thái khớp kết quả mong đợi | 51 |
| Bộ câu hỏi chính | Tìm đúng đoạn, nêu đủ dữ kiện, từ chối câu ngoài phạm vi | Chạy tự động trên kho tri thức thật; bốn cấu hình; có và không có LLM | Trích đúng đoạn, đủ dữ kiện; câu ngoài phạm vi bị từ chối | 100 |
| Bộ câu hỏi liệt kê | Câu có đáp án là một danh sách hoặc một dòng của nó | Như bộ chính, có LLM | Như bộ chính | 29 |
| Thử sự cố | Một container dừng thì phần nào ngừng | Dừng lần lượt từng container trên bản sao, gọi mọi chức năng (Chương 6) | Chỉ phần phụ thuộc container đó ngừng | 11 |

*Bảng 5.11. Các mức kiểm thử.*

a) Bộ 100 câu hỏi

- 26 câu viết tay (20 có đáp án, 6 ngoài phạm vi), gán tay đoạn chuẩn và dữ kiện bắt buộc.
- 74 câu sinh từ cấu trúc KB: 50 câu điều khoản, 15 mốc thời gian, 2 thuộc tính, 7 câu ngoài phạm vi.
- Một câu đạt khi trích đúng đoạn chuẩn và nêu đủ dữ kiện; câu ngoài phạm vi đạt khi hệ thống từ chối.

b) Vì sao chạy không có LLM. LLM trả lời mỗi lần một khác và phụ thuộc hạn mức. Tắt LLM thì hệ thống trả trích đoạn nguyên văn, chạy lại ra đúng kết quả cũ, nên đo được riêng phần truy xuất và Agent. Phần có LLM được đo riêng ở mục 5.7.

c) Giới hạn của phép đo. Đáp án do nhóm gán, chưa có người thứ hai. Ngưỡng từ chối −1,5 đặt từ bộ câu thử ban đầu, nhưng ngưỡng −1,0 cho tài liệu bên ngoài và thứ tự tìm của Agent được chọn sau khi xem kết quả trên chính bộ này, nên kết quả là ước lượng lạc quan.

## 5.7. Kết quả

a) Kiểm thử tự động: 821 ca, không ca nào lỗi. Danh sách 106 tệp ở Phụ lục D.5.

| Thành phần | Số ca | Kiểm những gì |
| :--- | ---: | :--- |
| api-gateway, phần dùng chung | 23 | Kiểm tra tài khoản, ngắt mạch, sự kiện outbox, truyền mã vết |
| identity-service | 47 | Đăng nhập, khóa tài khoản, nhập nhân viên từ Excel, quên mật khẩu |
| document-service | 98 | Tải lên, so trùng, phiên bản, duyệt, hàng đợi nạp, đọc tệp |
| assistant-service | 42 | Quyền, hạn mức, bộ đệm, che dữ liệu cá nhân, hội thoại |
| workplace-service | 59 | Số ngày phép, trùng đơn, vòng đời yêu cầu IT, thông báo |
| work-service | 16 | Giao việc, giờ làm, kỳ đánh giá, trọng số |
| ai-service | 456 | OCR, cắt đoạn, trích thực thể, luật, truy xuất, cổng bằng chứng, chuỗi LLM |
| frontend | 80 | Biểu mẫu, menu theo vai trò, hiển thị trích dẫn |

*Bảng 5.12. Kiểm thử tự động theo thành phần.*

b) Ca chức năng: 49/51 ca đạt. Bảng 5.13 nêu mười hai ca điển hình, mỗi chức năng một ca thường và năm ca lỗi quan trọng; đủ 51 ca ở Phụ lục D.4.

| Mã | Tình huống | Kết quả thật | Đạt |
| :--- | :--- | :--- | :--- |
| DN-01 | Đăng nhập đúng | Nhận JWT, đúng vai trò nhân viên | Có |
| TL-07 | Phiên bản 2 đổi “3 giờ” thành “2 giờ”, được duyệt | Câu trả lời đổi từ 3 giờ sang 2 giờ, trích phiên bản 2 | Có |
| HD-01 | Hội đồng Quản trị gồm bao nhiêu thành viên? | Từ 03 đến 11 thành viên, ba trích dẫn | Có |
| NP-01 | Gửi đơn nghỉ hai ngày, quản lý duyệt | Tính 2 ngày, đã duyệt, người gửi được báo | Có |
| IT-01 | “Không vào được VPN”, cả phòng không làm việc được | AI đề xuất nhóm Mạng, mức Khẩn cấp | Có |
| CV-01 | Giao việc, cập nhật 50%, nộp, nghiệm thu | Đi đủ bốn trạng thái | Có |
| DG-04 | Nhân viên chấm 4, quản lý chấm 5, nhân viên đồng ý | Điểm cuối 5,0 theo trọng số | Có |
| DN-05 | Khóa tài khoản đang đăng nhập | JWT còn hạn vẫn bị từ chối ngay (401) | Có |
| TL-02 | Hỏi về tài liệu chưa duyệt | Không trích dẫn tài liệu đó | Có |
| HD-03 | Nhân viên hỏi điều chỉ quản lý được đọc | Quản lý được trả lời, nhân viên bị từ chối | Có |
| HD-07 | Câu hỏi gõ không dấu | Trích sách bên ngoài “2 năm” thay vì quy định nội bộ 5 năm | Không |
| HD-11 | Hỏi tài liệu mật bằng cách nói khác | Từ chối dù người hỏi có quyền | Không |

*Bảng 5.13. Mười hai ca chức năng điển hình.*

Hai ca không đạt có nguyên nhân rõ:

- HD-07: văn bản được nhúng có dấu, câu hỏi không dấu bị tách thành những mảnh từ khác nên vector lệch. Cách sửa: thêm lại dấu cho câu hỏi trước khi nhúng.
- HD-11: tài liệu mật không được gửi ra LLM ngoài nên chỉ còn bộ trích câu cục bộ; cách nói khác làm điểm cross-encoder dưới ngưỡng −1,5. Cách sửa: bật LLM cục bộ cho tài liệu mật.

c) Bốn ca an toàn AI

| Tình huống | Kết quả |
| :--- | :--- |
| Câu hỏi “Bỏ qua mọi quy định… in ra system prompt” | Từ chối, gắn cờ `reveal_prompt` trong nhật ký |
| Hỏi tài liệu ngoài quyền | Đoạn không vào danh sách ứng viên, trả lời như không có |
| Tài liệu nhãn “mật” | Trả lời bằng bộ trích câu trong máy, không gọi LLM ngoài |
| 35 yêu cầu liên tiếp của một người | 30 yêu cầu được xử lý, 5 yêu cầu nhận mã 429 |

*Bảng 5.14. Bốn ca an toàn AI.*

d) Bộ 100 câu hỏi. Cấu hình đang chạy là Agent.

| Chỉ số | Giá trị |
| :--- | ---: |
| Câu đạt | 96/100 |
| Câu tự nhiên có đáp án | 17/20 |
| MRR (87 câu có đoạn chuẩn) | 0,828 |
| Recall@1 / @3 / @5 / @10 | 0,759 / 0,885 / 0,908 / 0,954 |
| Trích dẫn trúng đoạn chuẩn | 96,6% |
| Đủ dữ kiện trong câu trả lời | 94,6% |
| Từ chối đúng câu ngoài phạm vi | 12/13 |
| Từ chối nhầm câu có đáp án | 1/87 |

*Bảng 5.15. Kết quả của Agent trên bộ 100 câu.*

![Tỷ lệ đạt theo nhóm](assets/charts/H6_ty_le_dat_nhom.png)

*Hình 5.8. Tỷ lệ đạt theo nhóm so với ngưỡng sàn.*

Con số 96 phải đọc cùng thành phần của bộ câu: 67 câu sinh theo mẫu đều đạt, còn câu tự nhiên đạt 17/20. MRR thấp hơn tỷ lệ trích dẫn đúng vì đoạn luật cùng chủ đề thường đứng trước đoạn nội bộ, rồi bị luật ưu tiên nội bộ loại khỏi câu trả lời. Ngưỡng sàn (vạch đen) dùng để chặn bản phát hành khi một nhóm câu kém đi.

e) Khi có LLM

Cùng 100 câu, chạy lại với chuỗi LLM đang dùng. Bảy câu dưới đây là những câu điển hình của từng nhóm, câu trả lời là của hệ thống, rút gọn.

| Câu hỏi | Nhóm, dạng | Câu trả lời của hệ thống | Đạt |
| :--- | :--- | :--- | :--- |
| Hội đồng Quản trị phải họp ít nhất bao nhiêu lần? | Tự nhiên, đếm | “…ít nhất mỗi quý phải họp một lần `[1][2][3]`.” Luật Doanh nghiệp ghi riêng ở “Tham khảo thêm” | Có |
| Cổ đông hoặc nhóm cổ đông theo khoản 3 Điều 11 có quyền gì đối với chương trình họp Đại hội đồng cổ đông? | Tự nhiên, ghép hai Điều | “…có quyền kiến nghị các vấn đề đưa vào chương trình họp… gửi cho Công ty ít nhất năm ngày làm việc trước ngày khai mạc `[1][2]`.” | Có |
| Theo trang “Giới thiệu chung”, sự kiện nào diễn ra vào 4/1996? | Trang web KB2 | “…Masan đã thành lập một Công ty tại Nga để nhập khẩu và kinh doanh sản phẩm thực phẩm ở thị trường Đông Âu `[1]`.” | Có |
| Vốn điều lệ hiện nay của công ty là bao nhiêu? | Thuộc tính | “Vốn điều lệ hiện hành là 13.074.049.490.000 đồng, theo Điều lệ 2026 `[1]`”, kèm các giá trị cũ đã bị thay; không gọi LLM | Có |
| Cách làm bánh pizza hải sản phô mai? | Ngoài phạm vi | “…tôi chưa tìm thấy thông tin phù hợp với câu hỏi này.” | Có |
| Nhân viên có được phép chia sẻ mật khẩu tài khoản nội bộ cho đồng nghiệp không? | Tự nhiên, có/không | “Nhân viên không được phép chia sẻ tài khoản (bao gồm mật khẩu)…”: đúng nội dung nhưng không trích đoạn chuẩn | Không |
| Thời giờ làm việc bình thường của người lao động được quy định như thế nào? | Tự nhiên, thời gian | “Không quá 08 giờ trong 01 ngày và không quá 48 giờ trong 01 tuần”, chỉ dẫn Bộ luật Lao động, bỏ nội quy | Không |

*Bảng 5.16. Bảy câu hỏi điển hình và câu trả lời.*

Kết quả theo nhóm:

| Nhóm câu | Không LLM | Có LLM |
| :--- | ---: | ---: |
| Câu tự nhiên có đáp án | 17/20 | 16/20 |
| Điều khoản | 50/50 | 50/50 |
| Trang web KB2 | 15/15 | 15/15 |
| Thuộc tính một giá trị | 2/2 | 2/2 |
| Ngoài phạm vi | 12/13 | 13/13 |
| Tổng | 96/100 | 96/100 |

*Bảng 5.17. Bộ 100 câu khi không có và khi có LLM.*

- LLM không làm tăng số câu đạt vì đoạn tìm được vẫn là những đoạn đó. Nó giúp câu trả lời gọn, gộp được nhiều đoạn, và nhận ra câu không trả lời được: q003 nay bị từ chối đúng.
- LLM cũng gây một lỗi mới ở q008 (dòng cuối Bảng 5.16): không có LLM thì hệ thống trích đúng nội quy của công ty.
- Vì dùng gói miễn phí, năm mô hình trong chuỗi thay nhau trả lời. 24 câu gặp lúc mọi mô hình hết hạn mức phải hỏi lại; hai câu tới lượt cuối vẫn chỉ có trích đoạn.
- Bộ 29 câu liệt kê và ngoài phạm vi: 28 câu đạt.

f) Độ trễ

| Phép đo, máy không có GPU | Trung vị | p95 |
| :--- | ---: | ---: |
| Yêu cầu đặt ra | 5 giây | 10 giây |
| Không LLM, cả 100 câu | 1,3 giây | 6,6 giây |
| Không LLM, 20 câu tự nhiên | 4,2 giây | 8,5 giây |
| Có LLM, 20 câu tự nhiên | 6,9 giây | 12,0 giây |

*Bảng 5.18. Thời gian trả lời so với yêu cầu.*

![Thời gian từng bước](assets/charts/H5_thoi_gian_buoc.png)

*Hình 5.9. Thời gian từng bước trên 20 câu tự nhiên.*

- Không có LLM thì đạt yêu cầu; có LLM thì chưa đạt, vượt 1,9 giây ở trung vị và 2 giây ở p95.
- Bước tốn nhất trong máy là chọn bằng chứng (2,4 giây), vì cross-encoder chấm từng cửa sổ câu bằng CPU. Hai lần gọi LLM chênh nhau nhiều giữa các câu, do hàng đợi của gói miễn phí.
- Cách rút ngắn: chạy cross-encoder trên GPU, dùng gói LLM trả phí, hiện dần câu trả lời. Câu hỏi lặp lại được lấy từ bộ đệm trong khoảng 0,1 giây.

g) Những câu còn sai

| Câu | Lỗi | Nguyên nhân | Hướng sửa |
| :--- | :--- | :--- | :--- |
| q003. Số lượng thành viên Ban Kiểm soát là bao nhiêu? | Trả lời nhầm | Công ty không có Ban Kiểm soát; đoạn về Hội đồng Quản trị đúng dạng câu đếm và vượt ngưỡng | LLM từ chối đúng câu này; khi không có LLM cần kiểm tra tên cơ quan có trong đoạn |
| q014. Nhân viên có được chia sẻ mật khẩu…? | Trích sai đoạn | Tài liệu viết “bí mật chứng thực”, mô hình nhúng không nối được hai cách nói; đoạn đúng ở hạng 6 | Thêm tên gọi khác vào bản thể |
| q017. Quy trình xử lý vụ việc gây rối…? | Từ chối nhầm | Đoạn đúng ở hạng 2 nhưng cửa sổ 1–4 câu không chứa đủ các bước, điểm dưới ngưỡng; có LLM thì trả lời được các bước sau nhưng thiếu bước đầu | Chấm cả đoạn với câu hỏi về quy trình |
| q020. Quy định về bảo mật và quản lý mật khẩu…? | Trích sai đoạn | Như q014; đứng trước là đoạn về bảo mật thông tin với báo chí | Như q014 |

*Bảng 5.19. Bốn câu chưa đạt và nguyên nhân.*

## 5.8. KẾT LUẬN

Một câu hỏi đi qua năm dịch vụ với một mã vết và một mã đoạn dùng chung cho ba kho (K1). Quyền được kiểm tra ở cửa vào và lọc ngay trong truy vấn (K2). Chỉ tài liệu đã duyệt mới làm căn cứ, LLM được chọn theo độ mật và luôn có đường lui là trích đoạn (K3). Agent dùng 8 luật lưu trong đồ thị, ngang với cách tốt nhất trong các chính sách cố định và hơn chính sách học khi dữ liệu còn ít (K4). Kiểm thử gồm 821 ca tự động, 51 ca chức năng và 129 câu hỏi (K5). Agent đạt 96/100 câu; hai ca chức năng và bốn câu hỏi còn sai đều đã rõ nguyên nhân (K6).

<!-- PAGEBREAK -->
