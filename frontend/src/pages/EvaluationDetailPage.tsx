import { useState } from 'react'
import { Alert, App as AntApp, Button, Input, Radio, Steps, Table, Tag } from 'antd'
import type { TableProps } from 'antd'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useParams } from 'react-router-dom'
import { evaluationsApi, type EvaluationDetail, type ScoreRow } from '@/api/evaluations'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/ui/PageHeader'
import { Panel } from '@/components/ui/Panel'
import { ErrorState } from '@/components/ui/States'
import { FigureCards } from '@/components/work/FigureCards'
import { formatDate, formatDateTime } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { usePageTitle } from '@/lib/usePageTitle'
import { EVALUATION_STATUS, weightedScore } from '@/lib/work'

const STEPS = ['SELF', 'REVIEW', 'FEEDBACK', 'DONE'] as const

export function EvaluationDetailPage() {
  const { id = '' } = useParams()
  usePageTitle('Bản đánh giá')
  const { session } = useAuth()
  const query = useQuery({ queryKey: ['evaluations', 'detail', id], queryFn: () => evaluationsApi.detail(id) })
  if (query.isError) return <ErrorState message={query.error.message} onRetry={() => query.refetch()} />
  if (!query.data) return <div className="chart-skeleton" />
  const own = query.data.summary.employee.id === session?.id
  // A new status means a new form: scores typed in an earlier step are not carried over.
  return <Detail key={`${id}-${query.data.summary.status}`} detail={query.data} own={own} />
}

