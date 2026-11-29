# Kiến trúc hệ thống — Enterprise AI Platform

Tài liệu kiến trúc theo mô hình C4 (ngữ cảnh → container → thành phần) và các
quyết định nền tảng. Quyết định chi tiết nằm trong `adr/` (ADR 0001–0014); yêu cầu
phi chức năng trong `nfr.md`; mô hình mối đe doạ trong `threat-model.md`; đối chiếu
pháp lý trong `compliance.md`; đánh giá tác động dữ liệu cá nhân trong `dpia.md`.

Cập nhật: 2026-11-28 (nhánh `feature/rag-governance`).

## 1. Ngữ cảnh (C4 mức 1)

```mermaid
flowchart LR
    NV["Nhân viên<br/>(EMPLOYEE)"] -->|hỏi đáp, tra cứu, nghỉ phép, yêu cầu IT| SYS
    QL["Quản lý<br/>(MANAGER)"] -->|duyệt tài liệu, duyệt đề xuất, phê duyệt| SYS
    IT["Hỗ trợ IT<br/>(IT_SUPPORT)"] -->|xử lý yêu cầu IT| SYS
    AD["Quản trị<br/>(ADMIN)"] -->|tải tài liệu, nhãn, người dùng, giám sát AI| SYS
    SYS["Enterprise AI Platform<br/>trợ lý tri thức nội bộ có trích dẫn"]
    SYS -->|câu hỏi + đoạn trích đã lọc theo chính sách| LLM["Nhà cung cấp LLM<br/>Groq, Gemini, OpenRouter,<br/>DeepSeek, Anthropic"]
    SYS -.->|tuỳ chọn, profile local-llm| OL["Ollama cục bộ"]
```

Ranh giới tin cậy quan trọng nhất: dữ liệu rời hệ thống **chỉ** qua lời gọi LLM, và
chỉ với tài liệu có độ mật cho phép nhà cung cấp đó (ADR 0004, `llm_policy.py`).

## 2. Container (C4 mức 2)

```mermaid
flowchart TB
    subgraph Client
        FE["frontend<br/>React + Vite + antd<br/>:3000 (nginx)"]
    end
    subgraph Ứng dụng
        BE["backend<br/>Spring Boot (Java 17)<br/>:8080<br/>JWT, phân quyền, quy trình duyệt,<br/>lịch sử chat, audit, bộ đệm câu trả lời"]
        AI["ai-service<br/>FastAPI (Python 3.11)<br/>127.0.0.1:8001, X-Internal-Token<br/>trích xuất, OCR, truy xuất, rerank,<br/>agent, LLM, guardrails"]
    end
    subgraph Dữ liệu
        PG[("PostgreSQL 15<br/>người dùng, tài liệu, phiên bản,<br/>đoạn trích, lịch sử, audit, đề xuất")]
        RD[("Redis 7<br/>giới hạn tần suất,<br/>bộ đệm câu trả lời")]
        QD[("Qdrant 1.19<br/>vector tài liệu tải lên")]
        NJ[("Neo4j 5.26<br/>đồ thị tri thức KB0/KB1/KB2,<br/>ontology, chỉ mục toàn văn + vector")]
        FS[["backend_uploads<br/>tệp gốc"]]
    end
    FE -->|HTTPS/JSON + JWT| BE
    BE -->|REST + token nội bộ| AI
    BE --> PG
    BE --> RD
    BE --> FS
    AI --> QD
    AI --> NJ
    AI -->|HTTPS| LLM["LLM bên ngoài"]
```

| Container | Trách nhiệm | Không làm |
|---|---|---|
| frontend | Giao diện, hiển thị trích dẫn, xem tệp gốc an toàn | Không giữ quyền; lịch sử trình duyệt chỉ là bản sao tiện dụng |
| backend | Danh tính, vai trò, quy trình duyệt 4 mắt, nhãn quản trị, lịch sử, audit, giới hạn tần suất, bộ đệm, lọc trường gửi sang AI | Không gọi LLM trực tiếp |
| ai-service | Đọc tài liệu (PDF/OCR, DOCX, XLSX, MD, HTML, TXT), chia đoạn, nhúng, truy xuất lai, rerank, chính sách bằng chứng, agent, LLM, kiểm chứng | Không xác thực người dùng (chỉ nhận lời gọi có token nội bộ) |
| PostgreSQL | Nguồn sự thật cho tài liệu, nhãn, trạng thái duyệt, lịch sử | — |
| Qdrant / Neo4j | Chỉ mục phục vụ truy xuất; dựng lại được từ PostgreSQL + tệp gốc | Không là nguồn sự thật |

Các cổng dữ liệu và ai-service chỉ mở trên `127.0.0.1`; chỉ backend và frontend
nhận kết nối từ mạng.

## 3. Thành phần chính (C4 mức 3)

### 3.1 Đường đi của một câu hỏi

