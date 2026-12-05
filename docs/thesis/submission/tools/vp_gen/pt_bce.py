"""Analysis class diagrams (Boundary - Control - Entity) of the main functions.

Each diagram follows the robustness rules: a boundary talks only to a control, a
control to entities and other controls; entities are linked by associations with
multiplicities, composition where a part cannot exist without its whole. A class
diagram has no actors and no notes. Every name is the code's own: a boundary is the
React page or the client class that talks to another service, a control is the
service class, an entity is the JPA entity (or the Neo4j label in the knowledge base);
attributes, operations and their parameters are the fields and methods of those
classes, an association is named by the field or the relationship that holds it, and
the enumerations are the code's types (api/types.ts, IngestionTaskEntity.Kind). The
docstring of each diagram cites the files.

Types are UML primitive types (String, Integer, Real, Boolean) plus Date, DateTime
and UUID; the code's own classes keep their names (LeaveBalance, MultipartFile).

Connectors are routed here (fix_vp_svg.ROUTED_BY_HAND leaves them alone):
  * dep()   control/boundary bottom -> target top, one elbow at a chosen level;
  * under() two classes of one row: down, along the gap under the row, up
            (VP moves a horizontal link between fitted classes to their top edge);
  * loop()  self association over the top edge.
"""
from __future__ import annotations

import functools

import classgen
from classgen import ClassDiagram, estimate
from code_model import ClassModel, Member


FONT = 13


def model(name: str, stereotype: str, attrs=(), ops=()) -> ClassModel:
    """attrs: "name: Type"; ops: "name(p: T, q: T): Return" (return optional)."""
    attributes = []
    for a in attrs:
        n, _, t = (s.strip() for s in a.partition(":"))
        attributes.append(Member(n, t, "public" if stereotype == "enumeration" else "private"))
    operations = []
    for o in ops:
        head, close, ret = o.rpartition(")")
        sig = head + close if close else o
        operations.append(Member(sig, ret.lstrip(": ").strip() if close else "", "public"))
    return ClassModel(name, stereotype, attributes, operations)


def B(name, attrs=(), ops=()):
    return model(name, "Boundary", attrs, ops)


def C(name, ops=()):
    return model(name, "Control", (), ops)


def E(name, attrs=(), ops=()):
    return model(name, "Entity", attrs, ops)


