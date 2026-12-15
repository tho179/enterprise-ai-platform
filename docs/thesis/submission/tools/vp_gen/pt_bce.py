"""Analysis class diagrams, drawn as the course method asks (softwaredesign.home.blog,
"Biểu đồ lớp modul phân tích" and "Lớp thực thể phân tích"):

* one diagram per service, with only boundary classes and entity classes, no control
  class, no actor, no stereotype, no note;
* a boundary class is one screen (a React page, panel or dialog); its attributes are the
  screen's components, prefixed in (typed in), out (shown) or sub (submits), named as the
  code names them; a boundary class has no method;
* a method sits on the entity class its result (else its input) concerns, named as the
  code method that carries it out (a Service, Repository or ai-service function: OPS
  below records which), written as name() only;
* attributes have no type and no id; an association carries its multiplicities and no name
  (the author's choice), and two classes are joined by one line;
* the relations among entities come from one list (RELS), so each service's diagram
  shows exactly the relations of the whole-system entity diagram (PT_4) among its classes.

Everything is data (SCREENS, ENT, RELS, MODULES) so that verify_diagrams.py can check each
name against the code. Connectors are routed here (fix_vp_svg.ROUTED_BY_HAND).
"""
from __future__ import annotations

from classgen import ClassDiagram, estimate
from code_model import ClassModel, Member
from compact import Design, Net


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
                                                      ("in", "note"), ("out", "tickets"), ("sub", "assign"),
                                                      ("sub", "reclassify"), ("sub", "resolve"), ("sub", "close")]),
    "ExternalAiHelp": ("components/workflow/ExternalAiHelp.tsx", [("in", "text"), ("in", "tried"),
                                                                  ("out", "help"), ("sub", "askExternalAi")]),
    "ProposeGuide": ("components/workflow/ProposeGuide.tsx", [("in", "title"), ("in", "content"),
                                                              ("sub", "proposeItGuide")]),
    "TeamWorkPage": ("pages/TeamWorkPage.tsx", [("in", "search"), ("in", "filter"), ("out", "counts"),
                                                ("sub", "onEdit")]),
    "TaskForm": ("components/work/TaskForm.tsx", [("in", "assigneeId"), ("in", "title"), ("in", "description"),
                                                  ("in", "range"), ("in", "estimatedHours"), ("in", "priority"),
                                                  ("sub", "create"), ("sub", "update")]),
    "TaskDrawer": ("components/work/TaskDrawer.tsx", [("in", "progress"), ("in", "note"), ("out", "history"),
                                                      ("sub", "submit"), ("sub", "accept"), ("sub", "return"),
                                                      ("sub", "cancel")]),
    "TimeEntryForm": ("components/work/TimeEntryForm.tsx", [("in", "workDate"), ("in", "hours"), ("in", "activity"),
                                                            ("in", "workItemId"), ("in", "note"), ("sub", "save")]),
    "TimeReview": ("components/work/TimeReview.tsx", [("in", "status"), ("in", "chosen"), ("in", "reason"),
                                                      ("sub", "review")]),
    "PeriodForm": ("components/evaluation/PeriodForm.tsx", [("in", "name"), ("in", "range"), ("in", "selfDue"),
                                                            ("in", "reviewDue"), ("sub", "openPeriod")]),
    "CriteriaEditor": ("components/evaluation/CriteriaEditor.tsx", [("in", "departmentId"), ("in", "rows"),
                                                                    ("sub", "saveCriteria")]),
    "TeamEvaluationsPage": ("pages/TeamEvaluationsPage.tsx", [("in", "periodId"), ("in", "status"), ("in", "search"),
                                                              ("out", "progress"), ("out", "list"),
                                                              ("sub", "closePeriod")]),
    "EvaluationDetailPage": ("pages/EvaluationDetailPage.tsx", [("in", "scores"), ("in", "comment"), ("in", "response"),
                                                                ("out", "detail"), ("sub", "score"),
                                                                ("sub", "answer")]),
    "ProfilePage": ("pages/ProfilePage.tsx", [("in", "phone"), ("out", "profile"), ("sub", "phone")]),
    "UsersPage": ("pages/UsersPage.tsx", [("in", "query"), ("in", "fullName"), ("in", "email"), ("in", "role"),
                                          ("in", "departmentId"), ("out", "users"), ("out", "counts"),
                                          ("out", "resetRequests"), ("sub", "create"), ("sub", "details"),
                                          ("sub", "status"), ("sub", "reset"), ("sub", "rejectReset")]),
    "DepartmentManager": ("components/users/DepartmentManager.tsx",
                          [("in", "code"), ("in", "name"), ("in", "field"), ("in", "headId"),
                           ("sub", "save"), ("sub", "remove")]),
    "ImportEmployees": ("components/users/ImportEmployees.tsx", [("in", "file"), ("out", "result"), ("sub", "run")]),
    "DocumentsPage": ("pages/DocumentsPage.tsx", [("in", "query"), ("in", "category"), ("in", "status"),
                                                  ("out", "documents"), ("sub", "retry"), ("sub", "delete")]),
    "DocumentDetailPage": ("pages/DocumentDetailPage.tsx", [("in", "chunkQuery"), ("in", "versionFile"),
                                                            ("out", "document"), ("out", "chunks"), ("sub", "upload"),
                                                            ("sub", "setCurrent")]),
    "ComparisonPanel": ("components/documents/ComparisonPanel.tsx", [("in", "relation"), ("in", "targetId"),
                                                                     ("out", "data"), ("sub", "choose"),
                                                                     ("sub", "again")]),
    "SearchPage": ("pages/SearchPage.tsx", [("in", "input"), ("in", "documentId"), ("in", "topK"), ("out", "results"),
                                            ("sub", "runSearch")]),
    "AiMonitoringPage": ("pages/AiMonitoringPage.tsx", [("in", "days"), ("out", "data")]),
    "SuggestionQueuePage": ("pages/SuggestionQueuePage.tsx", [("in", "status"), ("in", "reason"), ("out", "list"),
                                                              ("sub", "accept"), ("sub", "reject"),
                                                              ("sub", "download")]),
    "ReportsPage": ("pages/ReportsPage.tsx", [("in", "year"), ("in", "departmentId"), ("out", "report"),
                                              ("out", "employees")]),
    "HolidayCalendar": ("components/leave/HolidayCalendar.tsx", [("in", "year"), ("in", "day"), ("in", "name"),
                                                                 ("sub", "add"), ("sub", "remove")]),
    "Topbar": ("components/layout/Topbar.tsx", [("out", "notifications"), ("sub", "openNotification"),
                                                ("sub", "markAllRead")]),
    "MyTasksPage": ("pages/MyTasksPage.tsx", [("in", "view"), ("out", "figures"), ("out", "tasks")]),
    "MyTimePage": ("pages/MyTimePage.tsx", [("in", "monday"), ("out", "reviewer"), ("out", "sheet"),
                                            ("sub", "removal")]),
    "TeamPage": ("pages/TeamPage.tsx", [("in", "search"), ("out", "query")]),
    "TeamFigures": ("components/work/TeamFigures.tsx", [("in", "range"), ("in", "departmentId"), ("in", "search"),
                                                        ("out", "query")]),
    "MyEvaluationsPage": ("pages/MyEvaluationsPage.tsx", [("out", "query")]),
}

