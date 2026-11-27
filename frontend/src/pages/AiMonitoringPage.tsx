import { Segmented, Skeleton, Table, Tag } from 'antd'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '@/api/client'
import type { Authority } from '@/api/types'
import { PageHeader } from '@/components/ui/PageHeader'
import { ErrorState } from '@/components/ui/States'
import { AUTHORITY_COLORS, AUTHORITY_LABELS } from '@/lib/constants'
import { formatNumber } from '@/lib/format'
import { usePageTitle } from '@/lib/usePageTitle'

interface Monitoring {
  days: number
  questions: number
  errors: number
  rateLimited: number
  flagged: number
  avgLatencyMs: number
  p95LatencyMs: number
  /** Answers served from the cache (ADR 0007). */
  cacheHits?: number
  recorded: number
  refused: number
  refusalRate: number
  helpful: number
  wrong: number
  unanswered: { question: string; count: number }[]
  mostCited: { document: string; authority?: Authority | null; count: number }[]
}

function Tile({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="monitor-tile">
      <div className="monitor-tile__label">{label}</div>
      <div className="monitor-tile__value">{value}</div>
      {hint ? <div className="monitor-tile__hint">{hint}</div> : null}
    </div>
  )
}

/**
 * What an administrator watches on the AI assistant (ADR 0005): load, refusals,
 * latency, guardrail flags and ratings, the questions the knowledge base cannot
 * answer (documents to add) and the documents it cites most. Question text is
 * masked for personal data by the backend.
 */
export function AiMonitoringPage() {
  usePageTitle('Giám sát AI')
  const [days, setDays] = useState(7)
  const query = useQuery({
    queryKey: ['ai-monitoring', days],
    queryFn: async () => (await api.get<Monitoring>('/api/ai/monitoring', { params: { days } })).data,
    refetchInterval: 60000,
  })
  const data = query.data

  return (
    <div>
      <PageHeader
        title="Giám sát AI"
        description="Chất lượng và an toàn của trợ lý AI; câu hỏi đã được che dữ liệu cá nhân."
        actions={
          <Segmented
            value={days}
            onChange={(value) => setDays(Number(value))}
            options={[
              { value: 1, label: '24 giờ' },
              { value: 7, label: '7 ngày' },
              { value: 30, label: '30 ngày' },
            ]}
          />
        }
      />
      {query.isError ? (
        <ErrorState message="Không tải được số liệu giám sát." onRetry={() => query.refetch()} />
      ) : !data ? (
        <Skeleton active paragraph={{ rows: 6 }} />
      ) : (
        <>
          <div className="monitor-grid">
            <Tile label="Câu hỏi" value={formatNumber(data.questions)} />
            <Tile
              label="Tỷ lệ từ chối"
              value={`${Math.round(data.refusalRate * 100)}%`}
              hint={`${formatNumber(data.refused)} câu không tìm thấy căn cứ`}
            />
            <Tile label="Độ trễ p95" value={`${(data.p95LatencyMs / 1000).toFixed(1)} s`} hint={`trung bình ${(data.avgLatencyMs / 1000).toFixed(1)} s`} />
            <Tile
              label="Trả lời từ bộ đệm"
              value={formatNumber(data.cacheHits ?? 0)}
              hint={`${data.questions ? Math.round(((data.cacheHits ?? 0) * 100) / data.questions) : 0}% câu hỏi lặp lại, không gọi LLM`}
            />
            <Tile label="Lỗi dịch vụ" value={formatNumber(data.errors)} hint={`${formatNumber(data.rateLimited)} lần chạm giới hạn tần suất`} />
            <Tile label="Bị đánh cờ" value={formatNumber(data.flagged)} hint="chèn lệnh hoặc chính sách LLM" />
            <Tile label="Đánh giá" value={`👍 ${formatNumber(data.helpful)} · 👎 ${formatNumber(data.wrong)}`} />
          </div>

          <h3 className="section-title">Câu hỏi chưa trả lời được — tài liệu cần bổ sung</h3>
          <Table
            rowKey="question"
            size="small"
            pagination={false}
            dataSource={data.unanswered}
            locale={{ emptyText: 'Không có câu hỏi bị từ chối trong khoảng này.' }}
            columns={[
              { title: 'Câu hỏi', dataIndex: 'question', key: 'question' },
              { title: 'Số lần', dataIndex: 'count', key: 'count', align: 'right', width: 100 },
            ]}
          />

          <h3 className="section-title">Tài liệu được trích dẫn nhiều nhất</h3>
          <Table
            rowKey={(row) => `${row.document}-${row.authority}`}
            size="small"
            pagination={false}
            dataSource={data.mostCited}
            locale={{ emptyText: 'Chưa có trích dẫn trong khoảng này.' }}
            columns={[
              { title: 'Tài liệu', dataIndex: 'document', key: 'document' },
              {
                title: 'Loại nguồn',
                key: 'authority',
                render: (_, row) =>
                  row.authority ? <Tag color={AUTHORITY_COLORS[row.authority]}>{AUTHORITY_LABELS[row.authority]}</Tag> : '—',
              },
              { title: 'Lượt trích', dataIndex: 'count', key: 'count', align: 'right', width: 110 },
            ]}
          />
        </>
      )}
    </div>
  )
}