def enum(name, values):
    return model(name, "enumeration", values)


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
    FIT_W = {"Entity": 0.85}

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

    def x(self, key, frac):
        s = self.s[key]
        return int(s.x + s.w * frac)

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
def pt_leave(p):
    """Gửi và duyệt đơn nghỉ phép. frontend: pages/LeavePage.tsx (handleSubmit,
    confirmUnpaid), pages/ApprovalsPage.tsx (openDecision, submitDecision), api/leave.ts
    leaveApi; workplace-service: leave/LeaveService.java, approval/ApprovalLog.java,
    notification/NotificationService.java, leave/LeaveRequestEntity.java (PENDING,
    APPROVED, REJECTED, CANCELLED), approval/ApprovalEntity.java, user/User.java,
    notification/NotificationEntity.java, leave/LeaveDtos.LeaveBalance."""
    a = Analysis(p, "PT_6_bce_nghi_phep")
    gd_don = B("LeavePage", ["range: Date[2]", "reason: String"],
               ["balance(): LeaveBalance", "list(mine: Boolean): LeaveRequest[*]",
                "handleSubmit(values: LeaveFormValues)", "confirmUnpaid(warning: String, onAccept)",
                "cancel(id: UUID): LeaveRequest"])
    gd_duyet = B("ApprovalsPage", ["comment: String"],
                 ["list(): LeaveRequest[*]", "openDecision(request: LeaveRequest, mode: DecisionMode)",
                  "submitDecision(values: DecisionFormValues)", "history(id: UUID): DecisionEntry[*]"])
    svc = C("LeaveService",
            ["list(mine: Boolean, status: String, userId: UUID): LeaveResponse[*]",
             "balance(): LeaveBalance",
             "countWorkingDays(start: Date, end: Date): Real",
             "create(request: CreateLeaveRequest): LeaveResponse",
             "cancel(id: UUID): LeaveResponse",
             "canDecide(decider: User, employee: User): Boolean",
             "approve(id: UUID, comment: String): LeaveResponse",
             "reject(id: UUID, comment: String): LeaveResponse",
             "history(id: UUID): Entry[*]"])
    log = C("ApprovalLog",
            ["record(requestType: String, requestId: UUID, actor: User, decision: String, comment: String)",
             "history(requestType: String, requestId: UUID): Entry[*]"])
    noti = C("NotificationService",
             ["notifyUser(userId: UUID, title: String, body: String, href: String)",
              "approversOf(employee: User): User[*]"])
    # row 2: the controls; row 1: a boundary over the service, one to its right
    y2 = 10 + max(a.size(m)[1] for m in (gd_don, gd_duyet)) + 90
    end2 = a.row(y2, [("svc", svc), ("log", log), ("noti", noti)], gap=90)
    a.at("gd_don", gd_don, 10, 10)
    a.at("gd_duyet", gd_duyet, max(a.s["gd_don"].x + a.s["gd_don"].w + 120, a.s["log"].x), 10)
    # row 3: entities
    y3 = a.bottom("svc", "log", "noti") + 170
    a.row(y3, [
        ("tb", E("NotificationEntity", ["title: String", "body: String", "href: String", "read: Boolean",
                                        "createdAt: DateTime"])),
        ("nv_e", E("User", ["fullName: String", "email: String", "role: Role", "position: String",
                            "department: String", "active: Boolean", "managerId: UUID [0..1]"]), 40),
        ("don", E("LeaveRequestEntity", ["startDate: Date", "endDate: Date", "totalDays: Real",
                                         "unpaidDays: Real", "reason: String", "status: LeaveStatus",
                                         "decisionComment: String", "decidedAt: DateTime",
                                         "createdAt: DateTime"]), 110),
        ("luot", E("ApprovalEntity", ["requestType: String", "decision: String", "comment: String",
                                      "createdAt: DateTime"]), 110),
    ], gap=60)
    # row 4: value types
    y4 = a.bottom("tb", "nv_e", "don", "luot") + 170
    a.row(y4, [
        ("sodu", model("LeaveBalance", "datatype",
                       ["total: Real", "used: Real", "pending: Real", "remaining: Real"])),
        ("tt", enum("LeaveStatus", ["PENDING", "APPROVED", "REJECTED", "CANCELLED"])),
        ("vt", enum("Role", ["EMPLOYEE", "MANAGER", "ADMIN", "IT_SUPPORT"])),
    ], gap=40)

    for gd in ("gd_don", "gd_duyet"):
        a.dep(gd, "svc", y2 - 40 if gd == "gd_don" else y2 - 25, 0.4,
              0.3 if gd == "gd_don" else 0.7)
    # the service records each decision and notifies: under row 2
    b2 = a.bottom("svc", "log", "noti")
    a.under("svc", "log", b2 + 30, 0.6, 0.3, kind="Dependency")
    a.under("svc", "noti", b2 + 60, 0.7, 0.3, kind="Dependency")
    # controls -> entities, one level each in the gap above row 3
    a.bus("svc", ["nv_e", "don"], y3 - 60, 0.4, 0.35)
    a.bus("log", ["luot"], y3 - 40, 0.6, 0.6)
    a.bus("noti", ["tb", "nv_e"], y3 - 20, 0.6, 0.7)
    # associations between entities, under row 3 (named by the field that holds them)
    b3 = a.bottom("tb", "nv_e", "don", "luot")
    a.under("nv_e", "tb", b3 + 30, 0.15, 0.6, ("", "1"), ("", "0..*"), "userId")
    a.under("nv_e", "don", b3 + 30, 0.85, 0.15, ("", "1"), ("", "0..*"), "user")
    a.under("nv_e", "don", b3 + 75, 0.7, 0.3, ("", "0..1"), ("", "0..*"), "approver")
    a.under("don", "luot", b3 + 30, 0.85, 0.15, ("", "1"), ("", "0..*"), "requestId", agg="Composited")
    a.under("nv_e", "luot", b3 + 120, 0.5, 0.5, ("", "1"), ("", "0..*"), "actor")
    return a.cd


