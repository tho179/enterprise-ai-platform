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
from classgen import Band, ClassDiagram, around, down, layout_bands, no_types
from code_model import ClassModel, cypher_file, java_class, py_class, py_module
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
SYSTEMS = [("fe", "frontend (React)"), ("be", "backend (Spring Boot)"), ("ai", "ai-service (FastAPI)")]
CELLS = {
    ("pres", "fe"): [("LoginPage", "page"), ("ChatPage", "page"), ("SearchPage", "page"),
                     ("DocumentsPage", "page"), ("UploadPage", "page"), ("UsersPage", "page")],
    ("api", "be"): [("AuthController", "RestController"), ("UserController", "RestController"),
                    ("DocumentController", "RestController"), ("IngestionController", "RestController"),
                    ("AiGatewayController", "RestController")],
    ("api", "ai"): [("chat", "router"), ("search", "router"), ("extract", "router"),
                    ("ingest", "router"), ("knowledge_graph", "router")],
    ("svc", "be"): [("AuthService", "Service"), ("UserService", "Service"), ("DocumentService", "Service"),
                    ("IngestionService", "Service"), ("AiGatewayService", "Service")],
    ("svc", "ai"): [("RuleBasedAgent", "agent"), ("RAGService", "service"), ("answer_policy", "module"),
                    ("pipeline", "module"), ("extract", "module"), ("consistency", "module")],
    ("data", "be"): [("*Repository (6)", "Repository"), ("AiParseClient", "Service"), ("AiIngestClient", "Service"),
                     ("AiGatewayClient", "Service"), ("AiRateLimiter", "Component"), ("PdfProcessor", "Component")],
    ("data", "ai"): [("VectorRetriever", "service"), ("EmbeddingService", "service"), ("RerankerService", "service"),
                     ("QdrantService", "service"), ("Neo4jStore", "store"), ("llm_client", "module")],
    ("store", "be"): [("PostgreSQL", "database"), ("Redis", "database"), ("Tệp PDF", "storage")],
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
            ("is", K(J("document/IngestionService"), [], [
                "process(taskId, replaceExisting)", "dropSupersededVectors(documentId, currentVersionId)",
                "newTaskId()"])),
        ), gap=70, bottom=40),
        Band("int", "Tầng tích hợp (Client gọi ai-service, xử lý PDF)", items(
            ("pp", K(J("document/PdfProcessor"), [], ["extract(file)", "locateInPage(page, content)",
                                                    "renderPdfWithHighlight(file, pageNumber, rects)"])),
            ("pc", K(J("document/AiParseClient"), ["client"], ["parse(file)"])),
            ("ac", K(J("document/AiIngestClient"), ["client"], ["ingest(document, version, chunks)",
                                                              "deleteVersionVectors(documentId, versionId)"])),
        ), gap=30),
        Band("ai", "ai-service: tầng API (FastAPI router, nhận lời gọi nội bộ)", items(
            ("ex", K(py_module("app/api/v1/extract.py"), [], ["extract_pdf(file)"])),
            ("ig", K(py_module("app/api/v1/ingest.py"), [], ["ingest_chunks(payload, embedding_service, qdrant_service)",
                                                           "delete_document_vectors(document_id, version_id, qdrant_service)"])),
        ), gap=60),
    ])
    down(cd, "dc", "ds")
    around(cd, "ds", "is", "Dependency", "@Async process()")
    down(cd, "is", "pp")
    down(cd, "is", "pc")
    down(cd, "is", "ac")
    down(cd, "pc", "ex", label="POST /api/v1/extract")
    down(cd, "ac", "ig", label="POST /api/v1/ingest")
    return cd


# ===================================================================== TK2_4
def backend_gateway(p: Project):
    cd = ClassDiagram(p, "TK2_4_lop_backend_ai_gateway")
    layout_bands(cd, [
        Band("api", "Tầng API (Controller)", items(
            ("ag", ctrl("ai/AiGatewayController", ["chat(request)", "search(request)", "health()", "audit"])),
        )),
        Band("svc", "Tầng nghiệp vụ (Service)", items(
            ("gs", K(J("ai/AiGatewayService"), ["client", "rateLimiter", "auditRepository", "currentUser"],
                     ["chat(request)", "search(request)", "status()", "recentAudit(limit)"])),
        )),
        Band("data", "Tầng truy cập dữ liệu và tích hợp", items(
            ("gc", K(J("ai/AiGatewayClient"), ["client"], ["post(path, body)", "get(path)"])),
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
                                              "resultCount", "latencyMs", "createdAt"], [])),
        ), gap=22, grid=True),
    ])
    down(cd, "ag", "gs")
    for target in ("gc", "rl", "cu", "ar"):
        down(cd, "gs", target)
    down(cd, "gc", "ai", label="HTTP + X-Internal-Token")
    down(cd, "rl", "redis", label="INCR, cửa sổ 1 phút")
    down(cd, "cu", "sc")
    down(cd, "ar", "ae")
    return cd


