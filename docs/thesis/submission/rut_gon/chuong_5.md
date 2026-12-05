# CHƯƠNG 5. TÍCH HỢP HỆ THỐNG, TÁC TỬ HỎI ĐÁP VÀ ĐÁNH GIÁ

Chương này ghép mô hình học sâu (Chương 3) và cơ sở tri thức (Chương 4) vào hệ thống đã thiết kế ở Chương 2. Chương mô tả luồng hỏi đáp đầu–cuối, bảo mật và phân quyền, quản trị tài liệu khi vận hành AI, tác tử hỏi đáp dựa trên luật và phép so sánh với chính sách học bằng học tăng cường, cách chạy nhiều mô hình, rồi đánh giá toàn hệ thống trên bộ 100 câu hỏi có đáp án và bằng kiểm thử tự động.

## 5.1. Vấn đề đặt ra và phạm vi giải quyết

Việc tích hợp được tổ chức theo bảy vấn đề ở Bảng 5.1.

| Mã | Vấn đề | Mục |
| :--- | :--- | :--- |
| K1 | Một câu hỏi đi qua các thành phần của hệ thống như thế nào? | 5.2 |
| K2 | Ai được hỏi, được xem tài liệu nào; dịch vụ nội bộ được bảo vệ ra sao; hệ thống mở rộng ngang thế nào? | 5.3 |
| K3 | Tài liệu nào được phép làm căn cứ trả lời; tài liệu không phải PDF và PDF quét lỗi dấu xử lý thế nào; vì sao chỉ có một phạm vi hỏi đáp; hệ thống học từ phản hồi thế nào? | 5.4 |
| K4 | Mỗi câu hỏi nên dùng vector, đồ thị, đọc thẳng dữ kiện trong KB hay từ chối? | 5.5 |
| K5 | Chính sách chọn chiến lược nên viết bằng luật hay học từ dữ liệu? | 5.6 |
| K6 | Chạy nhiều mô hình cùng lúc và thay mô hình như thế nào? | 5.7 |
| K7 | Toàn hệ thống trả lời đúng đến đâu, nhanh đến đâu và được kiểm thử thế nào? | 5.8 |

*Bảng 5.1. Các vấn đề của chương.*

## 5.2. Luồng hỏi đáp đầu–cuối

Giao diện gửi câu hỏi và mã phiên hội thoại tới `/api/ai/chat`; giao diện không gửi quyền của người dùng. api-gateway kiểm tra tài khoản (mục 2.3.3) rồi chuyển yêu cầu tới assistant-service. Tại đây, lịch sử hội thoại được đọc từ cơ sở dữ liệu và vai trò của người hỏi được lấy từ claim của JWT trước khi gọi ai-service. Mọi lời gọi, kể cả bị chặn hay lỗi, đều được ghi vào nhật ký AI; email, số điện thoại và số căn cước trong câu hỏi được che trước khi lưu (Bảng 5.2).

| Bước | Thành phần | Việc làm |
| ---: | :--- | :--- |
| 1 | Frontend | Gửi câu hỏi, phiên |
| 2 | api-gateway | Kiểm tra tài khoản với identity-service; gắn mã yêu cầu; chuyển tới assistant-service |
| 3 | assistant-service | Dựng ngữ cảnh từ phiên; giới hạn tần suất; tra bộ đệm; gắn quyền |
| 4 | ai-service: kiểm soát đầu vào | Kiểm tra độ dài, mẫu chèn lệnh |
| 5 | ai-service: tác tử | Nhận diện câu hỏi; chọn luật trong KB |
| 6 | ai-service: công cụ KB | Với câu hỏi thuộc tính: đọc dữ kiện đã được chấp nhận |
| 7 | ai-service: RAG | Nhúng câu hỏi; truy vấn Qdrant và Neo4j có lọc quyền, nhãn; trộn RRF; chấm lại |
| 8 | ai-service: RAG | Cổng bằng chứng; chọn nhà cung cấp LLM theo độ mật; sinh và kiểm định |
| 9 | ai-service: tác tử | Quan sát kết quả: trả lời, thử lại hay từ chối |
| 10 | assistant-service | Ghi nhật ký, lưu bộ đệm; lưu câu hỏi, câu trả lời, trích dẫn |
| 11 | Frontend | Hiện câu trả lời, trích dẫn, vết tác tử; mở tệp gốc tại vùng tô sáng |

*Bảng 5.2. Luồng hỏi đáp đầu–cuối.*

Ba đoạn mã sau là các chỗ nối của luồng trên, mỗi đoạn ghi tệp nguồn ở dòng đầu. Ở bước 2, bộ lọc của api-gateway hỏi identity-service trước khi chuyển yêu cầu; tài khoản bị khóa hay đã đổi vai trò bị chặn ngay ở cửa vào.

```java
// backend/api-gateway/src/main/java/com/tho/enterpriseai/gateway/AccountCheckFilter.java (rút gọn)
return identity.get().uri("/internal/auth/check")   // identity-service
        .header("X-Checked-Token", token).header("X-Original-Path", path)
        .exchangeToMono(answer -> {
            if (answer.statusCode().is2xxSuccessful())
                return answer.releaseBody().then(Mono.just(Verdict.ALLOW));
            ...   // 401, 403: chặn; lỗi: 503
        })
        .flatMap(verdict -> verdict.allowed()
                ? chain.filter(forwarded)   // tới assistant-service
                : write(exchange.getResponse(), verdict.status(), verdict.body()));
```

