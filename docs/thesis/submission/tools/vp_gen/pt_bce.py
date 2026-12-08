"""Analysis class diagrams, drawn as the course method asks (softwaredesign.home.blog,
"Biểu đồ lớp modul phân tích" and "Lớp thực thể phân tích"):

* one diagram per function, with only boundary classes and entity classes, no control
  class, no actor, no stereotype, no note;
* a boundary class is one screen (a React page, panel or dialog); its attributes are the
  screen's components, prefixed in (typed in), out (shown) or sub (submits), named as the
  code names them; a boundary class has no method;
* a method sits on the entity class its result (else its input) concerns, named as the
  code method that carries it out (a Service, Repository or ai-service function: OPS
  below records which), written as name() only;
* attributes have no type and no id; an association is named by the field or relation
  that holds it and carries its multiplicities;
* the relations among entities come from one list (RELS), so each function's diagram
  shows exactly the relations of the whole-system entity diagram (PT_4) among its classes.

Everything is data (SCREENS, ENT, RELS, MODULES) so that verify_diagrams.py can check each
name against the code. Connectors are routed here (fix_vp_svg.ROUTED_BY_HAND).
"""
from __future__ import annotations

import functools

import classgen
from classgen import ClassDiagram, estimate
from code_model import ClassModel, Member


FONT = 13

# --------------------------------------------------------------------------- screens
# name: (file under frontend/src, components). A component is (prefix, code name):
# the code name is a form field, a state or query variable, or the action behind a
# button (its handler, its mutation or the function it calls).
SCREENS = {
    "LeavePage": ("pages/LeavePage.tsx", [("in", "range"), ("in", "reason"), ("in", "statusFilter"),
                                          ("out", "balance"), ("out", "filteredLeaves"),
                                          ("sub", "create"), ("sub", "cancel")]),
    "ApprovalsPage": ("pages/ApprovalsPage.tsx", [("out", "pending"), ("out", "history"),
                                                  ("in", "comment"), ("sub", "decision")]),
    "UploadPage": ("pages/UploadPage.tsx", [("in", "documentCode"), ("in", "title"), ("in", "category"),
                                            ("in", "authority"), ("in", "sensitivity"), ("in", "allowedRoles"),
                                            ("in", "ownerEmail"), ("in", "file"), ("out", "task"),
                                            ("sub", "upload")]),
    "ReviewQueuePage": ("pages/ReviewQueuePage.tsx", [("out", "pending"), ("sub", "approve")]),
    "GovernancePanel": ("components/documents/GovernancePanel.tsx", [("in", "reason"), ("sub", "approve"),
                                                                     ("sub", "reject")]),
    "ChatPage": ("pages/ChatPage.tsx", [("in", "input"), ("out", "messages"), ("out", "sessions"),
                                        ("sub", "send"), ("sub", "rate"), ("sub", "startNewChat"),
                                        ("sub", "selectSession"), ("sub", "openCitation")]),
    "CitationModal": ("components/citations/CitationList.tsx", [("in", "citation"), ("out", "pdf"),
                                                                ("sub", "onClose")]),
    "LoginPage": ("pages/LoginPage.tsx", [("in", "email"), ("in", "password"), ("in", "note"),
                                          ("out", "error"), ("sub", "submit"), ("sub", "sendForgot")]),
    "ChangePasswordForm": ("components/account/ChangePasswordForm.tsx",
                           [("in", "currentPassword"), ("in", "newPassword"), ("in", "confirmPassword"),
                            ("out", "error"), ("sub", "submit")]),
    "TicketsPage": ("pages/TicketsPage.tsx", [("in", "title"), ("in", "description"), ("in", "category"),
                                              ("in", "priority"), ("in", "attachment"), ("out", "classification"),
                                              ("out", "filtered"), ("sub", "create"), ("sub", "classify"),
                                              ("sub", "reopen")]),
    "TicketQueuePage": ("pages/TicketQueuePage.tsx", [("in", "query"), ("in", "priorityFilter"),
                                                      ("in", "category"), ("in", "priority"), ("in", "comment"),
                                                      ("in", "note"), ("out", "filtered"), ("sub", "assign"),
                                                      ("sub", "reclassify"), ("sub", "resolve"), ("sub", "close")]),
}

