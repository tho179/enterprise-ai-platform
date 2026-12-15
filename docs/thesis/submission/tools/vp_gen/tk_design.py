"""Design class diagrams as the textbook draws them (GiaotrinhPT_TK, ch. 6.2, Hình 6.6).

* every class is a design class: no stereotype, typed attributes, operations with typed
  parameters and return types, all read from the code (code_model.py);
* a screen (React page, panel, dialog) keeps the components of its analysis class
  (pt_bce.SCREENS) and gets their types (PAGE_TYPES);
* a field holding another class of the diagram is a one-way association: solid line,
  open arrow at the class it refers to, multiplicities at both ends (the field also stays
  in the attribute compartment, as in Hình 6.6);
* a class calling another one (page to controller, controller to repository, repository to
  its entity, a client to ai-service) is a one-way association: solid line, open arrow at the
  class called, no multiplicity. No diagram of classes has a dashed line (the author's choice);
* relations between entities are those of the analysis (pt_bce.joined): multiplicities,
  the composition diamond on the whole.

* a repository shows, beside its own methods, the ones it inherits from JpaRepository and
  the function calls, with the entity and id types it is declared for; the framework
  interface itself is not drawn.

Layout (compact.py): each controller stands among its pages and the classes it calls, a
repository used by several controllers between them, an entity beside its repository, so
that a line joins neighbours. No line carries a name (the author's choice): the field is in
the class and the paths of the requests are in the API table.
"""
from __future__ import annotations

import re
from pathlib import Path

from code_model import REPO, ClassModel, Member, java_class, java_interface, java_reach, py_module
from compact import FOOT, HEAD, PAD, SIZES, Design, _sizes, business, snap  # noqa: F401  (build_tk.py reads the sizes here)
import pt_bce

# ----------------------------------------------------------------------------- models
# Types of the screen components named in pt_bce.SCREENS: the Ant Design component of a
# form field, the declared type of a state or query result, Button for an action.
PAGE_TYPES = {
    "UploadPage": {"documentCode": "Input", "title": "Input", "category": "Radio.Group",
                   "authority": "Radio.Group", "sensitivity": "Radio.Group", "allowedRoles": "Checkbox.Group",
                   "ownerEmail": "Input", "file": "File | null", "task": "UploadTicket | null", "upload": "Button"},
    "ReviewQueuePage": {"pending": "PendingReview[]", "approve": "Button"},
    "GovernancePanel": {"reason": "Input.TextArea", "approve": "Button", "reject": "Button"},
    "ChatPage": {"input": "string", "messages": "ChatMessage[]", "sessions": "ChatSession[]", "send": "Button",
                 "rate": "Button", "startNewChat": "Button", "selectSession": "Button", "openCitation": "Button"},
    "CitationModal": {"citation": "Citation", "pdf": "PdfState", "onClose": "() => void"},
    "LoginPage": {"email": "Input", "password": "Input.Password", "note": "Input.TextArea",
                  "error": "string | null", "submit": "Button", "sendForgot": "Button"},
    "ChangePasswordForm": {"currentPassword": "Input.Password", "newPassword": "Input.Password",
                           "confirmPassword": "Input.Password", "error": "string | null", "submit": "Button"},
    "LeavePage": {"range": "StableRangePicker", "reason": "Input.TextArea", "statusFilter": "string",
                  "balance": "LeaveBalance", "filteredLeaves": "LeaveRequest[]", "create": "Button",
                  "cancel": "Button"},
    "ApprovalsPage": {"pending": "LeaveRequest[]", "history": "LeaveRequest[]", "comment": "Input.TextArea",
                      "decision": "Button"},
    "TicketsPage": {"title": "Input", "description": "Input.TextArea", "category": "Radio.Group",
                    "priority": "Radio.Group", "attachment": "File | null", "classification": "Classification | null",
                    "filtered": "Ticket[]", "create": "Button", "classify": "Button", "reopen": "Button"},
    "TicketQueuePage": {"query": "string", "priorityFilter": "string", "category": "Radio.Group",
                        "priority": "Radio.Group", "comment": "Input.TextArea", "note": "Input.TextArea",
                        "tickets": "Ticket[]", "assign": "Button", "reclassify": "Button", "resolve": "Button",
                        "close": "Button"},
    "ExternalAiHelp": {"text": "Input.TextArea", "tried": "Input.TextArea", "help": "ExternalHelp | null",
                       "askExternalAi": "Button"},
    "ProposeGuide": {"title": "Input", "content": "Input.TextArea", "proposeItGuide": "Button"},
    "TeamWorkPage": {"search": "string", "filter": "Filter", "counts": "TaskCounts", "onEdit": "Button"},
    "TaskForm": {"assigneeId": "Select", "title": "Input", "description": "Input.TextArea", "range": "StableRangePicker",
                 "estimatedHours": "InputNumber", "priority": "PriorityChoice", "create": "Button", "update": "Button"},
    "TaskDrawer": {"progress": "number", "note": "Input.TextArea", "history": "TaskUpdate[]", "submit": "Button",
                   "accept": "Button", "return": "Button", "cancel": "Button"},
    "TimeEntryForm": {"workDate": "StableDatePicker", "hours": "InputNumber", "activity": "Select",
                      "workItemId": "Select", "note": "Input.TextArea", "save": "Button"},
    "TimeReview": {"status": "string", "chosen": "string[]", "reason": "Input.TextArea", "review": "Button"},
    "PeriodForm": {"name": "Input", "range": "StableRangePicker", "selfDue": "StableDatePicker",
                   "reviewDue": "StableDatePicker", "openPeriod": "Button"},
    "CriteriaEditor": {"departmentId": "string", "rows": "Criterion[]", "saveCriteria": "Button"},
    "TeamEvaluationsPage": {"periodId": "string", "status": "string", "search": "string",
                            "progress": "StatusCount[]", "list": "EvaluationRow[]", "closePeriod": "Button"},
    "EvaluationDetailPage": {"scores": "Record", "comment": "Input.TextArea", "response": "Input.TextArea",
                             "detail": "EvaluationDetail", "score": "Button", "answer": "Button"},
    "ProfilePage": {"phone": "Input", "profile": "Profile", "phone/sub": "Button"},
    "UsersPage": {"query": "string", "fullName": "Input", "email": "Input", "role": "Radio.Group",
                  "departmentId": "DepartmentSelect", "users": "User[]", "counts": "UserCounts",
                  "resetRequests": "PasswordResetRequest[]", "create": "Button", "details": "Button", "status": "Button",
                  "reset": "Button", "rejectReset": "Button"},
    "DepartmentManager": {"code": "Input", "name": "Input", "field": "Input", "headId": "Select", "save": "Button",
                          "remove": "Button"},
    "ImportEmployees": {"file": "File | null", "result": "ImportResult | null", "run": "Upload"},
    "DocumentsPage": {"query": "string", "category": "Radio.Group", "status": "Radio.Group",
                      "documents": "DocumentSummary[]", "retry": "Button", "delete": "Button"},
    "DocumentDetailPage": {"chunkQuery": "string", "versionFile": "File | null", "document": "DocumentDetail",
                           "chunks": "DocumentChunk[]", "upload": "Button", "setCurrent": "Button"},
    "ComparisonPanel": {"relation": "VersionRelation", "targetId": "string", "data": "VersionComparison",
                        "choose": "Button", "again": "Button"},
    "SearchPage": {"input": "Input", "documentId": "Select", "topK": "ChoiceButtons", "results": "SearchHit[]",
                   "runSearch": "Button"},
    "AiMonitoringPage": {"days": "Segmented", "data": "Monitoring"},
    "SuggestionQueuePage": {"status": "Segmented", "reason": "Input.TextArea", "list": "QaSuggestion[]",
                            "accept": "Button", "reject": "Button", "download": "Button"},
    "ReportsPage": {"year": "ChoiceButtons", "departmentId": "DepartmentSelect", "report": "ReportSummary",
                    "employees": "EmployeeLeaveFigures[]"},
    "HolidayCalendar": {"year": "ChoiceButtons", "day": "StableDatePicker", "name": "Input", "add": "Button",
                        "remove": "Button"},
    "Topbar": {"notifications": "AppNotification[]", "openNotification": "Button", "markAllRead": "Button"},
    "MyTasksPage": {"view": "ChoiceButtons", "figures": "PersonFigures", "tasks": "WorkTask[]"},
    "MyTimePage": {"monday": "string", "reviewer": "TimeReviewer", "sheet": "Timesheet", "removal": "Button"},
    "TeamPage": {"search": "Input.Search", "query": "TeamMember[]"},
    "TeamFigures": {"range": "StableRangePicker", "departmentId": "DepartmentSelect", "search": "Input.Search",
                    "query": "PersonFigures[]"},
    "MyEvaluationsPage": {"query": "EvaluationRow[]"},
}


