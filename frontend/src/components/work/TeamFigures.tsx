import { useState } from 'react'
import { Alert, Input, Table } from 'antd'
import type { TableProps } from 'antd'
import dayjs from 'dayjs'
import type { Dayjs } from 'dayjs'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { figuresApi, type PersonFigures } from '@/api/work'
import { DepartmentSelect } from '@/components/ui/DepartmentSelect'
import { StableRangePicker } from '@/components/ui/StablePicker'
import { ErrorState } from '@/components/ui/States'
import { formatNumber, formatPercent } from '@/lib/format'
import { useDebounced } from '@/lib/useDebounced'

const PAGE_SIZE = 20
const percent = (value: number | null) => (value === null ? '—' : formatPercent(value))

/** Working time and results of the people the viewer leads, for any period up to a year. */
export function TeamFigures() {
  const [range, setRange] = useState<[Dayjs, Dayjs]>([dayjs().startOf('month'), dayjs().endOf('month')])
  const [departmentId, setDepartmentId] = useState<string>()
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const q = useDebounced(search)
  const from = range[0].format('YYYY-MM-DD')
  const to = range[1].format('YYYY-MM-DD')
  const query = useQuery({
    queryKey: ['work', 'figures', 'team', from, to, departmentId, q, page],
    queryFn: () => figuresApi.team({ from, to, departmentId, q, page: page - 1, size: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  })

  const columns: TableProps<PersonFigures>['columns'] = [
    {
      title: 'Nhân viên',
      key: 'fullName',
      render: (_, row) => (
        <div className="table-title-cell">
          <span className="table-title">{row.fullName}</span>
          <span className="table-sub">{[row.position, row.department].filter(Boolean).join(' · ')}</span>
        </div>
      ),
    },
    {
      title: 'Giờ xác nhận / phải làm',
      key: 'hours',
      width: 190,
      align: 'right',
      render: (_, { figures }) => (
        <div className="table-title-cell">
          <span>{formatNumber(figures.confirmedHours)} / {formatNumber(figures.requiredHours)}</span>
          {figures.pendingHours ? <span className="table-sub">{formatNumber(figures.pendingHours)} giờ chờ xác nhận</span> : null}
        </div>
      ),
    },
    { title: 'Sử dụng thời gian', key: 'utilisation', width: 130, align: 'right', render: (_, { figures }) => percent(figures.utilisation) },
    {
      title: 'Đúng hạn',
      key: 'onTime',
      width: 130,
      align: 'right',
      render: (_, { figures }) => (figures.tasksDue ? `${percent(figures.onTimeRate)} (${figures.tasksOnTime}/${figures.tasksDue})` : '—'),
    },
    { title: 'Thực tế / ước lượng', key: 'estimate', width: 140, align: 'right', render: (_, { figures }) => percent(figures.estimateRatio) },
    {
      title: 'Yêu cầu IT',
      key: 'tickets',
      width: 190,
      align: 'right',
      render: (_, { figures }) =>
        figures.ticketsResolved ? (
          <div className="table-title-cell">
            <span>{figures.ticketsResolved} đã xử lý, TB {formatNumber(figures.averageHandlingHours)} giờ</span>
            <span className="table-sub">{percent(figures.reopenRate)} bị mở lại</span>
          </div>
        ) : (
          '—'
        ),
    },
  ]

  return (
    <div>
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 12 }}
        title="Số liệu để tham khảo khi trao đổi và đánh giá; hệ thống không tự chấm điểm nhân viên."
      />
      <div className="toolbar">
        <StableRangePicker
          format="DD/MM/YYYY"
          allowClear={false}
          value={range}
          onChange={(dates) => {
            if (!dates?.[0] || !dates[1]) return
            setRange([dates[0], dates[1]])
            setPage(1)
          }}
        />
        <DepartmentSelect value={departmentId} onChange={(next) => { setDepartmentId(next); setPage(1) }} />
        <Input.Search
          className="toolbar__search"
          allowClear
          placeholder="Tìm nhân viên"
          aria-label="Tìm nhân viên"
          value={search}
          onChange={(event) => { setSearch(event.target.value); setPage(1) }}
        />
      </div>
      {query.isError ? (
        <ErrorState message={query.error.message} onRetry={() => query.refetch()} />
      ) : (
        <div className="table-card">
          <Table<PersonFigures>
            rowKey="userId"
            columns={columns}
            dataSource={query.data?.content}
            loading={query.isLoading}
            pagination={{
              current: page,
              pageSize: PAGE_SIZE,
              total: query.data?.totalElements ?? 0,
              onChange: setPage,
              showSizeChanger: false,
              hideOnSinglePage: true,
            }}
            scroll={{ x: 980 }}
            locale={{ emptyText: 'Chưa có nhân viên trong phạm vi bạn quản lý.' }}
          />
        </div>
      )}
    </div>
  )
}