Ở bước 3 và 10, assistant-service giới hạn tần suất, tra bộ đệm, tự gắn quyền đọc theo vai trò rồi gọi ai-service bằng REST và ghi nhật ký.

```java
// backend/assistant-service/src/main/java/com/tho/enterpriseai/ai/AiGatewayService.java (rút gọn)
public Map<String, Object> chat(Map<String, Object> request) {
    return forward("CHAT", "/api/v1/chat/ask", sanitize(request, CHAT_FIELDS), "citations", true);
}
// trong forward():
if (!rateLimiter.allow(email)) { /* nhật ký RATE_LIMITED, trả 429 */ }
var hit = answerCache.get(role, request);   // câu hỏi lặp lại nguyên văn
body.put("user_roles", Roles.readableBy(role));   // máy khách không tự chọn quyền
Map<String, Object> response = client.post(path, body); // REST tới ai-service
audit(email, role, action, query, documentId, "OK", model, n, started, flags(response));
```

Ở bước 4 đến 9, ai-service giao câu hỏi cho tác tử; tác tử chọn luật trong KB rồi gọi công cụ KB hoặc RAG (mục 5.5).

```py
# ai-service/app/api/v1/chat.py: POST /api/v1/chat/ask
answerer = get_agent() if settings.AGENT_ENABLED else rag_service
response = answerer.ask(query=cleaned_query, allowed_roles=payload.user_roles, ...)

# ai-service/app/agent/agent.py: RuleBasedAgent.ask (rút gọn)
observation = perceive(query)   # nhận thức
while state.steps < MAX_STEPS:
    rule = match(observation, state, store=rule_store) # SELECT_AGENT_RULE trên AgentRule
    if rule.action in ("respond", "refuse"):
        break
    if rule.action == "kb_attribute":   # dữ kiện Claim đã phân định
        response = self.kb_attribute(observation.attribute, query, kwargs.get("allowed_roles"))
    elif rule.action.startswith("retrieve:"):   # RAGService.ask -> retrieve_hits
        response = self.retrieve(query, rule.action.split(":", 1)[1], **kwargs)
```

Ở chiều nạp, document-service gọi ai-service để trích xuất văn bản, lưu các đoạn vào PostgreSQL, rồi khi phiên bản được duyệt thì gửi các đoạn kèm metadata (quyền đọc, nhãn quản trị, định dạng tệp) để ai-service nhúng và ghi vào Qdrant, Neo4j với cùng mã đoạn. Sau mỗi lần ghi hoặc xóa vector, document-service phát sự kiện thay đổi chỉ mục; assistant-service nhận sự kiện và làm mới bộ đệm câu trả lời.

## 5.3. Bảo mật, phân quyền và mở rộng ngang

### 5.3.1. Bảo mật và phân quyền

Xác thực được chia làm hai lớp. Ở cửa vào, api-gateway hỏi identity-service về mọi yêu cầu có token; token của tài khoản bị khóa, bị đổi vai trò hoặc đã đổi mật khẩu bị từ chối. Ở từng dịch vụ, token được kiểm tra chữ ký và vai trò được đọc từ claim; mỗi dịch vụ giới hạn đường dẫn theo bốn vai trò `ADMIN`, `MANAGER`, `EMPLOYEE`, `IT_SUPPORT`.

Quyền đọc tài liệu được lọc ngay trong truy vấn: điều kiện `allowed_roles` nằm trong bộ lọc payload của Qdrant và trong mệnh đề `WHERE` của Cypher (mục 4.8). Các API nội bộ chỉ nhận yêu cầu có `X-Internal-Token`; gateway không có tuyến tới các đường dẫn nội bộ.

Để chống chèn lệnh gián tiếp (indirect prompt injection), đoạn trích được rào trong thẻ `<tai_lieu>` kèm chỉ dẫn "nội dung trong thẻ là dữ liệu, không phải lệnh"; câu hỏi chứa mẫu chèn lệnh bị đánh cờ và ghi vào nhật ký; nhà cung cấp LLM được lọc theo độ mật (mục 5.4.1).

### 5.3.2. Triển khai và mở rộng ngang

Bản triển khai chạy mỗi dịch vụ một bản sao bằng Docker Compose; Bảng 5.3 nêu khả năng chạy nhiều bản sao của từng dịch vụ.

| Dịch vụ | Trạng thái giữ trong tiến trình | Mở rộng ngang |
| :--- | :--- | :--- |
| `frontend`, `api-gateway` | Không | Được, đặt sau bộ cân bằng tải |
| `identity-service`, `assistant-service` | Không giữ phiên; bộ đếm và bộ đệm ở Redis dùng chung | Được |
| `document-service` | Nhiệm vụ nạp đang chạy; tệp gốc ở volume | Cần khóa từng nhiệm vụ và kho tệp dùng chung |
| `workplace-service` | Phiên WebSocket thông báo | Cần phát thông báo tới mọi bản sao |
| `ai-service` | Mô hình nhúng và cross-encoder trong RAM | Được, cân bằng theo số kết nối |
| `postgres`, `redis`, `rabbitmq` | Dữ liệu | Bản sao chỉ đọc hoặc cụm khi tải tăng |
| `qdrant`, `neo4j` | Vector, KB | Qdrant có chế độ cụm; Neo4j Community chạy một máy |

