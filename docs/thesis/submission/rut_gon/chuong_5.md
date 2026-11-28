# CHƯƠNG 5. TÍCH HỢP HỆ THỐNG VÀ TÁC TỬ HỎI ĐÁP CỦA EAKWP

## 5.1. Vấn đề đặt ra và phạm vi giải quyết

Chương 3 chọn mô hình, Chương 4 xây dựng cơ sở tri thức. Chương này ghép chúng thành hệ thống người dùng thật sử dụng được, và trả lời bảy câu hỏi:

| Mã | Vấn đề | Mục |
| :--- | :--- | :--- |
| K1 | React, Java, Python và bốn kho dữ liệu nối với nhau ở đâu, bằng đoạn mã nào? | 5.2 |
| K2 | Ai được hỏi, được xem tài liệu nào; dịch vụ AI không bị gọi trực tiếp từ ngoài thế nào; mở rộng ngang và cân bằng tải ra sao? | 5.3 |
| K3 | Tài liệu nào được phép làm căn cứ trả lời; tài liệu không phải PDF và PDF quét lỗi dấu xử lý thế nào; người dùng hỏi theo lĩnh vực ra sao; hệ thống học từ phản hồi thế nào? | 5.4 |
| K4 | Mỗi câu hỏi nên dùng vector, đồ thị, đọc thẳng dữ kiện trong KB hay từ chối? | 5.5 |
| K5 | Chính sách chọn chiến lược nên viết bằng luật hay học từ dữ liệu? | 5.6 |
| K6 | Chạy nhiều mô hình cùng lúc và thay mô hình không sửa mã | 5.7 |

*Bảng 5.1. Các vấn đề của chương.*

Đánh giá đầu–cuối trên bộ 100 câu và theo từng tab được trình bày ở Chương 6.

## 5.2. Kết nối các module qua mã nguồn

Tám dịch vụ, dữ liệu mỗi dịch vụ sở hữu và giao thức đã trình bày ở Bảng 2.4 và Hình 2.1; tầng, lớp và phương thức ở Bảng 2.21. Mục này chỉ ra **đoạn mã thật** ở từng mối nối.

### 5.2.1. Giao diện → cổng nghiệp vụ

```typescript
// frontend/src/api/chat.ts (chatApi.ask)
const { data } = await api.post<AskResponse>('/api/ai/chat', {
  query: input.question,
  top_k: 3,
  min_score: 0.25,
  history: input.history?.slice(-4) ?? [],
  ...(input.sessionId ? { session_id: input.sessionId } : {}),   // hội thoại lưu ở máy chủ
  ...(input.scope ? { scope: input.scope } : {}),                // tab hỏi đáp
}, { timeout: AI_TIMEOUT_MS })
```

`api` là thể hiện axios đã gắn JWT vào header `Authorization`. Giao diện không biết ai-service ở đâu và không gửi quyền; tab chỉ là một khóa (`it`, `quy_che`, …).

### 5.2.2. Cổng nghiệp vụ → dịch vụ AI

`AiGatewayController` (`POST /api/ai/chat`) gọi `AiGatewayService.chat`. Trước khi chuyển tiếp, `sanitize` chỉ giữ các trường cho phép và đổi khóa tab thành bộ lọc tài liệu (mục 5.4.3); `forward` áp dụng lần lượt giới hạn tần suất, bộ đệm, gắn quyền, kiểm toán:

```java
// backend/.../ai/AiGatewayService.java (forward, rút gọn)
if (!rateLimiter.allow(email)) {                                   // Redis INCR, cửa sổ 1 phút
    audit(email, role, action, query, documentId, "RATE_LIMITED", null, 0, started);
    throw new ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS, "...");
}
if (cached) {
    var hit = answerCache.get(role, request);                      // câu lặp lại (mục 5.4.4)
    if (hit.isPresent()) { ...; return response; }
}
Map<String, Object> body = new HashMap<>(request);
body.remove("user_roles");                                         // trình duyệt không tự khai quyền
if (!"ADMIN".equals(role)) {
    body.put("user_roles", List.of(role));                         // quyền lấy từ JWT
}
Map<String, Object> response = client.post(path, body);            // -> /api/v1/chat/ask
audit(email, role, action, query, documentId, "OK", model, citations, started, flags(response));
answerCache.put(role, request, response);
```

`client` là `AiGatewayClient`, một `RestClient` trỏ tới `app.ai-service-url` và gửi header `X-Internal-Token`. Mọi lời gọi, kể cả bị chặn hoặc lỗi, được ghi vào `ai_audit_logs` (email, số điện thoại, số CCCD trong câu hỏi bị che bởi `PiiMasker`).

### 5.2.3. Luồng nạp: từ tải lên đến hai chỉ mục

`IngestionService.process` (backend, `@Async`) gọi `AiParseClient` → `POST /api/v1/extract` để lấy văn bản, tọa độ và cấu trúc mục, lưu đoạn vào `document_chunks`, rồi gửi theo lô kèm metadata:

```java
// backend/.../document/AiIngestClient.java (rút gọn)
metadata.put("document_id", document.getId().toString());
metadata.put("version_id", version.getId().toString());
metadata.put("allowed_roles", document.allowedRoleList());
metadata.put("authority", document.getAuthority());       // nhãn quản trị (mục 5.4.1)
metadata.put("domain", document.getDomain());
metadata.put("sensitivity", document.getSensitivity());
metadata.put("file_format", fileFormat(version));         // pdf, docx, xlsx, md, html, txt
item.put("chunk_id", chunk.getChunkId());
client.post().uri("/api/v1/ingest").body(Map.of("chunks", payload)).retrieve().toBodilessEntity();
answerCache.invalidateAll();                              // câu trả lời cũ hết hiệu lực
```

```python
# ai-service/app/api/v1/ingest.py
embedded_chunks = embedder.embed_chunks(raw_chunks)        # E5-Small, 384 chiều (Chương 3)
upserted_count = qdrant.upsert_chunks(embedded_chunks)     # -> Qdrant
graph_synced_count = sync_ingest_chunks(raw_chunks)        # -> Neo4j, cùng chunk_id (Chương 4)
if graph_synced_count:
    enrich_new_entities(embedder)                          # vector cho thực thể mới
```

