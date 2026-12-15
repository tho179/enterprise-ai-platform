import { Timeline, Typography } from 'antd'
import { useQuery } from '@tanstack/react-query'
import type { DecisionEntry } from '@/api/types'
import { ROLE_LABELS } from '@/lib/constants'
import { formatDateTime } from '@/lib/dates'

const DECISION_LABELS: Record<string, { label: string; color: string }> = {
  APPROVED: { label: 'Duyệt đơn', color: 'green' },
  REJECTED: { label: 'Từ chối đơn', color: 'red' },
  CANCELLED: { label: 'Hủy đơn', color: 'gray' },
  ASSIGNED: { label: 'Tiếp nhận ticket', color: 'blue' },
  RECLASSIFIED: { label: 'Phân loại lại', color: 'orange' },
  EXTERNAL_AI: { label: 'Hỏi AI bên ngoài', color: 'purple' },
  RESOLVED: { label: 'Xử lý xong', color: 'green' },
  CLOSED: { label: 'Đóng ticket', color: 'gray' },
  REOPENED: { label: 'Mở lại ticket', color: 'red' },
}

interface DecisionTimelineProps {
  /** React Query key, e.g. ['leave-history', id]. */
  queryKey: readonly unknown[]
  load: () => Promise<DecisionEntry[]>
}

/** The approvals log of one leave request or IT ticket: who decided what, and when. */
export function DecisionTimeline({ queryKey, load }: DecisionTimelineProps) {
  const query = useQuery({ queryKey, queryFn: load })

  if (query.isLoading) return <Typography.Text type="secondary">Đang tải lịch sử xử lý…</Typography.Text>
  if (query.isError) return <Typography.Text type="danger">Không tải được lịch sử xử lý.</Typography.Text>
  const entries = query.data ?? []
  if (entries.length === 0) {
    return <Typography.Text type="secondary">Chưa có quyết định nào.</Typography.Text>
  }

  return (
    <Timeline
      items={entries.map((entry) => {
        const meta = DECISION_LABELS[entry.decision] ?? { label: entry.decision, color: 'blue' }
        return {
          color: meta.color,
          content: (
            <div>
              <div>
                <strong>{meta.label}</strong> · {entry.actorName}{' '}
                <Typography.Text type="secondary">
                  ({ROLE_LABELS[entry.actorRole] ?? entry.actorRole}) · {formatDateTime(entry.createdAt)}
                </Typography.Text>
              </div>
              {entry.comment ? <div className="table-sub">{entry.comment}</div> : null}
            </div>
          ),
        }
      })}
    />
  )
}