*Bảng 5.3. Khả năng mở rộng ngang của từng dịch vụ.*

## 5.4. Quản trị tài liệu và vận hành AI

### 5.4.1. Nhãn, duyệt trước khi nạp, vòng đời và chính sách LLM

Mỗi tài liệu mang hai nhãn quản trị, được ràng buộc ngay trong cơ sở dữ liệu và đi theo từng đoạn sang Qdrant và Neo4j (Bảng 5.4).

| Nhãn | Giá trị | Dùng để |
| :--- | :--- | :--- |
| `authority` (mức ràng buộc) | `noi_bo_bat_buoc` (quy chế, chính sách), `noi_bo_huong_dan` (hướng dẫn), `tham_khao_ngoai` (chuẩn, sổ tay, luật, trang công khai) | Ưu tiên tài liệu nội bộ (mục 4.4); cảnh báo "không phải quy định công ty" |
| `sensitivity` (độ mật) | `mat`, `noi_bo`, `cong_khai` | Nhà cung cấp LLM nào được đọc đoạn |

*Bảng 5.4. Hai nhãn quản trị tài liệu.*

Phiên bản mới được trích xuất và chia đoạn nhưng chờ duyệt, chưa vào Qdrant và Neo4j. Bản do quản lý tải lên luôn chờ quản trị viên, quản lý được báo khi bản đó được duyệt hoặc bị từ chối (kèm lý do); quản trị viên được tự duyệt bản mình tải lên sau khi xác nhận, lịch sử ghi rõ "Tự duyệt". Mỗi tài liệu có người phụ trách và ngày rà soát (mặc định sau 12 tháng).

Sửa nhãn và cho hết hiệu lực tác động lên cả ba kho (Bảng 5.5). Sửa nhãn không đổi nội dung đoạn: nhãn mới được ghi vào PostgreSQL rồi phiên bản hiện hành được nạp lại để nhãn đi kèm từng vector và từng nút đồ thị; trợ lý dùng nhãn mới sau vài giây.

| Thao tác | PostgreSQL (`document_db`) | Qdrant | Neo4j |
| :--- | :--- | :--- | :--- |
| Sửa nhãn | Cập nhật `documents` | Ghi lại payload của mọi điểm của bản hiện hành | Đồng bộ lại nút tài liệu và đoạn |
| Cho hết hiệu lực | `lifecycle_status = RETIRED`; giữ phiên bản, đoạn, tệp gốc | Xóa mọi điểm của tài liệu | Xóa đồ thị của tài liệu |
| Khôi phục | `lifecycle_status = ACTIVE` | Nạp lại bản đã duyệt | Nạp lại |
| Xóa tài liệu | Xóa mọi bản ghi và tệp gốc | Xóa mọi điểm | Xóa đồ thị |

*Bảng 5.5. Tác động của các thao tác quản trị tài liệu lên ba kho.*

Trước khi gửi đoạn cho LLM, hệ thống lấy nhãn độ mật nghiêm nhất trong các đoạn được chọn và chỉ giữ các nhà cung cấp mà nhãn đó cho phép. Tài liệu mật chỉ được mô hình cục bộ (Ollama) đọc; không có mô hình cục bộ thì hệ thống trả trích đoạn nguyên văn. Các gói miễn phí và các nhà cung cấp chưa được đánh giá về việc chuyển dữ liệu ra nước ngoài chỉ được đọc tài liệu công khai.

### 5.4.2. Nhiều định dạng tệp và sửa lỗi dấu sau OCR

Ngoài PDF, hệ thống nhận DOCX, XLSX, Markdown, HTML và TXT; phần mở rộng và chữ ký đầu tệp đều được kiểm tra. Các định dạng này được đọc theo cấu trúc sẵn có thay vì OCR (Bảng 5.6).

| Định dạng | Cách đọc | Vị trí ghi trong trích dẫn |
| :--- | :--- | :--- |
| DOCX | XML trong gói zip; cấp tiêu đề lấy từ style `Heading N` hoặc đoạn ngắn in đậm; bảng thành dòng "cột: giá trị" | "Tệp DOCX" và đường dẫn mục |
| XLSX | Mỗi sheet một trang; dòng đầu là tên cột | "Sheet N" |
| Markdown, HTML | Tiêu đề `#`, `<h1>`–`<h6>` thành mục; bỏ script, style | "Tệp MD/HTML" và đường dẫn mục |
| TXT | Nhận UTF-8 và cp1258, chuẩn hóa NFC; từ chối tệp chứa byte nhị phân | "Tệp TXT" |

*Bảng 5.6. Đọc tài liệu không phải PDF.*

Tệp không phải PDF không có trình xem tô sáng: trích dẫn hiện đoạn văn và nút tải tệp gốc. Tệp tải về được gửi dạng `attachment` kèm `Content-Security-Policy: sandbox`.

Tesseract với dữ liệu tiếng Việt hay làm mất hoặc đổi dấu chồng; trong KB, dạng sai "cô đông" xuất hiện nhiều hơn dạng đúng "cổ đông". Bộ sửa dấu làm việc theo cụm từ với 33 luật như "cô đông" → "cổ đông", "ủy quyên" → "ủy quyền", "tông giám đốc" → "tổng giám đốc", và chỉ đổi dấu. Mỗi phép thay giữ nguyên số âm tiết và độ dài từng âm tiết để hộp tọa độ từ của OCR và vùng tô sáng vẫn khớp. Áp dụng cho dữ liệu đã có, 3.284 từ được sửa trong 705 đoạn; bản gốc được giữ lại và các đoạn thay đổi được nhúng lại.