Đây là điểm nối Chương 3 và Chương 4: cùng một lô đoạn đi vào hai chỉ mục với cùng `chunk_id`, nên trích dẫn từ đồ thị vẫn mở đúng trang tệp gốc.

### 5.2.4. Dịch vụ AI → tác tử → kho dữ liệu

```python
# ai-service/app/api/v1/chat.py (ask_document_question)
answerer = get_agent() if settings.AGENT_ENABLED else rag_service
response = answerer.ask(query=cleaned_query, top_k=payload.top_k, document_id=payload.document_id,
                        min_score=payload.min_score, history=payload.history,
                        allowed_roles=payload.user_roles, domains=payload.domains,
                        authorities=payload.authorities, scope=payload.scope)
```

Tác tử có ba công cụ: `RetrieveTool` gọi `RAGService` (Qdrant + Neo4j + cross-encoder + LLM, mục 4.4 và 4.8), `KBAttributeTool` đọc nút `Claim` đã phân định, và từ chối. `AGENT_ENABLED=false` đưa hệ thống về đường RAG trực tiếp để so sánh.

### 5.2.5. Luồng hỏi đáp đầu–cuối

| Bước | Thành phần | Việc làm | Mã nguồn |
| ---: | :--- | :--- | :--- |
| 1 | Frontend | Gửi câu hỏi, phiên, tab | `api/chat.ts` |
| 2 | Backend | JWT; tab → bộ lọc; giới hạn tần suất; bộ đệm; gắn quyền; dựng ngữ cảnh hội thoại từ máy chủ | `AiGatewayService`, `ChatHistoryService` |
| 3 | AI – kiểm soát đầu vào | Độ dài, lời nhắc chèn lệnh | `guardrails.py` |
| 4 | AI – tác tử | Nhận thức câu hỏi; chọn luật bằng `SELECT_AGENT_RULE` | `agent/perception.py`, `agent/rules.py` |
| 5 | AI – công cụ KB | (hỏi thuộc tính) đọc `Claim` được chấp nhận | `agent/tools.py`, `ATTRIBUTE_VALUES` |
| 6 | AI – RAG | Nhúng câu hỏi; Qdrant và Neo4j có lọc quyền, nhãn; trộn RRF; cross-encoder | `RAGService.retrieve_hits` |
| 7 | AI – RAG | Cổng bằng chứng; chọn nhà cung cấp LLM theo độ mật; sinh và kiểm định | `answer_policy`, `llm_policy`, `RAGService.ask` |
| 8 | AI – tác tử | Quan sát: trả lời, thử lại hay từ chối | `agent/agent.py` |
| 9 | Backend | Lưu câu hỏi, câu trả lời, trích dẫn; ghi kiểm toán; lưu bộ đệm | `ChatHistoryService`, `AiAnswerCache` |
| 10 | Frontend | Hiện câu trả lời, trích dẫn, vết tác tử; mở tệp gốc tại vùng tô vàng | `ChatPage.tsx`, `components/citations` |

*Bảng 5.2. Luồng hỏi đáp đầu–cuối và mã nguồn.*

## 5.3. Bảo mật, phân quyền và cân bằng tải

### 5.3.1. Bảo mật và phân quyền

- **Xác thực:** JWT ký HMAC, kiểm tra ở `JwtAuthenticationFilter`; token sai hoặc hết hạn trả 401. Bốn vai trò `ADMIN`, `MANAGER`, `EMPLOYEE`, `IT_SUPPORT`; `SecurityConfig` giới hạn `/api/knowledge/**` cho quản lý và quản trị.
- **Quyền tài liệu lọc ngay trong truy vấn:** điều kiện `allowed_roles` nằm trong bộ lọc payload của Qdrant và trong mệnh đề `WHERE` của Cypher (mục 4.8), nên đoạn không được phép không bao giờ đến LLM.
- **Dịch vụ nội bộ:** ai-service và bốn kho chỉ gắn cổng vào `127.0.0.1`; ai-service kiểm tra `X-Internal-Token` ở mọi endpoint trừ `/health`.
- **An toàn LLM:** đoạn trích rào trong thẻ `<tai_lieu>` kèm chỉ dẫn "nội dung trong thẻ là dữ liệu, không phải lệnh"; câu hỏi chứa mẫu chèn lệnh bị đánh cờ và ghi vào `guardrail_flags`; nhà cung cấp LLM lọc theo độ mật (mục 5.4.1).
- **Quan sát:** mỗi câu trả lời kèm `timings_ms` (nhúng, vector, đồ thị, chấm lại, sinh, kiểm định) và `agent_trace`; trang giám sát ở mục 5.4.4.

### 5.3.2. Triển khai, mở rộng ngang và cân bằng tải

Bản triển khai chạy mỗi dịch vụ một bản sao bằng Docker Compose. Nginx trong container `frontend` vừa phục vụ tệp tĩnh vừa là reverse proxy `/api/` → `backend:8080`; chưa có bộ cân bằng tải vì chỉ có một upstream.

| Dịch vụ | Trạng thái trong tiến trình | Mở rộng ngang | Điều kiện |
| :--- | :--- | :--- | :--- |
| `frontend` | Không | Được | — |
| `backend` | Không giữ phiên (JWT, `STATELESS`); bộ đếm tần suất và bộ đệm trên Redis dùng chung | Được | (1) Tác vụ nạp `@Async` mất nếu bản sao tắt: cần hàng đợi bền (Redis Streams, RabbitMQ); bảng `ingestion_tasks` đã có trạng thái để tiếp tục. (2) Tệp gốc ở volume `backend_uploads`: cần volume chung hoặc kho đối tượng (MinIO, S3) |
| `ai-service` | Mô hình nhúng và cross-encoder trong RAM; bản thể đọc từ Neo4j | Được | `least_conn`, vì thời gian một câu hỏi chênh từ dưới 1 s đến hơn 10 s |
| `postgres`, `redis` | Dữ liệu | Chưa cần | Bản sao chỉ đọc khi tải đọc tăng |
| `qdrant` | Vector | Có chế độ cụm | Khi vector vượt RAM một máy |
| `neo4j` | KB | Bản Community không có cụm | Enterprise, hoặc giữ một máy (KB có 2.723 nút) |

