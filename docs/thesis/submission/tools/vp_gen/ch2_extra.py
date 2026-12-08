"""Additional Chapter 2 analysis/design diagrams, generated for Visual Paradigm.

Activity diagrams with swimlanes, state machines, deployment, packages and the
NoSQL storage design (orange). Every label follows the code (see comments).

    python ch2_extra.py <out.xml>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vpgen import BLUE, ORANGE, WHITE, Element, Project, Shape, new_id, q  # noqa: E402

p = Project()


def _sarr(name, ids):
    return (f'<StringArrayProperty displayName="{name}" name="{name}">'
            + "".join(f"<Value value={q(i)}/>" for i in ids) + "</StringArrayProperty>")


def _refs(name, els):
    return (f'\n\t\t\t\t<ModelRefsProperty displayName="{name}" name="{name}">'
            + "".join(f"<ModelRef id={q(e.id)}/>" for e in els) + "</ModelRefsProperty>")


def _sp(name, value):
    return f'\n\t\t\t\t<StringProperty displayName="{name}" name="{name}" value={q(value)}/>'


# ---------------------------------------------------------------------------
# activity diagrams with swimlanes
# ---------------------------------------------------------------------------
HEAD, ROW, TOP = 34, 84, 10


def swimlane_activity(name, lanes, nodes, flows):
    """lanes: [(title, width)]; nodes: key -> (kind, label, lane, frac, row[, width]);
    flows: (a, b, guard[, points])."""
    d = p.diagram(name, "ActivityDiagram")
    rows = max(n[4] for n in nodes.values()) + 1
    height = HEAD + rows * ROW + 30
    xs = [10]
    for _, w in lanes:
        xs.append(xs[-1] + w)
    sw = Element("ActivitySwimlane2", "", None)
    p.elements.append(sw)
    parts = [Element("ActivityPartition", t, sw) for t, _ in lanes]
    sw.extra = _refs("verticalPartitions", parts)
    heads = [Shape(pt, xs[i], TOP, w, HEAD, shape_type="ActivityPartitionHeader")
             for i, (pt, (_, w)) in enumerate(zip(parts, lanes))]
    comps = [Shape(sw, xs[i], TOP + HEAD, w, height - HEAD, shape_type="ActivitySwimlane2Compartment", fill=WHITE)
             for i, (_, w) in enumerate(lanes)]
    SW = Shape(sw, xs[0], TOP, xs[-1] - xs[0], height, fill=WHITE,
               extra=_sarr("verticalPartitionIds", [h.id for h in heads]) + _sarr("compartmentIds", [c.id for c in comps]))
    d.add(SW)
    for h in heads:
        d.add(h, SW)
    for c in comps:
        d.add(c, SW)
    S = {}

    def put(shape, lane):
        # nodes live inside their lane's compartment, as VP models them
        return d.add(shape, comps[lane])
    for key, spec in nodes.items():
        kind, label, lane, frac, row = spec[:5]
        lw = lanes[lane][1]
        cx = xs[lane] + frac * lw
        cy = TOP + HEAD + 26 + row * ROW
        if kind == "action":
            w = spec[5] if len(spec) > 5 else min(lw - 24, 210)
            S[key] = put(Shape(p.el("ActivityAction", label), cx - w / 2, cy - 24, w, 48), lane)
        elif kind == "decision":
            S[key] = put(Shape(p.el("DecisionNode", ""), cx - 20, cy - 20, 40, 40, caption=(cx + 30, cy - 5, 10, 10)), lane)
        elif kind == "initial":
            S[key] = put(Shape(p.el("InitialNode", ""), cx - 10, cy - 10, 20, 20, caption=(cx + 20, cy - 10, 10, 10)), lane)
        elif kind == "final":
            S[key] = put(Shape(p.el("ActivityFinalNode", ""), cx - 12, cy - 12, 24, 24, caption=(cx + 20, cy - 10, 10, 10)), lane)
    for f in flows:
        a, b, guard = f[:3]
        pts = f[3] if len(f) > 3 else None
        d.connect(p.rel("ControlFlow", S[a].el, S[b].el, guard), S[a], S[b], points=pts)
    return d


# H2.x Đăng nhập (LoginPage -> AuthController.login -> AuthService.login)
swimlane_activity("HD_dang_nhap", [("Người dùng", 230), ("Frontend", 290), ("Backend", 470)], {
    "s": ("initial", "", 0, .5, 0),
    "a1": ("action", "Nhập email, mật khẩu", 0, .5, 1),
    "a2": ("action", "Gửi POST /api/auth/login", 1, .5, 1),
    "a3": ("action", "Tìm người dùng theo email", 2, .7, 1, 220),
    "d1": ("decision", "", 2, .7, 2),
    "a4": ("action", "So khớp mật khẩu (BCrypt)", 2, .7, 3, 220),
    "d2": ("decision", "", 2, .7, 4),
    "d3": ("decision", "", 2, .7, 5),
    "a5": ("action", "Cấp JWT (hạn 1 giờ)", 2, .7, 6, 220),
    "e401": ("action", "Trả 401 UNAUTHORIZED", 2, .2, 3, 160),
    "e403": ("action", "Trả 403 FORBIDDEN", 2, .2, 5, 160),
    "f1": ("action", "Hiển thị thông báo lỗi", 1, .5, 4),
    "f2": ("action", "Lưu phiên, mở trang Tổng quan", 1, .5, 6, 250),
    "x1": ("final", "", 1, .5, 5),
    "x2": ("final", "", 1, .5, 7),
}, [("s", "a1", ""), ("a1", "a2", ""), ("a2", "a3", ""), ("a3", "d1", ""),
    ("d1", "a4", "[có email]"), ("d1", "e401", "[không có]"), ("a4", "d2", ""),
    ("d2", "e401", "[sai]"), ("d2", "d3", "[đúng]"), ("d3", "e403", "[bị khóa]"), ("d3", "a5", "[hoạt động]"),
    ("e401", "f1", ""), ("e403", "f1", ""), ("f1", "x1", ""), ("a5", "f2", ""), ("f2", "x2", "")])

# Quản lý người dùng (UserController / UserService; POST & PATCH need ADMIN)
swimlane_activity("HD_quan_ly_nguoi_dung", [("Quản trị viên", 240), ("Frontend", 290), ("Backend", 470)], {
    "s": ("initial", "", 0, .5, 0),
    "a1": ("action", "Mở trang Người dùng", 0, .5, 1),
    "a2": ("action", "GET /api/users (20 dòng, mới nhất trước)", 1, .5, 1, 260),
    "a3": ("action", "Đọc trang users", 2, .7, 1, 200),
    "a4": ("action", "Hiển thị bảng người dùng", 1, .5, 2),
    "a5": ("action", "Chọn tạo tài khoản, đổi vai trò hoặc khóa / mở khóa", 0, .5, 3, 210),
    "a6": ("action", "POST /api/users hoặc PATCH /{id}/role, /{id}/status", 1, .5, 3, 270),
    "d1": ("decision", "", 2, .7, 3),
    "e403": ("action", "Trả 403 (không phải ADMIN)", 2, .25, 4, 180),
    "d2": ("decision", "", 2, .7, 4),
    "e4xx": ("action", "Trả 409 email trùng / 400 vai trò sai", 2, .25, 5, 190),
    "a7": ("action", "Lưu users (BCrypt khi tạo); sự kiện user.upserted", 2, .7, 6, 250),
    "a8": ("action", "Báo lỗi", 1, .5, 5, 160),
    "a9": ("action", "Cập nhật bảng", 1, .5, 7, 180),
    "x1": ("final", "", 1, .1, 5),
    "x2": ("final", "", 1, .5, 8),
}, [("s", "a1", ""), ("a1", "a2", ""), ("a2", "a3", ""), ("a3", "a4", ""), ("a4", "a5", ""), ("a5", "a6", ""),
    ("a6", "d1", ""), ("d1", "e403", "[không phải ADMIN]"), ("d1", "d2", "[ADMIN]"),
    ("d2", "e4xx", "[không hợp lệ]"), ("d2", "a7", "[hợp lệ]"), ("e403", "a8", ""), ("e4xx", "a8", ""),
    ("a8", "x1", ""), ("a7", "a9", ""), ("a9", "x2", "")])

# Tải lên và nạp tài liệu (UploadPage -> DocumentService.upload -> IngestionQueue -> IngestionService.process).
# Formats of ADR 0006; the new version waits for review (ADR 0003) and reaches Qdrant only when approved.
swimlane_activity("HD_tai_len_nap", [("Quản lý / Quản trị viên", 220), ("Frontend", 400), ("Backend", 480), ("ai-service", 250)], {
    "s": ("initial", "", 0, .5, 0),
    "a1": ("action", "Chọn tệp, nhập mã, tiêu đề, danh mục, quyền", 0, .5, 1, 200),
    "d0": ("decision", "", 1, .3, 1),
    "a2": ("action", "POST /api/documents/upload", 1, .3, 2, 180),
    "d1": ("decision", "", 2, .7, 2),
    "a3": ("action", "Kiểm tra byte đầu tệp, lưu tệp, SHA-256", 2, .7, 3, 260),
    "a4": ("action", "Tạo phiên bản chờ duyệt và nhiệm vụ nạp; xếp hàng", 2, .7, 4, 260),
    "a5": ("action", "Trả 202 ACCEPTED {taskId}", 2, .25, 5, 190),
    "a6": ("action", "Hỏi trạng thái mỗi 1,4 giây", 1, .5, 5, 230),
    "b1": ("action", "Trích xuất văn bản, OCR, chia đoạn", 3, .5, 5, 210),
    "d2": ("decision", "", 3, .5, 6),
    "b2": ("action", "Tệp PDF: trích xuất bằng PDFBox", 2, .7, 6, 240),
    "a7": ("action", "Lưu document_chunks", 2, .7, 7, 220),
    "a8": ("action", "INGESTED, chờ duyệt; báo quản trị viên (sự kiện)", 2, .7, 8, 270),
    "a9": ("action", "Đặt FAILED, lưu lý do lỗi", 2, .3, 9, 220),
    "e1": ("action", "Báo lỗi tệp hoặc 409 mã trùng", 1, .8, 1, 150),
    "a10": ("action", "Hiển thị: chờ duyệt hoặc lỗi", 1, .5, 9, 210),
    "x1": ("final", "", 1, .8, 0),
    "x2": ("final", "", 1, .5, 10),
}, [("s", "a1", ""), ("a1", "d0", ""), ("d0", "a2", "[đúng định dạng, ≤ 25 MB]"),
    ("d0", "e1", "[không hợp lệ]"),
    ("a2", "d1", ""), ("d1", "a3", "[mã mới]"), ("d1", "e1", "[mã đã tồn tại]"), ("e1", "x1", ""),
    ("a3", "a4", ""), ("a4", "a5", ""), ("a5", "a6", ""), ("a4", "b1", ""),
    ("b1", "d2", ""), ("d2", "a7", "[trích xuất được]"), ("d2", "b2", "[lỗi, tệp PDF]"), ("b2", "a7", ""),
    ("d2", "a9", "[lỗi, tệp khác]", [(1235, 594), (1235, 826), (884, 826)]),
    ("a7", "a8", ""), ("a8", "a10", ""), ("a9", "a10", ""), ("a6", "a10", ""), ("a10", "x2", "")])

# Hỏi đáp có trích dẫn: gateway account check -> ChatHistoryService.ask (context) -> AiGatewayService.forward
# (rate limit, answer cache, roles, audit) -> ai-service agent; the turn is stored with its citations.
swimlane_activity("HD_hoi_dap", [("Người dùng", 200), ("Frontend", 240), ("Backend", 540), ("ai-service", 420)], {
    "s": ("initial", "", 0, .5, 0),
    "a1": ("action", "Nhập câu hỏi", 0, .5, 1, 170),
    "a2": ("action", "POST /api/ai/chat", 1, .5, 1, 190),
    "g1": ("action", "Gateway kiểm tra tài khoản (identity)", 2, .3, 1, 250),
    "dg": ("decision", "", 2, .3, 2),
    "eg": ("action", "Trả 401 / 403", 2, .15, 3, 140),
    "h1": ("action", "Đọc 2 lượt gần nhất của phiên", 2, .75, 2, 240),
    "r1": ("action", "Tăng bộ đếm ai:rate:{email}:{phút}", 2, .75, 3, 240),
    "d1": ("decision", "", 2, .75, 4),
    "e429": ("action", "Ghi RATE_LIMITED, trả 429", 2, .22, 5, 190),
    "c1": ("action", "Tra bộ đệm câu trả lời (Redis)", 2, .75, 5, 230),
    "dc": ("decision", "", 2, .75, 6),
    "b1": ("action", "Agent: nhận thức câu hỏi, chọn luật", 3, .3, 6, 200),
    "b2": ("action", "Hybrid retrieval, chấm lại", 3, .3, 7, 200),
    "d2": ("decision", "", 3, .3, 8),
    "b3": ("action", "Sinh câu trả lời (LLM hoặc trích nguyên văn)", 3, .3, 9, 200),
    "b4": ("action", "Từ chối, citations rỗng", 3, .8, 9, 170),
    "a6": ("action", "Ghi nhật ký; lưu bộ đệm nếu trượt và có trích dẫn", 2, .75, 10, 250),
    "a6b": ("action", "Lưu tin nhắn và trích dẫn vào phiên", 2, .75, 11, 220),
    "a7": ("action", "Hiển thị lỗi", 1, .5, 4, 160),
    "a8": ("action", "Hiển thị câu trả lời, trích dẫn, vết Agent", 1, .5, 11, 220),
    "a9": ("action", "Mở PDF tại trích dẫn", 0, .5, 12, 180),
    "x1": ("final", "", 1, .5, 5),
    "x2": ("final", "", 0, .5, 13),
}, [("s", "a1", ""), ("a1", "a2", ""), ("a2", "g1", ""), ("g1", "dg", ""),
    ("dg", "eg", "[không hợp lệ]"), ("dg", "h1", "[hợp lệ]"), ("eg", "a7", ""),
    ("h1", "r1", ""), ("r1", "d1", ""), ("d1", "e429", "[> 30 yêu cầu/phút]"), ("d1", "c1", "[≤ 30]"),
    ("e429", "a7", ""), ("a7", "x1", ""), ("c1", "dc", ""), ("dc", "b1", "[trượt]"),
    ("dc", "a6", "[trúng]"),
    ("b1", "b2", ""), ("b2", "d2", ""), ("d2", "b3", "[đủ căn cứ]"), ("d2", "b4", "[không đủ căn cứ]"),
    ("b3", "a6", ""), ("b4", "a6", "", [(1326, 850), (1326, 910), (975, 910)]),
    ("a6", "a6b", ""), ("a6b", "a8", ""), ("a8", "a9", ""), ("a9", "x2", "")])

# Tìm kiếm ngữ nghĩa (AiGatewayService.search -> ai-service /api/v1/search, reranker on)
swimlane_activity("HD_tim_kiem", [("Người dùng", 220), ("Frontend", 250), ("Backend", 480), ("ai-service", 280)], {
    "s": ("initial", "", 0, .5, 0),
    "a1": ("action", "Nhập từ khóa / câu hỏi", 0, .5, 1, 180),
    "a2": ("action", "POST /api/ai/search", 1, .5, 1, 200),
    "a3": ("action", "Kiểm tra giới hạn 30 yêu cầu/phút", 2, .3, 1, 250),
    "d1": ("decision", "", 2, .3, 2),
    "a4": ("action", "Ghi RATE_LIMITED, trả 429", 2, .3, 3, 230),
    "a5": ("action", "Gắn user_roles", 2, .78, 2, 180),
    "b1": ("action", "Tìm vector, lọc allowed_roles", 3, .5, 3, 240),
    "b2": ("action", "Chấm lại bằng cross-encoder", 3, .5, 5, 240),
    "a6": ("action", "Ghi nhật ký OK, số kết quả", 2, .6, 6, 220),
    "a7": ("action", "Hiển thị lỗi 429", 1, .5, 3, 180),
    "a8": ("action", "Hiển thị đoạn, điểm, trang", 1, .5, 6, 200),
    "a9": ("action", "Mở tài liệu gốc", 0, .5, 7, 180),
    "x1": ("final", "", 1, .5, 4),
    "x2": ("final", "", 0, .5, 8),
}, [("s", "a1", ""), ("a1", "a2", ""), ("a2", "a3", ""), ("a3", "d1", ""), ("d1", "a4", "[vượt]"),
    ("d1", "a5", "[trong giới hạn]"), ("a4", "a7", ""), ("a7", "x1", ""), ("a5", "b1", ""), ("b1", "b2", ""),
    ("b2", "a6", ""), ("a6", "a8", ""), ("a8", "a9", ""), ("a9", "x2", "")])

# Xóa tài liệu (DocumentService.delete, @Transactional)
swimlane_activity("HD_xoa_tai_lieu", [("Quản trị viên", 220), ("Frontend", 250), ("Backend", 470), ("ai-service", 230)], {
    "s": ("initial", "", 0, .5, 0),
    "a1": ("action", "Chọn tài liệu, bấm Xóa", 0, .5, 1, 190),
    "d0": ("decision", "", 1, .5, 1),
    "a2": ("action", "DELETE /api/documents [ids]", 1, .5, 2, 220),
    "d1": ("decision", "", 2, .7, 2),
    "e409": ("action", "Trả 409: đang nạp", 2, .2, 3, 160),
    "b1": ("action", "Xóa vector của tài liệu", 3, .5, 3, 200),
    "d2": ("decision", "", 2, .7, 4),
    "e502": ("action", "Trả 502: không xóa được vector", 2, .2, 4, 170),
    "a3": ("action", "Xóa tệp gốc các phiên bản", 2, .7, 5, 220),
    "a4": ("action", "Xóa tasks, chunks, versions, document", 2, .7, 6, 260),
    "a5": ("action", "Báo lỗi", 1, .5, 4, 150),
    "a6": ("action", "Làm mới danh sách", 1, .5, 7, 180),
    "x0": ("final", "", 0, .5, 2),
    "x1": ("final", "", 1, .5, 5),
    "x2": ("final", "", 1, .5, 8),
}, [("s", "a1", ""), ("a1", "d0", ""), ("d0", "x0", "[hủy]"), ("d0", "a2", "[xác nhận]"), ("a2", "d1", ""),
    ("d1", "e409", "[đang nạp]"), ("d1", "b1", "[không]"), ("b1", "d2", ""), ("d2", "e502", "[lỗi]"),
    ("d2", "a3", "[xong]"), ("e409", "a5", ""), ("e502", "a5", ""), ("a5", "x1", ""), ("a3", "a4", ""),
    ("a4", "a6", ""), ("a6", "x2", "")])


# Nghỉ phép (LeavePage -> LeaveService.create; ApprovalsPage -> LeaveService.approve / reject).
# The direct manager decides; without a working one the administrators do (approversOf).
swimlane_activity("HD_nghi_phep", [("Nhân viên", 220), ("Frontend", 300), ("workplace-service", 600), ("Người duyệt", 230)], {
    "s": ("initial", "", 0, .5, 0),
    "a1": ("action", "Chọn khoảng ngày, nhập lý do", 0, .5, 1, 200),
    "a2": ("action", "Đếm ngày làm việc, POST /api/leave-requests", 1, .5, 1, 260),
    "d1": ("decision", "", 2, .72, 1),
    "e1": ("action", "400 / 409: ngày đã qua, trùng đơn, qua năm, chỉ T7–CN", 2, .22, 0, 240),
    "d2": ("decision", "", 2, .72, 2),
    "e2": ("action", "Hỏi xác nhận nghỉ không lương phần vượt phép", 1, .5, 3, 260),
    "a3": ("action", "Lưu đơn PENDING, ngày không lương", 2, .72, 3, 260),
    "a4": ("action", "Báo quản lý trực tiếp, hoặc quản trị viên nếu không có", 2, .72, 4, 300),
    "b1": ("action", "Xem đơn, duyệt hoặc từ chối", 3, .5, 4, 200),
    "d3": ("decision", "", 2, .72, 5),
    "e3": ("action", "403: không phải người duyệt của nhân viên", 2, .22, 6, 230),
    "a5": ("action", "Lưu APPROVED / REJECTED, ghi approvals, báo nhân viên", 2, .72, 6, 280),
    "a6": ("action", "Hiển thị kết quả, số dư phép", 1, .5, 7, 230),
    "x1": ("final", "", 1, .85, 0),
    "x2": ("final", "", 1, .5, 8),
}, [("s", "a1", ""), ("a1", "a2", ""), ("a2", "d1", ""), ("d1", "e1", "[không hợp lệ]"), ("d1", "d2", "[hợp lệ]"),
    ("e1", "x1", ""), ("d2", "e2", "[vượt phép, chưa xác nhận]"), ("e2", "a2", "[đồng ý]"),
    ("d2", "a3", "[đủ phép hoặc đã xác nhận]"), ("a3", "a4", ""), ("a4", "b1", ""), ("b1", "d3", ""),
    ("d3", "e3", "[không có quyền]"), ("d3", "a5", "[quản lý trực tiếp hoặc QTV]"), ("a5", "a6", ""),
    ("e3", "a6", ""), ("a6", "x2", "")])

# Yêu cầu IT (ItRequestsPage -> TicketService.create / assign / resolve / close, ai-service classify
# and the agent's suggestion); the AI proposal is kept with the ticket to measure its accuracy.
swimlane_activity("HD_yeu_cau_it", [("Người gửi", 210), ("Frontend", 270), ("workplace-service", 500),
                                    ("ai-service", 230), ("Hỗ trợ IT", 200)], {
    "s": ("initial", "", 0, .5, 0),
    "a1": ("action", "Nhập tiêu đề, mô tả, đính kèm tệp", 0, .5, 1, 190),
    "a2": ("action", "Phân tích bằng AI (classify-preview)", 1, .5, 1, 240),
    "b1": ("action", "Chấm theo từ khóa; dưới 0,6 thì hỏi LLM", 3, .5, 1, 210),
    "a3": ("action", "Hiện nhóm, mức ưu tiên đề xuất (AI lỗi: UNCLASSIFIED)", 1, .5, 2, 250),
    "a4": ("action", "Áp dụng hoặc sửa đề xuất, bấm Gửi", 0, .5, 3, 190),
    "a5": ("action", "POST /api/it-requests", 1, .5, 3, 220),
    "d1": ("decision", "", 2, .72, 3),
    "e1": ("action", "400: thiếu tiêu đề, mô tả hoặc nhóm sai", 2, .24, 4, 210),
    "x1": ("final", "", 2, .24, 5),
    "c1": ("action", "Lưu OPEN (IT-năm-số), báo nhóm Hỗ trợ IT", 2, .72, 4, 250),
    "h1": ("action", "Bấm Tiếp nhận", 4, .5, 4, 170),
    "d2": ("decision", "", 2, .72, 5),
    "e2": ("action", "409: đã có người khác nhận", 2, .24, 6, 210),
    "x2": ("final", "", 2, .24, 7),
    "c2": ("action", "IN_PROGRESS, báo người gửi", 2, .72, 6, 250),
    "h2": ("action", "Bấm Gợi ý xử lý", 4, .5, 6, 170),
    "b2": ("action", "Agent tìm các bước trong kho, kèm trích dẫn", 3, .5, 7, 210),
    "h3": ("action", "Ghi cách xử lý, bấm Xử lý xong", 4, .5, 8, 180),
    "c3": ("action", "RESOLVED, ghi approvals, báo người gửi", 2, .72, 8, 250),
    "a6": ("action", "Xác nhận đóng hoặc mở lại", 0, .5, 9, 190),
    "c4": ("action", "Lưu CLOSED hoặc REOPENED, báo Hỗ trợ IT", 2, .72, 9, 250),
    "x3": ("final", "", 2, .72, 10),
}, [("s", "a1", ""), ("a1", "a2", ""), ("a2", "b1", ""), ("b1", "a3", ""), ("a3", "a4", ""), ("a4", "a5", ""),
    ("a5", "d1", ""), ("d1", "e1", "[không hợp lệ]"), ("d1", "c1", "[hợp lệ]"), ("e1", "x1", ""),
    ("c1", "h1", ""), ("h1", "d2", ""), ("d2", "e2", "[đã có người nhận]"), ("d2", "c2", "[chưa ai nhận]"),
    ("e2", "x2", ""), ("c2", "h2", ""), ("h2", "b2", ""), ("b2", "h3", ""), ("h3", "c3", ""), ("c3", "a6", ""),
    ("a6", "c4", ""), ("c4", "x3", "")])

# ---------------------------------------------------------------------------
# state machines
# ---------------------------------------------------------------------------
def state_diagram(name, states, transitions, final_kind="FinalState2"):
    d = p.diagram(name, "StateDiagram")
    S = {}
    for key, (kind, label, x, y, w, h) in states.items():
        if kind == "state":
            S[key] = d.add(Shape(p.el("State2", label), x, y, w, h))
        elif kind == "initial":
            S[key] = d.add(Shape(p.el("InitialPseudoState", ""), x, y, 20, 20, caption=(x + 26, y, 10, 10)))
        else:
            S[key] = d.add(Shape(p.el(final_kind, ""), x, y, 24, 24, caption=(x + 30, y, 10, 10)))
    for a, b, label, *pts in transitions:
        d.connect(p.rel("Transition2", S[a].el, S[b].el, label), S[a], S[b], points=pts[0] if pts else None)
    return d


# DocumentVersion.status, review_status, is_current and the document's lifecycle
# (DocumentService, IngestionService, DocumentReviewService; ADR 0003, 0013).
state_diagram("TT_phien_ban", {
    "i": ("initial", "", 10, 110, 0, 0),
    "proc": ("state", "PROCESSING", 60, 90, 180, 60),
    "fail": ("state", "FAILED", 60, 290, 180, 60),
    "pend": ("state", "INGESTED, chờ duyệt", 430, 90, 210, 60),
    "rej": ("state", "Bị từ chối", 430, 290, 210, 60),
    "cur": ("state", "INGESTED, hiện hành", 840, 90, 220, 60),
    "arc": ("state", "INGESTED, không hiện hành", 790, 290, 250, 60),
    "ret": ("state", "Ngừng hiệu lực", 1110, 290, 180, 60),
    "f": ("final", "", 1188, 450, 0, 0),
}, [("i", "proc", ""),
    ("proc", "fail", "lỗi ở bước bất kỳ", [(110, 150), (110, 290)]),
    ("fail", "proc", "thử lại", [(190, 290), (190, 150)]),
    ("proc", "pend", "nạp xong, chưa duyệt"),
    ("pend", "rej", "từ chối (ghi lý do)", [(535, 150), (535, 290)]),
    ("pend", "cur", "duyệt: ghi Qdrant, Neo4j"),
    ("cur", "proc", "nạp lại (reindex)", [(900, 90), (900, 55), (190, 55), (190, 90)]),
    ("proc", "cur", "nạp lại xong", [(110, 90), (110, 20), (1000, 20), (1000, 90)]),
    ("cur", "arc", "bản khác thành hiện hành", [(870, 150), (870, 290)]),
    ("arc", "cur", "đặt hiện hành", [(990, 290), (990, 150)]),
    ("cur", "ret", "ngừng hiệu lực", [(1060, 110), (1230, 110), (1230, 290)]),
    ("ret", "cur", "khôi phục", [(1170, 290), (1170, 135), (1060, 135)]),
    ("arc", "f", "xóa tài liệu", [(915, 350), (915, 462), (1188, 462)]),
    ("ret", "f", "xóa tài liệu", [(1200, 350), (1200, 450)]),
    ("rej", "f", "", [(535, 350), (535, 480), (1194, 480), (1194, 474)]),
    ("fail", "f", "xóa tài liệu", [(150, 350), (150, 500), (1204, 500), (1204, 474)])])

# ingestion_tasks (IngestionQueue + IngestionService.process / publish): every task is
# PROCESSING until a worker ends it; sweep() hands an orphaned one to a worker again.
state_diagram("TT_nhiem_vu_nap", {
    "i": ("initial", "", 10, 60, 0, 0),
    "q": ("state", "Chờ worker (PROCESSING, bước 0)", 60, 40, 260, 60),
    "s1": ("state", "Bước 1: đọc tệp, OCR nếu PDF quét", 470, 40, 270, 60),
    "s2": ("state", "Bước 2: chia đoạn", 880, 40, 200, 60),
    "s3": ("state", "Bước 3: lưu document_chunks", 860, 230, 240, 60),
    "s4": ("state", "Bước 4: ghi Qdrant, Neo4j", 470, 230, 270, 60),
    "pend": ("state", "INGESTED, chờ duyệt (bước 5)", 860, 420, 240, 60),
    "cur": ("state", "INGESTED, hiện hành (bước 5)", 470, 420, 270, 60),
    "ko": ("state", "FAILED (giữ bước lỗi)", 60, 420, 260, 60),
    "f1": ("final", "", 968, 540, 0, 0),
    "f2": ("final", "", 593, 540, 0, 0),
    "f3": ("final", "", 178, 540, 0, 0),
}, [("i", "q", ""), ("q", "s1", "PROCESS, REINDEX", [(320, 60), (470, 60)]),
    ("s1", "q", "khởi động lại", [(470, 85), (320, 85)]),
    ("q", "s4", "PUBLISH (bản đã duyệt)", [(250, 100), (250, 260), (470, 260)]),
    ("s1", "s2", "đã trích N trang"), ("s2", "s3", "đã tạo M đoạn", [(980, 100), (980, 230)]),
    ("s3", "s4", "[đã duyệt]", [(860, 260), (740, 260)]), ("s3", "pend", "[chưa duyệt]", [(980, 290), (980, 420)]),
    ("s4", "cur", "ghi xong", [(605, 290), (605, 420)]),
    ("s1", "ko", "lỗi", [(520, 100), (520, 170), (150, 170), (150, 420)]),
    ("s4", "ko", "lỗi", [(500, 290), (500, 350), (210, 350), (210, 420)]),
    ("s2", "ko", "lỗi", [(1080, 70), (1150, 70), (1150, 380), (270, 380), (270, 420)]),
    ("s3", "ko", "lỗi", [(1100, 270), (1130, 270), (1130, 365), (240, 365), (240, 420)]),
    ("pend", "f1", ""), ("cur", "f2", ""), ("ko", "f3", "")])


# leave_requests.status (LeaveService): only a PENDING request is decided or cancelled.
state_diagram("TT_don_nghi", {
    "i": ("initial", "", 20, 120, 0, 0),
    "pend": ("state", "PENDING (chờ duyệt)", 200, 100, 210, 60),
    "ok": ("state", "APPROVED", 650, 20, 180, 60),
    "ko": ("state", "REJECTED", 650, 120, 180, 60),
    "cx": ("state", "CANCELLED", 650, 220, 180, 60),
    "f": ("final", "", 980, 138, 0, 0),
}, [("i", "pend", "gửi đơn (đủ phép hoặc đã xác nhận không lương)"),
    ("pend", "ok", "người duyệt chấp thuận", [(380, 100), (380, 50), (650, 50)]),
    ("pend", "ko", "người duyệt từ chối (có thể ghi chú)"),
    ("pend", "cx", "nhân viên hủy", [(380, 160), (380, 250), (650, 250)]),
    ("ok", "f", ""), ("ko", "f", ""), ("cx", "f", "")])

# it_tickets.status (TicketService): taken, resolved, closed; the requester may reopen.
state_diagram("TT_yeu_cau_it", {
    "i": ("initial", "", 10, 60, 0, 0),
    "open": ("state", "OPEN (mới)", 60, 40, 170, 60),
    "prog": ("state", "IN_PROGRESS", 420, 40, 180, 60),
    "res": ("state", "RESOLVED", 800, 40, 170, 60),
    "reo": ("state", "REOPENED", 420, 240, 180, 60),
    "cls": ("state", "CLOSED", 800, 240, 170, 60),
    "f": ("final", "", 1040, 258, 0, 0),
}, [("i", "open", ""),
    ("open", "prog", "IT tiếp nhận"),
    ("prog", "res", "xử lý xong + ghi chú"),
    ("res", "cls", "người gửi xác nhận / IT đóng", [(885, 100), (885, 240)]),
    ("res", "reo", "người gửi mở lại", [(830, 100), (830, 170), (570, 170), (570, 240)]),
    ("cls", "reo", "người gửi mở lại", [(800, 270), (600, 270)]),
    ("reo", "prog", "IT tiếp nhận lại", [(470, 240), (470, 100)]),
    ("cls", "f", "")])

# ---------------------------------------------------------------------------
# deployment (docker-compose.yml)
# ---------------------------------------------------------------------------
d = p.diagram("TK_trien_khai", "DeploymentDiagram")
client = d.add(Shape(p.el("Node", "Máy người dùng"), 10, 190, 230, 130))
browser = d.add(Shape(p.el("Component", "Trình duyệt (React SPA)"), 25, 230, 200, 62), client)
host = d.add(Shape(p.el("Node", "Máy chủ Docker (docker-compose, ADR 0015)"), 300, 10, 2240, 610))
C = {}


def box(key, label, x, y, w=210, h=62):
    C[key] = d.add(Shape(p.el("Component", label), x, y, w, h), host)


# row 1: entry and ai-service (so the services' calls to it rise above the other
# services instead of running through them); row 2: the four Java services;
# row 3: what they own, PostgreSQL and RabbitMQ in the middle, files at the ends.
box("fe", "frontend: Nginx :3000", 330, 60)
box("gw", "api-gateway :8080", 700, 60)
box("ai", "ai-service: FastAPI :8001", 1800, 60, 230)
box("ol", "ollama :11434", 2160, 60, 200)
box("id", "identity-service :8081", 330, 260)
box("doc", "document-service :8082", 620, 260)
box("as", "assistant-service :8083", 910, 260)
box("wp", "workplace-service :8084", 1200, 260)
box("vol", "volume backend_uploads", 330, 500)
box("pg", "postgres 15 :5432 (4 CSDL)", 620, 500)
box("mq", "rabbitmq 4.4 :5672", 910, 500)
box("wvol", "volume workplace_uploads", 1200, 500, 230)
box("rd", "redis 7 :6379", 1500, 500)
box("qd", "qdrant :6333 / :6334", 1760, 500)
box("n4", "neo4j 5.26 :7474 / :7687", 2010, 500, 220)
box("hf", "volume huggingface_cache", 2270, 500, 240)


def link(a, b, label, sa=None, sb=None):
    A, B = sa or C[a], sb or C[b]
    d.connect(p.rel("Dependency", A.el, B.el, label), A, B)


link(None, "fe", "HTTP :3000", sa=browser)
link("fe", "gw", "proxy /api/, /ws/")
for service in ("id", "doc", "as", "wp"):
    link("gw", service, "HTTP")
    link(service, "pg", "JDBC")
    link(service, "mq", "AMQP")
link("doc", "vol", "PDF gốc")
link("wp", "wvol", "tệp đính kèm")
link("as", "rd", "INCR / bộ đệm")
for service in ("doc", "as", "wp"):
    link(service, "ai", "REST /api/v1")
link("ai", "qd", "HTTP / gRPC")
link("ai", "n4", "Bolt")
link("ai", "ol", "HTTP (LLM)")
link("ai", "hf", "mô hình nhúng")


# ---------------------------------------------------------------------------
# packages (backend com.tho.enterpriseai, ai-service app)
# ---------------------------------------------------------------------------
d = p.diagram("TK_goi", "ClassDiagram")
be_pkg = p.el("Package", "backend: com.tho.enterpriseai")
ai_pkg = p.el("Package", "ai-service: app")
BE = d.add(Shape(be_pkg, 10, 10, 640, 420))
AI = d.add(Shape(ai_pkg, 700, 10, 640, 420))
P = {}


def pkg(key, label, parent_el, parent_shape, x, y, w=170, h=80):
    P[key] = d.add(Shape(p.el("Package", label, parent=parent_el), x, y, w, h), parent_shape)


pkg("auth", "auth", be_pkg, BE, 40, 60)
pkg("user", "user", be_pkg, BE, 40, 300)
pkg("security", "security", be_pkg, BE, 250, 180)
pkg("document", "document", be_pkg, BE, 460, 60)
pkg("ai", "ai", be_pkg, BE, 460, 300)
pkg("config", "config", be_pkg, BE, 250, 330)
pkg("api", "api.v1", ai_pkg, AI, 730, 50, 180)
pkg("agent", "agent", ai_pkg, AI, 1130, 50, 180)
pkg("rag", "truy xuất: rag_service, retriever, reranker", ai_pkg, AI, 900, 190, 270)
pkg("kg", "knowledge_graph", ai_pkg, AI, 1130, 330, 180)
pkg("doc", "xử lý tài liệu: parser, chunker", ai_pkg, AI, 715, 330, 210)
for a, b in [("auth", "security"), ("auth", "user"), ("security", "user"), ("config", "security"), ("config", "user"),
             ("document", "security"), ("ai", "security"), ("api", "agent"), ("api", "rag"), ("api", "doc"),
             ("agent", "rag"), ("agent", "kg"), ("rag", "kg"), ("kg", "doc")]:
    d.connect(p.rel("Dependency", P[a].el, P[b].el), P[a], P[b])
# api.v1 -> knowledge_graph goes under the retrieval box instead of through it
d.connect(p.rel("Dependency", P["api"].el, P["kg"].el), P["api"], P["kg"], points=[(880, 130), (880, 300), (1130, 345)])


# ---------------------------------------------------------------------------
# NoSQL storage design (orange): Neo4j graph schema, Qdrant collection, Redis key
# ---------------------------------------------------------------------------
def nosql_table(d, name, cols, x, y, w=260):
    t = p.el("DBTable", name)
    out = {}
    for cname, ctype, length, pk in cols:
        out[cname] = p.el("DBColumn", cname, parent=t, type=ctype, length=length, primaryKey=pk, nullable=False)
    return d.add(Shape(t, x, y, w, 26 + 19 * len(cols), fill=ORANGE)), out


d = p.diagram("CSDL_neo4j", "ERDiagram")
V, I, F, B, TX, UID = "varchar", "integer", "float", "bit", "clob", "char"
kb, kbc = nosql_table(d, "KnowledgeBase", [("kb_id", V, 16, True), ("name", V, 128, False)], 10, 10, 220)
doc, docc = nosql_table(d, "Document", [("doc_id", V, 64, True), ("title", V, 255, False), ("source_uri", V, 512, False),
                                        ("source_type", V, 16, False), ("content_hash", V, 64, False),
                                        ("version", I, 0, False), ("is_current", B, 0, False)], 300, 10)
ch, chc = nosql_table(d, "Chunk", [("chunk_id", V, 128, True), ("text", TX, 0, False), ("page_start", I, 0, False),
                                   ("page_end", I, 0, False), ("section_path", V, 512, False), ("version_id", V, 64, False)],
                      640, 10)
en, enc = nosql_table(d, "Entity", [("entity_id", V, 64, True), ("name", V, 255, False), ("type", V, 32, False),
                                    ("description", TX, 0, False), ("embedding", F, 384, False)], 640, 260)
cl, clc = nosql_table(d, "Claim", [("claim_id", V, 64, True), ("attribute", V, 128, False), ("value", V, 255, False),
                                   ("unit", V, 32, False), ("status", V, 16, False), ("confidence", F, 0, False)], 300, 260)
for a, b, rel in [(kb, doc, "HAS_DOCUMENT"), (doc, ch, "HAS_CHUNK"), (ch, en, "MENTIONS"), (ch, cl, "ASSERTS")]:
    d.connect(p.rel("DBForeignKey", a.el, b.el, rel, extra=_sp("fromMultiplicity", "1") + _sp("toMultiplicity", "0..*")), a, b)

d = p.diagram("CSDL_qdrant_redis", "ERDiagram")
# payload = AiIngestClient.ingest metadata + chunk_id, content (qdrant_service.upsert_chunks);
# point id = UUIDv5(chunk_id). Redis keys: AiRateLimiter, AiAnswerCache (ADR 0007).
nosql_table(d, "Qdrant: enterprise_documents", [
    ("point_id = UUIDv5(chunk_id)", UID, 36, True), ("vector", F, 384, False), ("chunk_id", V, 128, False),
    ("content", TX, 0, False), ("document_id", V, 36, False), ("document_code", V, 64, False),
    ("title", V, 255, False), ("document_type", V, 64, False), ("version_id", V, 36, False),
    ("version_number", I, 0, False), ("allowed_roles[]", V, 64, False), ("authority", V, 32, False),
    ("domain", V, 32, False), ("sensitivity", V, 16, False), ("file_format", V, 8, False),
    ("page_start", I, 0, False), ("page_end", I, 0, False), ("chunk_index", I, 0, False),
    ("section_path[]", V, 512, False)], 10, 10, 320)
nosql_table(d, "Redis: ai:rate:{email}:{phút}", [("value: số yêu cầu (INCR)", I, 0, False),
                                                  ("TTL: 2 phút (EXPIRE)", I, 0, False)], 400, 10, 300)
nosql_table(d, "Redis: ai:answers:{sha256}", [("value: câu trả lời (JSON)", TX, 0, False),
                                              ("TTL: 24 giờ", I, 0, False)], 400, 110, 300)
nosql_table(d, "Redis: ai:answers:version", [("value: phiên bản chỉ mục (INCR)", I, 0, False)], 400, 210, 300)

if __name__ == "__main__":
    Path(sys.argv[1]).write_text(p.xml(), encoding="utf-8")
    print("diagrams:", [x.name for x in p.diagrams])
