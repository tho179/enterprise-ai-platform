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

# Nghỉ phép (LeavePage -> LeaveService.create; ApprovalsPage -> LeaveService.approve / reject).
# The direct manager decides; without a working one the administrators do (approversOf).
swimlane_activity("HD_nghi_phep", [("Nhân viên", 220), ("Frontend", 300), ("workplace-service", 600), ("Người duyệt", 230)], {
    "s": ("initial", "", 0, .5, 0),
    "a1": ("action", "Chọn khoảng ngày, nhập lý do", 0, .5, 1, 200),
    "a2": ("action", "Đếm ngày làm việc, POST /api/leave-requests", 1, .5, 1, 260),
    "d1": ("decision", "", 2, .72, 1),
    "e1": ("action", "400 / 409: ngày đã qua, trùng đơn, qua năm, không có ngày làm việc", 2, .22, 0, 240),
    "d2": ("decision", "", 2, .72, 2),
    "e2": ("action", "Hỏi xác nhận nghỉ không lương phần vượt phép", 1, .5, 3, 260),
    "a3": ("action", "Lưu đơn PENDING, ngày không lương", 2, .72, 3, 260),
    "a4": ("action", "Báo quản lý trực tiếp, hoặc quản trị viên nếu không có", 2, .72, 4, 300),
    "b1": ("action", "Xem đơn, duyệt hoặc từ chối", 3, .5, 4, 200),
    "d3": ("decision", "", 2, .72, 5),
    "e3": ("action", "403: không phải người duyệt của nhân viên", 2, .22, 6, 230),
    "a5": ("action", "Lưu APPROVED hoặc REJECTED (kèm lý do), báo nhân viên", 2, .72, 6, 280),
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
    "d3": ("decision", "", 3, .5, 8),
    "h4": ("action", "Soát bản nháp đã che thông tin, gửi đi", 4, .5, 8, 180),
    "b3": ("action", "Hỏi AI bên ngoài, trả lời tham khảo", 3, .58, 9, 170),
    "h3": ("action", "Ghi cách xử lý, bấm Xử lý xong", 4, .5, 10, 180),
    "c3": ("action", "RESOLVED, ghi approvals, báo người gửi", 2, .72, 11, 250),
    "a6": ("action", "Xác nhận đóng hoặc mở lại", 0, .5, 12, 190),
    "c4": ("action", "Lưu CLOSED hoặc REOPENED, báo Hỗ trợ IT", 2, .72, 12, 250),
    "x3": ("final", "", 2, .72, 13),
}, [("s", "a1", ""), ("a1", "a2", ""), ("a2", "b1", ""), ("b1", "a3", ""), ("a3", "a4", ""), ("a4", "a5", ""),
    ("a5", "d1", ""), ("d1", "e1", "[không hợp lệ]"), ("d1", "c1", "[hợp lệ]"), ("e1", "x1", ""),
    ("c1", "h1", ""), ("h1", "d2", ""), ("d2", "e2", "[đã có người nhận]"), ("d2", "c2", "[chưa ai nhận]"),
    ("e2", "x2", ""), ("c2", "h2", ""), ("h2", "b2", ""), ("b2", "d3", ""), ("d3", "h4", "[kho không có]"), ("h4", "b3", ""), ("b3", "h3", ""),
    ("d3", "h3", "[có]", [(1085, 742), (1012, 742), (1012, 910), (1230, 910)]), ("h3", "c3", ""), ("c3", "a6", ""),
    ("a6", "c4", ""), ("c4", "x3", "")])

