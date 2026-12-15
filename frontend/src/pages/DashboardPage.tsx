import { useState } from 'react'
import {
  ArrowRightOutlined,
  CheckSquareOutlined,
  ClockCircleOutlined,
  CustomerServiceOutlined,
  DatabaseOutlined,
  ExclamationCircleOutlined,
  FileTextOutlined,
  MessageOutlined,
  ProfileOutlined,
} from '@ant-design/icons'
import { useQuery } from '@tanstack/react-query'
import { Button, Input, Skeleton, Tag } from 'antd'
import { Link, useNavigate } from 'react-router-dom'
import { documentsApi } from '@/api/documents'
import { leaveApi } from '@/api/leave'
import { ticketsApi } from '@/api/tickets'
import { usersApi } from '@/api/users'
import { tasksApi } from '@/api/work'
import { useAuth } from '@/auth/AuthContext'
import { KpiCard } from '@/components/ui/KpiCard'
import { PageHeader } from '@/components/ui/PageHeader'
import { Panel } from '@/components/ui/Panel'
import { ErrorState } from '@/components/ui/States'
import { DocumentStateTag } from '@/components/ui/Tags'
import { documentState } from '@/lib/documentState'
import { CHAT_SUGGESTIONS } from '@/components/layout/navConfig'
import { DOCUMENT_CATEGORIES, ROLE_LABELS, TICKET_PRIORITY_LABELS } from '@/lib/constants'
import { formatDate, formatRelative } from '@/lib/dates'
import { usePageTitle } from '@/lib/usePageTitle'
import { canReviewDocuments } from '@/lib/permissions'
import type { Ticket } from '@/api/types'

