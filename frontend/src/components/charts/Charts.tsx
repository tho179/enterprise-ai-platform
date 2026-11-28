import { Tooltip } from 'antd'
import { formatNumber, formatPercent } from '@/lib/format'

/**
 * Small charts for the report pages, in plain HTML/CSS.
 *
 * Colours come from the chart roles in tokens.css (`--chart-*`): categorical
 * slots in a fixed order for identities (ticket categories), the status roles
 * for states (approved / pending / rejected). Every mark has its label and value
 * written next to it, so colour never carries meaning alone, and a tooltip on
 * the whole row (a bigger target than the bar) gives the share.
 */
export interface ChartRow {
  key: string
  label: string
  value: number
  /** A `--chart-*` role name, e.g. `cat-1`, `good`, `critical`. */
  color: string
}

const colorVar = (role: string) => `var(--chart-${role})`

export function BarChart({ rows, unit, caption }: { rows: ChartRow[]; unit: string; caption: string }) {
  const total = rows.reduce((sum, row) => sum + row.value, 0)
  const max = Math.max(1, ...rows.map((row) => row.value))
  if (total === 0) {
    return <div className="chart-empty">Chưa có dữ liệu trong kỳ.</div>
  }
  return (
    <div className="bar-chart" role="table" aria-label={caption}>
      {rows.map((row) => (
        <Tooltip
          key={row.key}
          title={`${row.label}: ${formatNumber(row.value)} ${unit} (${formatPercent(row.value / total)})`}
          placement="top"
          mouseEnterDelay={0.15}
        >
          <div className="bar-chart__row" role="row" tabIndex={0}>
            <span className="bar-chart__label" role="rowheader">
              <span className="chart-swatch" style={{ background: colorVar(row.color) }} aria-hidden />
              {row.label}
            </span>
            <span className="bar-chart__track" role="presentation">
              {row.value > 0 ? (
                <span
                  className="bar-chart__bar"
                  style={{ width: `${(row.value / max) * 100}%`, background: colorVar(row.color) }}
                />
              ) : null}
            </span>
            <span className="bar-chart__value" role="cell">
              {formatNumber(row.value)}
            </span>
          </div>
        </Tooltip>
      ))}
    </div>
  )
}

/** Shares of one whole: a 100 % bar with 2 px gaps, then a legend with counts. */
export function ShareBar({ rows, unit, caption }: { rows: ChartRow[]; unit: string; caption: string }) {
  const total = rows.reduce((sum, row) => sum + row.value, 0)
  if (total === 0) {
    return <div className="chart-empty">Chưa có dữ liệu trong kỳ.</div>
  }
  return (
    <div className="share-bar" aria-label={caption}>
      <div className="share-bar__total">
        <span className="share-bar__total-value">{formatNumber(total)}</span>
        <span className="share-bar__total-unit">{unit} trong kỳ</span>
      </div>
      <div className="share-bar__track" role="img" aria-label={caption}>
        {rows
          .filter((row) => row.value > 0)
          .map((row) => (
            <Tooltip
              key={row.key}
              title={`${row.label}: ${formatNumber(row.value)} ${unit} (${formatPercent(row.value / total)})`}
              mouseEnterDelay={0.1}
            >
              <span
                className="share-bar__segment"
                style={{ flexGrow: row.value, background: colorVar(row.color) }}
              />
            </Tooltip>
          ))}
      </div>
      <ul className="chart-legend">
        {rows.map((row) => (
          <li key={row.key} className="chart-legend__item">
            <span className="chart-swatch" style={{ background: colorVar(row.color) }} aria-hidden />
            <span className="chart-legend__label">{row.label}</span>
            <span className="chart-legend__value">
              {formatNumber(row.value)}
              <span className="chart-legend__share"> · {formatPercent(row.value / total)}</span>
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

/** One ratio as a ring, the figure in the middle (e.g. AI classification agreement). */
export function RingStat({ value, label, color = 'cat-1' }: { value: number | null; label: string; color?: string }) {
  const r = 42
  const length = 2 * Math.PI * r
  const share = value == null ? 0 : Math.max(0, Math.min(1, value))
  return (
    <div className="ring-stat">
      <svg viewBox="0 0 100 100" className="ring-stat__svg" role="img" aria-label={`${label}: ${value == null ? 'chưa có' : formatPercent(share)}`}>
        <circle cx="50" cy="50" r={r} className="ring-stat__track" />
        {value != null ? (
          <circle
            cx="50"
            cy="50"
            r={r}
            className="ring-stat__arc"
            style={{ stroke: colorVar(color) }}
            strokeDasharray={`${share * length} ${length}`}
            transform="rotate(-90 50 50)"
          />
        ) : null}
        <text x="50" y="55" textAnchor="middle" className="ring-stat__value">
          {value == null ? '—' : formatPercent(share)}
        </text>
      </svg>
      <div className="ring-stat__label">{label}</div>
    </div>
  )
}

/** Used vs. remaining of one allowance, for a table cell (leave days). */
export function UsageBar({ used, remaining }: { used: number; remaining: number }) {
  const total = used + remaining
  const share = total > 0 ? used / total : 0
  return (
    <Tooltip title={`Đã dùng ${formatNumber(used)} / ${formatNumber(total)} ngày (${formatPercent(share)})`}>
      <span className="usage-bar" aria-label={`Đã dùng ${used} trên ${total} ngày`}>
        <span className="usage-bar__used" style={{ width: `${share * 100}%` }} />
      </span>
    </Tooltip>
  )
}
