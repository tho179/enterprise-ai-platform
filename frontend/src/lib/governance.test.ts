import { describe, expect, it } from 'vitest'
import { AUTHORITY_COLORS, AUTHORITY_LABELS, CHAT_SCOPES, DOMAIN_LABELS, SENSITIVITY_LABELS } from '@/lib/constants'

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

  it('sends no filter for "all" and one filter per narrowed scope', () => {
    const all = CHAT_SCOPES.find((scope) => scope.key === 'all')
    expect(all?.domains).toBeUndefined()
    expect(all?.authorities).toBeUndefined()
    for (const scope of CHAT_SCOPES.filter((item) => item.key !== 'all')) {
      expect(Boolean(scope.domains) !== Boolean(scope.authorities)).toBe(true)
    }
  })
})