function Detail({ detail, own }: { detail: EvaluationDetail; own: boolean }) {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const { summary } = detail
  const open = summary.period.status === 'OPEN'
  const scoring: 'self' | 'review' | undefined =
    open && own && summary.status === 'SELF' ? 'self' : detail.canReview ? 'review' : undefined
  const [scores, setScores] = useState<Record<string, number>>(() =>
    Object.fromEntries(
      detail.scores.filter((row) => scoring === 'review' && row.managerScore).map((row) => [row.id, row.managerScore as number]),
    ),
  )
  const [comment, setComment] = useState(scoring === 'review' ? (detail.managerComment ?? '') : '')

  const done = (text: string) => (updated: EvaluationDetail) => {
    message.success(text)
    queryClient.setQueryData(['evaluations', 'detail', summary.id], updated)
    void queryClient.invalidateQueries({ queryKey: ['evaluations'] })
  }
  const score = useMutation({
    mutationFn: () =>
      evaluationsApi.score(summary.id, scoring ?? 'self', {
        scores: detail.scores.map((row) => ({ id: row.id, score: scores[row.id] })),
        comment,
      }),
    onSuccess: done(scoring === 'review' ? 'Đã gửi kết quả cho nhân viên.' : 'Đã gửi bản tự đánh giá cho quản lý.'),
    onError: (error) => message.error(error.message),
  })

  const total = weightedScore(detail.scores.map((row) => ({ weight: row.weight, score: scores[row.id] })))
  const scoreCell = (value?: number | null) => (value == null ? '—' : value)
  const columns: TableProps<ScoreRow>['columns'] = [
    {
      title: 'Tiêu chí',
      key: 'name',
      render: (_, row) => (
        <div className="table-title-cell">
          <span className="table-title">{row.name}</span>
          {row.description ? <span className="table-sub">{row.description}</span> : null}
        </div>
      ),
    },
    { title: 'Trọng số', key: 'weight', width: 100, align: 'right', render: (_, row) => `${row.weight}%` },
    ...(scoring === 'self' ? [] : [{ title: 'Nhân viên tự chấm', key: 'self', width: 150, align: 'right' as const, render: (_: unknown, row: ScoreRow) => scoreCell(row.selfScore) }]),
    scoring
      ? {
          title: 'Điểm (1 chưa đạt – 5 xuất sắc)',
          key: 'score',
          width: 260,
          render: (_: unknown, row: ScoreRow) => (
            <Radio.Group
              optionType="button"
              buttonStyle="solid"
              aria-label={`Điểm cho ${row.name}`}
              value={scores[row.id]}
              onChange={(event) => setScores({ ...scores, [row.id]: event.target.value as number })}
              options={[1, 2, 3, 4, 5]}
            />
          ),
        }
      : { title: 'Quản lý chấm', key: 'manager', width: 130, align: 'right' as const, render: (_: unknown, row: ScoreRow) => scoreCell(row.managerScore) },
  ]

  return (
    <div className="stack" style={{ gap: 16 }}>
      <PageHeader
        eyebrow={summary.period.name}
        title={own ? 'Đánh giá của tôi' : `Đánh giá ${summary.employee.fullName}`}
        description={
          [
            own ? null : [summary.employee.position, summary.employee.department].filter(Boolean).join(', ') || null,
            `Kỳ ${formatDate(summary.period.startDate)} – ${formatDate(summary.period.endDate)}`,
            `người chấm: ${summary.reviewerName ?? 'Quản trị viên'}`,
          ].filter(Boolean).join('; ') + '.'
        }
        actions={<Tag color={open ? 'green' : 'default'}>{open ? 'Kỳ đang mở' : 'Kỳ đã đóng'}</Tag>}
      />
      <Steps
        size="small"
        current={STEPS.indexOf(summary.status) + (summary.status === 'DONE' ? 1 : 0)}
        items={STEPS.map((step) => ({ title: EVALUATION_STATUS[step].label }))}
      />

      <Panel
        title="Số liệu hệ thống ghi nhận"
        extra={<span className="table-sub">{detail.figuresFinal ? 'Lưu tại thời điểm quản lý chấm' : 'Tính đến hôm nay'}</span>}
      >
        <FigureCards figures={detail.figures} />
        <span className="table-sub">Số liệu chỉ để tham khảo; điểm do người chấm quyết định, hệ thống không tự chấm.</span>
      </Panel>

      <Panel
        title="Tiêu chí và điểm"
        extra={summary.finalScore != null ? <strong>Kết quả: {formatNumber(summary.finalScore)} / 5</strong> : undefined}
        flush
      >
        <Table<ScoreRow> rowKey="id" columns={columns} dataSource={detail.scores} pagination={false} scroll={{ x: 680 }} />
      </Panel>

      {detail.selfComment ? (
        <Panel title={`Nhân viên tự nhận xét, ${formatDateTime(detail.selfSubmittedAt)}`}><p className="prewrap">{detail.selfComment}</p></Panel>
      ) : null}
      {detail.managerComment && scoring !== 'review' ? (
        <Panel title={`Nhận xét của quản lý, ${formatDateTime(detail.reviewedAt)}`}><p className="prewrap">{detail.managerComment}</p></Panel>
      ) : null}
      {detail.respondedAt ? (
        <Alert
          type={summary.employeeAgrees === false ? 'warning' : 'success'}
          showIcon
          title={
            summary.employeeAgrees == null
              ? 'Phản hồi của nhân viên cho lần chấm trước'
              : summary.employeeAgrees ? 'Nhân viên đồng ý với kết quả' : 'Nhân viên chưa đồng ý với kết quả'
          }
          description={detail.employeeResponse}
        />
      ) : null}

      {scoring ? (
        <Panel title={scoring === 'self' ? 'Gửi bản tự đánh giá' : 'Gửi kết quả'}>
          <Input.TextArea
            rows={4}
            maxLength={2000}
            aria-label="Nhận xét"
            placeholder={scoring === 'self' ? 'Kết quả nổi bật, khó khăn, đề xuất (không bắt buộc)' : 'Điểm mạnh, điểm cần cải thiện, mục tiêu kỳ tới'}
            value={comment}
            onChange={(event) => setComment(event.target.value)}
          />
          <div className="row row--wrap" style={{ gap: 12, marginTop: 12 }}>
            <Button
              type="primary"
              loading={score.isPending}
              disabled={total === undefined || (scoring === 'review' && !comment.trim())}
              onClick={() => score.mutate()}
            >
              {scoring === 'self' ? 'Gửi cho quản lý' : 'Gửi cho nhân viên'}
            </Button>
            <span className="table-sub">
              {total === undefined ? 'Chấm đủ các tiêu chí để gửi.' : `Điểm theo trọng số: ${formatNumber(total)} / 5`}
            </span>
          </div>
        </Panel>
      ) : null}
      {open && own && summary.status === 'FEEDBACK' ? <Answer id={summary.id} onDone={done('Đã gửi phản hồi.')} /> : null}
    </div>
  )
}

function Answer({ id, onDone }: { id: string; onDone: (updated: EvaluationDetail) => void }) {
  const { message } = AntApp.useApp()
  const [response, setResponse] = useState('')
  const answer = useMutation({
    mutationFn: (agrees: boolean) => evaluationsApi.answer(id, agrees, response),
    onSuccess: onDone,
    onError: (error) => message.error(error.message),
  })
  return (
    <Panel title="Phản hồi của bạn">
      <Input.TextArea
        rows={3}
        maxLength={2000}
        aria-label="Ý kiến của bạn"
        placeholder="Ý kiến của bạn; bắt buộc khi chưa đồng ý"
        value={response}
        onChange={(event) => setResponse(event.target.value)}
      />
      <div className="row row--wrap" style={{ gap: 8, marginTop: 12 }}>
        <Button type="primary" loading={answer.isPending} onClick={() => answer.mutate(true)}>Đồng ý với kết quả</Button>
        <Button danger disabled={!response.trim()} loading={answer.isPending} onClick={() => answer.mutate(false)}>Chưa đồng ý</Button>
      </div>
    </Panel>
  )
}