# ------------------------------------------------------- Tải lên, nạp, duyệt
def pt_document(p):
    """Tải lên, nạp và duyệt tài liệu. frontend: pages/UploadPage.tsx (handleSubmit),
    pages/ReviewQueuePage.tsx (approveRow), components/documents/GovernancePanel.tsx
    (reject), api/documents.ts documentsApi; document-service: DocumentService.upload,
    uploadVersion, retry, status, store, requireMayAddVersion; DocumentReviewService.pending,
    approve, reject, onVersionAwaitingReview, tellUploader; IngestionQueue.submit, sweep;
    IngestionService.process, buildAiChunks, publish, markCurrent, dropSupersededVectors;
    AiParseClient.parse; AiIngestClient.ingest, deleteVersionVectors; entities
    DocumentEntity, DocumentVersionEntity, DocumentChunkEntity, IngestionTaskEntity
    (Kind); frontend api/types.ts DocumentStatus, ReviewStatus."""
    a = Analysis(p, "PT_2_bce_nap_tai_lieu")
    svc = C("DocumentService",
            ["upload(documentCode: String, title: String, category: String, allowedRoles: String, file: MultipartFile): UploadTicketDto",
             "uploadVersion(documentId: UUID, file: MultipartFile): UploadTicketDto",
             "retry(versionId: UUID): UploadTicketDto",
             "status(taskId: String): IngestionStatusDto",
             "store(file: MultipartFile): StoredFile",
             "requireMayAddVersion(document: DocumentEntity)"])
    rev = C("DocumentReviewService",
            ["pending(): PendingReviewDto[*]",
             "approve(versionId: UUID, note: String): UploadTicketDto",
             "reject(versionId: UUID, note: String)",
             "onVersionAwaitingReview(event: VersionAwaitingReview)",
             "tellUploader(version: DocumentVersionEntity, document: DocumentEntity, title: String, body: String)"])
    queue = C("IngestionQueue", ["submit(task: IngestionTaskEntity)", "sweep()"])
    ing = C("IngestionService",
            ["process(taskId: String, replaceExisting: Boolean)",
             "buildAiChunks(document: DocumentEntity, version: DocumentVersionEntity, parsed: ParseResponse): DocumentChunkEntity[*]",
             "publish(taskId: String)",
             "markCurrent(document: DocumentEntity, target: DocumentVersionEntity)",
             "dropSupersededVectors(documentId: UUID, currentVersionId: UUID)"])
    gd_tai = B("UploadPage",
               ["documentCode: String", "title: String", "category: String", "authority: String",
                "sensitivity: String", "allowedRoles: String[*]", "ownerEmail: String", "file: File"],
               ["handleSubmit(values: UploadFormValues)", "upload(formData: FormData): UploadTicket",
                "ingestionStatus(taskId: String): IngestionStatus"])
    gd_duyet = B("ReviewQueuePage", [],
                 ["pendingReviews(): PendingReview[*]", "approveRow(row: PendingReview, ownUpload: Boolean)",
                  "approve(versionId: UUID)"])
    gd_gov = B("GovernancePanel", ["note: String"], ["reject(versionId: UUID, note: String)"])
    gd_parse = B("AiParseClient", [], ["parse(file: Path): ParseResponse"])
    gd_ingest = B("AiIngestClient", [],
                  ["ingest(document: DocumentEntity, version: DocumentVersionEntity, chunks: DocumentChunkEntity[*])",
                   "deleteVersionVectors(documentId: UUID, versionId: UUID)"])

    # row 2 first (the controls are the widest); row 1: boundaries over their controls
    h1 = max(a.size(m)[1] for m in (gd_tai, gd_duyet, gd_gov, gd_parse, gd_ingest))
    y2 = 10 + h1 + 90
    a.row(y2, [("dk_tai", svc), ("dk_duyet", rev), ("dk_q", queue), ("dk_nap", ing)], gap=70)
    a.at("gd_tai", gd_tai, a.s["dk_tai"].x + 10, 10)
    a.at("gd_duyet", gd_duyet, a.s["dk_duyet"].x + 10, 10)
    a.at("gd_gov", gd_gov, a.s["gd_duyet"].x + a.s["gd_duyet"].w + 40, 10)
    a.at("gd_parse", gd_parse, max(a.s["dk_nap"].x + 10, a.s["gd_gov"].x + a.s["gd_gov"].w + 60), 10)
    a.at("gd_ingest", gd_ingest, a.s["gd_parse"].x, 10 + a.size(gd_parse)[1] + 30)

    # row 3: entities
    y3 = a.bottom("dk_tai", "dk_duyet", "dk_q", "dk_nap") + 190
    a.row(y3, [
        ("tl", E("DocumentEntity", ["documentCode: String", "title: String", "category: String",
                                    "allowedRoles: String", "authority: String", "domain: String",
                                    "sensitivity: String", "ownerEmail: String", "lifecycleStatus: String",
                                    "nextReviewDate: Date", "createdBy: String", "createdAt: DateTime"])),
        ("pb", E("DocumentVersionEntity", ["versionNumber: Integer", "fileName: String", "fileHash: String",
                                           "pageCount: Integer", "chunkCount: Integer",
                                           "status: DocumentStatus", "reviewStatus: ReviewStatus",
                                           "current: Boolean", "createdBy: String", "reviewedBy: String",
                                           "reviewedAt: DateTime", "reviewNote: String",
                                           "errorMessage: String", "createdAt: DateTime"]), 70),
        ("dt", E("DocumentChunkEntity", ["chunkId: String", "chunkIndex: Integer", "pageStart: Integer",
                                         "pageEnd: Integer", "headingLevel: Integer", "sectionPath: String",
                                         "content: String", "highlightJson: String"]), 70),
        ("tv", E("IngestionTaskEntity", ["kind: Kind", "status: String", "step: Integer",
                                         "chunkCount: Integer", "message: String", "updatedAt: DateTime"]), 30),
    ], x0=60, gap=60)

    # row 4: value types, enumerations
    y4 = a.bottom("tl", "pb", "dt", "tv") + 170
    a.row(y4, [
        ("kq", model("ParseResponse", "datatype",
                     ["success: Boolean", "pageCount: Integer", "nativePages: Integer", "ocrPages: Integer",
                      "pages: Page[*]", "chunks: Chunk[*]"])),
        ("ut", model("UploadTicketDto", "datatype", ["taskId: String", "versionId: UUID", "documentId: UUID"])),
        ("e_xl", enum("DocumentStatus", ["UPLOADED", "PROCESSING", "INGESTED", "FAILED"])),
        ("e_dy", enum("ReviewStatus", ["PENDING_REVIEW", "APPROVED", "REJECTED"])),
        ("e_tv", enum("Kind", ["PROCESS", "REINDEX", "PUBLISH"])),
    ], x0=60, gap=30)

    a.dep("gd_tai", "dk_tai", y2 - 40, 0.4, (a.x("gd_tai", 0.4) - a.s["dk_tai"].x) / a.s["dk_tai"].w)
    a.dep("gd_duyet", "dk_duyet", y2 - 40, 0.4, (a.x("gd_duyet", 0.4) - a.s["dk_duyet"].x) / a.s["dk_duyet"].w)
    a.dep("gd_gov", "dk_duyet", y2 - 25, 0.5, 0.85)
    # the ingestion service calls the AI service: up into the two client boundaries
    a.up("dk_nap", "gd_ingest", (a.x("gd_ingest", 0.3) - a.s["dk_nap"].x) / a.s["dk_nap"].w, 0.3)
    # services hand tasks to the queue, the queue runs the ingestion: under row 2
    b2 = a.bottom("dk_tai", "dk_duyet", "dk_q", "dk_nap")
    a.under("dk_tai", "dk_q", b2 + 30, 0.7, 0.2, kind="Dependency")
    a.under("dk_duyet", "dk_q", b2 + 55, 0.7, 0.5, kind="Dependency")
    a.under("dk_q", "dk_nap", b2 + 30, 0.7, 0.2, kind="Dependency")

    # controls -> entities, one level each in the gap above row 3
    a.bus("dk_tai", ["tl", "pb", "tv"], y3 - 100, 0.4, 0.3)
    a.bus("dk_duyet", ["tl", "pb", "tv"], y3 - 75, 0.4, 0.5)
    a.bus("dk_nap", ["tl", "pb", "dt", "tv"], y3 - 50, 0.5, 0.7)

    # associations under row 3
    b3 = a.bottom("tl", "pb", "dt", "tv")
    a.under("tl", "pb", b3 + 30, 0.7, 0.15, ("", "1"), ("", "1..*"), "documentId", agg="Composited")
    a.under("pb", "dt", b3 + 30, 0.8, 0.15, ("", "1"), ("", "0..*"), "versionId", agg="Composited")
    a.under("pb", "tv", b3 + 75, 0.6, 0.4, ("", "1"), ("", "0..*"), "versionId")
    return a.cd


