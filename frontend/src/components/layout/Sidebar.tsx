import { CloseOutlined, LogoutOutlined } from '@ant-design/icons'
import { Tooltip } from 'antd'
import { useQuery } from '@tanstack/react-query'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { healthApi } from '@/api/health'
import { useAuth } from '@/auth/AuthContext'
import { ROLE_LABELS } from '@/lib/constants'
import { formatNumber, initials } from '@/lib/format'
import { isRailItemActive, RAIL_ITEMS, type RailItem } from '@/components/layout/navConfig'
import type { WorkspaceCounts } from '@/components/layout/useWorkspaceCounts'

/** Items grouped by what the user is doing, not by how the system is built. */
const GROUPS: { title: string; keys: string[] }[] = [
  { title: 'Làm việc', keys: ['dashboard', 'chat', 'search', 'documents'] },
  { title: 'Công việc', keys: ['my-tasks', 'my-time', 'team', 'team-work', 'my-evaluations', 'team-evaluations'] },
  { title: 'Quản trị', keys: ['reports', 'upload', 'users'] },
  // Review queues: each item shows only for the roles that may open it.
  { title: 'Kiểm duyệt', keys: ['reviews', 'suggestions', 'ai-monitoring'] },
  { title: 'Tiện ích', keys: ['leave', 'approvals', 'tickets', 'queue'] },
]

/**
 * The single navigation column: every destination is labelled, grouped and
 * counted, and the health of the AI service sits in its footer instead of a
 * separate status bar. On tablets and phones it slides in as a drawer.
 */
export function Sidebar({
  open,
  counts,
  onNavigate,
  onClose,
}: {
  open: boolean
  counts: WorkspaceCounts
  onNavigate: () => void
  onClose: () => void
}) {
  const { session, logout } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const healthQuery = useQuery({
    queryKey: ['health'],
    queryFn: healthApi.get,
    // Re-check soon after a failure (e.g. the AI service still loading its
    // models), so one missed check does not leave the status red for a minute.
    refetchInterval: (query) => (query.state.data?.ai === 'healthy' ? 60_000 : 10_000),
    retry: 0,
    enabled: session !== null,
  })

  if (!session) return null

  const visible = RAIL_ITEMS.filter(
    (item) => !item.roles || item.roles.includes(session.role),
  )
  const active = [...visible]
    .filter((item) => isRailItemActive(pathname, item.to))
    .sort((a, b) => b.to.length - a.to.length)[0]

  const countFor = (item: RailItem): number | undefined => {
    if (item.key === 'documents') return counts.documents || undefined
    if (item.key === 'approvals') return counts.pendingApprovals || undefined
    if (item.key === 'reviews') return counts.pendingReviews || undefined
    if (item.key === 'queue') return counts.queueOpen || undefined
    if (item.key === 'my-tasks') return counts.myOpenTasks || undefined
    if (item.key === 'team-work') return counts.tasksToAccept || undefined
    return undefined
  }
  const alertFor = (item: RailItem): boolean =>
    item.key === 'documents' && counts.failedDocuments > 0 && session.role === 'ADMIN'

  const health = healthQuery.data
  const status = healthQuery.isLoading
    ? { tone: 'pending', text: 'Đang kiểm tra hệ thống' }
    : health?.ai === 'healthy'
      ? { tone: 'ok', text: 'Hệ thống hoạt động' }
      : { tone: 'down', text: 'Trợ lý AI không phản hồi' }
  const statusDetail =
    health?.ai === 'healthy'
      ? [
          health.latencyMs !== undefined ? `Phản hồi ${health.latencyMs} ms` : null,
          health.qdrantVectors !== undefined
            ? `${formatNumber(health.qdrantVectors)} đoạn đã lập chỉ mục`
            : null,
        ]
          .filter(Boolean)
          .join(' · ')
      : 'Hỏi đáp tạm thời không dùng được; tài liệu vẫn xem được.'

  return (
    <aside
      className={`app-sidebar${open ? ' app-sidebar--open' : ''}`}
      aria-label="Điều hướng chính"
    >
      <div className="app-sidebar__brand">
        <Link to="/dashboard" className="app-sidebar__logo" onClick={onNavigate}>
          <span className="app-sidebar__mark" aria-hidden="true">E</span>
          <span className="app-sidebar__name">
            <strong>EAKWP</strong>
            <span>Tri thức doanh nghiệp</span>
          </span>
        </Link>
        <button
          type="button"
          className="app-sidebar__close"
          onClick={onClose}
          aria-label="Đóng thanh điều hướng"
        >
          <CloseOutlined />
        </button>
      </div>

      <nav className="app-sidebar__nav">
        {GROUPS.map((group) => {
          const items = group.keys
            .map((key) => visible.find((item) => item.key === key))
            .filter((item): item is RailItem => item !== undefined)
          if (items.length === 0) return null
          return (
            <section key={group.title} className="app-sidebar__group">
              <h2 className="app-sidebar__label">{group.title}</h2>
              {items.map((item) => {
                const isActive = active?.key === item.key
                const count = countFor(item)
                return (
                  <Link
                    key={item.key}
                    to={item.to}
                    className={`app-sidebar__item${isActive ? ' app-sidebar__item--active' : ''}`}
                    aria-current={isActive ? 'page' : undefined}
                    onClick={onNavigate}
                  >
                    <span className="app-sidebar__icon" aria-hidden="true">
                      {item.icon}
                    </span>
                    <span className="app-sidebar__text">{item.label}</span>
                    {alertFor(item) ? (
                      <Tooltip title={`${counts.failedDocuments} tài liệu nạp lỗi`} placement="right">
                        <span className="app-sidebar__alert">{counts.failedDocuments} lỗi</span>
                      </Tooltip>
                    ) : count !== undefined ? (
                      <span className="app-sidebar__count">{count}</span>
                    ) : null}
                  </Link>
                )
              })}
            </section>
          )
        })}
      </nav>

      <Tooltip title={statusDetail} placement="right">
        <div className={`app-sidebar__status app-sidebar__status--${status.tone}`} role="status">
          <span className="app-sidebar__dot" aria-hidden="true" />
          <span>{status.text}</span>
        </div>
      </Tooltip>

      {/* Who is signed in, and sign-out as a plain button (no menu to open). */}
      {session ? (
        <div className="app-sidebar__account">
          <span className="app-sidebar__avatar" aria-hidden="true">
            {initials(session.fullName)}
          </span>
          <span className="app-sidebar__who">
            <strong title={session.email}>{session.fullName}</strong>
            <span>{ROLE_LABELS[session.role]}</span>
          </span>
          <Tooltip title="Đăng xuất" placement="right">
            <button
              type="button"
              className="app-sidebar__logout"
              aria-label="Đăng xuất"
              onClick={() => {
                logout()
                navigate('/login', { replace: true })
              }}
            >
              <LogoutOutlined />
            </button>
          </Tooltip>
        </div>
      ) : null}
    </aside>
  )
}
