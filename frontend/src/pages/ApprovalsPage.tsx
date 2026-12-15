import { useState } from 'react'
import {
  CheckOutlined,
  CloseOutlined,
  FileTextOutlined,
  InboxOutlined,
} from '@ant-design/icons'
import {
  Alert,
  App as AntApp,
  Badge,
  Button,
  Form,
  Input,
  Modal,
  Table,
  Tabs,
  Tag,
} from 'antd'
import type { TableProps } from 'antd'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { leaveApi } from '@/api/leave'
import type { LeaveRequest } from '@/api/types'
import { HolidayCalendar } from '@/components/leave/HolidayCalendar'
import { KpiCard } from '@/components/ui/KpiCard'
import { DecisionTimeline } from '@/components/workflow/DecisionTimeline'
import { DepartmentSelect } from '@/components/ui/DepartmentSelect'
import { PageHeader } from '@/components/ui/PageHeader'
import { useAuth } from '@/auth/AuthContext'
import { EmptyState, ErrorState } from '@/components/ui/States'
import { StatusTag } from '@/components/ui/Tags'
import { formatDate, formatDateTime } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { may } from '@/lib/permissions'
import { usePageTitle } from '@/lib/usePageTitle'

const PAGE_SIZE = 10

type DecisionMode = 'approve' | 'reject'

interface DecisionFormValues {
  comment: string
}

