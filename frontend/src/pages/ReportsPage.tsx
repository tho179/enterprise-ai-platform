import { useState } from 'react'
import { Select, Table, Tooltip } from 'antd'
import type { TableProps } from 'antd'
import { useQuery } from '@tanstack/react-query'
import { reportsApi } from '@/api/reports'
import type { EmployeeLeaveFigures } from '@/api/types'
import { KpiCard } from '@/components/ui/KpiCard'
import { PageHeader } from '@/components/ui/PageHeader'
import { Panel } from '@/components/ui/Panel'
import { EmptyState, ErrorState } from '@/components/ui/States'
import { STATUS_LABELS, TICKET_CATEGORY_LABELS, TICKET_PRIORITY_LABELS } from '@/lib/constants'
import { formatNumber, formatPercent } from '@/lib/format'
import { usePageTitle } from '@/lib/usePageTitle'

interface BarRow {
  key: string
  label: string
  value: number
}

/**
 * One series of counts as horizontal bars: one hue, the value written at the
 * end of each bar, a tooltip with the share. The numbers are the table view.
 */
export function BarList({ rows, unit, caption }: { rows: BarRow[]; unit: string; caption: string }) {
  const total = rows.reduce((sum, row) => sum + row.value, 0)
  const max = Math.max(1, ...rows.map((row) => row.value))
  if (total === 0) {
    return <div className="muted text-sm">Chưa có dữ liệu trong năm.</div>
  }
  return (
    <div className="bar-list" role="table" aria-label={caption}>
      {rows.map((row) => {
        const share = total ? row.value / total : 0
        return (
          <Tooltip
            key={row.key}
            title={`${row.label}: ${formatNumber(row.value)} ${unit} (${formatPercent(share)})`}
            placement="topLeft"
          >
            <div className="bar-list__row" role="row" tabIndex={0}>
              <span className="bar-list__label" role="rowheader">
                {row.label}
              </span>
              <span className="bar-list__track" role="presentation">
                {row.value > 0 ? (
                  <span className="bar-list__bar" style={{ width: `${(row.value / max) * 100}%` }} />
                ) : null}
              </span>
              <span className="bar-list__value" role="cell">
                {formatNumber(row.value)}
              </span>
            </div>
          </Tooltip>
        )
      })}
    </div>
  )
}

function hours(value: number | null): string {
  if (value === null) return '—'
  if (value < 1) return 'Dưới 1 giờ'
  return value >= 24 ? `${formatNumber(Math.round((value / 24) * 10) / 10)} ngày` : `${formatNumber(value)} giờ`
}