# Visual Paradigm reads "Radio.Group" as the class Group in a package Radio and prints only
# "Group"; fix_vp_svg.restore_dotted_types writes the full name back into the figure. (A
# look-alike dot, U+2024, makes Visual Paradigm move the box off its place.)


def page(name: str) -> ClassModel:
    path, comps = pt_bce.SCREENS[name]
    attrs = [Member(f"{pre}{code[0].upper()}{code[1:]}", PAGE_TYPES[name].get(f"{code}/{pre}") or PAGE_TYPES[name][code], "private")
             for pre, code in comps]
    return ClassModel(name, "", attrs, [], f"frontend/src/{path}")


# The methods a repository inherits from Spring Data's JpaRepository<T, ID>; a diagram
# shows those its function calls, T and ID replaced by the types of the repository.
JPA_OPS = {
    "save": ("save(entity: T)", "T"),
    "saveAll": ("saveAll(entities: Iterable<T>)", "List<T>"),
    "findById": ("findById(id: ID)", "Optional<T>"),
    "findAllById": ("findAllById(ids: Iterable<ID>)", "List<T>"),
    "findAll": ("findAll()", "List<T>"),
    "delete": ("delete(entity: T)", "void"),
}


def inherited(model: ClassModel, used: set) -> list[Member]:
    """The methods of JPA_OPS among `used`, with the types of `JpaRepository<T, ID>` the
    interface is declared with."""
    src = (REPO / model.source).read_text(encoding="utf-8")
    head = re.search(rf"\binterface\s+{model.name}\b[^{{]*?JpaRepository<\s*(\w+)\s*,\s*(\w+)\s*>", src)
    if head is None:
        return []
    typed = lambda s: re.sub(r"\bID\b", head[2], re.sub(r"\bT\b", business(head[1]), s))  # noqa: E731
    return [Member(typed(sig), typed(ret), "public") for op, (sig, ret) in JPA_OPS.items() if op in used]


# ============================================================================ diagrams
def JT(rel):
    return java_class(rel, typed=True)


def K(model, attributes=None, operations=None):
    return model.keep(attributes, operations)