# ===================================================================== TK2_5
def backend_auth(p: Project):
    cd = ClassDiagram(p, "TK2_5_lop_backend_xac_thuc")
    layout_bands(cd, [
        Band("api", "Tầng API (Controller) và bộ lọc yêu cầu", items(
            ("jf", K(J("security/JwtAuthenticationFilter"), [], ["doFilterInternal(request, response, filterChain)"])),
            ("au", ctrl("auth/AuthController", ["register(request)", "login(request)"])),
            ("uc", ctrl("user/UserController", ["getAllUsers(pageable)", "createUser(request)", "updateDetails(id, request)",
                                                "resetPassword(id)", "updateRole(id, request)", "updateStatus(id, request)"])),
            ("me", ctrl("user/MeController", ["me()", "update(request)", "changePassword(request)"])),
        ), gap=26, grid=True),
        Band("svc", "Tầng nghiệp vụ (Service)", items(
            ("js", K(J("security/JwtService"), ["jwtExpiration"], ["generateToken(email, role)", "extractEmail(token)",
                                                                  "extractIssuedAt(token)", "isTokenValid(token, email)"])),
            ("as", K(J("auth/AuthService"), ["selfRegistration"], ["register(request)", "login(request)"])),
            ("us", K(J("user/UserService"), [], ["getAllUsers(pageable)", "createUser(request)", "updateDetails(id, request)",
                                               "resetPassword(id)", "updateRole(id, role)", "setActive(id, active)"])),
            ("ps", K(J("user/ProfileService"), [], ["me()", "update(request)", "changePassword(request)"])),
            ("pp", K(J("user/PasswordPolicy"), [], ["check(password)", "temporary()"])),
        ), gap=26, grid=True, bottom=60),
        Band("data", "Tầng truy cập dữ liệu", items(
            ("ur", K(J("user/UserRepository"), [], ["findByEmail(email)", "existsByEmail(email)"])),
        )),
        Band("dom", "Tầng miền (Entity) và DTO", items(
            ("lr", K(J("auth/dto/LoginRequest"), None, [], stereotype="DTO")),
            ("u", K(J("user/User"), ["id", "fullName", "email", "password", "role", "active", "position",
                                     "department", "phone", "mustChangePassword", "passwordChangedAt"], [])),
            ("ar", K(J("auth/dto/AuthResponse"), None, [], stereotype="DTO")),
        ), gap=40),
    ])
    down(cd, "jf", "js")
    down(cd, "au", "as")
    down(cd, "uc", "us")
    down(cd, "me", "ps")
    around(cd, "as", "js")                       # AuthService.login issues the token
    around(cd, "us", "pp")                       # both check passwords with PasswordPolicy
    around(cd, "ps", "pp")
    for source in ("as", "us", "ps"):
        down(cd, source, "ur")
    # The filter also reloads the user: run down the left margin, past JwtService.
    jf, ur = cd.shapes["jf"], cd.shapes["ur"]
    lane_x, top_y = jf.x + 10, ur.y - 16
    cd.link("Dependency", "jf", "ur", points=[(lane_x, jf.y + jf.h), (lane_x, top_y),
                                              (ur.x + 24, top_y), (ur.x + 24, ur.y)])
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
            ("gem", K(ClassModel("Gemini / OpenAI API"), [], [], stereotype="external", members=False)),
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
        Band("kb", "Cơ sở tri thức viết bằng Cypher (ai-service/app/knowledge_graph/cypher)", items(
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
# Analysis classes (Boundary - Control - Entity) of the three main use cases.
# Concepts only, no technology: the matrix in section 2.10 maps each one to the
# design classes above. Columns: actor | boundary | control | control | entity,
# rows 110 apart, so every link is horizontal or a shallow diagonal that stays
# clear of the captions under the icons.
COL = {"A": 20, "B": 210, "C1": 470, "C2": 740, "E": 1010, "X": 1240}
ROW = {-1: 0, 0: 110, 1: 220, 2: 330, 3: 440}


def bce_diagram(p: Project, name: str, nodes, links):
    """nodes: (key, kind, label, col, row); kind actor|boundary|control|entity."""
    cd = ClassDiagram(p, name, font=13)
    for key, kind, label, col, row in nodes:
        x, y = COL[col], ROW[row]
        if kind == "actor":
            cd.actor(key, label, x + 12, y - 4)
        else:
            cd.bce(key, kind, label, x, y)
    centre = {}
    for key, kind, _label, col, row in nodes:
        # an actor's stick figure is centred on its body, an icon on its circle
        centre[key] = (cd.shapes[key].cx(), ROW[row] + 14)
    lanes: dict[tuple[int, str], int] = {}
    for a, b in links:
        (ax, ay), (bx, by) = centre[a], centre[b]
        if ay == by:
            points = [(ax, ay), (bx, by)]
        else:
            # Captions sit under the icons: run level with the circles and turn
            # in the free strip between two columns, never through a caption.
            # Links of one source share a lane (a tree); another source in the
            # same strip gets its own lane, so no two links merge.
            gap = (ax + bx) // 2
            lane = lanes.setdefault((gap, a), sum(1 for g, _ in lanes if g == gap))
            mid = gap + (0, 22, -22, 44, -44)[lane % 5]
            points = [(ax, ay), (mid, ay), (mid, by), (bx, by)]
        cd.link("Association", a, b, points=points)
    return cd


def pt_question_answering(p: Project):
    return bce_diagram(p, "PT_1_bce_hoi_dap", [
        ("nv", "actor", "Nhân viên", "A", 1),
        ("ui", "boundary", "Màn hình hỏi đáp", "B", 1),
        ("acl", "control", "Kiểm soát quyền và tần suất", "C1", 0),
        ("ag", "control", "Điều phối hỏi đáp", "C1", 2),
        ("ret", "control", "Truy xuất bằng chứng", "C2", 1),
        ("att", "control", "Tra giá trị thuộc tính", "C2", 2),
        ("gen", "control", "Kiểm định và sinh câu trả lời", "C2", 3),
        ("user", "entity", "Người dùng và vai trò", "B", -1),
        ("log", "entity", "Nhật ký kiểm toán", "C2", -1),
        ("chunk", "entity", "Đoạn tài liệu", "E", 1),
        ("kg", "entity", "Thực thể và quan hệ", "E", 0),
        ("claim", "entity", "Dữ kiện đã giải quyết mâu thuẫn", "E", 2),
        ("rule", "entity", "Luật tác tử", "B", 3),
        ("llm_b", "boundary", "Giao tiếp mô hình ngôn ngữ", "E", 3),
        ("llm", "actor", "Mô hình ngôn ngữ", "X", 3),
    ], [
        ("nv", "ui"), ("ui", "acl"), ("ui", "ag"), ("acl", "user"), ("acl", "log"),
        ("ag", "ret"), ("ag", "att"), ("ag", "gen"), ("ag", "rule"),
        ("ret", "chunk"), ("ret", "kg"), ("att", "claim"), ("gen", "llm_b"), ("llm_b", "llm"),
    ])


def pt_ingestion(p: Project):
    return bce_diagram(p, "PT_2_bce_nap_tai_lieu", [
        ("qt", "actor", "Quản trị viên", "A", 1),
        ("ui", "boundary", "Màn hình tải tài liệu", "B", 1),
        ("chk", "control", "Kiểm tra và lưu tệp", "C1", 0),
        ("job", "control", "Điều phối nạp bất đồng bộ", "C1", 2),
        ("doc", "entity", "Tài liệu", "C2", -1),
        ("ver", "entity", "Phiên bản tài liệu", "C2", 0),
        ("task", "entity", "Nhiệm vụ nạp", "B", 3),
        ("ext", "control", "Trích xuất và chia đoạn", "C2", 1),
        ("idx", "control", "Lập chỉ mục vector", "C2", 2),
        ("kgs", "control", "Đồng bộ đồ thị tri thức", "C2", 3),
        ("chunk", "entity", "Đoạn tài liệu", "E", 1),
        ("vec", "entity", "Vector nhúng", "E", 2),
        ("kg", "entity", "Thực thể và quan hệ", "E", 3),
    ], [
        ("qt", "ui"), ("ui", "chk"), ("ui", "job"), ("chk", "doc"), ("chk", "ver"), ("job", "task"),
        ("job", "ext"), ("job", "idx"), ("job", "kgs"), ("ext", "chunk"), ("idx", "vec"), ("kgs", "kg"),
    ])


def pt_kb_admin(p: Project):
    return bce_diagram(p, "PT_3_bce_quan_tri_kb", [
        ("qt", "actor", "Quản trị viên tri thức", "A", 1),
        ("ui", "boundary", "Giao diện quản trị KB", "B", 1),
        ("build", "control", "Xây dựng KB từ nguồn", "C1", 0),
        ("infer", "control", "Suy diễn và bảo trì KB", "C1", 2),
        ("web_b", "boundary", "Giao tiếp trang web", "C2", -1),
        ("web", "actor", "Trang web nguồn", "E", -1),
        ("doc", "entity", "Tài liệu và đoạn", "C2", 0),
        ("er", "control", "Hợp nhất thực thể", "C2", 1),
        ("dup", "control", "Phát hiện trùng lặp và phiên bản", "C2", 2),
        ("conf", "control", "Giải quyết mâu thuẫn", "C2", 3),
        ("ent", "entity", "Thực thể", "E", 1),
        ("rule", "entity", "Bản thể và luật", "E", 2),
        ("claim", "entity", "Dữ kiện", "E", 3),
    ], [
        ("qt", "ui"), ("ui", "build"), ("ui", "infer"), ("build", "web_b"), ("web_b", "web"), ("build", "doc"),
        ("infer", "er"), ("infer", "dup"), ("infer", "conf"), ("er", "ent"), ("er", "rule"), ("dup", "rule"),
        ("conf", "rule"), ("conf", "claim"),
    ])


# ------------------------------------------------------------------ main
DIAGRAMS = [layered_architecture, backend_document, backend_ingestion, backend_gateway, backend_auth,
            ai_question_answering, ai_knowledge_base, pt_question_answering, pt_ingestion, pt_kb_admin]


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
