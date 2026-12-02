import { describe, expect, it } from 'vitest'
import { documentState, versionState } from '@/lib/documentState'

describe('document state (ADR 0013)', () => {
  it('a chunked version waiting for review is not "Đã nạp"', () => {
    expect(versionState({ status: 'INGESTED', reviewStatus: 'PENDING_REVIEW' })).toBe('PENDING_REVIEW')
    expect(versionState({ status: 'INGESTED', reviewStatus: 'REJECTED' })).toBe('REJECTED')
    expect(versionState({ status: 'INGESTED', reviewStatus: 'APPROVED' })).toBe('READY')
  })

  it('pipeline problems come first', () => {
    expect(versionState({ status: 'PROCESSING', reviewStatus: 'APPROVED' })).toBe('PROCESSING')
    expect(versionState({ status: 'FAILED', reviewStatus: 'PENDING_REVIEW' })).toBe('FAILED')
  })

  it('a retired document is retired whatever its version', () => {
    const currentVersion = { status: 'INGESTED', reviewStatus: 'APPROVED' } as const
    expect(
      documentState({
        currentVersion: currentVersion as never,
        governance: { lifecycleStatus: 'RETIRED' } as never,
      }),
    ).toBe('RETIRED')
  })
})