export function ApprovalsPage() {
  const { session } = useAuth()
  usePageTitle('Phê duyệt')
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const [form] = Form.useForm<DecisionFormValues>()
  const [decision, setDecision] = useState<{
    request: LeaveRequest
    mode: DecisionMode
  } | null>(null)

  const [departmentId, setDepartmentId] = useState<string>()
  const [pendingPage, setPendingPage] = useState(1)
  const [historyPage, setHistoryPage] = useState(1)
  const countsQuery = useQuery({ queryKey: ['leave', 'counts'], queryFn: leaveApi.counts })
  const pendingQuery = useQuery({
    queryKey: ['leave', 'pending', departmentId, pendingPage],
    queryFn: () => leaveApi.page({ status: ['PENDING'], departmentId, page: pendingPage - 1, size: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  })
  const historyQuery = useQuery({
    queryKey: ['leave', 'decided', departmentId, historyPage],
    queryFn: () =>
      leaveApi.page({
        status: ['APPROVED', 'REJECTED', 'CANCELLED'],
        departmentId,
        page: historyPage - 1,
        size: PAGE_SIZE,
        sort: 'decidedAt,desc',
      }),
    placeholderData: keepPreviousData,
  })

  const decisionMutation = useMutation({
    mutationFn: ({
      request,
      mode,
      comment,
    }: {
      request: LeaveRequest
      mode: DecisionMode
      comment: string
    }) =>
      mode === 'approve'
        ? leaveApi.approve(request.id, comment)
        : leaveApi.reject(request.id, comment),
    onSuccess: (updated, variables) => {
      message.success(
        variables.mode === 'approve'
          ? `Đã duyệt đơn của ${updated.employeeName}.`
          : `Đã từ chối đơn của ${updated.employeeName}.`,
      )
      setDecision(null)
      form.resetFields()
      void queryClient.invalidateQueries({ queryKey: ['leave'] })
      void queryClient.invalidateQueries({ queryKey: ['notifications'] })
    },
    onError: (error) => {
      message.error(error.message)
      void queryClient.invalidateQueries({ queryKey: ['leave'] })
    },
  })

  const counts = countsQuery.data
  const pending = pendingQuery.data?.content ?? []
  const history = historyQuery.data?.content ?? []
  const historyTotal = historyQuery.data?.totalElements ?? 0

  const openDecision = (request: LeaveRequest, mode: DecisionMode) => {
    setDecision({ request, mode })
    form.setFieldsValue({ comment: '' })
  }

  const closeDecision = () => {
    if (decisionMutation.isPending) return
    setDecision(null)
    form.resetFields()
  }

  const submitDecision = (values: DecisionFormValues) => {
    if (!decision) return
    decisionMutation.mutate({
      request: decision.request,
      mode: decision.mode,
      comment: values.comment?.trim() ?? '',
    })
  }

  const pendingColumns: TableProps<LeaveRequest>['columns'] = [
    {
      title: 'Nhân viên',
      dataIndex: 'employeeName',
      key: 'employeeName',
      width: 180,
      render: (value: string) => <span style={{ fontWeight: 500 }}>{value}</span>,
    },
    {
      title: 'Thời gian nghỉ',
      key: 'dates',
      width: 210,
      render: (_, leave) => (
        <div className="table-title-cell">
          <span className="table-title">
            {formatDate(leave.startDate)} – {formatDate(leave.endDate)}
          </span>
          <span className="table-sub">
            {formatNumber(leave.totalDays)} ngày làm việc
            {leave.unpaidDays ? (
              <Tag color="orange" style={{ marginLeft: 6 }}>
                {formatNumber(leave.unpaidDays)} ngày không lương
              </Tag>
            ) : null}
          </span>
        </div>
      ),
    },
    {
      title: 'Lý do',
      dataIndex: 'reason',
      key: 'reason',
      ellipsis: true,
    },
    {
      title: 'Gửi lúc',
      dataIndex: 'createdAt',
      key: 'createdAt',
      width: 160,
      render: (value: string) => formatDateTime(value),
    },
    {
      title: '',
      key: 'actions',
      width: 190,
      align: 'right',
      render: (_, leave) => (
        <div className="row" style={{ justifyContent: 'flex-end', gap: 6 }}>
          <Button
            size="small"
            type="primary"
            ghost
            icon={<CheckOutlined />}
            onClick={() => openDecision(leave, 'approve')}
          >
            Duyệt
          </Button>
          <Button
            size="small"
            danger
            icon={<CloseOutlined />}
            onClick={() => openDecision(leave, 'reject')}
          >
            Từ chối
          </Button>
        </div>
      ),
    },
  ]

  const historyColumns: TableProps<LeaveRequest>['columns'] = [
    {
      title: 'Nhân viên',
      dataIndex: 'employeeName',
      key: 'employeeName',
      width: 170,
    },
    {
      title: 'Thời gian nghỉ',
      key: 'dates',
      width: 210,
      render: (_, leave) =>
        `${formatDate(leave.startDate)} – ${formatDate(leave.endDate)} (${leave.totalDays} ngày)`,
    },
    {
      title: 'Trạng thái',
      key: 'status',
      width: 130,
      render: (_, leave) => <StatusTag status={leave.status} />,
    },
    {
      title: 'Người xử lý',
      dataIndex: 'approverName',
      key: 'approverName',
      width: 160,
      render: (value: string | undefined) => value ?? '—',
    },
    {
      title: 'Thời điểm xử lý',
      dataIndex: 'decidedAt',
      key: 'decidedAt',
      width: 160,
      render: (value: string | undefined) => (value ? formatDateTime(value) : '—'),
    },
    {
      title: 'Ghi chú',
      dataIndex: 'comment',
      key: 'comment',
      ellipsis: true,
      render: (value: string | undefined) => value || '—',
    },
  ]

  return (
    <div>
      <PageHeader
        title="Phê duyệt nghỉ phép"
        description={
          session?.role === 'ADMIN'
            ? 'Mọi đơn nghỉ phép; bạn là người duyệt của nhân viên chưa có quản lý trực tiếp (hoặc quản lý đã bị khóa). Đơn đã xử lý được lưu trong lịch sử.'
            : 'Đơn nghỉ phép của nhân viên do bạn quản lý trực tiếp. Đơn đã xử lý được lưu trong lịch sử.'
        }
        actions={
          <Tag icon={<InboxOutlined />} color={counts?.pending ? 'gold' : 'default'}>
            {counts?.pending ?? 0} đơn đang chờ
          </Tag>
        }
      />

      <div className="kpi-grid">
        <KpiCard label="Chờ duyệt" value={counts?.pending ?? '—'} hint="Cần xử lý" />
        <KpiCard label="Ngày nghỉ chờ duyệt" value={counts ? formatNumber(counts.pendingDays) : '—'} hint="Tổng ngày yêu cầu" />
        <KpiCard label="Đã duyệt" value={counts?.approved ?? '—'} hint="Tất cả thời gian" />
        <KpiCard label="Từ chối" value={counts?.rejected ?? '—'} hint="Tất cả thời gian" />
      </div>

      {pendingQuery.isError || historyQuery.isError ? (
        <ErrorState
          message="Không tải được danh sách đơn nghỉ."
          onRetry={() => {
            void pendingQuery.refetch()
            void historyQuery.refetch()
          }}
        />
      ) : (
        <Tabs
          tabBarExtraContent={
            <DepartmentSelect
              value={departmentId}
              onChange={(next) => {
                setDepartmentId(next)
                setPendingPage(1)
                setHistoryPage(1)
              }}
            />
          }
          items={[
            {
              key: 'pending',
              label: (
                <span>
                  Chờ duyệt{' '}
                  <Badge
                    count={counts?.pending ?? 0}
                    size="small"
                    style={{ backgroundColor: 'var(--brand-700)' }}
                  />
                </span>
              ),
              children:
                pending.length > 0 ? (
                  <div className="table-card">
                    <Table<LeaveRequest>
                      rowKey="id"
                      columns={pendingColumns}
                      dataSource={pending}
                      loading={pendingQuery.isLoading}
                      pagination={{
                        current: pendingPage,
                        pageSize: PAGE_SIZE,
                        total: pendingQuery.data?.totalElements ?? 0,
                        onChange: setPendingPage,
                        showSizeChanger: false,
                        hideOnSinglePage: true,
                      }}
                      scroll={{ x: 920 }}
                      expandable={{
                        expandedRowRender: (leave) => (
                          <div className="approval-reason">
                            <FileTextOutlined /> {leave.reason}
                          </div>
                        ),
                      }}
                    />
                  </div>
                ) : (
                  <EmptyState
                    title="Không có đơn chờ duyệt"
                    description="Mọi đơn nghỉ phép của đội ngũ đã được xử lý."
                  />
                ),
            },
            {
              key: 'history',
              label: `Lịch sử (${historyTotal})`,
              children:
                history.length > 0 ? (
                  <div className="table-card">
                    <Table<LeaveRequest>
                      rowKey="id"
                      columns={historyColumns}
                      dataSource={history}
                      expandable={{
                        expandedRowRender: (leave) => (
                          <DecisionTimeline
                            queryKey={['leave-history', leave.id]}
                            load={() => leaveApi.history(leave.id)}
                          />
                        ),
                      }}
                      loading={historyQuery.isLoading}
                      pagination={{
                        current: historyPage,
                        pageSize: PAGE_SIZE,
                        total: historyTotal,
                        onChange: setHistoryPage,
                        showSizeChanger: false,
                        hideOnSinglePage: true,
                      }}
                      scroll={{ x: 960 }}
                    />
                  </div>
                ) : (
                  <EmptyState
                    title="Chưa có lịch sử xử lý"
                    description="Các đơn đã duyệt hoặc từ chối sẽ xuất hiện tại đây."
                  />
                ),
            },
            {
              key: 'holidays',
              label: 'Lịch nghỉ lễ',
              children: <HolidayCalendar editable={may(session?.role, 'manageHolidays')} />,
            },
          ]}
        />
      )}

      <Modal
        title={
          decision?.mode === 'approve' ? 'Duyệt đơn nghỉ phép' : 'Từ chối đơn nghỉ phép'
        }
        open={decision !== null}
        onCancel={closeDecision}
        okText={decision?.mode === 'approve' ? 'Duyệt đơn' : 'Từ chối'}
        cancelText="Hủy"
        okButtonProps={{ danger: decision?.mode === 'reject' }}
        confirmLoading={decisionMutation.isPending}
        onOk={() => form.submit()}
        destroyOnHidden
      >
        {decision ? (
          <>
            <div className="detail-list" style={{ marginBottom: 16 }}>
              <div className="detail-row">
                <span className="detail-row__label">Nhân viên</span>
                <span className="detail-row__value">{decision.request.employeeName}</span>
              </div>
              <div className="detail-row">
                <span className="detail-row__label">Thời gian</span>
                <span className="detail-row__value">
                  {formatDate(decision.request.startDate)} –{' '}
                  {formatDate(decision.request.endDate)} ({decision.request.totalDays}{' '}
                  ngày)
                </span>
              </div>
              <div className="detail-row">
                <span className="detail-row__label">Lý do</span>
                <span className="detail-row__value">{decision.request.reason}</span>
              </div>
            </div>
            {decision.request.unpaidDays ? (
              <Alert
                type="warning"
                showIcon
                style={{ marginBottom: 16 }}
                title={`Đơn vượt phép năm: ${formatNumber(decision.request.unpaidDays)} ngày tính nghỉ không lương`}
                description="Nhân viên đã xác nhận đồng ý nghỉ không lương cho phần vượt phép."
              />
            ) : null}
            <PastLeaves request={decision.request} />
            <Form
              form={form}
              layout="vertical"
              requiredMark={false}
              onFinish={submitDecision}
            >
              <Form.Item
                label="Ghi chú xử lý"
                name="comment"
                rules={
                  decision.mode === 'reject'
                    ? [
                        { required: true, message: 'Vui lòng nêu lý do từ chối.' },
                        { min: 5, message: 'Ghi chú tối thiểu 5 ký tự.' },
                      ]
                    : [{ max: 500, message: 'Ghi chú tối đa 500 ký tự.' }]
                }
              >
                <Input.TextArea
                  rows={3}
                  maxLength={500}
                  showCount
                  placeholder={
                    decision.mode === 'approve'
                      ? 'Ghi chú thêm (không bắt buộc)'
                      : 'Nêu rõ lý do từ chối để nhân viên điều chỉnh'
                  }
                />
              </Form.Item>
            </Form>
          </>
        ) : null}
      </Modal>
    </div>
  )
}

/** The employee's earlier requests, so the manager decides with the whole picture. */
function PastLeaves({ request }: { request: LeaveRequest }) {
  const query = useQuery({
    queryKey: ['leave', 'employee', request.userId],
    queryFn: () => leaveApi.page({ userId: request.userId, size: 100 }),
  })
  const requests = query.data?.content ?? []
  const earlier = requests.filter((leave) => leave.id !== request.id).slice(0, 5)
  const approvedDays = requests
    .filter((leave) => leave.status === 'APPROVED')
    .reduce((total, leave) => total + leave.totalDays, 0)

  return (
    <div style={{ marginBottom: 16 }}>
      <div className="detail-row__label" style={{ marginBottom: 6 }}>
        Các đơn trước của {request.employeeName}
        {query.data ? ` · đã được duyệt ${formatNumber(approvedDays)} ngày` : ''}
      </div>
      {query.isLoading ? (
        <span className="table-sub">Đang tải…</span>
      ) : earlier.length === 0 ? (
        <span className="table-sub">Chưa có đơn nào khác.</span>
      ) : (
        <div className="detail-list">
          {earlier.map((leave) => (
            <div className="detail-row" key={leave.id}>
              <span className="detail-row__label">
                {formatDate(leave.startDate)} – {formatDate(leave.endDate)}
              </span>
              <span className="detail-row__value">
                {formatNumber(leave.totalDays)} ngày · <StatusTag status={leave.status} />
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
