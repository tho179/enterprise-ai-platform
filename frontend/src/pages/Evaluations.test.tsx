import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { App as AntApp } from 'antd'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { evaluationsApi, type EvaluationDetail } from '@/api/evaluations'
import { EvaluationDetailPage } from '@/pages/EvaluationDetailPage'

let userId = 'employee'
vi.mock('@/auth/AuthContext', () => ({ useAuth: () => ({ session: { id: userId, role: 'EMPLOYEE' } }) }))
vi.mock('@/api/evaluations', () => ({ evaluationsApi: { detail: vi.fn(), score: vi.fn(), answer: vi.fn() } }))

const detail: EvaluationDetail = {
  summary: {
    id: 'e1',
    period: { id: 'p1', name: 'Quý 4', startDate: '2026-10-01', endDate: '2026-12-31', selfDue: '2027-01-05', reviewDue: '2027-01-10', status: 'OPEN' },
    employee: { id: 'employee', fullName: 'An' },
    reviewerName: 'Hà',
    status: 'SELF',
  },
  scores: [
    { id: 's1', name: 'Tiến độ', weight: 60 },
    { id: 's2', name: 'Chất lượng', weight: 40 },
  ],
  figures: {
    requiredHours: 80, confirmedHours: 60, pendingHours: 0, tasksDue: 0, tasksOnTime: 0, tasksDone: 0, estimatedHours: 0,
    actualHours: 0, ticketsResolved: 0, ticketsReopened: 0, averageHandlingHours: null, utilisation: 0.75, onTimeRate: null,
    estimateRatio: null, reopenRate: null,
  },
  figuresFinal: false,
  canReview: false,
}

function open(shown: EvaluationDetail) {
  vi.mocked(evaluationsApi.detail).mockResolvedValue(shown)
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <AntApp>
        <MemoryRouter initialEntries={['/evaluations/e1']}>
          <Routes><Route path="/evaluations/:id" element={<EvaluationDetailPage />} /></Routes>
        </MemoryRouter>
      </AntApp>
    </QueryClientProvider>,
  )
}

describe('evaluation page', () => {
  beforeEach(() => {
    userId = 'employee'
    vi.mocked(evaluationsApi.score).mockReset().mockResolvedValue({ ...detail, summary: { ...detail.summary, status: 'REVIEW' } })
  })

  it('sends a self-assessment only once every criterion has a score, and shows missing figures as a dash', async () => {
    open(detail)
    const send = await screen.findByRole('button', { name: 'Gửi cho quản lý' })
    expect(send).toBeDisabled()
    expect(screen.getByText('75%')).toBeInTheDocument()
    expect(screen.getByText('Chưa có việc đến hạn')).toBeInTheDocument()

    const [first, second] = screen.getAllByRole('radiogroup')
    fireEvent.click(first.querySelectorAll('input')[4])
    expect(send).toBeDisabled()
    fireEvent.click(second.querySelectorAll('input')[2])
    expect(screen.getByText('Điểm theo trọng số: 4,2 / 5')).toBeInTheDocument()
    fireEvent.click(send)
    await waitFor(() =>
      expect(evaluationsApi.score).toHaveBeenCalledWith('e1', 'self', {
        scores: [{ id: 's1', score: 5 }, { id: 's2', score: 3 }],
        comment: '',
      }),
    )
  })

  it('shows a manager who may not score the result without a form', async () => {
    userId = 'head'
    open(detail)
    expect(await screen.findByText('Đánh giá An')).toBeInTheDocument()
    expect(screen.queryByRole('radiogroup')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Gửi/ })).not.toBeInTheDocument()
  })
})