# --------------------------------------------------------------------------- entities
# The fields of the JPA entities (the Neo4j node for Claim and AgentRule), without ids;
# the same list in every diagram.
ENT = {
    "User": ["fullName", "email", "password", "role", "position", "phone", "active", "mustChangePassword"],
    "Department": ["code", "name", "field"],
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
    "PublicHoliday": ["day", "name"],
    "Approval": ["requestType", "decision", "comment", "createdAt"],
    "Notification": ["title", "body", "href", "read"],
    "Ticket": ["ticketCode", "title", "description", "category", "priority", "aiCategory", "status",
                     "resolutionNote", "attachmentName"],
    "WorkTask": ["title", "priority", "status", "startDate", "dueDate", "estimatedHours", "progress",
                 "resultNote"],
    "TaskUpdate": ["action", "progress", "note", "createdAt"],
    "TimeEntry": ["workDate", "hours", "activity", "note", "status", "reviewNote"],
    "EvaluationPeriod": ["name", "startDate", "endDate", "selfDue", "reviewDue", "status"],
    "Evaluation": ["status", "selfComment", "managerComment", "figures", "finalScore", "employeeAgrees",
                   "employeeResponse"],
    "EvaluationScore": ["name", "weight", "selfScore", "managerScore"],
    "EvaluationCriterion": ["name", "description", "weight"],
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
# relationship that holds it, aggregation on the first). The diagrams draw joined(): one line
# for two classes and no name on it; verify_diagrams.py checks the fields against the code.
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
    ("Department", "User", "0..1", "0..*", "department", "Shared"),
    ("User", "Department", "0..1", "0..*", "headId", ""),
    ("User", "WorkTask", "1", "0..*", "creator", ""),
    ("User", "WorkTask", "1", "0..*", "assignee", ""),
    ("WorkTask", "TaskUpdate", "1", "0..*", "task", "Composited"),
    ("User", "TaskUpdate", "1", "0..*", "actor", ""),
    ("User", "TimeEntry", "1", "0..*", "user", ""),
    ("User", "TimeEntry", "0..1", "0..*", "reviewer", ""),
    ("WorkTask", "TimeEntry", "0..1", "0..*", "task", ""),
    ("Ticket", "TimeEntry", "0..1", "0..*", "ticket", ""),
    ("EvaluationPeriod", "Evaluation", "1", "0..*", "period", ""),
    ("User", "Evaluation", "1", "0..*", "employee", ""),
    ("User", "Evaluation", "0..1", "0..*", "reviewer", ""),
    ("Evaluation", "EvaluationScore", "1", "0..*", "evaluation", "Composited"),
    ("Department", "EvaluationCriterion", "0..1", "0..*", "departmentId", ""),
]


