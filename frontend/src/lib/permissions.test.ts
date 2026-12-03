import { describe, expect, it } from 'vitest'
import {
  canAddVersion,
  canApproveLeave,
  canHandleTickets,
  canManageDocuments,
  canManageUsers,
  canReviewDocuments,
  canUploadDocuments,
  getDefaultRoute,
  hasAnyRole,
  may,
} from '@/lib/permissions'

describe('permissions', () => {
  it('allows access when no roles are required', () => {
    expect(hasAnyRole(undefined, undefined)).toBe(true)
    expect(hasAnyRole(undefined, [])).toBe(true)
  })

  it('checks explicit role lists', () => {
    expect(hasAnyRole('MANAGER', ['MANAGER', 'ADMIN'])).toBe(true)
    expect(hasAnyRole('EMPLOYEE', ['MANAGER', 'ADMIN'])).toBe(false)
    expect(hasAnyRole(undefined, ['EMPLOYEE'])).toBe(false)
  })

  it('maps capabilities to the right roles', () => {
    expect(canManageDocuments('ADMIN')).toBe(true)
    expect(canManageDocuments('MANAGER')).toBe(false)
    expect(canApproveLeave('MANAGER')).toBe(true)
    // administrators decide for people without a direct manager
    expect(canApproveLeave('ADMIN')).toBe(true)
    expect(canApproveLeave('EMPLOYEE')).toBe(false)
    expect(canManageUsers('ADMIN')).toBe(true)
    expect(canHandleTickets('IT_SUPPORT')).toBe(true)
    expect(canHandleTickets('EMPLOYEE')).toBe(false)
  })

  it('lets managers upload but only administrators review', () => {
    expect(canUploadDocuments('MANAGER')).toBe(true)
    expect(canUploadDocuments('ADMIN')).toBe(true)
    expect(canUploadDocuments('EMPLOYEE')).toBe(false)
    expect(canReviewDocuments('ADMIN')).toBe(true)
    expect(canReviewDocuments('MANAGER')).toBe(false)
  })

  it('lets a manager add versions only to the documents they look after', () => {
    const manager = { role: 'MANAGER' as const, email: 'ha@congty.vn' }
    expect(canAddVersion(manager, 'HA@congty.vn')).toBe(true)
    expect(canAddVersion(manager, 'other@congty.vn')).toBe(false)
    expect(canAddVersion(manager, null)).toBe(false)
    expect(canAddVersion({ role: 'ADMIN', email: 'admin@congty.vn' }, 'other@congty.vn')).toBe(true)
    expect(canAddVersion({ role: 'EMPLOYEE', email: 'ha@congty.vn' }, 'ha@congty.vn')).toBe(false)
  })

  it('shows the agent trace to administrators only', () => {
    expect(may('ADMIN', 'agentTrace')).toBe(true)
    expect(may('EMPLOYEE', 'agentTrace')).toBe(false)
    expect(may('MANAGER', 'agentTrace')).toBe(false)
  })

  it('lands every role on the overview after signing in', () => {
    for (const role of ['ADMIN', 'MANAGER', 'IT_SUPPORT', 'EMPLOYEE'] as const) {
      expect(getDefaultRoute(role)).toBe('/dashboard')
    }
    expect(getDefaultRoute(undefined)).toBe('/dashboard')
  })
})
