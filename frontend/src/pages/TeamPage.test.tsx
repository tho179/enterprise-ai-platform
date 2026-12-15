import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { App as AntApp } from 'antd'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { teamApi, type TeamMember } from '@/api/work'
import { TeamPage } from '@/pages/TeamPage'
import { reviewerText } from '@/lib/work'

vi.mock('@/api/work', () => ({ teamApi: { members: vi.fn() }, timeApi: {} }))

const an: TeamMember = {
  id: 'u-an', fullName: 'An', email: 'an@example.test', position: 'Nhân viên', department: 'Kinh doanh', managerName: 'Hà',
  relation: 'DIRECT', openTasks: 1, tasksToAccept: 2, pendingHours: 8, confirmedHours: 6,
}
const binh: TeamMember = { ...an, id: 'u-binh', fullName: 'Bình', managerName: 'Long', relation: 'DEPARTMENT', tasksToAccept: 0, pendingHours: 0 }

function open() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <AntApp>
        <MemoryRouter><TeamPage /></MemoryRouter>
      </AntApp>
    </QueryClientProvider>,
  )
}

describe('team page', () => {
  it('lists the people the manager leads and links what waits for them', async () => {
    vi.mocked(teamApi.members).mockResolvedValue({ content: [an, binh], totalElements: 2, page: 0, size: 20 })
    open()
    expect(await screen.findByText('An')).toBeInTheDocument()
    expect(screen.getByText('Quản lý trực tiếp: Long')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: '2' })).toHaveAttribute('href', '/work/team?q=An')
    expect(screen.getByRole('link', { name: '8' })).toHaveAttribute('href', '/work/team?tab=time&person=u-an&name=An')
  })

  it('names who confirms the hours', () => {
    expect(reviewerText({ id: 'h', fullName: 'Hà', relation: 'DIRECT' })).toBe('Hà (quản lý trực tiếp)')
    expect(reviewerText({ id: 'l', fullName: 'Long', relation: 'DEPARTMENT' })).toBe('Long (trưởng phòng)')
    expect(reviewerText({ relation: 'ADMIN' })).toBe('Quản trị viên')
    expect(reviewerText(undefined)).toBe('Quản lý')
  })
})
