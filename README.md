# Enterprise AI Platform

Nền tảng tri thức và nghiệp vụ nội bộ cho doanh nghiệp: hỏi đáp trên tài liệu công ty có trích dẫn (OCR, GraphRAG, Agent dựa luật), nghỉ phép, yêu cầu IT có AI hỗ trợ, giao việc, giờ làm và đánh giá nhân viên định kỳ. Kiến trúc microservice: năm service Java, một API gateway và một service AI bằng Python.

Kiến trúc và các quyết định thiết kế: [docs/engineering/architecture.md](docs/engineering/architecture.md).

---

## 🚀 Khởi động nhanh (Quickstart với Docker - Zero Setup)

Toàn bộ hệ thống đã được đóng gói container hóa hoàn chỉnh. Bạn **không cần cài đặt Java, Python, Tesseract, Poppler hay Database** lên máy host.

### 1. Yêu cầu duy nhất
- Đã cài đặt [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows / macOS / Linux) và đang mở.

### 2. Khởi chạy toàn bộ hệ thống
```bash
# Clone dự án (nếu chưa có)
git clone https://github.com/tho179/enterprise-ai-platform.git
cd enterprise-ai-platform

# Tạo cấu hình và điền các secret bắt buộc (mỗi giá trị: openssl rand -hex 48)
cp .env.example .env

# Khởi động: frontend, api-gateway, 5 service Java, ai-service, postgres, rabbitmq, redis, qdrant, neo4j
docker compose up -d
```

Máy đã chạy bản monolith trước đây: chạy **một lần** `.\scripts\split-database.ps1`
trước `docker compose up -d --build --remove-orphans`. Script sao lưu database cũ,
chia dữ liệu sang database của từng service và đối chiếu số dòng (ADR 0015).

Máy đã cài bản chưa có `work-service`: chạy **một lần** `.\scripts\add-work-database.ps1`
trước `docker compose up -d --build` (thêm `WORK_DB_PASSWORD` vào `.env` và tạo `work_db`).

Máy có phần mềm diệt virus chặn HTTPS (ví dụ Norton Web Shield) làm `npm ci`, maven,
Hugging Face và LLM trong container báo lỗi chứng chỉ. Cách sửa: [certs/README.md](certs/README.md).

