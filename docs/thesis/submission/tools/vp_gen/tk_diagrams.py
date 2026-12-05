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
from code_model import ClassModel, Member, cypher_file, java_class, py_class, py_module
from vpgen import Project

J = java_class


def K(model: ClassModel, attributes=None, operations=None, **opts):
    return model.keep(attributes, operations), opts


def items(*specs):
    """(key, (model, opts)) -> (key, model, opts)."""
    return [(key, model, opts) for key, (model, opts) in specs]


def ctrl(rel, operations):
    return K(no_types(J(rel)), [], operations)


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
    cd = ClassDiagram(p, "TK2_2_lop_backend_tai_lieu")
    layout_bands(cd, [
        Band("api", "Tầng API (Controller)", items(
            ("dc", ctrl("document/DocumentController", [
                "list(q, category, status)", "get(id)", "versions(id)", "chunks(id, q)", "setCurrent(versionId)",
                "delete(ids)", "openFile(id)", "chunkHighlightedPdf(id, chunkId)"])),
            ("ic", ctrl("document/IngestionController", ["status(taskId)"])),
        )),
        Band("svc", "Tầng nghiệp vụ (Service)", items(
            ("ds", K(J("document/DocumentService"), ["uploadDir"], [
                "list(q, category, status)", "get(id)", "versions(id)", "chunks(id, q)", "setCurrent(versionId)",
                "delete(ids)", "status(taskId)", "openCurrentPdf(documentId)", "renderChunkPdf(documentId, chunkId)"])),
        )),
        Band("repo", "Tầng truy cập dữ liệu (Spring Data JPA)", items(
            ("dr", K(J("document/DocumentRepository"), [], [], members=False)),
            ("vr", K(J("document/DocumentVersionRepository"), [], [], members=False)),
            ("cr", K(J("document/DocumentChunkRepository"), [], [], members=False)),
            ("tr", K(J("document/IngestionTaskRepository"), [], [], members=False)),
        ), gap=24, grid=True),
        Band("dom", "Tầng miền (Entity ánh xạ bảng PostgreSQL)", items(
            ("de", K(J("document/DocumentEntity"), ["id", "documentCode", "title", "category", "allowedRoles"],
                     ["allowedRoleList()"])),
            ("ve", K(J("document/DocumentVersionEntity"), ["id", "documentId", "versionNumber", "status", "current",
                                                          "fileHash", "storagePath"], [])),
            ("ce", K(J("document/DocumentChunkEntity"), ["chunkId", "versionId", "chunkIndex", "pageStart",
                                                        "pageEnd", "sectionPath", "highlightJson"], [])),
            ("te", K(J("document/IngestionTaskEntity"), ["id", "versionId", "status", "step", "message"], [])),
        ), gap=24, grid=True, bottom=64),
    ])
    down(cd, "dc", "ds")
    down(cd, "ic", "ds")
    for repo, entity in (("dr", "de"), ("vr", "ve"), ("cr", "ce"), ("tr", "te")):
        down(cd, "ds", repo)
        down(cd, repo, entity)
    around(cd, "de", "ve", "Association", "1 : 1..*")
    around(cd, "ve", "ce", "Association", "1 : 0..*")
    around(cd, "ve", "te", "Association", "1 : 0..*")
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
            ("ds", K(J("document/DocumentService"), [], [
                "upload(documentCode, title, category, allowedRoles, file)", "uploadVersion(documentId, file)",
                "retry(versionId)", "reindex(versionId)"])),
            ("iq", K(J("document/IngestionQueue"), ["held"], ["submit(task)", "sweep()"])),
            ("is", K(J("document/IngestionService"), [], [
                "process(taskId, replaceExisting)", "publish(taskId)",
                "dropSupersededVectors(documentId, currentVersionId)", "newTaskId()"])),
        ), gap=40, bottom=40),
        Band("int", "Tầng tích hợp (Client gọi ai-service, xử lý PDF)", items(
            ("pp", K(J("document/PdfProcessor"), [], ["extract(file)", "locateInPage(page, content)",
                                                    "renderPdfWithHighlight(file, pageNumber, rects)"])),
            ("pc", K(J("document/AiParseClient"), ["client"], ["parse(file)"])),
            ("ac", K(J("document/AiIngestClient"), ["client", "events"], ["ingest(document, version, chunks)",
                                                                        "deleteVersionVectors(documentId, versionId)"])),
            ("ep", K(J("messaging/EventPublisher"), [], ["publish(type, payload)"])),
        ), gap=30),
        Band("ai", "ai-service: tầng API (FastAPI router, nhận lời gọi nội bộ)", items(
            ("ex", K(py_module("app/api/v1/extract.py"), [], ["extract_pdf(file)"])),
            ("ig", K(py_module("app/api/v1/ingest.py"), [], ["ingest_chunks(payload, embedding_service, qdrant_service)",
                                                           "delete_document_vectors(document_id, version_id, qdrant_service)"])),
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
    store = py_class("app/knowledge_graph/store.py:Neo4jStore")
    layout_bands(cd, [
        Band("api", "Tầng API (FastAPI router)", items(
            ("chat", K(py_module("app/api/v1/chat.py"), [], ["get_agent()", "ask_document_question(payload, rag_service)",
                                                           "agent_rules()"])),
        )),
        Band("agent", "Tầng tác tử (chiến lược chọn theo luật AgentRule lưu trong KB)", items(
            ("ag", K(py_class("app/agent/agent.py:RuleBasedAgent"), ["rag", "retrieve", "kb_attribute"],
                     ["ask(query, retrieval_mode)"])),
        )),
        Band("tools", "Tầng nhận thức, luật và công cụ của tác tử", items(
            ("per", K(py_module("app/agent/perception.py"), [], ["perceive(question)"])),
            ("rul", K(py_module("app/agent/rules.py"), [], ["match(observation, state, store)"])),
            ("rt", K(py_class("app/agent/tools.py:RetrieveTool"), ["rag"], ["__call__(query, mode)"])),
            ("kt", K(py_class("app/agent/tools.py:KBAttributeTool"), [], ["__call__(attribute, query, allowed_roles)"])),
        ), gap=22),
        Band("rag", "Tầng truy xuất và sinh câu trả lời (RAG)", items(
            ("rag", K(py_class("app/rag_service.py:RAGService"), ["retriever", "graph_source_type"], [
                "ask", "retrieve_hits", "_fuse_hits", "_build_context_and_citations", "_verify_answer"])),
        )),
        Band("comp", "Tầng thành phần truy xuất", items(
            ("vr", K(py_class("app/retriever.py:VectorRetriever"), ["embedding", "qdrant", "reranker"], ["search"])),
            ("pol", K(py_module("app/answer_policy.py"), [], ["select_evidence"])),
            ("gsv", K(py_module("app/knowledge_graph/service.py", "graph_service"), [], [
                "graph_search", "graph_hit_from_row"])),
            ("llm", K(py_module("app/llm_client.py"), [], ["resolve_llm", "chat_completion"])),
        ), gap=20, grid=True),
        Band("data", "Tầng truy cập dữ liệu và dịch vụ bên ngoài", items(
            ("qd", K(py_class("app/qdrant_service.py:QdrantService"), ["collection_name"], ["upsert_chunks", "count"])),
            ("rr", K(py_class("app/reranker_service.py:RerankerService"), [], ["rerank"])),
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


# ======================================================================= PT_*
# Analysis classes of the three main functions: interface classes and the entity
# classes they use, with the methods assigned to the entities.


def _model(name, kind, attrs, ops):
    return ClassModel(name, kind, [Member(a) for a in attrs], [Member(o + "()", "", "public") for o in ops])


def view_entity_diagram(p: Project, name: str, rows, links, gap=36, row_gap=90):
    """Analysis class diagram of one function: interface classes (attributes
    in..., out..., sub...) on the top row, entity classes with the methods the
    function needs below them; plain boxes, no stereotype, no package.

    rows: [[(key, label, attributes, operations, x_hint), ...], ...] top to
    bottom; a box starts at x_hint or right after its left neighbour.
    links (a, b): a in a higher row than b, or a, b side by side in one row."""
    cd = ClassDiagram(p, name, font=13)
    y = 10
    for row in rows:
        x, tallest = 10, 0
        for key, label, attrs, ops, hint in row:
            model = _model(label, "", attrs, ops)
            w, h = classgen.estimate(model, "", True, 13)
            x = max(x, hint)
            cd.cls(key, model, x, y, w, h, stereotype="")
            x += w + gap
            tallest = max(tallest, h)
        y += tallest + row_gap
    for a, b, *mult in links:
        cd.link("Association", a, b)
        if mult:
            cd.p.relations[-1].mult = tuple(mult)
    return cd


def pt_question_answering(p: Project):
    return view_entity_diagram(p, "PT_1_bce_hoi_dap", [
        [("ui", "GDHoiDap", ["inCauHoi", "subGui", "outCauTraLoi", "outTrichDan", "outVetXuLy"], [], 260),
         ("src", "GDXemNguon", ["outTenTaiLieu", "outTrang", "outDoanToSang", "subDong"], [], 900)],
        [("user", "NguoiDung", ["email", "hoTen", "vaiTro", "trangThai"], ["kiemTraQuyen"], 10),
         ("ses", "PhienHoiThoai", ["tieuDe", "phamVi"], ["layLichSu", "luuTinNhan"], 0),
         ("log", "NhatKyAI", ["cauHoi", "trangThai", "doTre"], ["ghiNhatKy"], 0),
         ("rule", "LuatTacTu", ["uuTien", "dieuKien", "hanhDong"], ["chonLuat"], 0),
         ("claim", "DuKien", ["thuocTinh", "giaTri", "ngayHieuLuc", "trangThai"], ["layGiaTriHienHanh"], 0),
         ("chunk", "DoanTaiLieu", ["maDoan", "noiDung", "trang", "duongDanMuc"], ["timTheoNghia", "timTheoThucThe"], 0)],
        [("msg", "TinNhan", ["cauHoi", "cauTraLoi", "trangThai", "danhGia"], [], 200),
         ("cite", "TrichDan", ["soThuTu", "trang", "doanTrich"], [], 0),
         ("ent", "ThucThe", ["ten", "loai"], [], 760),
         ("doc", "TaiLieu", ["maTaiLieu", "tieuDe", "vaiTroDuocDoc", "nhan"], [], 0)],
    ], [
        ("ui", "src"), ("ui", "user"), ("ui", "ses"), ("ui", "log"), ("ui", "rule"), ("ui", "claim"), ("ui", "chunk"),
        ("src", "chunk"), ("user", "ses"), ("claim", "chunk"), ("ses", "msg"), ("msg", "cite"), ("chunk", "cite"),
        ("chunk", "ent"), ("chunk", "doc"),
    ])


def pt_ingestion(p: Project):
    return view_entity_diagram(p, "PT_2_bce_nap_tai_lieu", [
        [("up", "GDTaiLenTaiLieu", ["inMa", "inTieuDe", "inDanhMuc", "inVaiTroDuocDoc", "inNhan", "inTep",
                                    "subTaiLen"], [], 10),
         ("rev", "GDDuyetTaiLieu", ["outDanhSachChoDuyet", "inGhiChu", "subDuyet", "subTuChoi"], [], 0),
         ("prog", "GDTienTrinhNap", ["outBuoc", "outThongDiep", "outTrangThai", "subThuLai"], [], 0)],
        [("doc", "TaiLieu", ["maTaiLieu", "tieuDe", "danhMuc", "vaiTroDuocDoc", "nhan"],
          ["kiemTraMaTonTai", "luuTaiLieu"], 10),
         ("ver", "PhienBan", ["soPhienBan", "trangThai", "trangThaiDuyet", "maBam"],
          ["taoPhienBan", "duyet", "tuChoi", "datHienHanh"], 0),
         ("task", "NhiemVuNap", ["loai", "trangThai", "buoc", "thongDiep"], ["taoNhiemVu", "capNhatTienTrinh"], 0)],
        [("file", "TepGoc", ["tenTep", "dinhDang", "kichThuoc"], ["kiemTraDinhDang", "luuTep"], 200),
         ("chunk", "DoanTaiLieu", ["maDoan", "noiDung", "trang", "duongDanMuc"], ["chiaDoan", "nhungVaLuu"], 0)],
    ], [
        ("up", "doc"), ("up", "ver"), ("prog", "task"), ("rev", "ver"), ("doc", "ver"), ("ver", "task"),
        ("ver", "file"), ("ver", "chunk"),
    ])


def pt_kb_admin(p: Project):
    return view_entity_diagram(p, "PT_3_bce_quan_tri_kb", [
        [("ui", "GDQuanTriKB", ["inThuMucPDF", "inDanhSachLink", "subNapKB1", "subNapKB2", "subGopKB",
                                "subBaoTri", "outThongKe"], [], 10),
         ("res", "GDKetQuaBaoTri", ["outBanTrung", "outCapHopNhat", "outMauThuan", "subDuyetHopNhat"], [], 520)],
        [("kb", "CoSoTriThuc", ["maKB", "ten", "soTaiLieu"], ["napPDF", "napTrangWeb", "gopKB", "thongKe"], 10),
         ("doc", "TaiLieuKB", ["nguon", "maBam", "hienHanh", "doTinCay"], ["timBanTrung", "noiPhienBan"], 0),
         ("ent", "ThucThe", ["ten", "loai", "doTinCay"], ["hopNhatMo"], 0),
         ("claim", "DuKien", ["thuocTinh", "giaTri", "ngayHieuLuc", "trangThai"], ["giaiQuyetMauThuan"], 0),
         ("rule", "Luat", ["ma", "uuTien", "thuocTinhSoSanh", "nguong"], ["layLuat"], 0)],
        [("chunk", "DoanTaiLieu", ["noiDung", "trang", "duongDanMuc"], [], 260),
         ("con", "KhaiNiem", ["ten", "tenGoiKhac", "lop"], [], 0)],
    ], [
        ("ui", "kb"), ("ui", "doc"), ("res", "doc"), ("res", "ent"), ("res", "claim"),
        ("kb", "doc"), ("claim", "rule"), ("doc", "chunk"), ("ent", "con"), ("ent", "chunk"),
    ])


def pt_entities(p: Project):
    """Every entity class of the analysis in one picture, with multiplicities; members
    follow the data dictionary (Bảng 2.27 - 2.30), the methods are in Bảng 2.24."""
    return view_entity_diagram(p, "PT_4_lop_thuc_the", [
        [("sug", "DeXuatHoiDap", ["cauHoi", "cauTraLoi", "trangThai"], [], 10),
         ("msg", "TinNhan", ["cauHoi", "cauTraLoi", "trangThai", "danhGia"], [], 0),
         ("cite", "TrichDan", ["soThuTu", "trang", "doanTrich"], [], 0),
         ("chunk", "DoanTaiLieu", ["maDoan", "noiDung", "trang", "duongDanMuc"], [], 0),
         ("task", "NhiemVuNap", ["loai", "trangThai", "buoc"], [], 0)],
        [("ses", "PhienHoiThoai", ["tieuDe", "phamVi"], [], 200),
         ("user", "NguoiDung", ["email", "hoTen", "vaiTro", "phongBan", "trangThai"], [], 0),
         ("doc", "TaiLieu", ["maTaiLieu", "tieuDe", "vaiTroDuocDoc", "doNhayCam", "vongDoi"], [], 0),
         ("ver", "PhienBan", ["soPhienBan", "trangThai", "trangThaiDuyet", "maBam"], [], 0)],
        [("reset", "YeuCauDatLaiMatKhau", ["ghiChu", "trangThai"], [], 10),
         ("log", "NhatKyAI", ["cauHoi", "trangThai", "doTre"], [], 0),
         ("leave", "DonNghiPhep", ["tuNgay", "denNgay", "soNgay", "trangThai"], [], 0),
         ("appr", "QuyetDinh", ["loaiYeuCau", "quyetDinh", "ghiChu"], [], 0),
         ("ticket", "YeuCauIT", ["maYeuCau", "nhom", "mucUuTien", "trangThai"], [], 0),
         ("note", "ThongBao", ["tieuDe", "daDoc"], [], 0)],
    ], [
        ("msg", "sug", "1", "0..1"), ("msg", "cite", "1", "0..*"), ("chunk", "cite", "1", "0..*"),
        ("ses", "msg", "1", "0..*"), ("user", "ses", "1", "0..*"), ("user", "doc", "1", "0..*"),
        ("doc", "ver", "1", "1..*"), ("ver", "chunk", "1", "0..*"), ("ver", "task", "1", "0..*"),
        ("user", "reset", "1", "0..*"), ("user", "log", "1", "0..*"), ("user", "leave", "1", "0..*"),
        ("user", "appr", "1", "0..*"), ("user", "ticket", "1", "0..*"), ("user", "note", "1", "0..*"),
        ("leave", "appr", "1", "0..*"), ("ticket", "appr", "1", "0..*"),
    ])


def pt_login(p: Project):
    return view_entity_diagram(p, "PT_5_bce_dang_nhap", [
        [("login", "GDDangNhap", ["inEmail", "inMatKhau", "subDangNhap", "subQuenMatKhau", "outThongBaoLoi"], [], 10),
         ("change", "GDDoiMatKhau", ["inMatKhauCu", "inMatKhauMoi", "inNhapLai", "subLuu"], [], 0),
         ("forgot", "GDQuenMatKhau", ["inEmail", "inGhiChu", "subGuiYeuCau"], [], 0)],
        [("user", "NguoiDung", ["email", "matKhau", "hoTen", "vaiTro", "trangThai", "phaiDoiMatKhau",
                                "thoiDiemDoiMatKhau"],
          ["timTheoEmail", "kiemTraMatKhau", "kiemTraHoatDong", "doiMatKhau"], 10),
         ("token", "PhienDangNhap", ["maTruyCap", "vaiTro", "hetHan"], ["capMaTruyCap", "xacMinh"], 0),
         ("reset", "YeuCauDatLaiMatKhau", ["ghiChu", "trangThai", "thoiDiemYeuCau"], ["taoYeuCau"], 0)],
    ], [
        ("login", "user"), ("login", "token"), ("change", "user"), ("forgot", "reset"),
        ("user", "token", "1", "0..*"), ("user", "reset", "1", "0..*"),
    ])


def pt_leave(p: Project):
    return view_entity_diagram(p, "PT_6_bce_nghi_phep", [
        [("form", "GDTaoDonNghi", ["inNgayBatDau", "inNgayKetThuc", "inLyDo", "outSoNgayLamViec", "outSoDu",
                                   "subGui", "subHuyDon"], [], 220),
         ("review", "GDPheDuyetNghiPhep", ["outDanhSachDon", "outLichSuDon", "inGhiChu", "subDuyet", "subTuChoi"], [], 0)],
        [("note", "ThongBao", ["tieuDe", "noiDung", "daDoc"], ["guiThongBao"], 10),
         ("user", "NguoiDung", ["hoTen", "vaiTro", "quanLyTrucTiep", "trangThai"],
          ["layNguoiDuyet", "kiemTraQuyenDuyet"], 0),
         ("leave", "DonNghiPhep", ["tuNgay", "denNgay", "soNgay", "soNgayKhongLuong", "lyDo", "trangThai"],
          ["demNgayLamViec", "kiemTraTrung", "tinhSoDu", "luuDon", "duyet", "tuChoi", "huy"], 0),
         ("appr", "QuyetDinh", ["loaiYeuCau", "quyetDinh", "ghiChu", "thoiDiem"], ["ghiQuyetDinh"], 0)],
    ], [
        ("form", "leave"), ("form", "user"), ("review", "leave"), ("review", "appr"),
        ("user", "leave", "1", "0..*"), ("leave", "appr", "1", "0..*"), ("user", "note", "1", "0..*"),
    ])


def pt_it_request(p: Project):
    return view_entity_diagram(p, "PT_7_bce_yeu_cau_it", [
        [("form", "GDTaoYeuCauIT", ["inTieuDe", "inMoTa", "inTepDinhKem", "subPhanTichAI", "outDeXuatAI",
                                    "inNhom", "inMucUuTien", "subGui", "subXacNhanDong", "subMoLai"], [], 10),
         ("work", "GDXuLyYeuCauIT", ["outDanhSach", "outChiTiet", "subTiepNhan", "subGoiYXuLy", "outGoiY",
                                     "inCachXuLy", "subXuLyXong"], [], 0)],
        [("file", "TepDinhKem", ["tenTep", "kichThuoc", "loaiTep"], ["kiemTraKichThuoc", "luuTep"], 10),
         ("ticket", "YeuCauIT", ["maYeuCau", "tieuDe", "moTa", "nhom", "mucUuTien", "deXuatAI", "doTinCayAI",
                                 "trangThai", "cachXuLy"],
          ["deXuatPhanLoai", "taoMa", "luuYeuCau", "tiepNhan", "xuLyXong", "dong", "moLai"], 0),
         ("chunk", "DoanTaiLieu", ["noiDung", "trang", "duongDanMuc"], ["timCachXuLy"], 0)],
        [("appr", "QuyetDinh", ["loaiYeuCau", "quyetDinh", "ghiChu"], ["ghiQuyetDinh"], 10),
         ("user", "NguoiDung", ["hoTen", "vaiTro", "trangThai"], ["layNhomHoTroIT"], 290),
         ("note", "ThongBao", ["tieuDe", "noiDung", "daDoc"], ["guiThongBao"], 0)],
    ], [
        ("form", "ticket"), ("form", "file"), ("work", "ticket"), ("work", "chunk"),
        ("user", "ticket", "1", "0..*"), ("ticket", "file", "1", "0..1"), ("ticket", "appr", "1", "0..*"),
        ("user", "note", "1", "0..*"),
    ])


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


# ------------------------------------------------------------------ main
DIAGRAMS = [layered_architecture, pt_question_answering, pt_ingestion, pt_login, pt_leave, pt_it_request, pt_entities,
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