def module(rel, ops, name=None):
    """An ai-service module drawn as a class named by its file (chat.py): its functions."""
    m = py_module(rel, typed=True)
    return ClassModel(name or Path(rel).name, "", [], m.keep([], ops).operations, m.source)


class Tiers:
    """One function drawn in the course's three tiers (the sample report, section 9:
    pages, then the do*.jsp that handle a request, then DAO classes that extend one DAO
    class, then the entities): React pages, the controllers that take their requests,
    the classes that read and write the data (repositories that extend JpaRepository,
    clients of Redis, files and ai-service), the JPA entities. The services between a
    controller and its data are not drawn: a controller depends on each data class its
    shown operations reach through them, and a data class shows the methods so reached
    (code_model.java_reach, followed through every class of `via`)."""

    def __init__(self, via, dao):
        self.via = via                  # type -> rel: the classes passed through, not drawn
        self.dao = dao                  # type -> (rel, interface name or None)
        self.used: dict[str, set] = {}
        self.reached: dict[str, set] = {}

    def controller(self, key, rel, ops=None):
        model = JT(rel)
        ops = ops or [o.name for o in model.operations if o.visibility == "public"]
        out, todo, seen = {}, [(rel, tuple(o.split("(")[0] for o in ops))], set()
        while todo:
            r, ms = todo.pop()
            if (r, ms) in seen:
                continue
            seen.add((r, ms))
            calls = java_reach(r, list(ms))
            for a in JT(r).attributes:
                if a.name not in calls:
                    continue
                if a.type in self.dao:
                    out.setdefault(a.type, set()).update(calls[a.name])
                elif a.type in self.via:
                    todo.append((self.via[a.type], tuple(sorted(calls[a.name]))))
        for t, ms in out.items():
            self.used.setdefault(t, set()).update(ms)
        self.reached[key] = set(out)
        return K(model, [], ops)

    def model(self, t):
        rel, name = self.dao[t]
        m = java_interface(rel, name) if name else JT(rel)
        used = self.used.get(t, set())
        own = {o.name.split("(")[0] for o in m.operations}
        out = m.keep(None, [o.name for o in m.operations if o.name.split("(")[0] in used])
        out.operations += inherited(m, used - own)
        return out


def name_only(rel):
    """An entity on a design class diagram: its attributes and its relations are on the
    entity class diagram of the same service (TK3_*)."""
    return K(JT(rel), [], [])


def held_pages(drawn):
    """(page, component inside it) among the drawn pages: the page, or a component of it that
    is not drawn, holds <Component> in its code."""
    src = REPO / "frontend/src"
    files = {f.stem: f.read_text(encoding="utf-8") for f in src.rglob("*.tsx") if ".test" not in f.name}
    drawn, out = set(drawn), []
    for whole in sorted(drawn):
        todo, seen = [whole], set()
        while todo:
            name = todo.pop()
            for tag in sorted(set(re.findall(r"<([A-Z]\w+)", files.get(name, ""))) - seen - {whole}):
                seen.add(tag)
                if tag in drawn:
                    out.append((whole, tag))
                else:
                    todo.append(tag)
    return out


def relations(names):
    """The relations between the drawn entities, the same as on the entity diagrams:
    (class, other, their multiplicities, field, the diamond on the first)."""
    return [r for r in (*pt_bce.joined(), *(c[:5] + ("",) for c in pt_bce.COUNTED))
            if r[0] != r[1] and {r[0], r[1]} <= set(names)]


def service(d, t, pages, controllers, data, entities, page_links, gens, http=(), rels=None, modules=()):
    """The design class diagram of one service: its pages, its controllers, the classes that
    read and write the data, its entities. pages, controllers, entities, modules: {key: model};
    data: {key: type} of the data classes; page_links: (page, controller); gens: (repository,
    entity) pairs; rels: the relations between the entities, if not those of pt_bce.RELS.
    Association: a class works through another one, or an entity refers to another one (with
    multiplicities); composition: a component inside a page, an entity deleted with another
    one; aggregation: a whole whose parts live on without it."""
    d.add(**pages, **controllers, **{k: t.model(ty) for k, ty in data.items()}, **dict(modules), **entities)
    for pg, c in page_links:
        d.use(pg, c)
    page_key = {m.name: k for k, m in pages.items()}
    for whole, part in held_pages(page_key):
        d.part(page_key[whole], page_key[part])
    key_of = {ty: k for k, ty in data.items()}
    for c, types in t.reached.items():
        missing = types - set(key_of)
        assert not missing, f"{d.name}: {c} reaches {missing}, not drawn"
        for ty in sorted(types, key=lambda ty: list(data.values()).index(ty)):
            d.use(c, key_of[ty])
    unreached = set(data.values()) - set().union(*t.reached.values())
    assert not unreached, f"{d.name}: {unreached} drawn but not reached"
    for r, ent in gens:
        d.use(r, ent)
    for a, b, label in http:
        d.use(a, b, label)
    ent_key = {d.models[k].name: k for k in entities}
    for a, b, *rest in rels or relations(ent_key):
        d.rel(ent_key[a], ent_key[b], *rest)
    return d.build()


def pages(**names):
    return {k: page(n) for k, n in names.items()}


I, DOC, AS, W, S = "identity-service:", "document-service:document/", "assistant-service:", "workplace-service:", "work-service:"
F, EV = "work-service:feed/", "work-service:evaluation/"
CHAT_REPOS = AS + "chat/ChatRepositories"
USER = "platform-directory:user/User"
LEADER = ("us", "0..1", "0..*")           # the manager of a user is a user
CLIENT = ("platform-common:ai/AiGatewayClient", None)


