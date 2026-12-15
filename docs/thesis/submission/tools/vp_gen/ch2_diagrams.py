"""Chapter 2 diagrams (analysis & design) as a Visual Paradigm project.

python ch2_diagrams.py -> ch2.xml, then ImportXML + ExportXML (images).
Content follows the running code: the Java services behind api-gateway (Spring Boot),
ai-service (FastAPI), each service's Flyway schema (ADR 0015).
"""
import json
import sys

sys.path.insert(0, ".")
from erd_layout import ErdDesign, table_size  # noqa: E402
from vpgen import BLUE, ORANGE, Project, Shape, new_id, q  # noqa: E402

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


# ---------------------------------------------------------------------------
# H2.1 Microservice architecture
# ---------------------------------------------------------------------------
d = p.diagram("H2_1_kien_truc_microservice", "ComponentDiagram")
C = {}


def comp(key, label, x, y, w=260, h=64):
    C[key] = d.add(Shape(p.el("Component", label), x, y, w, h))


# Five Java services, each above its own database (ADR 0015, 0018), five columns wide so that
# the text prints at 4 pt. Above the services: the gateway's calls and the two internal
# REST paths; below: one trunk to RabbitMQ and one to ai-service.
COLUMN = {k: 10 + i * 310 for i, k in enumerate(("id", "doc", "as", "wp", "wk"))}
W = 250
comp("browser", "Trình duyệt", 10, 8, W)
comp("fe", "frontend: Nginx (:3000)", 320, 8, W)
comp("gw", "api-gateway (:8080)", 630, 8, W)
for key, label in (("id", "identity-service (:8081)"), ("doc", "document-service (:8082)"),
                   ("as", "assistant-service (:8083)"), ("wp", "workplace-service (:8084)"),
                   ("wk", "work-service (:8085)")):
    comp(key, label, COLUMN[key], 270, W)
for svc, db in (("id", "identity_db"), ("doc", "document_db"), ("as", "assistant_db"), ("wp", "workplace_db"),
                ("wk", "work_db")):
    comp(svc + "db", db, COLUMN[svc] + 50, 400, 150, 50)
for svc, key, label in (("doc", "files", "Tệp gốc (volume)"), ("as", "redis", "Redis 7"),
                        ("wp", "wfiles", "Tệp đính kèm (volume)")):
    comp(key, label, COLUMN[svc] + 10, 490, 190, 50)
comp("mq", "RabbitMQ", COLUMN["id"], 670, W)
comp("ai", "ai-service (:8001)", COLUMN["as"], 670, W)
for key, label, svc in (("qdrant", "Qdrant (vector 384 chiều)", "doc"), ("model", "Mô hình nhúng, reranker", "as"),
                        ("neo4j", "Neo4j 5 (đồ thị tri thức)", "wp"), ("llm", "LLM: API ngoài, Ollama", "wk")):
    comp(key, label, COLUMN[svc], 820, W)


def dep(a, b, label, pts, lxy=None):
    d.connect(p.rel("Dependency", C[a].el, C[b].el, label), C[a], C[b], points=pts, label_xy=lxy)


def at(key, dx):
    return COLUMN[key] + dx


dep("browser", "fe", "HTTP", [(260, 40), (320, 40)], (266, 14))
dep("fe", "gw", "/api, /ws", [(570, 40), (630, 40)], (566, 14))
for svc, label in (("id", "/api/auth, /users"), ("doc", "/api/documents"), ("as", "/api/ai, /api/chat"),
                   ("wp", "/api/leave-requests, …"), ("wk", "/api/work, /evaluations")):
    x = at(svc, 125)
    x0, y = {"id": (660, 112), "doc": (705, 145), "as": (755, 170), "wp": (805, 145), "wk": (850, 112)}[svc]
    dep("gw", svc, label, [(x0, 72), (x0, y), (x, y), (x, 270)] if x != x0 else [(x, 72), (x, y), (x, 270)], (x + 8, 130))
dep("wk", "id", "/internal/users", [(at("wk", 60), 270), (at("wk", 60), 190), (at("id", 170), 190), (at("id", 170), 270)],
    (at("doc", 170), 170))
dep("wp", "id", "/internal/users", [(at("wp", 40), 270), (at("wp", 40), 225), (at("id", 215), 225), (at("id", 215), 270)],
    (at("doc", 170), 205))
dep("wk", "wp", "/internal/work-feed", [(at("wk", 30), 270), (at("wk", 30), 235), (at("wp", 200), 235), (at("wp", 200), 270)],
    (at("wp", 170), 215))
for svc in COLUMN:
    dep(svc, svc + "db", "JDBC" if svc == "id" else "", [(at(svc, 125), 334), (at(svc, 125), 365), (at(svc, 125), 400)],
        (at(svc, 133), 358))
for svc, key in (("doc", "files"), ("as", "redis"), ("wp", "wfiles")):
    dep(svc, key, "", [(at(svc, 30), 334), (at(svc, 30), 410), (at(svc, 30), 490)])
# every service publishes to and reads from the exchange enterprise.events: one trunk
for svc in COLUMN:
    x = at(svc, 235)
    dep(svc, "mq", "AMQP" if svc == "id" else "", [(x, 334), (x, 500), (x, 670)] if svc == "id"
        else [(x, 334), (x, 580), (at("id", 180), 580), (at("id", 180), 670)], (x - 52, 560))