# Relations found when the code runs, with no stored reference: (class, class it looks up,
# their multiplicities, the fields compared, the code that does it). The days of a leave
# request and of a timesheet are compared with the holiday calendar; a question is answered
# by the first rule of the Agent that holds, if any.
COUNTED = [
    ("LeaveRequest", "PublicHoliday", "0..*", "0..*", "startDate, endDate",
     ("LeaveService", "HolidayCalendar", "PublicHolidayRepository")),
    ("TimeEntry", "PublicHoliday", "0..*", "0..1", "workDate", ("TimeService", "WorkCalendar", "PublicHolidayRepository")),
    ("ChatMessage", "AgentRule", "0..*", "0..1", "", ("AgentRule", "select_agent_rule")),
]


def joined() -> list:
    """The relations as they are drawn: one line for two classes, without a name. Where two
    fields of one class hold the same other class (the sender and the approver of a leave
    request are both users), the line carries both: 1 and 0..1 make 1..2 users. Department and
    User hold each other: the line is the membership, the head stays an attribute (headId).
    [(class, other, their multiplicities, the fields, the diamond on the first)]"""
    out = []
    for r in RELS:
        twins = [x for x in RELS if {x[0], x[1]} == {r[0], r[1]}]
        if r is not twins[0]:
            continue
        same = [x for x in twins if x[:2] == r[:2]]
        fields = ", ".join(x[4] for x in same)
        out.append((r[0], r[1], "1..2" if len(same) > 1 else r[2], r[3], fields, r[5]))
    return out


# --------------------------------------------------------------------------- services
# One diagram per service: its screens, the screen links (one screen opens or holds the
# other), which entities each screen shows or changes, and the methods:
# entity -> [(method, Class.method carrying it out)]. An entity of another service stands in
# a diagram where this one refers to it.
def of(owner, *methods):
    return [(m, f"{owner}.{m}") for m in methods]


