# Kiến trúc hệ thống — Enterprise AI Platform

Tài liệu kiến trúc theo mô hình C4 (ngữ cảnh → container → thành phần) và các
quyết định nền tảng. Quyết định chi tiết nằm trong `adr/` (ADR 0001–0022); yêu cầu
phi chức năng trong `nfr.md`; mô hình mối đe doạ trong `threat-model.md`; đối chiếu
pháp lý trong `compliance.md`; đánh giá tác động dữ liệu cá nhân trong `dpia.md`.

Cập nhật: 2026-12-20 (quyền duyệt tài liệu, luật của agent).

## 1. Ngữ cảnh (C4 mức 1)

```mermaid
flowchart LR
    NV["Nhân viên<br/>(EMPLOYEE)"] -->|hỏi đáp, nghỉ phép, yêu cầu IT, công việc, giờ làm| SYS
    QL["Quản lý<br/>(MANAGER)"] -->|duyệt đơn, giao việc, xác nhận giờ, đánh giá| SYS
    IT["Hỗ trợ IT<br/>(IT_SUPPORT)"] -->|xử lý yêu cầu IT| SYS
    AD["Quản trị<br/>(ADMIN)"] -->|duyệt tài liệu, người dùng, phòng ban, kỳ đánh giá, giám sát AI| SYS
    SYS["Enterprise AI Platform<br/>trợ lý tri thức và quản lý công việc nội bộ"]
    SYS -->|câu hỏi + đoạn trích đã lọc theo chính sách| LLM["Nhà cung cấp LLM<br/>Groq, Gemini, OpenRouter,<br/>DeepSeek, Anthropic"]
    SYS -.->|tuỳ chọn, profile local-llm| OL["Ollama cục bộ"]
```

Ranh giới tin cậy quan trọng nhất: dữ liệu rời hệ thống **chỉ** qua lời gọi LLM, và
chỉ với tài liệu có độ mật cho phép nhà cung cấp đó (ADR 0004, `llm_policy.py`).

## 2. Container (C4 mức 2)

Năm service Java, mỗi service một database, đứng sau một API gateway; giữa các
service là REST nội bộ và sự kiện qua RabbitMQ (ADR 0015, 0018).

```mermaid
flowchart TB
    subgraph Client
        FE["frontend<br/>React + Vite + antd<br/>:3000 (nginx)"]
    end
    GW["api-gateway<br/>Spring Cloud Gateway :8080<br/>định tuyến, ngắt mạch, X-Request-Id,<br/>kiểm tra tài khoản sau token"]
    subgraph Services["Service (chỉ trong mạng nội bộ)"]
        ID["identity-service :8081<br/>tài khoản, phòng ban, hồ sơ,<br/>ký token"]
        DOC["document-service :8082<br/>tài liệu, phiên bản, duyệt,<br/>pipeline nạp"]
        AS["assistant-service :8083<br/>hỏi đáp, lịch sử chat,<br/>bộ đệm, audit AI"]
        WP["workplace-service :8084<br/>nghỉ phép, phê duyệt, ticket,<br/>thông báo + WebSocket, báo cáo"]
        WK["work-service :8085<br/>công việc, giờ làm, số liệu,<br/>đánh giá định kỳ"]
        AI["ai-service :8001 (FastAPI)<br/>trích xuất, OCR, truy xuất,<br/>rerank, agent, LLM"]
    end
    subgraph Data["Dữ liệu"]
        IDB[("identity_db")]
        DDB[("document_db")]
        ADB[("assistant_db")]
        WDB[("workplace_db<br/>+ bản sao tài khoản")]
        KDB[("work_db<br/>+ bản sao tài khoản,<br/>ngày lễ, nghỉ phép, ticket")]
        RD[("Redis<br/>rate limit, bộ đệm")]
        MQ{{"RabbitMQ<br/>enterprise.events"}}
        QD[("Qdrant")]
        NJ[("Neo4j")]
    end
    FE -->|/api, /ws + JWT| GW
    GW -->|/internal/auth/check| ID
    GW --> ID & DOC & AS & WP & WK
    ID --> IDB
    DOC --> DDB
    AS --> ADB
    AS --> RD
    WP --> WDB
    WK --> KDB
    DOC -->|extract, ingest| AI
    AS -->|chat| AI
    WP -->|phân loại, gợi ý ticket| AI
    WP & WK -->|/internal/users| ID
    WK -->|/internal/work-feed<br/>khi khởi động| WP
    AI --> QD & NJ
    ID -. user.upserted .-> MQ
    DOC -. document.index-changed,<br/>notification.requested .-> MQ
    WP -. holiday.changed,<br/>leave.changed, ticket.changed .-> MQ
    WK -. notification.requested .-> MQ
    MQ -.-> AS & WP & WK
    AI -->|HTTPS| LLM["LLM bên ngoài"]
```