for svc, dx in (("doc", 215), ("as", 215), ("wp", 215)):
    x = at(svc, dx)
    dep(svc, "ai", "REST /api/v1" if svc == "wp" else "", [(x, 334), (x, 632), (at("as", 125), 632), (at("as", 125), 670)],
        (at("as", 133), 640))
for key, svc, label in (("qdrant", "doc", "HTTP"), ("neo4j", "wp", "Bolt"), ("llm", "wk", "HTTP")):
    x0, x1 = at("as", {"qdrant": 60, "neo4j": 190, "llm": 220}[key]), at(svc, 125)
    y = 790 if key == "neo4j" else 765
    dep("ai", key, label, [(x0, 734), (x0, y), (x1, y), (x1, 820)], (x1 + 8, 795))
dep("ai", "model", "trong tiến trình", [(at("as", 125), 734), (at("as", 125), 780), (at("as", 125), 820)], (at("as", 80), 770))

# ---------------------------------------------------------------------------
# H2.2 Functional decomposition
# ---------------------------------------------------------------------------
d = p.diagram("H2_2_phan_ra_chuc_nang", "ClassDiagram")
modules = [
    ("M1. Xác thực và người dùng", ["Đăng nhập", "Hồ sơ, đổi mật khẩu", "Quên mật khẩu (gửi yêu cầu)", "Xem danh sách người dùng", "Tạo tài khoản", "Sửa thông tin, vai trò", "Khóa, đặt lại mật khẩu", "Gán quản lý trực tiếp", "Nhập nhân viên từ Excel", "Quản lý phòng ban"]),
    ("M2. Quản lý tài liệu", ["Xem và lọc tài liệu", "Xem chi tiết, phiên bản", "Xem đoạn trích", "Xem tệp gốc", "Tải lên tài liệu", "Tải phiên bản mới", "Đặt phiên bản hiện hành", "Xóa tài liệu", "Gắn nhãn tài liệu", "Duyệt / từ chối phiên bản", "Ngừng hiệu lực / khôi phục"]),
    ("M3. Nạp và xử lý tài liệu", ["Trích xuất đa định dạng, OCR", "Phân đoạn theo cấu trúc", "Nhúng, ghi Qdrant, Neo4j", "Theo dõi tiến trình", "Thử lại bản lỗi", "Nạp lại bản hiện hành"]),
    ("M4. Hỏi đáp và tìm kiếm", ["Hỏi đáp có trích dẫn", "Tìm kiếm ngữ nghĩa", "Xem trích dẫn trên PDF", "Xem vết xử lý Agent", "Ưu tiên quy định nội bộ", "Lịch sử, đánh giá câu trả lời", "Trả lời lặp lại từ bộ đệm"]),
    ("M5. Giám sát và tri thức", ["Xem nhật ký truy vấn AI", "Kiểm tra trạng thái AI", "Quản trị KB đồ thị", "Đánh giá truy xuất", "Giám sát AI", "Duyệt đề xuất câu hỏi"]),
    # workplace-service: leave, IT requests, notifications, reports
    ("M6. Nghiệp vụ văn phòng", ["Gửi đơn nghỉ phép", "Xem số dư, hủy đơn", "Duyệt / từ chối đơn nghỉ", "Gửi yêu cầu IT, AI phân loại", "Tiếp nhận, phân loại lại", "Gợi ý xử lý từ kho tri thức", "Hỏi AI bên ngoài", "Xử lý xong, đóng, mở lại", "Lưu cách xử lý vào kho", "Quản lý ngày nghỉ lễ", "Thông báo thời gian thực", "Thống kê đội ngũ"]),
    # work-service: tasks, working time, periodic evaluation (ADR 0018)
    ("M7. Công việc và đánh giá", ["Giao, sửa, hủy việc", "Cập nhật tiến độ, nộp kết quả", "Nghiệm thu hoặc trả lại", "Ghi giờ làm", "Xác nhận giờ làm", "Xem đội ngũ mình quản lý", "Xem chỉ số của mình, đội", "Đặt tiêu chí đánh giá", "Mở, đóng kỳ đánh giá", "Tự đánh giá, phản hồi", "Quản lý chấm điểm"]),
]
root = d.add(Shape(p.el("Class", "Hệ thống EAKWP"), 632, 10, 260, 44))
mw, gap = 206, 14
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
          "Gửi đơn nghỉ phép, yêu cầu IT", "Thực hiện việc, ghi giờ, tự đánh giá",
          "Xử lý yêu cầu IT",
          "Xem đội ngũ mình quản lý", "Duyệt đơn nghỉ của đội ngũ", "Tải lên tài liệu", "Duyệt câu hỏi đề xuất",
          "Giao việc, xác nhận giờ, chấm điểm",
          "Duyệt tài liệu, gắn nhãn, hiệu lực", "Quản lý người dùng, gán quản lý", "Mở kỳ đánh giá, đặt tiêu chí", "Quản lý tài liệu và phiên bản",
          "Nạp và xử lý tài liệu", "Giám sát truy vấn AI", "Quản trị cơ sở tri thức đồ thị"]