### 5.4.3. Một phạm vi hỏi đáp

Người dùng hỏi ở một chỗ, không phải chọn tab. Mọi câu hỏi tìm trong toàn bộ tài liệu người hỏi được đọc, và thứ tự ưu tiên do nhãn mức ràng buộc quyết định (mục 4.4): một lượt tìm riêng trong tài liệu nội bộ giữ chúng trong tập ứng viên; quy định bắt buộc đứng trước hướng dẫn, hướng dẫn đứng trước tài liệu bên ngoài; câu hỏi về chính công ty mà chỉ có căn cứ bên ngoài thì bị từ chối. Ở Hình 5.1, câu trả lời chỉ dựa trên Luật Bảo vệ quyền lợi người tiêu dùng 2023 nên được đánh dấu "Trả lời từ tài liệu tham khảo bên ngoài — không phải quy định của công ty" ở đầu câu trả lời và ở khung nguồn.

![Câu trả lời từ tài liệu tham khảo bên ngoài {h=7.7}](assets/ui/14_tab_tham_khao.png)

*Hình 5.1. Câu trả lời từ tài liệu tham khảo bên ngoài.*

### 5.4.4. Lịch sử hội thoại, bộ đệm, giám sát và vòng phản hồi

Mỗi câu hỏi, câu trả lời và từng đoạn đã trích (kèm phiên bản tài liệu tại thời điểm trả lời) được lưu thành phiên, tin nhắn và trích dẫn trong cơ sở dữ liệu của assistant-service. Người dùng chỉ đọc, đánh giá và xóa được hội thoại của chính mình.

Bộ đệm câu trả lời chỉ phục vụ câu hỏi lặp lại đúng nguyên văn sau khi chuẩn hóa. Khóa bộ đệm là giá trị băm SHA-256 của phiên bản chỉ mục, vai trò, câu hỏi đã chuẩn hóa và phạm vi tài liệu. Mỗi lần nạp, xóa hay cho hết hiệu lực tài liệu, phiên bản chỉ mục tăng thêm một. Chỉ câu hỏi đứng một mình, có trích dẫn và không bị đánh cờ mới được lưu.

Trang giám sát của quản trị viên (Hình 5.2) hiển thị số câu hỏi, tỷ lệ từ chối, độ trễ trung bình và p95, lượt trả từ bộ đệm, lỗi và số đánh giá tốt, chưa tốt, cùng danh sách câu hỏi chưa trả lời được để biết tài liệu nào cần bổ sung. Hình chụp trên hệ thống đang chạy, trong 7 ngày có 106 lượt hỏi, 90 lượt trả lời có trích dẫn và 16 lượt từ chối vì không đủ căn cứ.

![Trang Giám sát AI {h=8.6}](assets/ui/17_giam_sat_ai.png)

*Hình 5.2. Trang Giám sát AI của quản trị viên.*

Câu trả lời được người dùng đánh giá tốt trở thành một đề xuất. Người duyệt (quản lý hoặc quản trị viên, không phải người hỏi) nhận đề xuất thành câu hỏi kiểm thử với đáp án chuẩn là các đoạn đã trích, hoặc loại bỏ. Đề xuất chỉ dùng để kiểm thử trợ lý, không được trích dẫn như tri thức. Hình 5.3 là hàng đợi đề xuất với hai câu trả lời được người dùng đánh giá hữu ích, mỗi câu kèm nguồn đã trích.

![Hàng đợi đề xuất từ người dùng {h=8.6}](assets/ui/16_hang_doi_goi_y.png)

*Hình 5.3. Hàng đợi đề xuất câu hỏi kiểm thử từ đánh giá của người dùng.*

## 5.5. Tác tử hỏi đáp dựa trên luật

### 5.5.1. Tác tử trong EAKWP

Tác tử chọn cách xử lý theo từng câu hỏi: câu "Vốn điều lệ hiện nay là bao nhiêu?" được trả lời bằng dữ kiện đã phân định trong KB (mục 4.7.6); câu nêu "Điều N" dùng đồ thị dẫn chiếu; câu bị cổng bằng chứng từ chối ở đường vector được thử lại bằng truy xuất lai. Tác tử là thực thể cảm nhận môi trường, chọn hành động theo một chính sách và quan sát kết quả để quyết định bước tiếp theo. Ở đây môi trường là câu hỏi và KB, hành động là các công cụ truy xuất, còn chính sách là một bảng luật. Tác tử của EAKWP chọn công cụ bằng luật, không gọi LLM ở bước chọn.

### 5.5.2. Kiến trúc tác tử

| Thành phần | Vai trò |
| :--- | :--- |
| Nhận thức | Biến câu hỏi thành quan sát: dạng câu (đếm, thời gian, có/không, liệt kê, điều khoản), số Điều, thuộc tính một giá trị, thực thể KB |
| Chính sách | 9 luật NẾU–THÌ có ưu tiên, lưu thành nút `AgentRule` trong KB |
| Công cụ | Đọc dữ kiện trong KB, truy xuất vector, truy xuất lai, từ chối |
| Vòng lặp | Nhận thức → chọn luật → hành động → quan sát, tối đa 4 bước, ghi vết từng bước |