*Bảng 5.3. Khả năng mở rộng ngang của từng dịch vụ.*

Cấu hình cân bằng tải chỉ cần `deploy.replicas` trong Compose và một nhóm upstream trong Nginx; Docker DNS trả mọi bản sao của một tên dịch vụ:

```nginx
upstream backend_pool { server backend:8080; keepalive 32; }
upstream ai_pool      { least_conn; server ai-service:8001; }
location /api/ { proxy_pass http://backend_pool; }
```

Cấu hình này chưa chạy với nhiều bản sao; hai điều kiện của backend là việc phải làm trước (mục 5.8).

## 5.4. Quản trị tài liệu và vận hành AI

Chín chức năng bổ sung ở Bảng 2.6 dùng lại các tầng và kho đã thiết kế. Mỗi chức năng được ghi bằng một ADR trong `docs/engineering/adr/`.

| Mục | Gói (backend / ai-service / frontend) | Lớp, tệp chính | Bảng, khóa | ADR |
| :--- | :--- | :--- | :--- | :--- |
| 5.4.1 | `document` / `llm_policy` / `pages` | `DocumentLabels`, `DocumentReviewService`, `DocumentReviewController`; `llm_policy.py`; `ReviewQueuePage` | `documents` (V7), `document_versions.review_status` | 0003, 0004, 0010 |
| 5.4.2 | `document` / `office_parser`, `ocr_correction` / `lib` | `DocumentFormats`; `office_parser.py`, `ocr_correction.py`, `29_fix_ocr_text.py`; `documentFormats.ts` | `Chunk.text_raw` | 0006 |
| 5.4.3 | `ai` / `chat_scopes` / `pages` | `ChatScope`, `AiGatewayService.sanitize`, `scopes`; `chat_scopes.py`, `SCOPE_COUNTS`; `ChatPage` | `chat_sessions.scope` (V10) | 0009 |
| 5.4.4 | `chat`, `ai` / — / `pages` | `ChatHistoryService`, `AiAnswerCache`, `AiMonitoringService`, `QaSuggestionService`; `SuggestionQueuePage`, `AiMonitoringPage` | `chat_sessions`, `chat_messages`, `chat_citations` (V8), `qa_suggestions` (V9); Redis `ai:answers:*` | 0005, 0007, 0008 |

*Bảng 5.4. Gói, lớp, bảng dữ liệu của các chức năng bổ sung.*

### 5.4.1. Nhãn, duyệt trước khi nạp, vòng đời và chính sách LLM

**Nhãn.** Mỗi tài liệu mang ba nhãn (migration `V7__document_governance.sql`, ràng buộc `CHECK`), cùng đi theo đoạn sang Qdrant và Neo4j:

| Nhãn | Giá trị | Dùng để |
| :--- | :--- | :--- |
| `authority` (mức ràng buộc) | `noi_bo_bat_buoc` (quy chế, chính sách), `noi_bo_huong_dan` (hướng dẫn), `tham_khao_ngoai` (chuẩn, sổ tay, luật, trang công khai) | Luật nội bộ trước (mục 4.4); tab Quy chế, Tham khảo; cảnh báo "không phải quy định công ty" |
| `domain` (lĩnh vực) | `nhan_su`, `quan_tri`, `cong_nghe_thong_tin`, `kinh_doanh_marketing`, `tai_chinh_ke_toan`, `van_hanh`, `phap_che`, `chung` | Tab Nhân sự, IT, Marketing |
| `sensitivity` (độ mật) | `mat`, `noi_bo`, `cong_khai` | Nhà cung cấp LLM nào được đọc đoạn |

*Bảng 5.5. Ba nhãn quản trị tài liệu.*

**Duyệt trước khi nạp.** Phiên bản mới được trích xuất và phân đoạn nhưng ở trạng thái `PENDING_REVIEW` và **chưa** vào Qdrant, Neo4j; giao diện hiển thị "Chờ duyệt" (không phải "Đã nạp") và nhân viên chưa thấy tài liệu. Quản lý hoặc quản trị viên duyệt thì mới nạp; từ chối phải ghi lý do. Người tải lên được tự duyệt sau khi xác nhận, lịch sử phiên bản ghi "Tự duyệt"; đặt `app.documents.allow-self-review=false` để bắt buộc bốn mắt (ADR 0013):

```java
// backend/.../document/DocumentReviewService.java (approve, rút gọn)
requireReviewer();                                              // MANAGER hoặc ADMIN
DocumentVersionEntity version = pendingVersion(versionId);      // PENDING_REVIEW và đã xử lý xong
boolean selfReview = currentUser.fullName().equals(version.getCreatedBy());
if (!allowSelfReview && selfReview) {                           // mặc định cho phép (ADR 0013)
    throw new ResponseStatusException(HttpStatus.FORBIDDEN,
        "Người tải lên không tự duyệt được phiên bản của mình; cần một người duyệt khác.");
}
version.setReviewStatus(DocumentLabels.REVIEW_APPROVED);
version.setReviewedBy(currentUser.fullName());
version.setReviewNote(selfReview ? "Tự duyệt (người tải lên)." : comment);  // lịch sử ghi rõ
IngestionTaskEntity task = createTask(document.getId(), version.getId(), "Đã duyệt, chờ đưa vào trợ lý AI.");
ingestionService.publish(task.getId());                         // bước 4: nhúng và lập chỉ mục
```