GROUP_GAP = {6: 20, 7: 40, 12: 60}   # a little air between the use cases of each actor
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
    ("user", "Thực hiện việc, ghi giờ, tự đánh giá"), ("it", "Xử lý yêu cầu IT"),
    ("manager", "Giao việc, xác nhận giờ, chấm điểm"), ("admin", "Mở kỳ đánh giá, đặt tiêu chí"),
    ("manager", "Xem đội ngũ mình quản lý"), ("manager", "Duyệt đơn nghỉ của đội ngũ"), ("manager", "Tải lên tài liệu"), ("manager", "Duyệt câu hỏi đề xuất"),
    ("admin", "Duyệt tài liệu, gắn nhãn, hiệu lực"), ("admin", "Quản lý người dùng, gán quản lý"),
    ("admin", "Quản lý tài liệu và phiên bản"), ("admin", "Nạp và xử lý tài liệu"), ("admin", "Giám sát truy vấn AI"),
    ("admin", "Quản trị cơ sở tri thức đồ thị"),
    ("ai", "Nạp và xử lý tài liệu"), ("ai", "Hỏi đáp có trích dẫn"), ("ai", "Tìm kiếm ngữ nghĩa"),
    ("ai", "Gửi đơn nghỉ phép, yêu cầu IT"), ("ai", "Xử lý yêu cầu IT"),
    ("ai", "Quản trị cơ sở tri thức đồ thị"), ("llm", "Hỏi đáp có trích dẫn"),
    ("llm", "Xử lý yêu cầu IT"),
]:
    d.connect(p.rel("Association", A[a].el, U[u].el), A[a], U[u])