# --------------------------------------------------------------------------- entities
# The fields of the JPA entities (the Neo4j node for Claim and AgentRule), without ids;
# the same list in every diagram.
ENT = {
    "User": ["fullName", "email", "password", "role", "department", "manager", "active", "mustChangePassword"],
    "PasswordResetRequestEntity": ["note", "status", "requestedAt", "resolutionNote"],
    "DocumentEntity": ["documentCode", "title", "category", "authority", "sensitivity", "allowedRoles",
                       "lifecycleStatus"],
    "DocumentVersionEntity": ["versionNumber", "fileName", "fileHash", "status", "reviewStatus", "reviewNote",
                              "current"],
    "DocumentChunkEntity": ["chunkIndex", "content", "pageStart", "pageEnd", "sectionPath", "highlightJson"],
    "IngestionTaskEntity": ["kind", "status", "step", "message"],
    "ChatSessionEntity": ["title", "scope", "updatedAt"],
    "ChatMessageEntity": ["question", "answer", "status", "modelUsed", "verified", "feedback"],
    "ChatCitationEntity": ["citationIndex", "title", "pages", "snippet", "sourceUri"],
    "AiAuditLogEntity": ["action", "queryText", "status", "modelUsed", "latencyMs"],
    "QaSuggestionEntity": ["question", "answer", "status"],
    "Claim": ["attribute", "value", "status", "confidence"],
    "AgentRule": ["priority", "action", "description"],
    "LeaveRequestEntity": ["startDate", "endDate", "totalDays", "unpaidDays", "reason", "status",
                           "decisionComment"],
    "ApprovalEntity": ["requestType", "decision", "comment", "createdAt"],
    "NotificationEntity": ["title", "body", "href", "read"],
    "TicketEntity": ["ticketCode", "title", "description", "category", "priority", "aiCategory", "status",
                     "resolutionNote", "attachmentName"],
}

# Analysis attribute -> the code field holding it, where the names differ: the direct
# manager is a reference to a User, kept in managerId.
CODE_FIELD = {("User", "manager"): "managerId"}

# (whole or source, target, its multiplicity, target multiplicity, name, aggregation on the first)
RELS = [
    ("QaSuggestionEntity", "ChatMessageEntity", "0..1", "1", "messageId", ""),
    ("ChatMessageEntity", "ChatCitationEntity", "1", "0..*", "messageId", "Composited"),
    ("ChatCitationEntity", "DocumentChunkEntity", "0..*", "1", "chunkId", ""),
    ("DocumentChunkEntity", "Claim", "1", "0..*", "ASSERTS", ""),
    ("ChatSessionEntity", "ChatMessageEntity", "1", "0..*", "sessionId", "Composited"),
    ("DocumentVersionEntity", "DocumentChunkEntity", "1", "0..*", "versionId", "Composited"),
    ("DocumentVersionEntity", "IngestionTaskEntity", "1", "0..*", "versionId", ""),
    ("DocumentEntity", "DocumentVersionEntity", "1", "1..*", "documentId", "Composited"),
    ("User", "ChatSessionEntity", "1", "0..*", "userEmail", ""),
    ("User", "DocumentEntity", "0..1", "0..*", "ownerEmail", ""),
    ("User", "DocumentVersionEntity", "1", "0..*", "createdById", ""),
    ("User", "DocumentVersionEntity", "0..1", "0..*", "reviewedBy", ""),
    ("User", "PasswordResetRequestEntity", "1", "0..*", "userId", ""),
    ("User", "AiAuditLogEntity", "1", "0..*", "userEmail", ""),
    ("User", "NotificationEntity", "1", "0..*", "userId", ""),
    ("User", "LeaveRequestEntity", "1", "0..*", "user", ""),
    ("User", "LeaveRequestEntity", "0..1", "0..*", "approver", ""),
    ("User", "ApprovalEntity", "1", "0..*", "actor", ""),
    ("User", "TicketEntity", "1", "0..*", "requester", ""),
    ("User", "TicketEntity", "0..1", "0..*", "assignee", ""),
    ("LeaveRequestEntity", "ApprovalEntity", "1", "0..*", "requestId", "Composited"),
    ("TicketEntity", "ApprovalEntity", "1", "0..*", "requestId", "Composited"),
]

