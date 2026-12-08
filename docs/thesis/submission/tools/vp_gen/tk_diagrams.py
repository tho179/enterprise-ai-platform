"""Design and analysis class diagrams of Chapter 2 (section 2.10), drawn in Visual Paradigm.

    python tk_diagrams.py <out.xml> <names.txt>
    python build_tk.py                     # XML -> .vpp -> SVG -> PNG

Every attribute and operation is read from the code (code_model.py), so a
figure cannot list a method that does not exist. Only the choice of members
shown, the layer of each class and the layout are written here.

TK2_* : layered architecture and detailed design classes (with compartments)
PT_*  : analysis classes, Boundary-Control-Entity, one per main use case
"""
from __future__ import annotations

import sys

import classgen
from classgen import Band, ClassDiagram, around, down, estimate, layout_bands, no_types
from code_model import ClassModel, Member, cypher_file, java_class, java_record, py_class, py_module
from vpgen import Project

import pt_bce
import vpgen
from pathlib import Path

J = java_class


def JT(rel):
    """Detailed design: typed parameters, private and package-private methods too."""
    return java_class(rel, typed=True)


def K(model: ClassModel, attributes=None, operations=None, **opts):
    return model.keep(attributes, operations), opts


def items(*specs):
    """(key, (model, opts)) -> (key, model, opts)."""
    return [(key, model, opts) for key, (model, opts) in specs]


def ctrl(rel, operations):
    return K(no_types(JT(rel)), [], operations)


# ===================================================================== TK2_1
LAYERS = [
    ("pres", "1. Tầng trình bày"),
    ("api", "2. Tầng API"),
    ("svc", "3. Tầng nghiệp vụ"),
    ("data", "4. Tầng truy cập dữ liệu và tích hợp"),
    ("store", "5. Tầng lưu trữ"),
]
SYSTEMS = [("fe", "frontend (React)"), ("be", "api-gateway + 4 service Java (Spring Boot)"),
           ("ai", "ai-service (FastAPI)")]
CELLS = {
    ("pres", "fe"): [("LoginPage", "page"), ("ChatPage", "page"), ("SearchPage", "page"),
                     ("DocumentsPage", "page"), ("UploadPage", "page"), ("UsersPage", "page")],
    # AccountCheckController (identity-service) is drawn in TK2_5; five boxes keep the corner
    # of this cell free for the label of the call into ai-service.
    ("api", "be"): [("api-gateway", "gateway"), ("AuthController", "RestController"),
                    ("UserController", "RestController"), ("DocumentController", "RestController"),
                    ("AiGatewayController", "RestController")],
    ("api", "ai"): [("chat", "router"), ("search", "router"), ("extract", "router"),
                    ("ingest", "router"), ("knowledge_graph", "router")],
    ("svc", "be"): [("AuthService", "Service"), ("UserService", "Service"), ("DocumentService", "Service"),
                    ("IngestionQueue", "Component"), ("IngestionService", "Service"), ("AiGatewayService", "Service")],
    ("svc", "ai"): [("RuleBasedAgent", "agent"), ("RAGService", "service"), ("answer_policy", "module"),
                    ("pipeline", "module"), ("extract", "module"), ("consistency", "module")],
    ("data", "be"): [("*Repository", "Repository"), ("AiParseClient", "Service"), ("AiIngestClient", "Service"),
                     ("AiGatewayClient", "Service"), ("AiRateLimiter", "Component"), ("PdfProcessor", "Component"),
                     ("EventPublisher", "Component"), ("OutboxRelay", "Component"), ("UserDirectorySync", "Component")],
    ("data", "ai"): [("VectorRetriever", "service"), ("EmbeddingService", "service"), ("RerankerService", "service"),
                     ("QdrantService", "service"), ("Neo4jStore", "store"), ("llm_client", "module")],
    ("store", "be"): [("PostgreSQL (4 CSDL)", "database"), ("Redis", "database"), ("RabbitMQ", "broker"),
                      ("Tệp gốc", "storage")],
    ("store", "ai"): [("Qdrant", "database"), ("Neo4j (KB Cypher)", "database"), ("LLM API", "external")],
}