Phía truy xuất có thêm một chốt (ADR 0010): điểm Qdrant không có `document_code`, tức không nạp qua backend nên không qua duyệt, bị loại bằng điều kiện `must_not IsEmptyCondition("document_code")`. Chốt này phát hiện được nhờ một lần đo: 152 điểm mồ côi của một lần nạp thử cũ chiếm chỗ đoạn của tài liệu đã duyệt.

**Vòng đời.** Mỗi tài liệu có người phụ trách (`owner_email`) và ngày rà soát (`next_review_date`, mặc định 12 tháng). "Cho hết hiệu lực" (`retire`) xóa đoạn khỏi hai chỉ mục nhưng giữ bản ghi, phiên bản và lịch sử; "Khôi phục" nạp lại phiên bản đã duyệt.

**Chính sách LLM theo độ mật** (ADR 0004). Trước khi gửi đoạn cho LLM, `llm_policy` lấy nhãn **nghiêm nhất** trong các đoạn (đoạn thiếu nhãn tính là `noi_bo`) và chỉ giữ các mục của chuỗi LLM mà nhãn đó cho phép:

```text
LLM_ALLOWED_PROVIDERS = mat=local;noi_bo=local,groq,gemini,anthropic,openai;cong_khai=*
```

Tài liệu mật chỉ được mô hình cục bộ (Ollama) đọc; không có mô hình cục bộ thì trả trích đoạn nguyên văn, văn bản không rời máy chủ. Gói miễn phí có thể giữ lời nhắc (OpenRouter) và nhà cung cấp chưa đánh giá chuyển dữ liệu ra nước ngoài (DeepSeek) chỉ đọc tài liệu công khai.

![Hàng đợi duyệt tài liệu](assets/ui/15_hang_doi_duyet.png)

*Hình 5.1. Màn hình duyệt tài liệu: phiên bản chờ duyệt, nhãn, nội dung đã trích, người tải lên (ảnh chụp lúc hàng đợi trống).*

![Chi tiết tài liệu với nhãn và vòng đời](assets/ui/18_chi_tiet_tai_lieu.png)

*Hình 5.2. Chi tiết tài liệu: ba nhãn, người phụ trách, hạn rà soát, nút sửa nhãn và cho hết hiệu lực; danh sách đoạn đã nạp.*

### 5.4.2. Nhiều định dạng tệp và sửa lỗi dấu sau OCR

**Định dạng.** Ngoài PDF, hệ thống nhận DOCX, XLSX, Markdown, HTML và TXT. Backend kiểm tra cả phần mở rộng lẫn chữ ký đầu tệp (`DocumentFormats`); ai-service đọc theo cấu trúc sẵn có thay vì OCR:

| Định dạng | Cách đọc (`office_parser.py`) | "Trang" của trích dẫn |
| :--- | :--- | :--- |
| DOCX | XML trong gói zip; cấp tiêu đề lấy từ style `Heading N` hoặc đoạn ngắn in đậm; bảng thành dòng "cột: giá trị" | "Tệp DOCX" |
| XLSX | Mỗi sheet một trang; dòng đầu là tên cột | "Sheet N" |
| Markdown, HTML | Tiêu đề `#`, `<h1>`–`<h6>` thành mục; bỏ script, style | "Tệp MD/HTML" |
| TXT | Nhận UTF-8 và cp1258, chuẩn hóa NFC; từ chối tệp chứa byte nhị phân | "Tệp TXT" |

*Bảng 5.6. Đọc tài liệu không phải PDF.*

Tệp không phải PDF không có trình xem tô vàng: trích dẫn hiện đoạn văn và nút tải tệp gốc; tệp tải về được gửi dạng `attachment` với `Content-Security-Policy: sandbox` và `X-Content-Type-Options: nosniff`, nên HTML độc hại không chạy trong trình duyệt.

**Sửa lỗi dấu sau OCR.** Tesseract `vie` hay mất hoặc đổi dấu chồng; đo trên KB, dạng sai "cô đông" xuất hiện **nhiều hơn** dạng đúng "cổ đông". Sửa từng từ không được vì "cô", "quyên" là từ thật; `ocr_correction.py` sửa theo **cụm** (33 luật) mà dạng sai không xuất hiện trong văn bản doanh nghiệp, và chỉ đổi dấu:

```python
# ai-service/app/ocr_correction.py
PHRASES = (
    ("cô đông", "cổ đông"), ("cô phần", "cổ phần"), ("cô tức", "cổ tức"),
    ("tông giám đốc", "tổng giám đốc"), ("quyên và nghĩa vụ", "quyền và nghĩa vụ"),
    ("thâm quyên", "thẩm quyền"), ("ủy quyên", "ủy quyền"), ("điêu lệ", "điều lệ"), ...
)
```

Mỗi phép thay giữ nguyên số âm tiết và độ dài từng âm tiết, nên áp được lên cả hộp tọa độ từ của OCR và vùng tô vàng vẫn khớp; chữ hoa được chép theo từng chữ ("Cô Đông" → "Cổ Đông"). Áp dụng khi nạp mới (`document_parser.py`) và cho dữ liệu đã có bằng `scripts/29_fix_ocr_text.py`: 3.284 từ được sửa trong 705 đoạn Neo4j, bản gốc giữ ở `Chunk.text_raw`, đoạn đổi được nhúng lại.

### 5.4.3. Sáu tab hỏi đáp

Người dùng hỏi theo lĩnh vực: **Chung, Quy chế – Quy định, Nhân sự, IT, Marketing – Kinh doanh, Tham khảo bên ngoài**. Hai loại nhãn gặp nhau ở đây: tab Quy chế và Tham khảo chọn theo **mức ràng buộc**, ba tab còn lại theo **lĩnh vực**, nên một chính sách an ninh thông tin bắt buộc thấy được ở cả tab Quy chế lẫn IT. Định nghĩa tab nằm ở một chỗ duy nhất, phía backend; trình duyệt chỉ gửi khóa:

```java
// backend/.../ai/ChatScope.java
CHUNG("chung", "Chung", List.of(), List.of()),
QUY_CHE("quy_che", "Quy chế – Quy định", List.of(), List.of("noi_bo_bat_buoc")),
NHAN_SU("nhan_su", "Nhân sự", List.of("nhan_su"), List.of()),
IT("it", "IT", List.of("cong_nghe_thong_tin"), List.of()),
MARKETING("marketing", "Marketing – Kinh doanh", List.of("kinh_doanh_marketing"), List.of()),
THAM_KHAO("tham_khao", "Tham khảo bên ngoài", List.of(), List.of("tham_khao_ngoai"));
```

`AiGatewayService.sanitize` đổi khóa thành `domains`/`authorities`, ai-service đưa chúng vào bộ lọc Qdrant và `GRAPH_CANDIDATES`, nên câu trả lời ở tab IT không thể trích một quy chế nhân sự. Khóa tab còn chọn **cách viết** câu trả lời (`chat_scopes.py`): tab IT trình bày các bước đánh số đúng thứ tự tài liệu; tab Tham khảo bắt buộc mở đầu "Theo tài liệu tham khảo bên ngoài (không phải quy định của công ty)". Tab không có tài liệu nào người dùng được đọc bị ẩn (`GET /api/ai/scopes`, đếm bằng `SCOPE_COUNTS` trong Neo4j). Một cuộc trò chuyện giữ tab của nó (`chat_sessions.scope`, V10); đổi tab mở cuộc trò chuyện mới, để ngữ cảnh hội thoại không trộn phạm vi.

![Tab IT](assets/ui/13_tab_it.png)

*Hình 5.3. Tab IT: câu trả lời dạng các bước đánh số, trích từ hướng dẫn plugin ký số; nguồn là tài liệu tham khảo nên có cảnh báo.*

![Tab Tham khảo bên ngoài](assets/ui/14_tab_tham_khao.png)

*Hình 5.4. Tab Tham khảo bên ngoài (tài khoản nhân viên): câu trả lời từ Luật Bảo vệ quyền lợi người tiêu dùng 2023, cảnh báo ở đầu câu trả lời và ở khung nguồn; lịch sử hội thoại gắn nhãn tab.*

### 5.4.4. Lịch sử hội thoại, bộ đệm, giám sát và vòng phản hồi

**Lịch sử phía máy chủ** (ADR 0005, V8). Mỗi câu hỏi, câu trả lời và **từng đoạn đã trích** (kèm phiên bản tài liệu tại thời điểm trả lời) được lưu trong `chat_sessions`, `chat_messages`, `chat_citations`. Khi người dùng hỏi tiếp, `ChatHistoryService` dựng lại ngữ cảnh từ cơ sở dữ liệu thay vì tin lịch sử do trình duyệt gửi. Người dùng chỉ đọc, đánh giá, xóa hội thoại của chính mình.

**Bộ đệm câu trả lời** (ADR 0007). Chỉ phục vụ câu hỏi **lặp lại đúng nguyên văn** sau khi chuẩn hóa (chữ thường, NFC, khoảng trắng, dấu câu cuối), vì hai câu khác một từ ("nghỉ phép" / "nghỉ ốm") cần hai câu trả lời khác nhau. Khóa chứa mọi thứ câu trả lời phụ thuộc:

```java
// backend/.../ai/AiAnswerCache.java (key)
String version = Optional.ofNullable(redis.opsForValue().get(VERSION_KEY)).orElse("0");
String material = version + "\n" + role + "\n" + normalize(String.valueOf(request.get("query")))
        + "\n" + scope;                           // top_k, document_id, domains, authorities, scope
return PREFIX + sha256(material);                 // ai:answers:<sha256>
```

Mỗi lần nạp, xóa, cho hết hiệu lực tài liệu, `AiIngestClient` tăng `ai:answers:version` (`INCR`), nên mọi khóa cũ tự mất hiệu lực mà không phải quét Redis. Chỉ lưu câu hỏi đứng một mình (không có lượt trước), có trích dẫn, không bị đánh cờ; Redis lỗi chỉ làm tắt bộ đệm.

**Giám sát** (`GET /api/ai/monitoring`, quản trị viên). Số câu hỏi, tỷ lệ từ chối, độ trễ trung bình và p95, lượt trả từ bộ đệm, lỗi dịch vụ, lượt bị đánh cờ, số 👍/👎; danh sách **câu chưa trả lời được** (gợi ý tài liệu cần bổ sung) và tài liệu được trích nhiều nhất.

**Vòng phản hồi có người duyệt** (ADR 0008, V9). Câu trả lời được 👍 thành một **đề xuất** (câu hỏi và câu trả lời đã che dữ liệu cá nhân, các đoạn đã trích). Người duyệt — quản lý hoặc quản trị, không phải người hỏi — nhận đề xuất thành câu hỏi kiểm thử với đáp án vàng là các đoạn đó, hoặc loại. Câu đã nhận được xuất theo đúng định dạng bộ đánh giá (`GET /api/knowledge/suggestions/export`). Đề xuất chỉ dùng để **kiểm thử** trợ lý, không bao giờ được trích dẫn như tri thức, nên phản hồi sai không thể đầu độc KB.

![Hàng đợi đề xuất từ người dùng](assets/ui/16_hang_doi_goi_y.png)

*Hình 5.5. Đề xuất từ người dùng: câu trả lời được nhân viên đánh giá 👍 (Hình 5.4) chờ quản trị viên nhận làm câu hỏi kiểm thử.*

![Giám sát AI](assets/ui/17_giam_sat_ai.png)

*Hình 5.6. Giám sát AI trong 7 ngày: tỷ lệ từ chối, độ trễ, bộ đệm, lỗi, cờ an toàn, đánh giá, câu chưa trả lời được và tài liệu được trích nhiều nhất. p95 74 s của cửa sổ 7 ngày phần lớn đến từ 23–26/11, trước khi đổi thứ tự chuỗi LLM (p95 khi đó khoảng 180 s); riêng ngày 28/11: trung vị 3,6 s, p95 5,8 s (mục 6.3.4).*

## 5.5. Tác tử hỏi đáp dựa trên luật

