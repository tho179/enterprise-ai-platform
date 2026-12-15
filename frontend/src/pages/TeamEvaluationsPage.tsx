import { useState } from 'react'
import { App as AntApp, Button, Input, Popconfirm, Select, Table, Tabs, Tag } from 'antd'
import type { TableProps } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { evaluationsApi, type EvaluationRow, type EvaluationStatus } from '@/api/evaluations'
import { useAuth } from '@/auth/AuthContext'
import { CriteriaEditor } from '@/components/evaluation/CriteriaEditor'
import { PeriodForm } from '@/components/evaluation/PeriodForm'
import { ChoiceButtons } from '@/components/ui/ChoiceButtons'
import { DepartmentSelect } from '@/components/ui/DepartmentSelect'
import { KpiCard } from '@/components/ui/KpiCard'
import { PageHeader } from '@/components/ui/PageHeader'
import { EmptyState, ErrorState } from '@/components/ui/States'
import { formatDate } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { may } from '@/lib/permissions'
import { useDebounced } from '@/lib/useDebounced'
import { usePageTitle } from '@/lib/usePageTitle'
import { EVALUATION_STATUS } from '@/lib/work'

const PAGE_SIZE = 20
const STATUSES = Object.keys(EVALUATION_STATUS) as EvaluationStatus[]

const columns: TableProps<EvaluationRow>['columns'] = [
  {
    title: 'Nhân viên',
    key: 'employee',
    render: (_, row) => (
      <div className="table-title-cell">
        <Link className="table-title" to={`/evaluations/team/${row.id}`}>{row.employee.fullName}</Link>
        <span className="table-sub">{[row.employee.position, row.employee.department].filter(Boolean).join(' · ')}</span>
      </div>
    ),
  },
  { title: 'Người chấm', key: 'reviewer', width: 200, render: (_, row) => row.reviewerName ?? 'Quản trị viên' },
  {
    title: 'Trạng thái',
    key: 'status',
    width: 220,
    render: (_, row) => (
      <>
        <Tag color={EVALUATION_STATUS[row.status].color}>{EVALUATION_STATUS[row.status].label}</Tag>
        {row.employeeAgrees === false ? <Tag color="red">Chưa đồng ý</Tag> : null}
      </>
    ),
  },
  { title: 'Kết quả', key: 'finalScore', width: 110, align: 'right', render: (_, row) => (row.finalScore == null ? '—' : `${formatNumber(row.finalScore)} / 5`) },
]

