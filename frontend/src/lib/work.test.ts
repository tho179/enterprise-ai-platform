import { describe, expect, it } from 'vitest'
import { mondayOf, weightedScore } from '@/lib/work'

describe('mondayOf', () => {
  it('starts every day of a week, Sunday included, on its Monday', () => {
    expect(mondayOf('2026-12-07')).toBe('2026-12-07')
    expect(mondayOf('2026-12-11')).toBe('2026-12-07')
    expect(mondayOf('2026-12-13')).toBe('2026-12-07')
  })
})

describe('weightedScore', () => {
  it('weighs the scores like the server', () => {
    expect(weightedScore([{ weight: 40, score: 5 }, { weight: 30, score: 4 }, { weight: 20, score: 3 }, { weight: 10, score: 2 }])).toBe(4)
  })

  it('is unknown until every criterion has a score', () => {
    expect(weightedScore([{ weight: 60, score: 5 }, { weight: 40 }])).toBeUndefined()
    expect(weightedScore([])).toBeUndefined()
  })
})
