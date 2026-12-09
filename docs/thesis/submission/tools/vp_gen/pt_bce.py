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
    "User": ["fullName", "email", "password", "role", "department", "active", "mustChangePassword"],
    "PasswordResetRequest": ["note", "status", "requestedAt", "resolutionNote"],
    "Document": ["documentCode", "title", "category", "authority", "sensitivity", "allowedRoles",
                       "lifecycleStatus"],
    "DocumentVersion": ["versionNumber", "fileName", "fileHash", "status", "reviewStatus", "reviewNote",
                              "current"],
    "DocumentChunk": ["chunkIndex", "content", "pageStart", "pageEnd", "sectionPath", "highlightJson"],
    "IngestionTask": ["kind", "status", "step", "message"],
    "ChatSession": ["title", "scope", "updatedAt"],
    "ChatMessage": ["question", "answer", "status", "modelUsed", "verified", "feedback"],
    "ChatCitation": ["citationIndex", "title", "pages", "snippet", "sourceUri"],
    "AiAuditLog": ["action", "queryText", "status", "modelUsed", "latencyMs"],
    "QaSuggestion": ["question", "answer", "status"],
    "Claim": ["attribute", "value", "status", "confidence"],
    "AgentRule": ["priority", "action", "description"],
    "LeaveRequest": ["startDate", "endDate", "totalDays", "unpaidDays", "reason", "status",
                           "decisionComment"],
    "Approval": ["requestType", "decision", "comment", "createdAt"],
    "Notification": ["title", "body", "href", "read"],
    "Ticket": ["ticketCode", "title", "description", "category", "priority", "aiCategory", "status",
                     "resolutionNote", "attachmentName"],
}

# An analysis class names the concept; the code class that holds it (JPA entity or the
# Neo4j label) where the names differ.
CODE_CLASS = {"PasswordResetRequest": "PasswordResetRequestEntity", "Document": "DocumentEntity",
              "DocumentVersion": "DocumentVersionEntity", "DocumentChunk": "DocumentChunkEntity",
              "IngestionTask": "IngestionTaskEntity", "ChatSession": "ChatSessionEntity",
              "ChatMessage": "ChatMessageEntity", "ChatCitation": "ChatCitationEntity",
              "AiAuditLog": "AiAuditLogEntity", "QaSuggestion": "QaSuggestionEntity",
              "LeaveRequest": "LeaveRequestEntity", "Approval": "ApprovalEntity",
              "Notification": "NotificationEntity", "Ticket": "TicketEntity"}


def code_class(name: str) -> str:
    return CODE_CLASS.get(name, name)


# Analysis attribute -> the code field holding it, where the names differ.
CODE_FIELD: dict = {}

# (whole or source, target, its multiplicity, target multiplicity, the field or Neo4j
# relationship that holds it, aggregation on the first). The analysis has no ids, so a
# relation is drawn without a name; only two relations between one pair of classes (and
# the self relation) carry their names, which tell them apart.
RELS = [
    ("QaSuggestion", "ChatMessage", "0..1", "1", "messageId", ""),
    ("ChatMessage", "ChatCitation", "1", "0..*", "messageId", "Composited"),
    ("ChatCitation", "DocumentChunk", "0..*", "1", "chunkId", ""),
    ("DocumentChunk", "Claim", "1", "0..*", "ASSERTS", ""),
    ("ChatSession", "ChatMessage", "1", "0..*", "sessionId", "Composited"),
    ("DocumentVersion", "DocumentChunk", "1", "0..*", "versionId", "Composited"),
    ("DocumentVersion", "IngestionTask", "1", "0..*", "versionId", ""),
    ("Document", "DocumentVersion", "1", "1..*", "documentId", "Composited"),
    ("User", "User", "0..1", "0..*", "manager", ""),
    ("User", "ChatSession", "1", "0..*", "userEmail", ""),
    ("User", "Document", "0..1", "0..*", "ownerEmail", ""),
    ("User", "DocumentVersion", "1", "0..*", "createdBy", ""),
    ("User", "DocumentVersion", "0..1", "0..*", "reviewedBy", ""),
    ("User", "PasswordResetRequest", "1", "0..*", "userId", ""),
    ("User", "PasswordResetRequest", "0..1", "0..*", "handledBy", ""),
    ("User", "QaSuggestion", "0..1", "0..*", "reviewedBy", ""),
    ("User", "Document", "1", "0..*", "createdBy", ""),
    ("Document", "AiAuditLog", "0..1", "0..*", "documentId", ""),
    ("User", "AiAuditLog", "1", "0..*", "userEmail", ""),
    ("User", "Notification", "1", "0..*", "userId", ""),
    ("User", "LeaveRequest", "1", "0..*", "user", ""),
    ("User", "LeaveRequest", "0..1", "0..*", "approver", ""),
    ("User", "Approval", "1", "0..*", "actor", ""),
    ("User", "Ticket", "1", "0..*", "requester", ""),
    ("User", "Ticket", "0..1", "0..*", "assignee", ""),
    ("LeaveRequest", "Approval", "1", "0..*", "requestId", "Composited"),
    ("Ticket", "Approval", "1", "0..*", "requestId", "Composited"),
]


