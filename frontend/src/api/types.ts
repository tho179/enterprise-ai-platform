export const ROLES = ['EMPLOYEE', 'MANAGER', 'ADMIN', 'IT_SUPPORT'] as const
export type Role = (typeof ROLES)[number]

export interface AuthSession {
  id: string
  fullName: string
  email: string
  role: Role
  accessToken: string
  /** The administrator set the password: it must be replaced before anything else (ADR 0012). */
  mustChangePassword?: boolean
}

/** One page of a list (PageResponse of the services); page starts at 0. */
export interface PageResponse<T> {
  content: T[]
  totalElements: number
  page: number
  size: number
}

export interface User {
  id: string
  fullName: string
  email: string
  role: Role
  active: boolean
  createdAt: string
  /** Direct manager, who approves this person's leave requests. */
  managerId?: string | null
  managerName?: string | null
  position?: string | null
  departmentId?: string | null
  department?: string | null
  phone?: string | null
  /** Still on the password the administrator set. */
  mustChangePassword?: boolean
}

export type DocumentStatus = 'UPLOADED' | 'PROCESSING' | 'INGESTED' | 'FAILED'

export interface DocumentVersion {
  id: string
  documentId: string
  versionNumber: number
  status: DocumentStatus
  chunkCount: number
  pageCount: number
  isCurrent: boolean
  fileHash: string
  createdAt: string
  createdBy: string
  /** Account of the uploader; null for versions uploaded before it was kept. */
  createdById?: string | null
  errorMessage?: string
  /** ADR 0003: only APPROVED versions reach the AI assistant. */
  reviewStatus?: ReviewStatus
  reviewedBy?: string | null
  reviewedAt?: string | null
  reviewNote?: string | null
  /** Original upload name; its extension is the format (ADR 0006). */
  fileName?: string | null
}

export type Authority = 'noi_bo_bat_buoc' | 'noi_bo_huong_dan' | 'tham_khao_ngoai'
export type Domain =
  | 'nhan_su'
  | 'quan_tri'
  | 'cong_nghe_thong_tin'
  | 'kinh_doanh_marketing'
  | 'tai_chinh_ke_toan'
  | 'van_hanh'
  | 'phap_che'
  | 'chung'
export type Sensitivity = 'mat' | 'noi_bo' | 'cong_khai'
export type ReviewStatus = 'PENDING_REVIEW' | 'APPROVED' | 'REJECTED'

/** Labels and lifecycle of a document (backend DocumentGovernanceDto). */
export interface DocumentGovernance {
  authority: Authority
  domain: Domain
  sensitivity: Sensitivity
  ownerEmail?: string | null
  lifecycleStatus: 'ACTIVE' | 'RETIRED'
  nextReviewDate?: string | null
}

export interface PendingReview {
  documentId: string
  documentCode: string
  title: string
  versionId: string
  versionNumber: number
  chunkCount: number
  pageCount: number
  uploadedBy: string
  uploadedById?: string | null
  uploadedAt: string
  /** Comparison with the knowledge base and what was decided (ADR 0021). */
  comparisonVerdict?: ComparisonVerdict | null
  relation?: VersionRelation | null
  governance: DocumentGovernance
}

/** What an uploaded version is to the documents already there (ADR 0021). */
export type VersionRelation = 'NEW' | 'DUPLICATE' | 'NEW_VERSION' | 'OLD_VERSION' | 'AMENDS'
/** The measured suggestion; UNSURE leaves it to a person. */
export type ComparisonVerdict = VersionRelation | 'UNSURE'

export interface ComparisonChange {
  section: string
  previousSection?: string
  before?: string[]
  after?: string[]
}

export interface ComparisonChanges {
  targetId: string
  targetTitle: string
  byArticle: boolean
  /** The text is an amendment: only the clauses it names are listed. */
  amendment?: boolean
  changed: ComparisonChange[]
  added: ComparisonChange[]
  removed: ComparisonChange[]
  changedCount: number
  addedCount: number
  removedCount: number
  unchangedCount: number
}

