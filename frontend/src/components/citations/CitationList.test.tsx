import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import type { Citation } from '@/api/types'
import { documentsApi } from '@/api/documents'
import { CitationCard, CitationModal } from '@/components/citations/CitationList'

vi.mock('@/api/documents', () => ({
  documentsApi: {
    chunkPdfUrl: vi.fn(() => new Promise(() => {})),
    kbChunkPdfUrl: vi.fn(() => new Promise(() => {})),
  },
}))

const base: Citation = {
  index: 1,
  chunk_id: 'c1',
  score: 0.8,
  section_path: ['Giới thiệu'],
  pages: 'Trang 1',
  snippet: 'Ngày 10/6/2015: Công ty thay đổi tên.',
}

function openModal(citation: Citation) {
  return render(
    <MemoryRouter>
      <CitationModal citation={citation} open onClose={() => {}} />
    </MemoryRouter>,
  )
}

describe('citations by source', () => {
  it('opens a KB2 web citation by its link, without the PDF viewer', () => {
    openModal({
      ...base,
      document_id: 'doc-web',
      title: 'Giới thiệu chung - Masan Consumer',
      source_type: 'web',
      source_uri: 'https://masanconsumer.com/ve-masan-consumer/gioi-thieu-chung/',
    })
    const link = screen.getByRole('link', { name: /Mở trang nguồn/ })
    expect(link).toHaveAttribute('href', 'https://masanconsumer.com/ve-masan-consumer/gioi-thieu-chung/')
    expect(screen.getByText('KB2 · Web')).toBeInTheDocument()
    expect(screen.queryByText(/PDF gốc với đoạn trích/)).not.toBeInTheDocument()
    expect(screen.queryByText(/Thông tin tài liệu gốc/)).not.toBeInTheDocument()
  })

  it('shows the file of a KB1 PDF citation and never links a non-http source', () => {
    openModal({
      ...base,
      document_id: 'doc-pdf',
      title: 'Dieu le cong ty 2026',
      source_type: 'pdf',
      source_uri: 'data/documents/dieu_le_cong_ty/Dieu_le_cong_ty_2026.pdf',
    })
    expect(screen.getByText('data/documents/dieu_le_cong_ty/Dieu_le_cong_ty_2026.pdf')).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /Mở trang nguồn/ })).not.toBeInTheDocument()
  })

  it('opens a KB1 PDF citation highlighted, by its passage and not as an uploaded document', () => {
    openModal({
      ...base,
      chunk_id: 'chk-b290',
      document_id: 'doc-c73c',
      source_type: 'pdf',
      source_uri: 'data/documents/dieu_le_cong_ty/Dieu_le_cong_ty_2026.pdf',
    })
    expect(screen.getByText(/PDF gốc với đoạn trích/)).toBeInTheDocument()
    expect(documentsApi.kbChunkPdfUrl).toHaveBeenCalledWith('chk-b290')
    expect(documentsApi.chunkPdfUrl).not.toHaveBeenCalled()
    expect(screen.queryByText(/Thông tin tài liệu gốc/)).not.toBeInTheDocument()
  })

  it('keeps the highlighted PDF for uploaded documents', () => {
    openModal({ ...base, document_id: 'upload-1' })
    expect(screen.getByText(/PDF gốc với đoạn trích/)).toBeInTheDocument()
  })

  it('names the document, the section and the source on the card', () => {
    render(<CitationCard citation={{ ...base, source_type: 'pdf', title: 'Dieu le cong ty 2026' }} />)
    expect(screen.getByText('Dieu le cong ty 2026')).toBeInTheDocument()
    expect(screen.getByText('Giới thiệu')).toBeInTheDocument()
    expect(screen.getByText('KB1 · PDF')).toBeInTheDocument()
  })

  it('shows no score rather than 0% for a citation saved without one', () => {
    const { container } = render(<CitationCard citation={{ ...base, score: undefined }} />)
    expect(container.querySelector('.score-pill')).toBeNull()
    expect(screen.queryByText('0%')).not.toBeInTheDocument()
  })

  it('shows the score of a citation that has one', () => {
    render(<CitationCard citation={{ ...base, score: 0.9 }} />)
    expect(screen.getByText('90%')).toBeInTheDocument()
  })

  it('falls back to the section when an old citation has no title', () => {
    render(<CitationCard citation={base} />)
    expect(screen.getAllByText('Giới thiệu')).toHaveLength(1)
  })
})
