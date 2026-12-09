"""Chapter 2 diagrams (analysis & design) as a Visual Paradigm project.

python ch2_diagrams.py -> ch2.xml, then ImportXML + ExportXML (images).
Content follows the running code: the Java services behind api-gateway (Spring Boot),
ai-service (FastAPI), each service's Flyway schema (ADR 0015).
"""
import sys

sys.path.insert(0, ".")
from vpgen import BLUE, ORANGE, WHITE, Project, Shape, new_id, q  # noqa: E402

p = Project()
UW, UH = 250, 44  # use case size


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def actor(d, el, x, y, above=False):
    w = max(80, 7 * len(el.name))
    cy = y - 20 if above else y + 72
    return d.add(Shape(el, x, y, 40, 70, caption=(x + 20 - w // 2, cy, w, 16)))


def note(d, text, x, y, w, h):
    n = p.el("NOTE", text)
    return d.add(Shape(n, x, y, w, h))


def usecase_diagram(name, title, groups, left, right, links, incl=(), ext=(), gen=(), note_text=None):
    """groups: list of columns, each a list of use case names (top to bottom)."""
    d = p.diagram(name, "UseCaseDiagram")
    col_gap, row_gap = 50, 62
    groups = [[it if isinstance(it, tuple) else (it, None) for it in col] for col in groups]
    rows = max(max((r + 1 if r is not None else i + 1) for i, (_, r) in enumerate(col)) for col in groups)
    sys_w = 40 + len(groups) * UW + (len(groups) - 1) * col_gap + 40
    sys_h = 50 + rows * row_gap
    sx, sy = 190, 10
    system = p.el("System", title)
    S = d.add(Shape(system, sx, sy, sys_w, sys_h))
    uc = {}
    for ci, col in enumerate(groups):
        offset = (rows - len(col)) * row_gap // 2
        for ri, (label, row) in enumerate(col):
            el = p.el("UseCase", label)
            ypos = sy + 40 + (int(row * row_gap) if row is not None else offset + ri * row_gap)
            uc[label] = d.add(Shape(el, sx + 40 + ci * (UW + col_gap), ypos, UW, UH), S)
    act = {}
    generals = {b for _, b in gen}
    for i, label in enumerate(left):
        el = p.el("Actor", label)
        y = sy + (i + 0.5) * sys_h / len(left) - 35
        act[label] = actor(d, el, 60, int(y))
    for i, label in enumerate(right):
        el = p.el("Actor", label)
        y = sy + (i + 0.5) * sys_h / len(right) - 35
        act[label] = actor(d, el, sx + sys_w + 90, int(y))
    for a, u in links:
        d.connect(p.rel("Association", act[a].el, uc[u].el), act[a], uc[u])
    for a, b in incl:
        d.connect(p.rel("Include", uc[a].el, uc[b].el, "«include»"), uc[a], uc[b])
    for a, b in ext:  # a extends b; VP puts the arrow head on the model's "from" end
        d.connect(p.rel("Extend", uc[b].el, uc[a].el, "«extend»"), uc[b], uc[a])
    # child -> parent; fix_vp_svg draws the hollow triangle at the parent
    for child, parent in gen:
        d.connect(p.rel("Generalization", act[child].el, act[parent].el), act[child], act[parent])
    if note_text:
        note(d, note_text, sx, sy + sys_h + 14, sys_w, 40)
    return d


def sequence(name, lifelines, messages, note_text=None, gap=40, width=150, step=170):
    d = p.diagram(name, "InteractionDiagram")
    height = 70 + gap * len(messages) + 20
    shapes = []
    for i, label in enumerate(lifelines):
        el = p.el("InteractionLifeLine", label)
        shapes.append(d.add(Shape(el, 10 + i * step, 10, width, height)))
    for k, (a, b, text) in enumerate(messages):
        y = 75 + k * gap
        xa, xb = shapes[a].cx(), shapes[b].cx()
        rel = p.rel("Message", shapes[a].el, shapes[b].el, text)
        if a == b:
            pts = [(xa, y - 8), (xa + 30, y - 8), (xa + 30, y + 8), (xa, y + 8)]
            d.connect(rel, shapes[a], shapes[b], points=pts, label_xy=(xa + 36, y - 6))
            continue
        lx = min(xa, xb) + 12
        d.connect(rel, shapes[a], shapes[b], points=[(xa, y), (xb, y)], label_xy=(lx, y - 17))
    if note_text:
        note(d, note_text, 10, height + 20, min(len(lifelines) * step - 20, 900), 40)
    return d


# ---------------------------------------------------------------------------
# H2.1 Microservice architecture
# ---------------------------------------------------------------------------
d = p.diagram("H2_1_kien_truc_microservice", "ComponentDiagram")
C = {}


def comp(key, label, x, y, w=260, h=64):
    C[key] = d.add(Shape(p.el("Component", label), x, y, w, h))


# Microservice split (ADR 0015). Each Java service sits above its own database (database
# per service), with the database box on the right of its column so the calls to
# ai-service and to the file store run down the free left part; RabbitMQ is on the top
# row, Redis beside assistant-service. Every link runs through a gap between boxes.
comp("browser", "Trình duyệt (người dùng)", 20, 8)
comp("fe", "frontend: React SPA + Nginx (:3000)", 420, 8)
comp("gw", "api-gateway: Spring Cloud Gateway (:8080)", 860, 8, 300)
comp("mq", "RabbitMQ (enterprise.events)", 1500, 8)
for key, label, x in (("id", "identity-service (:8081)", 20), ("doc", "document-service (:8082)", 420),
                      ("wp", "workplace-service (:8084)", 860), ("as", "assistant-service (:8083)", 1260)):
    comp(key, label, x, 228)
comp("redis", "Redis 7 (rate limit, bộ đệm)", 1660, 228)
for key, label, x in (("idb", "PostgreSQL: identity_db", 20), ("ddb", "PostgreSQL: document_db", 420),
                      ("wdb", "PostgreSQL: workplace_db", 860), ("adb", "PostgreSQL: assistant_db", 1260)):
    comp(key, label, x + 80, 448, 180)
comp("files", "Kho tệp gốc (volume uploads)", 420, 668)
comp("wfiles", "Tệp đính kèm (volume workplace_uploads)", 1300, 668, 300)
comp("ai", "ai-service: FastAPI (:8001)", 860, 668)
comp("qdrant", "Qdrant (vector 384 chiều)", 420, 888)
comp("model", "Mô hình nhúng + reranker", 860, 888)
comp("neo4j", "Neo4j 5 (đồ thị tri thức)", 1260, 888)
comp("llm", "LLM: API ngoài hoặc Ollama", 1660, 888)


def dep(a, b, label, pts, lxy=None):
    d.connect(p.rel("Dependency", C[a].el, C[b].el, label), C[a], C[b], points=pts, label_xy=lxy)


dep("browser", "fe", "HTTPS", [(280, 40), (420, 40)], (318, 14))
dep("fe", "gw", "/api, /ws", [(680, 40), (860, 40)], (724, 14))
dep("gw", "id", "/api/auth, /api/users, /api/me", [(880, 72), (150, 228)], (330, 150))
dep("gw", "doc", "/api/documents", [(950, 72), (560, 228)], (640, 104))
dep("gw", "wp", "/api/leave-requests, /api/it-requests, /ws", [(1010, 72), (1010, 228)], (1018, 122))
dep("gw", "as", "/api/ai, /api/chat", [(1120, 72), (1390, 228)], (1268, 104))
dep("id", "mq", "user.upserted, user.email-changed, notification.requested", [(260, 228), (1500, 56)], (400, 182))
dep("doc", "mq", "document.index-changed, notification.requested", [(660, 228), (1500, 66)], (1150, 152))
dep("mq", "wp", "user.upserted, notification.requested", [(1520, 72), (1110, 228)], (1150, 196))
dep("mq", "as", "document.index-changed, user.email-changed", [(1640, 72), (1500, 228)], (1590, 120))
dep("as", "redis", "INCR, bộ đệm", [(1520, 260), (1660, 260)], (1546, 234))
for svc, db in (("id", "idb"), ("doc", "ddb"), ("wp", "wdb"), ("as", "adb")):
    x = C[db].x + 90
    dep(svc, db, "JDBC", [(x, 292), (x, 448)], (x + 6, 360))
dep("doc", "files", "đọc/ghi tệp", [(440, 292), (440, 668)], (446, 560))
dep("wp", "wfiles", "đọc/ghi tệp đính kèm", [(1110, 292), (1110, 330), (1380, 620), (1380, 668)], (1250, 600))
dep("wp", "id", "/internal/users", [(910, 292), (910, 320), (250, 320), (250, 292)], (270, 324))
dep("mq", "doc", "user.email-changed", [(1540, 72), (1540, 92), (640, 205), (640, 228)], (700, 210))
dep("doc", "ai", "/api/v1/extract, /ingest", [(660, 292), (880, 668)], (620, 590))
dep("wp", "ai", "/api/v1/tickets/*", [(880, 292), (900, 668)], (760, 410))
dep("as", "ai", "/api/v1/chat/ask, /search", [(1290, 292), (1110, 668)], (1180, 590))
dep("ai", "qdrant", "gRPC/HTTP", [(880, 732), (600, 888)], (640, 790))
dep("ai", "model", "nạp trong tiến trình", [(990, 732), (990, 888)], (996, 800))
dep("ai", "neo4j", "Bolt + Cypher", [(1100, 732), (1360, 888)], (1236, 790))
dep("ai", "llm", "HTTP", [(1120, 716), (1760, 888)], (1560, 812))

# ---------------------------------------------------------------------------
# H2.2 Functional decomposition
# ---------------------------------------------------------------------------
d = p.diagram("H2_2_phan_ra_chuc_nang", "ClassDiagram")
modules = [
    ("M1. Xác thực và người dùng", ["Đăng nhập", "Hồ sơ, đổi mật khẩu", "Quên mật khẩu (gửi yêu cầu)", "Xem danh sách người dùng", "Tạo tài khoản", "Sửa thông tin, vai trò", "Khóa, đặt lại mật khẩu", "Gán quản lý trực tiếp"]),
    ("M2. Quản lý tài liệu", ["Xem và lọc tài liệu", "Xem chi tiết, phiên bản", "Xem đoạn trích", "Xem tệp gốc", "Tải lên tài liệu", "Tải phiên bản mới", "Đặt phiên bản hiện hành", "Xóa tài liệu", "Gắn nhãn tài liệu", "Duyệt / từ chối phiên bản", "Ngừng hiệu lực / khôi phục"]),
    ("M3. Nạp và xử lý tài liệu", ["Trích xuất đa định dạng, OCR", "Phân đoạn theo cấu trúc", "Nhúng, ghi Qdrant, Neo4j", "Theo dõi tiến trình", "Thử lại bản lỗi", "Nạp lại bản hiện hành"]),
    ("M4. Hỏi đáp và tìm kiếm", ["Hỏi đáp có trích dẫn", "Tìm kiếm ngữ nghĩa", "Xem trích dẫn trên PDF", "Xem vết xử lý Agent", "Ưu tiên quy định nội bộ", "Lịch sử, đánh giá câu trả lời", "Trả lời lặp lại từ bộ đệm"]),
    ("M5. Giám sát và tri thức", ["Xem nhật ký truy vấn AI", "Kiểm tra trạng thái AI", "Quản trị KB đồ thị", "Đánh giá truy xuất", "Giám sát AI", "Duyệt đề xuất câu hỏi"]),
    # workplace-service: leave, IT requests, notifications, reports
    ("M6. Nghiệp vụ văn phòng", ["Gửi đơn nghỉ phép", "Xem số dư, hủy đơn", "Duyệt / từ chối đơn nghỉ", "Gửi yêu cầu IT, AI phân loại", "Tiếp nhận, phân loại lại", "Gợi ý xử lý từ kho tri thức", "Xử lý xong, đóng, mở lại", "Thông báo thời gian thực", "Thống kê đội ngũ"]),
]
root = d.add(Shape(p.el("Class", "Hệ thống EAKWP"), 577, 10, 260, 44))
mw, gap = 210, 24
for i, (mname, funcs) in enumerate(modules):
    mx = 10 + i * (mw + gap)
    m = d.add(Shape(p.el("Class", mname), mx, 100, mw, 44))
    d.connect(p.rel("Association", root.el, m.el), root, m,
              points=[(root.cx(), 54), (root.cx(), 77), (m.cx(), 77), (m.cx(), 100)])
    spine = mx + 14
    for j, f in enumerate(funcs):
        fy = 170 + j * 50
        fs = d.add(Shape(p.el("Class", f), mx + 34, fy, mw - 34, 36))
        d.connect(p.rel("Association", m.el, fs.el), m, fs,
                  points=[(spine, 144), (spine, fy + 18), (mx + 34, fy + 18)])

# ---------------------------------------------------------------------------
# H2.3 Overall use case
# ---------------------------------------------------------------------------
d = p.diagram("H2_3_use_case_tong_quan", "UseCaseDiagram")
system = p.el("System", "Hệ thống EAKWP")
labels = ["Đăng nhập", "Tra cứu tài liệu, xem PDF", "Hỏi đáp có trích dẫn", "Tìm kiếm ngữ nghĩa",
          "Gửi đơn nghỉ phép, yêu cầu IT",
          "Xử lý yêu cầu IT",
          "Duyệt đơn nghỉ của đội ngũ", "Tải lên tài liệu", "Duyệt câu hỏi đề xuất",
          "Duyệt tài liệu, gắn nhãn, hiệu lực", "Quản lý người dùng, gán quản lý", "Quản lý tài liệu và phiên bản",
          "Nạp và xử lý tài liệu", "Giám sát truy vấn AI", "Quản trị cơ sở tri thức đồ thị"]
GROUP_GAP = {5: 20, 6: 40, 9: 60}   # a little air between the use cases of each actor
S = d.add(Shape(system, 260, 10, 380, 40 + len(labels) * 60 + 80))
U = {}
extra = 0
for i, label in enumerate(labels):
    extra = max([g for k, g in GROUP_GAP.items() if i >= k], default=0)
    U[label] = d.add(Shape(p.el("UseCase", label), 320, 40 + i * 60 + extra, 260, UH), S)
A = {}
A["user"] = actor(d, p.el("Actor", "Người dùng"), 80, 110)
# Hỗ trợ IT is an employee: left, beside the Quản lý -> Người dùng line, with its own
# generalization to Người dùng.
A["it"] = actor(d, p.el("Actor", "Hỗ trợ IT"), 170, 300)
A["manager"] = actor(d, p.el("Actor", "Quản lý"), 80, 450)
A["admin"] = actor(d, p.el("Actor", "Quản trị viên"), 80, 720)
A["ai"] = actor(d, p.el("Actor", "Dịch vụ AI"), 760, 420)
A["llm"] = actor(d, p.el("Actor", "Mô hình ngôn ngữ (LLM)"), 760, 120)
for child, parent in [("manager", "user"), ("it", "user"), ("admin", "manager")]:
    d.connect(p.rel("Generalization", A[child].el, A[parent].el), A[child], A[parent])
for a, u in [
    ("user", "Đăng nhập"), ("user", "Tra cứu tài liệu, xem PDF"), ("user", "Hỏi đáp có trích dẫn"),
    ("user", "Tìm kiếm ngữ nghĩa"), ("user", "Gửi đơn nghỉ phép, yêu cầu IT"),
    ("it", "Xử lý yêu cầu IT"),
    ("manager", "Duyệt đơn nghỉ của đội ngũ"), ("manager", "Tải lên tài liệu"), ("manager", "Duyệt câu hỏi đề xuất"),
    ("admin", "Duyệt tài liệu, gắn nhãn, hiệu lực"), ("admin", "Quản lý người dùng, gán quản lý"),
    ("admin", "Quản lý tài liệu và phiên bản"), ("admin", "Nạp và xử lý tài liệu"), ("admin", "Giám sát truy vấn AI"),
    ("admin", "Quản trị cơ sở tri thức đồ thị"),
    ("ai", "Nạp và xử lý tài liệu"), ("ai", "Hỏi đáp có trích dẫn"), ("ai", "Tìm kiếm ngữ nghĩa"),
    ("ai", "Gửi đơn nghỉ phép, yêu cầu IT"), ("ai", "Xử lý yêu cầu IT"),
    ("ai", "Quản trị cơ sở tri thức đồ thị"), ("llm", "Hỏi đáp có trích dẫn"),
]:
    d.connect(p.rel("Association", A[a].el, U[u].el), A[a], U[u])

# ---------------------------------------------------------------------------
# H2.4 - H2.8 Use cases per module
# ---------------------------------------------------------------------------
usecase_diagram(
    "H2_4_uc_xac_thuc_nguoi_dung", "M1. Xác thực và quản lý người dùng",
    # No self-registration (ADR 0012): the administrator gives accounts with a temporary password.
    [["Đăng nhập", "Đổi mật khẩu", "Quên mật khẩu (gửi yêu cầu)", "Xem, sửa hồ sơ cá nhân", "Quản lý tài khoản"],
     ["Tạo tài khoản", "Sửa thông tin, đổi vai trò", "Gán quản lý trực tiếp", "Đặt lại mật khẩu", "Khóa / mở khóa tài khoản"]],
    ["Người dùng", "Quản trị viên"], [],
    [("Người dùng", "Đăng nhập"), ("Người dùng", "Xem, sửa hồ sơ cá nhân"), ("Quản trị viên", "Quản lý tài khoản")],
    ext=[("Đổi mật khẩu", "Đăng nhập"), ("Quên mật khẩu (gửi yêu cầu)", "Đăng nhập"),
         ("Tạo tài khoản", "Quản lý tài khoản"),
         ("Sửa thông tin, đổi vai trò", "Quản lý tài khoản"), ("Gán quản lý trực tiếp", "Quản lý tài khoản"),
         ("Đặt lại mật khẩu", "Quản lý tài khoản"),
         ("Khóa / mở khóa tài khoản", "Quản lý tài khoản")],
    gen=[("Quản trị viên", "Người dùng")],
)
usecase_diagram(
    "H2_5_uc_quan_ly_tai_lieu", "M2. Quản lý tài liệu",
    [["Xem danh sách tài liệu", "Xem chi tiết và phiên bản", "Quản lý tài liệu"],
     ["Lọc theo danh mục, trạng thái", "Xem đoạn trích", "Xem tệp gốc", "Tải lên tài liệu mới",
      "Tải lên phiên bản mới", "Đặt phiên bản hiện hành", "Xóa tài liệu"]],
    ["Người dùng", "Quản lý", "Quản trị viên"], ["Dịch vụ AI"],
    [("Người dùng", "Xem danh sách tài liệu"), ("Quản trị viên", "Quản lý tài liệu"),
     ("Quản lý", "Tải lên tài liệu mới"), ("Quản lý", "Tải lên phiên bản mới"),
     ("Dịch vụ AI", "Tải lên tài liệu mới"), ("Dịch vụ AI", "Tải lên phiên bản mới"), ("Dịch vụ AI", "Xóa tài liệu")],
    ext=[("Lọc theo danh mục, trạng thái", "Xem danh sách tài liệu"),
         ("Xem chi tiết và phiên bản", "Xem danh sách tài liệu"),
         ("Xem đoạn trích", "Xem chi tiết và phiên bản"), ("Xem tệp gốc", "Xem chi tiết và phiên bản"),
         ("Tải lên tài liệu mới", "Quản lý tài liệu"), ("Tải lên phiên bản mới", "Quản lý tài liệu"),
         ("Đặt phiên bản hiện hành", "Quản lý tài liệu"), ("Xóa tài liệu", "Quản lý tài liệu")],
    gen=[("Quản lý", "Người dùng"), ("Quản trị viên", "Quản lý")],
    note_text="Quản lý tải lên tài liệu mới và phiên bản mới của tài liệu mình phụ trách; bản tải lên chờ quản trị viên duyệt.",
)
# Governance of documents (ADR 0003, 0013): review, labels, retire / restore.
usecase_diagram(
    "H2_5b_uc_quan_tri_tai_lieu", "M2. Quản trị tài liệu: duyệt, nhãn, hiệu lực",
    [["Nhận kết quả duyệt bản mình tải lên", "Xem phiên bản chờ duyệt", "Gắn nhãn tài liệu", "Ngừng hiệu lực / khôi phục"],
     ["Duyệt / từ chối phiên bản", "Tự duyệt bản mình tải lên"]],
    ["Quản lý", "Quản trị viên"], ["Dịch vụ AI"],
    [("Quản lý", "Nhận kết quả duyệt bản mình tải lên"), ("Quản trị viên", "Xem phiên bản chờ duyệt"),
     ("Quản trị viên", "Gắn nhãn tài liệu"),
     ("Quản trị viên", "Ngừng hiệu lực / khôi phục"), ("Dịch vụ AI", "Duyệt / từ chối phiên bản"),
     ("Dịch vụ AI", "Gắn nhãn tài liệu"), ("Dịch vụ AI", "Ngừng hiệu lực / khôi phục")],
    ext=[("Duyệt / từ chối phiên bản", "Xem phiên bản chờ duyệt"),
         ("Tự duyệt bản mình tải lên", "Duyệt / từ chối phiên bản")],
    note_text="Chỉ quản trị viên duyệt; bản do quản lý tải lên luôn chờ quản trị viên.",
)
usecase_diagram(
    "H2_6_uc_nap_tai_lieu", "M3. Nạp và xử lý tài liệu",
    [[("Theo dõi tiến trình nạp", 0), ("Thử lại phiên bản lỗi", 1.2), ("Nạp lại phiên bản hiện hành", 2.6)],
     [("Nạp tài liệu (5 bước)", 1.9)],
     [("Trích xuất đa định dạng, OCR", 0), ("Phân đoạn theo Chương/Điều", 1.2), ("Tạo embedding, ghi Qdrant", 2.4), ("Ghi nút vào đồ thị Neo4j", 3.6)]],
    ["Quản trị viên"], ["Dịch vụ AI"],
    [("Quản trị viên", "Theo dõi tiến trình nạp"), ("Quản trị viên", "Thử lại phiên bản lỗi"),
     ("Quản trị viên", "Nạp lại phiên bản hiện hành"),
     ("Dịch vụ AI", "Trích xuất đa định dạng, OCR"), ("Dịch vụ AI", "Phân đoạn theo Chương/Điều"),
     ("Dịch vụ AI", "Tạo embedding, ghi Qdrant"), ("Dịch vụ AI", "Ghi nút vào đồ thị Neo4j")],
    incl=[("Nạp tài liệu (5 bước)", "Trích xuất đa định dạng, OCR"), ("Nạp tài liệu (5 bước)", "Phân đoạn theo Chương/Điều"),
          ("Nạp tài liệu (5 bước)", "Tạo embedding, ghi Qdrant"),
          ("Thử lại phiên bản lỗi", "Nạp tài liệu (5 bước)"), ("Nạp lại phiên bản hiện hành", "Nạp tài liệu (5 bước)")],
    ext=[("Ghi nút vào đồ thị Neo4j", "Tạo embedding, ghi Qdrant")],
)
usecase_diagram(
    "H2_7_uc_hoi_dap_tim_kiem", "M4. Hỏi đáp và tìm kiếm",
    [[("Xem trích dẫn trên tệp gốc", 0), ("Hỏi đáp có trích dẫn", 1.5), ("Xem vết xử lý Agent", 3),
      ("Tìm kiếm ngữ nghĩa", 4.5), ("Xem lịch sử hội thoại", 5.75), ("Đánh giá câu trả lời", 7)],
     [("Sinh câu trả lời bằng LLM", 0)]],
    ["Người dùng", "Quản trị viên"], ["Mô hình ngôn ngữ (LLM)", "Dịch vụ AI"],
    [("Người dùng", "Hỏi đáp có trích dẫn"), ("Người dùng", "Tìm kiếm ngữ nghĩa"),
     ("Người dùng", "Xem lịch sử hội thoại"), ("Quản trị viên", "Xem vết xử lý Agent"),
     ("Dịch vụ AI", "Hỏi đáp có trích dẫn"), ("Dịch vụ AI", "Tìm kiếm ngữ nghĩa"),
     ("Mô hình ngôn ngữ (LLM)", "Sinh câu trả lời bằng LLM")],
    ext=[("Xem trích dẫn trên tệp gốc", "Hỏi đáp có trích dẫn"), ("Xem vết xử lý Agent", "Hỏi đáp có trích dẫn"),
         ("Sinh câu trả lời bằng LLM", "Hỏi đáp có trích dẫn"),
         ("Đánh giá câu trả lời", "Xem lịch sử hội thoại")],
    gen=[("Quản trị viên", "Người dùng")],
)
usecase_diagram(
    "H2_8_uc_giam_sat_tri_thuc", "M5. Giám sát và quản trị tri thức",
    [["Kiểm tra trạng thái dịch vụ AI", "Xem nhật ký truy vấn AI", "Quản trị KB đồ thị", "Đánh giá cấu hình truy xuất",
      "Giám sát AI: từ chối, độ trễ, cảnh báo", "Duyệt đề xuất câu hỏi kiểm thử"],
     ["Nạp PDF vào KB1", "Nạp link vào KB2", "Gộp KB1 + KB2", "Bảo trì: trùng lặp, mâu thuẫn"]],
    ["Người dùng", "Quản lý", "Quản trị viên"], ["Dịch vụ AI"],
    [("Người dùng", "Kiểm tra trạng thái dịch vụ AI"), ("Quản trị viên", "Xem nhật ký truy vấn AI"),
     ("Quản trị viên", "Giám sát AI: từ chối, độ trễ, cảnh báo"),
     ("Quản lý", "Duyệt đề xuất câu hỏi kiểm thử"),
     ("Quản trị viên", "Quản trị KB đồ thị"), ("Quản trị viên", "Đánh giá cấu hình truy xuất"),
     ("Dịch vụ AI", "Nạp PDF vào KB1"), ("Dịch vụ AI", "Nạp link vào KB2"),
     ("Dịch vụ AI", "Gộp KB1 + KB2"), ("Dịch vụ AI", "Bảo trì: trùng lặp, mâu thuẫn")],
    ext=[("Nạp PDF vào KB1", "Quản trị KB đồ thị"), ("Nạp link vào KB2", "Quản trị KB đồ thị"),
         ("Gộp KB1 + KB2", "Quản trị KB đồ thị"), ("Bảo trì: trùng lặp, mâu thuẫn", "Quản trị KB đồ thị")],
    gen=[("Quản lý", "Người dùng"), ("Quản trị viên", "Quản lý")],
)
# M6 (workplace-service): leave with the direct manager deciding, the administrators
# for someone without one; IT requests with an AI category, KB handling steps.
# Hỗ trợ IT is an employee and inherits from Người dùng (final layout: fix_vp_svg.LAYOUTS).
usecase_diagram(
    "H2_8b_uc_van_phong", "M6. Nghiệp vụ văn phòng",
    [["Gửi đơn nghỉ phép", "Xem số dư, hủy đơn chờ duyệt", "Duyệt / từ chối đơn nghỉ", "Xem thống kê đội ngũ",
      "Nhận thông báo"],
     ["Gửi yêu cầu IT", "AI đề xuất nhóm, mức ưu tiên", "Đóng / mở lại yêu cầu", "Tiếp nhận, phân loại lại",
      "Gợi ý xử lý từ kho tri thức", "Xử lý xong yêu cầu"]],
    ["Người dùng", "Hỗ trợ IT", "Quản lý", "Quản trị viên"], ["Dịch vụ AI"],
    [("Người dùng", "Gửi đơn nghỉ phép"), ("Người dùng", "Xem số dư, hủy đơn chờ duyệt"),
     ("Người dùng", "Gửi yêu cầu IT"), ("Người dùng", "Đóng / mở lại yêu cầu"), ("Người dùng", "Nhận thông báo"),
     ("Quản lý", "Duyệt / từ chối đơn nghỉ"), ("Quản lý", "Xem thống kê đội ngũ"),
     ("Hỗ trợ IT", "Tiếp nhận, phân loại lại"), ("Hỗ trợ IT", "Xử lý xong yêu cầu"),
     ("Dịch vụ AI", "AI đề xuất nhóm, mức ưu tiên"), ("Dịch vụ AI", "Gợi ý xử lý từ kho tri thức")],
    ext=[("AI đề xuất nhóm, mức ưu tiên", "Gửi yêu cầu IT"),
         ("Gợi ý xử lý từ kho tri thức", "Tiếp nhận, phân loại lại")],
    gen=[("Quản lý", "Người dùng"), ("Hỗ trợ IT", "Người dùng"), ("Quản trị viên", "Quản lý")],
    note_text="Đơn nghỉ do quản lý trực tiếp duyệt; người chưa có quản lý (hoặc quản lý bị khóa) do quản trị viên duyệt.",
)

# ---------------------------------------------------------------------------
# Detailed use cases of each main function, beside its scenario (Bảng 2.4 - 2.6,
# Bảng A.3, A.4): the use cases of the module diagrams that the function covers.
# ---------------------------------------------------------------------------
usecase_diagram(
    "UC_hoi_dap", "Hỏi đáp có trích dẫn",
    [[("Xem trích dẫn trên tệp gốc", 0), ("Hỏi đáp có trích dẫn", 1.25), ("Xem vết xử lý Agent", 2.5)],
     [("Sinh câu trả lời bằng LLM", 0)]],
    ["Người dùng", "Quản trị viên"], ["Mô hình ngôn ngữ (LLM)", "Dịch vụ AI"],
    [("Người dùng", "Hỏi đáp có trích dẫn"), ("Quản trị viên", "Xem vết xử lý Agent"),
     ("Dịch vụ AI", "Hỏi đáp có trích dẫn"), ("Mô hình ngôn ngữ (LLM)", "Sinh câu trả lời bằng LLM")],
    ext=[("Xem trích dẫn trên tệp gốc", "Hỏi đáp có trích dẫn"), ("Xem vết xử lý Agent", "Hỏi đáp có trích dẫn"),
         ("Sinh câu trả lời bằng LLM", "Hỏi đáp có trích dẫn")],
    gen=[("Quản trị viên", "Người dùng")],
)
usecase_diagram(
    "UC_tai_len_duyet", "Tải lên, nạp và duyệt tài liệu",
    [[("Tải lên tài liệu mới", 0), ("Nhận kết quả duyệt bản mình tải lên", 1.25), ("Xem phiên bản chờ duyệt", 2.5)],
     [("Nạp tài liệu (5 bước)", 0), ("Duyệt / từ chối phiên bản", 2.5)]],
    ["Quản lý", "Quản trị viên"], ["Dịch vụ AI"],
    [("Quản lý", "Tải lên tài liệu mới"), ("Quản lý", "Nhận kết quả duyệt bản mình tải lên"),
     ("Quản trị viên", "Xem phiên bản chờ duyệt"),
     ("Dịch vụ AI", "Nạp tài liệu (5 bước)"), ("Dịch vụ AI", "Duyệt / từ chối phiên bản")],
    incl=[("Tải lên tài liệu mới", "Nạp tài liệu (5 bước)")],
    ext=[("Duyệt / từ chối phiên bản", "Xem phiên bản chờ duyệt")],
    gen=[("Quản trị viên", "Quản lý")],
)
usecase_diagram(
    "UC_nghi_phep", "Gửi và duyệt đơn nghỉ phép",
    # the direct manager decides, the administrators for someone without one (Bảng 2.6)
    [[("Gửi đơn nghỉ phép", 0), ("Xem số dư, hủy đơn chờ duyệt", 1), ("Nhận thông báo", 2)],
     [("Duyệt / từ chối đơn nghỉ", 1)]],
    ["Người dùng"], ["Quản lý", "Quản trị viên"],
    [("Người dùng", "Gửi đơn nghỉ phép"), ("Người dùng", "Xem số dư, hủy đơn chờ duyệt"),
     ("Người dùng", "Nhận thông báo"), ("Quản lý", "Duyệt / từ chối đơn nghỉ"),
     ("Quản trị viên", "Duyệt / từ chối đơn nghỉ")],
)
usecase_diagram(
    "UC_dang_nhap", "Đăng nhập",
    [[("Đăng nhập", 0.5), ("Đặt lại mật khẩu", 2)],
     [("Đổi mật khẩu", 0), ("Quên mật khẩu (gửi yêu cầu)", 1)]],
    ["Người dùng", "Quản trị viên"], [],
    [("Người dùng", "Đăng nhập"), ("Quản trị viên", "Đặt lại mật khẩu")],
    ext=[("Đổi mật khẩu", "Đăng nhập"), ("Quên mật khẩu (gửi yêu cầu)", "Đăng nhập")],
    gen=[("Quản trị viên", "Người dùng")],
)
usecase_diagram(
    "UC_yeu_cau_it", "Gửi và xử lý yêu cầu IT",
    [[("Gửi yêu cầu IT", 0), ("Đóng / mở lại yêu cầu", 1), ("Tiếp nhận, phân loại lại", 2.25),
      ("Xử lý xong yêu cầu", 3.25)],
     [("AI đề xuất nhóm, mức ưu tiên", 0), ("Gợi ý xử lý từ kho tri thức", 2.25)]],
    ["Người dùng", "Hỗ trợ IT"], ["Dịch vụ AI"],
    [("Người dùng", "Gửi yêu cầu IT"), ("Người dùng", "Đóng / mở lại yêu cầu"),
     ("Hỗ trợ IT", "Tiếp nhận, phân loại lại"), ("Hỗ trợ IT", "Xử lý xong yêu cầu"),
     ("Dịch vụ AI", "AI đề xuất nhóm, mức ưu tiên"), ("Dịch vụ AI", "Gợi ý xử lý từ kho tri thức")],
    ext=[("AI đề xuất nhóm, mức ưu tiên", "Gửi yêu cầu IT"),
         ("Gợi ý xử lý từ kho tri thức", "Tiếp nhận, phân loại lại")],
    gen=[("Hỗ trợ IT", "Người dùng")],
)

# ---------------------------------------------------------------------------
# H2.9 - H2.11 Sequence diagrams
# ---------------------------------------------------------------------------
sequence(
    "H2_9_tuan_tu_dang_nhap",
    ["Người dùng", "LoginPage", "AuthController", "AuthService", "UserRepository", "JwtService"],
    [
        (0, 1, "nhập email, mật khẩu"),
        (1, 2, "POST /api/auth/login"),
        (2, 3, "login(request)"),
        (3, 4, "findByEmail(email)"),
        (4, 3, "User"),
        (3, 3, "BCrypt.matches, kiểm tra active"),
        (3, 5, "generateToken(email, role)"),
        (5, 3, "JWT (hết hạn 1 giờ)"),
        (3, 2, "AuthResponse"),
        (2, 1, "200 OK {token, role, fullName}"),
        (1, 0, "lưu phiên, chuyển tới trang theo vai trò"),
    ],
)
sequence(
    "H2_10_tuan_tu_tai_len_nap",
    ["Quản trị viên", "DocumentController", "DocumentService", "IngestionService (@Async)", "ai-service", "Qdrant", "PostgreSQL"],
    [
        (0, 1, "POST /api/documents/upload (PDF)"),
        (1, 2, "upload(code, title, ...)"),
        (2, 6, "kiểm tra mã trùng, lưu tệp, SHA-256"),
        (2, 6, "INSERT documents, version PROCESSING"),
        (2, 3, "process(taskId)"),
        (2, 1, "UploadTicket {taskId}"),
        (1, 0, "202 Accepted"),
        (3, 4, "POST /api/v1/extract (bước 1-2)"),
        (4, 3, "trang, chunk, highlight"),
        (3, 6, "lưu document_chunks (bước 3)"),
        (3, 4, "POST /api/v1/ingest (bước 4)"),
        (4, 5, "upsert vector + payload"),
        (4, 3, "số vector đã ghi"),
        (3, 6, "INGESTED, đặt hiện hành (bước 5)"),
        (0, 1, "GET /api/ai/status/{taskId}"),
        (1, 0, "bước 5/5, INGESTED"),
    ],
    gap=36, step=160,
)
sequence(
    "H2_11_tuan_tu_hoi_dap",
    ["Người dùng", "ChatPage", "AiGatewayService", "Redis", "ai-service (Agent)", "Qdrant / Neo4j", "LLM", "ai_audit_logs"],
    [
        (0, 1, "nhập câu hỏi"),
        (1, 2, "POST /api/ai/chat + JWT"),
        (2, 3, "INCR ai:rate:{email}:{phút}"),
        (3, 2, "số lần trong phút"),
        (2, 4, "POST /chat/ask + user_roles"),
        (4, 5, "tìm vector + đồ thị, lọc quyền"),
        (5, 4, "đoạn ứng viên"),
        (4, 4, "rerank, chọn bằng chứng"),
        (4, 6, "ngữ cảnh [n] + câu hỏi"),
        (6, 4, "câu trả lời có [n]"),
        (4, 2, "answer, citations, agent_trace"),
        (2, 7, "ghi nhật ký (OK, latency)"),
        (2, 1, "200 OK"),
        (1, 0, "câu trả lời + trích dẫn"),
    ],
    gap=36, step=150, width=140,
)

# ---------------------------------------------------------------------------
# H2.12 Activity: document version lifecycle
# ---------------------------------------------------------------------------
d = p.diagram("H2_12_hoat_dong_vong_doi_phien_ban", "ActivityDiagram")
N = {}


def node(key, kind, label, x, y, w=260, h=44, cap=None):
    N[key] = d.add(Shape(p.el(kind, label), x, y, w, h, caption=cap))


node("start", "InitialNode", "", 230, 10, 20, 20, cap=(260, 10, 10, 10))
node("up", "ActivityAction", "Tải lên tệp hoặc phiên bản mới", 110, 60)
node("save", "ActivityAction", "Lưu tệp, tạo phiên bản và nhiệm vụ nạp", 110, 134)
node("ext", "ActivityAction", "Trích xuất, OCR, chia đoạn; lưu document_chunks", 110, 208, 280)
node("dec", "DecisionNode", "", 230, 290, 40, 40, cap=(280, 302, 110, 16))
node("pend", "ActivityAction", "INGESTED, chờ duyệt; báo người duyệt", 110, 364, 280)
node("dec2", "DecisionNode", "", 230, 446, 40, 40, cap=(280, 458, 110, 16))
node("pub", "ActivityAction", "Ghi vector vào Qdrant, đồng bộ Neo4j", 110, 520, 280)
node("ok", "ActivityAction", "Đặt hiện hành; xóa vector bản cũ và bộ đệm câu trả lời", 70, 594, 360)
node("end", "ActivityFinalNode", "", 238, 680, 24, 24, cap=(268, 682, 10, 10))
node("fail", "ActivityAction", "FAILED, lưu lý do lỗi", 480, 290, 230)
node("retry", "ActivityAction", "Quản trị viên chọn Thử lại", 480, 208, 230)
node("rej", "ActivityAction", "REJECTED, ghi lý do từ chối", 480, 446, 230)
node("end2", "ActivityFinalNode", "", 583, 530, 24, 24, cap=(613, 532, 10, 10))


def flow(a, b, label="", pts=None):
    d.connect(p.rel("ControlFlow", N[a].el, N[b].el, label), N[a], N[b], points=pts)


flow("start", "up")
flow("up", "save")
flow("save", "ext")
flow("ext", "dec")
flow("dec", "pend", "[xong]")
flow("dec", "fail", "[lỗi]")
flow("fail", "retry")
flow("retry", "ext")
flow("pend", "dec2")
flow("dec2", "pub", "[duyệt]")
flow("dec2", "rej", "[từ chối]")
flow("rej", "end2")
flow("pub", "ok")
flow("ok", "end")

# ---------------------------------------------------------------------------
# H2.13 Class diagram: layers of the backend
# ---------------------------------------------------------------------------
d = p.diagram("H2_13_lop_thiet_ke_backend", "ClassDiagram")
K = {}


def cls(key, label, x, y, w=210, h=40):
    K[key] = d.add(Shape(p.el("Class", label), x, y, w, h))


cls("dc", "DocumentController", 20, 20)
cls("ic", "IngestionController", 250, 20)
cls("ac", "AiGatewayController", 750, 20)
cls("uc", "UserController", 1000, 20)
cls("auc", "AuthController", 1240, 20)
cls("ds", "DocumentService", 20, 130)
cls("is", "IngestionService", 250, 130)
cls("as", "AiGatewayService", 750, 130)
cls("us", "UserService", 1000, 130)
cls("aus", "AuthService", 1240, 130)
cls("pdf", "PdfProcessor", 20, 250)
cls("parse", "AiParseClient", 250, 250)
cls("ing", "AiIngestClient", 480, 250)
cls("rl", "AiRateLimiter", 750, 250)
cls("agc", "AiGatewayClient", 1000, 250)
cls("jwt", "JwtService", 1240, 250)
cls("dr", "DocumentRepository", 20, 420)
cls("vr", "DocumentVersionRepository", 250, 420, 230)
cls("cr", "DocumentChunkRepository", 500, 420)
cls("tr", "IngestionTaskRepository", 730, 420)
cls("arr", "AiAuditLogRepository", 960, 420)
cls("urr", "UserRepository", 1190, 420)
for a, b in [("dc", "ds"), ("ic", "ds"), ("ac", "as"), ("uc", "us"), ("auc", "aus"),
             ("ds", "is"), ("ds", "pdf"), ("is", "parse"), ("is", "ing"), ("as", "rl"), ("as", "agc"),
             ("aus", "jwt"), ("ds", "vr"), ("is", "cr"),
             ("as", "arr"), ("us", "urr")]:
    d.connect(p.rel("Dependency", K[a].el, K[b].el), K[a], K[b])
# DocumentService -> DocumentRepository routed left of PdfProcessor
d.connect(p.rel("Dependency", K["ds"].el, K["dr"].el), K["ds"], K["dr"],
          points=[(20, 150), (8, 150), (8, 440), (20, 440)])
d.connect(p.rel("Dependency", K["is"].el, K["tr"].el), K["is"], K["tr"],
          points=[(460, 145), (718, 145), (718, 440), (730, 440)])
d.connect(p.rel("Dependency", K["aus"].el, K["urr"].el), K["aus"], K["urr"],
          points=[(1450, 150), (1464, 150), (1464, 440), (1400, 440)])

# ---------------------------------------------------------------------------
# ERDs (section 2.11.2): one overview of the four service databases with the
# keys and references only, then one full diagram per service database.
# Columns follow the Flyway migrations of each service (ADR 0015).
# ---------------------------------------------------------------------------
T = {}
COL = {}
d = None


def table(key, name, cols, x, y, w=250):
    t = p.el("DBTable", name)
    for cname, ctype, length, pk, nullable in cols:
        COL[(key, cname)] = p.el("DBColumn", cname, parent=t, type=ctype, length=36 if ctype == "char" else length,
                                 primaryKey=pk, nullable=nullable)
    T[key] = d.add(Shape(t, x, y, w, 26 + 19 * len(cols), fill=ORANGE))


def foreign_key(parent, child, column, points=None):
    """Logical 1 - 0..* relationship; the FK column is bound so VP marks it as a foreign key."""
    sp = lambda n, v: f'<StringProperty displayName="{n}" name="{n}" value={q(v)}/>'  # noqa: E731
    fk = p.rel("DBForeignKey", T[parent].el, T[child].el, extra=sp("fromMultiplicity", "1") + sp("toMultiplicity", "0..*"))
    COL[(child, column)].extra += (
        f'<ModelsProperty displayName="Foreign Key Constraints" name="foreignKeyConstraints"><Model composite="true" '
        f'considerDefaultProperties="true" displayModelType="Foreign Key Constraint" id={q(new_id())} modelType="DBForeignKeyConstraint">'
        f'<ModelProperties><ModelRefProperty displayName="Foreign Key" name="foreignKey"><ModelRef id={q(fk.id)}/></ModelRefProperty>'
        f'<ModelRefProperty displayName="Ref Column" name="refColumn"><ModelRef id={q(COL[(parent, PK[parent])].id)}/></ModelRefProperty>'
        f'</ModelProperties></Model></ModelsProperty>')
    d.connect(fk, T[parent], T[child], points=points)


def logical(parent, child, label, many="0..*", points=None, label_xy=None):
    """Reference between two databases (no physical foreign key): a named relationship."""
    sp = lambda n, v: f'<StringProperty displayName="{n}" name="{n}" value={q(v)}/>'  # noqa: E731
    rel = p.rel("DBForeignKey", T[parent].el, T[child].el, label,
                extra=sp("fromMultiplicity", "1") + sp("toMultiplicity", many))
    d.connect(rel, T[parent], T[child], points=points, label_xy=label_xy)


def box_of(key):
    s = T[key]
    return s.x, s.y, s.w, s.h


def loop_right(key, top=20, bottom=60, out=28):
    """A self foreign key as a loop on the right edge of the table."""
    x, y, w, h = box_of(key)
    return [(x + w, y + top), (x + w + out, y + top), (x + w + out, y + bottom), (x + w, y + bottom)]


def loop_below(key, left=150, right=200, down=26):
    """A self foreign key as a loop under the bottom edge of the table."""
    x, y, w, h = box_of(key)
    return [(x + left, y + h), (x + left, y + h + down), (x + right, y + h + down), (x + right, y + h)]


def twin(parent, child, shift=40):
    """The second foreign key between two tables, beside the straight first one."""
    px, py, pw, ph = box_of(parent)
    cx, cy, cw, ch = box_of(child)
    if px == cx:                                   # one above the other
        x = px + pw // 2 + shift
        start, end = (py, cy + ch) if cy < py else (py + ph, cy)   # from the parent's edge
        return [(x, start), (x, (start + end) // 2), (x, end)]
    # diagonal neighbours: from the side of the parent facing the child, a step down, into its top
    x0 = px + pw if cx > px else px
    xs = x0 + (36 if cx > px else -36)
    return [(x0, py + ph - 14), (xs, py + ph - 14), (xs, cy + 30), (cx if cx > px else cx + cw, cy + 30)]


# VP CE only knows generic JDBC types: uuid -> char(36), boolean -> bit, text -> clob.
V, I, B, TX, TS, BI, DT, SI, DB = "varchar", "integer", "bit", "clob", "timestamp", "bigint", "date", "smallint", "double"
UID = "char"
COLS = {
    "users": [
        ("id", UID, 0, True, False), ("email", V, 255, False, False), ("full_name", V, 255, False, False),
        ("password", V, 255, False, False), ("role", V, 255, False, False), ("active", B, 0, False, True),
        ("manager_id", UID, 0, False, True), ("position", V, 120, False, True), ("department", V, 120, False, True),
        ("phone", V, 30, False, True), ("must_change_password", B, 0, False, False),
        ("password_changed_at", TS, 0, False, True), ("created_at", TS, 0, False, False),
        ("updated_at", TS, 0, False, True)],
    "resets": [
        ("id", UID, 0, True, False), ("user_id", UID, 0, False, False), ("note", V, 500, False, True),
        ("status", V, 16, False, False), ("requested_at", TS, 0, False, False), ("handled_by", V, 255, False, True),
        ("handled_at", TS, 0, False, True), ("resolution_note", V, 500, False, True)],
    "outbox": [
        ("id", UID, 0, True, False), ("event_type", V, 100, False, False), ("envelope", TX, 0, False, False),
        ("created_at", TS, 0, False, False), ("published_at", TS, 0, False, True), ("attempts", I, 0, False, False)],
    "processed": [
        ("event_id", UID, 0, True, False), ("event_type", V, 100, False, False), ("processed_at", TS, 0, False, False)],
    "documents": [
        ("id", UID, 0, True, False), ("document_code", V, 64, False, False), ("title", V, 255, False, False),
        ("category", V, 64, False, False), ("allowed_roles", V, 255, False, False), ("authority", V, 32, False, False),
        ("domain", V, 32, False, False), ("sensitivity", V, 16, False, False), ("owner_email", V, 255, False, True),
        ("lifecycle_status", V, 16, False, False), ("next_review_date", DT, 0, False, True),
        ("created_by", V, 255, False, False), ("created_at", TS, 0, False, False),
        ("updated_at", TS, 0, False, False)],
    "versions": [
        ("id", UID, 0, True, False), ("document_id", UID, 0, False, False), ("version_number", I, 0, False, False),
        ("status", V, 32, False, False), ("is_current", B, 0, False, False), ("review_status", V, 16, False, False),
        ("reviewed_by", V, 255, False, True), ("reviewed_at", TS, 0, False, True), ("review_note", V, 1000, False, True),
        ("page_count", I, 0, False, False), ("chunk_count", I, 0, False, False), ("file_hash", V, 64, False, False),
        ("file_name", V, 255, False, False), ("storage_path", V, 1024, False, False),
        ("error_message", V, 2000, False, True), ("created_by", V, 255, False, False),
        ("created_by_id", UID, 0, False, True), ("created_at", TS, 0, False, False)],
    "tasks": [
        ("id", V, 64, True, False), ("document_id", UID, 0, False, False), ("version_id", UID, 0, False, False),
        ("kind", V, 16, False, False), ("status", V, 32, False, False), ("step", I, 0, False, False),
        ("chunk_count", I, 0, False, False), ("message", V, 2000, False, True), ("updated_at", TS, 0, False, False)],
    "chunks": [
        ("id", UID, 0, True, False), ("document_id", UID, 0, False, False), ("version_id", UID, 0, False, False),
        ("chunk_id", V, 128, False, False), ("chunk_index", I, 0, False, False), ("vector_id", V, 128, False, False),
        ("page_start", I, 0, False, False), ("page_end", I, 0, False, False), ("heading_level", I, 0, False, False),
        ("section_path", V, 512, False, False), ("content", TX, 0, False, False), ("highlight_json", TX, 0, False, True)],
    "audit": [
        ("id", UID, 0, True, False), ("user_email", V, 255, False, False), ("user_role", V, 64, False, False),
        ("action", V, 32, False, False), ("query_text", V, 2000, False, False), ("document_id", V, 64, False, True),
        ("status", V, 32, False, False), ("model_used", V, 128, False, True), ("result_count", I, 0, False, False),
        ("latency_ms", BI, 0, False, False), ("guardrail_flags", V, 500, False, True), ("created_at", TS, 0, False, False)],
    "sessions": [
        ("id", UID, 0, True, False), ("user_email", V, 255, False, False), ("title", V, 200, False, False),
        ("scope", V, 32, False, False), ("created_at", TS, 0, False, False), ("updated_at", TS, 0, False, False)],
    "suggestions": [
        ("id", UID, 0, True, False), ("message_id", UID, 0, False, False), ("question", V, 2000, False, False),
        ("answer", TX, 0, False, False), ("chunk_ids", V, 2000, False, False), ("document_titles", V, 2000, False, True),
        ("status", V, 16, False, False), ("reviewed_by", V, 255, False, True), ("reviewed_at", TS, 0, False, True),
        ("review_note", V, 1000, False, True), ("created_at", TS, 0, False, False)],
    "messages": [
        ("id", UID, 0, True, False), ("session_id", UID, 0, False, False), ("question", V, 2000, False, False),
        ("answer", TX, 0, False, False), ("status", V, 16, False, False), ("model_used", V, 128, False, True),
        ("verified", B, 0, False, True), ("latency_ms", BI, 0, False, False), ("guardrail_flags", V, 500, False, True),
        ("feedback", SI, 0, False, True), ("feedback_note", V, 1000, False, True), ("created_at", TS, 0, False, False)],
    "citations": [
        ("id", UID, 0, True, False), ("message_id", UID, 0, False, False), ("citation_index", I, 0, False, False),
        ("chunk_id", V, 255, False, False), ("document_id", V, 64, False, True), ("document_version_id", V, 64, False, True),
        ("title", V, 255, False, True), ("pages", V, 64, False, True), ("section_path", V, 1000, False, True),
        ("snippet", TX, 0, False, False), ("source_type", V, 16, False, True), ("source_uri", V, 1024, False, True),
        ("authority", V, 32, False, True)],
    "leave": [
        ("id", UID, 0, True, False), ("user_id", UID, 0, False, False), ("start_date", DT, 0, False, False),
        ("end_date", DT, 0, False, False), ("total_days", DB, 0, False, False),
        ("unpaid_days", DB, 0, False, False), ("reason", V, 1000, False, False), ("status", V, 16, False, False),
        ("approver_id", UID, 0, False, True), ("decision_comment", V, 1000, False, True),
        ("decided_at", TS, 0, False, True), ("created_at", TS, 0, False, False), ("version", BI, 0, False, False)],
    "tickets": [
        ("id", UID, 0, True, False), ("ticket_code", V, 32, False, False), ("requester_id", UID, 0, False, False),
        ("assignee_id", UID, 0, False, True), ("title", V, 300, False, False), ("description", V, 5000, False, False),
        ("category", V, 16, False, False), ("priority", V, 16, False, False), ("ai_category", V, 16, False, True),
        ("ai_priority", V, 16, False, True), ("ai_confidence", DB, 0, False, True), ("status", V, 16, False, False),
        ("resolution_note", V, 5000, False, True), ("attachment_name", V, 255, False, True),
        ("attachment_path", V, 1024, False, True), ("attachment_size", BI, 0, False, True),
        ("attachment_type", V, 128, False, True), ("created_at", TS, 0, False, False), ("assigned_at", TS, 0, False, True),
        ("resolved_at", TS, 0, False, True), ("closed_at", TS, 0, False, True), ("version", BI, 0, False, False)],
    "approvals": [
        ("id", UID, 0, True, False), ("request_type", V, 8, False, False), ("request_id", UID, 0, False, False),
        ("actor_id", UID, 0, False, False), ("decision", V, 16, False, False), ("comment", V, 2000, False, True),
        ("created_at", TS, 0, False, False)],
    "notifs": [
        ("id", UID, 0, True, False), ("user_id", UID, 0, False, False), ("title", V, 255, False, False),
        ("body", V, 1000, False, False), ("href", V, 255, False, True), ("is_read", B, 0, False, False),
        ("created_at", TS, 0, False, False)],
}
COLS["directory"] = [c for c in COLS["users"] if c[0] != "password"]
TABLE = {"users": "users", "resets": "password_reset_requests", "outbox": "outbox_events",
         "processed": "processed_events", "documents": "documents", "versions": "document_versions",
         "tasks": "ingestion_tasks", "chunks": "document_chunks", "audit": "ai_audit_logs",
         "sessions": "chat_sessions", "suggestions": "qa_suggestions", "messages": "chat_messages",
         "citations": "chat_citations", "directory": "user_directory", "leave": "leave_requests",
         "tickets": "it_tickets", "approvals": "approvals", "notifs": "notifications"}
PK = {k: next(c[0] for c in cols if c[3]) for k, cols in COLS.items()}
WIDE = {"citations": 270, "tickets": 260}


def layout(rows, cols_of, name_of, gap_x=40, gap_y=60):
    """Place the tables row by row; rows: [[key, ...], ...]."""
    y = 20
    for row in rows:
        x, tallest = 20, 0
        for key in row:
            cols = cols_of(key)
            w = WIDE.get(key, 250)
            table(key, name_of(key), cols, x, y, w)
            x += w + gap_x
            tallest = max(tallest, 26 + 19 * len(cols))
        y += tallest + gap_y


# Overview: the business tables of the four databases with their keys and reference
# columns only (full columns in the per-service diagrams). Plain names: the
# per-service diagrams of the same project carry the database-qualified ones.
BRIEF = {
    "users": ["id", "email", "role", "manager_id"], "resets": ["id", "user_id", "handled_by"],
    "directory": ["id", "email", "manager_id"], "leave": ["id", "user_id", "approver_id", "status"],
    "approvals": ["id", "request_type", "request_id", "actor_id"], "notifs": ["id", "user_id"],
    "tickets": ["id", "ticket_code", "requester_id", "assignee_id", "status"],
    "documents": ["id", "document_code", "owner_email"], "versions": ["id", "document_id", "version_number", "is_current"],
    "chunks": ["id", "document_id", "version_id", "chunk_id"], "tasks": ["id", "document_id", "version_id", "status"],
    "sessions": ["id", "user_email"], "messages": ["id", "session_id"], "citations": ["id", "message_id", "chunk_id"],
    "suggestions": ["id", "message_id", "status"], "audit": ["id", "user_email", "action"],
}
# Grid chosen so that every drawn relationship joins two neighbouring cells.
GRID = [["resets", "users", "leave", "notifs"],
        ["documents", "sessions", "directory", "approvals"],
        ["versions", "messages", "suggestions", "tickets"],
        ["tasks", "chunks", "citations", "audit"]]


def brief(key):
    by_name = {c[0]: c for c in COLS[key]}
    return [by_name[n] for n in BRIEF[key]]


T, COL = {}, {}
d = p.diagram("H2_14_erd_tong_the", "ERDiagram")
CW, GX, GY = 215, 75, 70
X0, y = 50, 50          # a margin on the left and on top for the links routed round the grid
for row in GRID:
    for i, key in enumerate(row):
        table(key, TABLE[key], brief(key), X0 + i * (CW + GX), y, CW)
    y += max(26 + 19 * len(BRIEF[k]) for k in row) + GY
for parent, child, column in [("users", "resets", "user_id"), ("documents", "versions", "document_id"),
                              ("versions", "chunks", "version_id"), ("versions", "tasks", "version_id"),
                              ("sessions", "messages", "session_id"), ("messages", "citations", "message_id"),
                              ("messages", "suggestions", "message_id"), ("directory", "leave", "user_id"),
                              ("directory", "tickets", "requester_id"), ("directory", "approvals", "actor_id"),
                              ("directory", "notifs", "user_id")]:
    foreign_key(parent, child, column)
# the second foreign key between two tables, the self key of users, and the keys from a
# chunk and a task to their document, which skip the version row: routed round the boxes
foreign_key("directory", "leave", "approver_id", twin("directory", "leave"))
foreign_key("directory", "tickets", "assignee_id", twin("directory", "tickets"))
foreign_key("users", "users", "manager_id", loop_right("users"))
_dx, _dy, _dw, _dh = box_of("documents")
_tx, _ty, _tw, _th = box_of("tasks")
foreign_key("documents", "tasks", "document_id", [(_dx, _dy + _dh - 14), (_dx - 26, _dy + _dh - 14),
                                                  (_dx - 26, _ty + 30), (_tx, _ty + 30)])
_cx, _cy, _cw, _ch = box_of("chunks")
_gx = _dx + _dw + GX // 2
foreign_key("documents", "chunks", "document_id", [(_dx + _dw, _dy + _dh - 14), (_gx, _dy + _dh - 14),
                                                   (_gx, _cy + 30), (_cx, _cy + 30)])
logical("users", "directory", "bản sao", many="1")
logical("users", "documents", "owner_email")
logical("users", "sessions", "user_email")
logical("chunks", "citations", "chunk_id")
# the administrator who handled a reset request, kept by e-mail: under the user_id key
_sx, _sy, _sw, _sh = box_of("resets")
_hy = _sy + _sh - 12
logical("users", "resets", "handled_by", points=[(box_of("users")[0], _hy), (_sx + _sw, _hy)],
        label_xy=(_sx + _sw + 6, _hy + 4))
# the audit log names its user by e-mail: round the right of the grid and over its top
_ax, _ay, _aw, _ah = box_of("audit")
_ux, _uy, _uw, _uh = box_of("users")
_rx, _top = _ax + _aw + 30, _uy - 28
logical("users", "audit", "user_email", points=[(_ux + _uw // 2 + 40, _uy), (_ux + _uw // 2 + 40, _top),
                                                (_rx, _top), (_rx, _ay + 30), (_ax + _aw, _ay + 30)],
        label_xy=(_ux + _uw + 140, _top - 20))


def service_erd(name, db, rows, fks):
    global d, T, COL
    T, COL = {}, {}
    d = p.diagram(name, "ERDiagram")
    layout(rows, lambda k: COLS[k], lambda k: f"{db}.{TABLE[k]}")
    for parent, child, column in fks:
        foreign_key(parent, child, column)


service_erd("ERD_identity", "identity_db", [["users", "resets"], ["outbox", "processed"]],
            [("users", "resets", "user_id")])
foreign_key("users", "users", "manager_id", loop_below("users"))
_ux, _uy, _uw, _uh = box_of("users")
_sx, _sy, _sw, _sh = box_of("resets")
logical("users", "resets", "handled_by", points=[(_ux + _uw, _sy + _sh + 30), (_sx + 60, _sy + _sh + 30),
                                                (_sx + 60, _sy + _sh)],
        label_xy=(_sx + 80, _sy + _sh + 14))
service_erd("ERD_document", "document_db", [["tasks", "documents", "chunks"], ["outbox", "versions", "processed"]],
            [("documents", "versions", "document_id"), ("documents", "tasks", "document_id"),
             ("documents", "chunks", "document_id"), ("versions", "chunks", "version_id"),
             ("versions", "tasks", "version_id")])
service_erd("ERD_assistant", "assistant_db",
            [["sessions", "messages", "citations", "suggestions"], ["audit", "outbox", "processed"]],
            [("sessions", "messages", "session_id"), ("messages", "citations", "message_id"),
             ("messages", "suggestions", "message_id")])
service_erd("ERD_workplace", "workplace_db",
            [["leave", "directory", "tickets"], ["approvals", "notifs", "outbox", "processed"]],
            [("directory", "leave", "user_id"), ("directory", "leave", "approver_id"),
             ("directory", "tickets", "requester_id"), ("directory", "tickets", "assignee_id"),
             ("directory", "approvals", "actor_id"), ("directory", "notifs", "user_id")])
# approvals.request_id points at a leave request or a ticket (request_type): explained
# in the text, not drawn.


open("ch2.xml", "w", encoding="utf-8").write(p.xml())
print("diagrams:", [x.name for x in p.diagrams])