def identity_design(p):
    """TK2_2: identity-service. AccountCheckController and UserDirectoryController have no
    page: the gateway and the other services call them."""
    d = Design(p, "TK2_2_lop_thiet_ke_identity")
    t = Tiers({"AuthService": I + "auth/AuthService", "PasswordResetService": I + "reset/PasswordResetService",
               "ProfileService": I + "user/ProfileService", "CurrentAccount": I + "user/CurrentAccount",
               "UserService": I + "user/UserService", "EmployeeImportService": I + "user/EmployeeImportService",
               "DepartmentService": I + "department/DepartmentService"},
              {"UserRepository": (I + "user/UserRepository", None),
               "PasswordResetRequestRepository": (I + "reset/PasswordResetRequestRepository", None),
               "DepartmentRepository": (I + "department/DepartmentRepository", None)})
    ctl = {"ac": t.controller("ac", I + "auth/AuthController"), "mc": t.controller("mc", I + "user/MeController"),
           "uc": t.controller("uc", I + "user/UserController"),
           "pc": t.controller("pc", I + "reset/PasswordResetController"),
           "dc": t.controller("dc", I + "department/DepartmentController"),
           "cc": t.controller("cc", I + "user/AccountCheckController"),
           "xc": t.controller("xc", I + "user/UserDirectoryController")}

    d.corners(dict(
        cf=(224, 0), xc=(576, 24), pp=(40, 32), cc=(920, 40), ur=(608, 144), mc=(16, 168), dc=(1144, 184),
        ac=(0, 312), dr=(1096, 336), dm=(1544, 352), lp=(160, 432), re=(488, 432), us=(752, 432), de=(936, 432),
        rr=(352, 536), pc=(952, 536), up=(1400, 536), uc=(768, 704), ie=(1392, 848)))
    d.ports[("ur", "uc")] = ("bottom", 272)
    d.ports[("uc", "ur")] = ("top", 112)
    d.ports[("ur", "pc")] = ("right", 216)
    d.ports[("pc", "ur")] = ("top", 112)
    return service(d, t, pages(lp="LoginPage", cf="ChangePasswordForm", pp="ProfilePage", up="UsersPage",
                               ie="ImportEmployees", dm="DepartmentManager"), ctl,
                   {"ur": "UserRepository", "rr": "PasswordResetRequestRepository", "dr": "DepartmentRepository"},
                   {"us": name_only(I + "user/User"), "re": name_only(I + "reset/PasswordResetRequestEntity"),
                    "de": name_only(I + "department/Department")},
                   [("lp", "ac"), ("cf", "mc"), ("pp", "mc"), ("up", "uc"), ("up", "pc"), ("ie", "uc"), ("dm", "dc")],
                   [("ur", "us"), ("rr", "re"), ("dr", "de")])


def document_design(p):
    """TK2_3: document-service; its clients call three modules of ai-service. CitationModal
    opens from ChatPage, but the cited page comes from this service."""
    d = Design(p, "TK2_3_lop_thiet_ke_document")
    t = Tiers({n: DOC + n for n in ("DocumentService", "DocumentReviewService", "DocumentComparisonService",
                                    "IngestionQueue", "IngestionService")},
              {n: (DOC + n, None) for n in ("DocumentRepository", "DocumentVersionRepository", "DocumentChunkRepository",
                                            "IngestionTaskRepository", "AiParseClient", "AiIngestClient",
                                            "AiCompareClient", "AiFieldClient")})
    ctl = {"dc": t.controller("dc", DOC + "DocumentController"),
           "rc": t.controller("rc", DOC + "DocumentReviewController"),
           "ic": t.controller("ic", DOC + "IngestionController")}

    d.corners(dict(
        ig=(730, 0), fi=(40, 40), ac=(730, 104), fc=(0, 130), co=(800, 256), dp=(0, 264), cm=(300, 312),
        cc=(740, 338), ex=(976, 436), pc=(704, 444), dc=(0, 446), dr=(904, 548), rc=(1480, 548), de=(704, 588),
        vr=(752, 716), pg=(0, 808), ve=(704, 952), rq=(1550, 1030), cr=(920, 1040), ce=(744, 1044),
        up=(400, 1128), cp=(1480, 1150), tr=(920, 1164), te=(704, 1168), gp=(1740, 1190), dd=(152, 1224),
        ic=(960, 1292)))
    return service(d, t, pages(dp="DocumentsPage", dd="DocumentDetailPage", cm="CitationModal", up="UploadPage",
                               pg="ProposeGuide", rq="ReviewQueuePage", gp="GovernancePanel", cp="ComparisonPanel"), ctl,
                   {"dr": "DocumentRepository", "vr": "DocumentVersionRepository", "cr": "DocumentChunkRepository",
                    "tr": "IngestionTaskRepository", "cc": "AiCompareClient", "pc": "AiParseClient",
                    "ac": "AiIngestClient", "fc": "AiFieldClient"},
                   {"de": name_only(DOC + "DocumentEntity"), "ve": name_only(DOC + "DocumentVersionEntity"),
                    "ce": name_only(DOC + "DocumentChunkEntity"), "te": name_only(DOC + "IngestionTaskEntity")},
                   [("dp", "dc"), ("dd", "dc"), ("cm", "dc"), ("up", "dc"), ("up", "ic"), ("pg", "dc"), ("rq", "rc"),
                    ("gp", "rc"), ("cp", "rc")], [("dr", "de"), ("vr", "ve"), ("cr", "ce"), ("tr", "te")],
                   http=[("fc", "fi", "POST /api/v1/suggest-fields"), ("cc", "co", "POST /api/v1/compare"),
                         ("pc", "ex", "POST /api/v1/extract"), ("ac", "ig", "POST /api/v1/ingest")],
                   modules={"fi": module("app/api/v1/fields.py", ["suggest_fields"]),
                            "co": module("app/api/v1/compare.py", ["compare_upload"]),
                            "ex": module("app/api/v1/extract.py", ["extract_pdf"]),
                            "ig": module("app/api/v1/ingest.py", ["ingest_chunks", "delete_document_vectors"])})


