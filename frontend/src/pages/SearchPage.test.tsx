import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { App as AntApp } from 'antd'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { searchApi } from '@/api/search'
import { SearchPage } from '@/pages/SearchPage'

vi.mock('@/api/search', () => ({ searchApi: { search: vi.fn() } }))
vi.mock('@/api/documents', () => ({ documentsApi: { list: vi.fn().mockResolvedValue({ items: [] }) } }))
vi.mock('@/auth/AuthContext', () => ({
  useAuth: () => ({ session: { id: 'u1', fullName: 'A', email: 'a@congty.vn', role: 'EMPLOYEE', accessToken: 't' } }),
}))

const search = vi.mocked(searchApi.search)

function renderAt(url: string) {
  const queries = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={queries}>
      <MemoryRouter initialEntries={[url]}>
        <AntApp>
          <SearchPage />
        </AntApp>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  search.mockReset()
  search.mockResolvedValue({
    success: true,
    query: 'giáo trình',
    total: 1,
    execution_time_ms: 5,
    data: [{
      chunk_id: 'c1', score: 1.76, content: 'Giáo trình quản trị doanh nghiệp',
      metadata: { document_id: 'd1', section_path: ['Chương 7'], page_start: 182, page_end: 183 },
    }],
  } as never)
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  window.matchMedia = vi.fn().mockImplementation((query: string) => ({
    matches: false, media: query, addEventListener: vi.fn(), removeEventListener: vi.fn(),
    addListener: vi.fn(), removeListener: vi.fn(), dispatchEvent: vi.fn(), onchange: null,
  }))
})

describe('SearchPage', () => {
  it('searches again at once when the result count changes', async () => {
    renderAt('/search?q=gi%C3%A1o%20tr%C3%ACnh')
    await waitFor(() => expect(search).toHaveBeenCalledWith(expect.objectContaining({ topK: 10 })))

    fireEvent.click(screen.getByRole('radio', { name: '5 kết quả' }))

    await waitFor(() => expect(search).toHaveBeenLastCalledWith(expect.objectContaining({ topK: 5 })))
  })

  it('shows the relevance score as a number, not a percentage above 100', async () => {
    renderAt('/search?q=gi%C3%A1o%20tr%C3%ACnh')
    expect((await screen.findAllByText('1,76')).length).toBeGreaterThan(0)
    expect(screen.queryByText('176%')).not.toBeInTheDocument()
  })
})