| Container | Trách nhiệm | Không làm |
|---|---|---|
| frontend | Giao diện, hiển thị trích dẫn, xem tệp gốc an toàn | Không giữ quyền |
| api-gateway | Cửa vào duy nhất: định tuyến, gắn `X-Request-Id`, hỏi identity về tài khoản sau mỗi token, chặn `/internal/**`, ngắt mạch khi một service không trả lời | Không chứa nghiệp vụ, không có database |
| identity-service | Tài khoản, mật khẩu, vai trò, phòng ban, quản lý trực tiếp; ký token; phát `user.upserted` | Không biết tài liệu, đơn từ |
| document-service | Tài liệu, nhãn, duyệt trước khi xuất bản, vòng đời, pipeline nạp sang ai-service | Không gửi thông báo trực tiếp (phát sự kiện) |
| assistant-service | Hỏi đáp qua ai-service, lịch sử, bộ đệm, giới hạn tần suất, audit (che PII) | Không đọc bảng tài liệu |
| workplace-service | Nghỉ phép, phê duyệt, ticket, thông báo + WebSocket, báo cáo, lịch nghỉ lễ; bản sao tài khoản | Không sửa tài khoản |
| work-service | Giao việc, giờ làm được xác nhận, số liệu, kỳ đánh giá; bản sao ngày lễ, nghỉ phép, ticket | Không chấm điểm tự động, không dùng lịch sử hỏi đáp |
| ai-service | Đọc tài liệu, chia đoạn, nhúng, truy xuất lai, rerank, agent, LLM | Không xác thực người dùng |
| PostgreSQL | Mỗi service một database và một login riêng | Login của service này không mở được database của service khác |
| RabbitMQ | Sự kiện giữa các service, hàng đợi lỗi `.dlq` | Không là nguồn sự thật (outbox giữ sự kiện chưa gửi) |
| Qdrant / Neo4j | Chỉ mục truy xuất; dựng lại được từ document_db + tệp gốc | Không là nguồn sự thật |

Chỉ gateway và frontend nhận kết nối từ mạng; các service, database, RabbitMQ
(trừ giao diện quản trị trên `127.0.0.1:15672`) và ai-service ở trong mạng
Docker hoặc trên `127.0.0.1`.

## 3. Thành phần chính (C4 mức 3)

### 3.1 Đường đi của một câu hỏi

```mermaid
sequenceDiagram
    participant U as Người dùng
    participant GW as api-gateway
    participant ID as identity-service
    participant BE as assistant-service
    participant C as Redis (bộ đệm)
    participant AI as ai-service
    participant S as Qdrant + Neo4j
    participant L as LLM
    U->>GW: POST /api/ai/chat (JWT)
    GW->>ID: /internal/auth/check (tài khoản còn khoá? đổi mật khẩu? đổi vai trò?)
    ID-->>GW: 204
    GW->>BE: chuyển tiếp + X-Request-Id
    BE->>BE: xác minh chữ ký token, lọc trường, giới hạn độ dài, rate limit, vai trò → user_roles
    BE->>BE: ngữ cảnh = 2 lượt gần nhất từ DB (bỏ lịch sử trình duyệt)
    BE->>C: câu độc lập? tra khoá (phiên bản KB, vai trò, câu hỏi, phạm vi)
    alt trúng bộ đệm
        C-->>BE: câu trả lời đã trích dẫn
    else
        BE->>AI: /api/v1/chat/ask (token nội bộ)
        AI->>AI: guardrails: cờ chèn lệnh, rào dữ liệu <tai_lieu>
        AI->>S: vector + toàn văn + thực thể + mở rộng đồ thị (lọc vai trò, lĩnh vực, hiệu lực)
        AI->>AI: RRF → cross-encoder → chính sách bằng chứng (cổng điểm, dạng câu hỏi)
        AI->>AI: chính sách nhà cung cấp theo độ mật
        AI->>L: câu hỏi + đoạn trích được phép
        L-->>AI: câu trả lời
        AI->>L: kiểm chứng câu trả lời với đoạn trích
        AI-->>BE: câu trả lời + trích dẫn + cờ
        BE->>C: lưu nếu có trích dẫn và không có cờ
    end
    BE->>BE: lưu lịch sử + trích dẫn; audit (che PII)
    BE-->>U: câu trả lời, trích dẫn tới đúng mục/trang
```

