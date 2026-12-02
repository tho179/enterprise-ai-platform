import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { BarChart, RingStat, ShareBar } from './Charts'
import { KpiCard } from '@/components/ui/KpiCard'

const rows = [
  { key: 'a', label: 'Mạng', value: 3, color: 'cat-1' },
  { key: 'b', label: 'Phần cứng', value: 1, color: 'cat-2' },
  { key: 'c', label: 'Khác', value: 0, color: 'cat-5' },
]

describe('charts', () => {
  it('writes every label and value next to its bar, so colour never carries meaning alone', () => {
    render(<BarChart rows={rows} unit="ticket" caption="Ticket theo danh mục" />)
    expect(screen.getByRole('table', { name: 'Ticket theo danh mục' })).toBeInTheDocument()
    for (const row of rows) {
      expect(screen.getByText(row.label)).toBeInTheDocument()
    }
    expect(screen.getByText('3')).toBeInTheDocument()
  })

  it('lists each share with its count and percent in the legend', () => {
    render(<ShareBar rows={rows} unit="đơn" caption="Đơn theo trạng thái" />)
    expect(screen.getByText('Mạng')).toBeInTheDocument()
    expect(screen.getByText('· 75%')).toBeInTheDocument()
    expect(screen.getByText('· 25%')).toBeInTheDocument()
  })

  it('says there is no data instead of drawing empty bars', () => {
    render(<BarChart rows={rows.map((row) => ({ ...row, value: 0 }))} unit="ticket" caption="x" />)
    expect(screen.getByText('Chưa có dữ liệu trong kỳ.')).toBeInTheDocument()
  })

  it('shows a dash when the ratio is unknown', () => {
    render(<RingStat value={null} label="AI đúng" />)
    expect(screen.getByRole('img', { name: 'AI đúng: chưa có' })).toBeInTheDocument()
  })

  it('gives a known figure its colour and keeps the hint line while loading', () => {
    const { container } = render(<KpiCard label="Nạp lỗi" value="—" />)
    expect(container.querySelector('.kpi-card--red')).not.toBeNull()
    expect(container.querySelector('.kpi-card__hint')).not.toBeNull()
  })
})