MODULES = {
    "PT_1_lop_phan_tich_identity": dict(
        screens=["LoginPage", "ChangePasswordForm", "ProfilePage", "UsersPage", "ImportEmployees", "DepartmentManager"],
        nav=[("LoginPage", "ChangePasswordForm"), ("ProfilePage", "ChangePasswordForm"),
             ("UsersPage", "ImportEmployees"), ("UsersPage", "DepartmentManager")],
        uses={"LoginPage": ["User", "PasswordResetRequest"], "ChangePasswordForm": ["User"], "ProfilePage": ["User"],
              "UsersPage": ["User", "PasswordResetRequest"], "ImportEmployees": ["User"],
              "DepartmentManager": ["Department"]},
        entities=["User", "PasswordResetRequest", "Department"],
        ops={"User": [*of("AuthService", "login"), *of("JwtService", "generateToken", "verify"),
                      *of("PasswordPolicy", "check"), *of("ProfileService", "update", "changePassword"),
                      *of("UserService", "search", "createUser", "updateDetails", "updateRole", "setManager",
                          "setActive", "resetPassword"), *of("EmployeeImportService", "run")],
             "PasswordResetRequest": of("PasswordResetService", "request", "pending", "closeFor", "reject"),
             "Department": of("DepartmentService", "list", "create", "update", "delete")}),
    "PT_2_lop_phan_tich_document": dict(
        screens=["DocumentsPage", "DocumentDetailPage", "UploadPage", "ProposeGuide", "ReviewQueuePage",
                 "GovernancePanel", "ComparisonPanel"],
        nav=[("DocumentsPage", "DocumentDetailPage"), ("DocumentDetailPage", "GovernancePanel"),
             ("UploadPage", "ComparisonPanel"), ("ReviewQueuePage", "ComparisonPanel"),
             ("GovernancePanel", "ComparisonPanel")],
        uses={"DocumentsPage": ["Document"], "DocumentDetailPage": ["DocumentVersion", "DocumentChunk"],
              "UploadPage": ["Document", "IngestionTask"], "ProposeGuide": ["Document"],
              "ReviewQueuePage": ["DocumentVersion"], "GovernancePanel": ["DocumentVersion"],
              "ComparisonPanel": ["DocumentVersion"]},
        entities=["User", "Document", "DocumentVersion", "DocumentChunk", "IngestionTask"],
        ops={"Document": [*of("DocumentService", "upload", "suggestFields", "proposeItGuide", "list", "get", "delete"),
                          *of("DocumentReviewService", "updateLabels", "retire", "restore")],
             "DocumentVersion": [*of("DocumentService", "store", "uploadVersion", "retry", "setCurrent"),
                                 *of("DocumentReviewService", "pending", "approve", "reject"),
                                 *of("DocumentComparisonService", "compare", "choose"),
                                 *of("IngestionService", "markCurrent")],
             "DocumentChunk": [*of("DocumentService", "chunks", "renderChunkPdf"),
                               *of("IngestionService", "buildAiChunks", "dropSupersededVectors")],
             "IngestionTask": [*of("DocumentService", "status"), *of("IngestionQueue", "submit", "sweep"),
                               *of("IngestionService", "process", "publish")]}),
    "PT_3_lop_phan_tich_assistant": dict(
        screens=["ChatPage", "CitationModal", "SearchPage", "SuggestionQueuePage", "AiMonitoringPage"],
        nav=[("ChatPage", "CitationModal"), ("SearchPage", "ChatPage")],
        uses={"ChatPage": ["ChatSession", "ChatMessage", "ChatCitation"], "CitationModal": ["DocumentChunk"],
              "SearchPage": ["DocumentChunk"], "SuggestionQueuePage": ["QaSuggestion"],
              "AiMonitoringPage": ["AiAuditLog"]},
        entities=["User", "AiAuditLog", "ChatSession", "ChatMessage", "ChatCitation", "QaSuggestion",
                  "DocumentChunk", "Claim", "AgentRule"],
        ops={"ChatSession": of("ChatHistoryService", "mySessions", "session", "delete"),
             "ChatMessage": of("ChatHistoryService", "ask", "contextOf", "feedback"),
             "QaSuggestion": of("QaSuggestionService", "onFeedback", "list", "review", "exportAccepted"),
             "DocumentChunk": [*of("RAGService", "retrieve_hits"), *of("DocumentService", "renderChunkPdf")],
             "Claim": of("Neo4jStore", "attribute_values"), "AgentRule": of("Neo4jStore", "select_agent_rule"),
             "AiAuditLog": [*of("AiGatewayService", "audit", "recentAudit"), *of("AiMonitoringService", "summary")]}),
    "PT_5_lop_phan_tich_workplace": dict(
        screens=["LeavePage", "ApprovalsPage", "HolidayCalendar", "TicketsPage", "TicketQueuePage", "ExternalAiHelp",
                 "ReportsPage", "Topbar"],
        nav=[("LeavePage", "HolidayCalendar"), ("ApprovalsPage", "HolidayCalendar"),
             ("TicketQueuePage", "ExternalAiHelp")],
        uses={"LeavePage": ["LeaveRequest"], "ApprovalsPage": ["LeaveRequest", "Approval"],
              "HolidayCalendar": ["PublicHoliday"], "TicketsPage": ["Ticket"], "TicketQueuePage": ["Ticket", "Approval"],
              "ExternalAiHelp": ["Ticket"], "ReportsPage": ["LeaveRequest", "Ticket"], "Topbar": ["Notification"]},
        entities=["User", "LeaveRequest", "PublicHoliday", "Approval", "Ticket", "Notification"],
        ops={"LeaveRequest": [*of("LeaveService", "list", "balance"), *of("LeaveRequestRepository", "overlaps"),
                              *of("LeaveService", "create", "cancel", "approve", "reject")],
             "PublicHoliday": of("HolidayCalendar", "workingDays", "ofYear", "add", "remove"),
             "User": [*of("LeaveService", "canDecide"), *of("NotificationService", "approversOf"),
                      *of("ReportService", "summary", "employees")],
             "Approval": of("ApprovalLog", "record", "history"),
             "Ticket": of("TicketService", "list", "classify", "create", "attach", "assign", "suggestions",
                          "externalHelpDraft", "askExternalAi", "reclassify", "resolve", "close", "reopen"),
             "Notification": of("NotificationService", "notifyUser", "mine", "markRead", "markAllRead")}),
    "PT_6_lop_phan_tich_work": dict(
        screens=["TeamWorkPage", "TaskForm", "MyTasksPage", "TaskDrawer", "MyTimePage", "TimeEntryForm", "TimeReview",
                 "TeamFigures", "MyEvaluationsPage", "EvaluationDetailPage", "TeamEvaluationsPage", "PeriodForm",
                 "CriteriaEditor", "TeamPage"],
        nav=[("TeamWorkPage", "TaskForm"), ("TeamWorkPage", "TaskDrawer"), ("TeamWorkPage", "TimeReview"),
             ("TeamWorkPage", "TeamFigures"), ("MyTasksPage", "TaskDrawer"), ("MyTimePage", "TimeEntryForm"),
             ("MyEvaluationsPage", "EvaluationDetailPage"), ("TeamEvaluationsPage", "EvaluationDetailPage"),
             ("TeamEvaluationsPage", "PeriodForm"), ("TeamEvaluationsPage", "CriteriaEditor")],
        uses={"TeamWorkPage": ["WorkTask"], "TaskForm": ["WorkTask"], "MyTasksPage": ["WorkTask"],
              "TaskDrawer": ["WorkTask", "TaskUpdate"], "MyTimePage": ["TimeEntry"], "TimeEntryForm": ["TimeEntry"],
              "TimeReview": ["TimeEntry"], "TeamFigures": ["User"], "TeamPage": ["User"], "MyEvaluationsPage": ["Evaluation"],
              "EvaluationDetailPage": ["Evaluation", "EvaluationScore"], "TeamEvaluationsPage": ["Evaluation"],
              "PeriodForm": ["EvaluationPeriod"], "CriteriaEditor": ["EvaluationCriterion"]},
        entities=["User", "WorkTask", "TaskUpdate", "TimeEntry", "Ticket", "PublicHoliday", "EvaluationPeriod",
                  "Evaluation", "EvaluationScore", "EvaluationCriterion", "Department"],
        ops={"WorkTask": of("TaskService", "list", "create", "edit", "progress", "submit", "accept", "sendBack", "cancel"),
             "TaskUpdate": of("TaskService", "log", "history"),
             "TimeEntry": [*of("TimeService", "mine", "add", "edit", "delete"), *of("TimeEntryRepository", "hoursOn"),
                           *of("TimeService", "toReview", "review")],
             "PublicHoliday": of("WorkCalendar", "days"),
             "User": [*of("TeamScope", "leads", "leaderOf"), *of("TimeService", "reviewer"),
                      *of("TeamService", "members"), *of("FigureService", "of", "team")],
             "EvaluationCriterion": of("CriteriaService", "inForce", "replace"),
             "EvaluationPeriod": of("EvaluationService", "open", "close"),
             "Evaluation": of("EvaluationService", "mine", "team", "progress", "detail", "assessSelf", "review", "answer",
                              "currentFigures"),
             "EvaluationScore": of("EvaluationService", "fill")}),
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
# Where each class stands (its top left corner): related classes side by side, so that the lines
# are short and straight. User, which has a relation with most of the others, is in the middle.
PLACES = {
    "PT_1_lop_phan_tich_identity": {
        "ChangePasswordForm": (0, 128), "ProfilePage": (72, 0), "User": (216, 24), "Department": (480, 0),
        "DepartmentManager": (480, 208), "LoginPage": (72, 296), "UsersPage": (480, 392),
        "PasswordResetRequest": (88, 480), "ImportEmployees": (312, 480)},
    "PT_2_lop_phan_tich_document": {
        "DocumentDetailPage": (80, 48), "GovernancePanel": (352, 0), "DocumentVersion": (352, 128),
        "ComparisonPanel": (624, 48), "DocumentChunk": (112, 240), "ReviewQueuePage": (552, 216),
        "IngestionTask": (552, 344), "UploadPage": (712, 344), "DocumentsPage": (0, 568), "User": (176, 504),
        "Document": (368, 504), "ProposeGuide": (552, 640)},
    "PT_3_lop_phan_tich_assistant": {
        "Claim": (0, 0), "AgentRule": (376, 112), "SuggestionQueuePage": (600, 88), "DocumentChunk": (0, 176),
        "ChatCitation": (192, 240), "ChatMessage": (376, 264), "QaSuggestion": (536, 280),
        "CitationModal": (32, 416), "ChatPage": (192, 416), "AiMonitoringPage": (752, 336),
        "SearchPage": (0, 536), "ChatSession": (376, 512), "User": (536, 512), "AiAuditLog": (792, 456)},
    "PT_4_lop_thuc_the": {
        "PasswordResetRequest": (248, 136), "Department": (400, 0), "EvaluationCriterion": (552, 0),
        "AgentRule": (848, 104), "WorkTask": (8, 256), "TaskUpdate": (224, 288), "Notification": (472, 184),
        "QaSuggestion": (624, 192), "ChatMessage": (816, 240), "ChatCitation": (976, 248),
        "TimeEntry": (0, 456), "User": (376, 352), "ChatSession": (656, 328), "DocumentVersion": (848, 424),
        "DocumentChunk": (1032, 416), "Ticket": (152, 488), "Approval": (328, 560), "AiAuditLog": (536, 560),
        "Document": (680, 472), "PublicHoliday": (48, 720), "LeaveRequest": (320, 712),
        "Evaluation": (504, 736), "EvaluationPeriod": (696, 728), "IngestionTask": (888, 632),
        "Claim": (1080, 608), "EvaluationScore": (504, 936)},
    "PT_5_lop_phan_tich_workplace": {
        "Topbar": (0, 0), "Notification": (216, 0), "User": (376, 0), "LeavePage": (0, 136),
        "LeaveRequest": (192, 208), "PublicHoliday": (32, 344), "ReportsPage": (376, 296),
        "Ticket": (544, 296), "TicketsPage": (736, 408), "HolidayCalendar": (0, 536),
        "ApprovalsPage": (192, 536), "Approval": (376, 448), "TicketQueuePage": (376, 632),
        "ExternalAiHelp": (544, 744)},
    "PT_6_lop_phan_tich_work": {
        "TeamFigures": (152, 0), "TaskDrawer": (336, 32), "TeamPage": (24, 240), "TeamWorkPage": (576, 0), "TimeReview": (776, 0),
        "TaskUpdate": (264, 240), "MyTasksPage": (376, 240), "WorkTask": (512, 152), "TaskForm": (672, 152),
        "User": (288, 424), "TimeEntry": (736, 376), "MyTimePage": (888, 336), "Ticket": (512, 584),
        "TimeEntryForm": (888, 472), "Department": (56, 632), "EvaluationPeriod": (208, 720),
        "PublicHoliday": (736, 680), "EvaluationCriterion": (0, 824), "Evaluation": (392, 856),
        "PeriodForm": (208, 944), "EvaluationScore": (592, 944), "CriteriaEditor": (0, 1064),
        "TeamEvaluationsPage": (192, 1120), "MyEvaluationsPage": (392, 1176),
        "EvaluationDetailPage": (592, 1120)},
}
# Ends of lines fixed by hand: diagram -> {(class, other): (side, px from its corner)}.
PORTS: dict = {}
# Where the relation of User with itself stands: diagram -> (side, px from the corner, its length).
LOOP: dict = {"PT_4_lop_thuc_the": ("right", 16, 32)}


def spread(n, lo=0.2, hi=0.8):
    return [0.5] if n == 1 else [lo + (hi - lo) * i / (n - 1) for i in range(n)]


def _relations(d, keys):
    """The relations among the drawn entities, with their multiplicities and diamonds."""
    if "User" in keys:
        d.loop("User", *next(r[2:4] for r in RELS if r[0] == r[1]), *LOOP.get(d.name, ()))      # the manager
    for a, b, ma, mb, fields, agg in joined():
        if a in keys and b in keys and a != b:
            d.rel(a, b, ma, mb, fields, agg)
    for a, b, ma, mb, fields, _ in COUNTED:
        if a in keys and b in keys:
            d.rel(a, b, ma, mb, fields)


def service_diagram(p, name):
    """The screens of a service (in, out, sub components), linked where one opens or holds
    the other, and its entity classes with the methods its functions need. A screen is linked
    to each entity it shows or changes; the entities to one another as in the whole-system
    entity diagram (RELS). Plain associations only, as in the course sample: no arrow, no
    stereotype, no id."""
    spec = MODULES[name]
    d = Design(p, name)
    d.add(**{x: boundary(x) for x in spec["screens"]})
    d.add(**{e: entity(e, spec["ops"].get(e, [])) for e in spec["entities"]})
    d.corners(PLACES[name])
    for s1, s2 in spec["nav"]:
        d.nets.append(Net("Association", s1, s2))
    for s, ents in spec["uses"].items():
        for e in ents:
            d.nets.append(Net("Association", s, e))
    _relations(d, spec["entities"])
    d.ports.update(PORTS.get(name, {}))
    return d.build()


def _service(name):
    def build(p):
        return service_diagram(p, name)
    build.__name__ = name
    return build


def pt_entities(p):
    """PT_4: every entity class of the analysis with its attributes, and every relation, in
    one diagram."""
    d = Design(p, "PT_4_lop_thuc_the")
    d.add(**{e: entity(e) for e in ENT})
    d.corners(PLACES[d.name])
    _relations(d, ENT)
    return d.build()


DIAGRAMS = [pt_entities, *map(_service, MODULES)]
