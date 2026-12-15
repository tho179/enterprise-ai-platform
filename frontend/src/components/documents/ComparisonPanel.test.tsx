import { App } from 'antd'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { documentsApi } from '@/api/documents'
import type { VersionComparison } from '@/api/types'
import { ComparisonPanel } from '@/components/documents/ComparisonPanel'

vi.mock('@/api/documents', () => ({
  documentsApi: { comparison: vi.fn(), compareAgain: vi.fn(), chooseRelation: vi.fn() },
}))

const base: VersionComparison = {
  versionId: 'v1',
  comparedAt: '2026-12-12T20:00:00',
  verdict: 'NEW_VERSION',
  targetId: 'd25',
  targetTitle: 'Điều lệ 2025',
  reasons: ['Nội dung giống 86%.'],
  warnings: [],
  candidates: [
    { documentId: 'd25', title: 'Điều lệ 2025', sourceType: 'upload', overlap: 0.862, inForce: true },
    { documentId: 'd21', title: 'Điều lệ 2021', sourceType: 'pdf', overlap: 0.83, inForce: false, replacedBy: 'Điều lệ 2025' },
  ],
  amendedArticles: [],
  changes: {
    targetId: 'd25',
    targetTitle: 'Điều lệ 2025',
    byArticle: true,
    changed: [{ section: 'Điều 5. Vốn điều lệ', before: ['Vốn là 6.837 tỷ đồng.'], after: ['Vốn là 7.000 tỷ đồng.'] }],
    added: [],
    removed: [],
    changedCount: 1,
    addedCount: 0,
    removedCount: 0,
    unchangedCount: 59,
  },
  comparedWith: 68,
  restricted: false,
  relation: null,
  mayChoose: true,
  needsChoice: true,
}

const open = (data: Partial<VersionComparison> = {}) => {
  vi.mocked(documentsApi.comparison).mockResolvedValue({ ...base, ...data })
  return render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <App>
        <ComparisonPanel versionId="v1" />
      </App>
    </QueryClientProvider>,
  )
}

describe('ComparisonPanel', () => {
  beforeEach(() => vi.clearAllMocks())

  it('preselects the likely answer, shows what changed and saves the choice', async () => {
    vi.mocked(documentsApi.chooseRelation).mockResolvedValue({
      ...base,
      relation: 'NEW_VERSION',
      relationTargetId: 'd25',
      relationTargetTitle: 'Điều lệ 2025',
      needsChoice: false,
    })
    open()

    expect(await screen.findByRole('radio', { name: 'Bản mới của' })).toBeChecked()
    expect(screen.getByRole('radio', { name: /Điều lệ 2025 · giống 86%/ })).toBeChecked()
    expect(screen.getByRole('radio', { name: /Điều lệ 2021/ })).toBeDisabled()
    expect(screen.getByText('Vốn là 7.000 tỷ đồng.')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Xác nhận' }))
    await waitFor(() => expect(documentsApi.chooseRelation).toHaveBeenCalledWith('v1', 'NEW_VERSION', 'd25'))
    expect(await screen.findByText(/Đã chọn: Bản mới của “Điều lệ 2025”/)).toBeInTheDocument()
  })

  it('suggests nothing when the result is unsure', async () => {
    open({ verdict: 'UNSURE' })
    expect(await screen.findByText('Cần bạn quyết định')).toBeInTheDocument()
    for (const radio of screen.getAllByRole('radio')) expect(radio).not.toBeChecked()
    expect(screen.getByRole('button', { name: 'Xác nhận' })).toBeDisabled()
  })

  it('asks before a duplicate is withdrawn', async () => {
    open({ verdict: 'DUPLICATE', changes: null })
    fireEvent.click(await screen.findByRole('button', { name: 'Xác nhận' }))
    expect(await screen.findByRole('button', { name: 'Rút lại' })).toBeInTheDocument()
    expect(documentsApi.chooseRelation).not.toHaveBeenCalled()
  })

  it('leaves the decision to an administrator when the match may not be read', async () => {
    open({
      restricted: true,
      mayChoose: false,
      targetId: null,
      targetTitle: null,
      candidates: [],
      changes: null,
      reasons: ['Có tài liệu gần giống mà bạn không có quyền xem.'],
    })
    expect(await screen.findByText(/không có quyền xem/)).toBeInTheDocument()
    expect(screen.queryByRole('radio')).not.toBeInTheDocument()
  })

  it('needs no choice for a document of its own', async () => {
    open({ verdict: 'NEW', targetId: null, targetTitle: null, candidates: [], changes: null, needsChoice: false })
    expect(await screen.findByText('Tài liệu riêng')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Xác nhận' })).not.toBeInTheDocument()
  })
})