Cài trên **máy thứ hai** (laptop) và mang theo dữ liệu: xem mục
[Chuyển sang máy khác](#-chuyển-sang-máy-khác-laptop).

Compose dừng ngay kèm thông báo nếu thiếu `POSTGRES_PASSWORD`, `NEO4J_PASSWORD`,
`QDRANT_API_KEY`, `INTERNAL_API_TOKEN`, `JWT_SECRET`, `RABBITMQ_PASSWORD` hoặc
mật khẩu database của từng service (`IDENTITY_DB_PASSWORD`, `DOCUMENT_DB_PASSWORD`,
`ASSISTANT_DB_PASSWORD`, `WORKPLACE_DB_PASSWORD`, `WORK_DB_PASSWORD`).

### 3. Danh sách các dịch vụ & Cổng truy cập (Service Endpoints)

| Dịch vụ | Công nghệ | Cổng / URL | Mô tả |
| :--- | :--- | :--- | :--- |
| **Frontend** | React + nginx | [http://localhost:3000](http://localhost:3000) | Giao diện người dùng, cổng vào duy nhất cho trình duyệt |
| **API Gateway** | Spring Cloud Gateway | [http://localhost:8080](http://localhost:8080) | Cửa vào duy nhất của `/api` và `/ws`: định tuyến, ngắt mạch, `X-Request-Id`, kiểm tra tài khoản sau mỗi token |
| **identity-service** | Spring Boot 4 / Java 17 | nội bộ `:8081` | Tài khoản, phòng ban, đăng nhập, hồ sơ; ký JWT (`/api/auth`, `/api/users`, `/api/departments`, `/api/me`) |
| **document-service** | Spring Boot 4 / Java 17 | nội bộ `:8082` | Tài liệu, phiên bản, duyệt, pipeline nạp (`/api/documents`, `/api/ai/status`) |
| **assistant-service** | Spring Boot 4 / Java 17 | nội bộ `:8083` | Hỏi đáp, lịch sử chat, bộ đệm, rate limit, audit AI (`/api/ai`, `/api/chat`, `/api/knowledge`) |
| **workplace-service** | Spring Boot 4 / Java 17 | nội bộ `:8084` | Nghỉ phép, phê duyệt, ticket IT, lịch nghỉ lễ, thông báo + WebSocket `/ws/notifications`, báo cáo |
| **work-service** | Spring Boot 4 / Java 17 | nội bộ `:8085` | Giao việc, giờ làm, số liệu, đánh giá định kỳ (`/api/work`, `/api/evaluations`) |
| **AI Service** | FastAPI / Python 3.11 | `127.0.0.1:8001` | OCR, chunking, embedding, GraphRAG. Chỉ nhận lời gọi có `X-Internal-Token` từ các service |
| **RabbitMQ** | RabbitMQ 4 | `127.0.0.1:15672` (quản trị) | Sự kiện giữa các service: tài khoản, tài liệu, thông báo, ngày lễ, nghỉ phép, ticket |
| **Qdrant** | Qdrant | `127.0.0.1:6333` | Vector 384 chiều, yêu cầu API key |
| **Neo4j** | Neo4j 5 Community | `127.0.0.1:7474`, `7687` | Knowledge graph, cùng `chunk_id` với Qdrant |
| **PostgreSQL** | Postgres 15 | `127.0.0.1:5432` (`POSTGRES_PORT`) | Mỗi service một database và login (`identity_db`, `document_db`, `assistant_db`, `workplace_db`, `work_db`), schema do Flyway của từng service quản lý |
| **Redis** | Redis 7 Alpine | `127.0.0.1:6379` | Rate limit và bộ đệm câu trả lời của assistant-service |
| **Ollama** (tùy chọn) | profile `local-llm` | `127.0.0.1:11434` | LLM cục bộ, API tương thích OpenAI |
| **Jaeger** (tùy chọn) | profile `tracing` | `127.0.0.1:16686` | Theo vết một yêu cầu qua các service |

Tài khoản demo do identity-service tạo trên DB trống (mật khẩu chung trong
[DemoDataInitializer.java](backend/identity-service/src/main/java/com/tho/enterpriseai/config/DemoDataInitializer.java)):

| Tài khoản | Vai trò | Dùng để thử |
| :--- | :--- | :--- |
| `admin@congty.vn` | ADMIN | Duyệt tài liệu, người dùng, phòng ban, lịch nghỉ lễ, kỳ đánh giá, báo cáo toàn công ty |
| `manager@congty.vn` | MANAGER | Duyệt đơn nghỉ, giao việc, xác nhận giờ, chấm đánh giá nhân viên mình quản lý |
| `nva@congty.vn`, `lhb@congty.vn`, `vtc@congty.vn` | EMPLOYEE | Hỏi đáp, xin nghỉ phép, gửi ticket IT, ghi giờ làm, tự đánh giá |
| `it@congty.vn` | IT_SUPPORT | Hàng đợi ticket, gợi ý xử lý từ KB hoặc AI bên ngoài |

### Bật LLM thật
Không cấu hình LLM thì câu trả lời là trích đoạn nguyên văn (`extractive-fallback`).

```bash
# Cục bộ (cần NVIDIA container runtime; bỏ dòng `gpus` trong compose để chạy CPU)
docker compose --profile local-llm up -d ollama
docker compose exec ollama ollama pull qwen2.5:3b
# Trong .env: LLM_BASE_URL=http://ollama:11434/v1 và LLM_MODEL=qwen2.5:3b

# Hoặc đám mây: đặt GEMINI_API_KEY (và tùy chọn GROQ / OPENROUTER / DEEPSEEK / ANTHROPIC) trong .env
```

`LLM_CHAIN` trong `.env` là thứ tự model được thử: model hết hạn mức sẽ tạm nghỉ,
model kế tiếp trả lời thay; mục thiếu khóa API bị bỏ qua. Mỗi câu trả lời ghi lại
model đã dùng (`model_used`) và số token.

### Chức năng
| Nhóm | Nội dung |
| :--- | :--- |
| Tài khoản | Đăng nhập, phân quyền theo vai trò, phòng ban và trưởng phòng, nhập nhân viên từ Excel |
| Tài liệu | Phiên bản, duyệt trước khi vào trợ lý, phân quyền xem; nạp PDF (OCR), DOCX, XLSX, HTML, MD |
| Hỏi đáp | Trả lời có trích dẫn tới đúng mục và trang, tìm kiếm ngữ nghĩa, Agent chọn luật từ cơ sở tri thức Neo4j |
| Nghỉ phép | Tính ngày làm việc trừ ngày lễ, phép năm, nghỉ không lương, duyệt bởi quản lý trực tiếp, hủy đơn đã duyệt |
| Yêu cầu IT | AI phân loại, gợi ý xử lý từ kho tri thức, hỏi AI bên ngoài với nội dung đã che, đề xuất hướng dẫn mới vào kho |
| Công việc | Giao việc, tiến độ, nghiệm thu, ghi giờ theo ngày và quản lý xác nhận, số liệu theo công thức hiển thị |
| Đánh giá | Kỳ đánh giá, bộ tiêu chí theo phòng ban, nhân viên tự đánh giá, quản lý chấm, nhân viên phản hồi |
| Chung | Thông báo thời gian thực (WebSocket), báo cáo theo phòng ban, nhật ký xử lý |

### 4. Dừng hệ thống
```bash
docker compose down
```

---

## 📁 Cấu trúc thư mục Monorepo

```
enterprise-ai-platform/
├── frontend/               # React + Vite, phục vụ bằng nginx
├── backend/                # Các service Java (Maven nhiều module)
│   ├── platform-common/    # Thư viện: xác minh JWT, lỗi, gọi service khác, outbox/inbox sự kiện
│   ├── platform-directory/ # Thư viện: bản sao tài khoản cho workplace-service và work-service
│   ├── identity-service/   # Tài khoản, phòng ban, đăng nhập          → identity_db
│   ├── document-service/   # Tài liệu, duyệt, nạp                     → document_db
│   ├── assistant-service/  # Hỏi đáp, lịch sử chat, bộ đệm, audit     → assistant_db + Redis
│   ├── workplace-service/  # Nghỉ phép, ticket, thông báo, báo cáo    → workplace_db
│   ├── work-service/       # Công việc, giờ làm, đánh giá             → work_db
│   ├── api-gateway/        # Spring Cloud Gateway, cửa vào duy nhất
│   └── Dockerfile          # Một Dockerfile, chọn module bằng --build-arg SERVICE=...
├── ai-service/             # FastAPI: OCR, chia đoạn, nhúng, truy xuất, Agent, LLM
│   ├── app/                # Mã nguồn
│   ├── scripts/            # Dựng cơ sở tri thức, đánh giá, kiểm thử đầu-cuối
│   ├── tests/
│   └── data/               # Tài liệu mẫu, bộ câu hỏi và kết quả đánh giá
├── docs/engineering/       # Kiến trúc, ADR, yêu cầu phi chức năng, bảo mật, kết quả đánh giá
├── docs/thesis/            # Đồ án và công cụ dựng
├── deploy/postgres/init/   # Tạo database + login cho từng service khi volume Postgres trống
├── scripts/                # Sao lưu / khôi phục, nâng cấp bản cài cũ
├── certs/                  # CA bổ sung cho máy có antivirus chặn HTTPS
├── docker-compose.yml
├── .env.example            # Mẫu biến môi trường
└── SETUP.md                # Chạy từng phần trên máy, không qua container
```

---

## 🛠️ Thao tác kiểm thử AI Service trong Docker

### Chạy Unit Test bên trong Container:
```bash
docker compose exec ai-service pytest tests/ -v
```

### Đổi embedding model / re-embed Qdrant:
Mặc định dùng `intfloat/multilingual-e5-small` (384 chiều). Query/passage prefix
được áp dụng trong code, không đặt trong Compose. Sau khi đổi model, chạy:
```bash
docker compose exec ai-service python scripts/31_reembed.py --context off
```

### Nạp lại tài liệu (sau khi đổi chunker hoặc model):
```bash
python ai-service/scripts/14_reindex_uploads.py --email admin@congty.vn --password <mật khẩu>
```

### Tính lại vùng tô vàng của trích dẫn:
Chỉ điền vùng tô vàng cho những đoạn chưa có (tài liệu nạp trước khi sửa cách định vị:
PDF có lớp chữ, đoạn chạy sang trang sau); nội dung đoạn và vector không đổi. Gọi thẳng
document-service vì OCR lại một tệp scan dài có thể quá 200 giây chờ của gateway:
```bash
TOKEN=<access token của quản trị viên>
docker compose exec -T document-service wget -q -O - --header "Authorization: Bearer $TOKEN"   --post-data '' http://127.0.0.1:8082/api/documents/versions/<versionId>/highlights
```

### Đồng bộ lại GraphRAG:
```bash
# Backfill chunk từ Qdrant vào Neo4j
docker compose exec ai-service python scripts/11_sync_qdrant_to_graph.py

# Tính lại entity và quan hệ từ các chunk đã có (sau khi sửa quy tắc trích xuất)
docker compose exec ai-service python scripts/13_reindex_graph_entities.py
```

### Đánh giá:
```bash
# So sánh flat_rag / graph_rag / hybrid_rag trên bộ câu hỏi đã gán nhãn
docker compose exec ai-service python scripts/15_run_eval.py --with-llm

# So sánh embedding có dấu và bỏ dấu
docker compose exec ai-service python scripts/17_benchmark_folding.py

# Kiểm thử đầu-cuối trên stack đang chạy
python ai-service/scripts/16_e2e_smoke.py --password <mật khẩu>
```
Kết quả và cách đọc số liệu: [docs/engineering/evaluation/](docs/engineering/evaluation/).

### Theo dõi vận hành:
- `GET /health/dependencies` (AI service): trạng thái Qdrant, Neo4j, LLM.
- `GET /api/v1/metrics/latency`: p50/p95 từng bước (embed, vector, graph, rerank, policy, LLM).
- `GET /api/ai/audit` (ADMIN): nhật ký câu hỏi qua gateway.
- Theo vết một yêu cầu qua các service và RabbitMQ: đặt `TRACING_ENABLED=true` trong `.env`,
  chạy `docker compose --profile tracing up -d`, mở http://localhost:16686. Mã trace cũng có
  trong mọi dòng log của các service (ADR 0019).

---

## 💻 Chuyển sang máy khác (laptop)

Git chỉ chứa mã nguồn. Ba thứ sau **không** có trên GitHub, phải tự mang sang:

| Cần mang | Vì sao | Cách |
| :--- | :--- | :--- |
| `.env` | Chứa mật khẩu và khóa API, bị gitignore | Chép tay (USB / Drive cá nhân), không gửi qua chat công khai |
| Dữ liệu: tài liệu đã upload, Postgres, Qdrant, đồ thị Neo4j | Nằm trong Docker volume | `scripts/data-volumes.ps1` (bên dưới), khoảng 70 MB |
| `certs/extra-ca.pem` | Chỉ khi laptop cũng có antivirus chặn HTTPS | Tạo lại trên laptop bằng `certs/export_windows_ca.ps1` |

**Trên máy cũ** (PowerShell, thư mục dự án):

```powershell
.\scripts\data-volumes.ps1 backup      # dừng stack, nén volume vào backups\*.tgz, chạy lại stack
# Thêm -WithModels để mang cả cache model nhúng (~3 GB) nếu mạng laptop chậm
```

Chép thư mục `backups\` và tệp `.env` sang laptop.

**Trên laptop** (cần Docker Desktop và Git):

```powershell
git clone https://github.com/tho179/enterprise-ai-platform.git
cd enterprise-ai-platform
# đặt .env vào thư mục gốc, thư mục backups\ vào thư mục dự án
.\scripts\data-volumes.ps1 restore     # build image, tạo volume, giải nén dữ liệu, chạy stack
```

`restore` **ghi đè** dữ liệu Docker đang có của dự án trên máy đó; chỉ chạy trên laptop.
Lần đầu build mất 10–20 phút (tải image Docker, maven, npm, model nhúng). Mở
http://localhost:3000 và đăng nhập bằng tài khoản demo để kiểm tra. Giữ tên thư
mục là `enterprise-ai-platform`: tên volume Docker lấy theo tên thư mục.

Không mang dữ liệu cũng chạy được: `docker compose up -d` tạo DB trống kèm tài
khoản demo; nạp lại KB1/KB2 bằng `ai-service/data/kb/kb_export.cypher`
(lệnh nạp ghi ở đầu `ai-service/scripts/22_export_kb.py`) và tải lại tài liệu qua giao diện.

---

## 📋 Lệnh thao tác Docker thông dụng

| Nhu cầu | Lệnh thực hiện |
| :--- | :--- |
| **Xem logs toàn bộ hệ thống** | `docker compose logs -f` |
| **Xem logs riêng AI Service** | `docker compose logs -f ai-service` |
| **Xem logs một service** | `docker compose logs -f document-service` (hoặc `identity-service`, `assistant-service`, `workplace-service`, `work-service`, `api-gateway`) |
| **Khởi động lại một dịch vụ** | `docker compose restart ai-service` |
| **Cập nhật & Rebuild khi sửa Dockerfile** | `docker compose up -d --build` |
| **Dừng hệ thống** | `docker compose down` |
| **Dừng & Xóa sạch toàn bộ dữ liệu (Reset)** | `docker compose down -v` |

