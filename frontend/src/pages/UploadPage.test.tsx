import { App } from 'antd'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { documentsApi } from '@/api/documents'
import type { FieldSuggestions } from '@/api/types'
import { UploadPage } from '@/pages/UploadPage'

vi.mock('@/api/documents', () => ({
  documentsApi: { suggestFields: vi.fn(), upload: vi.fn(), ingestionStatus: vi.fn() },
}))
vi.mock('@/auth/AuthContext', () => ({ useAuth: () => ({ session: { role: 'ADMIN', email: 'a@congty.vn' } }) }))

const pdf = (name = 'quy-che.pdf') => new File(['%PDF-1.4'], name, { type: 'application/pdf' })

const proposed: FieldSuggestions = {
  available: true,
  reason: null,
  model: 'm',
  fields: {
    title: { value: 'Quy chế tài chính 2026', quote: 'QUY CHẾ TÀI CHÍNH' },
    category: { value: 'Quy chế', quote: 'QUY CHẾ TÀI CHÍNH' },
    authority: { value: 'noi_bo_bat_buoc', quote: 'áp dụng cho toàn công ty' },
  },
}

const open = () => {
  const view = render(
    <QueryClientProvider client={new QueryClient()}>
      <App>
        <MemoryRouter>
          <UploadPage />
        </MemoryRouter>
      </App>
    </QueryClientProvider>,
  )
  return {
    choose: (file: File) =>
      fireEvent.change(view.container.querySelector('input[type=file]') as HTMLInputElement, {
        target: { files: [file] },
      }),
  }
}
const radio = (name: string) => screen.getByRole('radio', { name }) as HTMLInputElement
/** The file can be chosen once the form has taken the sensitivity in. */
const chooseSensitivity = async (name: string) => {
  fireEvent.click(radio(name))
  await screen.findByText(/Kéo thả tệp/)
}
const title = () => screen.getByRole('textbox', { name: /Tiêu đề tài liệu/ }) as HTMLInputElement

describe('UploadPage: fields an AI model proposes', () => {
  beforeEach(() => vi.clearAllMocks())

  it('asks for the sensitivity first and sends nothing before', () => {
    open().choose(pdf())
    expect(screen.getByText('Chọn mức nhạy cảm ở trên trước')).toBeInTheDocument()
    expect(documentsApi.suggestFields).not.toHaveBeenCalled()
  })

  it('fills the binding level, offers the title and category, and drops the mark when the person changes it', async () => {
    vi.mocked(documentsApi.suggestFields).mockResolvedValue(proposed)
    const page = open()
    await chooseSensitivity('Nội bộ')
    page.choose(pdf())

    await screen.findByText('AI đã đọc phần đầu tài liệu')
    expect(vi.mocked(documentsApi.suggestFields).mock.calls[0][1]).toBe('noi_bo')
    expect(title().value).toBe('')  // offered, not filled
    expect(radio('Quy chế').checked).toBe(false)
    fireEvent.click(screen.getByRole('button', { name: 'Dùng “Quy chế tài chính 2026”' }))
    fireEvent.click(screen.getByRole('button', { name: 'Dùng “Quy chế”' }))
    expect(title().value).toBe('Quy chế tài chính 2026')
    expect(radio('Quy chế').checked).toBe(true)
    expect(radio('Quy định nội bộ').checked).toBe(true)
    await waitFor(() => expect(screen.getAllByText('AI gợi ý')).toHaveLength(3))
    expect(screen.getByText(/áp dụng cho toàn công ty/)).toBeInTheDocument()

    fireEvent.change(title(), { target: { value: 'Quy chế chi tiêu' } })
    await waitFor(() => expect(screen.getAllByText('AI gợi ý')).toHaveLength(2))
    // The category is the person's now; the binding level the AI read stays.
    fireEvent.click(radio('Hướng dẫn'))
    expect(radio('Quy định nội bộ').checked).toBe(true)
  })

  it('never writes over what the person entered, and leaves open what the AI was unsure of', async () => {
    vi.mocked(documentsApi.suggestFields).mockResolvedValue({
      ...proposed,
      fields: { title: proposed.fields.title, authority: { value: 'tham_khao_ngoai', quote: 'CHÍNH PHỦ' } },
    })
    const page = open()
    await chooseSensitivity('Công khai')
    fireEvent.change(title(), { target: { value: 'Tên tôi đặt' } })
    page.choose(pdf())

    await screen.findByText('AI đã đọc phần đầu tài liệu')
    expect(title().value).toBe('Tên tôi đặt')
    expect(screen.queryByText(/AI đọc được/)).not.toBeInTheDocument()
    expect(radio('Tham khảo bên ngoài').checked).toBe(true)
    for (const category of ['Nội quy', 'Quy chế', 'Tham khảo']) expect(radio(category).checked).toBe(false)
  })

  it('a second file takes the proposals of the first away', async () => {
    vi.mocked(documentsApi.suggestFields)
      .mockResolvedValueOnce(proposed)
      .mockResolvedValueOnce({ available: false, reason: 'no_text', fields: {}, model: null })
    const page = open()
    await chooseSensitivity('Nội bộ')
    page.choose(pdf())
    await screen.findByText('AI đã đọc phần đầu tài liệu')

    page.choose(pdf('khac.pdf'))
    await screen.findByText(/Không đọc được chữ/)
    expect(title().value).toBe('')
    expect(radio('Quy chế').checked).toBe(false)
    expect(screen.queryByText('AI gợi ý')).not.toBeInTheDocument()
  })

  it('without the AI the form is filled by hand and uploaded as before', async () => {
    vi.mocked(documentsApi.suggestFields).mockRejectedValue(new Error('503'))
    vi.mocked(documentsApi.upload).mockRejectedValue(new Error('dừng ở đây'))
    const page = open()
    await chooseSensitivity('Nội bộ')
    page.choose(pdf())
    await screen.findByText(/AI chưa gợi ý được/)

    fireEvent.change(screen.getByRole('textbox', { name: 'Mã tài liệu' }), { target: { value: 'qc-01' } })
    fireEvent.change(title(), { target: { value: 'Quy chế tài chính' } })
    fireEvent.click(radio('Tham khảo'))
    expect(radio('Tham khảo bên ngoài').checked).toBe(true)
    fireEvent.click(screen.getByRole('button', { name: /Bắt đầu nạp tài liệu/ }))

    await waitFor(() => expect(documentsApi.upload).toHaveBeenCalled())
    const sent = vi.mocked(documentsApi.upload).mock.calls[0][0]
    expect(sent.get('documentCode')).toBe('QC-01')
    expect(sent.get('authority')).toBe('tham_khao_ngoai')
    expect(sent.get('sensitivity')).toBe('noi_bo')
  })
})
