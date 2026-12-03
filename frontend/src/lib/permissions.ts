import type { Role } from '@/api/types'
import { defaultRouteForRole } from '@/lib/constants'

export function hasAnyRole(role: Role | undefined, allowed: Role[] | undefined): boolean {
  if (!allowed || allowed.length === 0) return true
  return role !== undefined && allowed.includes(role)
}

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
  manageUsers: ['ADMIN'],
  handleTickets: ['IT_SUPPORT'],
  reports: ['MANAGER', 'ADMIN'],
  suggestions: ['MANAGER', 'ADMIN'],
  aiMonitoring: ['ADMIN'],
  /** How the agent reached an answer (rule ids, timings): for administrators. */
  agentTrace: ['ADMIN'],
} as const satisfies Record<string, readonly Role[]>

export type RoleRule = keyof typeof ROLE_RULES

export function may(role: Role | undefined, rule: RoleRule): boolean {
  return role !== undefined && (ROLE_RULES[rule] as readonly Role[]).includes(role)
}

export function canManageDocuments(role: Role | undefined): boolean {
  return may(role, 'manageDocuments')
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

export function canManageUsers(role: Role | undefined): boolean {
  return may(role, 'manageUsers')
}

export function canHandleTickets(role: Role | undefined): boolean {
  return may(role, 'handleTickets')
}

export function getDefaultRoute(role: Role | undefined): string {
  return defaultRouteForRole(role)
}