def layered_architecture(p: Project):
    cd = ClassDiagram(p, "TK2_1_kien_truc_phan_tang", font=13)
    per_row, box_w, box_h, gap = 3, 168, 50, 14
    cell_w = per_row * box_w + (per_row - 1) * gap + 28
    col_x = {"be": 20, "ai": 20 + cell_w + 40}
    full_w = 2 * cell_w + 40
    y = 10
    for layer, label in LAYERS:
        rows = max(-(-len(CELLS.get((layer, s), [])) // (6 if s == "fe" else per_row)) for s, _ in SYSTEMS)
        cell_h = 44 + rows * (box_h + gap) + 6
        band = cd.package(layer, label, 10, y, full_w + 20, cell_h + 60)
        for system, sys_label in SYSTEMS:
            members = CELLS.get((layer, system))
            if not members:
                continue
            x = col_x.get(system, 20)
            w = full_w if system == "fe" else cell_w
            cell = cd.package(f"{layer}_{system}", sys_label, x, y + 48, w, cell_h, parent=band)
            n = len(members)
            row_n = min(per_row if system != "fe" else 6, n)
            inner = row_n * box_w + (row_n - 1) * gap
            for i, (name, stereo) in enumerate(members):
                r, c = divmod(i, row_n)
                bx = x + (w - inner) // 2 + c * (box_w + gap)
                cd.cls(f"{layer}_{system}_{i}", ClassModel(name), bx, y + 48 + 44 + r * (box_h + gap),
                       box_w, box_h, stereotype=stereo, members=False, parent=cell)
        y += cell_h + 60 + 30
    # every layer depends only on the layer right below it
    for upper, lower in zip(LAYERS, LAYERS[1:]):
        for system in ("be", "ai"):
            if (upper[0], system) in CELLS and (lower[0], system) in CELLS:
                down(cd, f"{upper[0]}_{system}", f"{lower[0]}_{system}")
    down(cd, "pres_fe", "api_be", label="REST + JWT")
    # the only call between the services: backend clients -> ai-service API
    sa, sb = cd.shapes["data_be"], cd.shapes["api_ai"]
    conn = cd.link("Dependency", "data_be", "api_ai", "HTTP nội bộ (X-Internal-Token)",
                   points=[(sa.x + sa.w, sa.y + 20), (sa.x + sa.w + 20, sa.y + 20),
                    (sa.x + sa.w + 20, sb.y + sb.h - 20), (sb.x, sb.y + sb.h - 20)])
    conn.label_xy = (sb.x - 250, sb.y + sb.h - 44)     # in the free corner of the backend API cell
    return cd


# ===================================================================== TK2_2
def backend_document(p: Project):
    """Upload, ingest and review of a document: what the function of chapter 2 runs
    through; the ingestion pipeline itself is TK2_3."""
    cd = ClassDiagram(p, "TK2_2_lop_backend_tai_lieu")
    upload = ("upload(documentCode: String, title: String, category: String, allowedRoles: String, authority: String, "
              "domain: String, sensitivity: String, ownerEmail: String, file: MultipartFile)")
    layout_bands(cd, [
        Band("api", "Tầng API (Controller)", items(
            ("dc", ctrl("document/DocumentController", [upload, "uploadVersion", "retry"])),
            ("ic", ctrl("document/IngestionController", ["status"])),
            ("rc", ctrl("document/DocumentReviewController", ["pending", "approve", "reject"])),
        ), gap=40),
        Band("svc", "Tầng nghiệp vụ (Service)", items(
            ("ds", K(JT("document/DocumentService"), ["uploadDir", "reviewRequired"], [
                upload, "uploadVersion", "retry", "status", "normalizeCode", "store", "createTask",
                "initialReviewStatus", "requireMayAddVersion"])),
            ("rs", K(JT("document/DocumentReviewService"), ["allowSelfReview"], [
                "pending", "approve", "reject", "onVersionAwaitingReview", "requireReviewer", "pendingVersion",
                "uploadedByCurrentUser", "cleanNote", "createTask", "tellUploader"])),
        ), gap=60),
        Band("repo", "Tầng truy cập dữ liệu (Spring Data JPA)", items(
            ("dr", K(JT("document/DocumentRepository"), [], [], members=False)),
            ("vr", K(JT("document/DocumentVersionRepository"), [], [], members=False)),
            ("tr", K(JT("document/IngestionTaskRepository"), [], [], members=False)),
        ), gap=40, grid=True),
        Band("dom", "Tầng miền (Entity ánh xạ bảng PostgreSQL)", items(
            ("de", K(JT("document/DocumentEntity"), ["id", "documentCode", "title", "category", "allowedRoles",
                                                    "sensitivity", "ownerEmail", "lifecycleStatus"],
                     ["allowedRoleList"])),
            ("ve", K(JT("document/DocumentVersionEntity"), [
                "id", "documentId", "versionNumber", "status", "current", "fileHash", "storagePath", "createdById",
                "errorMessage", "reviewStatus", "reviewedBy", "reviewedAt", "reviewNote"], ["isApproved"])),
            ("te", K(JT("document/IngestionTaskEntity"), ["id", "documentId", "versionId", "kind", "status", "step",
                                                         "message"], [])),
        ), gap=40, grid=True, bottom=64),
    ])
    sh = cd.shapes
    down(cd, "dc", "ds")
    _elbow(cd, "ic", "ds", 0.5, 0.75, sh["ic"].y + sh["ic"].h + 40)   # VP draws a box ~0.85 of the estimate
    down(cd, "rc", "rs")
    # Each service runs along its own bus in the gap above the repositories; the
    # buses overlap per service, so its three dependencies read as one branching line.
    low = max(sh["ds"].y + sh["ds"].h, sh["rs"].y + sh["rs"].h)
    for repo, entity in (("dr", "de"), ("vr", "ve"), ("tr", "te")):
        _elbow(cd, "ds", repo, 0.75, 0.3, low + 44)
        _elbow(cd, "rs", repo, 0.03, 0.7, low + 22)
        down(cd, repo, entity)
    # the foreign-key field names the association; multiplicities sit on its ends
    around(cd, "de", "ve", "Association", "documentId")
    _mult(cd, "1", "1..*")
    around(cd, "ve", "te", "Association", "versionId")
    _mult(cd, "1", "0..*")
    return cd

# ===================================================================== TK2_3
def backend_ingestion(p: Project):
    cd = ClassDiagram(p, "TK2_3_lop_backend_nap_tai_lieu")
    layout_bands(cd, [
        Band("api", "Tầng API (Controller)", items(
            ("dc", ctrl("document/DocumentController", [
                "upload(documentCode, title, category, allowedRoles, file)", "uploadVersion(id, file)",
                "retry(versionId)", "reindex(versionId)"])),
        )),
        Band("svc", "Tầng nghiệp vụ (Service)", items(
            ("ds", K(JT("document/DocumentService"), [], [
                "upload(documentCode, title, category, allowedRoles, file)", "uploadVersion(documentId, file)",
                "retry(versionId)", "reindex(versionId)"])),
            ("iq", K(JT("document/IngestionQueue"), ["held"], ["submit(task)", "sweep()"])),
            ("is", K(JT("document/IngestionService"), [], [
                "process(taskId, replaceExisting)", "publish(taskId)",
                "dropSupersededVectors(documentId, currentVersionId)", "newTaskId()"])),
        ), gap=40, bottom=40),
        Band("int", "Tầng tích hợp (Client gọi ai-service, xử lý PDF)", items(
            ("pp", K(JT("document/PdfProcessor"), [], ["extract(file)", "locateInPage(page, content)",
                                                    "renderPdfWithHighlight(file, pageNumber, rects)"])),
            ("pc", K(JT("document/AiParseClient"), ["client"], ["parse(file)"])),
            ("ac", K(JT("document/AiIngestClient"), ["client", "events"], ["ingest(document, version, chunks)",
                                                                        "deleteVersionVectors(documentId, versionId)"])),
            ("ep", K(JT("messaging/EventPublisher"), [], ["publish(type, payload)"])),
        ), gap=30),
        Band("ai", "ai-service: tầng API (FastAPI router, nhận lời gọi nội bộ)", items(
            ("ex", K(py_module("app/api/v1/extract.py", typed=True), [], ["extract_pdf"])),
            ("ig", K(py_module("app/api/v1/ingest.py", typed=True), [], ["ingest_chunks", "delete_document_vectors"])),
        ), gap=60),
    ])
    down(cd, "dc", "ds")
    around(cd, "ds", "iq", "Dependency", "submit(task)")
    around(cd, "iq", "is", "Dependency")          # a worker runs process() / publish()
    down(cd, "is", "pp")
    down(cd, "is", "pc")
    down(cd, "is", "ac")
    down(cd, "pc", "ex", label="POST /api/v1/extract")
    down(cd, "ac", "ig", label="POST /api/v1/ingest")
    around(cd, "ac", "ep", "Dependency", "document.index-changed")
    return cd


# ===================================================================== TK2_4
def backend_gateway(p: Project):
    cd = ClassDiagram(p, "TK2_4_lop_backend_ai_gateway")
    layout_bands(cd, [
        Band("api", "Tầng API (Controller)", items(
            ("ag", ctrl("ai/AiGatewayController", ["chat(request)", "search(request)", "scopes()", "health()",
                                                   "monitoring(days)", "audit(limit)"])),
        )),
        Band("svc", "Tầng nghiệp vụ (Service)", items(
            ("ch", K(J("chat/ChatHistoryService"), ["gateway", "sessions", "messages", "citations"],
                     ["ask(request)", "feedback(messageId, value, note)"])),
            ("gs", K(J("ai/AiGatewayService"), ["client", "rateLimiter", "answerCache", "auditRepository", "currentUser"],
                     ["chat(request)", "search(request)", "status()", "recentAudit(limit)"])),
        ), gap=60),
        Band("data", "Tầng truy cập dữ liệu và tích hợp", items(
            ("cm", K(ClassModel("ChatMessageRepository"), [], [], stereotype="Repository", members=False)),
            ("gc", K(J("ai/AiGatewayClient"), ["client"], ["post(path, body)", "get(path)"])),
            ("ac", K(J("ai/AiAnswerCache"), [], ["get(role, request)", "put(role, request, response)", "invalidateAll()"])),
            ("rl", K(J("ai/AiRateLimiter"), ["limitPerMinute"], ["allow(userEmail)"])),
            ("cu", K(J("security/CurrentUser"), [], ["email()", "role()"])),
            ("ar", K(J("ai/AiAuditLogRepository"), [], [], members=False)),
        ), gap=22, grid=True),
        Band("dom", "Tầng miền (Entity) và dịch vụ bên ngoài", items(
            ("ai", K(py_module("app/api/v1/chat.py", "ai-service: chat"), [], ["ask_document_question(payload, rag_service)"],
                     stereotype="router")),
            ("redis", K(ClassModel("Redis"), [], [], stereotype="database", members=False)),
            ("sc", K(ClassModel("SecurityContextHolder"), [], [], stereotype="Spring Security", members=False)),
            ("ae", K(J("ai/AiAuditLogEntity"), ["userEmail", "userRole", "action", "queryText", "status", "modelUsed",
                                              "resultCount", "latencyMs", "guardrailFlags", "createdAt"], [])),
        ), gap=22, grid=True),
    ])
    down(cd, "ag", "ch")
    down(cd, "ag", "gs")
    # ChatHistoryService -> AiGatewayService is its attribute "gateway"; an arrow inside
    # the band would cross the links below AiGatewayService.
    down(cd, "ch", "cm")
    for target in ("gc", "rl", "ac", "cu", "ar"):
        down(cd, "gs", target)
    down(cd, "gc", "ai", label="HTTP + X-Internal-Token")
    down(cd, "rl", "redis", label="INCR")
    down(cd, "ac", "redis", label="GET / SET")
    down(cd, "cu", "sc")
    down(cd, "ar", "ae")
    return cd


# ===================================================================== TK2_5
def backend_auth(p: Project):
    cd = ClassDiagram(p, "TK2_5_lop_backend_xac_thuc")
    layout_bands(cd, [
        Band("api", "Tầng API (Controller) và bộ lọc yêu cầu", items(
            ("jf", K(J("security/JwtAuthenticationFilter"), [], ["doFilterInternal(request, response, chain)"])),
            ("ck", ctrl("user/AccountCheckController", ["check(token, path)"])),
            ("au", ctrl("auth/AuthController", ["register(request)", "login(request)"])),
            ("uc", ctrl("user/UserController", ["getAllUsers(pageable)", "createUser(request)", "updateDetails(id, request)",
                                                "resetPassword(id)", "updateRole(id, request)", "updateStatus(id, request)"])),
            ("me", ctrl("user/MeController", ["me()", "update(request)", "changePassword(request)"])),
        ), gap=26, grid=True),
        Band("svc", "Tầng nghiệp vụ (Service)", items(
            ("js", K(J("security/JwtService"), ["expirationMs"], ["generateToken(userId, email, fullName, role)",
                                                                 "verify(token)"])),
            ("as", K(J("auth/AuthService"), ["selfRegistration"], ["register(request)", "login(request)"])),
            ("us", K(J("user/UserService"), [], ["getAllUsers(pageable)", "createUser(request)", "updateDetails(id, request)",
                                               "resetPassword(id)", "updateRole(id, role)", "setActive(id, active)"])),
            ("ps", K(J("user/ProfileService"), [], ["me()", "update(request)", "changePassword(request)"])),
            ("pp", K(J("user/PasswordPolicy"), [], ["check(password)", "temporary()"])),
        ), gap=26, grid=True, bottom=60),
        Band("data", "Tầng truy cập dữ liệu", items(
            ("ur", K(J("user/UserRepository"), [], ["findByEmail(email)", "existsByEmail(email)", "save(user)"])),
            ("ep", K(J("messaging/EventPublisher"), [], ["publish(type, payload)"])),
        ), gap=60),
        Band("dom", "Tầng miền (Entity) và DTO", items(
            ("lr", K(J("auth/dto/LoginRequest"), None, [], stereotype="DTO")),
            ("u", K(J("user/User"), ["id", "fullName", "email", "password", "role", "active", "position",
                                     "department", "phone", "mustChangePassword", "passwordChangedAt"], [])),
            ("ar", K(J("auth/dto/AuthResponse"), None, [], stereotype="DTO")),
        ), gap=40),
    ])
    down(cd, "jf", "js")
    down(cd, "ck", "js")
    down(cd, "au", "as")
    down(cd, "uc", "us")
    down(cd, "me", "ps")
    around(cd, "as", "js")                       # AuthService.login issues the token
    around(cd, "us", "pp")                       # both check passwords with PasswordPolicy
    around(cd, "ps", "pp")
    for source in ("as", "us", "ps"):
        down(cd, source, "ur")
    # The gateway's account check reads the account; the filter itself trusts the token (ADR 0015).
    # Route it through the gap between JwtService and AuthService, so it crosses no class.
    ck, ur, js, au = cd.shapes["ck"], cd.shapes["ur"], cd.shapes["js"], cd.shapes["as"]
    gap_x = (js.x + js.w + au.x) // 2
    mid_y, top_y = ck.y + ck.h + 20, ur.y - 16
    cd.link("Dependency", "ck", "ur", points=[(ck.x + 10, ck.y + ck.h), (ck.x + 10, mid_y), (gap_x, mid_y),
                                              (gap_x, top_y), (ur.x + 24, top_y), (ur.x + 24, ur.y)])
    around(cd, "ur", "ep", "Dependency", "save() -> user.upserted")
    down(cd, "ur", "u")
    return cd


# ===================================================================== TK2_6
def ai_question_answering(p: Project):
    cd = ClassDiagram(p, "TK2_6_lop_ai_hoi_dap")
    store = py_class("app/knowledge_graph/store.py:Neo4jStore", typed=True)
    layout_bands(cd, [
        Band("api", "Tầng API (FastAPI router)", items(
            ("chat", K(py_module("app/api/v1/chat.py", typed=True), [], ["get_agent", "ask_document_question",
                                                           "agent_rules"])),
        )),
        Band("agent", "Tầng Agent (chiến lược chọn theo luật AgentRule lưu trong KB)", items(
            ("ag", K(py_class("app/agent/agent.py:RuleBasedAgent", typed=True), ["rag", "retrieve", "kb_attribute"],
                     ["ask"])),
        )),
        Band("tools", "Tầng nhận thức, luật và công cụ của Agent", items(
            ("per", K(py_module("app/agent/perception.py", typed=True), [], ["perceive"])),
            ("rul", K(py_module("app/agent/rules.py", typed=True), [], ["match"])),
            ("rt", K(py_class("app/agent/tools.py:RetrieveTool", typed=True), ["rag"], ["__call__"])),
            ("kt", K(py_class("app/agent/tools.py:KBAttributeTool", typed=True), [], ["__call__"])),
        ), gap=22),
        Band("rag", "Tầng truy xuất và sinh câu trả lời (RAG)", items(
            ("rag", K(py_class("app/rag_service.py:RAGService", typed=True), ["retriever", "graph_source_type"], [
                "ask", "retrieve_hits", "_fuse_hits", "_build_context_and_citations", "_verify_answer"])),
        )),
        Band("comp", "Tầng thành phần truy xuất", items(
            ("vr", K(py_class("app/retriever.py:VectorRetriever", typed=True), ["embedding", "qdrant", "reranker"], ["search"])),
            ("pol", K(py_module("app/answer_policy.py", typed=True), [], ["select_evidence"])),
            ("gsv", K(py_module("app/knowledge_graph/service.py", "graph_service", typed=True), [], [
                "graph_search", "graph_hit_from_row"])),
            ("llm", K(py_module("app/llm_client.py", typed=True), [], ["resolve_llm", "chat_completion"])),
        ), gap=20, grid=True),
        Band("data", "Tầng truy cập dữ liệu và dịch vụ bên ngoài", items(
            ("qd", K(py_class("app/qdrant_service.py:QdrantService", typed=True), ["collection_name"], ["upsert_chunks", "count"])),
            ("rr", K(py_class("app/reranker_service.py:RerankerService", typed=True), [], ["rerank"])),
            ("ns", K(store, ["driver"], ["graph_candidates", "expand_from_chunks", "attribute_values",
                                         "select_agent_rule"])),
            ("gem", K(ClassModel("LLM: API ngoài hoặc Ollama"), [], [], stereotype="external", members=False)),
        ), gap=20, grid=True),
    ])
    down(cd, "chat", "ag")
    for target in ("per", "rul", "rt", "kt"):
        down(cd, "ag", target)
    down(cd, "rt", "rag")
    for target in ("vr", "pol", "gsv", "llm"):
        down(cd, "rag", target)
    down(cd, "vr", "qd")
    down(cd, "pol", "rr")
    down(cd, "gsv", "ns", label="Cypher qua Bolt")
    down(cd, "llm", "gem")
    return cd


# ===================================================================== TK2_7
def ai_knowledge_base(p: Project):
    cd = ClassDiagram(p, "TK2_7_lop_ai_tri_thuc")
    store = py_class("app/knowledge_graph/store.py:Neo4jStore")
    layout_bands(cd, [
        Band("api", "Tầng API (FastAPI router quản trị KB)", items(
            ("kg", K(py_module("app/api/v1/knowledge_graph.py"), [], [
                "init_graph_schema", "load_pdf_path", "ingest_web_links", "merge_knowledge_bases", "get_kb_stats"])),
        )),
        Band("flow", "Tầng điều phối", items(
            ("pl", K(py_module("app/knowledge_graph/pipeline.py"), ["KB1", "KB2", "KB"], [
                "load_pdf_folder", "load_links", "merge", "maintain"])),
        )),
        Band("proc", "Tầng xử lý: Python chỉ đọc văn bản và đo, mọi quyết định nằm trong Cypher", items(
            ("ex", K(py_module("app/knowledge_graph/extract.py"), [], [
                "build_pdf_record", "build_link_record", "extract_entities"])),
            ("cs", K(py_module("app/knowledge_graph/consistency.py"), [], ["measure_overlaps", "extract_claims"])),
            ("ns", K(store, ["driver"], [
                "seed_knowledge", "upsert_record", "infer_duplicates", "infer_series", "infer_entity_resolution",
                "infer_claims", "query"])),
        ), gap=22),
        Band("load", "Tầng nạp tri thức và truy vấn từ tệp Cypher", items(
            ("on", K(py_module("app/knowledge_graph/ontology.py"), [], ["get", "from_files"])),
            ("cl", K(py_module("app/knowledge_graph/cypher_loader.py"), [], ["load_queries", "parse"])),
        ), gap=60),
        Band("kb", "Cơ sở tri thức viết bằng Cypher", items(
            ("c00", K(cypher_file("00_ontology.cypher"), [], ["ONTOLOGY_CONCEPTS", "ONTOLOGY_ATTRIBUTES",
                                                           "ONTOLOGY_SOURCE_TYPES"])),
            ("c08", K(cypher_file("08_rules.cypher"), [], ["RULES_CONFLICT", "RULES_ENTITY_RESOLUTION", "RULES_AGENT"])),
            ("c09", K(cypher_file("09_inference.cypher"), [], ["INFER_DUPLICATES", "INFER_SERIES",
                                                             "INFER_CONFLICTS", "SELECT_AGENT_RULE"])),
            ("c05", K(cypher_file("05_retrieval.cypher"), [], ["GRAPH_CANDIDATES", "EXPAND_REFERENCES",
                                                             "ATTRIBUTE_VALUES"])),
        ), gap=18),
    ])
    down(cd, "kg", "pl")
    for target in ("ex", "cs", "ns"):
        down(cd, "pl", target)
    down(cd, "ns", "cl", label="schema.QUERIES")
    down(cd, "ex", "on")
    for key in ("c00", "c08", "c09", "c05"):
        down(cd, "cl", key)
    return cd


# ===================================================================== TK2_8
# Detailed design of the leave function (workplace-service): typed parameters,
# private and package-private methods (the business rules), the DTO records,
# named association ends with multiplicities, constraints read from the code.
def W(rel):
    return f"workplace-service:{rel}"


def _mult(cd, a_mult, b_mult):
    """Multiplicities on both ends of the association just drawn."""
    cd.p.relations[-1].mult = (a_mult, b_mult)


def _label(conn, text, x, y):
    conn.label_xy = (x - (int(7.4 * len(text)) + 16) // 2, y - 19)


def _under(cd, a, b, af, bf, depth, label):
    """Association down from a at af of its width, along y = bottom + depth, up
    into b at bf; the Java field name labels the horizontal run (VP places end
    names from the unrouted line, so they would land beside the wrong edge)."""
    sa, sb = cd.shapes[a], cd.shapes[b]
    ax, bx = sa.x + int(sa.w * af), sb.x + int(sb.w * bf)
    y = max(sa.y + sa.h, sb.y + sb.h) + depth
    conn = cd.link("Association", a, b, label, points=[(ax, sa.y + sa.h), (ax, y), (bx, y), (bx, sb.y + sb.h)])
    _label(conn, label, (ax + bx) // 2, y)
    return conn


def _elbow(cd, a, b, af, bf, level):
    """Dependency from the bottom of a (at af) to the top of b (at bf), turning at y = level."""
    sa, sb = cd.shapes[a], cd.shapes[b]
    ax, bx = sa.x + int(sa.w * af), sb.x + int(sb.w * bf)
    pts = [(ax, sa.y + sa.h), (ax, level), (bx, level), (bx, sb.y)] if ax != bx else \
        [(ax, sa.y + sa.h), (ax, level), (bx, sb.y)]
    return cd.link("Dependency", a, b, points=pts)


def backend_leave(p: Project):
    cd = ClassDiagram(p, "TK2_8_lop_backend_nghi_phep")
    dto = lambda name: (java_record(W("leave/LeaveDtos"), name), {})  # noqa: E731
    layout_bands(cd, [
        Band("api", "Tầng API (Controller) và đối tượng truyền dữ liệu (LeaveDtos)", items(
            ("lc", K(JT(W("leave/LeaveController")), ["service"], [
                "list", "balance", "create", "approve", "reject", "cancel", "history"])),
            ("q_new", dto("CreateLeaveRequest")),
            ("q_dec", dto("DecisionRequest")),
            ("r_bal", dto("LeaveBalance")),
            ("r_leave", dto("LeaveResponse")),
        ), gap=30),
        Band("svc", "Tầng nghiệp vụ: lớp điều khiển chức năng nghỉ phép", items(
            ("ls", K(JT(W("leave/LeaveService")),
                     ["repository", "currentAccount", "notifications", "approvals", "daysPerYear", "clock"], [
                         "list", "balance", "create", "approve", "reject", "cancel", "history",
                         "decide", "mayDecide", "balanceOf", "countWorkingDays", "requirePending", "find"])),
        )),
        Band("shared", "Thành phần dùng chung của workplace-service", items(
            # dx: a corridor on the left for LeaveService -> LeaveRequestRepository
            ("ca", K(JT(W("user/CurrentAccount")), ["userRepository"], ["user"], dx=50)),
            ("ns", K(JT(W("notification/NotificationService")), ["repository", "userRepository"],
                     ["approversOf", "notifyUser"])),
            ("al", K(JT(W("approval/ApprovalLog")), ["repository", "clock"], ["record", "history"])),
        ), gap=40),
        Band("repo", "Tầng truy cập dữ liệu (Spring Data JPA)", items(
            ("lr", K(JT(W("leave/LeaveRequestRepository")), [], [
                "findByUserIdOrderByCreatedAtDesc", "findAllByOrderByCreatedAtDesc", "overlaps", "sumDays"])),
            ("ur", K(JT(W("user/UserRepository")), [], ["findByRole"])),
            ("ar", K(JT(W("approval/ApprovalRepository")), [], [], members=False)),
        ), gap=60, grid=True),
        Band("dom", "Tầng miền (Entity ánh xạ bảng PostgreSQL)", items(
            ("le", K(JT(W("leave/LeaveRequestEntity")), None, [])),
            ("us", K(JT(W("user/User")), ["id", "fullName", "email", "role", "active", "managerId",
                                          "department"], ["isActive"])),
            ("ae", K(JT(W("approval/ApprovalEntity")), None, [])),
        ), gap=60, grid=True, bottom=70),
    ])
    s = cd.shapes
    lc, ls = s["lc"], s["ls"]
    # LeaveService stands under its controller. A class diagram carries no notes: the
    # rules of the scenario are the methods named in the text (countWorkingDays, mayDecide…).
    ls.x = lc.x
    down(cd, "lc", "ls")
    ca, ns, al, lr, ur, ar = (s[k] for k in ("ca", "ns", "al", "lr", "ur", "ar"))
    # Horizontal runs lie in the 40 px gaps between the layers, one level each.
    g1 = ls.y + ls.h + 16                   # bottom of the service layer
    g2 = max(ca.y + ca.h, ns.y + ns.h, al.y + al.h) + 16
    xl, lx = ca.x - 25, lr.x + lr.w // 2
    cd.link("Dependency", "ls", "lr", points=[(ls.x + 12, ls.y + ls.h), (ls.x + 12, g1 + 8), (xl, g1 + 8),
                                              (xl, g2 + 32), (lx, g2 + 32), (lx, lr.y)])
    _elbow(cd, "ls", "ca", 0.15, 0.5, g1 + 20)
    _elbow(cd, "ls", "ns", 0.5, 0.4, g1 + 20)
    _elbow(cd, "ls", "al", 0.8, 0.3, g1 + 32)
    _elbow(cd, "ca", "ur", 0.85, 0.25, g2 + 8)
    _elbow(cd, "ns", "ur", 0.2, 0.6, g2 + 20)
    _elbow(cd, "al", "ar", 0.5, 0.5, g2 + 8)
    for repo, entity in (("lr", "le"), ("ur", "us"), ("ar", "ae")):
        down(cd, repo, entity)
    # LeaveRequestEntity.user / .approver and ApprovalEntity.actor: @ManyToOne User.
    _under(cd, "le", "us", 0.55, 0.15, 20, "user")
    _mult(cd, "0..*", "1")
    _under(cd, "le", "us", 0.85, 0.35, 48, "approver")
    _mult(cd, "0..*", "0..1")
    _under(cd, "ae", "us", 0.3, 0.8, 20, "actor")
    _mult(cd, "0..*", "1")
    return cd


# ===================================================================== TK3_*
# Design-phase entity classes: the JPA entities of each service with their Java
# types (code_model.java_class), «Entity» stereotype, one package per service.
E = {
    "user": "identity-service:user/User", "reset": "identity-service:reset/PasswordResetRequestEntity",
    "doc": "document-service:document/DocumentEntity", "ver": "document-service:document/DocumentVersionEntity",
    "chunk": "document-service:document/DocumentChunkEntity", "task": "document-service:document/IngestionTaskEntity",
    "ses": "assistant-service:chat/ChatSessionEntity", "msg": "assistant-service:chat/ChatMessageEntity",
    "cite": "assistant-service:chat/ChatCitationEntity", "sug": "assistant-service:chat/QaSuggestionEntity",
    "audit": "assistant-service:ai/AiAuditLogEntity", "wuser": "workplace-service:user/User",
    "leave": "workplace-service:leave/LeaveRequestEntity", "ticket": "workplace-service:ticket/TicketEntity",
    "appr": "workplace-service:approval/ApprovalEntity", "note": "workplace-service:notification/NotificationEntity",
    "outbox": "platform-common:messaging/OutboxEvent", "done": "platform-common:messaging/ProcessedEvent",
}
# Members shown on the whole-system picture: keys, references and the main fields.
BRIEF = {
    "user": ["id", "email", "role", "active", "managerId", "mustChangePassword"],
    "reset": ["id", "userId", "status", "requestedAt"],
    "doc": ["id", "documentCode", "title", "allowedRoles", "sensitivity", "lifecycleStatus"],
    "ver": ["id", "documentId", "versionNumber", "current", "status", "reviewStatus"],
    "chunk": ["id", "versionId", "chunkId", "pageStart", "pageEnd", "sectionPath"],
    "task": ["id", "versionId", "kind", "status", "step"],
    "ses": ["id", "userEmail", "title", "scope"],
    "msg": ["id", "sessionId", "question", "answer", "status", "feedback"],
    "cite": ["id", "messageId", "chunkId", "pages", "snippet"],
    "sug": ["id", "messageId", "status"],
    "audit": ["id", "userEmail", "action", "status", "latencyMs"],
    "wuser": ["id", "email", "role", "managerId"],
    "leave": ["id", "user", "startDate", "endDate", "totalDays", "status", "approver"],
    "ticket": ["id", "ticketCode", "requester", "assignee", "category", "priority", "status"],
    "appr": ["id", "requestType", "requestId", "actor", "decision"],
    "note": ["id", "userId", "title", "read"],
    "outbox": ["id", "eventType", "publishedAt"],
    "done": ["eventId", "processedAt"],
}
ENTITY_LINKS = [
    ("user", "reset", "1", "0..*"), ("doc", "ver", "1", "1..*"), ("ver", "chunk", "1", "0..*"),
    ("ver", "task", "1", "0..*"), ("ses", "msg", "1", "0..*"), ("msg", "cite", "1", "0..*"),
    ("msg", "sug", "1", "0..1"), ("wuser", "leave", "1", "0..*"), ("wuser", "ticket", "1", "0..*"),
    ("wuser", "appr", "1", "0..*"), ("wuser", "note", "1", "0..*"), ("leave", "appr", "1", "0..*"),
    ("ticket", "appr", "1", "0..*"),
]


def entity_view(p: Project, name, pkg_rows, links, brief=False, gap=30, row_gap=60, pad=18, title_h=50, pkg_gap=44):
    """pkg_rows: [[(package key, label, [[class key, ...], ...]), ...], ...]."""
    cd = ClassDiagram(p, name, font=13)
    models = {}
    y = 10
    for prow in pkg_rows:
        x, tallest = 10, 0
        for pkey, label, rows in prow:
            sizes = {}
            for row in rows:
                for key in row:
                    model = J(E[key])
                    models[key] = model.keep(BRIEF[key], []) if brief else model
                    sizes[key] = estimate(models[key], models[key].stereotype, True, 13)
            row_w = [sum(sizes[k][0] for k in row) + gap * (len(row) - 1) for row in rows]
            row_h = [max(sizes[k][1] for k in row) for row in rows]
            inner_w = max(row_w)
            pw, ph = inner_w + 2 * pad, title_h + sum(row_h) + row_gap * (len(rows) - 1) + pad
            pkg = cd.package(pkey, label, x, y, pw, ph)
            cy = y + title_h
            for row, rw, rh in zip(rows, row_w, row_h):
                cx = x + pad + (inner_w - rw) // 2
                for key in row:
                    w, h = sizes[key]
                    cd.cls(key, models[key], cx, cy, w, h, parent=pkg)
                    cx += w + gap
                cy += rh + row_gap
            x += pw + pkg_gap
            tallest = max(tallest, ph)
        y += tallest + pkg_gap
    for a, b, *rest in links:
        if a not in cd.shapes or b not in cd.shapes:
            continue
        if rest and rest[0] == "dep":
            cd.link("Dependency", a, b, rest[1])
            continue
        cd.link("Association", a, b)
        if rest:
            cd.p.relations[-1].mult = tuple(rest)
    return cd


COMMON = ("common", "platform-common", [["outbox"], ["done"]])


def tk_entities_system(p: Project):
    return entity_view(p, "TK3_1_lop_thuc_the_he_thong", [
        [("doc_s", "document-service", [["doc", "ver"], ["task", "chunk"]]),
         ("ast_s", "assistant-service", [["ses", "msg", "audit"], ["cite", "sug"]])],
        [("id_s", "identity-service", [["user"], ["reset"]]),
         ("wp_s", "workplace-service", [["wuser"], ["leave", "appr", "ticket", "note"]]),
         ("common", "platform-common", [["outbox"], ["done"]])],
    ], ENTITY_LINKS + [("user", "wuser", "dep", "user.upserted"), ("cite", "chunk", "dep", "chunkId")], brief=True, pkg_gap=30)


def tk_entities_identity(p: Project):
    return entity_view(p, "TK3_2_lop_thuc_the_identity", [
        [("svc", "identity-service", [["user", "reset"]]), COMMON]], ENTITY_LINKS)


def tk_entities_document(p: Project):
    return entity_view(p, "TK3_3_lop_thuc_the_document", [
        [("svc", "document-service", [["doc", "ver", "chunk"], ["task"]]), COMMON]], ENTITY_LINKS)


def tk_entities_assistant(p: Project):
    return entity_view(p, "TK3_4_lop_thuc_the_assistant", [
        [("svc", "assistant-service", [["ses", "msg", "cite"], ["sug", "audit"]]), COMMON]], ENTITY_LINKS)


def tk_entities_workplace(p: Project):
    return entity_view(p, "TK3_5_lop_thuc_the_workplace", [
        [("svc", "workplace-service", [["wuser"], ["leave", "appr", "ticket", "note"]]), COMMON]], ENTITY_LINKS)



# ------------------------------------------------------------------ package diagram
# The packages are read from the source tree at build time: one package per deployable
# unit, holding its real sub-packages (Java packages under com.tho.enterpriseai, the
# folders of frontend/src, the packages of ai-service/app; tests, mocks, styles and static
# assets are left out). Dependencies between units are listed with the code that makes
# each one; verify_diagrams.py checks every entry against that code.
PKG_ROOT = Path(__file__).resolve().parents[5]
JAVA_UNITS = ["api-gateway", "identity-service", "document-service", "assistant-service",
              "workplace-service", "platform-common"]
FRONTEND_SKIP = {"assets", "styles", "test", "mocks"}

# (dependent, supplier, label, evidence in the code)
UNIT_DEPS = [
    ("frontend", "api-gateway", "REST", "frontend/src/api/client.ts"),
    ("api-gateway", "identity-service", "REST", "api-gateway application.yml /api/auth/**; AccountCheckFilter"),
    ("api-gateway", "document-service", "REST", "api-gateway application.yml /api/documents/**"),
    ("api-gateway", "assistant-service", "REST", "api-gateway application.yml /api/ai/**"),
    ("api-gateway", "workplace-service", "REST", "api-gateway application.yml /api/leave-requests/**"),
    ("document-service", "identity-service", "AMQP user.email-changed", "DocumentOwnerEmailChanges"),
    ("assistant-service", "identity-service", "AMQP user.email-changed", "ChatOwnerEmailChanges"),
    ("assistant-service", "document-service", "AMQP document.index-changed", "AnswerCacheInvalidation"),
    ("workplace-service", "identity-service", "REST; AMQP user.upserted, notification.requested",
     "UserDirectorySync; NotificationRequests"),
    ("workplace-service", "document-service", "AMQP notification.requested", "NotificationRequests"),
    ("identity-service", "platform-common", "import", "com.tho.enterpriseai.messaging, .security"),
    ("document-service", "platform-common", "import", "com.tho.enterpriseai.messaging, .security"),
    ("assistant-service", "platform-common", "import", "com.tho.enterpriseai.messaging, .security"),
    ("workplace-service", "platform-common", "import", "com.tho.enterpriseai.config, .messaging, .security"),
    ("document-service", "ai-service", "REST", "AiParseClient, AiIngestClient"),
    ("assistant-service", "ai-service", "REST", "ai/AiGatewayClient"),
    ("workplace-service", "ai-service", "REST", "ai/AiGatewayClient"),
]


def unit_packages() -> dict[str, list[str]]:
    units = {}
    fe = PKG_ROOT / "frontend" / "src"
    units["frontend"] = sorted(d.name for d in fe.iterdir() if d.is_dir() and d.name not in FRONTEND_SKIP)
    for u in JAVA_UNITS:
        root = PKG_ROOT / "backend" / u / "src" / "main" / "java" / "com" / "tho" / "enterpriseai"
        units[u] = sorted(d.name for d in root.iterdir() if d.is_dir())
    app = PKG_ROOT / "ai-service" / "app"
    units["ai-service"] = ["app"] + sorted(d.parent.name for d in app.glob("*/__init__.py"))
    return units


def package_diagram(p: Project):
    a = pt_bce.Analysis(p, "TK2_0_bieu_do_goi")
    a.ANCHOR_SCALE = 1.0                                  # package boxes keep their size
    cd, units = a.cd, unit_packages()

    def unit(key, x, y, per_row=None):
        """A unit with its top-level packages, per_row of them on a line (all on one line by default)."""
        subs = units[key]
        per_row = per_row or len(subs)
        ws = [max(78, int(7.4 * len(n)) + 24) for n in subs]
        cols = [max(ws[i] for i in range(j, len(subs), per_row)) for j in range(min(per_row, len(subs)))]
        rows = (len(subs) + per_row - 1) // per_row
        w = max(sum(cols) + 12 * (len(cols) - 1) + 24, int(8 * len(key)) + 40)
        parent = cd.package(key, key, x, y, w, 66 + rows * 46 + (rows - 1) * 10, fill=vpgen.BLUE)
        for i, n in enumerate(subs):
            r, c = divmod(i, per_row)
            cx = x + 12 + sum(cols[:c]) + 12 * c
            cd.package(f"{key}.{n}", n, cx, y + 54 + r * 56, cols[c], 46, fill=vpgen.BLUE, parent=parent)
        return parent

    # the four services put two packages on a line, so that the figure stands upright on the page
    gap = 70
    row3 = ["identity-service", "document-service", "assistant-service", "workplace-service"]
    fe = unit("frontend", 10, 10)
    gw = unit("api-gateway", 10, fe.y + fe.h + 50)
    y3 = gw.y + gw.h + 70
    x = 10
    for k in row3:
        x = unit(k, x, y3, per_row=2).x + a.s[k].w + gap
    total = x - gap
    for k in ("frontend", "api-gateway"):                 # centre them, moving the children with the parent
        dx = 10 + (total - a.s[k].w) // 2 - a.s[k].x
        a.s[k].x += dx
        for c in a.s[k].children:
            c.x += dx
    y4 = a.bottom(*row3) + 330
    pc = unit("platform-common", 10, y4)
    ai = unit("ai-service", 10, y4)
    ai.x = total - ai.w
    for c in ai.children:
        c.x += ai.x - 10

    b3 = a.bottom(*row3)
    a.vertical("frontend", "api-gateway", kind="Dependency", name="REST")
    for i, k in enumerate(row3):
        gb = a.s["api-gateway"].y + a.s["api-gateway"].h
        a.dep("api-gateway", k, gb + 22, 0.2 + 0.2 * i, 0.5, label="REST" if i == 0 else "", label_at_end=True)
    # between the services: under row 3, shortest highest
    lanes = []
    lane = {("document-service", "identity-service"): (0.25, 0.55, 30),
            ("assistant-service", "document-service"): (0.25, 0.55, 30),
            ("assistant-service", "identity-service"): (0.4, 0.7, 64),
            ("workplace-service", "document-service"): (0.2, 0.75, 98),
            ("workplace-service", "identity-service"): (0.3, 0.85, 132)}
    for src, dst, label, _ in UNIT_DEPS:
        if (src, dst) in lane:
            af, bf, d = lane[(src, dst)]
            lanes.append(a.under(src, dst, b3 + d, af, bf, name=label, kind="Dependency"))
    # down to row 4
    downs = [(s_, d_, l_) for s_, d_, l_, _ in UNIT_DEPS if d_ in ("platform-common", "ai-service")]
    for i, (src, dst, label) in enumerate(downs):
        a.dep(src, dst, b3 + 170 + 18 * i, 0.1 + 0.12 * (i % 3), 0.12 + 0.22 * i if dst == "platform-common"
              else 0.25 + 0.2 * (i - 4), label=label, label_at_end=True)
    for c in lanes:
        free_label_spot(c, cd.d.conns)
    return cd


def free_label_spot(c, conns, h=20, pad=10):
    """Put the name of c above its horizontal run, at the place nearest the middle of the run
    where no vertical line of another connector passes through the text."""
    (x0, y), (x1, _) = c.points[1], c.points[2]
    lo, hi = min(x0, x1), max(x0, x1)
    box = int(7.4 * len(c.rel.name)) + 16             # the label box VP gets; the text is centred in it
    t = int(2.65 * len(c.rel.name)) + 2                 # half the width of the text as drawn
    crossing = [p[0] for k in conns if k is not c and k.points
                for p, q in zip(k.points, k.points[1:])
                if p[0] == q[0] and min(p[1], q[1]) <= y and max(p[1], q[1]) >= y - h]
    mid = (lo + hi) // 2
    for pad in (pad, 6, 3):                             # a smaller margin where the gap is narrow
        spots = [cx for cx in range(lo + t + pad, hi - t - pad + 1, 2)
                 if not any(cx - t - pad <= x <= cx + t + pad for x in crossing)]
        if spots:
            break
    if spots:
        c.label_xy = (min(spots, key=lambda cx: abs(cx - mid)) - box // 2 + 6, y - 19)   # VP draws it 6 px left
    else:
        print("no free spot for", c.rel.name)

# ------------------------------------------------------------------ main
# The analysis class diagrams (PT_*) are drawn by pt_bce.py: screens (boundary classes)
# and entity classes as the course method draws them, no control class.
DIAGRAMS = [layered_architecture, package_diagram, *pt_bce.DIAGRAMS,
            # detailed design of the three functions of chapter 2
            backend_document, backend_ingestion, ai_question_answering, pt_bce._all_params(backend_leave),
            tk_entities_system, tk_entities_identity, tk_entities_document, tk_entities_assistant,
            tk_entities_workplace]


def main() -> None:
    out, names = sys.argv[1], sys.argv[2]
    classgen.seed(20261122)
    p = Project()
    only = sys.argv[3] if len(sys.argv) > 3 else ""
    built = [d.d.name for d in (build(p) for build in DIAGRAMS) if d.d.name.startswith(only)]
    with open(out, "w", encoding="utf-8") as handle:
        handle.write(p.xml())
    with open(names, "w", encoding="ascii") as handle:
        handle.write("\n".join(built + built[:1] if len(built) == 1 else built) + "\n")
    print("diagrams:", ", ".join(built))


if __name__ == "__main__":
    main()
