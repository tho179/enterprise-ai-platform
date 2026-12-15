import { useState } from 'react'
import {
  CalendarOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  FileTextOutlined,
  StopOutlined,
} from '@ant-design/icons'
import {
  Alert,
  App as AntApp,
  Button,
  Form,
  Input,
  Popconfirm,
  Progress,
  Table,
  Tabs,
  Tag,
  Tooltip,
} from 'antd'
import type { TableProps } from 'antd'
import dayjs from 'dayjs'
import type { Dayjs } from 'dayjs'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { holidaysApi } from '@/api/holidays'
import { leaveApi } from '@/api/leave'
import type { LeaveRequest, LeaveStatus } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { HolidayCalendar } from '@/components/leave/HolidayCalendar'
import { KpiCard } from '@/components/ui/KpiCard'
import { ChoiceButtons } from '@/components/ui/ChoiceButtons'
import { PageHeader } from '@/components/ui/PageHeader'
import { Panel } from '@/components/ui/Panel'
import { EmptyState, ErrorState } from '@/components/ui/States'
import { StatusTag } from '@/components/ui/Tags'
import { StableRangePicker } from '@/components/ui/StablePicker'
import { STATUS_LABELS } from '@/lib/constants'
import { countWorkingDays, formatDate, formatDateTime, rangesOverlap, todayIso } from '@/lib/dates'
import { normalizeError } from '@/api/errors'
import { formatNumber } from '@/lib/format'
import { usePageTitle } from '@/lib/usePageTitle'

interface LeaveFormValues {
  range: [Dayjs, Dayjs]
  reason: string
}

const LEAVE_STATUSES: LeaveStatus[] = ['PENDING', 'APPROVED', 'REJECTED', 'CANCELLED']