export function TeamEvaluationsPage() {
  usePageTitle('Đánh giá đội ngũ')
  const { session } = useAuth()
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const admin = may(session?.role, 'manageEvaluationPeriods')
  const [periodId, setPeriodId] = useState<string>()
  const [opening, setOpening] = useState(false)
  const [status, setStatus] = useState<EvaluationStatus | ''>('')
  const [departmentId, setDepartmentId] = useState<string>()
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const q = useDebounced(search)

  const periodsQuery = useQuery({ queryKey: ['evaluations', 'periods'], queryFn: evaluationsApi.periods })
  const periods = periodsQuery.data ?? []
  const period = periods.find((item) => item.id === periodId) ?? periods[0]
  const progressQuery = useQuery({
    queryKey: ['evaluations', 'progress', period?.id],
    queryFn: () => evaluationsApi.progress(period.id),
    enabled: period !== undefined,
  })
  const listQuery = useQuery({
    queryKey: ['evaluations', 'team', period?.id, status, departmentId, q, page],
    queryFn: () =>
      evaluationsApi.team({ periodId: period.id, status: status || undefined, departmentId, q, page: page - 1, size: PAGE_SIZE }),
    enabled: period !== undefined,
    placeholderData: keepPreviousData,
  })
  const closing = useMutation({
    mutationFn: evaluationsApi.closePeriod,
    onSuccess: (closed) => {
      message.success(`Đã đóng kỳ ${closed.name}.`)
      void queryClient.invalidateQueries({ queryKey: ['evaluations'] })
    },
    onError: (error) => message.error(error.message),
  })
  const countOf = (key: EvaluationStatus) => progressQuery.data?.find((row) => row.status === key)?.total ?? 0
  const unfinished = countOf('SELF') + countOf('REVIEW') + countOf('FEEDBACK')

  return (
    <div>
      <PageHeader
        title="Đánh giá đội ngũ"
        description="Chấm điểm theo tiêu chí của phòng ban, có số liệu công việc và giờ làm bên cạnh. Kết quả do bạn quyết định."
        actions={
          <div className="row row--wrap" style={{ gap: 8 }}>
            {period ? (
              <Select
                aria-label="Kỳ đánh giá"
                style={{ minWidth: 220 }}
                value={period.id}
                onChange={(next) => { setPeriodId(next); setPage(1) }}
                options={periods.map((item) => ({ value: item.id, label: item.status === 'CLOSED' ? `${item.name} (đã đóng)` : item.name }))}
              />
            ) : null}
            {admin && period?.status === 'OPEN' ? (
              <Popconfirm
                title={`Đóng kỳ ${period.name}?`}
                description={unfinished ? `Còn ${unfinished} bản chưa hoàn tất; sau khi đóng chỉ xem được.` : 'Sau khi đóng chỉ xem được, không chấm hay phản hồi nữa.'}
                okText="Đóng kỳ"
                cancelText="Không"
                onConfirm={() => closing.mutate(period.id)}
              >
                <Button danger loading={closing.isPending}>Đóng kỳ</Button>
              </Popconfirm>
            ) : null}
            {admin ? <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpening(true)}>Mở kỳ đánh giá</Button> : null}
          </div>
        }
      />
      <Tabs
        items={[
          {
            key: 'people',
            label: 'Nhân viên',
            children: periodsQuery.isError || listQuery.isError ? (
              <ErrorState message="Không tải được các bản đánh giá." onRetry={() => { void periodsQuery.refetch(); void listQuery.refetch() }} />
            ) : periodsQuery.data && !period ? (
              <EmptyState title="Chưa có kỳ đánh giá" description={admin ? 'Bấm “Mở kỳ đánh giá” để bắt đầu.' : 'Quản trị viên mở kỳ đánh giá thì nhân viên của bạn sẽ hiện ở đây.'} />
            ) : (
              <>
                {period ? (
                  <p className="table-sub" style={{ marginBottom: 12 }}>
                    Kỳ {formatDate(period.startDate)} – {formatDate(period.endDate)}. Hạn tự đánh giá {formatDate(period.selfDue)}, hạn quản lý chấm {formatDate(period.reviewDue)}.
                  </p>
                ) : null}
                <div className="kpi-grid">
                  {STATUSES.map((key) => (
                    <KpiCard
                      key={key}
                      tone={key === 'DONE' ? 'green' : key === 'REVIEW' ? 'yellow' : key === 'FEEDBACK' ? 'blue' : 'slate'}
                      label={EVALUATION_STATUS[key].label}
                      value={progressQuery.data ? countOf(key) : '—'}
                    />
                  ))}
                </div>
                <div className="toolbar">
                  <Input.Search className="toolbar__search" allowClear placeholder="Tìm nhân viên" aria-label="Tìm nhân viên" value={search}
                    onChange={(event) => { setSearch(event.target.value); setPage(1) }} />
                  <DepartmentSelect value={departmentId} onChange={(next) => { setDepartmentId(next); setPage(1) }} />
                  <ChoiceButtons<EvaluationStatus> ariaLabel="Trạng thái đánh giá" allLabel="Tất cả" value={status}
                    onChange={(next) => { setStatus(next); setPage(1) }}
                    options={STATUSES.map((key) => ({ value: key, label: EVALUATION_STATUS[key].label }))} />
                </div>
                <div className="table-card">
                  <Table<EvaluationRow>
                    rowKey="id"
                    columns={columns}
                    dataSource={listQuery.data?.content}
                    loading={listQuery.isLoading}
                    pagination={{ current: page, pageSize: PAGE_SIZE, total: listQuery.data?.totalElements ?? 0, onChange: setPage, showSizeChanger: false, hideOnSinglePage: true }}
                    scroll={{ x: 760 }}
                    locale={{ emptyText: 'Không có bản đánh giá phù hợp.' }}
                  />
                </div>
              </>
            ),
          },
          { key: 'criteria', label: 'Tiêu chí', children: <CriteriaEditor /> },
        ]}
      />
      <PeriodForm open={opening} onClose={() => setOpening(false)} onOpened={(opened) => { setOpening(false); setPeriodId(opened.id) }} />
    </div>
  )
}