def assistant_design(p):
    """TK2_4: assistant-service; the answer comes from ai-service through AiGatewayClient."""
    d = Design(p, "TK2_4_lop_thiet_ke_assistant")
    t = Tiers({"ChatHistoryService": AS + "chat/ChatHistoryService", "AiGatewayService": AS + "ai/AiGatewayService",
               "QaSuggestionService": AS + "chat/QaSuggestionService"},
              {**{n: (CHAT_REPOS, n) for n in ("ChatSessionRepository", "ChatMessageRepository", "ChatCitationRepository",
                                               "QaSuggestionRepository")},
               **{n: (AS + "ai/" + n, None) for n in ("AiAuditLogRepository", "AiRateLimiter", "AiAnswerCache",
                                                      "AiMonitoringService")}, "AiGatewayClient": CLIENT})
    ctl = {"gc": t.controller("gc", AS + "ai/AiGatewayController"),
           "hc": t.controller("hc", AS + "chat/ChatHistoryController"),
           "qc": t.controller("qc", AS + "chat/QaSuggestionController")}

    d.corners(dict(
        gr=(1240, 0), sq=(560, 8), qc=(776, 16), ge=(1520, 152), mr=(840, 160), ca=(72, 240), me=(1552, 256),
        ce=(1728, 256), sr=(872, 312), se=(1552, 360), au=(176, 448), mp=(680, 448), ae=(0, 472),
        cp=(1016, 496), hc=(1296, 496), gc=(584, 568), rl=(304, 592), cr=(1280, 664), gw=(200, 752),
        sp=(696, 752), mo=(920, 752), py=(56, 888)))
    d.ports[("hc", "gr")] = ("top", 408)
    return service(d, t, pages(cp="ChatPage", sp="SearchPage", sq="SuggestionQueuePage", mp="AiMonitoringPage"), ctl,
                   {"sr": "ChatSessionRepository", "mr": "ChatMessageRepository", "cr": "ChatCitationRepository",
                    "gr": "QaSuggestionRepository", "au": "AiAuditLogRepository", "rl": "AiRateLimiter",
                    "ca": "AiAnswerCache", "gw": "AiGatewayClient", "mo": "AiMonitoringService"},
                   {"se": name_only(AS + "chat/ChatSessionEntity"), "me": name_only(AS + "chat/ChatMessageEntity"),
                    "ce": name_only(AS + "chat/ChatCitationEntity"), "ge": name_only(AS + "chat/QaSuggestionEntity"),
                    "ae": name_only(AS + "ai/AiAuditLogEntity")},
                   [("cp", "gc"), ("cp", "hc"), ("sp", "gc"), ("mp", "gc"), ("sq", "qc")],
                   [("sr", "se"), ("mr", "me"), ("cr", "ce"), ("gr", "ge"), ("au", "ae")],
                   http=[("gw", "py", "POST /api/v1/chat/ask")],
                   modules={"py": module("app/api/v1/chat.py", ["ask_document_question", "scope_counts"])})


