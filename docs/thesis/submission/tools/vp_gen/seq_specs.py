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


ALL = [login, chat, rag_kb]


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
    s.self_call(3, "calendar.workingDays(); số dư năm")
    with s.fragment("alt") as f:
        f.operand("ngày đã qua, trùng đơn, qua năm, không có ngày làm việc")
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
    s.GAP = 30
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
    with s.fragment("opt") as f:
        f.operand("kho tri thức không có cách xử lý")
        s.call(0, 1, "soát bản nháp đã che, Gửi đi")
        s.call(1, 2, "POST /{id}/external-help")
        s.call(2, 3, "askExternalAi(id, text, tried)")
        s.call(3, 4, "POST /api/v1/tickets/external-help")
        s.ret(4, 3, "câu trả lời tham khảo")
        s.self_call(3, "approvals.record(EXTERNAL_AI)")
        s.ret(3, 1, "ExternalHelp")
    s.call(0, 1, "Xử lý xong, ghi chú")
    s.call(1, 2, "PATCH /{id}/resolve")
    s.call(2, 3, "resolve(id, note)")
    s.call(3, 5, "save(RESOLVED); approvals.record(IT)")
    s.call(3, 6, "notifyUser(người gửi)")
    s.ret(3, 1, "200 OK")
    return s


def task_flow():
    # TeamWorkPage (TaskForm, TaskDrawer) -> TaskController -> TaskService; TeamScope.tell -> notification.requested
    s = Seq("SQ_giao_viec", [
        ("Quản lý", "actor"), ("Nhân viên", "actor"), ("TaskForm", "boundary"), ("TaskDrawer", "boundary"),
        ("TaskController", "control"), ("TaskService", "control"), ("WorkTaskRepository", "entity"),
        ("TeamScope", "control")])
    s.GAP = 30
    s.call(0, 2, "chọn nhân viên, nhập việc")
    s.call(2, 4, "POST /api/work/tasks")
    s.call(4, 5, "create(request)")
    with s.fragment("alt") as f:
        f.operand("không phải nhân viên mình quản lý")
        s.ret(5, 4, "403 FORBIDDEN")
        f.operand("hạn không hợp lệ")
        s.ret(5, 4, "400 BAD_REQUEST")
        f.operand("hợp lệ")
        s.call(5, 6, "save(TODO)")
        s.call(5, 7, "tell(nhân viên)")
        s.ret(5, 4, "TaskResponse")
    s.call(1, 3, "nhập tiến độ, ghi chú")
    s.call(3, 4, "PATCH /{id}/progress")
    s.call(4, 5, "progress(id, progress, note)")
    s.call(1, 3, "mô tả kết quả, Nộp")
    s.call(3, 4, "PATCH /{id}/submit")
    s.call(4, 5, "submit(id, resultNote)")
    s.call(5, 7, "tell(người giao việc)")
    s.call(0, 3, "mở việc chờ nghiệm thu")
    with s.fragment("alt") as f:
        f.operand("đạt")
        s.call(3, 4, "PATCH /{id}/accept")
        s.call(4, 5, "accept(id, note)")
        f.operand("chưa đạt, nêu lý do")
        s.call(3, 4, "PATCH /{id}/return")
        s.call(4, 5, "sendBack(id, reason)")
    s.call(5, 7, "tell(nhân viên)")
    s.ret(4, 3, "200 / 403 / 409")
    return s


def evaluation_flow():
    # EvaluationDetailPage -> EvaluationController -> EvaluationService; the figures from FigureService
    s = Seq("SQ_danh_gia", [
        ("Nhân viên", "actor"), ("Người chấm", "actor"), ("EvaluationDetailPage", "boundary"),
        ("EvaluationController", "control"), ("EvaluationService", "control"), ("EvaluationRepository", "entity"),
        ("FigureService", "control"), ("TeamScope", "control")])
    s.GAP = 30
    s.call(0, 2, "tự chấm, nhận xét")
    s.call(2, 3, "PATCH /{id}/self")
    s.call(3, 4, "assessSelf(id, request)")
    s.call(4, 5, "findById(id)")
    s.call(4, 7, "tell(người chấm)")
    s.ret(4, 2, "EvaluationDetail (REVIEW)")
    s.call(1, 2, "mở bản đánh giá")
    s.call(2, 3, "GET /api/evaluations/{id}")
    s.call(3, 4, "detail(id)")
    s.call(4, 6, "of(người, từ, đến)")
    s.ret(6, 4, "chỉ số của kỳ")
    s.ret(4, 2, "điểm tự chấm, chỉ số tham khảo")
    s.call(1, 2, "chấm 1–5, nhận xét")
    s.call(2, 3, "PATCH /{id}/review")
    s.call(3, 4, "review(id, request)")
    with s.fragment("alt") as f:
        f.operand("không phải người chấm")
        s.ret(4, 3, "403 FORBIDDEN")
        f.operand("sai bước hoặc kỳ đã đóng")
        s.ret(4, 3, "409 CONFLICT")
        f.operand("hợp lệ")
        s.self_call(4, "fill(); điểm theo trọng số; lưu chỉ số")
        s.call(4, 7, "tell(nhân viên)")
        s.ret(4, 2, "EvaluationDetail (FEEDBACK)")
    s.call(0, 2, "đồng ý / nêu lý do")
    s.call(2, 3, "PATCH /{id}/answer")
    s.call(3, 4, "answer(id, request)")
    s.ret(4, 2, "EvaluationDetail (DONE)")
    return s


ALL += [upload_part, ingest_review_part, leave_submit, leave_review, it_submit, it_handle, task_flow, evaluation_flow]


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
        ("Approval", "entity"), ("Notification", "entity"), ("PublicHoliday", "entity")])
    s.GAP, s.GUARD = 26, 30   # a flatter diagram, so that it turns and prints its text at 4 pt
    s.call(0, 2, "mở Nghỉ phép")
    s.call(2, 4, "list()")
    s.call(2, 4, "balance()")
    s.ret(4, 2, "đơn và số dư")
    s.call(0, 2, "chọn ngày, nhập lý do")
    s.call(2, 4, "create()")
    s.call(4, 8, "workingDays()")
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
