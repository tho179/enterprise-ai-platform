import { describe, expect, it } from 'vitest'
import { downloadExtension, formatLabel, isPdfFormat, isSupportedDocument, viewOf } from './documentFormats'

describe('document formats (ADR 0006)', () => {
  it('accepts the formats the backend accepts, whatever the case', () => {
    for (const name of ['a.pdf', 'b.DOCX', 'c.xlsx', 'd.md', 'e.html', 'f.htm', 'g.txt']) {
      expect(isSupportedDocument(name)).toBe(true)
    }
    for (const name of ['setup.exe', 'old.doc', 'pdf', '', null]) {
      expect(isSupportedDocument(name)).toBe(false)
    }
  })

  it('treats citations without a format as PDF (ingested before ADR 0006)', () => {
    expect(isPdfFormat(undefined)).toBe(true)
    expect(isPdfFormat('PDF')).toBe(true)
    expect(isPdfFormat('docx')).toBe(false)
    expect(formatLabel('md')).toBe('Markdown')
    expect(formatLabel('xlsx')).toBe('XLSX')
  })

  it('never shows an uploaded HTML file as a page of the app', async () => {
    const html = await viewOf(new Blob(['<script>alert(1)</script>'], { type: 'text/html; charset=UTF-8' }))
    expect(html.status).toBe('html')

    const text = await viewOf(new Blob(['# Onboarding'], { type: 'text/markdown; charset=UTF-8' }))
    expect(text).toEqual({ status: 'text', text: '# Onboarding' })

    const untyped = await viewOf(new Blob(['<html>']))
    expect(untyped.status).toBe('download')
  })

  it('offers Office files for download with their extension', async () => {
    const docx = new Blob(['PK'], {
      type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    })
    expect((await viewOf(docx)).status).toBe('download')
    expect(downloadExtension(docx)).toBe('docx')
  })
})