```mermaid
sequenceDiagram
    participant U as Người dùng
    participant BE as backend
    participant C as Redis (bộ đệm)
    participant AI as ai-service
    participant S as Qdrant + Neo4j
    participant L as LLM
    U->>BE: POST /api/ai/chat (JWT)
    BE->>BE: lọc trường, giới hạn độ dài, rate limit, vai trò → user_roles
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
    [*] --> PROCESSING: ADMIN tải lên (kiểm tra đuôi + byte đầu)
    PROCESSING --> INGESTED: trích xuất, OCR + sửa dấu, chia đoạn
    PROCESSING --> FAILED
    INGESTED --> PENDING_REVIEW: chưa có trong trợ lý
    PENDING_REVIEW --> APPROVED: người khác người tải lên duyệt
    PENDING_REVIEW --> REJECTED: kèm lý do
    APPROVED --> Published: nạp vector + đồ thị, vô hiệu bộ đệm
    Published --> Retired: ADMIN ngừng hiệu lực (xoá vector)
    Retired --> Published: khôi phục
```

Mỗi bước xử lý là một dòng `ingestion_tasks` (`PROCESS`, `REINDEX`, `PUBLISH`),
ghi trước khi giao cho worker. `IngestionQueue` quét lại các dòng còn `PROCESSING`
khi khởi động và mỗi phút, nên khởi động lại hay worker bận đều không làm mất
tác vụ (ADR 0014).

### 3.3 Thành phần ai-service

| Mô-đun | Vai trò |
|---|---|
| `document_parser.py`, `ocr_correction.py` | PDF: lớp chữ hoặc Tesseract `vie`; sửa dấu theo cụm (ADR 0006 / 5a) |
| `office_parser.py` | DOCX/XLSX/MD/HTML/TXT theo cấu trúc sẵn có của tệp (ADR 0006) |
| `adaptive_chunker.py` | Chia đoạn theo mục → đoạn văn → câu |
| `knowledge_graph/` | Ontology, trích thực thể, Cypher (schema, nạp, truy xuất, luật, suy diễn) |
| `retriever.py`, `rag_service.py` | Truy xuất lai, RRF, rerank, ngữ cảnh có rào, trích dẫn |
| `answer_policy.py`, `answer_rules.py` | Chọn bằng chứng: cửa sổ trả lời, cổng điểm, dạng câu hỏi |
| `agent/` | Agent dựa luật: nhận thức → luật R1–R9 → hành động, có vết |
| `guardrails.py`, `llm_policy.py` | Chống chèn lệnh, giới hạn đầu vào; nhà cung cấp theo độ mật |
| `llm_client.py` | Chuỗi LLM dự phòng, kiểm chứng câu trả lời |

## 4. Quyết định kiến trúc

| ADR | Nội dung |
|---|---|
| [0001](adr/0001-hybrid-graphrag-architecture.md) | Tách backend / ai-service; GraphRAG lai + agent dựa luật; chỉ trả lời khi có bằng chứng |
| [0002](adr/0002-security-baseline.md) | Nền bảo mật: guardrails, token nội bộ, CI + cổng chất lượng, chuỗi cung ứng ghim phiên bản |
| [0003](adr/0003-document-governance.md) | Nhãn tài liệu, duyệt 4 mắt, vòng đời |
| [0004](adr/0004-llm-provider-policy.md) | Nhà cung cấp LLM theo độ mật |
| [0005](adr/0005-chat-history-and-monitoring.md) | Lịch sử phía máy chủ, đánh giá, giám sát AI |
| [0006](adr/0006-non-pdf-documents.md) | DOCX, XLSX, Markdown, HTML, TXT |
| [0007](adr/0007-answer-cache.md) | Bộ đệm câu trả lời lặp lại |
| [0008](adr/0008-feedback-loop.md) | 👍 → câu hỏi kiểm thử có người duyệt |
| [0014](adr/0014-durable-ingestion-queue.md) | Bảng `ingestion_tasks` làm hàng đợi bền; endpoint nghiên cứu sau cờ |

## 5. Triển khai

- Docker Compose một máy (`docker-compose.yml`); image ghim theo digest hoặc phiên
  bản dữ liệu; khoá bí mật qua `.env` hoặc Docker secrets (`docker-compose.secrets.yml`).
- Quy trình phát hành, cổng chất lượng và hoàn tác: `release-process.md`.
- Sao lưu: volume PostgreSQL, Qdrant, Neo4j và `backend_uploads`
  (`scripts/` có công cụ chuyển dữ liệu sang máy khác). Qdrant và Neo4j dựng lại
  được bằng "Lập chỉ mục lại" từ PostgreSQL + tệp gốc, trừ KB1/KB2 (nạp bằng script).

## 6. Giới hạn đã biết

- Một máy, không HA; Redis/Qdrant/Neo4j là điểm lỗi đơn (bộ đệm và rate limit tự tắt khi Redis lỗi).
- OCR tiếng Việt còn lỗi dấu ngoài các cụm đã sửa; PDF scan chất lượng thấp cần kiểm tra thủ công.
- Đánh giá tự động dựa trên bộ 100 câu và câu từ người dùng đã duyệt; chưa có đánh giá con người định kỳ.