export function ReportsPage() {
  usePageTitle('Thống kê')
  const thisYear = new Date().getFullYear()
  const [year, setYear] = useState(thisYear)
  const query = useQuery({ queryKey: ['reports', year], queryFn: () => reportsApi.summary(year) })
  const report = query.data

  const employeeColumns: TableProps<EmployeeLeaveFigures>['columns'] = [
    { title: 'Nhân viên', dataIndex: 'fullName', key: 'fullName' },
    { title: 'Đã duyệt (ngày)', dataIndex: 'approvedDays', key: 'approvedDays', align: 'right', width: 130,
      sorter: (a, b) => a.approvedDays - b.approvedDays, render: formatNumber },
    { title: 'Không lương', dataIndex: 'unpaidDays', key: 'unpaidDays', align: 'right', width: 110,
      render: (value: number) => (value ? formatNumber(value) : '—') },
    { title: 'Chờ duyệt', dataIndex: 'pendingDays', key: 'pendingDays', align: 'right', width: 100,
      render: (value: number) => (value ? formatNumber(value) : '—') },
    { title: 'Phép còn lại', dataIndex: 'remainingDays', key: 'remainingDays', align: 'right', width: 120,
      sorter: (a, b) => a.remainingDays - b.remainingDays, render: formatNumber },
    { title: 'Số đơn', dataIndex: 'requests', key: 'requests', align: 'right', width: 90 },
  ]

  return (
    <div>
      <PageHeader
        title="Thống kê"
        description={
          report?.scope === 'ALL'
            ? 'Nghỉ phép của toàn công ty và tình hình xử lý yêu cầu IT.'
            : 'Nghỉ phép của nhân viên bạn phụ trách và tình hình xử lý yêu cầu IT.'
        }
        actions={
          <Select
            value={year}
            onChange={setYear}
            aria-label="Năm thống kê"
            style={{ width: 130 }}
            options={[thisYear, thisYear - 1, thisYear - 2].map((value) => ({ value, label: `Năm ${value}` }))}
          />
        }
      />

      {query.isError ? (
        <ErrorState message="Không tải được báo cáo." onRetry={() => query.refetch()} />
      ) : (
        <>
          <h2 className="section-title">Nghỉ phép</h2>
          <div className="kpi-grid">
            <KpiCard label="Đơn chờ duyệt" value={report ? formatNumber(report.leave.byStatus.PENDING) : '—'} hint="Cần quyết định" />
            <KpiCard label="Ngày nghỉ đã duyệt" value={report ? formatNumber(report.leave.approvedDays) : '—'}
              hint={report?.leave.unpaidDays ? `Trong đó ${formatNumber(report.leave.unpaidDays)} ngày không lương` : 'Ngày làm việc'} />
            <KpiCard label="Thời gian duyệt trung bình" value={report ? hours(report.leave.averageDecisionHours) : '—'} hint="Từ lúc gửi đến lúc quyết định" />
            <KpiCard label="Đơn bị từ chối" value={report ? formatNumber(report.leave.byStatus.REJECTED) : '—'} hint={`Năm ${year}`} />
          </div>

          <div className="report-grid">
            <Panel title="Đơn nghỉ theo trạng thái">
              {report ? (
                <BarList
                  caption="Số đơn nghỉ theo trạng thái"
                  unit="đơn"
                  rows={(['PENDING', 'APPROVED', 'REJECTED', 'CANCELLED'] as const).map((key) => ({
                    key, label: STATUS_LABELS[key] ?? key, value: report.leave.byStatus[key] ?? 0,
                  }))}
                />
              ) : null}
            </Panel>
            <Panel title="Ngày phép theo nhân viên">
              {report && report.leave.employees.length > 0 ? (
                <Table<EmployeeLeaveFigures>
                  rowKey="userId"
                  size="small"
                  columns={employeeColumns}
                  dataSource={report.leave.employees}
                  pagination={{ pageSize: 6, hideOnSinglePage: true }}
                  scroll={{ x: 640 }}
                />
              ) : (
                <EmptyState title="Chưa có nhân viên" description="Gán quản lý trực tiếp trong trang Người dùng." />
              )}
            </Panel>
          </div>

          <h2 className="section-title">Yêu cầu hỗ trợ IT</h2>
          <div className="kpi-grid">
            <KpiCard label="Khẩn cấp chưa xử lý" value={report ? formatNumber(report.tickets.openUrgent) : '—'} hint="Ưu tiên Khẩn cấp, chưa xong" />
            <KpiCard label="Thời gian xử lý trung bình" value={report ? hours(report.tickets.averageResolutionHours) : '—'} hint="Từ lúc gửi đến lúc xử lý xong" />
            <KpiCard label="AI phân loại đúng danh mục"
              value={report?.tickets.aiCategoryAgreement != null ? formatPercent(report.tickets.aiCategoryAgreement) : '—'}
              hint={report ? `Trên ${formatNumber(report.tickets.aiProposals)} ticket có đề xuất AI` : undefined} />
            <KpiCard label="Ticket được phân loại lại" value={report ? formatNumber(report.tickets.reclassified) : '—'} hint="Khác đề xuất của AI" />
          </div>

          <div className="report-grid report-grid--3">
            <Panel title="Theo trạng thái">
              {report ? (
                <BarList caption="Số ticket theo trạng thái" unit="ticket"
                  rows={(['OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED', 'REOPENED'] as const).map((key) => ({
                    key, label: STATUS_LABELS[key] ?? key, value: report.tickets.byStatus[key] ?? 0,
                  }))} />
              ) : null}
            </Panel>
            <Panel title="Theo danh mục">
              {report ? (
                <BarList caption="Số ticket theo danh mục" unit="ticket"
                  rows={(['NETWORK', 'HARDWARE', 'SOFTWARE', 'ACCOUNT', 'OTHER'] as const).map((key) => ({
                    key, label: TICKET_CATEGORY_LABELS[key], value: report.tickets.byCategory[key] ?? 0,
                  }))} />
              ) : null}
            </Panel>
            <Panel title="Theo mức ưu tiên">
              {report ? (
                <BarList caption="Số ticket theo mức ưu tiên" unit="ticket"
                  rows={(['URGENT', 'HIGH', 'MEDIUM', 'LOW'] as const).map((key) => ({
                    key, label: TICKET_PRIORITY_LABELS[key], value: report.tickets.byPriority[key] ?? 0,
                  }))} />
              ) : null}
            </Panel>
          </div>
        </>
      )}
    </div>
  )
}