const ACTIVE_TICKET_STATUSES: Ticket['status'][] = ['OPEN', 'REOPENED', 'IN_PROGRESS']
export function DashboardPage() {
  usePageTitle('Tổng quan')
  const { session } = useAuth()
  const navigate = useNavigate()
  const [quickQuestion, setQuickQuestion] = useState('')

  const role = session?.role ?? 'EMPLOYEE'
  const isEmployeeLike = role === 'EMPLOYEE' || role === 'MANAGER'

  const documentsQuery = useQuery({
    queryKey: ['documents'],
    queryFn: () => documentsApi.list({}),
  })
  const leaveQuery = useQuery({
    queryKey: ['leave', 'mine'],
    queryFn: leaveApi.mine,
    enabled: isEmployeeLike,
  })
  const balanceQuery = useQuery({
    queryKey: ['leave', 'balance'],
    queryFn: leaveApi.balance,
    enabled: isEmployeeLike,
  })
  const pendingApprovalsQuery = useQuery({
    queryKey: ['leave', 'pending', 'dashboard'],
    queryFn: () => leaveApi.page({ status: ['PENDING'], size: 4 }),
    enabled: role === 'MANAGER',
  })
  const myTicketsQuery = useQuery({
    queryKey: ['tickets', 'mine'],
    queryFn: ticketsApi.mine,
    enabled: role !== 'ADMIN',
  })
  const queueQuery = useQuery({
    queryKey: ['tickets', 'queue', 'dashboard'],
    queryFn: () => ticketsApi.page({ status: ['OPEN', 'REOPENED'], size: 4 }),
    enabled: role === 'IT_SUPPORT',
  })
  // Assigned work, nearest due date first, and the team's results waiting to be accepted.
  const workTasksQuery = useQuery({
    queryKey: ['work', 'tasks', 'mine', 'dashboard'],
    queryFn: () => tasksApi.list({ mine: true, status: ['TODO', 'IN_PROGRESS'], size: 3 }),
    enabled: role !== 'ADMIN',
  })
  const toAcceptQuery = useQuery({
    queryKey: ['work', 'tasks', 'team', 'dashboard'],
    queryFn: () => tasksApi.list({ status: ['SUBMITTED'], size: 3 }),
    enabled: role === 'MANAGER',
  })
  const queueCountsQuery = useQuery({
    queryKey: ['tickets', 'counts'],
    queryFn: ticketsApi.counts,
    enabled: role === 'IT_SUPPORT',
  })
  const usersQuery = useQuery({
    queryKey: ['users', 'counts'],
    queryFn: usersApi.counts,
    enabled: role === 'ADMIN',
  })

  const documents = documentsQuery.data?.items ?? []
  // "Đã nạp" means approved and in the AI stores; a chunked version waiting for review is not.
  const ingested = documents.filter((document) => documentState(document) === 'READY').length
  const reviewsQuery = useQuery({
    queryKey: ['document-reviews'],
    queryFn: () => documentsApi.pendingReviews(),
    enabled: canReviewDocuments(role),
  })
  const pendingReviews = reviewsQuery.data ?? []
  // A manager's own uploads: they wait for an administrator's review (ADR 0013).
  const ownedDocuments = documents.filter(
    (document) => document.governance?.ownerEmail?.toLowerCase() === session?.email.toLowerCase(),
  )
  const ownedWaiting = ownedDocuments.filter((document) => documentState(document) === 'PENDING_REVIEW').length
  const failed = documents.filter(
    (document) => document.currentVersion.status === 'FAILED',
  ).length
  const processing = documents.filter(
    (document) => document.currentVersion.status === 'PROCESSING',
  ).length
  const myLeave = leaveQuery.data ?? []
  const pendingMine = myLeave.filter((item) => item.status === 'PENDING').length
  const myTickets = myTicketsQuery.data ?? []
  const mineOpen = myTickets.filter((item) =>
    ACTIVE_TICKET_STATUSES.includes(item.status),
  ).length
  const pendingApprovals = pendingApprovalsQuery.data?.totalElements ?? 0

  // A category keeps its colour whichever others are empty: the slot follows
  // its place in DOCUMENT_CATEGORIES, not its rank in the list shown.
  const categories = DOCUMENT_CATEGORIES.map((category, slot) => ({
    category,
    slot: (slot % 8) + 1,
    count: documents.filter((document) => document.category === category).length,
  })).filter((item) => item.count > 0)
  const maxCategory = Math.max(1, ...categories.map((item) => item.count))

  const recentDocuments = [...documents]
    .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt))
    .slice(0, 5)

  const prepareLeaves = pendingApprovalsQuery.data?.content ?? []
  const reviewTasks = pendingReviews.slice(0, 3).map((item) => ({
    key: `review-${item.versionId}`,
    icon: <ClockCircleOutlined />,
    title: item.title,
    meta: `v${item.versionNumber} · Chờ duyệt · ${item.uploadedBy}`,
    to: '/documents/reviews',
  }))
  const itTasks = queueQuery.data?.content ?? []
  const adminTasks = documents
    .filter((document) =>
      ['FAILED', 'PROCESSING'].includes(document.currentVersion.status),
    )
    .slice(0, 4)
  const employeeTasks = [
    ...myLeave
      .filter((item) => item.status === 'PENDING')
      .slice(0, 2)
      .map((item) => ({
        key: `leave-${item.id}`,
        icon: <ClockCircleOutlined />,
        title: `Đơn nghỉ ${formatDate(item.startDate)} – ${formatDate(item.endDate)}`,
        meta: `${item.totalDays} ngày · Chờ duyệt`,
        to: '/leave?tab=mine',
      })),
    ...myTickets
      .filter((item) => ACTIVE_TICKET_STATUSES.includes(item.status))
      .slice(0, 2)
      .map((item) => ({
        key: `ticket-${item.id}`,
        icon: <CustomerServiceOutlined />,
        title: item.title,
        meta: `${item.ticketCode} · ${item.status === 'IN_PROGRESS' ? 'Đang xử lý' : 'Mới'}`,
        to: '/tickets',
      })),
  ]

  const kpis =
    role === 'ADMIN'
      ? [
          {
            label: 'Tài liệu đã nạp',
            value: ingested,
            hint: `${documents.length} tài liệu trong kho`,
          },
          {
            label: 'Tài liệu chờ duyệt',
            value: pendingReviews.length,
            hint: 'Trợ lý AI chưa dùng',
          },
          {
            label: 'Tài liệu nạp lỗi',
            value: failed,
            hint: processing ? `${processing} phiên bản đang xử lý` : 'Cần kiểm tra pipeline',
          },
          {
            label: 'Người dùng hoạt động',
            value: usersQuery.data?.active ?? 0,
            hint: `${usersQuery.data?.total ?? 0} tài khoản`,
          },
        ]
      : role === 'MANAGER'
        ? [
            {
              label: 'Đơn chờ duyệt',
              value: pendingApprovals,
              hint: 'Cần quản lý xử lý',
            },
            {
              label: 'Ngày phép còn lại',
              value: balanceQuery.data?.remaining ?? '—',
              hint: balanceQuery.data
                ? `Đã dùng ${balanceQuery.data.used}/${balanceQuery.data.total} ngày`
                : 'Đang tải số dư',
            },
            {
              label: 'Tài liệu tôi phụ trách',
              value: ownedDocuments.length,
              hint: ownedWaiting ? `${ownedWaiting} bản chờ quản trị viên duyệt` : 'Tải lên ở mục Tải tài liệu lên',
            },
            {
              label: 'Ticket đang mở',
              value: mineOpen,
              hint: 'Yêu cầu của tôi',
            },
          ]
        : role === 'IT_SUPPORT'
          ? [
              {
                label: 'Ticket cần xử lý',
                value: queueCountsQuery.data?.toAssign ?? 0,
                hint: 'Mới hoặc mở lại',
              },
              {
                label: 'Đang xử lý của tôi',
                value: queueCountsQuery.data?.mine ?? 0,
                hint: 'Được gán cho bạn',
              },
              {
                label: 'Đã xử lý',
                value: queueCountsQuery.data?.done ?? 0,
                hint: 'Chờ đóng hoặc đã đóng',
              },
              {
                label: 'Tài liệu đã nạp',
                value: ingested,
                hint: `${documents.length} tài liệu trong kho`,
              },
            ]
          : [
              {
                label: 'Ngày phép còn lại',
                value: balanceQuery.data?.remaining ?? '—',
                hint: balanceQuery.data
                  ? `Đã dùng ${balanceQuery.data.used}/${balanceQuery.data.total} ngày`
                  : 'Đang tải số dư',
              },
              {
                label: 'Đơn nghỉ chờ duyệt',
                value: pendingMine,
                hint: 'Đơn của tôi',
              },
              {
                label: 'Ticket đang mở',
                value: mineOpen,
                hint: 'Yêu cầu IT của tôi',
              },
              {
                label: 'Tài liệu đã nạp',
                value: ingested,
                hint: `${documents.length} tài liệu trong kho`,
              },
            ]

  const workTasks = [
    ...(toAcceptQuery.data?.content ?? []).map((item) => ({
      key: `accept-${item.id}`,
      icon: <CheckSquareOutlined />,
      title: `Nghiệm thu: ${item.title}`,
      meta: `${item.assignee.fullName} · Hạn ${formatDate(item.dueDate)}`,
      to: '/work/team',
    })),
    ...(workTasksQuery.data?.content ?? []).map((item) => ({
      key: `task-${item.id}`,
      icon: <ProfileOutlined />,
      title: item.title,
      meta: `Hạn ${formatDate(item.dueDate)}${item.overdue ? ', đã quá hạn' : ''} · ${item.progress}%`,
      to: '/work/tasks',
    })),
  ]
  const roleTasks =
    role === 'MANAGER'
      ? [
          ...prepareLeaves.map((item) => ({
            key: item.id,
            icon: <CheckSquareOutlined />,
            title: `${item.employeeName} · ${formatDate(item.startDate)} – ${formatDate(item.endDate)}`,
            meta: `${item.totalDays} ngày · ${item.reason}`,
            to: '/approvals',
          })),
        ].slice(0, 5)
      : role === 'IT_SUPPORT'
        ? itTasks.map((item) => ({
            key: item.id,
            icon: <CustomerServiceOutlined />,
            title: item.title,
            meta: `${item.ticketCode} · ${TICKET_PRIORITY_LABELS[item.priority]}`,
            to: '/tickets/queue',
          }))
        : role === 'ADMIN'
          ? [...reviewTasks, ...adminTasks.map((item) => ({
              key: item.id,
              icon:
                item.currentVersion.status === 'FAILED' ? (
                  <ExclamationCircleOutlined />
                ) : (
                  <ClockCircleOutlined />
                ),
              title: item.title,
              meta: `${item.documentCode} · ${
                item.currentVersion.status === 'FAILED' ? 'Nạp lỗi' : 'Đang xử lý'
              }`,
              to: `/documents/${item.id}`,
            }))].slice(0, 5)
          : employeeTasks
  const tasks = [...workTasks, ...roleTasks].slice(0, 6)

  return (
    <div>
      <PageHeader
        title={`Chào ${session?.fullName?.split(' ').slice(-1)[0] ?? 'bạn'}`}
        description={`${ROLE_LABELS[role]} · những việc đang chờ bạn hôm nay.`}
      />

      {documentsQuery.isError ? (
        <ErrorState
          message="Không tải được dữ liệu tổng quan."
          onRetry={() => documentsQuery.refetch()}
        />
      ) : documentsQuery.isLoading ? (
        <Skeleton active paragraph={{ rows: 8 }} />
      ) : (
        <>
          <div className="kpi-grid">
            {kpis.map((kpi) => (
              <KpiCard
                key={kpi.label}
                label={kpi.label}
                value={kpi.value}
                hint={kpi.hint}
              />
            ))}
          </div>

          <div className="dashboard-grid">
            <div className="stack">
              <Panel
                title="Việc cần xử lý"
                extra={
                  <Link to={role === 'MANAGER' ? '/approvals' : role === 'IT_SUPPORT' ? '/tickets/queue' : role === 'ADMIN' ? '/documents' : '/leave?tab=mine'}>
                    Xem tất cả <ArrowRightOutlined />
                  </Link>
                }
                flush
              >
                {tasks.length > 0 ? (
                  <div className="list">
                    {tasks.map((task) => (
                      <Link key={task.key} to={task.to} className="list-row">
                        <span className="list-row__icon">{task.icon}</span>
                        <span className="list-row__body">
                          <span className="list-row__title">{task.title}</span>
                          <span className="list-row__meta">{task.meta}</span>
                        </span>
                        <ArrowRightOutlined className="list-row__arrow" />
                      </Link>
                    ))}
                  </div>
                ) : (
                  <div className="panel-empty">Không có việc cần xử lý. Bạn đã hoàn tất hàng đợi.</div>
                )}
              </Panel>

              <Panel
                title="Tài liệu cập nhật gần đây"
                extra={
                  <Link to="/documents">
                    Kho tài liệu <ArrowRightOutlined />
                  </Link>
                }
                flush
              >
                {recentDocuments.length > 0 ? (
                  <div className="list">
                    {recentDocuments.map((document) => (
                      <Link
                        key={document.id}
                        to={`/documents/${document.id}`}
                        className="list-row"
                      >
                        <span className="list-row__icon">
                          <FileTextOutlined />
                        </span>
                        <span className="list-row__body">
                          <span className="list-row__title">{document.title}</span>
                          <span className="list-row__meta">
                            {document.documentCode} · {document.category} ·{' '}
                            {formatRelative(document.updatedAt)}
                          </span>
                        </span>
                        <DocumentStateTag state={documentState(document)} />
                      </Link>
                    ))}
                  </div>
                ) : (
                  <div className="panel-empty">Kho tài liệu đang trống.</div>
                )}
              </Panel>
            </div>

            <div className="stack">
              <Panel title="Hỏi nhanh trợ lý AI">
                <p className="muted text-sm" style={{ marginTop: 0 }}>
                  Câu trả lời sẽ kèm trích dẫn tới tài liệu nội bộ.
                </p>
                <Input.TextArea
                  placeholder="Ví dụ: Thỏa ước lao động tập thể có hiệu lực bao lâu?"
                  autoSize={{ minRows: 2, maxRows: 4 }}
                  value={quickQuestion}
                  onChange={(event) => setQuickQuestion(event.target.value)}
                  aria-label="Câu hỏi nhanh"
                />
                <Button
                  type="primary"
                  block
                  className="mt-8"
                  icon={<MessageOutlined />}
                  // Never greyed out: with an empty box it simply opens the assistant.
                  onClick={() =>
                    navigate(
                      quickQuestion.trim()
                        ? `/chat?q=${encodeURIComponent(quickQuestion.trim())}`
                        : '/chat',
                    )
                  }
                >
                  Hỏi trợ lý
                </Button>
                <div className="quick-suggestions">
                  {CHAT_SUGGESTIONS.slice(0, 3).map((suggestion) => (
                    <button
                      key={suggestion.label}
                      type="button"
                      className="quick-suggestion"
                      onClick={() =>
                        navigate(`/chat?q=${encodeURIComponent(suggestion.question)}`)
                      }
                    >
                      {suggestion.label}
                    </button>
                  ))}
                </div>
              </Panel>

              <Panel title="Danh mục tài liệu" extra={<Tag icon={<DatabaseOutlined />}>{documents.length}</Tag>}>
                <div className="bar-list">
                  {categories.map((item) => (
                    <Link
                      key={item.category}
                      to={`/documents?category=${encodeURIComponent(item.category)}`}
                      className="bar-row"
                    >
                      <span className="bar-row__label">
                        <span
                          className="chart-swatch"
                          style={{ background: `var(--chart-cat-${item.slot})` }}
                          aria-hidden
                        />
                        {item.category}
                      </span>
                      <span className="bar-row__track">
                        <span
                          className="bar-row__fill"
                          style={{
                            width: `${(item.count / maxCategory) * 100}%`,
                            background: `var(--chart-cat-${item.slot})`,
                          }}
                        />
                      </span>
                      <span className="bar-row__value">{item.count}</span>
                    </Link>
                  ))}
                </div>
              </Panel>

            </div>
          </div>
        </>
      )}
    </div>
  )
}
