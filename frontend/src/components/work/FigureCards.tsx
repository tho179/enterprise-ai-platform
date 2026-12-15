import {
  CheckCircleOutlined,
  ClockCircleOutlined,
  CustomerServiceOutlined,
  FieldTimeOutlined,
} from '@ant-design/icons'
import type { Figures } from '@/api/work'
import { KpiCard } from '@/components/ui/KpiCard'
import { formatNumber, formatPercent } from '@/lib/format'

/** The figures of one person in one period. They inform; nobody is scored by them. */
export function FigureCards({ figures }: { figures?: Figures }) {
  const percent = (value: number | null | undefined) => (value == null ? '—' : formatPercent(value))
  return (
    <div className="kpi-grid">
      <KpiCard
        tone="blue"
        icon={<ClockCircleOutlined />}
        label="Mức sử dụng thời gian"
        value={percent(figures?.utilisation)}
        hint={
          figures
            ? `${formatNumber(figures.confirmedHours)}/${formatNumber(figures.requiredHours)} giờ đã xác nhận` +
              (figures.pendingHours ? `, ${formatNumber(figures.pendingHours)} giờ chờ` : '')
            : undefined
        }
      />
      <KpiCard
        tone="green"
        icon={<CheckCircleOutlined />}
        label="Hoàn thành đúng hạn"
        value={percent(figures?.onTimeRate)}
        hint={
          figures
            ? figures.tasksDue
              ? `${figures.tasksOnTime}/${figures.tasksDue} việc đến hạn`
              : 'Chưa có việc đến hạn'
            : undefined
        }
      />
      <KpiCard
        tone="orange"
        icon={<FieldTimeOutlined />}
        label="Thực tế so với ước lượng"
        value={percent(figures?.estimateRatio)}
        hint={figures ? `${figures.tasksDone} việc hoàn thành; trên 100% là lâu hơn dự kiến` : undefined}
      />
      {figures && figures.ticketsResolved > 0 ? (
        <KpiCard
          tone="violet"
          icon={<CustomerServiceOutlined />}
          label="Yêu cầu IT đã xử lý"
          value={formatNumber(figures.ticketsResolved)}
          hint={`TB ${formatNumber(figures.averageHandlingHours)} giờ, ${percent(figures.reopenRate)} bị mở lại`}
        />
      ) : null}
    </div>
  )
}