# ------------------------------------------------------------------- Hỏi đáp
def pt_question(p):
    """Hỏi đáp có trích dẫn. frontend: pages/ChatPage.tsx (handleSend, openCitation, rate,
    startNewChat, selectSession), components/citations/CitationList.tsx CitationModal,
    api/documents.ts chunkPdfUrl; assistant-service: chat/ChatHistoryService.ask, contextOf,
    feedback; ai/AiGatewayService.chat, sanitize, forward, audit; ChatSessionEntity,
    ChatMessageEntity (ANSWERED, REFUSED), ChatCitationEntity, AiAuditLogEntity.
    ai-service: agent/agent.py RuleBasedAgent.ask, rag_service.py RAGService.retrieve_hits,
    ask, _verify_answer, llm_client.py chat_completion, schemas.AskResponse; Neo4j labels
    AgentRule, Document, Chunk, Claim (05_retrieval.cypher, 09_inference.cypher).
    document-service: DocumentService.renderChunkPdf."""
    a = Analysis(p, "PT_1_bce_hoi_dap")
    gd_nguon = B("CitationModal", ["citation: Citation", "open: Boolean"],
                 ["chunkPdfUrl(id: UUID, chunkId: String): String", "onClose()"])
    gd_hoi = B("ChatPage", ["input: String", "activeId: UUID"],
               ["handleSend()", "openCitation(citation: Citation)", "rate(message: ChatMessage, value: Integer)",
                "startNewChat()", "selectSession(id: UUID)"])
    gd_llm = B("llm_client", [],
               ["chat_completion(llm: LLM, messages: Map[*], temperature: Real, max_tokens: Integer): String"])
    dk_nguon = C("DocumentService", ["renderChunkPdf(documentId: UUID, chunkId: String): byte[*]"])
    dk_hist = C("ChatHistoryService",
                ["ask(request: Map): Map",
                 "contextOf(sessionId: UUID): Map[*]",
                 "feedback(messageId: UUID, value: Integer, note: String)"])
    dk_gw = C("AiGatewayService",
              ["chat(request: Map): Map",
               "sanitize(request: Map, allowed: String[*]): Map",
               "forward(action: String, path: String, request: Map, resultField: String, cached: Boolean): Map",
               "audit(email: String, role: String, action: String, query: String, status: String)"])
    dk_ag = C("RuleBasedAgent", ["ask(query: String, retrieval_mode: String): AskResponse"])
    dk_rag = C("RAGService",
               ["retrieve_hits(query: String, top_k: Integer, retrieval_mode: String, allowed_roles: String[*]): Map[*]",
                "ask(query: String, top_k: Integer, history: ChatMessage[*], allowed_roles: String[*]): AskResponse",
                "_verify_answer(llm: LLM, query: String, context: String, answer: String): Boolean"])

    # row 2: the controls left to right in call order; row 1: boundaries over them
    h1 = max(a.size(m)[1] for m in (gd_nguon, gd_hoi, gd_llm))
    y2 = 40 + h1 + 90
    a.row(y2, [("dk_nguon", dk_nguon), ("dk_hist", dk_hist), ("dk_gw", dk_gw), ("dk_ag", dk_ag),
               ("dk_rag", dk_rag)], gap=60)
    a.at("gd_nguon", gd_nguon, 10, 40)
    a.at("gd_hoi", gd_hoi, max(a.s["dk_hist"].x, a.s["gd_nguon"].x + a.s["gd_nguon"].w + 120), 40)
    a.at("gd_llm", gd_llm, a.s["dk_rag"].x + 10, 40)

    # row 3: the conversation (assistant-service)
    y3 = a.bottom("dk_nguon", "dk_hist", "dk_gw", "dk_ag", "dk_rag") + 150
    conv = ["nk", "ph", "tn", "td"]
    a.row(y3, [
        ("nk", E("AiAuditLogEntity", ["userEmail: String", "userRole: String", "action: String",
                                      "queryText: String", "status: String", "modelUsed: String",
                                      "resultCount: Integer", "latencyMs: Integer", "guardrailFlags: String",
                                      "createdAt: DateTime"])),
        ("ph", E("ChatSessionEntity", ["userEmail: String", "title: String", "scope: String",
                                       "createdAt: DateTime", "updatedAt: DateTime"])),
        ("tn", E("ChatMessageEntity", ["question: String", "answer: String", "status: String",
                                       "modelUsed: String", "verified: Boolean [0..1]", "latencyMs: Integer",
                                       "guardrailFlags: String", "feedback: Integer [0..1]",
                                       "feedbackNote: String", "createdAt: DateTime"])),
        ("td", E("ChatCitationEntity", ["citationIndex: Integer", "chunkId: String", "title: String",
                                        "pages: String", "sectionPath: String", "snippet: String",
                                        "sourceType: String", "sourceUri: String", "authority: String"])),
    ], x0=70, gap=60)
    b3 = a.bottom(*conv)

    # row 4: the knowledge base (ai-service, Neo4j labels); Chunk right under ChatCitationEntity
    y4 = b3 + 130
    td = a.s["td"]
    dt_m = E("Chunk", ["chunk_id: String", "content: String", "page_start: Integer", "page_end: Integer",
                       "section_path: String[*]"])
    tl_m = E("Document", ["title: String", "allowed_roles: String[*]", "authority: String",
                          "sensitivity: String", "effective_date: Date"])
    lt_m = E("AgentRule", ["id: String", "priority: Integer", "action: String", "description: String"])
    dk_m = E("Claim", ["attribute: String", "value: String", "unit: String", "status: String",
                       "confidence: Real"])
    a.at("dt", dt_m, td.x, y4)
    x = td.x - 45 - a.size(tl_m)[0]
    a.at("tl", tl_m, x, y4)
    a.at("lt", lt_m, x - 45 - a.size(lt_m)[0], y4)
    a.at("dk", dk_m, td.x + a.s["dt"].w + 45, y4)
    kb = ["lt", "tl", "dt", "dk"]
    b4 = a.bottom(*kb)

    # row 5: the answer the ai-service returns
    a.row(b4 + 120, [
        ("kq", model("AskResponse", "datatype",
                     ["answer: String", "citations: CitationItem[*]", "model_used: String",
                      "verified: Boolean [0..1]", "execution_time_ms: Real"])),
    ], x0=a.s["lt"].x)

    # a citation opens the source: under row 1, into the bottom of CitationModal
    a.under("gd_hoi", "gd_nguon", a.bottom("gd_hoi", "gd_nguon") + 25, 0.12, 0.8, kind="Dependency")
    a.dep("gd_nguon", "dk_nguon", y2 - 40, 0.4, (a.x("gd_nguon", 0.4) - a.s["dk_nguon"].x) / a.s["dk_nguon"].w)
    a.dep("gd_hoi", "dk_hist", y2 - 40, 0.4, (a.x("gd_hoi", 0.4) - a.s["dk_hist"].x) / a.s["dk_hist"].w)
    a.up("dk_rag", "gd_llm", (a.x("gd_llm", 0.4) - a.s["dk_rag"].x) / a.s["dk_rag"].w, 0.4)
    # the call chain, under row 2
    b2 = a.bottom("dk_nguon", "dk_hist", "dk_gw", "dk_ag", "dk_rag")
    for s, t in (("dk_hist", "dk_gw"), ("dk_gw", "dk_ag"), ("dk_ag", "dk_rag")):
        a.under(s, t, b2 + 30, 0.7, 0.15, kind="Dependency")

    # controls -> entities: the assistant services above row 3; DocumentService down the
    # left margin and the ai-service controls down the right of row 3, into row 4
    a.bus("dk_hist", ["ph", "tn", "td"], y3 - 70, 0.5, 0.5)
    a.bus("dk_gw", ["nk"], y3 - 45, 0.5, 0.5)
    a.drop("dk_nguon", "dt", 30, b3 + 60, 0.85)
    a.drop("dk_ag", "lt", a.x("dk_ag", 0.5), b3 + 90, 0.4)
    for t in ("tl", "dt", "dk"):
        a.drop("dk_rag", t, a.x("dk_rag", 0.7), b3 + 90, 0.2 if t == "dt" else 0.4)

    # associations (named by the field or the Neo4j relationship that holds them)
    a.under("ph", "tn", b3 + 30, 0.7, 0.2, ("", "1"), ("", "0..*"), "sessionId", agg="Composited")
    a.under("tn", "td", b3 + 30, 0.7, 0.2, ("", "1"), ("", "0..*"), "messageId", agg="Composited")
    a.vertical("td", "dt", 0.5, ("", "0..*"), ("", "1"), "chunkId")
    a.under("tl", "dt", b4 + 30, 0.6, 0.2, ("", "1"), ("", "1..*"), "HAS_CHUNK", agg="Composited")
    a.under("dt", "dk", b4 + 30, 0.75, 0.3, ("", "1"), ("", "0..*"), "ASSERTS")
    return a.cd


