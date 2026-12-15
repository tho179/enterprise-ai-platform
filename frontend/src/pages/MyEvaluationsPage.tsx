import { Table, Tag } from 'antd'
import type { TableProps } from 'antd'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { evaluationsApi, type EvaluationRow } from '@/api/evaluations'
import { PageHeader } from '@/components/ui/PageHeader'
import { EmptyState, ErrorState } from '@/components/ui/States'
import { formatDate } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { usePageTitle } from '@/lib/usePageTitle'
import { EVALUATION_STATUS } from '@/lib/work'

const NEXT_STEP: Record<string, string> = { SELF: 'Tự đánh giá', FEEDBACK: 'Xem và phản hồi' }

const columns: TableProps<EvaluationRow>['columns'] = [
  {
    title: 'Kỳ đánh giá',
    key: 'period',
    render: (_, row) => (
      <div className="table-title-cell">
        <Link className="table-title" to={`/evaluations/${row.id}`}>{row.period.name}</Link>
        <span className="table-sub">{formatDate(row.period.startDate)} – {formatDate(row.period.endDate)}</span>
      </div>
    ),
  },
  { title: 'Hạn tự đánh giá', key: 'selfDue', width: 150, render: (_, row) => formatDate(row.period.selfDue) },
  { title: 'Người chấm', key: 'reviewer', width: 200, render: (_, row) => row.reviewerName ?? 'Quản trị viên' },
  {
    title: 'Trạng thái',
    key: 'status',
    width: 190,
    render: (_, row) =>
      row.period.status === 'CLOSED' && row.status !== 'DONE' ? (
        <Tag>Kỳ đã đóng</Tag>
      ) : (
        <Tag color={EVALUATION_STATUS[row.status].color}>{EVALUATION_STATUS[row.status].label}</Tag>
      ),
  },
  { title: 'Kết quả', key: 'finalScore', width: 110, align: 'right', render: (_, row) => (row.finalScore == null ? '—' : `${formatNumber(row.finalScore)} / 5`) },
  {
    title: '',
    key: 'open',
    width: 150,
    align: 'right',
    render: (_, row) => (
      <Link to={`/evaluations/${row.id}`}>{(row.period.status === 'OPEN' && NEXT_STEP[row.status]) || 'Xem'}</Link>
    ),
  },
]

export function MyEvaluationsPage() {
  usePageTitle('Đánh giá của tôi')
  const query = useQuery({ queryKey: ['evaluations', 'mine'], queryFn: evaluationsApi.mine })
  return (
    <div>
      <PageHeader
        title="Đánh giá của tôi"
        description="Mỗi kỳ: bạn tự đánh giá, quản lý chấm điểm và nhận xét, rồi bạn xem kết quả và phản hồi."
      />
      {query.isError ? (
        <ErrorState message="Không tải được các kỳ đánh giá." onRetry={() => query.refetch()} />
      ) : query.data?.length === 0 ? (
        <EmptyState title="Chưa có kỳ đánh giá" description="Khi công ty mở kỳ đánh giá, bạn sẽ nhận được thông báo." />
      ) : (
        <div className="table-card">
          <Table<EvaluationRow> rowKey="id" columns={columns} dataSource={query.data} loading={query.isLoading} pagination={false} scroll={{ x: 860 }} />
        </div>
      )}
    </div>
  )
}