def workplace_design(p):
    """TK2_5: workplace-service. WorkFeedController has no page: work-service calls it."""
    d = Design(p, "TK2_5_lop_thiet_ke_workplace")
    t = Tiers({"LeaveService": W + "leave/LeaveService", "HolidayCalendar": W + "holiday/HolidayCalendar",
               "TicketService": W + "ticket/TicketService", "ReportService": W + "report/ReportService",
               "ApprovalLog": W + "approval/ApprovalLog", "NotificationService": W + "notification/NotificationService",
               "CurrentAccount": "platform-directory:user/CurrentAccount"},
              {"LeaveRequestRepository": (W + "leave/LeaveRequestRepository", None),
               "PublicHolidayRepository": (W + "holiday/PublicHolidayRepository", None),
               "TicketRepository": (W + "ticket/TicketRepository", None),
               "TicketAttachmentStore": (W + "ticket/TicketAttachmentStore", None),
               "ReportQueries": (W + "report/ReportQueries", None), "AiGatewayClient": CLIENT,
               "ApprovalRepository": (W + "approval/ApprovalRepository", None),
               "NotificationRepository": (W + "notification/NotificationRepository", None),
               "UserRepository": ("platform-directory:user/UserRepository", None)})
    ctl = {"hc": t.controller("hc", W + "holiday/HolidayController"), "lc": t.controller("lc", W + "leave/LeaveController"),
           "tc": t.controller("tc", W + "ticket/TicketController"),
           "nc": t.controller("nc", W + "notification/NotificationController"),
           "pc": t.controller("pc", W + "report/ReportController"), "fc": t.controller("fc", W + "feed/WorkFeedController")}

    d.corners(dict(
        rq=(232, 0), py=(1584, 16), tp=(1240, 32), st=(880, 64), ai=(1544, 168), pc=(368, 224), rp=(48, 232),
        tc=(1112, 288), nc=(424, 344), ur=(776, 344), xp=(1744, 368), tb=(152, 392), nr=(464, 480),
        qp=(1744, 528), ne=(800, 632), us=(992, 632), te=(1152, 632), tr=(1320, 640), le=(920, 736),
        ae=(1096, 736), lc=(280, 792), lp=(0, 824), ar=(904, 840), lr=(936, 936), he=(776, 1008),
        ap=(336, 1016), hp=(112, 1032), hr=(584, 1128), fc=(1304, 1128), hc=(240, 1208)))
    d.ports[("us", "ur")] = ("top", 24)
    d.ports[("ur", "us")] = ("bottom", 240)
    d.ports[("ur", "lc")] = ("bottom", 24)
    d.ports[("us", "le")] = ("bottom", 16)
    d.ports[("le", "us")] = ("top", 88)
    d.ports[("he", "le")] = ("top", 80)
    d.ports[("us", "ae")] = ("bottom", 72)
    d.ports[("ae", "us")] = ("left", 16)
    d.ports[("ae", "le")] = ("left", 32)
    d.ports[("le", "ae")] = ("right", 32)
    return service(d, t, pages(hp="HolidayCalendar", lp="LeavePage", ap="ApprovalsPage", tp="TicketsPage",
                               qp="TicketQueuePage", xp="ExternalAiHelp", rp="ReportsPage", tb="Topbar"), ctl,
                   {"hr": "PublicHolidayRepository", "lr": "LeaveRequestRepository", "ar": "ApprovalRepository",
                    "nr": "NotificationRepository", "ur": "UserRepository", "rq": "ReportQueries",
                    "tr": "TicketRepository", "st": "TicketAttachmentStore", "ai": "AiGatewayClient"},
                   {"he": name_only(W + "holiday/PublicHoliday"), "le": name_only(W + "leave/LeaveRequestEntity"),
                    "ae": name_only(W + "approval/ApprovalEntity"), "ne": name_only(W + "notification/NotificationEntity"),
                    "us": name_only(USER), "te": name_only(W + "ticket/TicketEntity")},
                   [("hp", "hc"), ("lp", "lc"), ("ap", "lc"), ("tp", "tc"), ("qp", "tc"), ("xp", "tc"), ("rp", "pc"),
                    ("tb", "nc")],
                   [("hr", "he"), ("lr", "le"), ("ar", "ae"), ("nr", "ne"), ("ur", "us"), ("tr", "te")],
                   http=[("ai", "py", "POST /api/v1/tickets/…")],
                   modules={"py": module("app/api/v1/tickets.py",
                                         ["classify_ticket", "suggest_handling", "external_help_draft", "external_help"])})


# The classes of work-service and the copies it keeps (HandledTicket, ApprovedLeave).
WORK_RELS = [
    ("WorkTask", "TaskUpdate", "1", "0..*", "task", "Composited"),
    ("WorkTask", "TimeEntry", "0..1", "0..*", "task"),
    ("HandledTicket", "TimeEntry", "0..1", "0..*", "ticket"),
    ("User", "TaskUpdate", "1", "0..*", "actor"),
    ("User", "WorkTask", "1..2", "0..*", "creator, assignee"),
    ("User", "TimeEntry", "1..2", "0..*", "user, reviewer"),
    ("User", "HandledTicket", "0..1", "0..*", "assigneeId"),
    ("User", "ApprovedLeave", "1", "0..*", "userId"),
    ("User", "Evaluation", "1..2", "0..*", "employee, reviewer"),
    ("EvaluationPeriod", "Evaluation", "1", "0..*", "period"),
    ("Evaluation", "EvaluationScore", "1", "0..*", "evaluation", "Composited"),
    ("TimeEntry", "PublicHoliday", "0..*", "0..1", "workDate"),             # WorkCalendar counts the working days
    ("EvaluationCriterion", "User", "0..*", "0..*", "departmentId"),        # CriteriaService.inForce(departmentId of the employee)
]