*Bảng 5.7. Thành phần của tác tử.*

![Kiến trúc tác tử hỏi đáp](assets/vp/H5_1_kien_truc_tac_tu.png)

*Hình 5.4. Kiến trúc tác tử.*

Bước nhận thức dùng bộ trích thực thể và bản thể của KB.

### 5.5.3. Bảng luật trong KB

Mỗi luật là một nút `AgentRule`; mỗi điều kiện là một thuộc tính, thuộc tính vắng nghĩa là không xét. Ở mỗi bước, tác tử gửi quan sát và trạng thái làm tham số; truy vấn trả về luật có độ ưu tiên cao nhất mà mọi điều kiện đều đúng.

```cy
// ai-service/app/knowledge_graph/cypher/09_inference.cypher: SELECT_AGENT_RULE (rút gọn)
MATCH (r:AgentRule)
WHERE (r.max_content_words IS NULL OR $obs.content_words <= r.max_content_words)
  AND (r.needs_attribute IS NULL OR r.needs_attribute = ($obs.attribute IS NOT NULL))
  AND (r.needs_article IS NULL OR r.needs_article = ($obs.article IS NOT NULL))
  AND (r.needs_graph IS NULL OR r.needs_graph = $state.graph_available)
  AND (r.flag IS NULL OR r.flag IN $flags)
  AND (r.last_answered IS NULL OR r.last_answered = $state.last_answered)
  AND (r.not_tried IS NULL OR NOT r.not_tried IN $state.tried)
RETURN r.id AS id, r.priority AS priority, r.action AS action
ORDER BY r.priority LIMIT 1;
```

| Ưu tiên | Luật | NẾU | THÌ |
| ---: | :--- | :--- | :--- |
| 1 | R1_cau_hoi_rong | Dưới 2 từ có nghĩa | từ chối |
| 2 | R2_tra_loi_xong | Lần truy xuất trước đã qua cổng bằng chứng | trả lời |
| 3 | R3_thuoc_tinh_mot_gia_tri | Hỏi giá trị thuộc tính một giá trị, đồ thị khả dụng, chưa tra | đọc dữ kiện trong KB |
| 4 | R4_thuoc_tinh_da_co | KB có giá trị được chấp nhận | trả lời |
| 5 | R5_dan_chieu_dieu_khoan | Câu nêu "Điều N", đồ thị khả dụng | truy xuất lai |
| 6 | R6_co_thuc_the_trong_kb | Có thực thể KB, cờ bật (mặc định tắt, mục 5.6) | truy xuất lai |
| 7 | R7_mac_dinh_vector | Chưa thử công cụ nào | truy xuất vector |
| 8 | R8_thu_lai_mo_rong | Lần trước bị cổng từ chối, chưa thử truy xuất lai | truy xuất lai |
| 9 | R9_tu_choi | Mọi trường hợp còn lại | từ chối |

*Bảng 5.8. Chính sách của tác tử.*

Hình 5.5 là chín nút `AgentRule` truy vấn trực tiếp trong Neo4j Browser: độ ưu tiên, tên luật, các điều kiện và hành động khớp với Bảng 5.8, vì bảng được lập từ chính các nút này (tệp `08_rules.cypher`).

![Luật tác tử trong Neo4j](assets/neo4j/neo4j_luat_tac_tu.png)

*Hình 5.5. Các luật của tác tử lưu thành nút AgentRule trong Neo4j.*

Luật R9 áp dụng cho mọi trường hợp còn lại; khi Neo4j không khả dụng, tác tử không chọn công cụ cần đồ thị.

### 5.5.4. Vòng lặp và ghi vết

Mỗi bước được ghi vào vết xử lý. Vết được lưu cùng câu trả lời và hiện dưới câu trả lời trong mục "Cách hệ thống xử lý" cho quản trị viên; nhân viên không thấy mục này vì mã luật và thời gian từng bước chỉ có ý nghĩa khi vận hành, kiểm tra tác tử. Bảng 5.9 nêu ba vết điển hình.

![Vòng lặp của tác tử {h=9}](assets/vp/H5_2_vong_lap_tac_tu.png)

*Hình 5.6. Vòng lặp nhận thức – chọn luật – hành động – quan sát.*

| Câu hỏi | Chuỗi luật | Diễn giải |
| :--- | :--- | :--- |
| "Vốn điều lệ hiện nay của công ty là bao nhiêu?" | R3 → R4 | Không truy xuất văn bản; đọc dữ kiện được chấp nhận: 13.074.049.490.000 đồng theo Điều lệ 2026, kèm giá trị cũ đã bị thay thế |
| "Ngày 10/6/2015 công ty đổi tên thành gì?" | R7 → R8 → R2 | Qdrant không có đoạn qua cổng; truy xuất lai tìm trang web của KB2 qua thực thể ngày (mục 4.8) |
| "Giá vàng hôm nay là bao nhiêu?" | R7 → R8 → R9 | Cả hai lần đều bị cổng từ chối; tác tử từ chối thay vì đoán |

*Bảng 5.9. Vết xử lý của ba câu hỏi.*

Trên bộ 100 câu ở mục 5.8 (chạy không LLM), tác tử đi theo các chuỗi luật ở Bảng 5.10, trung bình 0,78 giây mỗi câu (Bảng 5.15).

