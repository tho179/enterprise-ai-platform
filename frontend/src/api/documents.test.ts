import { describe, expect, it } from 'vitest'
import { toSectionPath } from '@/api/documents'

describe('toSectionPath', () => {
  it('splits the backend string "CHƯƠNG I > Điều 1" into its headings', () => {
    expect(toSectionPath('CHƯƠNG I ĐỊNH NGHĨA > Điều 1. Định nghĩa')).toEqual([
      'CHƯƠNG I ĐỊNH NGHĨA',
      'Điều 1. Định nghĩa',
    ])
  })

  it('keeps a single heading such as "Trang 1"', () => {
    expect(toSectionPath('Trang 1')).toEqual(['Trang 1'])
  })

  it('keeps a ">" that is part of a title', () => {
    expect(toSectionPath('Điều 5. Lãi suất >5%')).toEqual(['Điều 5. Lãi suất >5%'])
  })

  it('accepts an array and tolerates missing values', () => {
    expect(toSectionPath(['A', 'B'])).toEqual(['A', 'B'])
    expect(toSectionPath(null)).toEqual([])
    expect(toSectionPath('')).toEqual([])
  })
})