### 3.2 Vòng đời tài liệu

```mermaid
stateDiagram-v2
    [*] --> PROCESSING: MANAGER hoặc ADMIN tải lên (kiểm tra đuôi + byte đầu)
    PROCESSING --> INGESTED: trích xuất, OCR + sửa dấu, chia đoạn
    PROCESSING --> FAILED
    INGESTED --> PENDING_REVIEW: so sánh với kho (ADR 0021); chưa có trong trợ lý; phát notification.requested
    PENDING_REVIEW --> APPROVED: ADMIN duyệt (mặc định được tự duyệt)
    PENDING_REVIEW --> REJECTED: kèm lý do
    APPROVED --> Published: nạp vector + đồ thị, phát document.index-changed
    Published --> Retired: ADMIN ngừng hiệu lực (xoá vector)
    Retired --> Published: khôi phục
```

Chỉ ADMIN duyệt hoặc từ chối. Theo mặc định, ADMIN được duyệt phiên bản do chính
mình tải lên, và ghi chú duyệt bắt đầu bằng "Tự duyệt". Đặt
`DOCUMENT_ALLOW_SELF_REVIEW=false` để bắt buộc người duyệt khác người tải lên.

Mỗi bước xử lý là một dòng `ingestion_tasks` (`PROCESS`, `REINDEX`, `PUBLISH`),
ghi trước khi giao cho worker. `IngestionQueue` quét lại các dòng còn `PROCESSING`
khi khởi động và mỗi phút, nên khởi động lại hay worker bận đều không làm mất
tác vụ (ADR 0014).

### 3.3 Thành phần ai-service

| Mô-đun | Vai trò |
|---|---|
| `document_parser.py`, `ocr_correction.py` | PDF: lớp chữ hoặc Tesseract `vie`, kể cả trang scan chỉ có dòng chữ ký số; sửa dấu theo cụm (ADR 0006 / 5a); bỏ dấu mộc, chữ ký, dòng chấm mục lục (`ocr_cleanup.py`); bảng thành từng hàng; khôi phục dấu theo hai từ liền kề (`accent_restore.py`, mô hình dựng bằng `scripts/50_build_accent_model.py`) |
| `office_parser.py` | DOCX/XLSX/MD/HTML/TXT theo cấu trúc sẵn có của tệp (ADR 0006) |
| `adaptive_chunker.py` | Chia đoạn theo mục → đoạn văn → câu |
| `knowledge_graph/` | Ontology, trích thực thể, Cypher (schema, nạp, truy xuất, luật, suy diễn) |
| `retriever.py`, `rag_service.py` | Truy xuất lai, RRF, rerank, ngữ cảnh có rào, trích dẫn |
| `answer_policy.py`, `answer_rules.py` | Chọn bằng chứng: cửa sổ trả lời, cổng điểm, dạng câu hỏi |
| `agent/` | Agent dựa luật: nhận thức → luật R1–R8 → hành động, có vết |
| `guardrails.py`, `llm_policy.py` | Chống chèn lệnh, giới hạn đầu vào; nhà cung cấp theo độ mật |
| `llm_client.py` | Chuỗi LLM dự phòng, kiểm chứng câu trả lời |

## 4. Quyết định kiến trúc