def shown_name(rel) -> str:
    """The name a relation carries on the diagram: none, unless another relation joins
    the same two classes or it joins a class to itself."""
    a, b, name = rel[0], rel[1], rel[4]
    twins = [r for r in RELS if {r[0], r[1]} == {a, b}]
    return name if a == b or len(twins) > 1 else ""


# --------------------------------------------------------------------------- functions
# screens, the screen links (one screen opens the other), which entities each screen
# shows or changes, and the methods: entity -> [(method, Class.method carrying it out)].
MODULES = {
    "PT_6_bce_nghi_phep": dict(
        screens=["LeavePage", "ApprovalsPage"], nav=[],
        uses={"LeavePage": ["LeaveRequest"], "ApprovalsPage": ["LeaveRequest", "Approval"]},
        entities=["Notification", "User", "LeaveRequest", "Approval"],
        ops={"LeaveRequest": [("list", "LeaveService.list"), ("balance", "LeaveService.balance"),
                                    ("countWorkingDays", "LeaveService.countWorkingDays"),
                                    ("overlaps", "LeaveRequestRepository.overlaps"),
                                    ("create", "LeaveService.create"), ("cancel", "LeaveService.cancel"),
                                    ("approve", "LeaveService.approve"), ("reject", "LeaveService.reject")],
             "User": [("canDecide", "LeaveService.canDecide"), ("approversOf", "NotificationService.approversOf")],
             "Approval": [("record", "ApprovalLog.record"), ("history", "ApprovalLog.history")],
             "Notification": [("notifyUser", "NotificationService.notifyUser")]}),
    "PT_2_bce_nap_tai_lieu": dict(
        screens=["UploadPage", "ReviewQueuePage", "GovernancePanel"], nav=[("ReviewQueuePage", "GovernancePanel")],
        uses={"UploadPage": ["Document", "IngestionTask"], "ReviewQueuePage": ["DocumentVersion"],
              "GovernancePanel": ["DocumentVersion"]},
        entities=["Document", "DocumentVersion", "DocumentChunk", "IngestionTask"],
        ops={"Document": [("upload", "DocumentService.upload")],
             "DocumentVersion": [("store", "DocumentService.store"),
                                       ("uploadVersion", "DocumentService.uploadVersion"),
                                       ("retry", "DocumentService.retry"), ("pending", "DocumentReviewService.pending"),
                                       ("approve", "DocumentReviewService.approve"),
                                       ("reject", "DocumentReviewService.reject"),
                                       ("markCurrent", "IngestionService.markCurrent")],
             "DocumentChunk": [("buildAiChunks", "IngestionService.buildAiChunks"),
                                     ("dropSupersededVectors", "IngestionService.dropSupersededVectors")],
             "IngestionTask": [("status", "DocumentService.status"), ("submit", "IngestionQueue.submit"),
                                     ("sweep", "IngestionQueue.sweep"), ("process", "IngestionService.process"),
                                     ("publish", "IngestionService.publish")]}),
    "PT_1_bce_hoi_dap": dict(
        screens=["ChatPage", "CitationModal"], nav=[("ChatPage", "CitationModal")],
        uses={"ChatPage": ["ChatSession", "ChatMessage", "ChatCitation"],
              "CitationModal": ["DocumentChunk"]},
        entities=["User", "AiAuditLog", "ChatSession", "ChatMessage", "ChatCitation",
                  "DocumentChunk", "Claim", "AgentRule"],
        ops={"ChatSession": [("mySessions", "ChatHistoryService.mySessions"),
                                   ("session", "ChatHistoryService.session")],
             "ChatMessage": [("ask", "ChatHistoryService.ask"), ("contextOf", "ChatHistoryService.contextOf"),
                                   ("feedback", "ChatHistoryService.feedback")],
             "DocumentChunk": [("retrieve_hits", "RAGService.retrieve_hits"),
                                     ("renderChunkPdf", "DocumentService.renderChunkPdf")],
             "Claim": [("attribute_values", "Neo4jStore.attribute_values")],
             "AgentRule": [("select_agent_rule", "Neo4jStore.select_agent_rule")],
             "AiAuditLog": [("audit", "AiGatewayService.audit")]}),
    "PT_5_bce_dang_nhap": dict(
        screens=["LoginPage", "ChangePasswordForm"], nav=[("LoginPage", "ChangePasswordForm")],
        uses={"LoginPage": ["User", "PasswordResetRequest"], "ChangePasswordForm": ["User"]},
        entities=["User", "PasswordResetRequest"],
        ops={"User": [("login", "AuthService.login"), ("generateToken", "JwtService.generateToken"),
                      ("verify", "JwtService.verify"), ("check", "PasswordPolicy.check"),
                      ("changePassword", "ProfileService.changePassword")],
             "PasswordResetRequest": [("request", "PasswordResetService.request")]}),
    "PT_7_bce_yeu_cau_it": dict(
        screens=["TicketsPage", "TicketQueuePage"], nav=[],
        uses={"TicketsPage": ["Ticket"], "TicketQueuePage": ["Ticket", "Approval"]},
        entities=["Notification", "User", "Ticket", "Approval"],
        ops={"Ticket": [(m, f"TicketService.{m}") for m in
                              ("list", "classify", "create", "attach", "assign", "suggestions", "reclassify",
                               "resolve", "close", "reopen")],
             "Approval": [("record", "ApprovalLog.record"), ("history", "ApprovalLog.history")],
             "Notification": [("notifyUser", "NotificationService.notifyUser")]}),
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

    def at(self, key, m, x, y, w=None):
        """A class at (x, y); with w, that width kept (VP does not fit the box to its text)."""
        fw, h = self.size(m)
        if w is None:
            return self.cd.cls(key, m, x, y, fw, h, stereotype=m.stereotype)
        return self.cd.cls(key, m, x, y, w, h, stereotype=m.stereotype, fit=False)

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

    def dep(self, a, b, level, af=0.5, bf=0.5, label="", label_at_end=False):
        """Dependency from the bottom of a to the top of b, horizontal run at y=level; with
        label_at_end the label stands beside the arrow, just above b."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        # a straight run keeps its bend point: VP re-anchors a two-point connector
        pts = [(ax, sa.y + sa.h), (ax, level), (bx, level), (bx, sb.y)] if ax != bx else \
            [(ax, sa.y + sa.h), (ax, level), (bx, sb.y)]
        conn = self.cd.link("Dependency", a, b, label, points=pts)
        if label and label_at_end:
            # VP centres the text in a box 7.4 px a letter wide: start the text just right of the arrow
            box, half = int(7.4 * len(label)) + 16, int(2.7 * len(label))
            conn.label_xy = (bx + 10 + half - box // 2, sb.y - 40)
        return conn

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



# ------------------------------------------------------------------ diagrams
# The rows of entity classes under the screens of each function: a class under the
# screen that uses it and next to the classes it is related to, so that the lines are short.
ROWS = {
    "PT_1_bce_hoi_dap": [["ChatSession", "ChatMessage", "ChatCitation", "DocumentChunk"],
                         ["User", "AiAuditLog", "Claim", "AgentRule"]],
    "PT_2_bce_nap_tai_lieu": [["Document", "IngestionTask", "DocumentVersion", "DocumentChunk"]],
    "PT_5_bce_dang_nhap": [["PasswordResetRequest", "User"]],
    "PT_6_bce_nghi_phep": [["User", "LeaveRequest", "Approval"], ["Notification"]],
    "PT_7_bce_yeu_cau_it": [["User", "Ticket", "Approval"], ["Notification"]],
}


def spread(n, lo=0.2, hi=0.8):
    return [0.5] if n == 1 else [lo + (hi - lo) * i / (n - 1) for i in range(n)]


def _relations(d, keys):
    """The relations of RELS among the drawn entities: multiplicities at both ends, the
    diamond on the whole, a name only where shown_name gives one; a self relation is left
    for Visual Paradigm to draw as its loop."""
    from tk_design import Net
    selfs = []
    for r in RELS:
        if r[0] not in keys or r[1] not in keys:
            continue
        if r[0] == r[1]:
            selfs.append(r)
            continue
        name = shown_name(r)
        d.nets.append(Net("Association", keys[r[0]], keys[r[1]], name, mult=(r[2], r[3]),
                          ends=({"agg": r[5]} if r[5] else {}, {}), named=bool(name)))
    return selfs


def _loops(d, keys, selfs):
    """A self relation as a loop on the right edge of its class, its name beside the loop."""
    for r in selfs:
        k = keys[r[0]]
        x, y, w, h = d.box[k]
        x1, ya, yb = x + w, y + 34, y + 104
        conn = d.cd.link("Association", k, k, r[4], points=[(x1, ya), (x1 + 44, ya), (x1 + 44, yb), (x1, yb)])
        conn.label_xy = (x1 + 50 + int(2.7 * len(r[4])) - (int(7.4 * len(r[4])) + 16) // 2, (ya + yb) // 2 - 9)
        rel = d.p.relations[-1]
        rel.mult, rel.ends = (r[2], r[3]), ({}, {})


def function_diagram(p, name):
    """Row 1: the screens of the function (in, out, sub components), linked where one
    opens the other; below, its entity classes with the methods the function needs. A
    screen is linked to each entity it shows or changes; the entities to one another as
    in the whole-system entity diagram (RELS). Plain associations only, as in the course
    sample: no arrow, no stereotype, no id."""
    from tk_design import Design, Net
    spec = MODULES[name]
    d = Design(p, name, gap=70)
    d.nest_same_row = True
    d.row(*[(s, boundary(s)) for s in spec["screens"]], gap=110)
    rows = ROWS[name]
    assert sorted(e for r in rows for e in r) == sorted(spec["entities"]), name
    for r in rows:
        # room right of User for the loop of its self relation
        d.row(*[(e, entity(e, spec["ops"].get(e, [])), 90 if i and r[i - 1] == "User" else 0)
                for i, e in enumerate(r)])
    for s1, s2 in spec["nav"]:
        d.nets.append(Net("Association", s1, s2))
    for s, ents in spec["uses"].items():
        for e in ents:
            d.nets.append(Net("Association", s, e))
    keys = {e: e for e in spec["entities"]}
    selfs = _relations(d, keys)
    d.build()
    _loops(d, keys, selfs)
    return d.cd


def _fn(name):
    def build(p):
        return function_diagram(p, name)
    build.__name__ = name
    return build


def pt_entities(p):
    """PT_4: every entity class of the analysis with its attributes, and every relation
    of RELS. User in the middle row: most relations end at it."""
    from tk_design import Design
    d = Design(p, "PT_4_lop_thuc_the", gap=45)
    d.nest_same_row = True
    # row 1: a chain, each class next to the one it is related to; row 2: the classes
    # related to User, each under the row-1 class it belongs to
    d.row(*[(e, entity(e)) for e in ("QaSuggestion", "ChatMessage", "ChatCitation", "DocumentChunk", "Claim",
                                     "AgentRule")])
    d.row(*[(e, entity(e)) for e in ("ChatSession", "AiAuditLog", "DocumentVersion", "IngestionTask", "Document")],
          gap=60)
    d.row(*[(e, entity(e)) for e in ("PasswordResetRequest", "User", "Notification")], gap=120)
    d.row(*[(e, entity(e)) for e in ("LeaveRequest", "Approval", "Ticket")], gap=90)
    keys = {e: e for e in ENT}
    selfs = _relations(d, keys)
    d.build()
    _loops(d, keys, selfs)
    return d.cd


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