export interface ComparisonCandidate {
  documentId: string
  title: string
  sourceType: 'upload' | 'pdf' | 'web' | 'pending' | string
  overlap: number
  inForce: boolean
  replacedBy?: string | null
}

export interface VersionComparison {
  versionId: string
  /** Null when it has not been compared (an older version, or the AI service was unreachable). */
  comparedAt: string | null
  verdict: ComparisonVerdict | null
  targetId?: string | null
  targetTitle?: string | null
  reasons: string[]
  warnings: string[]
  candidates: ComparisonCandidate[]
  amendedArticles: { article: string; clauses: string[]; action: string }[]
  changes: ComparisonChanges | null
  comparedWith: number
  /** It concerns a document the viewer may not read; an administrator decides. */
  restricted: boolean
  relation: VersionRelation | null
  relationTargetId?: string | null
  relationTargetTitle?: string | null
  relationBy?: string | null
  relationAt?: string | null
  mayChoose: boolean
  needsChoice: boolean
}

/** The upload form's fields an AI model may fill (ADR 0022). */
export type SuggestedField = 'title' | 'category' | 'authority'

export interface Suggestion {
  value: string
  /** The words of the file it rests on. */
  quote: string
}

export interface FieldSuggestions {
  available: boolean
  /** Why there is none: no model may read this sensitivity, no text in the file, or the AI failed. */
  reason: 'no_provider' | 'no_text' | 'failed' | null
  fields: Partial<Record<SuggestedField, Suggestion>>
  model: string | null
}

export interface DocumentSummary {
  id: string
  documentCode: string
  title: string
  category: string
  createdAt: string
  updatedAt: string
  createdBy: string
  currentVersion: DocumentVersion
  governance?: DocumentGovernance
}

export interface DocumentDetail extends DocumentSummary {
  versions: DocumentVersion[]
  /** The newer edition that replaced this document; its title is empty when the viewer may not read it. */
  replacedBy?: { id: string | null; title: string | null } | null
}

export interface DocumentChunk {
  id: string
  chunkId: string
  documentId?: string
  vectorId: string
  pageStart: number
  pageEnd: number
  headingLevel: number
  sectionPath: string[]
  content: string
}

export interface Citation {
  index: number
  chunk_id: string
  /** Missing on citations of conversations saved before scores were kept. */
  score?: number
  document_id?: string | null
  section_path: string[]
  pages: string
  snippet: string
  /** Where the passage comes from (SourceType in the KB ontology). */
  title?: string | null
  source_type?: 'upload' | 'pdf' | 'web' | string | null
  source_uri?: string | null
  /** Governance labels of the source document (ADR 0003). */
  authority?: Authority | null
  domain?: Domain | null
  sensitivity?: Sensitivity | null
  /** pdf, docx, xlsx, md, html, txt (ADR 0006). Only PDF has a highlighted view. */
  file_format?: string | null
  /** Set when a later amendment changed part of this article (KB rule AM1). */
  amended_note?: string | null
}

export interface ChatTurn {
  role: 'user' | 'assistant'
  content: string
}

/** One decision of the question-answering agent (ai-service app/agent). */
export interface AgentTraceStep {
  step: number
  perception?: {
    shape?: string
    article?: string | null
    attribute?: string | null
    entities?: string[]
  }
  rule?: string
  action?: string
  result?: string
  citations?: number
  ms?: number
}

export interface AskResponse {
  success: boolean
  query: string
  answer: string
  citations: Citation[]
  execution_time_ms: number
  model_used: string
  agent_trace?: AgentTraceStep[]
  /** Prompt-injection or LLM-policy flags (ai-service guardrails). */
  guardrail_flags?: string[]
  /** Domain the question most likely belongs to; a suggestion, never applied. */
  detected_domain?: Domain | null
  /** Server-side history (ADR 0005): the stored conversation and answer. */
  session_id?: string
  message_id?: string
}

export interface SearchHit {
  chunk_id: string
  score: number
  content: string
  metadata: {
    document_id?: string | null
    page_start?: number | null
    page_end?: number | null
    section_path: string[]
    document_type?: string | null
  }
}