### 5.5.1. Vì sao cần tác tử

Đường RAG ở Chương 4 chạy cùng một chuỗi bước cho mọi câu hỏi, nhưng câu hỏi khác nhau cần cách khác nhau: "Vốn điều lệ hiện nay là bao nhiêu?" có 13 giá trị trong kho và KB đã biết giá trị hiện hành (mục 4.7.6), nên nên đọc thẳng `Claim`; câu nêu "Điều N" cần đồ thị dẫn chiếu; khi vector bị cổng bằng chứng từ chối, thử lại bằng truy xuất lai có thể tìm được đoạn qua quan hệ đồ thị. Tác tử là thành phần **nhận thức** môi trường, **chọn hành động** theo chính sách và **quan sát** kết quả để quyết định bước tiếp [Russell & Norvig]; ở đây môi trường là câu hỏi và KB, hành động là công cụ truy xuất, chính sách là bảng luật.

### 5.5.2. Kiến trúc tác tử

| Thành phần | Tệp | Vai trò |
| :--- | :--- | :--- |
| Nhận thức | `agent/perception.py` | Câu hỏi → quan sát: dạng câu (đếm, thời gian, có/không, liệt kê, điều khoản), số Điều, thuộc tính một giá trị, thực thể KB |
| Chính sách | `08_rules.cypher` (`AgentRule`), `09_inference.cypher` (`SELECT_AGENT_RULE`), `agent/rules.py` | 9 luật IF–THEN có ưu tiên, lưu trong KB; Python gửi quan sát và nhận luật |
| Công cụ | `agent/tools.py` | `kb_attribute`, `retrieve:flat_rag`, `retrieve:hybrid_rag`, `refuse` |
| Vòng lặp | `agent/agent.py` | Nhận thức → chọn luật → hành động → quan sát, tối đa 4 bước, ghi `agent_trace` |

*Bảng 5.7. Thành phần của tác tử.*

![Kiến trúc tác tử hỏi đáp](assets/vp/H5_1_kien_truc_tac_tu.png)

*Hình 5.7. Kiến trúc tác tử: nhận thức, chính sách, vòng lặp và bốn công cụ.*

Nhận thức không dùng mô hình học máy mà dùng lại bộ trích thực thể và bản thể của KB, nên tác tử "nhìn" câu hỏi bằng cùng từ vựng với đồ thị:

```python
# ai-service/app/agent/perception.py (perceive, rút gọn)
for shape, pattern in _SHAPES:                               # đếm / thời gian / có-không / liệt kê
    if re.search(pattern, folded):
        observation.shape = shape
        break
article = re.search(r"\bdieu\s+(\d{1,3})\b", folded)          # "Điều 15" -> "15"
for attribute in ontology.get().attributes:                  # nút Attribute của bản thể
    if fold_text(attribute["phrase"]) in folded and any(cue in folded for cue in _VALUE_CUES):
        observation.attribute = attribute["name"]            # "vốn điều lệ ... bao nhiêu"
observation.entities = [e["name"] for e in extract_entities(question)
                        if e["type"] not in local_entity_types()]
```

### 5.5.3. Bảng luật trong KB

Luật là nút `AgentRule` viết trong `08_rules.cypher`; mỗi điều kiện là một thuộc tính, thuộc tính vắng nghĩa là không xét. Mỗi bước, tác tử gửi quan sát và trạng thái làm tham số; truy vấn trả luật có `priority` nhỏ nhất mà mọi điều kiện đều đúng:

```cypher
// 09_inference.cypher (SELECT_AGENT_RULE, rút gọn)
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
| 3 | R3_thuoc_tinh_mot_gia_tri | Hỏi giá trị thuộc tính một giá trị, đồ thị khả dụng, chưa tra | `kb_attribute` |
| 4 | R4_thuoc_tinh_da_co | KB có giá trị được chấp nhận | trả lời |
| 5 | R5_dan_chieu_dieu_khoan | Câu nêu "Điều N", đồ thị khả dụng | `retrieve:hybrid_rag` |
| 6 | R6_co_thuc_the_trong_kb | Có thực thể KB, cờ `AGENT_ENTITY_HYBRID` bật (mặc định tắt, mục 5.6) | `retrieve:hybrid_rag` |
| 7 | R7_mac_dinh_vector | Chưa thử công cụ nào | `retrieve:flat_rag` |
| 8 | R8_thu_lai_mo_rong | Lần trước bị cổng từ chối, chưa thử truy xuất lai | `retrieve:hybrid_rag` |
| 9 | R9_tu_choi | Mọi trường hợp còn lại | từ chối |

*Bảng 5.8. Chính sách của tác tử (sinh từ KB qua `GET /api/v1/chat/agent/rules`).*

![Luật của tác tử trong Neo4j Browser](assets/neo4j/neo4j_luat_tac_tu.png)

*Hình 5.8. Chín nút `AgentRule` trong Neo4j Browser: ưu tiên, điều kiện IF và hành động THEN.*

Khi Neo4j không chạy, cùng bảng luật được đọc từ tệp `08_rules.cypher` và đánh giá bằng `holds()`, bản sao từng điều kiện của truy vấn; kiểm thử so hai đường trên 400 tổ hợp quan sát ngẫu nhiên và cả 400 cho cùng luật. Hai tính chất khác được kiểm thử tự động: bảng luật kết thúc bằng luật bắt-tất-cả nên tác tử luôn dừng; khi Neo4j không khả dụng, tác tử không chọn công cụ cần đồ thị.

### 5.5.4. Vòng lặp và ghi vết

![Vòng lặp của tác tử](assets/vp/H5_2_vong_lap_tac_tu.png)

*Hình 5.9. Vòng lặp nhận thức – chọn luật – hành động – quan sát.*

```python
# ai-service/app/agent/agent.py (vòng lặp chính, rút gọn)
while state.steps < MAX_STEPS:
    state.steps += 1
    rule = match(observation, state, store=rule_store)     # SELECT_AGENT_RULE trên KB
    if rule.action in ("respond", "refuse"):
        break
    if rule.action == "kb_attribute":
        response = self.kb_attribute(observation.attribute, query, kwargs.get("allowed_roles"))
        state.attribute_found = response is not None
    elif rule.action.startswith("retrieve:"):
        response = self.retrieve(query, rule.action.split(":", 1)[1], **kwargs)
        state.last_answered = bool(response.citations)       # quan sát kết quả