| ADR | Nội dung |
|---|---|
| [0001](adr/0001-hybrid-graphrag-architecture.md) | Tách backend / ai-service; GraphRAG lai + agent dựa luật; chỉ trả lời khi có bằng chứng |
| [0002](adr/0002-security-baseline.md) | Nền bảo mật: guardrails, token nội bộ, CI + cổng chất lượng, chuỗi cung ứng ghim phiên bản |
| [0003](adr/0003-document-governance.md) | Nhãn tài liệu, duyệt trước khi xuất bản, vòng đời |
| [0004](adr/0004-llm-provider-policy.md) | Nhà cung cấp LLM theo độ mật |
| [0005](adr/0005-chat-history-and-monitoring.md) | Lịch sử phía máy chủ, đánh giá, giám sát AI |
| [0006](adr/0006-non-pdf-documents.md) | DOCX, XLSX, Markdown, HTML, TXT |
| [0007](adr/0007-answer-cache.md) | Bộ đệm câu trả lời lặp lại |
| [0008](adr/0008-feedback-loop.md) | 👍 → câu hỏi kiểm thử có người duyệt |
| [0014](adr/0014-durable-ingestion-queue.md) | Bảng `ingestion_tasks` làm hàng đợi bền; endpoint nghiên cứu sau cờ |
| [0015](adr/0015-microservices.md) | Bốn service, mỗi service một database; API gateway; sự kiện qua RabbitMQ (outbox, inbox, DLQ) |
| [0016](adr/0016-partial-amendments.md) | Văn bản sửa đổi một phần: nối từng Điều bị sửa, luật AM1/AM2 trong KB |
| [0017](adr/0017-external-ai-for-it-tickets.md) | IT hỏi AI bên ngoài khi kho tri thức chưa có, nội dung đã che |
| [0018](adr/0018-work-and-evaluation-service.md) | work-service: công việc, giờ làm, đánh giá định kỳ |
| [0019](adr/0019-circuit-breakers-and-tracing.md) | Ngắt mạch và theo vết yêu cầu qua HTTP và RabbitMQ |
| [0020](adr/0020-answers-from-documents-in-force.md) | Trả lời theo bản hiện hành, trích đủ các tài liệu nội bộ cùng quy định |
| [0021](adr/0021-upload-comparison.md) | So sánh mỗi bản tải lên với cả kho: trùng, bản mới, bản cũ, sửa một phần; người dùng xác nhận trước khi duyệt |
| [0022](adr/0022-upload-form-proposals.md) | Mô hình AI đọc phần đầu tệp, điền giúp mức ràng buộc, đề nghị tiêu đề và danh mục, đều kèm câu trích; mức nhạy cảm do người tải chọn trước |

## 5. Triển khai

- Docker Compose một máy (`docker-compose.yml`); image ghim theo digest hoặc phiên
  bản dữ liệu; khoá bí mật qua `.env` hoặc Docker secrets (`docker-compose.secrets.yml`).
- `backend/` là một dự án Maven nhiều module: hai thư viện
  (`platform-common`, `platform-directory`) và sáu ứng dụng (`identity-service`,
  `document-service`, `assistant-service`, `workplace-service`, `work-service`,
  `api-gateway`), build bằng một `backend/Dockerfile` với
  `--build-arg SERVICE=<module>`.
- Database: một máy chủ PostgreSQL, mỗi service một database và login, tạo bởi
  `deploy/postgres/init` khi volume trống. Dữ liệu từ monolith được chuyển bằng
  `scripts/split-database.ps1` (một lần, có sao lưu và đối chiếu số dòng); `work_db` trên
  bản cài đã có được thêm bằng `scripts/add-work-database.ps1`.
- Theo vết yêu cầu (tuỳ chọn): `TRACING_ENABLED=true` và profile `tracing` (Jaeger).
- Quy trình phát hành, cổng chất lượng và hoàn tác: `release-process.md`.
- Sao lưu: `scripts/data-volumes.ps1` (PostgreSQL, Qdrant, Neo4j, tệp tài liệu,
  tệp đính kèm ticket, RabbitMQ). Qdrant và Neo4j dựng lại được bằng "Lập chỉ mục
  lại" từ document_db + tệp gốc, trừ KB1/KB2 (nạp bằng script).

## 6. Giới hạn đã biết

- Một máy, mỗi service một bản, không HA; PostgreSQL, RabbitMQ, Redis, Qdrant, Neo4j là điểm lỗi đơn (bộ đệm và rate limit tự tắt khi Redis lỗi; sự kiện chờ trong outbox khi RabbitMQ dừng).
- Token ký HMAC bằng khoá mọi service cùng giữ; chuyển sang khoá riêng của identity-service (RS256) khi cần (ADR 0015).
- OCR tiếng Việt còn lỗi dấu ngoài các cụm đã sửa; PDF scan chất lượng thấp cần kiểm tra thủ công.
- Đánh giá tự động dựa trên bộ 100 câu và câu từ người dùng đã duyệt; chưa có đánh giá con người định kỳ.
