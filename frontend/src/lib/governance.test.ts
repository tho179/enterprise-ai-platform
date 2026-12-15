import { describe, expect, it } from 'vitest'
import { AUTHORITY_COLORS, AUTHORITY_LABELS, CHAT_SCOPE, SENSITIVITY_LABELS } from '@/lib/constants'

describe('governance labels (ADR 0003)', () => {
  it('labels every authority with a distinct colour', () => {
    expect(Object.keys(AUTHORITY_LABELS)).toEqual(Object.keys(AUTHORITY_COLORS))
    expect(new Set(Object.values(AUTHORITY_COLORS)).size).toBe(3)
  })

  it('matches the backend vocabulary', () => {
    expect(Object.keys(SENSITIVITY_LABELS).sort()).toEqual(['cong_khai', 'mat', 'noi_bo'])
  })

  it('asks every question in the one scope of the backend (ChatScope.java)', () => {
    expect(CHAT_SCOPE.key).toBe('chung')
  })
})