```

Mỗi bước được ghi vào `AskResponse.agent_trace` và hiện dưới câu trả lời ("Cách hệ thống xử lý"). Ba vết điển hình:

| Câu hỏi | Chuỗi luật | Diễn giải |
| :--- | :--- | :--- |
| "Vốn điều lệ hiện nay của công ty là bao nhiêu?" | `R3_thuoc_tinh_mot_gia_tri` → `R4_thuoc_tinh_da_co` | Không truy xuất văn bản; đọc `Claim` được chấp nhận: 13.074.049.490.000 đồng theo Điều lệ 2026, kèm giá trị cũ đã bị thay thế |
| "Ngày 10/6/2015 công ty đổi tên thành gì?" | `R7_mac_dinh_vector` → `R8_thu_lai_mo_rong` → `R2_tra_loi_xong` | Qdrant không có đoạn qua cổng; truy xuất lai tìm trang web KB2 qua thực thể ngày (mục 4.8) |
| "Giá vàng hôm nay là bao nhiêu?" | `R7_mac_dinh_vector` → `R8_thu_lai_mo_rong` → `R9_tu_choi` | Cả hai lần đều bị cổng từ chối; tác tử từ chối thay vì đoán |

*Bảng 5.9. Vết xử lý của ba câu hỏi.*

Trên bộ 100 câu của Chương 6 (chạy không LLM, 28/11/2026), tác tử đi theo các chuỗi luật:

| Chuỗi luật | Số câu | Nhóm câu hỏi chủ yếu |
| :--- | ---: | :--- |
| `R5_dan_chieu_dieu_khoan → R2_tra_loi_xong` | 51 | 50 câu điều khoản (upload, KB1) và 1 câu gốc |
| `R7_mac_dinh_vector → R2_tra_loi_xong` | 17 | 15 câu gốc; 2 câu ngoài phạm vi bị trả lời nhầm |
| `R7_mac_dinh_vector → R8_thu_lai_mo_rong → R2_tra_loi_xong` | 17 | 15 câu web KB2 (chỉ đồ thị tìm được); 1 câu gốc; 1 câu ngoài phạm vi |
| `R7_mac_dinh_vector → R8_thu_lai_mo_rong → R9_tu_choi` | 13 | 12 câu ngoài phạm vi; 1 câu gốc |
| `R3_thuoc_tinh_mot_gia_tri → R4_thuoc_tinh_da_co` | 2 | 2 câu thuộc tính một giá trị |

*Bảng 5.10. Chuỗi luật của tác tử trên 100 câu (trung vị 1,1 s mỗi câu khi không gọi LLM).*

Luật R8 là luật "đắt giá" nhất: 15/15 câu mà đáp án chỉ có trên web KB2 được trả lời nhờ lần thử lại bằng truy xuất lai, đổi lại 1 câu ngoài phạm vi cũng tìm được đoạn vượt cổng ở lần thử lại.

## 5.6. Học chính sách bằng học tăng cường

Luật R5–R8 do con người viết. Câu hỏi K5: nếu để hệ thống **tự học** nên dùng chiến lược nào cho loại câu hỏi nào, kết quả có tốt hơn? Bài toán được mô hình hóa thành **contextual multi-armed bandit**, dạng đơn giản nhất của học tăng cường (một quyết định mỗi câu hỏi):

- **Ngữ cảnh** $x$: dạng câu hỏi, có thực thể KB hay không, có số Điều hay không (do bước nhận thức sinh ra).
- **Hành động** $a \in \{\text{flat\_rag}, \text{graph\_rag}, \text{hybrid\_rag}\}$.
- **Phần thưởng** $r = \mathbb{1}[\text{đạt}] - \lambda t$, $t$ là độ trễ (giây), $\lambda = 0{,}02$, để không chọn chiến lược đắt khi chiến lược rẻ cho kết quả như nhau.

> **Công thức 5.1.** $a_t = \arg\max_a \left[\bar r_{x,a} + \sqrt{\dfrac{2\ln n_x}{n_{x,a}}}\right]$

Đây là quy tắc UCB1: số hạng đầu khai thác nhánh tốt đã biết, số hạng sau khám phá nhánh ít được chọn. Phần thưởng lấy từ lần chạy thật trên bộ 26 câu gốc (mỗi câu đã được trả lời bằng cả ba chiến lược, 15/11/2026); UCB1 học qua 200 lượt phát lại, đánh giá leave-one-out để không nhìn trộm đáp án (`scripts/20_bandit_policy.py`).

| Chính sách | Phần thưởng trung bình |
| :--- | ---: |
| Luôn dùng vector | 0,595 |
| Luôn dùng đồ thị | 0,458 |
| Luôn dùng truy xuất lai | 0,599 |
| **Tác tử luật** | **0,618** |
| Bandit UCB1, leave-one-out | 0,432 |
| Cận trên: biết trước nhánh tốt nhất | 0,749 |

*Bảng 5.11. Phần thưởng của các chính sách (26 câu, 200 lượt học).*

Tác tử luật cao nhất trong các chính sách thực tế. Bandit chỉ đạt 0,432 vì dữ liệu quá ít: 26 câu chia vào 11 ngữ cảnh, nhiều ngữ cảnh chỉ 1–2 câu, bỏ một câu ra để chấm thì ngữ cảnh gần như không còn dữ liệu học. Dù vậy bandit đã giúp sửa luật: nó cho thấy câu có thực thể không được lợi rõ từ truy xuất lai; bật R6 cho tỷ lệ đạt 69,2%, tắt cho 73,1%, nên R6 được giữ nhưng tắt mặc định. Khoảng cách tới cận trên (0,749) là dư địa khi có phản hồi thật: các câu hỏi được 👍 và người duyệt chấp nhận (mục 5.4.4) chính là dữ liệu có nhãn cho chính sách học.

## 5.7. Triển khai nhiều mô hình

Mô hình ở cả ba tầng chọn bằng biến môi trường, không sửa mã:

| Tầng | Đang dùng | Đã đo hoặc dự phòng | Biến cấu hình |
| :--- | :--- | :--- | :--- |
| Nhúng | `intfloat/multilingual-e5-small` | E5-Base, BKAI bi-encoder, MiniLM-L12 (Chương 3) | `EMBEDDING_MODEL`, `EMBEDDING_QUERY_PREFIX` |
| Chấm lại | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | Tắt chấm lại (Chương 3) | `RERANKER_MODEL`, `RERANK_GATE` |
| Sinh | Chuỗi dự phòng Groq → Gemini → OpenRouter → DeepSeek → Claude | Ollama cục bộ cho tài liệu mật; trích đoạn không LLM | `LLM_CHAIN`, `LLM_ALLOWED_PROVIDERS` |

*Bảng 5.12. Các mô hình được triển khai và cách thay thế.*

Gói miễn phí giới hạn số yêu cầu mỗi ngày cho từng model (Gemini: 20), mỗi câu hỏi dùng 2 yêu cầu (sinh, kiểm định), nên một model chỉ đủ khoảng 10 câu mỗi ngày. Chuỗi `LLM_CHAIN` cộng dồn hạn mức của nhiều model và nhà cung cấp:

```python
# ai-service/app/rag_service.py (ask): chỉ giữ nhà cung cấp mà độ mật cho phép (mục 5.4.1)
sensitivity = llm_policy.strictest(_label(hit, "sensitivity") for hit in selected_hits)
allowed_llm = llm_policy.restrict(llm, sensitivity)