# ---------------------------------------------------------------- Đăng nhập
def pt_login(p):
    """Đăng nhập. frontend: pages/LoginPage.tsx (handleSubmit, openForgot, sendForgot),
    components/account/ChangePasswordForm.tsx (submit); identity-service:
    auth/AuthService.login, security/JwtService.generateToken, verify,
    user/AccountCheckController.check (called by api-gateway AccountCheckFilter for every
    request), user/ProfileService.changePassword, user/PasswordPolicy.check,
    reset/PasswordResetService.request, reset/PasswordResetRequestEntity (PENDING, DONE,
    REJECTED), user/User.java, auth/dto/AuthResponse, JwtService.TokenClaims."""
    a = Analysis(p, "PT_5_bce_dang_nhap")
    gd_doi = B("ChangePasswordForm", ["currentPassword: String", "newPassword: String",
                                      "confirmPassword: String"], ["submit(values: Values)"])
    gd_dn = B("LoginPage", ["email: String", "password: String", "note: String"],
              ["handleSubmit(values: LoginFormValues)", "openForgot()",
               "sendForgot(values: Map)"])
    prof = C("ProfileService", ["changePassword(request: ChangePasswordRequest): AuthResponse"])
    pol = C("PasswordPolicy", ["check(password: String)"])
    auth = C("AuthService", ["login(request: LoginRequest): AuthResponse"])
    jwt = C("JwtService", ["generateToken(userId: UUID, email: String, fullName: String, role: String): String",
                           "verify(token: String): TokenClaims"])
    chk = C("AccountCheckController", ["check(token: String, path: String): Map"])
    rst = C("PasswordResetService", ["request(email: String, note: String)"])

    # row 2: the controls; row 1: each form over the service it calls
    y2 = 10 + max(a.size(m)[1] for m in (gd_doi, gd_dn)) + 100
    a.row(y2, [("prof", prof), ("pol", pol), ("auth", auth), ("jwt", jwt), ("chk", chk), ("rst", rst)], gap=50)
    a.at("gd_doi", gd_doi, a.s["prof"].x + 10, 10)
    a.at("gd_dn", gd_dn, max(a.s["auth"].x + 10, a.s["gd_doi"].x + a.s["gd_doi"].w + 120), 10)
    # row 3
    y3 = a.bottom("prof", "pol", "auth", "jwt", "chk", "rst") + 150
    a.row(y3, [
        ("nv_e", E("User", ["fullName: String", "email: String", "password: String", "role: Role",
                            "active: Boolean", "mustChangePassword: Boolean",
                            "passwordChangedAt: DateTime [0..1]"])),
        ("yc", E("PasswordResetRequestEntity", ["note: String", "status: String", "requestedAt: DateTime",
                                                "handledBy: String", "handledAt: DateTime",
                                                "resolutionNote: String"])),
    ], x0=a.s["auth"].x, gap=110)
    b3 = a.bottom("nv_e", "yc")
    # row 4
    a.row(b3 + 130, [
        ("ma", model("AuthResponse", "datatype", ["id: UUID", "fullName: String", "email: String",
                                                  "role: String", "accessToken: String",
                                                  "mustChangePassword: Boolean"])),
        ("tc", model("TokenClaims", "datatype", ["userId: UUID", "email: String", "fullName: String",
                                                 "role: String", "issuedAt: DateTime"])),
        ("e_vt", enum("Role", ["EMPLOYEE", "MANAGER", "ADMIN", "IT_SUPPORT"])),
    ], x0=a.s["auth"].x, gap=35)

    # must change password: the sign-in page opens the change-password form (under row 1)
    a.under("gd_dn", "gd_doi", a.bottom("gd_dn", "gd_doi") + 25, 0.12, 0.8, kind="Dependency")
    a.dep("gd_doi", "prof", y2 - 40, 0.4, (a.x("gd_doi", 0.4) - a.s["prof"].x) / a.s["prof"].w)
    a.dep("gd_dn", "auth", y2 - 40, 0.3, 0.5)
    a.dep("gd_dn", "rst", y2 - 25, 0.7, 0.5)
    b2 = a.bottom("prof", "pol", "auth", "jwt", "chk", "rst")
    a.under("prof", "pol", b2 + 25, 0.8, 0.3, kind="Dependency")
    a.under("auth", "jwt", b2 + 25, 0.8, 0.3, kind="Dependency")
    a.under("chk", "jwt", b2 + 45, 0.3, 0.7, kind="Dependency")
    a.bus("prof", ["nv_e"], y3 - 90, 0.5, 0.2)
    a.bus("auth", ["nv_e"], y3 - 70, 0.5, 0.4)
    a.bus("chk", ["nv_e"], y3 - 50, 0.5, 0.6)
    a.bus("rst", ["nv_e", "yc"], y3 - 30, 0.5, 0.8)
    a.under("nv_e", "yc", b3 + 30, 0.7, 0.2, ("", "1"), ("", "0..*"), "userId")
    return a.cd


