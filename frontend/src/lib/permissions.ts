import type { Role } from '@/api/types'

/**
 * Who may do what; the router, the sidebar and the pages read these so they
 * cannot disagree. The backend checks the same rules (SecurityConfig of each service).
 */
export const ROLE_RULES = {
  /** Upload a new document (a manager becomes its owner). */
  uploadDocuments: ['MANAGER', 'ADMIN'],
  /** Approve or reject a version before it reaches the AI: administrators only. */
  reviewDocuments: ['ADMIN'],
  /** Labels, retire/restore, set current version, retry, delete. */
  manageDocuments: ['ADMIN'],
  /** Decide on leave: a direct manager, or an administrator for people without one. */
  decideLeave: ['MANAGER', 'ADMIN'],
  /** Ask for leave: everybody who works under a manager. */
  requestLeave: ['EMPLOYEE', 'MANAGER', 'IT_SUPPORT'],
  /** Keep the calendar of paid holidays. */
  manageHolidays: ['ADMIN'],
  manageUsers: ['ADMIN'],
  handleTickets: ['IT_SUPPORT'],
  reports: ['MANAGER', 'ADMIN'],
  /** Own tasks, hours and evaluations: everybody who works under a manager. */
  doWork: ['EMPLOYEE', 'MANAGER', 'IT_SUPPORT'],
  /** Assign work, confirm hours, see the team's figures and score evaluations. */
  leadWork: ['MANAGER', 'ADMIN'],
  manageEvaluationPeriods: ['ADMIN'],
  suggestions: ['MANAGER', 'ADMIN'],
  aiMonitoring: ['ADMIN'],
  /** How the agent reached an answer (rule ids, timings): for administrators. */
  agentTrace: ['ADMIN'],
} as const satisfies Record<string, readonly Role[]>

export type RoleRule = keyof typeof ROLE_RULES

export function may(role: Role | undefined, rule: RoleRule): boolean {
  return role !== undefined && (ROLE_RULES[rule] as readonly Role[]).includes(role)
}

export function canUploadDocuments(role: Role | undefined): boolean {
  return may(role, 'uploadDocuments')
}

export function canReviewDocuments(role: Role | undefined): boolean {
  return may(role, 'reviewDocuments')
}

/**
 * A new version of an existing document: an administrator for any document, a
 * manager only for one they look after (DocumentService.requireMayAddVersion).
 */
export function canAddVersion(
  session: { role: Role; email: string } | null | undefined,
  ownerEmail: string | null | undefined,
): boolean {
  if (!session) return false
  if (session.role === 'ADMIN') return true
  return session.role === 'MANAGER' && !!ownerEmail && ownerEmail.toLowerCase() === session.email.toLowerCase()
}

export function canApproveLeave(role: Role | undefined): boolean {
  return may(role, 'decideLeave')
}

export function canHandleTickets(role: Role | undefined): boolean {
  return may(role, 'handleTickets')
}
