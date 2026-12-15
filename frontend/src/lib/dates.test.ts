import { describe, expect, it } from 'vitest'
import {
  countWorkingDays,
  formatDate,
  formatDateTime,
  rangesOverlap,
} from '@/lib/dates'

describe('dates', () => {
  it('counts working days without weekends', () => {
    // Friday 4 Dec 2026 to Monday 7 Dec 2026
    expect(countWorkingDays('2026-12-04', '2026-12-07')).toBe(2)
    expect(countWorkingDays('2026-11-30', '2026-12-06')).toBe(5)
    expect(countWorkingDays('2026-12-05', '2026-12-06')).toBe(0)
    expect(countWorkingDays('2026-12-07', '2026-12-04')).toBe(0)
  })

  it('does not count public holidays', () => {
    // Thursday 29 Apr to Tuesday 4 May 2027, with 30/4 and the day given for 1/5
    expect(countWorkingDays('2027-04-29', '2027-05-04', ['2027-04-30', '2027-05-03'])).toBe(2)
  })

  it('returns 0 for invalid or inverted ranges', () => {
    expect(countWorkingDays('2026-11-01', '2026-10-31')).toBe(0)
    expect(countWorkingDays('not-a-date', '2026-10-31')).toBe(0)
  })

  it('detects overlapping ranges', () => {
    expect(rangesOverlap('2026-10-01', '2026-10-05', '2026-10-05', '2026-10-08')).toBe(true)
    expect(rangesOverlap('2026-10-01', '2026-10-05', '2026-10-06', '2026-10-08')).toBe(false)
    expect(rangesOverlap('bad', '2026-10-05', '2026-10-06', '2026-10-08')).toBe(false)
  })

  it('formats dates and handles empty input', () => {
    expect(formatDate('2026-10-25T08:30:00')).toBe('25/10/2026')
    expect(formatDateTime('2026-10-25T08:30:00')).toBe('25/10/2026 08:30')
    expect(formatDate(undefined)).toBe('—')
    expect(formatDateTime('invalid')).toBe('—')
  })
})