# ai-service/app/llm_client.py (chat_completion, rút gọn)
for member in llm.members:
    if _is_resting(member):                        # vừa lỗi, đang nghỉ
        continue
    try:
        return _call_one(member, messages, temperature, limit)
    except Exception as exc:                       # 429, 5xx, hết giờ, rỗng, từ chối
        last_error = exc
        _rest(member, exc)                         # nghỉ LLM_COOLDOWN_S; hết hạn mức ngày: >= 1 giờ
raise last_error                                   # -> RAGService.ask trả trích đoạn có trích dẫn
```

Các nhà cung cấp dùng giao thức tương thích OpenAI; riêng Claude đi qua SDK `anthropic` (`llm_anthropic.py`) vì lời nhắc hệ thống ở trường riêng, model mới không nhận `temperature` và lời từ chối an toàn trả về `stop_reason = "refusal"` thay vì lỗi HTTP. Claude đứng cuối chuỗi vì tính tiền theo token. Mỗi câu trả lời ghi model đã thực sự trả lời (`model_used`) và token của mọi lần gọi (`llm_usage`). Đo trên hệ thống thật (23/11/2026, 4 câu): trung bình **2 lần gọi, khoảng 790 token vào, 70 token ra** mỗi câu hỏi; nạp tài liệu **không gọi LLM**. Khi không còn LLM nào dùng được, hoặc bộ kiểm định không xác nhận câu trả lời, hệ thống trả trích đoạn nguyên văn có trích dẫn.

## 5.8. Hạn chế và hướng phát triển

- **Tác tử đơn, luật viết tay:** hướng phát triển là hệ đa tác tử (truy xuất, kiểm định, cập nhật KB) giao tiếp qua hàng đợi; khi có đủ phản hồi thật, để chính sách học ghi đè `priority` của R5–R8 trong KB, giữ R1, R9 làm ràng buộc cứng.
- **Chưa mở rộng ngang:** cần hàng đợi bền cho tác vụ nạp và kho tệp dùng chung trước khi đặt backend, ai-service sau bộ cân bằng tải.
- **Bộ đệm chỉ khớp nguyên văn:** bộ đệm theo nghĩa cần một ngưỡng tương đồng đủ chặt để "nghỉ phép" không trả lời thay "nghỉ ốm"; chưa có dữ liệu để đặt ngưỡng đó.
- **Sửa dấu theo danh sách cụm:** chỉ sửa được lỗi đã thấy; hướng tiếp theo là mô hình sửa chính tả tiếng Việt kiểm chứng bằng hộp tọa độ.

## 5.9. KẾT LUẬN

- **K1:** mỗi mối nối giữa frontend, backend, ai-service và bốn kho được chỉ ra bằng mã thật; cùng một `chunk_id` xuyên PostgreSQL, Qdrant và Neo4j.
- **K2:** backend là cổng duy nhất, tự gắn quyền từ JWT; quyền lọc ngay trong truy vấn Qdrant và Cypher; ai-service chỉ nhận yêu cầu có `X-Internal-Token`; backend và ai-service không giữ phiên nên mở rộng ngang được sau Nginx với hai điều kiện đã nêu.
- **K3:** chỉ tài liệu đã được người khác duyệt mới làm căn cứ; nhãn quản trị quyết định tab, thứ tự ưu tiên nội bộ – tham khảo và nhà cung cấp LLM; sáu định dạng tệp; 3.284 lỗi dấu OCR được sửa; lịch sử, bộ đệm, giám sát và vòng phản hồi có người duyệt.
- **K4:** tác tử với 9 luật lưu thành nút `AgentRule`, chọn bằng Cypher, ghi vết từng quyết định.
- **K5:** bandit UCB1 đạt 0,432 so với 0,618 của tác tử luật trên 26 câu; học tăng cường chưa thắng vì thiếu dữ liệu nhưng đã giúp điều chỉnh R6.
- **K6:** ba tầng mô hình thay bằng biến môi trường; tầng sinh có chuỗi dự phòng lọc theo độ mật và luôn có đường trích đoạn.

Chương 6 trình bày kết quả triển khai và đánh giá đầu–cuối.

<!-- PAGEBREAK -->