export interface SearchResponse {
  success: boolean
  query: string
  total: number
  execution_time_ms: number
  data: SearchHit[]
}

export type LeaveStatus = 'PENDING' | 'APPROVED' | 'REJECTED' | 'CANCELLED'

export interface LeaveRequest {
  id: string
  userId: string
  employeeName: string
  startDate: string
  endDate: string
  totalDays: number
  /** Working days beyond the yearly allowance, accepted as unpaid. */
  unpaidDays?: number
  reason: string
  status: LeaveStatus
  createdAt: string
  approverName?: string
  comment?: string
  decidedAt?: string
}

export type TicketStatus = 'OPEN' | 'IN_PROGRESS' | 'RESOLVED' | 'CLOSED' | 'REOPENED'
export type TicketCategory = 'NETWORK' | 'HARDWARE' | 'SOFTWARE' | 'ACCOUNT' | 'OTHER' | 'UNCLASSIFIED'
export type TicketPriority = 'LOW' | 'MEDIUM' | 'HIGH' | 'URGENT'

export interface Ticket {
  id: string
  ticketCode: string
  requesterId: string
  requesterName: string
  assigneeId?: string | null
  assigneeName?: string | null
  title: string
  description: string
  attachmentName?: string | null
  attachmentSize?: number | null
  hasAttachment?: boolean
  category: TicketCategory
  priority: TicketPriority
  aiConfidence?: number | null
  aiCategory?: TicketCategory | null
  aiPriority?: TicketPriority | null
  status: TicketStatus
  resolutionNote?: string | null
  createdAt: string
  resolvedAt?: string | null
}

/** One decision in the approvals log of a leave request or an IT ticket. */
export interface DecisionEntry {
  decision: string
  actorName: string
  actorRole: Role
  comment?: string | null
  createdAt: string
}

export interface EmployeeLeaveFigures {
  userId: string
  fullName: string
  department?: string | null
  approvedDays: number
  unpaidDays: number
  pendingDays: number
  remainingDays: number
  requests: number
}

export interface ReportSummary {
  year: number
  scope: 'ALL' | 'TEAM'
  leave: {
    byStatus: Record<LeaveStatus, number>
    approvedDays: number
    unpaidDays: number
    averageDecisionHours: number | null
  }
  tickets: {
    byStatus: Record<TicketStatus, number>
    byCategory: Record<Exclude<TicketCategory, 'UNCLASSIFIED'>, number>
    byPriority: Record<TicketPriority, number>
    averageResolutionHours: number | null
    openUrgent: number
    aiProposals: number
    aiCategoryAgreement: number | null
    reclassified: number
  }
  departments: DepartmentFigures[]
}

export interface DepartmentFigures {
  departmentId?: string | null
  department: string
  employees: number
  approvedLeaveDays: number
  pendingLeaveRequests: number
  tickets: number
}

export interface Classification {
  category: TicketCategory
  priority: TicketPriority
  confidence: number
}

export interface TicketSuggestion {
  steps: string[]
  citations: Citation[]
  /** "kb": written from cited KB passages; "checklist": the default list for the category. */
  source?: 'kb' | 'checklist' | 'none'
}

/** General knowledge of an outside AI about an incident: no citations, to be checked by the IT staff. */
export interface ExternalHelp {
  causes: string[]
  steps: { text: string; risk: 'safe' | 'careful' }[]
  model: string
}

export interface AppNotification {
  id: string
  title: string
  body: string
  createdAt: string
  read: boolean
  href?: string
}

export interface HealthSnapshot {
  ai: 'healthy' | 'down'
  qdrantVectors?: number
  model?: string
  latencyMs?: number
}

export interface DocumentListParams {
  q?: string
  category?: string
  status?: string
  page?: number
  size?: number
}

export interface UploadTicket {
  taskId: string
  versionId: string
  documentId?: string
}

export interface IngestionStatus {
  status: 'PROCESSING' | 'INGESTED' | 'FAILED'
  step: number
  chunkCount?: number
  message?: string
}