# Giao việc (TeamWorkPage -> TaskService.create / progress / submit / accept / sendBack) and
# the hours logged on it (TimeService.add / review).
swimlane_activity("HD_giao_viec", [("Quản lý", 220), ("Frontend", 240), ("work-service", 540), ("Nhân viên", 260)], {
    "s": ("initial", "", 0, .5, 0),
    "a1": ("action", "Chọn nhân viên, nhập việc, hạn, giờ ước lượng", 0, .5, 1, 200),
    "a2": ("action", "POST /api/work/tasks", 1, .5, 1, 200),
    "d1": ("decision", "", 2, .7, 1),
    "e1": ("action", "400 / 403: hạn đã qua, không phải nhân viên mình quản lý", 2, .24, 0, 230),
    "x1": ("final", "", 1, .85, 0),
    "a3": ("action", "Lưu TODO, ghi task_updates, báo nhân viên", 2, .7, 2, 260),
    "b1": ("action", "Cập nhật tiến độ, ghi giờ làm từng ngày", 3, .46, 2, 200),
    "a4": ("action", "Lưu IN_PROGRESS; giờ làm PENDING", 2, .7, 3, 260),
    "b2": ("action", "Mô tả kết quả, bấm Nộp kết quả", 3, .46, 3, 200),
    "a5": ("action", "Lưu SUBMITTED, báo người giao việc", 2, .7, 4, 260),
    "m1": ("action", "Xem kết quả, nghiệm thu hoặc trả lại", 0, .5, 4, 200),
    "d2": ("decision", "", 2, .7, 5),
    "a7": ("action", "Lưu DONE, báo nhân viên", 2, .7, 6, 260),
    "m2": ("action", "Xác nhận hoặc từ chối giờ làm", 0, .5, 6, 200),
    "a8": ("action", "Lưu CONFIRMED hoặc REJECTED (kèm lý do)", 2, .7, 7, 260),
    "x2": ("final", "", 2, .7, 8),
}, [("s", "a1", ""), ("a1", "a2", ""), ("a2", "d1", ""), ("d1", "e1", "[không hợp lệ]"), ("e1", "x1", ""),
    ("d1", "a3", "[hợp lệ]"), ("a3", "b1", ""), ("b1", "a4", ""), ("a4", "b2", ""), ("b2", "a5", ""), ("a5", "m1", ""),
    ("m1", "d2", ""), ("d2", "b1", "[trả lại, nêu lý do]", [(868, 490), (1254, 490), (1254, 238), (1230, 238)]),
    ("d2", "a7", "[đạt]"), ("a7", "m2", ""), ("m2", "a8", ""), ("a8", "x2", "")])

# Đánh giá định kỳ (EvaluationService.open / assessSelf / review / answer / close).
swimlane_activity("HD_danh_gia", [("Quản trị viên", 220), ("work-service", 460), ("Nhân viên", 230), ("Người chấm", 230)], {
    "s": ("initial", "", 0, .5, 0),
    "a1": ("action", "Đặt tiêu chí, nhập kỳ và hai hạn", 0, .5, 1, 190),
    "d1": ("decision", "", 1, .5, 1),
    "e1": ("action", "400 / 409: thứ tự ngày sai, trùng tên kỳ", 1, .5, 0, 240),
    "x1": ("final", "", 1, .92, 0),
    "a2": ("action", "Tạo bản đánh giá SELF cho từng nhân viên, sao tiêu chí", 1, .5, 2, 270),
    "n1": ("action", "Tự chấm từng tiêu chí, nhận xét", 2, .5, 2, 200),
    "a3": ("action", "Lưu điểm tự chấm, REVIEW, báo người chấm", 1, .5, 3, 270),
    "m1": ("action", "Xem chỉ số tham khảo, chấm 1–5, nhận xét", 3, .5, 3, 200),
    "a4": ("action", "Tính điểm theo trọng số, lưu chỉ số đã xem, FEEDBACK", 1, .5, 4, 270),
    "n2": ("action", "Xem kết quả, đồng ý hoặc nêu lý do", 2, .5, 4, 200),
    "a5": ("action", "Lưu phản hồi, DONE", 1, .5, 5, 270),
    "d2": ("decision", "", 1, .5, 6),
    "q1": ("action", "Đóng kỳ", 0, .5, 7, 190),
    "a6": ("action", "Kỳ CLOSED, chỉ còn xem được", 1, .5, 7, 270),
    "x2": ("final", "", 1, .5, 8),
}, [("s", "a1", ""), ("a1", "d1", ""), ("d1", "e1", "[không hợp lệ]"), ("e1", "x1", ""), ("d1", "a2", "[hợp lệ]"),
    ("a2", "n1", ""), ("n1", "a3", ""), ("a3", "m1", ""), ("m1", "a4", ""), ("a4", "n2", ""), ("n2", "a5", ""),
    ("a5", "d2", ""), ("d2", "m1", "[chưa đồng ý: được chấm lại]", [(480, 574), (1075, 574), (1075, 346)]),
    ("d2", "q1", "[đồng ý]", [(440, 574), (125, 574), (125, 634)]), ("q1", "a6", ""), ("a6", "x2", "")])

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