def work_design(p):
    """TK2_6: work-service."""
    d = Design(p, "TK2_6_lop_thiet_ke_work")
    t = Tiers({"TaskService": S + "task/TaskService", "TimeService": S + "timesheet/TimeService",
               "WorkCalendar": S + "timesheet/WorkCalendar", "EvaluationService": EV + "EvaluationService",
               "CriteriaService": EV + "CriteriaService", "FigureService": S + "figures/FigureService",
               "TeamScope": S + "team/TeamScope", "TeamService": S + "team/TeamService",
               "CurrentAccount": "platform-directory:user/CurrentAccount"},
              {"WorkTaskRepository": (S + "task/WorkTaskRepository", None),
               "TaskUpdateRepository": (S + "task/TaskUpdateRepository", None),
               "TimeEntryRepository": (S + "timesheet/TimeEntryRepository", None),
               "HandledTicketRepository": (F + "HandledTicketRepository", None),
               "PublicHolidayRepository": (F + "PublicHolidayRepository", None),
               "ApprovedLeaveRepository": (F + "ApprovedLeaveRepository", None),
               "EvaluationPeriodRepository": (EV + "EvaluationPeriodRepository", None),
               "EvaluationRepository": (EV + "EvaluationRepository", None),
               "EvaluationCriterionRepository": (EV + "EvaluationCriterionRepository", None),
               "FigureQueries": (S + "figures/FigureQueries", None),
               "TeamQueries": (S + "team/TeamQueries", None),
               "UserRepository": ("platform-directory:user/UserRepository", None)})
    ctl = {"ic": t.controller("ic", S + "timesheet/TimeController"), "tc": t.controller("tc", S + "task/TaskController"),
           "pc": t.controller("pc", S + "team/PeopleController"), "fc": t.controller("fc", S + "figures/FigureController"),
           "ec": t.controller("ec", EV + "EvaluationController"), "mc": t.controller("mc", S + "team/TeamController")}

    d.corners(dict(
        le=(720, 0), tm=(776, 850), mc=(976, 850), tq=(776, 916), lr=(944, 0), er=(752, 96), ef=(1736, 120), mt=(1528, 168), ph=(856, 304), ic=(1336, 304),
        vr=(0, 320), te=(824, 400), pe=(992, 400), ve=(440, 496), de=(216, 504), us=(696, 512), ke=(864, 512),
        kr=(1056, 512), pr=(88, 600), wr=(960, 600), se=(432, 608), we=(800, 616), rv=(1704, 624),
        he=(768, 744), tp=(264, 752), hr=(944, 760), pf=(504, 768), tc=(1432, 926), ce=(48, 800), ur=(768, 1022),
        ec=(0, 1086), ke2=(704, 1182), pc=(1016, 1182), tf=(1264, 1182), tw=(1584, 1182), td=(1816, 1206),
        cr=(656, 1286), fg=(1528, 1326), dp=(288, 1374), me=(40, 1382), my=(1840, 1414), fq=(520, 1422),
        fc=(1208, 1462)))
    d.ports[("tw", "rv")] = ("right", 20)
    d.ports[("rv", "tw")] = ("right", 60)
    return service(d, t, pages(mt="MyTimePage", ef="TimeEntryForm", rv="TimeReview", tw="TeamWorkPage", tf="TaskForm",
                               td="TaskDrawer", my="MyTasksPage", fg="TeamFigures", me="MyEvaluationsPage",
                               dp="EvaluationDetailPage", tp="TeamEvaluationsPage", pf="PeriodForm", ce="CriteriaEditor",
                               tm="TeamPage"),
                   ctl,
                   {"er": "TimeEntryRepository", "kr": "HandledTicketRepository", "lr": "ApprovedLeaveRepository",
                    "ph": "PublicHolidayRepository", "wr": "WorkTaskRepository", "hr": "TaskUpdateRepository",
                    "ur": "UserRepository", "fq": "FigureQueries", "pr": "EvaluationPeriodRepository",
                    "vr": "EvaluationRepository", "cr": "EvaluationCriterionRepository", "tq": "TeamQueries"},
                   {"te": name_only(S + "timesheet/TimeEntry"), "ke": name_only(F + "HandledTicket"),
                    "le": name_only(F + "ApprovedLeave"), "pe": name_only(F + "PublicHoliday"),
                    "we": name_only(S + "task/WorkTask"), "he": name_only(S + "task/TaskUpdate"), "us": name_only(USER),
                    "de": name_only(EV + "EvaluationPeriod"), "ve": name_only(EV + "Evaluation"),
                    "se": name_only(EV + "EvaluationScore"), "ke2": name_only(EV + "EvaluationCriterion")},
                   [("mt", "ic"), ("ef", "ic"), ("rv", "ic"), ("tw", "tc"), ("tf", "tc"), ("tf", "pc"), ("td", "tc"),
                    ("my", "tc"), ("my", "fc"), ("fg", "fc"), ("me", "ec"), ("dp", "ec"), ("tp", "ec"), ("pf", "ec"),
                    ("ce", "ec"), ("tm", "mc")],
                   [("er", "te"), ("kr", "ke"), ("lr", "le"), ("ph", "pe"), ("wr", "we"), ("hr", "he"), ("ur", "us"),
                    ("pr", "de"), ("vr", "ve"), ("cr", "ke2")],
                   rels=WORK_RELS)


# ------------------------------------------------------------------ entity classes
# Entity of the analysis -> the class of the code; Claim and AgentRule are Neo4j nodes, not classes.
TABLES = {
    "identity": {"User": I + "user/User", "Department": I + "department/Department",
                 "PasswordResetRequest": I + "reset/PasswordResetRequestEntity"},
    "document": {"Document": DOC + "DocumentEntity", "DocumentVersion": DOC + "DocumentVersionEntity",
                 "DocumentChunk": DOC + "DocumentChunkEntity", "IngestionTask": DOC + "IngestionTaskEntity"},
    "assistant": {"ChatSession": AS + "chat/ChatSessionEntity", "ChatMessage": AS + "chat/ChatMessageEntity",
                  "ChatCitation": AS + "chat/ChatCitationEntity", "QaSuggestion": AS + "chat/QaSuggestionEntity",
                  "AiAuditLog": AS + "ai/AiAuditLogEntity"},
    "workplace": {"LeaveRequest": W + "leave/LeaveRequestEntity", "Approval": W + "approval/ApprovalEntity",
                  "Ticket": W + "ticket/TicketEntity", "Notification": W + "notification/NotificationEntity",
                  "PublicHoliday": W + "holiday/PublicHoliday"},
    "work": {"WorkTask": S + "task/WorkTask", "TaskUpdate": S + "task/TaskUpdate", "TimeEntry": S + "timesheet/TimeEntry",
             "EvaluationPeriod": EV + "EvaluationPeriod", "Evaluation": EV + "Evaluation",
             "EvaluationScore": EV + "EvaluationScore", "EvaluationCriterion": EV + "EvaluationCriterion"},
}
ENTITY = {e: rel for es in TABLES.values() for e, rel in es.items()}