# ---------------------------------------------------------------------------
# H2.4 - H2.8 Use cases per module
# ---------------------------------------------------------------------------
usecase_diagram(
    "H2_4_uc_xac_thuc_nguoi_dung", "M1. Xác thực và quản lý người dùng",
    # No self-registration (ADR 0012): the administrator gives accounts with a temporary password.
    [["Đăng nhập", "Đổi mật khẩu", "Quên mật khẩu (gửi yêu cầu)", "Xem, sửa hồ sơ cá nhân", "Quản lý tài khoản", "Quản lý phòng ban"],
     ["Tạo tài khoản", "Nhập nhân viên từ Excel", "Sửa thông tin, đổi vai trò", "Gán quản lý trực tiếp", "Đặt lại mật khẩu", "Khóa / mở khóa tài khoản"]],
    ["Người dùng", "Quản trị viên"], [],
    [("Người dùng", "Đăng nhập"), ("Người dùng", "Xem, sửa hồ sơ cá nhân"), ("Quản trị viên", "Quản lý tài khoản"),
     ("Quản trị viên", "Quản lý phòng ban")],
    ext=[("Đổi mật khẩu", "Đăng nhập"), ("Quên mật khẩu (gửi yêu cầu)", "Đăng nhập"),
         ("Tạo tài khoản", "Quản lý tài khoản"), ("Nhập nhân viên từ Excel", "Quản lý tài khoản"),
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
    [["Gửi đơn nghỉ phép", "Xem số dư, hủy đơn", "Duyệt / từ chối đơn nghỉ", "Xem thống kê đội ngũ",
      "Nhận thông báo", "Quản lý ngày nghỉ lễ"],
     ["Gửi yêu cầu IT", "AI đề xuất nhóm, mức ưu tiên", "Đóng / mở lại yêu cầu", "Tiếp nhận, phân loại lại",
      "Gợi ý xử lý từ kho tri thức", "Hỏi AI bên ngoài", "Xử lý xong yêu cầu", "Đưa cách xử lý vào kho tri thức"]],
    ["Người dùng", "Hỗ trợ IT", "Quản lý", "Quản trị viên"], ["Dịch vụ AI", "Mô hình ngôn ngữ (LLM)"],
    [("Người dùng", "Gửi đơn nghỉ phép"), ("Người dùng", "Xem số dư, hủy đơn"),
     ("Người dùng", "Gửi yêu cầu IT"), ("Người dùng", "Đóng / mở lại yêu cầu"), ("Người dùng", "Nhận thông báo"),
     ("Quản lý", "Duyệt / từ chối đơn nghỉ"), ("Quản lý", "Xem thống kê đội ngũ"),
     ("Hỗ trợ IT", "Tiếp nhận, phân loại lại"), ("Hỗ trợ IT", "Xử lý xong yêu cầu"),
     ("Dịch vụ AI", "AI đề xuất nhóm, mức ưu tiên"), ("Dịch vụ AI", "Gợi ý xử lý từ kho tri thức"),
     ("Mô hình ngôn ngữ (LLM)", "Hỏi AI bên ngoài"), ("Quản trị viên", "Quản lý ngày nghỉ lễ")],
    ext=[("AI đề xuất nhóm, mức ưu tiên", "Gửi yêu cầu IT"),
         ("Gợi ý xử lý từ kho tri thức", "Tiếp nhận, phân loại lại"),
         ("Hỏi AI bên ngoài", "Tiếp nhận, phân loại lại"),
         ("Đưa cách xử lý vào kho tri thức", "Xử lý xong yêu cầu")],
    gen=[("Quản lý", "Người dùng"), ("Hỗ trợ IT", "Người dùng"), ("Quản trị viên", "Quản lý")],
    note_text="Đơn nghỉ do quản lý trực tiếp duyệt; người chưa có quản lý (hoặc quản lý bị khóa) do quản trị viên duyệt.",
)

# M7 (work-service): the direct manager or the head of the department gives work and
# scores; the system's figures are for reference only.
usecase_diagram(
    "H2_8c_uc_cong_viec_danh_gia", "M7. Công việc và đánh giá",
    [["Cập nhật tiến độ, nộp kết quả", "Ghi giờ làm", "Xem chỉ số của mình", "Tự đánh giá, phản hồi kết quả",
      "Xem đội ngũ mình quản lý", "Giao, sửa, hủy việc", "Nghiệm thu hoặc trả lại", "Xác nhận giờ làm", "Xem chỉ số của đội",
      "Chấm điểm nhân viên", "Đặt tiêu chí đánh giá", "Mở, đóng kỳ đánh giá"]],
    ["Người dùng", "Quản lý", "Quản trị viên"], [],
    [("Người dùng", "Cập nhật tiến độ, nộp kết quả"), ("Người dùng", "Ghi giờ làm"),
     ("Người dùng", "Xem chỉ số của mình"), ("Người dùng", "Tự đánh giá, phản hồi kết quả"),
     ("Quản lý", "Xem đội ngũ mình quản lý"),
     ("Quản lý", "Giao, sửa, hủy việc"), ("Quản lý", "Nghiệm thu hoặc trả lại"), ("Quản lý", "Xác nhận giờ làm"),
     ("Quản lý", "Xem chỉ số của đội"), ("Quản lý", "Chấm điểm nhân viên"), ("Quản lý", "Đặt tiêu chí đánh giá"),
     ("Quản trị viên", "Mở, đóng kỳ đánh giá")],
    gen=[("Quản lý", "Người dùng"), ("Quản trị viên", "Quản lý")],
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
    [[("Gửi đơn nghỉ phép", 0), ("Xem số dư, hủy đơn", 1), ("Nhận thông báo", 2)],
     [("Duyệt / từ chối đơn nghỉ", 1)]],
    ["Người dùng"], ["Quản lý", "Quản trị viên"],
    [("Người dùng", "Gửi đơn nghỉ phép"), ("Người dùng", "Xem số dư, hủy đơn"),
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
     [("AI đề xuất nhóm, mức ưu tiên", 0), ("Gợi ý xử lý từ kho tri thức", 1.75), ("Hỏi AI bên ngoài", 2.75),
      ("Đưa cách xử lý vào kho tri thức", 3.75)]],
    ["Người dùng", "Hỗ trợ IT"], ["Dịch vụ AI", "Mô hình ngôn ngữ (LLM)"],
    [("Người dùng", "Gửi yêu cầu IT"), ("Người dùng", "Đóng / mở lại yêu cầu"),
     ("Hỗ trợ IT", "Tiếp nhận, phân loại lại"), ("Hỗ trợ IT", "Xử lý xong yêu cầu"),
     ("Dịch vụ AI", "AI đề xuất nhóm, mức ưu tiên"), ("Dịch vụ AI", "Gợi ý xử lý từ kho tri thức"),
     ("Mô hình ngôn ngữ (LLM)", "Hỏi AI bên ngoài")],
    ext=[("AI đề xuất nhóm, mức ưu tiên", "Gửi yêu cầu IT"),
         ("Gợi ý xử lý từ kho tri thức", "Tiếp nhận, phân loại lại"),
         ("Hỏi AI bên ngoài", "Tiếp nhận, phân loại lại"),
         ("Đưa cách xử lý vào kho tri thức", "Xử lý xong yêu cầu")],
    gen=[("Hỗ trợ IT", "Người dùng")],
)

usecase_diagram(
    "UC_giao_viec", "Giao việc và ghi giờ làm",
    [[("Cập nhật tiến độ", 0), ("Nộp kết quả", 1), ("Ghi giờ làm", 2)],
     [("Giao, sửa, hủy việc", 0), ("Nghiệm thu hoặc trả lại", 1), ("Xác nhận giờ làm", 2)]],
    ["Người dùng"], ["Quản lý"],
    [("Người dùng", "Cập nhật tiến độ"), ("Người dùng", "Nộp kết quả"), ("Người dùng", "Ghi giờ làm"),
     ("Quản lý", "Giao, sửa, hủy việc"), ("Quản lý", "Nghiệm thu hoặc trả lại"), ("Quản lý", "Xác nhận giờ làm")],
)
usecase_diagram(
    "UC_danh_gia", "Đánh giá định kỳ",
    [[("Tự đánh giá", 0), ("Phản hồi kết quả", 1), ("Mở, đóng kỳ đánh giá", 2.25)],
     [("Xem chỉ số tham khảo", 0), ("Chấm điểm nhân viên", 1), ("Đặt tiêu chí đánh giá", 2.25)]],
    ["Người dùng", "Quản trị viên"], ["Quản lý"],
    [("Người dùng", "Tự đánh giá"), ("Người dùng", "Phản hồi kết quả"), ("Quản trị viên", "Mở, đóng kỳ đánh giá"),
     ("Quản lý", "Chấm điểm nhân viên"), ("Quản lý", "Đặt tiêu chí đánh giá")],
    ext=[("Xem chỉ số tham khảo", "Chấm điểm nhân viên")],
)

# ---------------------------------------------------------------------------
# ERDs: one overview of four service databases with the keys and references only, then
# one full diagram per service database. No table stands alone: each has its foreign keys or
# the references by value the code holds.
# Columns follow the Flyway migrations of each service (ADR 0015).
# ---------------------------------------------------------------------------
# VP CE only knows generic JDBC types: uuid -> char(36), boolean -> bit, text -> clob.
V, I, B, TX, TS, BI, DT, SI, DB = "varchar", "integer", "bit", "clob", "timestamp", "bigint", "date", "smallint", "double"
UID = "char"
COLS = {
    "users": [
        ("id", UID, 0, True, False), ("email", V, 255, False, False), ("full_name", V, 255, False, False),
        ("password", V, 255, False, False), ("role", V, 255, False, False), ("active", B, 0, False, True),
        ("manager_id", UID, 0, False, True), ("position", V, 120, False, True), ("department_id", UID, 0, False, True),
        ("phone", V, 30, False, True), ("must_change_password", B, 0, False, False),
        ("password_changed_at", TS, 0, False, True), ("created_at", TS, 0, False, False),
        ("updated_at", TS, 0, False, True)],
    "resets": [
        ("id", UID, 0, True, False), ("user_id", UID, 0, False, False), ("note", V, 500, False, True),
        ("status", V, 16, False, False), ("requested_at", TS, 0, False, False), ("handled_by", V, 255, False, True),
        ("handled_at", TS, 0, False, True), ("resolution_note", V, 500, False, True)],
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
        ("created_by_id", UID, 0, False, True), ("created_at", TS, 0, False, False),
        ("comparison", TX, 0, False, True), ("comparison_verdict", V, 16, False, True), ("compared_at", TS, 0, False, True),
        ("relation", V, 16, False, True), ("relation_target", V, 64, False, True),
        ("relation_target_title", V, 255, False, True), ("relation_by", V, 255, False, True),
        ("relation_at", TS, 0, False, True)],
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
    "departments": [
        ("id", UID, 0, True, False), ("code", V, 32, False, False), ("name", V, 120, False, False),
        ("field", V, 120, False, True), ("head_id", UID, 0, False, True), ("created_at", TS, 0, False, False)],
    "holidays": [("day", DT, 0, True, False), ("name", V, 120, False, False)],
    "leaves": [
        ("id", UID, 0, True, False), ("user_id", UID, 0, False, False), ("start_date", DT, 0, False, False),
        ("end_date", DT, 0, False, False)],
    "handled": [
        ("id", UID, 0, True, False), ("ticket_code", V, 32, False, False), ("title", V, 300, False, False),
        ("priority", V, 16, False, False), ("status", V, 16, False, False), ("assignee_id", UID, 0, False, False),
        ("created_at", TS, 0, False, False), ("assigned_at", TS, 0, False, True), ("resolved_at", TS, 0, False, True),
        ("reopen_count", I, 0, False, False)],
    "work": [
        ("id", UID, 0, True, False), ("version", BI, 0, False, False), ("title", V, 200, False, False),
        ("description", V, 4000, False, True), ("creator_id", UID, 0, False, False), ("assignee_id", UID, 0, False, False),
        ("priority", V, 16, False, False), ("status", V, 16, False, False), ("start_date", DT, 0, False, False),
        ("due_date", DT, 0, False, False), ("estimated_hours", DB, 0, False, False), ("progress", I, 0, False, False),
        ("result_note", V, 2000, False, True), ("submitted_at", TS, 0, False, True), ("completed_at", TS, 0, False, True),
        ("created_at", TS, 0, False, False)],
    "updates": [
        ("id", UID, 0, True, False), ("task_id", UID, 0, False, False), ("actor_id", UID, 0, False, False),
        ("action", V, 16, False, False), ("progress", I, 0, False, False), ("note", V, 2000, False, True),
        ("created_at", TS, 0, False, False)],
    "time": [
        ("id", UID, 0, True, False), ("version", BI, 0, False, False), ("user_id", UID, 0, False, False),
        ("work_date", DT, 0, False, False), ("hours", DB, 0, False, False), ("activity", V, 16, False, False),
        ("task_id", UID, 0, False, True), ("ticket_id", UID, 0, False, True), ("note", V, 500, False, True),
        ("status", V, 16, False, False), ("reviewer_id", UID, 0, False, True), ("review_note", V, 500, False, True),
        ("reviewed_at", TS, 0, False, True), ("created_at", TS, 0, False, False)],
    "criteria": [
        ("id", UID, 0, True, False), ("department_id", UID, 0, False, True), ("name", V, 200, False, False),
        ("description", V, 500, False, True), ("weight", I, 0, False, False), ("sort_order", I, 0, False, False)],
    "periods": [
        ("id", UID, 0, True, False), ("name", V, 120, False, False), ("start_date", DT, 0, False, False),
        ("end_date", DT, 0, False, False), ("self_due", DT, 0, False, False), ("review_due", DT, 0, False, False),
        ("status", V, 16, False, False), ("created_at", TS, 0, False, False), ("closed_at", TS, 0, False, True)],
    "evaluations": [
        ("id", UID, 0, True, False), ("version", BI, 0, False, False), ("period_id", UID, 0, False, False),
        ("employee_id", UID, 0, False, False), ("reviewer_id", UID, 0, False, True), ("status", V, 16, False, False),
        ("self_comment", V, 2000, False, True), ("self_submitted_at", TS, 0, False, True),
        ("manager_comment", V, 2000, False, True), ("reviewed_at", TS, 0, False, True), ("figures", TX, 0, False, True),
        ("final_score", DB, 0, False, True), ("employee_agrees", B, 0, False, True),
        ("employee_response", V, 2000, False, True), ("responded_at", TS, 0, False, True)],
    "scores": [
        ("id", UID, 0, True, False), ("evaluation_id", UID, 0, False, False), ("name", V, 200, False, False),
        ("description", V, 500, False, True), ("weight", I, 0, False, False), ("sort_order", I, 0, False, False),
        ("self_score", I, 0, False, True), ("manager_score", I, 0, False, True)],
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
        ("resolved_at", TS, 0, False, True), ("closed_at", TS, 0, False, True), ("reopen_count", I, 0, False, False),
        ("version", BI, 0, False, False)],
    "approvals": [
        ("id", UID, 0, True, False), ("request_type", V, 8, False, False), ("request_id", UID, 0, False, False),
        ("actor_id", UID, 0, False, False), ("decision", V, 16, False, False), ("comment", V, 2000, False, True),
        ("created_at", TS, 0, False, False)],
    "notifs": [
        ("id", UID, 0, True, False), ("user_id", UID, 0, False, False), ("title", V, 255, False, False),
        ("body", V, 1000, False, False), ("href", V, 255, False, True), ("is_read", B, 0, False, False),
        ("created_at", TS, 0, False, False)],
}
# the copy of the accounts in workplace_db and work_db: no password, the department by name too
COLS["directory"] = [c for col in COLS["users"] if col[0] != "password"
                     for c in ([("department", V, 120, False, True), col, ("department_head_id", UID, 0, False, True)]
                               if col[0] == "department_id" else [col])]