| Chuỗi luật | Số câu | Nhóm câu hỏi chủ yếu |
| :--- | ---: | :--- |
| R5 → R2 | 51 | 50 câu điều khoản (tài liệu tải lên, KB1) và 1 câu gốc |
| R7 → R2 | 17 | 15 câu gốc; 2 câu ngoài phạm vi bị trả lời nhầm |
| R7 → R8 → R2 | 17 | 15 câu web KB2; 1 câu gốc; 1 câu ngoài phạm vi |
| R7 → R8 → R9 | 13 | 12 câu ngoài phạm vi; 1 câu gốc |
| R3 → R4 | 2 | 2 câu thuộc tính một giá trị |

*Bảng 5.10. Chuỗi luật của tác tử trên 100 câu.*

Cả 15 câu có đáp án chỉ nằm trên web KB2 được trả lời nhờ lần thử lại theo luật R8; đồng thời luật này cũng làm 1 câu ngoài phạm vi tìm được đoạn vượt cổng.

## 5.6. Học chính sách bằng học tăng cường

Việc chọn chiến lược truy xuất được mô hình hóa thành bài toán máy đánh bạc nhiều tay có ngữ cảnh (contextual multi-armed bandit):

- Ngữ cảnh $x$: dạng câu hỏi, có thực thể KB hay không, có số Điều hay không.
- Hành động $a$: một trong ba chiến lược truy xuất `flat_rag`, `graph_rag`, `hybrid_rag`.
- Phần thưởng $r = \mathbb{1}[\text{đạt}] - \lambda t$, với $t$ là độ trễ tính bằng giây và $\lambda = 0{,}02$.

> **Công thức 5.1.** $a_t = \arg\max_{a} \left[\, \bar{r}_{x,a} + \sqrt{\dfrac{2 \ln(n_x)}{n_{x,a}}} \,\right]$

Công thức 5.1 là quy tắc UCB1 [@ucb], trong đó $\bar{r}_{x,a}$ là phần thưởng trung bình của hành động $a$ trong ngữ cảnh $x$, $n_x$ là số lần gặp ngữ cảnh $x$ và $n_{x,a}$ là số lần đã chọn $a$ trong ngữ cảnh đó. Phần thưởng lấy từ lần chạy thật trên bộ 26 câu gốc, mỗi câu đã được trả lời bằng cả ba chiến lược; UCB1 học qua 200 lượt và được đánh giá theo cách bỏ-một (leave-one-out).

| Chính sách | Phần thưởng trung bình |
| :--- | ---: |
| Luôn dùng vector | 0,595 |
| Luôn dùng đồ thị | 0,458 |
| Luôn dùng truy xuất lai | 0,599 |
| Tác tử luật | 0,618 |
| Bandit UCB1, leave-one-out | 0,432 |
| Cận trên: biết trước nhánh tốt nhất | 0,749 |

*Bảng 5.11. Phần thưởng của các chính sách (26 câu, 200 lượt học).*

Tác tử luật đạt phần thưởng cao nhất trong các chính sách áp dụng được thực tế. Bandit đạt 0,432 do 26 câu chia vào 11 ngữ cảnh, nhiều ngữ cảnh chỉ có 1–2 câu. Câu có thực thể không được lợi rõ từ truy xuất lai (bật R6 cho tỷ lệ đạt 69,2%, tắt R6 cho 73,1%); R6 được giữ trong bảng nhưng tắt mặc định.

## 5.7. Triển khai nhiều mô hình

| Tầng | Đang dùng | Đã đo hoặc dự phòng |
| :--- | :--- | :--- |
| Nhúng | `intfloat/multilingual-e5-small` | E5-Base, BKAI bi-encoder, MiniLM-L12 (Chương 3) |
| Chấm lại | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | Tắt chấm lại (Chương 3) |
| Sinh | Chuỗi dự phòng Groq → Gemini → OpenRouter → DeepSeek → Claude | Ollama cục bộ cho tài liệu mật; trích đoạn không LLM |

*Bảng 5.12. Các mô hình được triển khai.*

Mô hình ở cả ba tầng được chọn bằng cấu hình. Tầng sinh dùng một chuỗi mô hình: mô hình đang lỗi hoặc hết hạn mức bị tạm bỏ qua và yêu cầu chuyển sang mô hình kế tiếp trong chuỗi. Khi không còn mô hình nào dùng được, hoặc bộ kiểm định không xác nhận câu trả lời, hệ thống trả trích đoạn nguyên văn có trích dẫn. Đo trên hệ thống thật, mỗi câu hỏi trung bình dùng 2 lần gọi, khoảng 790 token vào và 70 token ra; việc nạp tài liệu không gọi LLM.

## 5.8. Đánh giá đầu–cuối

### 5.8.1. Bộ câu hỏi và cách chấm

| Bộ | Số câu | Nội dung |
| :--- | ---: | :--- |
| Bộ toàn hệ thống | 100 | 26 câu gốc gán nhãn thủ công (18 có đáp án, 8 ngoài phạm vi) và 74 câu sinh từ cấu trúc KB: 30 điều khoản tài liệu tải lên, 20 điều khoản PDF của KB1, 15 mốc thời gian trên web KB2, 2 thuộc tính, 7 ngoài phạm vi |

*Bảng 5.13. Bộ đánh giá.*

