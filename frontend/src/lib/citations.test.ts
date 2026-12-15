import { describe, expect, it } from 'vitest'
import { linkCitationMarkers } from '@/lib/citations'

describe('citation markers', () => {
  it('turns numeric markers into internal links', () => {
    expect(linkCitationMarkers('Theo quy định [1] và [2].')).toBe(
      'Theo quy định [1](#citation-1) và [2](#citation-2).',
    )
  })

  it('leaves real markdown links and non-numeric brackets alone', () => {
    const markdown = 'Xem [tài liệu](https://example.com) và [ghi chú].'
    expect(linkCitationMarkers(markdown)).toBe(markdown)
  })
})