export function LeavePage() {
  usePageTitle('Nghỉ phép')
  const { session } = useAuth()
  const { message, modal } = AntApp.useApp()
  const queryClient = useQueryClient()
  const [searchParams, setSearchParams] = useSearchParams()
  const [form] = Form.useForm<LeaveFormValues>()
  const [statusFilter, setStatusFilter] = useState<string>('')
  const tabParam = searchParams.get('tab') ?? 'mine'
  const activeTab = tabParam === 'new' || tabParam === 'holidays' ? tabParam : 'mine'
  const watchedRange = Form.useWatch('range', form) as
    | [Dayjs, Dayjs]
    | undefined

  const balanceQuery = useQuery({
    queryKey: ['leave', 'balance'],
    queryFn: leaveApi.balance,
  })
  const leavesQuery = useQuery({
    queryKey: ['leave', 'mine'],
    queryFn: leaveApi.mine,
    enabled: session !== null,
  })

  const leaves = leavesQuery.data ?? []
  const filteredLeaves = leaves.filter(
    (leave) => !statusFilter || leave.status === statusFilter,
  )
  const pendingLeaves = leaves.filter((leave) => leave.status === 'PENDING')
  const approvedDays = leaves
    .filter((leave) => leave.status === 'APPROVED')
    .reduce((total, leave) => total + leave.totalDays, 0)

  // A request stays within one year, so that year's holidays are enough.
  const holidayYear = watchedRange?.[0]?.year() ?? dayjs().year()
  const holidaysQuery = useQuery({
    queryKey: ['holidays', holidayYear],
    queryFn: () => holidaysApi.list(holidayYear),
  })
  const holidays = (holidaysQuery.data ?? []).map((holiday) => holiday.day)
  const requestedDays = watchedRange
    ? countWorkingDays(
        watchedRange[0].format('YYYY-MM-DD'),
        watchedRange[1].format('YYYY-MM-DD'),
        holidays,
      )
    : 0

  const refreshLeaveQueries = () => {
    void queryClient.invalidateQueries({ queryKey: ['leave'] })
    void queryClient.invalidateQueries({ queryKey: ['notifications'] })
  }

  const createMutation = useMutation({
    mutationFn: leaveApi.create,
    onSuccess: (created) => {
      message.success(
        created.unpaidDays
          ? `Đã gửi đơn nghỉ ${created.totalDays} ngày (${created.unpaidDays} ngày không lương), đang chờ quản lý duyệt.`
          : `Đã gửi đơn nghỉ ${created.totalDays} ngày và đang chờ quản lý duyệt.`,
      )
      form.resetFields()
      refreshLeaveQueries()
      setSearchParams({ tab: 'mine' }, { replace: true })
    },
    onError: (error, variables) => {
      // The server is the judge of the balance: when it says the request goes
      // over it, ask the employee to accept the extra days as unpaid leave.
      if (normalizeError(error).code === 'LEAVE_EXCEEDS_BALANCE' && !variables.acceptUnpaid) {
        confirmUnpaid(error.message, () => createMutation.mutate({ ...variables, acceptUnpaid: true }))
        return
      }
      message.error(error.message)
    },
  })

  const confirmUnpaid = (warning: string, onAccept: () => void) => {
    modal.confirm({
      title: 'Đơn vượt số ngày phép năm',
      content: (
        <div>
          <p>{warning}</p>
          <p>
            Bạn vẫn có thể gửi đơn; phần vượt được tính là <strong>nghỉ không lương</strong> và
            quản lý sẽ quyết định.
          </p>
        </div>
      ),
      okText: 'Đồng ý gửi đơn nghỉ không lương cho phần vượt phép',
      okButtonProps: { danger: true },
      cancelText: 'Chọn lại ngày',
      onOk: onAccept,
    })
  }

  const cancelMutation = useMutation({
    mutationFn: leaveApi.cancel,
    onSuccess: () => {
      message.success('Đã hủy đơn nghỉ.')
      refreshLeaveQueries()
    },
    onError: (error) => message.error(error.message),
  })

  const balance = balanceQuery.data
  const usedPercent = balance
    ? Math.min(100, Math.round((balance.used / balance.total) * 100))
    : 0

  const columns: TableProps<LeaveRequest>['columns'] = [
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
            {leave.unpaidDays ? ` · ${formatNumber(leave.unpaidDays)} không lương` : ''}
          </span>
        </div>
      ),
    },
    {
      title: 'Lý do',
      dataIndex: 'reason',
      key: 'reason',
      ellipsis: true,
      render: (reason: string) => (
        <Tooltip title={reason}>
          <span>{reason}</span>
        </Tooltip>
      ),
    },
    {
      title: 'Trạng thái',
      key: 'status',
      width: 140,
      render: (_, leave) => <StatusTag status={leave.status} />,
    },
    {
      title: 'Người duyệt',
      key: 'approver',
      width: 170,
      render: (_, leave) => (
        <div className="table-title-cell">
          <span>{leave.approverName ?? 'Chưa duyệt'}</span>
          {leave.comment ? (
            <span className="table-sub" title={leave.comment}>
              {leave.comment}
            </span>
          ) : null}
        </div>
      ),
    },
    {
      title: 'Ngày gửi',
      dataIndex: 'createdAt',
      key: 'createdAt',
      width: 150,
      render: (value: string) => formatDateTime(value),
    },
    {
      title: '',
      key: 'actions',
      width: 90,
      align: 'right',
      render: (_, leave) =>
        leave.status === 'PENDING' || (leave.status === 'APPROVED' && leave.startDate > todayIso()) ? (
          <Popconfirm
            title="Hủy đơn nghỉ?"
            description={
              leave.status === 'APPROVED'
                ? 'Đơn đã được duyệt. Khi hủy, ngày phép được hoàn lại và quản lý nhận thông báo.'
                : 'Đơn nghỉ sẽ chuyển sang trạng thái đã hủy và không thể khôi phục.'
            }
            okText="Hủy đơn"
            cancelText="Giữ lại"
            okButtonProps={{ danger: true }}
            onConfirm={() => cancelMutation.mutate(leave.id)}
          >
            <Button
              size="small"
              danger
              icon={<StopOutlined />}
              loading={
                cancelMutation.isPending && cancelMutation.variables === leave.id
              }
            >
              Hủy
            </Button>
          </Popconfirm>
        ) : null,
    },
  ]

  const handleSubmit = (values: LeaveFormValues) => {
    const [start, end] = values.range
    const startDate = start.format('YYYY-MM-DD')
    const endDate = end.format('YYYY-MM-DD')
    const totalDays = countWorkingDays(startDate, endDate, holidays)
    if (totalDays <= 0) {
      message.error('Khoảng ngày đã chọn chỉ gồm cuối tuần hoặc ngày lễ; không cần xin nghỉ.')
      return
    }
    const conflict = leaves.find(
      (leave) =>
        (leave.status === 'PENDING' || leave.status === 'APPROVED') &&
        rangesOverlap(startDate, endDate, leave.startDate, leave.endDate),
    )
    if (conflict) {
      message.error(
        `Trùng với đơn ${conflict.status === 'APPROVED' ? 'đã duyệt' : 'đang chờ duyệt'} (${formatDate(conflict.startDate)} – ${formatDate(conflict.endDate)}).`,
      )
      return
    }
    const input = { startDate, endDate, totalDays, reason: values.reason.trim() }
    const available = balance
      ? balance.total - balance.used - (balance.pending ?? 0)
      : Number.POSITIVE_INFINITY
    if (totalDays > available) {
      const over = totalDays - Math.max(0, available)
      confirmUnpaid(
        `Đơn ${totalDays} ngày vượt ${over} ngày phép năm (còn có thể xin ${Math.max(0, available)} ngày, đã trừ đơn đang chờ duyệt).`,
        () => createMutation.mutate({ ...input, acceptUnpaid: true }),
      )
      return
    }
    createMutation.mutate(input)
  }

  return (
    <div>
      <PageHeader
        title="Nghỉ phép"
        description="Theo dõi số ngày phép, gửi đơn nghỉ và kiểm tra trạng thái phê duyệt."
      />

      <div className="kpi-grid">
        <KpiCard
          label="Ngày phép còn lại"
          value={balance?.remaining ?? '—'}
          hint={balance ? `Trong tổng số ${balance.total} ngày` : 'Đang tải số dư'}
        />
        <KpiCard
          label="Đã sử dụng"
          value={balance?.used ?? '—'}
          hint="Ngày phép đã duyệt"
        />
        <KpiCard
          label="Đơn chờ duyệt"
          value={pendingLeaves.length}
          hint="Đang chờ quản lý xử lý"
        />
        <KpiCard
          label="Ngày đã duyệt"
          value={approvedDays}
          hint="Cộng dồn các đơn đã duyệt"
        />
      </div>

      <Tabs
        activeKey={activeTab}
        onChange={(key) =>
          setSearchParams({ tab: key }, { replace: true })
        }
        items={[
          {
            key: 'mine',
            label: 'Đơn của tôi',
            children: (
              <div className="stack">
                <div className="leave-balance">
                  <div>
                    <div className="leave-balance__number">
                      {balance?.remaining ?? '—'}
                    </div>
                    <div className="leave-balance__label">
                      ngày phép còn lại
                    </div>
                  </div>
                  <div className="grow">
                    <div className="row" style={{ justifyContent: 'space-between' }}>
                      <span className="muted text-sm">
                        Đã dùng {balance?.used ?? 0}/{balance?.total ?? 12} ngày
                      </span>
                      <span className="muted text-sm">{usedPercent}%</span>
                    </div>
                    <Progress
                      percent={usedPercent}
                      showInfo={false}
                      strokeColor="var(--brand-700)"
                      trailColor="#eef2f6"
                      style={{ marginBottom: 0 }}
                    />
                  </div>
                  <Tag icon={<CalendarOutlined />} color="blue">
                    Năm {dayjs().year()}
                  </Tag>
                </div>

                <div className="toolbar">
                  <ChoiceButtons
                    ariaLabel="Lọc theo trạng thái"
                    allLabel="Tất cả"
                    value={statusFilter}
                    onChange={(value) => setStatusFilter(value)}
                    options={LEAVE_STATUSES.map((status) => ({
                      value: status,
                      label: STATUS_LABELS[status],
                    }))}
                  />
                  <div className="toolbar__right muted text-sm">
                    {filteredLeaves.length} đơn
                  </div>
                </div>

                {leavesQuery.isError ? (
                  <ErrorState
                    message="Không tải được danh sách đơn nghỉ."
                    onRetry={() => leavesQuery.refetch()}
                  />
                ) : leavesQuery.isLoading ? (
                  <Panel title="Danh sách đơn nghỉ">
                    <div className="panel-empty">Đang tải…</div>
                  </Panel>
                ) : filteredLeaves.length > 0 ? (
                  <div className="table-card">
                    <Table<LeaveRequest>
                      rowKey="id"
                      columns={columns}
                      dataSource={filteredLeaves}
                      pagination={{ pageSize: 6, hideOnSinglePage: true }}
                      scroll={{ x: 900 }}
                    />
                  </div>
                ) : (
                  <EmptyState
                    title={leaves.length > 0 ? 'Không có đơn ở trạng thái này' : 'Chưa có đơn nghỉ phép'}
                    description={
                      leaves.length > 0
                        ? 'Chọn trạng thái khác hoặc "Tất cả" để xem các đơn đã gửi.'
                        : 'Mở tab "Tạo đơn nghỉ" để gửi đơn đầu tiên.'
                    }
                  />
                )}
              </div>
            ),
          },
          {
            key: 'new',
            label: 'Tạo đơn nghỉ',
            children: (
              <div className="leave-form-layout">
                <Panel title="Thông tin đơn nghỉ">
                  <Form
                    form={form}
                    layout="vertical"
                    requiredMark={false}
                    onFinish={handleSubmit}
                  >
                    <Form.Item
                      label="Khoảng thời gian nghỉ"
                      name="range"
                      rules={[{ required: true, message: 'Chọn thời gian nghỉ.' }]}
                    >
                      <StableRangePicker
                        format="DD/MM/YYYY"
                        style={{ width: '100%' }}
                        disabledDate={(current) =>
                          current
                            ? current.startOf('day').isBefore(dayjs().startOf('day'))
                            : false
                        }
                      />
                    </Form.Item>
                    <div className="leave-days-hint">
                      <ClockCircleOutlined /> Số ngày làm việc nghỉ (không tính cuối tuần và
                      ngày lễ): <strong>{requestedDays} ngày</strong>
                    </div>
                    <Form.Item
                      label="Lý do nghỉ"
                      name="reason"
                      rules={[
                        { required: true, message: 'Vui lòng nhập lý do.' },
                        { min: 10, message: 'Lý do tối thiểu 10 ký tự.' },
                        { max: 500, message: 'Lý do tối đa 500 ký tự.' },
                      ]}
                    >
                      <Input.TextArea
                        rows={4}
                        placeholder="Mô tả ngắn gọn lý do và kế hoạch bàn giao công việc."
                        maxLength={500}
                        showCount
                      />
                    </Form.Item>
                    <Alert
                      type="info"
                      showIcon
                      icon={<FileTextOutlined />}
                      title="Quy định gửi đơn"
                      description={
                        <span>
                          Đơn nghỉ cần gửi trước ít nhất 03 ngày làm việc để quản lý
                          sắp xếp công việc. Xem{' '}
                          <Link to="/chat?q=Nh%C3%A2n%20vi%C3%AAn%20%C4%91%C6%B0%E1%BB%A3c%20ngh%E1%BB%89%20ph%C3%A9p%20bao%20nhi%C3%AAu%20ng%C3%A0y%20m%E1%BB%97i%20n%C4%83m%3F">
                            chính sách nghỉ phép
                          </Link>
                          .
                        </span>
                      }
                    />
                    <div className="row mt-16">
                      <Button
                        type="primary"
                        htmlType="submit"
                        icon={<CheckCircleOutlined />}
                        loading={createMutation.isPending}
                        disabled={requestedDays <= 0}
                      >
                        Gửi đơn nghỉ
                      </Button>
                      <Button
                        onClick={() => {
                          form.resetFields()
                          setSearchParams({ tab: 'mine' }, { replace: true })
                        }}
                      >
                        Hủy
                      </Button>
                    </div>
                  </Form>
                </Panel>
                <Panel title="Bạn cần biết">
                  <div className="detail-list">
                    <div className="detail-row">
                      <span className="detail-row__label">Số dư</span>
                      <span className="detail-row__value">
                        {balance?.remaining ?? '—'} ngày phép còn lại
                      </span>
                    </div>
                    <div className="detail-row">
                      <span className="detail-row__label">Người duyệt</span>
                      <span className="detail-row__value">Quản lý trực tiếp</span>
                    </div>
                    <div className="detail-row">
                      <span className="detail-row__label">Thông báo</span>
                      <span className="detail-row__value">
                        Kết quả duyệt xuất hiện trong mục thông báo.
                      </span>
                    </div>
                  </div>
                  <div className="step-note">
                    Hủy được đơn đang chờ duyệt, hoặc đơn đã duyệt khi chưa đến ngày nghỉ, từ tab “Đơn của tôi”.
                  </div>
                </Panel>
              </div>
            ),
          },
          {
            key: 'holidays',
            label: 'Lịch nghỉ lễ',
            children: <HolidayCalendar editable={false} />,
          },
        ]}
      />
    </div>
  )
}