TABLE = {"users": "users", "resets": "password_reset_requests", "documents": "documents", "versions": "document_versions",
         "tasks": "ingestion_tasks", "chunks": "document_chunks", "audit": "ai_audit_logs",
         "sessions": "chat_sessions", "suggestions": "qa_suggestions", "messages": "chat_messages",
         "citations": "chat_citations", "directory": "user_directory", "leave": "leave_requests",
         "tickets": "it_tickets", "approvals": "approvals", "notifs": "notifications",
         "departments": "departments", "holidays": "public_holidays", "leaves": "approved_leaves",
         "handled": "handled_tickets", "work": "work_tasks", "updates": "task_updates", "time": "time_entries",
         "criteria": "evaluation_criteria", "periods": "evaluation_periods", "evaluations": "evaluations",
         "scores": "evaluation_scores"}
PK = {k: next(c[0] for c in cols if c[3]) for k, cols in COLS.items()}

# The tables of each database. `outbox_events` and `processed_events` (the same two in
# every database, related to no table) are described in the text of appendix B.4.
DATABASES = {
    "identity_db": ["departments", "users", "resets"],
    "document_db": ["documents", "versions", "chunks", "tasks"],
    "assistant_db": ["sessions", "messages", "citations", "suggestions", "audit"],
    "workplace_db": ["directory", "leave", "tickets", "approvals", "notifs", "holidays"],
    "work_db": ["directory", "work", "updates", "time", "handled", "leaves", "holidays", "criteria", "periods",
                "evaluations", "scores"],
}
# Foreign keys: (parent, child, column), as the Flyway migrations declare them
# (verify_diagrams.py compares the two lists). A nullable column makes the parent optional.
FKS = {
    "identity_db": [("departments", "users", "department_id"), ("users", "departments", "head_id"),
                    ("users", "users", "manager_id"), ("users", "resets", "user_id")],
    "document_db": [("documents", "versions", "document_id"), ("documents", "chunks", "document_id"),
                    ("versions", "chunks", "version_id"), ("documents", "tasks", "document_id"),
                    ("versions", "tasks", "version_id")],
    "assistant_db": [("sessions", "messages", "session_id"), ("messages", "citations", "message_id"),
                     ("messages", "suggestions", "message_id")],
    "workplace_db": [("directory", "leave", "user_id"), ("directory", "leave", "approver_id"),
                     ("directory", "tickets", "requester_id"), ("directory", "tickets", "assignee_id"),
                     ("directory", "approvals", "actor_id"), ("directory", "notifs", "user_id")],
    "work_db": [("directory", "work", "creator_id"), ("directory", "work", "assignee_id"),
                ("work", "updates", "task_id"), ("directory", "updates", "actor_id"),
                ("directory", "time", "user_id"), ("directory", "time", "reviewer_id"), ("work", "time", "task_id"),
                ("handled", "time", "ticket_id"), ("periods", "evaluations", "period_id"),
                ("directory", "evaluations", "employee_id"), ("directory", "evaluations", "reviewer_id"),
                ("evaluations", "scores", "evaluation_id")],
}
# a UNIQUE foreign key: at most one child
ONE_CHILD = {("suggestions", "message_id")}
# References by value inside one database, without a foreign key: (parent, child, label,
# multiplicity at the parent, at the child). The label is the column that holds the value.
BY_VALUE = {
    "identity_db": [("users", "resets", "handled_by", "0..1", "0..*")],
    "document_db": [("documents", "versions", "relation_target", "0..1", "0..*")],
    "assistant_db": [("users_ref", "sessions", "user_email", "1", "0..*"), ("users_ref", "audit", "user_email", "1", "0..*"),
                     ("users_ref", "suggestions", "reviewed_by", "0..1", "0..*"),
                     ("documents_ref", "audit", "document_id", "0..1", "0..*"),
                     ("documents_ref", "citations", "document_id", "0..1", "0..*")],
    "workplace_db": [("directory", "directory", "manager_id", "0..1", "0..*"),
                     ("directory", "directory", "department_head_id", "0..1", "0..*"),
                     ("leave", "approvals", "request_id", "0..1", "0..*"),
                     ("tickets", "approvals", "request_id", "0..1", "0..*"),
                     # the holidays between start_date and end_date (HolidayCalendar.workingDays)
                     ("holidays", "leave", "day", "0..*", "0..*")],
    "work_db": [("directory", "directory", "manager_id", "0..1", "0..*"),
                ("directory", "directory", "department_head_id", "0..1", "0..*"),
                ("directory", "handled", "assignee_id", "1", "0..*"), ("directory", "leaves", "user_id", "1", "0..*"),
                ("directory", "criteria", "department_id", "0..*", "0..*"),
                # the day of an entry may be a holiday (WorkCalendar.days)
                ("holidays", "time", "work_date", "0..1", "0..*")],
}
# Tables of another service that assistant_db points to: their keys only.
OUTSIDE = {"users_ref": ("users (identity_db)", ["id", "email"], "users"),
           "documents_ref": ("documents (document_db)", ["id", "document_code"], "documents")}