# --------------------------------------------------------------------------- functions
# screens, the screen links (one screen opens the other), which entities each screen
# shows or changes, and the methods: entity -> [(method, Class.method carrying it out)].
MODULES = {
    "PT_6_bce_nghi_phep": dict(
        screens=["LeavePage", "ApprovalsPage"], nav=[],
        uses={"LeavePage": ["LeaveRequestEntity"], "ApprovalsPage": ["LeaveRequestEntity", "ApprovalEntity"]},
        entities=["NotificationEntity", "User", "LeaveRequestEntity", "ApprovalEntity"],
        ops={"LeaveRequestEntity": [("list", "LeaveService.list"), ("balance", "LeaveService.balance"),
                                    ("countWorkingDays", "LeaveService.countWorkingDays"),
                                    ("overlaps", "LeaveRequestRepository.overlaps"),
                                    ("create", "LeaveService.create"), ("cancel", "LeaveService.cancel"),
                                    ("approve", "LeaveService.approve"), ("reject", "LeaveService.reject")],
             "User": [("canDecide", "LeaveService.canDecide"), ("approversOf", "NotificationService.approversOf")],
             "ApprovalEntity": [("record", "ApprovalLog.record"), ("history", "ApprovalLog.history")],
             "NotificationEntity": [("notifyUser", "NotificationService.notifyUser")]}),
    "PT_2_bce_nap_tai_lieu": dict(
        screens=["UploadPage", "ReviewQueuePage", "GovernancePanel"], nav=[("ReviewQueuePage", "GovernancePanel")],
        uses={"UploadPage": ["DocumentEntity", "IngestionTaskEntity"], "ReviewQueuePage": ["DocumentVersionEntity"],
              "GovernancePanel": ["DocumentVersionEntity"]},
        entities=["DocumentEntity", "DocumentVersionEntity", "DocumentChunkEntity", "IngestionTaskEntity"],
        ops={"DocumentEntity": [("upload", "DocumentService.upload")],
             "DocumentVersionEntity": [("store", "DocumentService.store"),
                                       ("uploadVersion", "DocumentService.uploadVersion"),
                                       ("retry", "DocumentService.retry"), ("pending", "DocumentReviewService.pending"),
                                       ("approve", "DocumentReviewService.approve"),
                                       ("reject", "DocumentReviewService.reject"),
                                       ("markCurrent", "IngestionService.markCurrent")],
             "DocumentChunkEntity": [("buildAiChunks", "IngestionService.buildAiChunks"),
                                     ("dropSupersededVectors", "IngestionService.dropSupersededVectors")],
             "IngestionTaskEntity": [("status", "DocumentService.status"), ("submit", "IngestionQueue.submit"),
                                     ("sweep", "IngestionQueue.sweep"), ("process", "IngestionService.process"),
                                     ("publish", "IngestionService.publish")]}),
    "PT_1_bce_hoi_dap": dict(
        screens=["ChatPage", "CitationModal"], nav=[("ChatPage", "CitationModal")],
        uses={"ChatPage": ["ChatSessionEntity", "ChatMessageEntity", "ChatCitationEntity"],
              "CitationModal": ["DocumentChunkEntity"]},
        entities=["AiAuditLogEntity", "ChatSessionEntity", "ChatMessageEntity", "ChatCitationEntity",
                  "DocumentChunkEntity", "Claim", "AgentRule"],
        ops={"ChatSessionEntity": [("mySessions", "ChatHistoryService.mySessions"),
                                   ("session", "ChatHistoryService.session")],
             "ChatMessageEntity": [("ask", "ChatHistoryService.ask"), ("contextOf", "ChatHistoryService.contextOf"),
                                   ("feedback", "ChatHistoryService.feedback")],
             "DocumentChunkEntity": [("retrieve_hits", "RAGService.retrieve_hits"),
                                     ("renderChunkPdf", "DocumentService.renderChunkPdf")],
             "Claim": [("attribute_values", "Neo4jStore.attribute_values")],
             "AgentRule": [("select_agent_rule", "Neo4jStore.select_agent_rule")],
             "AiAuditLogEntity": [("audit", "AiGatewayService.audit")]}),
    "PT_5_bce_dang_nhap": dict(
        screens=["LoginPage", "ChangePasswordForm"], nav=[("LoginPage", "ChangePasswordForm")],
        uses={"LoginPage": ["User", "PasswordResetRequestEntity"], "ChangePasswordForm": ["User"]},
        entities=["User", "PasswordResetRequestEntity"],
        ops={"User": [("login", "AuthService.login"), ("generateToken", "JwtService.generateToken"),
                      ("verify", "JwtService.verify"), ("check", "PasswordPolicy.check"),
                      ("changePassword", "ProfileService.changePassword")],
             "PasswordResetRequestEntity": [("request", "PasswordResetService.request")]}),
    "PT_7_bce_yeu_cau_it": dict(
        screens=["TicketsPage", "TicketQueuePage"], nav=[],
        uses={"TicketsPage": ["TicketEntity"], "TicketQueuePage": ["TicketEntity", "ApprovalEntity"]},
        entities=["NotificationEntity", "User", "TicketEntity", "ApprovalEntity"],
        ops={"TicketEntity": [(m, f"TicketService.{m}") for m in
                              ("list", "classify", "create", "attach", "assign", "suggestions", "reclassify",
                               "resolve", "close", "reopen")],
             "ApprovalEntity": [("record", "ApprovalLog.record"), ("history", "ApprovalLog.history")],
             "NotificationEntity": [("notifyUser", "NotificationService.notifyUser")]}),
}