# leave_requests.status (LeaveService): a PENDING request is decided; the employee cancels it
# while it waits, or an approved one before it starts.
state_diagram("TT_don_nghi", {
    "i": ("initial", "", 20, 120, 0, 0),
    "pend": ("state", "PENDING (chờ duyệt)", 200, 100, 210, 60),
    "ko": ("state", "REJECTED", 700, 0, 180, 60),
    "ok": ("state", "APPROVED", 700, 100, 180, 60),
    "cx": ("state", "CANCELLED", 700, 240, 180, 60),
    "f": ("final", "", 1110, 118, 0, 0),
}, [("i", "pend", "gửi đơn hợp lệ"),
    ("pend", "ko", "người duyệt từ chối, nêu lý do", [(380, 100), (380, 30), (700, 30)]),
    ("pend", "ok", "người duyệt chấp thuận"),
    ("pend", "cx", "nhân viên hủy", [(380, 160), (380, 270), (700, 270)]),
    ("ok", "cx", "nhân viên hủy trước ngày nghỉ", [(790, 160), (790, 240)]),
    ("ok", "f", ""), ("ko", "f", "", [(880, 30), (1122, 30), (1122, 118)]),
    ("cx", "f", "", [(880, 270), (1122, 270), (1122, 142)])])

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

# work_tasks.status (TaskService).
state_diagram("TT_cong_viec", {
    "i": ("initial", "", 10, 60, 0, 0),
    "todo": ("state", "TODO (mới giao)", 70, 40, 180, 60),
    "prog": ("state", "IN_PROGRESS", 430, 40, 180, 60),
    "sub": ("state", "SUBMITTED", 800, 40, 180, 60),
    "done": ("state", "DONE", 800, 240, 180, 60),
    "cx": ("state", "CANCELLED", 430, 240, 180, 60),
    "f1": ("final", "", 1050, 258, 0, 0),
    "f2": ("final", "", 508, 370, 0, 0),
}, [("i", "todo", ""), ("todo", "prog", "cập nhật tiến độ"),
    ("prog", "sub", "nộp kết quả", [(610, 60), (800, 60)]),
    ("sub", "prog", "trả lại, nêu lý do", [(800, 85), (610, 85)]),
    ("sub", "done", "nghiệm thu", [(890, 100), (890, 240)]),
    ("todo", "cx", "quản lý hủy", [(160, 100), (160, 270), (430, 270)]),
    ("prog", "cx", "quản lý hủy", [(520, 100), (520, 240)]),
    ("todo", "sub", "nộp kết quả", [(160, 40), (160, 8), (890, 8), (890, 40)]),
    ("sub", "cx", "quản lý hủy", [(830, 100), (830, 170), (580, 170), (580, 240)]),
    ("done", "f1", ""), ("cx", "f2", "")])

# evaluations.status (EvaluationService); the period closing ends every evaluation.
state_diagram("TT_danh_gia", {
    "i": ("initial", "", -20, 130, 0, 0),
    "self": ("state", "SELF (chờ tự đánh giá)", 70, 110, 220, 60),
    "rev": ("state", "REVIEW (chờ chấm)", 500, 110, 200, 60),
    "fb": ("state", "FEEDBACK (chờ phản hồi)", 900, 110, 230, 60),
    "done": ("state", "DONE", 900, 310, 230, 60),
    "f": ("final", "", 588, 328, 0, 0),
}, [("i", "self", "mở kỳ"), ("self", "rev", "nhân viên tự đánh giá"), ("rev", "fb", "người chấm gửi điểm"),
    ("self", "fb", "quá hạn tự đánh giá, người chấm gửi điểm", [(180, 110), (180, 50), (1015, 50), (1015, 110)]),
    ("fb", "done", "nhân viên phản hồi", [(1070, 170), (1070, 310)]),
    ("done", "fb", "chưa đồng ý: chấm lại", [(960, 310), (960, 170)]),
    ("done", "f", "đóng kỳ đánh giá")])

# ---------------------------------------------------------------------------
# deployment (docker-compose.yml)
# ---------------------------------------------------------------------------
# Five columns, as wide as the page at 4 pt. Under the services one trunk for each kind of
# call: JDBC to PostgreSQL, AMQP to RabbitMQ, REST to ai-service. The optional Jaeger
# container (profile "tracing") is left to the text.
d = p.diagram("TK_trien_khai", "DeploymentDiagram")
client = d.add(Shape(p.el("Node", "Máy người dùng"), 10, 10, 260, 120))
browser = d.add(Shape(p.el("Component", "Trình duyệt (React SPA)"), 25, 50, 200, 62), client)
host = d.add(Shape(p.el("Node", "Máy chủ Docker (docker-compose)"), 10, 160, 1560, 720))
C = {}


def box(key, label, x, y, w=250, h=62):
    C[key] = d.add(Shape(p.el("Component", label), x, y, w, h), host)


X = {k: 35 + i * 307 for i, k in enumerate(("id", "doc", "as", "wp", "wk"))}
box("fe", "frontend: Nginx :3000", X["id"], 205)
box("gw", "api-gateway :8080", X["as"], 205)
for key, label in (("id", "identity-service :8081"), ("doc", "document-service :8082"),
                   ("as", "assistant-service :8083"), ("wp", "workplace-service :8084"), ("wk", "work-service :8085")):
    box(key, label, X[key], 380)
