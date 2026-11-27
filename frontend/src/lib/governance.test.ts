import { describe, expect, it } from 'vitest'
import { AUTHORITY_COLORS, AUTHORITY_LABELS, CHAT_SCOPES, DOMAIN_LABELS, SENSITIVITY_LABELS, chatScope } from '@/lib/constants'

describe('governance labels (ADR 0003)', () => {
  it('labels every authority with a distinct colour', () => {
    expect(Object.keys(AUTHORITY_LABELS)).toEqual(Object.keys(AUTHORITY_COLORS))
    expect(new Set(Object.values(AUTHORITY_COLORS)).size).toBe(3)
  })

  it('matches the backend vocabulary', () => {
    expect(Object.keys(DOMAIN_LABELS).sort()).toEqual(
      ['chung', 'cong_nghe_thong_tin', 'kinh_doanh_marketing', 'nhan_su', 'phap_che', 'quan_tri', 'tai_chinh_ke_toan', 'van_hanh'],
    )
    expect(Object.keys(SENSITIVITY_LABELS).sort()).toEqual(['cong_khai', 'mat', 'noi_bo'])
  })

  it('has the tabs of the backend (ChatScope.java), "Chung" first', () => {
    expect(CHAT_SCOPES.map((scope) => scope.key)).toEqual(
      ['chung', 'quy_che', 'nhan_su', 'it', 'marketing', 'tham_khao'],
    )
    for (const scope of CHAT_SCOPES.filter((item) => item.domain)) {
      expect(Object.keys(DOMAIN_LABELS)).toContain(scope.domain)
    }
  })

  it('falls back to "Chung" for an unknown or missing tab', () => {
    expect(chatScope('it').label).toBe('IT')
    expect(chatScope(undefined).key).toBe('chung')
    expect(chatScope('all').key).toBe('chung')
  })
})
