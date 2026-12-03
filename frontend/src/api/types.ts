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
  governance: DocumentGovernance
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
  score: number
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
    employees: EmployeeLeaveFigures[]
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