Một câu được tính là đạt khi câu trả lời trích đúng đoạn chuẩn (đoạn vàng) và chứa đủ dữ kiện bắt buộc; với câu ngoài phạm vi, câu đạt khi hệ thống từ chối. Mọi lần đo chạy không có LLM, hệ thống trả trích đoạn nguyên văn; các con số phản ánh chất lượng truy xuất, tác tử và chính sách bằng chứng. Các chỉ số xếp hạng MRR và Recall@k được tính theo Công thức 3.6 và 3.7. Tỷ lệ đạt của từng nhóm được so với một ngưỡng sàn; có nhóm dưới sàn thì bản phát hành bị chặn. Ngưỡng sàn là chốt chống thụt lùi chứ không phải chỉ tiêu: các ngưỡng được đặt từ lần chạy ngày 27/11 (92/100) trừ đi một khoảng nhỏ, chỉ được nâng lên khi kết quả tốt hơn và không bao giờ hạ xuống để một thay đổi được đi qua.

Bộ câu này không hoàn toàn độc lập với quá trình xây dựng. Cổng điểm mặc định −1,5 được đặt từ một bộ câu hỏi thử ban đầu và không dò lại trên bộ đánh giá. Ngược lại, cổng −1,0 cho tài liệu tham khảo bên ngoài và một số quyết định khác (giữ dấu, tắt luật chủ đề, áp ngưỡng từ chối) được đưa ra sau khi xem kết quả trên chính bộ này. Vì vậy, kết quả dưới đây là ước lượng lạc quan; muốn có số liệu tổng quát hóa cần một bộ câu hỏi độc lập (phần Kết luận).

### 5.8.2. Kết quả trên bộ 100 câu

Bảng 5.14 nêu chỉ số của cấu hình đang triển khai là tác tử; so sánh bốn cấu hình theo nhóm câu hỏi ở Bảng 4.15.

| Chỉ số | Giá trị |
| :--- | ---: |
| Tỷ lệ đạt | 93/100 |
| MRR (85 câu có nhãn) | 0,885 |
| Recall@1 / @3 / @5 / @10 | 0,859 / 0,906 / 0,929 / 0,941 |
| Trích dẫn trúng đoạn vàng | 95,2% |
| Độ phủ dữ kiện của câu trả lời | 91,4% |
| Từ chối đúng câu ngoài phạm vi | 80,0% (12/15) |
| Từ chối nhầm câu có đáp án | 1,2% (1/85) |
| Thời gian trung bình mỗi câu (không LLM) | 0,78 s |

*Bảng 5.14. Tác tử trên bộ 100 câu (28/11/2026).*

Hình 5.7 so tỷ lệ đạt của từng nhóm với ngưỡng sàn (vạch đen). Ba nhóm sinh từ cấu trúc KB và nhóm thuộc tính đạt tuyệt đối; câu gốc đạt 14/18 (0,78, sàn 0,70), câu ngoài phạm vi đạt 12/15 (0,80), đúng bằng sàn; toàn bộ đạt 93/100, trên sàn 0,90. Con số 93/100 cần được đọc cùng thành phần của bộ câu: 67 câu có đáp án sinh theo mẫu đều đạt, còn trên 18 câu tự nhiên có đáp án, hệ thống đạt 14 câu.

Hai chỉ số từ chối cho thấy các cổng bằng chứng đang nghiêng về phía trả lời: chỉ 1/85 câu có đáp án bị từ chối nhầm, nhưng 3/15 câu ngoài phạm vi vẫn được trả lời từ đoạn gần chủ đề (mục 5.8.4). Với trợ lý nội bộ, đánh đổi này chấp nhận được vì mỗi câu trả lời kèm trích dẫn để người dùng tự kiểm tra; nâng ngưỡng sẽ giảm trả lời sai nhưng làm tăng từ chối nhầm. Bảng 5.14 cũng chỉ đo truy xuất và trích dẫn: các lần chạy tắt LLM để kết quả lặp lại được, nên chất lượng câu văn do LLM viết chưa được chấm, mà chỉ được bước kiểm định (mục 4.4) giữ lại.

![Tỷ lệ đạt theo nhóm](assets/charts/H6_ty_le_dat_nhom.png)

*Hình 5.7. Tỷ lệ đạt theo nhóm so với ngưỡng sàn.*

### 5.8.3. Độ trễ

Yêu cầu phi chức năng của dự án là thời gian trả lời có trung vị không quá 5 s và p95 không quá 10 s; Bảng 5.15 là số đo thực tế.

| Phép đo | Thời gian | p95 |
| :--- | ---: | ---: |
| Không LLM, bộ 100 câu | 0,78 s (trung bình) | — |
| Có LLM, người dùng thật, ngày 28/11 (21 câu) | 3,6 s (trung vị) | 5,8 s |

*Bảng 5.15. Độ trễ đo được.*

Phần lớn thời gian là chờ LLM; truy xuất, chấm lại và tác tử tốn dưới 1 giây. Các số đo lấy trên CPU của máy cá nhân.

### 5.8.4. Phân tích bảy câu chưa đạt