for key, label, i in (("pg", "postgres 15 :5432 (5 CSDL)", 0), ("vol", "volume backend_uploads", 1),
                      ("mq", "rabbitmq 4.4 :5672", 2), ("ai", "ai-service :8001", 3), ("rd", "redis 7 :6379", 4),
                      ("wvol", "volume workplace_uploads", 5)):
    box(key, label, 35 + i * 257, 620, 230)
for key, label, i in (("qd", "qdrant :6333", 1), ("n4", "neo4j 5.26 :7687", 2), ("ol", "ollama :11434", 3),
                      ("hf", "volume huggingface_cache", 4)):
    box(key, label, 35 + i * 257, 785, 230)


def link(a, b, label, pts, lxy=None):
    A, B = browser if a is None else C[a], C[b]
    d.connect(p.rel("Dependency", A.el, B.el, label), A, B, points=pts, label_xy=lxy)


def under(key, dx):                     # a point on the bottom edge of a service
    return X[key] + dx


link(None, "fe", "HTTP :3000", [(125, 112), (125, 160), (125, 205)], (133, 135))
link("fe", "gw", "/api, /ws", [(285, 236), (649, 236)], (430, 212))
for k in X:
    x = under(k, 125)
    link("gw", k, "HTTP" if k == "as" else "", [(774, 267), (774, 300), (x, 300), (x, 380)] if k != "as"
         else [(774, 267), (774, 330), (774, 380)], (782, 305))
link("wp", "id", "/internal/users", [(under("wp", 40), 380), (under("wp", 40), 355), (under("id", 210), 355), (under("id", 210), 380)],
     (under("doc", 160), 335))
link("wk", "id", "/internal/users", [(under("wk", 60), 380), (under("wk", 60), 325), (under("id", 165), 325), (under("id", 165), 380)],
     (under("doc", 160), 305))
link("wk", "wp", "/internal/work-feed", [(under("wk", 30), 380), (under("wk", 30), 360), (under("wp", 190), 360), (under("wp", 190), 380)],
     (under("wp", 170), 340))
cx = lambda k: C[k].x + 115  # noqa: E731
for k in X:
    link(k, "pg", "JDBC" if k == "id" else "", [(under(k, 40), 442), (under(k, 40), 480), (cx("pg") - 70, 480), (cx("pg") - 70, 620)],
         (cx("pg") - 62, 585))
    link(k, "mq", "AMQP" if k == "as" else "", [(under(k, 90), 442), (under(k, 90), 510), (cx("mq"), 510), (cx("mq"), 620)],
         (cx("mq") + 8, 585))
for k in ("doc", "as", "wp"):
    link(k, "ai", "REST /api/v1" if k == "as" else "", [(under(k, 140), 442), (under(k, 140), 540), (cx("ai"), 540), (cx("ai"), 620)],
         (cx("ai") + 8, 585))
link("doc", "vol", "tệp gốc", [(under("doc", 190), 442), (under("doc", 190), 570), (cx("vol"), 570), (cx("vol"), 620)], (cx("vol") + 8, 585))
link("as", "rd", "bộ đệm", [(under("as", 190), 442), (under("as", 190), 570), (cx("rd"), 570), (cx("rd"), 620)], (cx("rd") + 8, 585))
link("wp", "wvol", "tệp đính kèm", [(under("wp", 190), 442), (under("wp", 190), 555), (cx("wvol"), 555), (cx("wvol"), 620)],
     (cx("wvol") + 8, 585))
for k, label, dx, y in (("qd", "HTTP", -75, 735), ("n4", "Bolt", -35, 715), ("ol", "HTTP (LLM)", 0, 735), ("hf", "mô hình", 50, 735)):
    a, b = cx("ai") + dx, cx(k)
    link("ai", k, label, [(a, 682), (a, y), (b, y), (b, 785)] if a != b else [(a, 682), (a, y), (b, 785)], (b + 8, 755))


# ---------------------------------------------------------------------------
# NoSQL storage design (orange): Neo4j graph schema, Qdrant collection, Redis key
# ---------------------------------------------------------------------------
def nosql_table(d, name, cols, x, y, w=260):
    t = p.el("DBTable", name)
    out = {}
    for cname, ctype, length, pk in cols:
        out[cname] = p.el("DBColumn", cname, parent=t, type=ctype, length=length, primaryKey=pk, nullable=False)
    return d.add(Shape(t, x, y, w, 26 + 19 * len(cols), fill=ORANGE)), out


V, I, F, B, TX, UID = "varchar", "integer", "float", "bit", "clob", "char"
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