# ------------------------------------------------------------- Yêu cầu IT
def pt_it_request(p):
    """Gửi và xử lý yêu cầu IT. frontend: pages/TicketsPage.tsx (ensureClassification,
    applyClassification, handleCreate), pages/TicketQueuePage.tsx (setStatusFilter),
    api/tickets.ts ticketsApi; workplace-service: ticket/TicketService.classify, create,
    attach, assign, suggestions, reclassify, resolve, close, reopen, history;
    ticket/TicketAttachmentStore.save, open; ai/AiGatewayClient.post (ai-service
    /api/v1/tickets/classify, /api/v1/tickets/suggest); approval/ApprovalLog;
    notification/NotificationService; TicketEntity (OPEN, IN_PROGRESS, RESOLVED, CLOSED,
    REOPENED); TicketDtos.Classification, Suggestion; frontend api/types.ts TicketStatus,
    TicketCategory, TicketPriority."""
    a = Analysis(p, "PT_7_bce_yeu_cau_it")
    gd_yc = B("TicketsPage", ["title: String", "description: String", "category: TicketCategory",
                              "priority: TicketPriority", "attachment: File"],
              ["ensureClassification(): Classification", "applyClassification()",
               "handleCreate(values: TicketFormValues)", "uploadAttachment(id: UUID, file: File): Ticket",
               "reopen(id: UUID): Ticket", "history(id: UUID): DecisionEntry[*]"])
    gd_ai = B("AiGatewayClient", [], ["post(path: String, body: Map): Map", "get(path: String): Map"])
    gd_xl = B("TicketQueuePage", ["note: String", "category: TicketCategory", "priority: TicketPriority",
                                  "comment: String"],
              ["setStatusFilter(value: String)", "assign(id: UUID): Ticket", "suggestions(id: UUID): TicketSuggestion",
               "reclassify(id: UUID, input: Map): Ticket", "resolve(id: UUID, resolutionNote: String): Ticket",
               "close(id: UUID): Ticket"])
    svc = C("TicketService",
            ["list(mine: Boolean, status: String, priority: String, q: String): TicketResponse[*]",
             "classify(title: String, description: String): Classification",
             "create(request: CreateTicketRequest): TicketResponse",
             "attach(id: UUID, file: MultipartFile): TicketResponse",
             "assign(id: UUID): TicketResponse",
             "suggestions(id: UUID): Suggestion",
             "reclassify(id: UUID, category: String, priority: String, comment: String): TicketResponse",
             "resolve(id: UUID, note: String): TicketResponse",
             "close(id: UUID): TicketResponse",
             "reopen(id: UUID): TicketResponse",
             "history(id: UUID): Entry[*]"])
    store = C("TicketAttachmentStore", ["save(ticketId: UUID, file: MultipartFile): Stored",
                                        "open(storedPath: String): Path"])
    log = C("ApprovalLog",
            ["record(requestType: String, requestId: UUID, actor: User, decision: String, comment: String)",
             "history(requestType: String, requestId: UUID): Entry[*]"])
    noti = C("NotificationService",
             ["notifyUser(userId: UUID, title: String, body: String, href: String)",
              "notifyRole(role: String, except: UUID, title: String, body: String, href: String)"])

    # row 2: the controls; row 1: the two pages over the service, the AI client between
    y2 = 10 + max(a.size(m)[1] for m in (gd_yc, gd_ai, gd_xl)) + 100
    a.row(y2, [("svc", svc), ("store", store), ("log", log), ("noti", noti)], gap=70)
    a.at("gd_yc", gd_yc, 20, 10)
    a.at("gd_ai", gd_ai, a.s["gd_yc"].x + a.s["gd_yc"].w + 90, 10)
    a.at("gd_xl", gd_xl, a.s["gd_ai"].x + a.s["gd_ai"].w + 90, 10)

    # row 3: entities
    y3 = a.bottom("svc", "store", "log", "noti") + 170
    ents = ["tb", "nv_e", "yc", "luot"]
    a.row(y3, [
        ("tb", E("NotificationEntity", ["title: String", "body: String", "href: String", "read: Boolean"])),
        ("nv_e", E("User", ["fullName: String", "email: String", "role: Role", "department: String",
                            "active: Boolean"])),
        ("yc", E("TicketEntity", ["ticketCode: String", "title: String", "description: String",
                                  "category: TicketCategory", "priority: TicketPriority",
                                  "aiCategory: TicketCategory", "aiPriority: TicketPriority",
                                  "aiConfidence: Real", "status: TicketStatus", "resolutionNote: String",
                                  "attachmentName: String", "attachmentPath: String",
                                  "attachmentSize: Integer", "attachmentType: String",
                                  "createdAt: DateTime", "assignedAt: DateTime",
                                  "resolvedAt: DateTime", "closedAt: DateTime"])),
        ("luot", E("ApprovalEntity", ["requestType: String", "decision: String", "comment: String",
                                      "createdAt: DateTime"])),
    ], x0=30, gap=90)
    b3 = a.bottom(*ents)

    # row 4: value types, enumerations
    a.row(b3 + 170, [
        ("kq", model("Classification", "datatype", ["category: String", "priority: String",
                                                    "confidence: Real", "source: String"])),
        ("gy", model("Suggestion", "datatype", ["steps: String[*]", "citations: Map[*]", "source: String"])),
        ("e_tt", enum("TicketStatus", ["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED", "REOPENED"])),
        ("e_nh", enum("TicketCategory", ["NETWORK", "HARDWARE", "SOFTWARE", "ACCOUNT", "OTHER", "UNCLASSIFIED"])),
        ("e_mu", enum("TicketPriority", ["LOW", "MEDIUM", "HIGH", "URGENT"])),
        ("e_vt", enum("Role", ["EMPLOYEE", "MANAGER", "ADMIN", "IT_SUPPORT"])),
    ], x0=30, gap=30)

    for gd, f in (("gd_yc", 0.3), ("gd_xl", 0.7)):
        a.dep(gd, "svc", y2 - 40 if gd == "gd_yc" else y2 - 25, 0.4, f)
    # the service asks the AI client (row 1) for a classification and for steps
    a.up("svc", "gd_ai", 0.72, 0.3)
    b2 = a.bottom("svc", "store", "log", "noti")
    a.under("svc", "store", b2 + 25, 0.55, 0.3, kind="Dependency")
    a.under("svc", "log", b2 + 45, 0.62, 0.3, kind="Dependency")
    a.under("svc", "noti", b2 + 65, 0.69, 0.3, kind="Dependency")

    a.bus("svc", ["nv_e", "yc"], y3 - 60, 0.5, 0.35)
    a.bus("log", ["luot"], y3 - 40, 0.6, 0.6)
    a.bus("noti", ["tb", "nv_e"], y3 - 20, 0.6, 0.7)
    a.under("nv_e", "tb", b3 + 30, 0.15, 0.6, ("", "1"), ("", "0..*"), "userId")
    a.under("nv_e", "yc", b3 + 30, 0.8, 0.15, ("", "1"), ("", "0..*"), "requester")
    a.under("nv_e", "yc", b3 + 75, 0.6, 0.3, ("", "0..1"), ("", "0..*"), "assignee")
    a.under("yc", "luot", b3 + 30, 0.8, 0.3, ("", "1"), ("", "0..*"), "requestId", agg="Composited")
    a.under("nv_e", "luot", b3 + 120, 0.4, 0.6, ("", "1"), ("", "0..*"), "actor")
    return a.cd


# ------------------------------------------------ entities of the whole system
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
    ], x0=10, gap=70)
    r1 = ["dx", "tn", "td", "dt", "dk", "tv"]
    b1 = a.bottom(*r1)

    # row 2: the hub; ChatSessionEntity under ChatMessageEntity, the version under the task
    y2 = b1 + 190
    tn = a.s["tn"]
    ph_m = E("ChatSessionEntity", ["title: String", "scope: String", "createdAt: DateTime"])
    a.at("ph", ph_m, tn.x + tn.w // 2 - int(a.size(ph_m)[0] * 0.4), y2)
    a.at("nv_e", E("User", ["fullName: String", "email: String", "role: Role", "department: String",
                            "active: Boolean", "managerId: UUID [0..1]"]),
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
    """Analysis operations show all their parameters (at most 5); the design diagrams
    built after them keep classgen's shorter default."""
    @functools.wraps(build)
    def run(p):
        old, classgen.MAX_PARAMS = classgen.MAX_PARAMS, 5
        try:
            return build(p)
        finally:
            classgen.MAX_PARAMS = old
    return run


DIAGRAMS = [_all_params(f) for f in (pt_question, pt_document, pt_entities, pt_login, pt_leave, pt_it_request)]