| Câu | Nhóm | Lỗi | Nguyên nhân |
| :--- | :--- | :--- | :--- |
| q003 "Số lượng thành viên Ban Kiểm soát …" | Ngoài phạm vi | Trả lời nhầm | Công ty không có Ban Kiểm soát; đoạn Điều 32 "Ủy ban Kiểm toán có từ 02 thành viên trở lên" đúng dạng `count` và vượt cổng |
| q004 "Nghị quyết ĐHĐCĐ thông qua khi đạt tỷ lệ …" | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 36 (Tổng Giám đốc) có "nghị quyết … thông qua" và "1% tổng giá trị tài sản" nên khớp dạng `ratio` |
| q009 "Cổ tức phải thanh toán trong thời hạn …" | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 23 "trong thời hạn hai mươi bốn giờ kể từ ngày cuộc họp ĐHĐCĐ kết thúc" (công bố biên bản) khớp dạng `time` |
| q013 "Công ty có thể mua lại cổ phần …" | Câu gốc | Trích sai đoạn | Đoạn vàng đứng hạng 1 nhưng cửa sổ được chọn là khoản 8 Điều 5 ("Công ty có thể mua cổ phần do chính Công ty đã phát hành…"): đúng chủ đề, thiếu dữ kiện "không quá 10%" |
| q014 "Nhân viên có được chia sẻ mật khẩu …" | Câu gốc | Trích sai đoạn | Khoảng cách từ vựng: tài liệu viết "bí mật chứng thực", E5-Small không nối được hai cách nói |
| q017 "Quy trình xử lý vụ việc gây rối …" | Câu gốc | Từ chối nhầm | Đoạn đúng ở hạng ≤ 10 nhưng điểm cross-encoder dưới cổng |
| q020 "Quy định về bảo mật và quản lý mật khẩu …" | Câu gốc | Trích sai đoạn | Cùng nguyên nhân với q014 |

*Bảng 5.16. Các câu chưa đạt và nguyên nhân.*

Ba câu ngoài phạm vi đều là câu gần chủ đề: đoạn được chọn đúng dạng thông tin (số lượng, tỷ lệ, thời hạn) và cùng từ vựng quản trị công ty, nhưng nói về một đối tượng khác với câu hỏi. Hướng khắc phục là cho bộ kiểm định LLM xét "tài liệu có trả lời đúng câu này không". Hai câu q014, q020 cần mở rộng truy vấn bằng tên gọi khác trong bản thể ("mật khẩu" ↔ "bí mật chứng thực") hoặc mô hình nhúng lớn hơn.

### 5.8.5. Kiểm thử phần mềm

| Thành phần | Công cụ | Số ca | Kết quả |
| :--- | :--- | ---: | :--- |
| api-gateway, platform-common | JUnit 5, Spring Boot Test | 12 | Đạt |
| identity-service | JUnit 5, Spring Boot Test, MockMvc | 36 | Đạt |
| document-service | JUnit 5, Spring Boot Test, MockMvc | 71 | Đạt |
| assistant-service | JUnit 5, Spring Boot Test, MockMvc | 40 | Đạt |
| workplace-service | JUnit 5, Spring Boot Test, MockMvc | 54 | Đạt |
| ai-service | pytest | 357 | Đạt |
| frontend | Vitest, Testing Library | 70 | Đạt |
| Toàn hệ thống | Bộ 100 câu | 100 lượt | Đạt ngưỡng sàn mọi nhóm |

*Bảng 5.17. Kiểm thử tự động trên bản microservice (04/12/2026).*

Kiểm thử của các dịch vụ Java, ai-service và frontend chạy tự động ở mỗi lần đẩy mã; đánh giá toàn hệ thống chạy trước mỗi lần phát hành.

## 5.9. Hạn chế và hướng phát triển

- Tác tử đơn với luật viết tay. Hướng phát triển là hệ đa tác tử (truy xuất, kiểm định, cập nhật KB) giao tiếp qua RabbitMQ, và để chính sách học điều chỉnh độ ưu tiên của R5–R8 khi có đủ phản hồi thật.
- Chưa chạy nhiều bản sao: document-service cần khóa nhiệm vụ nạp theo từng dòng và kho tệp dùng chung; workplace-service cần phát thông báo tới mọi bản sao.
- Bộ đệm chỉ khớp nguyên văn; bộ đệm theo nghĩa cần một ngưỡng tương đồng đủ chặt mà hiện chưa có dữ liệu để đặt.
- Bộ sửa dấu theo danh sách cụm chỉ sửa được lỗi đã gặp.

## 5.10. KẾT LUẬN

Chương đã trình bày luồng hỏi đáp qua các thành phần của hệ thống, trong đó một mã đoạn dùng chung xuyên qua PostgreSQL, Qdrant và Neo4j (K1). Quyền được kiểm tra ở cửa vào, tài liệu được lọc ngay trong truy vấn, và phần lớn dịch vụ chạy được nhiều bản sao (K2). Chỉ tài liệu đã được duyệt mới làm căn cứ trả lời; nhãn quản trị quyết định thứ tự ưu tiên, cảnh báo nguồn bên ngoài và nhà cung cấp LLM; hệ thống nhận sáu định dạng tệp và sửa 3.284 lỗi dấu OCR (K3). Tác tử dùng 9 luật lưu trong KB và ghi vết từng quyết định (K4). Bandit UCB1 đạt 0,432 so với 0,618 của tác tử luật trên 26 câu (K5). Tầng sinh dùng chuỗi mô hình lọc theo độ mật và luôn có đường trả trích đoạn (K6). Trên bộ 100 câu, tác tử đạt 93/100, mọi nhóm qua ngưỡng sàn, trên 18 câu tự nhiên đạt 14 câu; 640 ca kiểm thử tự động chạy ở mỗi lần đẩy mã (K7).

<!-- PAGEBREAK -->