def fk_relation(parent, child, column, label):
    nullable = next(c[4] for c in COLS[child] if c[0] == column)
    return (parent, child, label, "0..1" if nullable else "1",
            "0..1" if (child, column) in ONE_CHILD else "0..*", column)


def relations_of(db, shown=None):
    """(parent, child, label, parent end, child end, foreign key column or None). A foreign
    key is named only where a second relation joins the same two tables (or the table itself).
    `shown`: only the relations held by these (table, column)."""
    fks = [r for r in FKS[db] if shown is None or (r[1], r[2]) in shown]
    values = [r for r in BY_VALUE[db] if shown is None or (r[1], r[2]) in shown]
    pairs = [frozenset(r[:2]) for r in fks + values]
    return [fk_relation(a, b, col, col if a == b or pairs.count(frozenset((a, b))) > 1 else "") for a, b, col in fks] + \
        [(*r, None) for r in values]


def draw_erd(name, tables, relations, place):
    """tables: key -> (title, columns); place(d) sets the corner of each table."""
    e = ErdDesign(name)
    for key, (title, cols) in tables.items():
        e.table(key, *table_size(title, cols))
    e.place = place
    nets = [(e.relation(a, b, label), (a, b, label, pm, cm, col)) for a, b, label, pm, cm, col in relations]
    e.build()
    d = p.diagram(name, "ERDiagram")
    shapes, columns = {}, {}
    for key, (title, cols) in tables.items():
        t = p.el("DBTable", title)
        for cname, ctype, length, pk, nullable in cols:
            columns[(key, cname)] = p.el("DBColumn", cname, parent=t, type=ctype, length=36 if ctype == "char" else length,
                                         primaryKey=pk, nullable=nullable)
        shapes[key] = d.add(Shape(t, *e.box[key], fill=ORANGE))
    sp = lambda n, v: f'<StringProperty displayName="{n}" name="{n}" value={q(v)}/>'  # noqa: E731
    for net, (a, b, label, pm, cm, col) in nets:
        rel = p.rel("DBForeignKey", shapes[a].el, shapes[b].el, label,
                    extra=sp("fromMultiplicity", pm) + sp("toMultiplicity", cm))
        if col:         # the column is bound to the relation, so VP marks it as a foreign key
            columns[(b, col)].extra += (
                f'<ModelsProperty displayName="Foreign Key Constraints" name="foreignKeyConstraints"><Model composite="true" '
                f'considerDefaultProperties="true" displayModelType="Foreign Key Constraint" id={q(new_id())} '
                f'modelType="DBForeignKeyConstraint"><ModelProperties>'
                f'<ModelRefProperty displayName="Foreign Key" name="foreignKey"><ModelRef id={q(rel.id)}/></ModelRefProperty>'
                f'<ModelRefProperty displayName="Ref Column" name="refColumn"><ModelRef id={q(columns[(a, PK[a])].id)}/>'
                f'</ModelRefProperty></ModelProperties></Model></ModelsProperty>')
        conn = d.connect(rel, shapes[a], shapes[b], points=net.points)
        if net.at:
            conn.name_at = net.at
            conn.label_xy = (int(net.at[0]) - (int(7.4 * len(label)) + 16) // 2, int(net.at[1]) - 9)
    return e


def service_erd(name, db, place):
    tables = {k: (f"{db}.{TABLE[k]}", COLS[k]) for k in DATABASES[db]}
    for key in {k for r in BY_VALUE[db] for k in r[:2]} - set(tables):
        title, shown, source = OUTSIDE[key]
        tables[key] = (title, [c for c in COLS[source] if c[0] in shown])
    return draw_erd(name, tables, relations_of(db), place)


# Overview: the business tables of the four databases of modules M1-M6 (work_db: ERD_work) with
# their keys and main reference columns only (all columns in the diagram of each service). Plain
# names: the per-service diagrams of the same project carry the database-qualified ones.
BRIEF = {
    "departments": ["id", "code", "head_id"], "holidays": ["day", "name"],
    "users": ["id", "email", "manager_id", "department_id"], "resets": ["id", "user_id", "handled_by"],
    "directory": ["id", "email", "manager_id"], "leave": ["id", "user_id", "approver_id", "start_date", "end_date"],
    "approvals": ["id", "request_type", "request_id", "actor_id"], "notifs": ["id", "user_id"],
    "tickets": ["id", "ticket_code", "requester_id", "assignee_id", "status"],
    "documents": ["id", "document_code", "owner_email"], "versions": ["id", "document_id", "version_number", "is_current"],
    "chunks": ["id", "document_id", "version_id", "chunk_id"], "tasks": ["id", "document_id", "version_id", "status"],
    "sessions": ["id", "user_email"], "messages": ["id", "session_id"], "citations": ["id", "message_id", "chunk_id"],
    "suggestions": ["id", "message_id", "status"], "audit": ["id", "user_email", "document_id"],
}
ACROSS = [("users", "directory", "bản sao", "1", "0..1", None), ("users", "documents", "owner_email", "0..1", "0..*", None),
          ("users", "sessions", "user_email", "1", "0..*", None), ("users", "audit", "user_email", "1", "0..*", None),
          ("documents", "audit", "document_id", "0..1", "0..*", None),
          ("chunks", "citations", "chunk_id", "0..1", "0..*", None)]


def overview():
    tables = {k: (TABLE[k], [c for n in names for c in COLS[k] if c[0] == n]) for k, names in BRIEF.items()}
    shown = {(k, n) for k, names in BRIEF.items() for n in names} | {("leave", "day")}
    relations = [r for db in DATABASES if db != "work_db" for r in relations_of(db, shown) if r[0] in BRIEF]
    return draw_erd("H2_14_erd_tong_the", tables, relations + ACROSS, place_overview)


def place_overview(d):
    """The documents on the left, the chat beside them, the accounts in the middle, the office on the right."""
    x, y = 0, 0
    rows = (["tasks", "departments", "resets", "holidays"],
            ["documents", "audit", "users", "leave"],
            ["versions", "sessions", "directory", "approvals"],
            ["chunks", "messages", "notifs", "tickets"],
            ["citations", "suggestions"])
    for row in rows:
        for key in row:
            d.stack(0, y, key)
        y = d.low(*row) + 64
    for n, gap in enumerate((88, 80, 120, 0)):
        column = [row[n] for row in rows if n < len(row)]
        d.shift(column, dx=x)
        x = d.right(*column) + gap
    d.shift(["notifs"], dx=72)          # room for the loop of user_directory


def place_identity(d):
    d.line(0, 0, "departments", "users", "resets", gap=120, align="middle")


def place_document(d):
    d.line(0, 0, "documents", "versions", gap=130, align="middle")
    d.stack(d.right("versions") + 110, 0, "chunks", "tasks", gap=72)


def place_assistant(d):
    d.stack(0, 0, "sessions", "users_ref", 88, "audit", gap=64)
    x = d.right("sessions", "users_ref", "audit") + 130
    d.stack(x, 0, "messages", "suggestions", gap=72)
    d.stack(d.right("messages", "suggestions") + 120, 0, "citations", "documents_ref", gap=72)


def place_workplace(d):
    d.stack(0, 0, "notifs", "leave", "holidays", gap=56)
    x = d.right("notifs", "leave") + 130
    d.stack(x, 24, "directory", "approvals", gap=96)
    d.stack(d.right("directory") + 190, 24, "tickets")


def place_work(d):
    d.stack(0, 0, "handled", "time", "holidays", gap=64)
    x1 = d.right("handled", "time") + 120
    d.stack(x1, 0, "leaves", "directory", "work", gap=80)
    x2 = d.right("directory", "work") + 170
    d.stack(x2, 0, "criteria", "evaluations", "updates", gap=72)
    d.stack(d.right("evaluations") + 100, d.box["evaluations"][1], "periods", "scores", gap=56)


overview()
service_erd("ERD_identity", "identity_db", place_identity)
service_erd("ERD_document", "document_db", place_document)
service_erd("ERD_assistant", "assistant_db", place_assistant)
service_erd("ERD_workplace", "workplace_db", place_workplace)
service_erd("ERD_work", "work_db", place_work)


open("ch2.xml", "w", encoding="utf-8").write(p.xml())
# where the name of each relation of the diagrams routed here stands (fix_vp_svg.place_names)
with open("ch2.lines.json", "w", encoding="utf-8") as handle:
    json.dump({x.name: [dict(name=c.rel.name, mult=None,
                             at=[c.name_at[0] - c.points[0][0], c.name_at[1] - c.points[0][1]]
                             if getattr(c, "name_at", None) else None) for c in x.conns]
               for x in p.diagrams if x.dtype == "ERDiagram"}, handle)
print("diagrams:", [x.name for x in p.diagrams])
