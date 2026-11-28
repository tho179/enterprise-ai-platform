import type { ReactNode } from 'react'
import {
  AlertOutlined,
  CalendarOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CloseCircleOutlined,
  CustomerServiceOutlined,
  DatabaseOutlined,
  FileDoneOutlined,
  InboxOutlined,
  SafetyCertificateOutlined,
  SyncOutlined,
  TeamOutlined,
  ToolOutlined,
  WarningOutlined,
} from '@ant-design/icons'

/** Accent of a stat tile; the hue marks the tile, the number stays in text ink. */
export type KpiTone = 'blue' | 'orange' | 'aqua' | 'yellow' | 'magenta' | 'green' | 'violet' | 'red' | 'slate'

/*
 * The same figure wears the same colour on every page (Tổng quan, Kho tài liệu,
 * Nghỉ phép, Phê duyệt, Hàng đợi IT): states use their usual colour (pending =
 * yellow, failed / rejected = red, done = green), other figures a fixed hue.
 */
const BY_LABEL: Record<string, { tone: KpiTone; icon: ReactNode }> = {
  'Tài liệu đã nạp': { tone: 'blue', icon: <FileDoneOutlined /> },
  'Tổng tài liệu': { tone: 'blue', icon: <DatabaseOutlined /> },
  'Đã nạp': { tone: 'green', icon: <FileDoneOutlined /> },
  'Đang xử lý': { tone: 'orange', icon: <SyncOutlined /> },
  'Tài liệu nạp lỗi': { tone: 'red', icon: <WarningOutlined /> },
  'Nạp lỗi': { tone: 'red', icon: <WarningOutlined /> },
  'Người dùng hoạt động': { tone: 'green', icon: <TeamOutlined /> },
  'Phiên bản đang xử lý': { tone: 'orange', icon: <SyncOutlined /> },
  'Đơn chờ duyệt': { tone: 'yellow', icon: <ClockCircleOutlined /> },
  'Đơn nghỉ chờ duyệt': { tone: 'yellow', icon: <ClockCircleOutlined /> },
  'Chờ duyệt': { tone: 'yellow', icon: <ClockCircleOutlined /> },
  'Tài liệu chờ duyệt': { tone: 'yellow', icon: <ClockCircleOutlined /> },
  'Ngày nghỉ chờ duyệt': { tone: 'orange', icon: <CalendarOutlined /> },
  'Ngày phép còn lại': { tone: 'aqua', icon: <CalendarOutlined /> },
  'Đã duyệt': { tone: 'green', icon: <CheckCircleOutlined /> },
  'Từ chối': { tone: 'red', icon: <CloseCircleOutlined /> },
  'Ticket đang mở': { tone: 'violet', icon: <CustomerServiceOutlined /> },
  'Ticket cần xử lý': { tone: 'orange', icon: <InboxOutlined /> },
  'Cần tiếp nhận': { tone: 'orange', icon: <InboxOutlined /> },
  'Đang xử lý của tôi': { tone: 'violet', icon: <ToolOutlined /> },
  'Đã xử lý': { tone: 'green', icon: <CheckCircleOutlined /> },
  'Khẩn cấp chưa xử lý': { tone: 'red', icon: <AlertOutlined /> },
  'Tổng người dùng': { tone: 'blue', icon: <TeamOutlined /> },
  'Đang hoạt động': { tone: 'green', icon: <CheckCircleOutlined /> },
  'Quản trị viên': { tone: 'violet', icon: <SafetyCertificateOutlined /> },
  'Hỗ trợ IT': { tone: 'aqua', icon: <ToolOutlined /> },
  'Đã sử dụng': { tone: 'orange', icon: <CalendarOutlined /> },
  'Ngày đã duyệt': { tone: 'green', icon: <CheckCircleOutlined /> },
  'Mới / mở lại': { tone: 'blue', icon: <InboxOutlined /> },
  'Tổng yêu cầu': { tone: 'slate', icon: <CustomerServiceOutlined /> },
}

interface KpiCardProps {
  label: string
  value: ReactNode
  hint?: ReactNode
  icon?: ReactNode
  tone?: KpiTone
}

export function KpiCard({ label, value, hint, icon, tone }: KpiCardProps) {
  const preset = BY_LABEL[label]
  const shownIcon = icon ?? preset?.icon
  return (
    <div className={`kpi-card kpi-card--${tone ?? preset?.tone ?? 'blue'}`}>
      <div className="kpi-card__top">
        <div className="kpi-card__label">{label}</div>
        {shownIcon ? (
          <span className="kpi-card__icon" aria-hidden>
            {shownIcon}
          </span>
        ) : null}
      </div>
      <div className="kpi-card__value">{value}</div>
      {/* Always rendered, so the tile keeps its height while data loads. */}
      <div className="kpi-card__hint">{hint ?? ' '}</div>
    </div>
  )
}
