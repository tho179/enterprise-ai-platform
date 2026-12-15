import { useState } from 'react'
import { App as AntApp, Button, Popconfirm, Table, Tag, Tooltip } from 'antd'
import type { TableProps } from 'antd'
import { LeftOutlined, PlusOutlined, RightOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { timeApi, type TimeEntry, type Timesheet } from '@/api/work'
import { KpiCard } from '@/components/ui/KpiCard'
import { PageHeader } from '@/components/ui/PageHeader'
import { ErrorState } from '@/components/ui/States'
import { TimeEntryForm } from '@/components/work/TimeEntryForm'
import { formatDate, todayIso, weekdayLabel } from '@/lib/dates'
import { reviewerText } from '@/lib/work'
import { formatNumber } from '@/lib/format'
import { usePageTitle } from '@/lib/usePageTitle'
import { ACTIVITY_LABELS, mondayOf, TIME_STATUS } from '@/lib/work'

export function MyTimePage() {
  usePageTitle('Giờ làm')
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const today = todayIso()
  const [monday, setMonday] = useState(mondayOf(today))
  const [form, setForm] = useState<{ day: string; entry?: TimeEntry }>()
  const sunday = dayjs(monday).add(6, 'day').format('YYYY-MM-DD')
  const query = useQuery({
    queryKey: ['work', 'time', monday],
    queryFn: () => timeApi.mine(monday, sunday),
    placeholderData: keepPreviousData,
  })
  const removal = useMutation({
    mutationFn: timeApi.remove,
    onSuccess: () => {
      message.success('Đã xóa dòng giờ làm.')
      void queryClient.invalidateQueries({ queryKey: ['work'] })
    },
    onError: (error) => message.error(error.message),
  })
  const reviewer = useQuery({ queryKey: ['work', 'time-reviewer'], queryFn: timeApi.reviewer, staleTime: 60_000 })
  const sheet = query.data
  const move = (weeks: number) => setMonday(dayjs(monday).add(weeks, 'week').format('YYYY-MM-DD'))

  const columns: TableProps<TimeEntry>['columns'] = [
    { title: 'Ngày', key: 'workDate', width: 170, render: (_, entry) => `${weekdayLabel(entry.workDate)}, ${dayjs(entry.workDate).format('DD/MM')}` },
    {
      title: 'Nội dung',
      key: 'content',
      render: (_, entry) => (
        <div className="table-title-cell">
          <span className="table-title">{entry.workItem?.title ?? ACTIVITY_LABELS[entry.activity]}</span>
          {entry.note ? <span className="table-sub">{entry.note}</span> : null}
        </div>
      ),
    },
    { title: 'Số giờ', dataIndex: 'hours', key: 'hours', width: 90, align: 'right', render: formatNumber },
    {
      title: 'Trạng thái',
      key: 'status',
      width: 210,
      render: (_, entry) => (
        <div className="table-title-cell">
          <span><Tag color={TIME_STATUS[entry.status].color}>{TIME_STATUS[entry.status].label}</Tag></span>
          {entry.reviewNote ? <span className="table-sub">{entry.reviewNote}</span> : null}
        </div>
      ),
    },
    {
      title: '',
      key: 'actions',
      width: 130,
      align: 'right',
      render: (_, entry) =>
        entry.status === 'CONFIRMED' ? null : (
          <>
            <Button type="link" size="small" onClick={() => setForm({ day: entry.workDate, entry })}>Sửa</Button>
            <Popconfirm title="Xóa dòng giờ làm này?" okText="Xóa" cancelText="Không" onConfirm={() => removal.mutate(entry.id)}>
              <Button type="link" size="small" danger>Xóa</Button>
            </Popconfirm>
          </>
        ),
    },
  ]

  return (
    <div>
      <PageHeader
        title="Giờ làm"
        description={`Ghi giờ đã làm mỗi ngày, muộn nhất sau 31 ngày. ${reviewerText(reviewer.data)} xác nhận thì giờ mới được tính.`}
        actions={
          <div className="row row--wrap" style={{ gap: 8 }}>
            <Button icon={<LeftOutlined />} onClick={() => move(-1)} aria-label="Tuần trước" />
            <span>Tuần {formatDate(monday)} – {formatDate(sunday)}</span>
            <Button icon={<RightOutlined />} onClick={() => move(1)} disabled={sunday >= today} aria-label="Tuần sau" />
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setForm({ day: sunday < today ? sunday : today })}>
              Ghi giờ
            </Button>
          </div>
        }
      />
      {query.isError ? (
        <ErrorState message="Không tải được giờ làm." onRetry={() => query.refetch()} />
      ) : (
        <>
          <div className="kpi-grid">
            <KpiCard tone="slate" label="Giờ phải làm" value={formatNumber(sheet?.requiredHours)} hint="Không tính cuối tuần, ngày lễ, ngày nghỉ phép" />
            <KpiCard tone="blue" label="Giờ đã ghi" value={formatNumber(sheet?.loggedHours)} hint="Cả tuần, trừ dòng bị từ chối" />
            <KpiCard tone="green" label="Giờ đã xác nhận" value={formatNumber(sheet?.confirmedHours)} hint="Được tính vào số liệu" />
          </div>
          <WeekStrip sheet={sheet} today={today} onPick={(day) => setForm({ day })} />
          <div className="table-card">
            <Table<TimeEntry>
              rowKey="id"
              columns={columns}
              dataSource={sheet?.entries}
              loading={query.isLoading}
              pagination={false}
              scroll={{ x: 760 }}
              locale={{ emptyText: 'Chưa ghi giờ nào trong tuần này.' }}
            />
          </div>
        </>
      )}
      <TimeEntryForm open={form !== undefined} day={form?.day ?? today} entry={form?.entry} onClose={() => setForm(undefined)} />
    </div>
  )
}

const DAY_KINDS = { WORKDAY: '', WEEKEND: 'Cuối tuần', HOLIDAY: 'Ngày lễ', LEAVE: 'Nghỉ phép' }

/** The seven days with the hours of each; a click logs hours on that day. */
function WeekStrip({ sheet, today, onPick }: { sheet?: Timesheet; today: string; onPick: (day: string) => void }) {
  return (
    <div className="week-strip">
      {(sheet?.days ?? []).map((day) => {
        const logged = (sheet?.entries ?? [])
          .filter((entry) => entry.workDate === day.date && entry.status !== 'REJECTED')
          .reduce((total, entry) => total + entry.hours, 0)
        const blocked = day.date > today || day.kind === 'LEAVE'
        const missing = day.kind === 'WORKDAY' && day.date < today && logged < 8
        return (
          <Tooltip key={day.date} title={day.holiday ?? undefined}>
            <button
              type="button"
              className={`week-strip__day week-strip__day--${day.kind.toLowerCase()}${missing ? ' week-strip__day--missing' : ''}`}
              disabled={blocked}
              onClick={() => onPick(day.date)}
            >
              <span>{weekdayLabel(day.date)}</span>
              <strong>{dayjs(day.date).format('DD/MM')}</strong>
              <span>{logged || !DAY_KINDS[day.kind] ? `${formatNumber(logged)} giờ` : DAY_KINDS[day.kind]}</span>
            </button>
          </Tooltip>
        )
      })}
    </div>
  )
}
