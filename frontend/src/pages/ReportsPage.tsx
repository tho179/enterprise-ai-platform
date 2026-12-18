import { useState } from 'react'
import { Table } from 'antd'
import type { TableProps } from 'antd'
import {
  AlertOutlined,
  CalendarOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CloseCircleOutlined,
  FieldTimeOutlined,
  RobotOutlined,
  SwapOutlined,
} from '@ant-design/icons'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { reportsApi } from '@/api/reports'
import type { DepartmentFigures, EmployeeLeaveFigures, ReportSummary } from '@/api/types'
import { BarChart, RingStat, ShareBar, UsageBar } from '@/components/charts/Charts'
import type { ChartRow } from '@/components/charts/Charts'
import { KpiCard } from '@/components/ui/KpiCard'
import { ChoiceButtons } from '@/components/ui/ChoiceButtons'
import { DepartmentSelect } from '@/components/ui/DepartmentSelect'
import { PageHeader } from '@/components/ui/PageHeader'
import { Panel } from '@/components/ui/Panel'
import { EmptyState, ErrorState } from '@/components/ui/States'
import { STATUS_LABELS, TICKET_CATEGORY_LABELS, TICKET_PRIORITY_LABELS } from '@/lib/constants'
import { formatNumber, formatPercent } from '@/lib/format'
import { usePageTitle } from '@/lib/usePageTitle'

function hours(value: number | null): string {
  if (value === null) return '—'
  if (value < 1) return 'Dưới 1 giờ'
  return value >= 24 ? `${formatNumber(Math.round((value / 24) * 10) / 10)} ngày` : `${formatNumber(value)} giờ`
}

// States wear the status roles; identities (categories) the categorical slots in fixed order.
const LEAVE_STATES: { key: keyof ReportSummary['leave']['byStatus']; color: string }[] = [
  { key: 'APPROVED', color: 'good' },
  { key: 'PENDING', color: 'warning' },
  { key: 'REJECTED', color: 'critical' },
  { key: 'CANCELLED', color: 'neutral' },
]
const TICKET_STATES: { key: keyof ReportSummary['tickets']['byStatus']; color: string }[] = [
  { key: 'OPEN', color: 'cat-1' },
  { key: 'IN_PROGRESS', color: 'warning' },
  { key: 'REOPENED', color: 'serious' },
  { key: 'RESOLVED', color: 'good' },
  { key: 'CLOSED', color: 'neutral' },
]
const CATEGORIES = ['NETWORK', 'HARDWARE', 'SOFTWARE', 'ACCOUNT', 'OTHER'] as const
const PRIORITIES: { key: keyof ReportSummary['tickets']['byPriority']; color: string }[] = [
  { key: 'URGENT', color: 'critical' },
  { key: 'HIGH', color: 'serious' },
  { key: 'MEDIUM', color: 'warning' },
  { key: 'LOW', color: 'neutral' },
]

const EMPLOYEES_PER_PAGE = 6

const DEPARTMENT_COLUMNS: TableProps<DepartmentFigures>['columns'] = [
  { title: 'Phòng ban', dataIndex: 'department', key: 'department', ellipsis: true },
  { title: 'Nhân viên', dataIndex: 'employees', key: 'employees', align: 'right', width: 110,
    sorter: (a, b) => a.employees - b.employees, render: formatNumber },
  { title: 'Ngày nghỉ đã duyệt', dataIndex: 'approvedLeaveDays', key: 'approvedLeaveDays', align: 'right', width: 170,
    sorter: (a, b) => a.approvedLeaveDays - b.approvedLeaveDays, render: formatNumber },
  { title: 'TB mỗi người', key: 'average', align: 'right', width: 130,
    render: (_: unknown, row) =>
      row.employees ? formatNumber(Math.round((row.approvedLeaveDays / row.employees) * 10) / 10) : '—' },
  { title: 'Đơn chờ duyệt', dataIndex: 'pendingLeaveRequests', key: 'pendingLeaveRequests', align: 'right', width: 130,
    render: formatNumber },
  { title: 'Ticket IT đã gửi', dataIndex: 'tickets', key: 'tickets', align: 'right', width: 140,
    sorter: (a, b) => a.tickets - b.tickets, render: formatNumber },
]