def boundary(name: str) -> ClassModel:
    comps = [Member(f"{pre}{code[0].upper()}{code[1:]}", "", "private") for pre, code in SCREENS[name][1]]
    return ClassModel(name, "", comps, [])


def entity(name: str, ops=()) -> ClassModel:
    return ClassModel(name, "", [Member(a, "", "private") for a in ENT[name]],
                      [Member(op, "", "public") for op, _ in ops])


def E(name, *_):
    """The whole-system diagram (PT_4) shows each entity with its attributes only."""
    return entity(name)


class Analysis:
    """One BCE class diagram: rows of classes, connectors routed orthogonally."""

    def __init__(self, project, name):
        self.cd = ClassDiagram(project, name, font=FONT)
        self.p = project
        self.s = self.cd.shapes

    # ---------------------------------------------------------------- shapes
    # VP fits an «Entity» box to its text: about 0.84 of classgen's estimate at this font
    # (measured on PT_4: NhanVien 206/245, TaiLieu 179/218, PhienBanTaiLieu 203/238), so
    # link ends at a fraction of the estimate fall off the box. Other boxes keep the
    # estimate: a narrower «enumeration» box wraps its title and spills its last
    # literal, and a boundary drawn narrower than VP's box moves its actor link.
    FIT_W = {"Entity": 0.85, "": 0.80}

    def size(self, m: ClassModel):
        w, h = estimate(m, m.stereotype, True, FONT)
        # never narrower than the bold class name: a narrower box wraps the name, its
        # header grows and the last attribute spills out of the box
        return max(int(w * self.FIT_W.get(m.stereotype, 1.0)), int(len(m.name) * 8.2 + 26)), h

    def row(self, y, items, x0=10, gap=60):
        """items: (key, model) or (key, model, dx); classes left to right from x0."""
        x = x0
        for it in items:
            key, m = it[0], it[1]
            x += it[2] if len(it) > 2 else 0
            w, h = self.size(m)
            self.cd.cls(key, m, x, y, w, h, stereotype=m.stereotype)
            x += w + gap
        return x - gap

    def at(self, key, m, x, y):
        w, h = self.size(m)
        return self.cd.cls(key, m, x, y, w, h, stereotype=m.stereotype)

    def bottom(self, *keys):
        return max(self.s[k].y + self.s[k].h for k in keys)

    # Visual Paradigm fits each box to its text, often narrower than our width: an
    # anchor near the right edge would fall outside the box and the line would slant.
    ANCHOR_SCALE = 0.85

    def x(self, key, frac):
        s = self.s[key]
        return int(s.x + s.w * frac * self.ANCHOR_SCALE)

    # ------------------------------------------------------------- connectors
    def _assoc(self, conn, a_end, b_end, agg):
        rel = self.p.relations[-1]
        rel.mult = (a_end[1], b_end[1])
        rel.ends = ({"role": a_end[0], **({"agg": agg} if agg else {})}, {"role": b_end[0]})
        return conn

    def dep(self, a, b, level, af=0.5, bf=0.5, label=""):
        """Dependency from the bottom of a to the top of b, horizontal run at y=level."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        # a straight run keeps its bend point: VP re-anchors a two-point connector
        pts = [(ax, sa.y + sa.h), (ax, level), (bx, level), (bx, sb.y)] if ax != bx else \
            [(ax, sa.y + sa.h), (ax, level), (bx, sb.y)]
        return self.cd.link("Dependency", a, b, label, points=pts)

    def up(self, a, b, af=0.5, bf=0.5):
        """Dependency from the top of a to the bottom of b (b above a)."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        mid = (sa.y + sb.y + sb.h) // 2
        pts = [(ax, sa.y), (ax, mid), (bx, mid), (bx, sb.y + sb.h)] if ax != bx else \
            [(ax, sa.y), (ax, mid), (bx, sb.y + sb.h)]
        return self.cd.link("Dependency", a, b, points=pts)

    def bus(self, a, targets, level, af=0.5, bf=0.5):
        """Dependencies from one point under a to the tops of several targets: they share
        the drop from a and the run at y=level, then branch down (a tree of arrows)."""
        return [self.dep(a, t, level, af, bf) for t in targets]

    def over(self, a, b, level, af=0.5, bf=0.5, kind="Dependency"):
        """a, b in one row: up from the top of a at af, across at y=level, down into the
        top of b at bf (VP moves a horizontal link between fitted classes)."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        pts = [(ax, sa.y), (ax, level), (bx, level), (bx, sb.y)]
        return self.cd.link(kind, a, b, points=pts)

    def path(self, a, b, pts, a_end=("", ""), b_end=("", ""), name="", agg="", label_at=None):
        """Association along the given points; the name is written at label_at (the
        left end of the text) or above the middle of the longest horizontal run."""
        conn = self.cd.link("Association", a, b, name, points=pts)
        if name:
            if label_at is None:
                runs = [(abs(p[0] - q[0]), p, q) for p, q in zip(pts, pts[1:]) if p[1] == q[1]]
                if runs:
                    _, p, q = max(runs)
                    label_at = ((p[0] + q[0]) // 2 - int(3.7 * len(name)) - 8, p[1] - 19)
                else:
                    label_at = (pts[0][0] + 8, (pts[0][1] + pts[-1][1]) // 2 - 10)
            conn.label_xy = label_at
        return self._assoc(conn, a_end, b_end, agg)

    def above(self, a, b, level, af, bf, a_end=("", ""), b_end=("", ""), name="", agg=""):
        """a, b in one (not the first) row: up from the top of a, along y=level, down into b."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        return self.path(a, b, [(ax, sa.y), (ax, level), (bx, level), (bx, sb.y)], a_end, b_end, name, agg)

    def elbow(self, a, b, level, af, bf, a_end=("", ""), b_end=("", ""), name="", agg=""):
        """a in a higher row: down from its bottom, along y=level, down into the top of b."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        pts = [(ax, sa.y + sa.h), (ax, level), (bx, level), (bx, sb.y)] if ax != bx else \
            [(ax, sa.y + sa.h), (ax, level), (bx, sb.y)]
        return self.path(a, b, pts, a_end, b_end, name, agg)

    def fan(self, src, links, top, step=34, lo=0.06, hi=0.94):
        """Associations from the bottom of src to the tops of classes in the row below.
        links: (target, src_end, target_end, name, agg, target_frac). Sources are spread
        over the bottom of src in the order of the targets; a link to the left of its
        source runs lower the nearer its target is to src (and likewise on the right), so
        that no two links cross."""
        s = self.s[src]
        links = sorted(links, key=lambda l: self.x(l[0], l[5]))
        n = len(links)
        xs = [int(s.x + s.w * (lo + (hi - lo) * i / max(1, n - 1))) for i in range(n)]
        left = [i for i in range(n) if self.x(links[i][0], links[i][5]) < xs[i] - 4]
        right = [i for i in range(n) if self.x(links[i][0], links[i][5]) > xs[i] + 4]
        level = {}
        for rank, i in enumerate(left):                 # leftmost target: highest run
            level[i] = top + rank * step
        for rank, i in enumerate(reversed(right)):      # rightmost target: highest run
            level[i] = top + rank * step
        out = []
        for i, (t, se, te, name, agg, tf) in enumerate(links):
            st = self.s[t]
            tx = self.x(t, tf)
            if i in level:
                pts = [(xs[i], s.y + s.h), (xs[i], level[i]), (tx, level[i]), (tx, st.y)]
                lab = None
            else:                                       # straight down (kept bend point)
                mid = (s.y + s.h + st.y) // 2
                pts = [(xs[i], s.y + s.h), (xs[i], mid), (xs[i], st.y)]
                lab = (xs[i] + 8, mid - 10)
            out.append(self.path(src, t, pts, se, te, name, agg, label_at=lab))
        return out

    def drop(self, a, b, x, level, bf=0.5):
        """Dependency from the bottom of a at column x, down to y=level, across to b at bf,
        down into its top: for a target in a lower row, passing beside the row between."""
        sa, sb = self.s[a], self.s[b]
        bx = self.x(b, bf)
        pts = [(x, sa.y + sa.h), (x, level), (bx, level), (bx, sb.y)]
        return self.cd.link("Dependency", a, b, points=pts)

    def under(self, a, b, depth, af, bf, a_end=("", ""), b_end=("", ""), name="", agg="", kind="Association"):
        """a, b in one row: down from a at af, along y=depth, up into b at bf."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        pts = [(ax, sa.y + sa.h), (ax, depth), (bx, depth), (bx, sb.y + sb.h)]
        conn = self.cd.link(kind, a, b, name, points=pts)
        if name:
            conn.label_xy = ((ax + bx) // 2 - int(3.7 * len(name)) - 8, depth - 19)
        return self._assoc(conn, a_end, b_end, agg) if kind == "Association" else conn

    def vertical(self, a, b, af=0.5, a_end=("", ""), b_end=("", ""), name="", agg="", kind="Association"):
        """a above b: straight down from the bottom of a to the top of b."""
        sa, sb = self.s[a], self.s[b]
        x = self.x(a, af)
        mid = (sa.y + sa.h + sb.y) // 2      # a bend point: VP re-anchors a two-point line
        conn = self.cd.link(kind, a, b, name, points=[(x, sa.y + sa.h), (x, mid), (x, sb.y)])
        if name:
            conn.label_xy = (x + 8, mid - 10)
        return self._assoc(conn, a_end, b_end, agg) if kind == "Association" else conn

    def loop(self, a, a_end, b_end, f0=0.06, f1=0.24, rise=30):
        """Self association over the top edge of a."""
        s = self.s[a]
        x0, x1 = self.x(a, f0), self.x(a, f1)
        pts = [(x0, s.y), (x0, s.y - rise), (x1, s.y - rise), (x1, s.y)]
        return self._assoc(self.cd.link("Association", a, a, points=pts), a_end, b_end, "")



# ------------------------------------------------------------------ Nghỉ phép

def spread(n, lo=0.2, hi=0.8):
    return [0.5] if n == 1 else [lo + (hi - lo) * i / (n - 1) for i in range(n)]


def function_diagram(p, name):
    """Row 1: the screens; row 2: the entities. Screen links run over row 1, screen-to-
    entity links in the gap between the rows (one level each, shortest highest), entity
    relations under row 2 (one level each, shortest highest)."""
    spec = MODULES[name]
    a = Analysis(p, name)
    screens, ents = spec["screens"], spec["entities"]
    y1 = 10
    a.row(y1, [(s, boundary(s)) for s in screens], gap=90)
    b1 = a.bottom(*screens)
    links = [(s, e) for s in screens for e in spec["uses"].get(s, [])]
    y2 = b1 + 60 + 24 * len(links)
    a.row(y2, [(e, entity(e, spec["ops"].get(e, []))) for e in ents], gap=80)
    b2 = a.bottom(*ents)
    cx = lambda k: a.x(k, 0.5)
    # screen links, just under row 1, above the screen-to-entity runs
    for i, (s1, s2) in enumerate(spec["nav"]):
        a.under(s1, s2, b1 + 14 + 8 * i, 0.9, 0.1)
    # screen -> entity
    out = {s: sorted([e for s2, e in links if s2 == s], key=cx) for s in screens}
    inc = {e: sorted([s for s, e2 in links if e2 == e], key=cx) for e in ents}
    sfrac = {(s, e): f for s in screens for e, f in zip(out[s], spread(len(out[s]), 0.15, 0.85))}
    efrac = {(s, e): f for e in ents for s, f in zip(inc[e], spread(len(inc[e]), 0.15, 0.5))}
    order = sorted(links, key=lambda l: abs(a.x(l[0], sfrac[l]) - a.x(l[1], efrac[l])))
    for k, (s, e) in enumerate(order):
        sx, ex = a.x(s, sfrac[(s, e)]), a.x(e, efrac[(s, e)])
        ss, se = a.s[s], a.s[e]
        if abs(sx - ex) < 4:
            pts = [(sx, ss.y + ss.h), (sx, (ss.y + ss.h + se.y) // 2), (sx, se.y)]
        else:
            lvl = b1 + 40 + 24 * k
            pts = [(sx, ss.y + ss.h), (sx, lvl), (ex, lvl), (ex, se.y)]
        a.path(s, e, pts)
    # entity relations among this function's entities, exactly as in RELS
    rels = [r for r in RELS if r[0] in ents and r[1] in ents]
    ends = {}
    for r in rels:
        if r[0] == r[1]:
            continue
        ends.setdefault(r[0], []).append((r, 0, cx(r[1])))
        ends.setdefault(r[1], []).append((r, 1, cx(r[0])))
    frac = {}
    for e, lst in ends.items():
        lst.sort(key=lambda t: t[2])
        for (r, side, _), f in zip(lst, spread(len(lst), 0.1, 0.65)):
            frac[(id(r), side)] = f
    pairs = [r for r in rels if r[0] != r[1]]
    pairs.sort(key=lambda r: abs(a.x(r[0], frac[(id(r), 0)]) - a.x(r[1], frac[(id(r), 1)])))
    for k, r in enumerate(pairs):
        a.under(r[0], r[1], b2 + 30 + 34 * k, frac[(id(r), 0)], frac[(id(r), 1)],
                ("", r[2]), ("", r[3]), r[4], agg=r[5])
    for r in rels:
        if r[0] == r[1]:
            # Visual Paradigm draws its own loop for a self association: no route given
            a._assoc(a.cd.link("Association", r[0], r[0], r[4], points=None), ("", r[2]), ("", r[3]), "")
    return a.cd


def _fn(name):
    def build(p):
        return function_diagram(p, name)
    build.__name__ = name
    return build


def pt_entities(p):
    """Every entity class of the five analysis diagrams in one picture: key attributes
    only (the full lists are in PT_1, PT_2, PT_5, PT_6, PT_7), every association named by
    the field or the Neo4j relationship that holds it. Sources as in those diagrams, plus
    assistant-service chat/QaSuggestionEntity (PENDING, ACCEPTED, REJECTED). User is one
    class here: identity-service owns it, workplace-service keeps a copy."""
    a = Analysis(p, "PT_4_lop_thuc_the")
    # row 1: answering and knowledge
    a.row(10, [
        ("dx", E("QaSuggestionEntity", ["question: String", "answer: String", "status: String",
                                        "reviewedBy: String"])),
        ("tn", E("ChatMessageEntity", ["question: String", "answer: String", "status: String",
                                       "feedback: Integer [0..1]"])),
        ("td", E("ChatCitationEntity", ["citationIndex: Integer", "pages: String", "snippet: String"])),
        ("dt", E("DocumentChunkEntity", ["chunkId: String", "content: String", "pageStart: Integer",
                                         "sectionPath: String"])),
        ("dk", E("Claim", ["attribute: String", "value: String", "status: String"])),
        ("tv", E("IngestionTaskEntity", ["kind: Kind", "status: String", "step: Integer"])),
        ("ar", E("AgentRule")),
    ], x0=10, gap=70)
    r1 = ["dx", "tn", "td", "dt", "dk", "tv", "ar"]
    b1 = a.bottom(*r1)

    # row 2: the hub; ChatSessionEntity under ChatMessageEntity, the version under the task
    y2 = b1 + 190
    tn = a.s["tn"]
    ph_m = E("ChatSessionEntity", ["title: String", "scope: String", "createdAt: DateTime"])
    a.at("ph", ph_m, tn.x + tn.w // 2 - int(a.size(ph_m)[0] * 0.4), y2)
    a.at("nv_e", E("User"),
         a.s["ph"].x + a.s["ph"].w + 90, y2)
    a.at("tl", E("DocumentEntity", ["documentCode: String", "title: String", "allowedRoles: String",
                                    "sensitivity: String", "lifecycleStatus: String"]),
         a.s["nv_e"].x + a.s["nv_e"].w + 90, y2)
    pb_m = E("DocumentVersionEntity", ["versionNumber: Integer", "status: DocumentStatus",
                                       "reviewStatus: ReviewStatus", "current: Boolean", "fileHash: String"])
    a.at("pb", pb_m, max(a.s["tl"].x + a.s["tl"].w + 90, a.s["dk"].x + a.s["dk"].w // 2), y2)
    r2 = ["ph", "nv_e", "tl", "pb"]
    b2 = a.bottom(*r2)

    # row 3: workplace, sign-in and audit
    y3 = b2 + 260
    a.row(y3, [
        ("mk", E("PasswordResetRequestEntity", ["note: String", "status: String", "requestedAt: DateTime"])),
        ("nk", E("AiAuditLogEntity", ["action: String", "queryText: String", "status: String",
                                      "latencyMs: Integer"])),
        ("tb", E("NotificationEntity", ["title: String", "body: String", "read: Boolean"])),
        ("don", E("LeaveRequestEntity", ["startDate: Date", "endDate: Date", "totalDays: Real",
                                         "status: LeaveStatus"])),
        ("luot", E("ApprovalEntity", ["requestType: String", "decision: String", "comment: String",
                                      "createdAt: DateTime"])),
        ("it", E("TicketEntity", ["ticketCode: String", "category: TicketCategory",
                                  "priority: TicketPriority", "status: TicketStatus",
                                  "attachmentName: String"])),
    ], x0=10, gap=55)
    b3 = a.bottom("mk", "nk", "tb", "don", "luot", "it")

    # row 1, under the row
    a.under("dx", "tn", b1 + 30, 0.8, 0.15, ("", "0..1"), ("", "1"), "messageId")
    a.under("tn", "td", b1 + 30, 0.8, 0.15, ("", "1"), ("", "0..*"), "messageId", agg="Composited")
    a.under("td", "dt", b1 + 30, 0.75, 0.15, ("", "0..*"), ("", "1"), "chunkId")
    a.under("dt", "dk", b1 + 30, 0.8, 0.15, ("", "1"), ("", "0..*"), "ASSERTS")
    # row 2 to row 1: the whole is below its part
    x = a.x("tn", 0.5)
    a.path("ph", "tn", [(x, y2), ((x, (y2 + b1) // 2)), (x, b1)], ("", "1"), ("", "0..*"), "sessionId",
           "Composited", label_at=(x + 8, b1 + 40))
    # IngestionTaskEntity runs higher than DocumentChunkEntity: its drop is right of the other one
    for t, f, lvl, agg in (("dt", 0.62, b1 + 75, "Composited"), ("tv", 0.86, b1 + 45, "")):
        px, tx = a.x("pb", f), a.x(t, 0.5)
        a.path("pb", t, [(px, y2), (px, lvl), (tx, lvl), (tx, b1)], ("", "1"), ("", "0..*"), "versionId", agg)
    # row 2: every link under the row (VP misplaces links routed over a row, and draws a
    # link between the sides of two boxes along their tops); User's from the ends of its
    # bottom edge, leaving the middle for the links to row 3
    a.under("tl", "pb", b2 + 25, 0.8, 0.12, ("", "1"), ("", "1..*"), "documentId", agg="Composited")
    a.under("nv_e", "ph", b2 + 25, 0.04, 0.8, ("", "1"), ("", "0..*"), "userEmail")
    a.under("nv_e", "tl", b2 + 25, 0.9, 0.15, ("", "0..1"), ("", "0..*"), "ownerEmail")
    a.under("nv_e", "pb", b2 + 50, 0.8, 0.3, ("", "1"), ("", "0..*"), "createdById")
    a.under("nv_e", "pb", b2 + 75, 0.7, 0.45, ("", "0..1"), ("", "0..*"), "reviewedBy")
    # User down to row 3
    a.fan("nv_e", [(t, ("", se), ("", te), n, g, f) for t, se, te, n, g, f in [
        ("mk", "1", "0..*", "userId", "", 0.5),
        ("nk", "1", "0..*", "userEmail", "", 0.5),
        ("tb", "1", "0..*", "userId", "", 0.25),
        ("don", "1", "0..*", "user", "", 0.3),
        ("don", "0..1", "0..*", "approver", "", 0.65),
        ("luot", "1", "0..*", "actor", "", 0.5),
        ("it", "1", "0..*", "requester", "", 0.3),
        ("it", "0..1", "0..*", "assignee", "", 0.6)]], b2 + 105, lo=0.1, hi=0.6)
    # row 3, under the row
    a.under("don", "luot", b3 + 30, 0.85, 0.2, ("", "1"), ("", "0..*"), "requestId", agg="Composited")
    a.under("it", "luot", b3 + 30, 0.15, 0.8, ("", "1"), ("", "0..*"), "requestId", agg="Composited")
    return a.cd



def _all_params(build):
    """Operations show all their parameters (at most 5): used by the leave design
    diagram (tk_diagrams.backend_leave); the others keep classgen's shorter default."""
    @functools.wraps(build)
    def run(p):
        old, classgen.MAX_PARAMS = classgen.MAX_PARAMS, 5
        try:
            return build(p)
        finally:
            classgen.MAX_PARAMS = old
    return run


DIAGRAMS = [_fn("PT_1_bce_hoi_dap"), _fn("PT_2_bce_nap_tai_lieu"), pt_entities, _fn("PT_5_bce_dang_nhap"),
            _fn("PT_6_bce_nghi_phep"), _fn("PT_7_bce_yeu_cau_it")]
