"""Sequence diagrams of the thesis (Chapter 2 and Chapter 4), taken from the code.

    python seq_specs.py <out_dir>   -> <out_dir>/<diagram>.xml, one VP project per diagram
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from seqgen import Seq  # noqa: E402


def login():
    # LoginPage -> api-gateway -> AuthController.login -> AuthService.login (identity-service)
    s = Seq("H2_9_tuan_tu_dang_nhap", [
        ("Người dùng", "actor"), ("LoginPage", "boundary"), ("api-gateway", "boundary"),
        ("AuthController", "control"), ("AuthService", "control"), ("UserRepository", "entity"),
        ("JwtService", "control")])
    s.call(0, 1, "nhập email, mật khẩu")
    s.call(1, 2, "POST /api/auth/login")
    s.call(2, 3, "chuyển tới identity-service")
    s.call(3, 4, "login(request)")
    s.call(4, 5, "findByEmail(email)")
    s.ret(5, 4, "Optional<User>")
    s.self_call(4, "passwordEncoder.matches()")
    with s.fragment("alt") as f:
        f.operand("không có email hoặc sai mật khẩu")
        s.ret(4, 3, "401 UNAUTHORIZED")
        f.operand("tài khoản bị khóa")
        s.ret(4, 3, "403 FORBIDDEN")
        f.operand("hợp lệ")
        s.call(4, 6, "generateToken(uid, email, name, role)")
        s.ret(6, 4, "token")
        s.ret(4, 3, "AuthResponse")
    s.ret(3, 2, "HTTP 200 / 401 / 403")
    s.ret(2, 1, "HTTP 200 / 401 / 403")
    s.ret(1, 0, "vào trang Tổng quan hoặc báo lỗi")
    return s


def upload():
    # api-gateway -> DocumentController.upload (202) -> DocumentService.upload -> IngestionQueue -> worker.
    # A new version waits for review (ADR 0003): it reaches Qdrant only once approved (publish).
    s = Seq("H2_10_tuan_tu_tai_len_nap", [
        ("Quản lý / Quản trị viên", "actor"), ("UploadPage", "boundary"), ("api-gateway", "boundary"),
        ("DocumentController", "control"), ("DocumentService", "control"), ("IngestionQueue", "control"),
        ("IngestionService", "control"), ("Repository (document_db)", "entity"), ("ai-service", "boundary"),
        ("RabbitMQ", "boundary")])
    s.call(0, 1, "chọn tệp, nhập mã, tiêu đề, quyền")
    s.call(1, 2, "POST /api/documents/upload (JWT)")
    s.self_call(2, "kiểm tra tài khoản (identity)")
    s.call(2, 3, "chuyển tới document-service")
    s.call(3, 4, "upload(code, title, category, roles, file)")
    with s.fragment("alt") as f:
        f.operand("mã đã tồn tại hoặc tệp sai định dạng")
        s.ret(4, 3, "409 / 400")
        f.operand("hợp lệ")
        s.self_call(4, "store(file): kiểm tra byte đầu, SHA-256")
        s.call(4, 7, "save(version PROCESSING, PENDING_REVIEW; task)")
        s.call(4, 5, "submit(task)")
        s.ret(4, 3, "UploadTicketDto")
    s.ret(3, 2, "202 ACCEPTED {taskId}")
    s.ret(2, 1, "202 ACCEPTED {taskId}")
    s.async_call(5, 6, "process(taskId) trên worker")
    s.call(6, 8, "POST /api/v1/extract")
    s.ret(8, 6, "trang, chunk, tọa độ")
    s.call(6, 7, "saveAll(chunks)")
    with s.fragment("alt") as f:
        f.operand("phiên bản chưa duyệt (mặc định)")
        s.call(6, 7, "save(version INGESTED, chờ duyệt)")
        s.call(6, 7, "outbox: notification.requested (ADMIN)")
        f.operand("đã duyệt (nạp lại)")
        s.call(6, 8, "POST /api/v1/ingest (từng lô)")
        s.call(6, 7, "save(INGESTED, hiện hành); outbox: index-changed")
    s.call(7, 9, "OutboxRelay gửi sự kiện")
    s.ret(1, 0, "tiến trình: chờ duyệt")
    return s


def chat():
    # api-gateway (account check) -> ChatHistoryService.ask (context) -> AiGatewayService.forward
    # (rate limit, answer cache, roles, audit) -> ai-service; the turn is stored with its citations.
    s = Seq("H2_11_tuan_tu_hoi_dap", [
        ("Người dùng", "actor"), ("ChatPage", "boundary"), ("api-gateway", "boundary"),
        ("identity-service", "boundary"), ("ChatHistoryService", "control"), ("AiGatewayService", "control"),
        ("Redis", "entity"), ("ai-service", "boundary"), ("Repository (assistant_db)", "entity")])
    s.call(0, 1, "nhập câu hỏi")
    s.call(1, 2, "POST /api/ai/chat (JWT, session_id)")
    s.call(2, 3, "GET /internal/auth/check")
    s.ret(3, 2, "204 (401 / 403 thì dừng)")
    s.call(2, 4, "ask(request) + X-Request-Id")
    s.call(4, 8, "đọc 2 lượt gần nhất của phiên")
    s.ret(8, 4, "ngữ cảnh")
    s.call(4, 5, "chat(câu hỏi, ngữ cảnh)")
    s.call(5, 6, "INCR ai:rate:{email}:{phút}")
    s.ret(6, 5, "số lần (quá 30 thì 429)")
    s.call(5, 6, "GET bộ đệm câu trả lời")
    s.ret(6, 5, "trúng / trượt")
    with s.fragment("opt") as f:
        f.operand("trượt bộ đệm")
        s.self_call(5, "gắn user_roles từ claim role")
        s.call(5, 7, "POST /api/v1/chat/ask")
        s.ret(7, 5, "answer, citations, agent_trace")
        s.call(5, 6, "SET bộ đệm (nếu có trích dẫn)")
    s.call(5, 8, "save(ai_audit_logs)")
    s.ret(5, 4, "câu trả lời")
    s.call(4, 8, "lưu tin nhắn và trích dẫn")
    s.ret(4, 2, "HTTP 200")
    s.ret(2, 1, "HTTP 200")
    s.ret(1, 0, "câu trả lời và trích dẫn")
    return s


def rag_kb():
    # ai-service RAGService.ask: retrieve_hits (Qdrant + graph_search + rerank) -> select_evidence -> LLM
    s = Seq("H4_7_bce", [
        ("Người dùng", "actor"), ("ChatPage", "boundary"), ("AiGatewayService", "control"),
        ("RAGService", "control"), ("Qdrant", "entity"), ("Neo4j (KB)", "entity"),
        ("Cross-encoder", "control"), ("LLM", "boundary")])
    s.call(0, 1, "câu hỏi")
    s.call(1, 2, "POST /api/ai/chat (JWT)")
    s.call(2, 3, "POST /api/v1/chat/ask + user_roles")
    s.self_call(3, "embed_query(query): E5-Small")
    s.call(3, 4, "search(60 ứng viên, lọc allowed_roles)")
    s.ret(4, 3, "ứng viên, payload")
    s.call(3, 5, "graph_search(query, 5 chunk mồi)")
    s.ret(5, 3, "chunk liên quan")
    s.self_call(3, "_fuse_hits(): RRF, trọng số đồ thị 0,2")
    s.call(3, 6, "rerank(query, 10 ứng viên)")
    s.ret(6, 3, "rerank_score")
    s.self_call(3, "select_evidence()")
    with s.fragment("alt") as f:
        f.operand("có bằng chứng qua cổng")
        s.call(3, 7, "ngữ cảnh [n], câu hỏi")
        s.ret(7, 3, "câu trả lời có [n]")
        f.operand("không đủ bằng chứng")
        s.self_call(3, "từ chối, citations rỗng")
    s.ret(3, 2, "AskResponse")
    s.ret(2, 1, "200 OK")
    s.ret(1, 0, "câu trả lời, trích dẫn")
    return s


def users():
    # UserController / UserService (POST, PATCH need ADMIN in SecurityConfig)
    s = Seq("SQ_quan_ly_nguoi_dung", [
        ("Quản trị viên", "actor"), ("UsersPage", "boundary"), ("UserController", "control"),
        ("UserService", "control"), ("UserRepository", "entity")])
    s.call(0, 1, "nhập email, họ tên, vai trò")
    s.call(1, 2, "POST /api/users")
    s.call(2, 3, "createUser(request)")
    s.call(3, 4, "existsByEmail(email)")
    s.ret(4, 3, "true / false")
    with s.fragment("alt") as f:
        f.operand("email đã tồn tại")
        s.ret(3, 2, "409 CONFLICT")
        f.operand("email mới")
        s.call(3, 4, "save(user, BCrypt) + outbox user.upserted")
        s.ret(4, 3, "User")
        s.ret(3, 2, "UserResponse")
    s.ret(2, 1, "201 CREATED / 409")
    s.call(0, 1, "khóa tài khoản")
    s.call(1, 2, "PATCH /api/users/{id}/status")
    s.call(2, 3, "setActive(id, false)")
    s.call(3, 4, "findById(id)")
    s.ret(4, 3, "User")
    s.call(3, 4, "save(user) + outbox user.upserted")
    s.ret(3, 2, "UserResponse")
    s.ret(2, 1, "200 OK")
    return s


def new_version():
    # DocumentService.uploadVersion / setCurrent (only an approved version of an active document)
    s = Seq("SQ_phien_ban_moi", [
        ("Người phụ trách / QTV", "actor"), ("DocumentDetailPage", "boundary"), ("DocumentController", "control"),
        ("DocumentService", "control"), ("DocumentVersionRepository", "entity"), ("IngestionQueue", "control"),
        ("DocumentChunkRepository", "entity"), ("ai-service", "boundary")])
    s.call(0, 1, "chọn tệp phiên bản mới")
    s.call(1, 2, "POST /api/documents/{id}/versions")
    s.call(2, 3, "uploadVersion(id, file)")
    s.call(3, 4, "findByDocumentId(id)")
    s.ret(4, 3, "các phiên bản")
    with s.fragment("alt") as f:
        f.operand("có phiên bản PROCESSING")
        s.ret(3, 2, "409 CONFLICT")
        f.operand("không")
        s.call(3, 4, "save(phiên bản N + 1, PROCESSING, chờ duyệt)")
        s.call(3, 5, "submit(task PROCESS)")
        s.ret(3, 2, "UploadTicketDto")
    s.ret(2, 1, "202 ACCEPTED / 409")
    s.call(0, 1, "đặt phiên bản làm hiện hành")
    s.call(1, 2, "PATCH /api/documents/versions/{vid}/current")
    s.call(2, 3, "setCurrent(vid)")
    s.call(3, 4, "findById(vid)")
    s.ret(4, 3, "phiên bản")
    with s.fragment("alt") as f:
        f.operand("chưa INGESTED, chưa duyệt hoặc tài liệu ngừng hiệu lực")
        s.ret(3, 2, "409 CONFLICT")
        f.operand("INGESTED, đã duyệt")
        s.call(3, 6, "findByVersionIdOrderByChunkIndexAsc(vid)")
        s.ret(6, 3, "chunks")
        s.call(3, 7, "POST /api/v1/ingest (chunk của vid)")
        s.call(3, 4, "save(is_current) cho mọi phiên bản")
        s.call(3, 7, "DELETE vector các phiên bản khác")
        s.ret(3, 2, "DocumentVersionDto")
    s.ret(2, 1, "200 OK / 409 / 502")
    return s


def retry():
    # DocumentService.retry (FAILED): the task goes to IngestionQueue (ADR 0014)
    s = Seq("SQ_thu_lai_nap_lai", [
        ("Quản trị viên", "actor"), ("DocumentDetailPage", "boundary"), ("DocumentController", "control"),
        ("DocumentService", "control"), ("DocumentVersionRepository", "entity"), ("IngestionQueue", "control"),
        ("DocumentChunkRepository", "entity")])
    s.call(0, 1, "bấm Thử lại")
    s.call(1, 2, "POST /api/documents/versions/{vid}/retry")
    s.call(2, 3, "retry(vid)")
    s.call(3, 4, "findById(vid)")
    s.ret(4, 3, "phiên bản")
    with s.fragment("alt") as f:
        f.operand("không phải FAILED")
        s.ret(3, 2, "409 CONFLICT")
        f.operand("tệp gốc không còn")
        s.ret(3, 2, "400 BAD_REQUEST")
        f.operand("hợp lệ")
        s.call(3, 6, "deleteByVersionId(vid)")
        s.call(3, 4, "save(status = PROCESSING)")
        s.call(3, 5, "submit(task PROCESS)")
        s.ret(3, 2, "UploadTicketDto")
    s.ret(2, 1, "202 ACCEPTED / 409 / 400")
    return s


def search():
    # AiGatewayService.search -> ai-service /api/v1/search (VectorRetriever.search, reranker on)
    s = Seq("SQ_tim_kiem", [
        ("Người dùng", "actor"), ("SearchPage", "boundary"), ("AiGatewayController", "control"),
        ("AiGatewayService", "control"), ("AiRateLimiter", "control"), ("ai-service", "boundary"),
        ("AiAuditLogRepository", "entity")])
    s.call(0, 1, "nhập từ khóa")
    s.call(1, 2, "POST /api/ai/search")
    s.call(2, 3, "search(request)")
    s.call(3, 4, "allow(email)")
    s.ret(4, 3, "true / false")
    with s.fragment("alt") as f:
        f.operand("vượt 30 yêu cầu/phút")
        s.call(3, 6, "save(RATE_LIMITED)")
        s.ret(3, 2, "429 TOO_MANY_REQUESTS")
        f.operand("trong giới hạn")
        s.call(3, 5, "POST /api/v1/search + user_roles")
        s.ret(5, 3, "data: đoạn, điểm, trang")
        s.call(3, 6, "save(OK, số kết quả)")
        s.ret(3, 2, "response")
    s.ret(2, 1, "HTTP 200 / 429")
    s.ret(1, 0, "danh sách đoạn")
    return s


def delete():
    # DocumentService.delete (@Transactional)
    s = Seq("SQ_xoa_tai_lieu", [
        ("Quản trị viên", "actor"), ("DocumentsPage", "boundary"), ("DocumentController", "control"),
        ("DocumentService", "control"), ("ai-service", "boundary"), ("IngestionTaskRepository", "entity"),
        ("DocumentChunkRepository", "entity"), ("DocumentVersionRepository", "entity"), ("DocumentRepository", "entity")])
    s.call(0, 1, "chọn tài liệu, xác nhận Xóa")
    s.call(1, 2, "DELETE /api/documents [ids]")
    s.call(2, 3, "delete(ids)")
    with s.fragment("loop") as f:
        f.operand("mỗi tài liệu: kiểm tra đang nạp")
        s.call(3, 5, "existsByDocumentIdAndStatus(PROCESSING)")
        s.ret(5, 3, "true / false")
    with s.fragment("loop") as f:
        f.operand("mỗi tài liệu: xóa vector trước")
        s.call(3, 4, "DELETE /api/v1/ingest/documents/{id}")
        s.ret(4, 3, "kết quả")
        s.self_call(3, "outbox: document.index-changed")
    with s.fragment("loop") as f:
        f.operand("mỗi tài liệu: xóa tệp và bản ghi")
        s.self_call(3, "xóa tệp gốc các phiên bản")
        s.call(3, 5, "deleteByDocumentId(id)")
        s.call(3, 6, "deleteByDocumentId(id)")
        s.call(3, 7, "deleteByDocumentId(id)")
        s.call(3, 8, "delete(document)")
    s.ret(3, 2, "số tài liệu đã xóa")
    s.ret(2, 1, "200 {deleted} / 409 / 502")
    s.ret(1, 0, "làm mới danh sách")
    return s


def leave():
    # LeavePage -> LeaveController.create -> LeaveService.create; ApprovalsPage -> approve.
    # approversOf: the active direct manager, otherwise the administrators.
    s = Seq("SQ_nghi_phep", [
        ("Nhân viên", "actor"), ("LeavePage / ApprovalsPage", "boundary"), ("api-gateway", "boundary"),
        ("LeaveController", "control"), ("LeaveService", "control"), ("LeaveRequestRepository", "entity"),
        ("NotificationService", "control"), ("Người duyệt", "actor")])
    s.call(0, 1, "chọn khoảng ngày, nhập lý do")
    s.call(1, 2, "POST /api/leave-requests")
    s.call(2, 3, "chuyển tới workplace-service")
    s.call(3, 4, "create(request)")
    s.self_call(4, "countWorkingDays(); số dư năm")
    with s.fragment("alt") as f:
        f.operand("ngày đã qua, trùng đơn, qua năm, chỉ T7–CN")
        s.ret(4, 3, "400 / 409")
        f.operand("vượt phép, chưa xác nhận không lương")
        s.ret(4, 3, "400 LEAVE_EXCEEDS_BALANCE")
        f.operand("hợp lệ")
        s.call(4, 5, "save(PENDING, unpaidDays)")
        s.call(4, 6, "approversOf(nhân viên)")
        s.async_call(6, 7, "thông báo qua WebSocket")
        s.ret(4, 3, "LeaveResponse")
    s.ret(3, 1, "201 / 400 / 409")
    s.ret(1, 0, "đơn chờ duyệt hoặc báo lỗi")
    s.call(7, 1, "Duyệt (kèm ghi chú)")
    s.call(1, 2, "PATCH /api/leave-requests/{id}/approve")
    s.call(2, 3, "chuyển tới workplace-service")
    s.call(3, 4, "approve(id, comment)")
    with s.fragment("alt") as f:
        f.operand("không phải quản lý trực tiếp hoặc QTV; tự duyệt đơn mình")
        s.ret(4, 3, "403 FORBIDDEN")
        f.operand("đơn không còn PENDING")
        s.ret(4, 3, "409 CONFLICT")
        f.operand("hợp lệ")
        s.call(4, 5, "save(APPROVED, approver, decidedAt)")
        s.self_call(4, "approvals.record(LEAVE)")
        s.call(4, 6, "notifyUser(nhân viên)")
        s.ret(4, 3, "LeaveResponse")
    s.ret(3, 1, "200 / 403 / 409")
    s.ret(1, 7, "cập nhật danh sách chờ duyệt")
    return s


def it_request():
    # TicketsPage -> TicketController.classify / create; TicketQueuePage -> assign, suggestions, resolve.
    s = Seq("SQ_yeu_cau_it", [
        ("Nhân viên", "actor"), ("TicketsPage / TicketQueuePage", "boundary"), ("TicketController", "control"),
        ("TicketService", "control"), ("ai-service", "boundary"), ("TicketRepository", "entity"),
        ("NotificationService", "control"), ("Hỗ trợ IT", "actor")])
    s.call(0, 1, "nhập tiêu đề, mô tả; Phân tích bằng AI")
    s.call(1, 2, "POST /api/it-requests/classify-preview")
    s.call(2, 3, "classify(title, description)")
    s.call(3, 4, "POST /api/v1/tickets/classify")
    s.self_call(4, "luật từ khóa; LLM nếu tin cậy < 0,6")
    s.ret(4, 3, "category, priority, confidence")
    s.ret(3, 1, "đề xuất (lỗi AI: UNCLASSIFIED)")
    s.call(0, 1, "chỉnh nếu cần, Gửi yêu cầu")
    s.call(1, 2, "POST /api/it-requests")
    s.call(2, 3, "create(request)")
    s.call(3, 5, "nextNumber(); save(OPEN, IT-năm-số)")
    s.call(3, 6, "notifyRole(IT_SUPPORT)")
    s.ret(3, 1, "201 CREATED")
    s.call(7, 1, "Tiếp nhận")
    s.call(1, 2, "PATCH /{id}/assign")
    s.call(2, 3, "assign(id)")
    with s.fragment("alt") as f:
        f.operand("đã có người khác nhận / đã đóng")
        s.ret(3, 2, "409 CONFLICT")
        f.operand("hợp lệ")
        s.call(3, 5, "save(IN_PROGRESS, assignee)")
        s.call(3, 6, "notifyUser(người gửi)")
    s.call(7, 1, "Gợi ý xử lý")
    s.call(1, 2, "GET /{id}/suggestions")
    s.call(2, 3, "suggestions(id)")
    s.call(3, 4, "POST /api/v1/tickets/suggest")
    s.ret(4, 3, "các bước + trích dẫn (hoặc checklist)")
    s.ret(3, 1, "Suggestion")
    s.call(7, 1, "Xử lý xong, ghi chú")
    s.call(1, 2, "PATCH /{id}/resolve")
    s.call(2, 3, "resolve(id, note)")
    s.call(3, 5, "save(RESOLVED); approvals.record(IT)")
    s.call(3, 6, "notifyUser(người gửi)")
    s.ret(3, 1, "200 OK")
    return s


ALL = [login, upload, chat, rag_kb, users, new_version, retry, search, delete, leave, it_request]


# ---- split versions: each main function in two phases, so the text prints larger
def upload_part():
    # api-gateway -> DocumentController.upload (202) -> DocumentService.upload -> IngestionQueue
    s = Seq("SQ_tai_len", [
        ("Quản lý / Quản trị viên", "actor"), ("UploadPage", "boundary"), ("api-gateway", "boundary"),
        ("DocumentController", "control"), ("DocumentService", "control"), ("IngestionQueue", "control"),
        ("Repository (document_db)", "entity")])
    s.call(0, 1, "chọn tệp, nhập mã, tiêu đề, quyền")
    s.call(1, 2, "POST /api/documents/upload (JWT)")
    s.self_call(2, "kiểm tra tài khoản (identity)")
    s.call(2, 3, "chuyển tới document-service")
    s.call(3, 4, "upload(metadata, file)")
    with s.fragment("alt") as f:
        f.operand("mã đã tồn tại hoặc tệp sai định dạng")
        s.ret(4, 3, "409 / 400")
        f.operand("hợp lệ")
        s.self_call(4, "store(file): byte đầu, SHA-256")
        s.call(4, 6, "save(version PROCESSING, PENDING_REVIEW; task)")
        s.call(4, 5, "submit(task)")
        s.ret(4, 3, "UploadTicketDto")
    s.ret(3, 2, "202 ACCEPTED {taskId}")
    s.ret(2, 1, "202 ACCEPTED {taskId}")
    s.ret(1, 0, "theo dõi tiến trình theo taskId")
    return s


def ingest_review_part():
    # IngestionService (worker) -> ai-service extract; DocumentReviewService.approve -> publish task -> ingest
    s = Seq("SQ_nap_duyet", [
        ("Quản trị viên", "actor"), ("ReviewQueuePage", "boundary"), ("DocumentReviewService", "control"),
        ("IngestionQueue", "control"), ("IngestionService", "control"), ("Repository (document_db)", "entity"),
        ("ai-service", "boundary"), ("RabbitMQ", "boundary")])
    s.async_call(3, 4, "process(taskId) trên worker")
    s.call(4, 6, "POST /api/v1/extract")
    s.ret(6, 4, "trang, đoạn, tọa độ")
    s.call(4, 5, "saveAll(chunks)")
    s.call(4, 5, "save(INGESTED, chờ duyệt)")
    s.call(4, 5, "outbox: notification")
    s.call(5, 7, "OutboxRelay gửi sự kiện")
    s.call(0, 1, "Duyệt (kèm ghi chú)")
    s.call(1, 2, "POST …/approve (qua gateway)")
    with s.fragment("alt") as f:
        f.operand("không phải ADMIN; tự duyệt khi cấu hình cấm")
        s.ret(2, 1, "403 FORBIDDEN")
        f.operand("hợp lệ")
        s.call(2, 5, "save(APPROVED, PROCESSING)")
        s.call(2, 3, "submit(nhiệm vụ công bố)")
        s.ret(2, 1, "202 {taskId}")
    s.async_call(3, 4, "process(taskId) từ bước 4")
    s.call(4, 6, "POST /api/v1/ingest (từng lô)")
    s.ret(6, 4, "đã ghi Qdrant, Neo4j")
    s.call(4, 5, "save(INGESTED, hiện hành)")
    s.call(4, 5, "outbox: index-changed")
    s.call(5, 7, "OutboxRelay gửi sự kiện")
    s.ret(1, 0, "phiên bản đã vào trợ lý")
    return s


def leave_submit():
    s = Seq("SQ_nghi_phep_gui", [
        ("Nhân viên", "actor"), ("LeavePage", "boundary"), ("LeaveController", "control"),
        ("LeaveService", "control"), ("LeaveRequestRepository", "entity"),
        ("NotificationService", "control"), ("Người duyệt", "actor")])
    s.call(0, 1, "chọn khoảng ngày, nhập lý do")
    s.call(1, 2, "POST /api/leave-requests")
    s.call(2, 3, "create(request)")
    s.self_call(3, "countWorkingDays(); số dư năm")
    with s.fragment("alt") as f:
        f.operand("ngày đã qua, trùng đơn, qua năm, chỉ T7–CN")
        s.ret(3, 2, "400 / 409")
        f.operand("vượt phép, chưa xác nhận không lương")
        s.ret(3, 2, "400 LEAVE_EXCEEDS_BALANCE")
        f.operand("hợp lệ")
        s.call(3, 4, "save(PENDING, unpaidDays)")
        s.call(3, 5, "approversOf(nhân viên)")
        s.async_call(5, 6, "thông báo qua WebSocket")
        s.ret(3, 2, "LeaveResponse")
    s.ret(2, 1, "201 / 400 / 409")
    s.ret(1, 0, "đơn chờ duyệt hoặc báo lỗi")
    return s


def leave_review():
    s = Seq("SQ_nghi_phep_duyet", [
        ("Người duyệt", "actor"), ("ApprovalsPage", "boundary"), ("LeaveController", "control"),
        ("LeaveService", "control"), ("LeaveRequestRepository", "entity"), ("NotificationService", "control")])
    s.call(0, 1, "Duyệt (kèm ghi chú)")
    s.call(1, 2, "PATCH /{id}/approve")
    s.call(2, 3, "approve(id, comment)")
    with s.fragment("alt") as f:
        f.operand("không phải quản lý trực tiếp hoặc QTV; tự duyệt đơn mình")
        s.ret(3, 2, "403 FORBIDDEN")
        f.operand("đơn không còn PENDING")
        s.ret(3, 2, "409 CONFLICT")
        f.operand("hợp lệ")
        s.call(3, 4, "save(APPROVED, approver, decidedAt)")
        s.self_call(3, "approvals.record(LEAVE)")
        s.call(3, 5, "notifyUser(nhân viên)")
        s.ret(3, 2, "LeaveResponse")
    s.ret(2, 1, "200 / 403 / 409")
    s.ret(1, 0, "cập nhật danh sách chờ duyệt")
    return s


def it_submit():
    s = Seq("SQ_yeu_cau_it_gui", [
        ("Nhân viên", "actor"), ("TicketsPage", "boundary"), ("TicketController", "control"),
        ("TicketService", "control"), ("ai-service", "boundary"), ("TicketRepository", "entity"),
        ("NotificationService", "control")])
    s.call(0, 1, "nhập tiêu đề, mô tả; Phân tích bằng AI")
    s.call(1, 2, "POST /classify-preview")
    s.call(2, 3, "classify(title, description)")
    s.call(3, 4, "POST /api/v1/tickets/classify")
    s.self_call(4, "luật từ khóa; LLM nếu tin cậy < 0,6")
    s.ret(4, 3, "category, priority, confidence")
    s.ret(3, 1, "đề xuất (lỗi AI: UNCLASSIFIED)")
    s.call(0, 1, "chỉnh nếu cần, Gửi yêu cầu")
    s.call(1, 2, "POST /api/it-requests")
    s.call(2, 3, "create(request)")
    s.call(3, 5, "nextNumber(); save(OPEN, IT-năm-số)")
    s.call(3, 6, "notifyRole(IT_SUPPORT)")
    s.ret(3, 1, "201 CREATED")
    s.ret(1, 0, "yêu cầu đã gửi")
    return s


def it_handle():
    s = Seq("SQ_yeu_cau_it_xu_ly", [
        ("Hỗ trợ IT", "actor"), ("TicketQueuePage", "boundary"), ("TicketController", "control"),
        ("TicketService", "control"), ("ai-service", "boundary"), ("TicketRepository", "entity"),
        ("NotificationService", "control")])
    s.call(0, 1, "Tiếp nhận")
    s.call(1, 2, "PATCH /{id}/assign")
    s.call(2, 3, "assign(id)")
    with s.fragment("alt") as f:
        f.operand("đã có người khác nhận / đã đóng")
        s.ret(3, 2, "409 CONFLICT")
        f.operand("hợp lệ")
        s.call(3, 5, "save(IN_PROGRESS, assignee)")
        s.call(3, 6, "notifyUser(người gửi)")
    s.call(0, 1, "Gợi ý xử lý")
    s.call(1, 2, "GET /{id}/suggestions")
    s.call(2, 3, "suggestions(id)")
    s.call(3, 4, "POST /api/v1/tickets/suggest")
    s.ret(4, 3, "các bước + trích dẫn (hoặc checklist)")
    s.ret(3, 1, "Suggestion")
    s.call(0, 1, "Xử lý xong, ghi chú")
    s.call(1, 2, "PATCH /{id}/resolve")
    s.call(2, 3, "resolve(id, note)")
    s.call(3, 5, "save(RESOLVED); approvals.record(IT)")
    s.call(3, 6, "notifyUser(người gửi)")
    s.ret(3, 1, "200 OK")
    return s


ALL += [upload_part, ingest_review_part, leave_submit, leave_review, it_submit, it_handle]


# ----------------------------------------------------------------------------- analysis phase
# Sequence diagrams of the analysis phase: actor, screens (boundary) and the entity classes of
# the analysis class diagram (pt_bce.MODULES); every call to an entity is one of its methods there.

def chat_analysis():
    s = Seq("SQ_PT_hoi_dap", [
        ("Người dùng", "actor"), ("ChatPage", "boundary"), ("CitationModal", "boundary"),
        ("ChatMessage", "entity"), ("AgentRule", "entity"), ("DocumentChunk", "entity"),
        ("Claim", "entity"), ("AiAuditLog", "entity")])
    s.GAP, s.GUARD = 28, 30   # a flatter diagram, so that it turns and prints its text at 4 pt
    s.call(0, 1, "nhập câu hỏi")
    s.call(1, 3, "ask()")
    s.self_call(3, "contextOf()")
    with s.fragment("alt") as f:
        f.operand("quá 30 câu hỏi một phút")
        s.call(3, 7, "audit()")
        s.ret(3, 1, "báo thử lại sau")
        f.operand("trong giới hạn")
        s.call(3, 4, "select_agent_rule()")
        s.ret(4, 3, "luật phù hợp")
        with s.fragment("alt") as g:
            g.operand("luật truy xuất tài liệu")
            s.call(3, 5, "retrieve_hits()")
            s.ret(5, 3, "đoạn bằng chứng")
            g.operand("luật hỏi thuộc tính trong KB")
            s.call(3, 6, "attribute_values()")
            s.ret(6, 3, "dữ kiện")
        s.self_call(3, "viết câu trả lời có trích dẫn hoặc từ chối")
        s.call(3, 7, "audit()")
        s.ret(3, 1, "câu trả lời, trích dẫn")
    s.ret(1, 0, "hiển thị câu trả lời")
    s.call(0, 1, "bấm một trích dẫn")
    s.call(1, 2, "mở tệp gốc")
    s.call(2, 5, "renderChunkPdf()")
    s.ret(5, 2, "trang có đoạn được tô")
    s.ret(2, 0, "xem bằng chứng")
    s.call(0, 1, "đánh giá câu trả lời")
    s.call(1, 3, "feedback()")
    return s


def upload_analysis():
    s = Seq("SQ_PT_nap_tai_lieu", [
        ("Quản lý", "actor"), ("Quản trị viên", "actor"), ("UploadPage", "boundary"),
        ("ReviewQueuePage", "boundary"), ("GovernancePanel", "boundary"), ("Document", "entity"),
        ("DocumentVersion", "entity"), ("IngestionTask", "entity"), ("DocumentChunk", "entity")])
    s.GAP, s.GUARD = 26, 30   # a flatter diagram, so that it turns and prints its text at 4 pt
    s.call(0, 2, "nhập thông tin, chọn tệp")
    s.call(2, 5, "upload()")
    s.call(5, 6, "store()")
    with s.fragment("alt") as f:
        f.operand("mã trùng, tệp sai định dạng hoặc quá 25 MB")
        s.ret(5, 2, "báo lỗi")
        f.operand("hợp lệ")
        s.call(5, 7, "submit()")
        s.ret(5, 2, "mã nhiệm vụ")
    s.self_call(7, "process()")
    s.call(7, 8, "buildAiChunks()")
    with s.fragment("loop") as f:
        f.operand("đến khi nạp xong")
        s.call(2, 7, "status()")
        s.ret(7, 2, "bước, trạng thái")
    s.ret(2, 0, "phiên bản chờ duyệt")
    s.call(1, 3, "mở hàng chờ duyệt")
    s.call(3, 6, "pending()")
    s.ret(6, 3, "phiên bản chờ duyệt")
    with s.fragment("alt") as f:
        f.operand("duyệt")
        s.call(3, 6, "approve()")
        s.call(6, 7, "submit()")
        s.self_call(7, "publish()")
        s.call(7, 6, "markCurrent()")
        s.call(7, 8, "dropSupersededVectors()")
        f.operand("từ chối kèm lý do")
        s.call(1, 4, "nhập lý do")
        s.call(4, 6, "reject()")
    s.ret(6, 3, "kết quả duyệt")
    return s


def leave_analysis():
    s = Seq("SQ_PT_nghi_phep", [
        ("Nhân viên", "actor"), ("Người duyệt", "actor"), ("LeavePage", "boundary"),
        ("ApprovalsPage", "boundary"), ("LeaveRequest", "entity"), ("User", "entity"),
        ("Approval", "entity"), ("Notification", "entity")])
    s.GAP, s.GUARD = 26, 30   # a flatter diagram, so that it turns and prints its text at 4 pt
    s.call(0, 2, "mở Nghỉ phép")
    s.call(2, 4, "list()")
    s.call(2, 4, "balance()")
    s.ret(4, 2, "đơn và số dư")
    s.call(0, 2, "chọn ngày, nhập lý do")
    s.call(2, 4, "create()")
    s.self_call(4, "countWorkingDays()")
    s.self_call(4, "overlaps()")
    with s.fragment("alt") as f:
        f.operand("ngày không hợp lệ hoặc trùng đơn")
        s.ret(4, 2, "báo lỗi")
        f.operand("vượt số dư, chưa xác nhận")
        s.ret(4, 2, "hỏi xác nhận nghỉ không lương")
        f.operand("hợp lệ")
        s.call(4, 5, "approversOf()")
        s.call(4, 7, "notifyUser()")
        s.ret(4, 2, "đơn chờ duyệt")
    s.call(1, 3, "mở đơn chờ duyệt")
    s.call(3, 4, "list()")
    s.call(3, 6, "history()")
    s.call(1, 3, "duyệt hoặc từ chối, nhận xét")
    s.call(3, 4, "approve() / reject()")
    s.call(4, 5, "canDecide()")
    with s.fragment("alt") as f:
        f.operand("không có quyền hoặc đơn đã xử lý")
        s.ret(4, 3, "báo lỗi")
        f.operand("hợp lệ")
        s.call(4, 6, "record()")
        s.call(4, 7, "notifyUser()")
        s.ret(4, 3, "đơn đã duyệt hoặc bị từ chối")
    return s


ALL += [chat_analysis, upload_analysis, leave_analysis]

if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for make in ALL:
        s = make()
        (out / f"{s.name}.xml").write_text(s.xml(), encoding="utf-8")
        print("wrote", s.name)