export function ReportsPage() {
  usePageTitle('Thống kê')
  const thisYear = new Date().getFullYear()
  const [year, setYear] = useState(thisYear)
  const [departmentId, setDepartmentId] = useState<string>()
  const [employeePage, setEmployeePage] = useState(1)
  const query = useQuery({
    queryKey: ['reports', year, departmentId],
    queryFn: () => reportsApi.summary(year, departmentId),
    placeholderData: keepPreviousData,
  })
  const employeesQuery = useQuery({
    queryKey: ['reports', 'employees', year, departmentId, employeePage],
    queryFn: () => reportsApi.employees({ year, departmentId, page: employeePage - 1, size: EMPLOYEES_PER_PAGE }),
    placeholderData: keepPreviousData,
  })
  const report = query.data
  const loading = query.isLoading

  const leaveRows: ChartRow[] = report
    ? LEAVE_STATES.map(({ key, color }) => ({ key, color, label: STATUS_LABELS[key] ?? key, value: report.leave.byStatus[key] ?? 0 }))
    : []
  const ticketStateRows: ChartRow[] = report
    ? TICKET_STATES.map(({ key, color }) => ({ key, color, label: STATUS_LABELS[key] ?? key, value: report.tickets.byStatus[key] ?? 0 }))
    : []
  const categoryRows: ChartRow[] = report
    ? CATEGORIES.map((key, index) => ({ key, color: `cat-${index + 1}`, label: TICKET_CATEGORY_LABELS[key], value: report.tickets.byCategory[key] ?? 0 }))
    : []
  const priorityRows: ChartRow[] = report
    ? PRIORITIES.map(({ key, color }) => ({ key, color, label: TICKET_PRIORITY_LABELS[key], value: report.tickets.byPriority[key] ?? 0 }))
    : []

  const employeeColumns: TableProps<EmployeeLeaveFigures>['columns'] = [
    {
      title: 'Nhân viên',
      key: 'fullName',
      ellipsis: true,
      render: (_: unknown, row) => (
        // The department is cut short in this narrow column: hovering shows it whole.
        <div className="table-title-cell" title={row.department ? `${row.fullName} · ${row.department}` : row.fullName}>
          <span className="table-title">{row.fullName}</span>
          {row.department ? <span className="table-sub">{row.department}</span> : null}
        </div>
      ),
    },
    {
      title: 'Đã dùng / phép năm',
      key: 'usage',
      width: 190,
      render: (_: unknown, row) => (
        <div className="usage-cell">
          <UsageBar used={row.approvedDays} remaining={row.remainingDays} />
          <span className="usage-cell__text">
            {formatNumber(row.approvedDays)}/{formatNumber(row.approvedDays + row.remainingDays)}
          </span>
        </div>
      ),
    },
    { title: 'Còn lại', dataIndex: 'remainingDays', key: 'remainingDays', align: 'right', width: 90, render: formatNumber },
    { title: 'Không lương', dataIndex: 'unpaidDays', key: 'unpaidDays', align: 'right', width: 105,
      render: (value: number) => (value ? formatNumber(value) : '—') },
    { title: 'Chờ duyệt', dataIndex: 'pendingDays', key: 'pendingDays', align: 'right', width: 95,
      render: (value: number) => (value ? formatNumber(value) : '—') },
    { title: 'Số đơn', dataIndex: 'requests', key: 'requests', align: 'right', width: 80 },
  ]

  return (
    <div className="reports-page">
      <PageHeader
        title="Thống kê"
        description={
          report?.scope === 'TEAM'
            ? 'Nghỉ phép của nhân viên bạn quản lý trực tiếp hoặc thuộc phòng bạn làm trưởng phòng, và tình hình xử lý yêu cầu IT.'
            : 'Nghỉ phép của toàn công ty và tình hình xử lý yêu cầu IT.'
        }
        actions={
          <div className="row row--wrap" style={{ gap: 8 }}>
            <DepartmentSelect
              value={departmentId}
              onChange={(next) => {
                setDepartmentId(next)
                setEmployeePage(1)
              }}
            />
            <ChoiceButtons
              size="middle"
              ariaLabel="Năm thống kê"
              value={year}
              onChange={(value) => {
                setYear(Number(value) || thisYear)
                setEmployeePage(1)
              }}
              options={[thisYear - 2, thisYear - 1, thisYear].map((value) => ({ value, label: `Năm ${value}` }))}
            />
          </div>
        }
      />

      {query.isError ? (
        <ErrorState message="Không tải được báo cáo." onRetry={() => query.refetch()} />
      ) : (
        <>
          <h2 className="section-title">
            <span className="section-title__dot section-title__dot--leave" aria-hidden />
            Nghỉ phép
          </h2>
          <div className="kpi-grid">
            <KpiCard tone="yellow" icon={<ClockCircleOutlined />} label="Đơn chờ duyệt"
              value={report ? formatNumber(report.leave.byStatus.PENDING) : '—'} hint="Cần quyết định" />
            <KpiCard tone="green" icon={<CheckCircleOutlined />} label="Ngày nghỉ đã duyệt"
              value={report ? formatNumber(report.leave.approvedDays) : '—'}
              hint={report?.leave.unpaidDays ? `Trong đó ${formatNumber(report.leave.unpaidDays)} ngày không lương` : 'Ngày làm việc'} />
            <KpiCard tone="blue" icon={<FieldTimeOutlined />} label="Thời gian duyệt TB"
              value={report ? hours(report.leave.averageDecisionHours) : '—'} hint="Từ lúc gửi đến lúc quyết định" />
            <KpiCard tone="red" icon={<CloseCircleOutlined />} label="Đơn bị từ chối"
              value={report ? formatNumber(report.leave.byStatus.REJECTED) : '—'} hint={`Năm ${year}`} />
          </div>

          <div className="report-grid">
            <Panel title="Đơn nghỉ theo trạng thái" className="report-panel">
              {loading ? <div className="chart-skeleton" /> : <ShareBar caption="Tỷ lệ đơn nghỉ theo trạng thái" unit="đơn" rows={leaveRows} />}
            </Panel>
            <Panel title="Ngày phép theo nhân viên" className="report-panel" flush>
              {employeesQuery.data && employeesQuery.data.totalElements > 0 ? (
                <Table<EmployeeLeaveFigures>
                  rowKey="userId"
                  size="small"
                  columns={employeeColumns}
                  dataSource={employeesQuery.data.content}
                  pagination={{
                    current: employeePage,
                    pageSize: EMPLOYEES_PER_PAGE,
                    total: employeesQuery.data.totalElements,
                    onChange: setEmployeePage,
                    showSizeChanger: false,
                    hideOnSinglePage: true,
                  }}
                  scroll={{ x: 640 }}
                />
              ) : employeesQuery.isLoading ? (
                <div className="chart-skeleton" />
              ) : (
                <EmptyState title="Chưa có nhân viên" description="Gán quản lý trực tiếp trong trang Người dùng." />
              )}
            </Panel>
          </div>

          {report && report.departments.length > 1 ? (
            <Panel title="Theo phòng ban" className="report-panel" flush>
              <Table<DepartmentFigures>
                rowKey={(row) => row.departmentId ?? row.department}
                size="small"
                columns={DEPARTMENT_COLUMNS}
                dataSource={report.departments}
                pagination={{ pageSize: 10, hideOnSinglePage: true, showSizeChanger: false }}
                scroll={{ x: 640 }}
              />
            </Panel>
          ) : null}

          <h2 className="section-title">
            <span className="section-title__dot section-title__dot--it" aria-hidden />
            Yêu cầu hỗ trợ IT
          </h2>
          <div className="kpi-grid">
            <KpiCard tone="red" icon={<AlertOutlined />} label="Khẩn cấp chưa xử lý"
              value={report ? formatNumber(report.tickets.openUrgent) : '—'} hint="Ưu tiên Khẩn cấp, chưa xong" />
            <KpiCard tone="aqua" icon={<CalendarOutlined />} label="Thời gian xử lý TB"
              value={report ? hours(report.tickets.averageResolutionHours) : '—'} hint="Từ lúc gửi đến lúc xử lý xong" />
            <KpiCard tone="violet" icon={<RobotOutlined />} label="AI phân loại đúng"
              value={report?.tickets.aiCategoryAgreement != null ? formatPercent(report.tickets.aiCategoryAgreement) : '—'}
              hint={report ? `Trên ${formatNumber(report.tickets.aiProposals)} ticket có đề xuất AI` : undefined} />
            <KpiCard tone="orange" icon={<SwapOutlined />} label="Được phân loại lại"
              value={report ? formatNumber(report.tickets.reclassified) : '—'} hint="Khác đề xuất của AI" />
          </div>

          <div className="report-grid report-grid--it">
            <Panel title="Ticket theo trạng thái" className="report-panel">
              {loading ? <div className="chart-skeleton" /> : <ShareBar caption="Tỷ lệ ticket theo trạng thái" unit="ticket" rows={ticketStateRows} />}
            </Panel>
            <Panel title="Độ chính xác phân loại AI" className="report-panel">
              <div className="ring-panel">
                <RingStat value={report?.tickets.aiCategoryAgreement ?? null} label="Danh mục AI đề xuất được giữ nguyên" color="cat-7" />
                <dl className="ring-panel__facts">
                  <div><dt>Có đề xuất AI</dt><dd>{report ? formatNumber(report.tickets.aiProposals) : '—'}</dd></div>
                  <div><dt>Bị đổi danh mục</dt><dd>{report ? formatNumber(report.tickets.reclassified) : '—'}</dd></div>
                </dl>
              </div>
            </Panel>
          </div>

          <div className="report-grid report-grid--2">
            <Panel title="Ticket theo danh mục" className="report-panel">
              {loading ? <div className="chart-skeleton" /> : <BarChart caption="Số ticket theo danh mục" unit="ticket" rows={categoryRows} />}
            </Panel>
            <Panel title="Ticket theo mức ưu tiên" className="report-panel">
              {loading ? <div className="chart-skeleton" /> : <BarChart caption="Số ticket theo mức ưu tiên" unit="ticket" rows={priorityRows} />}
            </Panel>
          </div>
        </>
      )}
    </div>
  )
}