def service_entities(p, name, svc, others=(), copies=None):
    """The entity classes of one service with every attribute, its type and their relations.
    others: {class of another service: attributes shown} that this service names by value;
    copies: {entity: class of this service}, the copies it keeps of data of other services."""
    d = Design(p, name)
    copies = copies or {}
    d.add(**{e: JT(rel) for e, rel in {**TABLES[svc], **copies}.items()},
          **{e: K(JT(ENTITY[e]), list(attrs), []) for e, attrs in dict(others).items()})
    for a, b, ma, mb, fields, agg in (*pt_bce.joined(), *(c[:5] + ("",) for c in pt_bce.COUNTED)):
        if a == b or not {a, b} <= set(d.models) or {a, b} <= set(dict(others)):
            continue
        d.rel(a, b, ma, mb, fields, agg)
    return d


def identity_entities(p):
    """TK3_2."""
    d = service_entities(p, "TK3_2_lop_thuc_the_identity", "identity")
    d.corners({
        "PasswordResetRequest": (0, 0), "User": (232, 40), "Department": (0, 224)})
    d.loop("User", *LEADER[1:])
    return d.build()


def document_entities(p):
    """TK3_3: User is a class of identity-service, named by its e-mail."""
    d = service_entities(p, "TK3_3_lop_thuc_the_document", "document", {"User": ["id", "email"]})
    d.corners({
        "IngestionTask": (0, 0), "DocumentVersion": (216, 0), "Document": (464, 64), "DocumentChunk": (0, 240),
        "User": (464, 424)})
    return d.build()


def assistant_entities(p):
    """TK3_4: User, Document and DocumentChunk are classes of other services."""
    d = service_entities(p, "TK3_4_lop_thuc_the_assistant", "assistant",
                         {"User": ["id", "email"], "Document": ["id", "documentCode"],
                          "DocumentChunk": ["id", "documentId", "versionId"]})
    d.corners({
        "ChatCitation": (0, 0), "ChatMessage": (232, 0), "QaSuggestion": (464, 0), "Document": (712, 48),
        "ChatSession": (320, 288), "User": (552, 288), "AiAuditLog": (712, 168), "DocumentChunk": (40, 320)})
    return d.build()


def workplace_entities(p):
    """TK3_5: the users are the copy this service keeps."""
    d = service_entities(p, "TK3_5_lop_thuc_the_workplace", "workplace", copies={"User": USER})
    d.corners({
        "Notification": (56, 72), "User": (288, 0), "Ticket": (632, 120), "LeaveRequest": (168, 360),
        "Approval": (400, 360), "PublicHoliday": (0, 456)})
    d.loop("User", *LEADER[1:])
    return d.build()


def work_entities(p):
    """TK3_6: with the classes it copies from other services (User, PublicHoliday,
    ApprovedLeave, HandledTicket)."""
    d = Design(p, "TK3_6_lop_thuc_the_work")
    d.add(up=JT(S + "task/TaskUpdate"), wt=JT(S + "task/WorkTask"), te=JT(S + "timesheet/TimeEntry"),
          ht=JT(F + "HandledTicket"), al=JT(F + "ApprovedLeave"), us=JT(USER), ph=JT(F + "PublicHoliday"),
          cr=JT(S + "evaluation/EvaluationCriterion"), pe=JT(S + "evaluation/EvaluationPeriod"),
          ev=JT(S + "evaluation/Evaluation"), sc=JT(S + "evaluation/EvaluationScore"))
    d.corners({
        "sc": (120, 0), "al": (336, 64), "cr": (544, 32), "ev": (120, 224), "us": (376, 224), "up": (720, 224),
        "wt": (720, 440), "pe": (0, 576), "ht": (240, 576), "te": (480, 576), "ph": (512, 904)})
    key = {d.models[k].name: k for k in d.order}
    for a, b, *rest in WORK_RELS:
        d.rel(key[a], key[b], *rest)
    d.loop(*LEADER)
    return d.build()


def entities(p):
    """TK3_1: the entity classes of the whole system.
    Each class shows its id and its main attributes with their types; all of them are on the
    diagram of its service (TK3_2 to TK3_6). The copies a service keeps of the users, holidays,
    leave requests and tickets of another one are one class here."""
    d = Design(p, "TK3_1_lop_thuc_the_he_thong")
    def shown(e):
        m = JT(ENTITY[e])
        key = [x.name for x in m.attributes if x.name == "id"]
        return K(m, key + [a for a in pt_bce.ENT[e]], [])
    d.add(**{e: shown(e) for e in ENTITY})
    d.corners(WHOLE_SYSTEM)
    pt_bce._relations(d, ENTITY)
    return d.build()


# Where the classes of TK3_1 stand.
WHOLE_SYSTEM = {
    "IngestionTask": (400, 0), "ChatCitation": (16, 256), "DocumentChunk": (200, 176),
    "DocumentVersion": (392, 176), "Document": (592, 168), "ChatMessage": (96, 448), "ChatSession": (320, 392),
    "AiAuditLog": (640, 384), "EvaluationCriterion": (832, 352), "EvaluationScore": (1048, 352),
    "QaSuggestion": (288, 544), "User": (456, 568), "Department": (832, 504), "Evaluation": (1024, 520),
    "LeaveRequest": (0, 664), "Approval": (224, 696), "PasswordResetRequest": (776, 664),
    "EvaluationPeriod": (1048, 744), "Ticket": (328, 864), "Notification": (552, 808),
    "TaskUpdate": (712, 832), "WorkTask": (592, 1000), "PublicHoliday": (136, 1088), "TimeEntry": (384, 1120)}


DIAGRAMS = [identity_design, document_design, assistant_design, workplace_design, work_design, entities,
            identity_entities, document_entities, assistant_entities, workplace_entities, work_entities]
