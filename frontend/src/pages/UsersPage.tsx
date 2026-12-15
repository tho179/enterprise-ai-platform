import { useEffect, useState } from 'react'
import {
  CopyOutlined,
  IdcardOutlined,
  KeyOutlined,
  LockOutlined,
  SearchOutlined,
  SettingOutlined,
  TeamOutlined,
  UnlockOutlined,
  UserAddOutlined,
} from '@ant-design/icons'
import {
  Alert,
  App as AntApp,
  Avatar,
  Badge,
  Button,
  Drawer,
  Form,
  Input,
  Modal,
  Popconfirm,
  Radio,
  Select,
  Table,
  Tabs,
  Tag,
} from 'antd'
import type { TableProps } from 'antd'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import type { Role, User } from '@/api/types'
import { usersApi } from '@/api/users'
import type { ManagerOption, UpdateUserInput } from '@/api/users'
import { PASSWORD_RULES } from '@/api/profile'
import { useAuth } from '@/auth/AuthContext'
import { DepartmentManager } from '@/components/users/DepartmentManager'
import { ImportEmployees } from '@/components/users/ImportEmployees'
import { DepartmentSelect } from '@/components/ui/DepartmentSelect'
import { KpiCard } from '@/components/ui/KpiCard'
import { ChoiceButtons } from '@/components/ui/ChoiceButtons'
import { PageHeader } from '@/components/ui/PageHeader'
import { EmptyState, ErrorState } from '@/components/ui/States'
import { RoleTag } from '@/components/ui/Tags'
import { ROLE_DESCRIPTIONS, ROLE_LABELS } from '@/lib/constants'
import { formatDate, formatDateTime } from '@/lib/dates'
import { initials } from '@/lib/format'
import { useDebounced } from '@/lib/useDebounced'
import { usePageTitle } from '@/lib/usePageTitle'

interface CreateUserValues {
  fullName: string
  email: string
  password: string
  role: Role
  position?: string
  departmentId?: string
  phone?: string
}

const PAGE_SIZE = 10

/** Enough to reset a password: an account of the list, or the sender of a "Quên mật khẩu" request. */
type ResetTarget = Pick<User, 'id' | 'fullName' | 'email'>

const ASSIGNABLE_ROLES: Role[] = ['EMPLOYEE', 'MANAGER', 'IT_SUPPORT', 'ADMIN']

export function UsersPage() {
  usePageTitle('Người dùng')
  const { session } = useAuth()
  const { message, modal } = AntApp.useApp()
  const [editForm] = Form.useForm<UpdateUserInput>()
  // One drawer per account instead of a dropdown menu: a dropdown closes on any
  // stray mousedown (some browser extensions send those), a drawer does not.
  const [managed, setManaged] = useState<User | null>(null)
  const [tempPassword, setTempPassword] = useState<{ name: string; email: string; value: string } | null>(null)
  const queryClient = useQueryClient()
  const [searchParams, setSearchParams] = useSearchParams()
  const [createForm] = Form.useForm<CreateUserValues>()
  const selectedRole = Form.useWatch('role', createForm) ?? 'EMPLOYEE'
  const [createOpen, setCreateOpen] = useState(
    () => searchParams.get('new') === '1',
  )
  const [query, setQuery] = useState('')
  const [tab, setTab] = useState<'accounts' | 'departments'>('accounts')
  const roleFilter = searchParams.get('role') ?? ''

  useEffect(() => {
    if (searchParams.get('new') === '1') setCreateOpen(true)
  }, [searchParams])

  const [departmentId, setDepartmentId] = useState<string>()
  const search = useDebounced(query.trim())
  const filterKey = `${roleFilter}|${departmentId ?? ''}|${search}`
  // A new filter starts again at the first page.
  const [paging, setPaging] = useState({ filterKey, page: 1 })
  const page = paging.filterKey === filterKey ? paging.page : 1
  const usersQuery = useQuery({
    queryKey: ['users', 'page', roleFilter, departmentId, search, page],
    queryFn: () =>
      usersApi.page({
        q: search || undefined,
        role: roleFilter || undefined,
        departmentId,
        page: page - 1,
        size: PAGE_SIZE,
      }),
    placeholderData: keepPreviousData,
  })
  const countsQuery = useQuery({ queryKey: ['users', 'counts'], queryFn: usersApi.counts })
  const counts = countsQuery.data
  const managersQuery = useQuery({ queryKey: ['users', 'managers'], queryFn: usersApi.managers })
  const managers = managersQuery.data ?? []

  /** After a change: the open drawer shows the new account, the list and the counts reload. */
  const changed = (user: User) => {
    setManaged((current) => (current?.id === user.id ? user : current))
    void queryClient.invalidateQueries({ queryKey: ['users'] })
    void queryClient.invalidateQueries({ queryKey: ['departments'] })
  }

  const createMutation = useMutation({
    mutationFn: (values: CreateUserValues) => usersApi.create(values),
    onSuccess: (user) => {
      message.success(`Đã tạo tài khoản cho ${user.email}.`)
      setCreateOpen(false)
      createForm.resetFields()
      changed(user)
      const next = new URLSearchParams(searchParams)
      next.delete('new')
      setSearchParams(next, { replace: true })
    },
    onError: (error) => message.error(error.message),
  })

  const roleMutation = useMutation({
    mutationFn: ({ id, role }: { id: string; role: Role }) =>
      usersApi.updateRole(id, role),
    onSuccess: (user) => {
      message.success(
        `Đã đổi vai trò của ${user.fullName} thành ${ROLE_LABELS[user.role]}.`,
      )
      changed(user)
    },
    onError: (error) => message.error(error.message),
  })

  const managerMutation = useMutation({
    mutationFn: ({ id, managerId }: { id: string; managerId: string | null; previousName: string | null }) =>
      usersApi.setManager(id, managerId),
    onSuccess: (user, { previousName }) => {
      const before = previousName ?? 'chưa có'
      const after = user.managerName ?? 'chưa có (quản trị viên duyệt đơn)'
      message.success(`Đã đổi quản lý trực tiếp của ${user.fullName}: ${before} → ${after}.`)
      changed(user)
    },
    onError: (error) => message.error(error.message),
  })

  /**
   * The direct manager decides the employee's leave, pending requests included,
   * so a change is confirmed first; a manager from another department is flagged.
   */
  const confirmManager = (employee: User, managerId: string | null) => {
    if ((employee.managerId ?? null) === managerId) return
    const next = managerId ? managers.find((candidate) => candidate.id === managerId) ?? null : null
    const otherDepartment =
      next?.departmentId && employee.departmentId && next.departmentId !== employee.departmentId
    modal.confirm({
      title: `Đổi quản lý trực tiếp của ${employee.fullName}?`,
      width: 520,
      content: (
        <div className="stack" style={{ gap: 8 }}>
          <div>
            <strong>{employee.managerName ?? 'Chưa có'}</strong> → <strong>{next?.fullName ?? 'Chưa có'}</strong>
          </div>
          <div>
            {next
              ? `Từ nay đơn nghỉ phép của ${employee.fullName}, kể cả đơn đang chờ, do ${next.fullName} duyệt.`
              : `Không có quản lý trực tiếp: đơn nghỉ phép của ${employee.fullName}, kể cả đơn đang chờ, do quản trị viên duyệt.`}{' '}
            Nhân viên và các quản lý liên quan nhận thông báo.
          </div>
          {otherDepartment ? (
            <Alert
              type="warning"
              showIcon
              title={`${next?.fullName} thuộc ${next?.department}, khác phòng của ${employee.fullName} (${employee.department}).`}
            />
          ) : null}
        </div>
      ),
      okText: 'Đổi quản lý',
      cancelText: 'Hủy',
      onOk: () =>
        managerMutation.mutateAsync({ id: employee.id, managerId, previousName: employee.managerName ?? null }),
    })
  }

  const statusMutation = useMutation({
    mutationFn: ({ id, active }: { id: string; active: boolean }) =>
      usersApi.setActive(id, active),
    onSuccess: (user) => {
      message.success(
        user.active
          ? `Đã mở khóa tài khoản ${user.email}.`
          : `Đã khóa tài khoản ${user.email}.`,
      )
      changed(user)
    },
    onError: (error) => message.error(error.message),
  })

  const [emailDraft, setEmailDraft] = useState('')
  const emailMutation = useMutation({
    mutationFn: ({ id, email }: { id: string; email: string; previous: string }) => usersApi.updateEmail(id, email),
    onSuccess: (user, { previous }) => {
      message.success(`Đã đổi email đăng nhập: ${previous} → ${user.email}.`)
      setEmailDraft(user.email)
      changed(user)
    },
    onError: (error) => message.error(error.message),
  })

  /** The sign-in e-mail changes for good: confirm, and say what happens to the person. */
  const confirmEmail = (user: User) => {
    const email = emailDraft.trim().toLowerCase()
    if (!email || email === user.email.toLowerCase()) return
    modal.confirm({
      title: `Đổi email đăng nhập của ${user.fullName}?`,
      content: (
        <div className="stack" style={{ gap: 6 }}>
          <div>
            <strong>{user.email}</strong> → <strong>{email}</strong>
          </div>
          <div>
            Người này bị đăng xuất và từ nay đăng nhập bằng email mới; lịch sử hội thoại và tài liệu họ phụ trách đi
            theo email mới. Nhật ký AI giữ email cũ.
          </div>
        </div>
      ),
      okText: 'Đổi email',
      cancelText: 'Hủy',
      onOk: () => emailMutation.mutateAsync({ id: user.id, email, previous: user.email }),
    })
  }

  const detailsMutation = useMutation({
    mutationFn: ({ id, input }: { id: string; input: UpdateUserInput }) => usersApi.update(id, input),
    onSuccess: (user) => {
      message.success(`Đã lưu thông tin của ${user.fullName}.`)
      changed(user)
    },
    onError: (error) => message.error(error.message),
  })

  const resetMutation = useMutation({
    mutationFn: (user: ResetTarget) => usersApi.resetPassword(user.id).then((value) => ({ user, value })),
    onSuccess: ({ user, value }) => {
      setTempPassword({ name: user.fullName, email: user.email, value })
      void queryClient.invalidateQueries({ queryKey: ['users'] })
      // the reset answers the person's "Quên mật khẩu" request, if any
      void queryClient.invalidateQueries({ queryKey: ['password-reset-requests'] })
    },
    onError: (error) => message.error(error.message),
  })

  // "Quên mật khẩu" requests from the sign-in page (ADR 0012).
  const resetRequestsQuery = useQuery({
    queryKey: ['password-reset-requests'],
    queryFn: usersApi.resetRequests,
    refetchInterval: 60_000,
  })
  const resetRequests = resetRequestsQuery.data ?? []
  const waitingReset = new Set(resetRequests.map((request) => request.userId))

  const rejectResetMutation = useMutation({
    mutationFn: (id: string) => usersApi.rejectResetRequest(id, 'Không xác minh được người yêu cầu.'),
    onSuccess: () => {
      message.success('Đã từ chối yêu cầu đặt lại mật khẩu.')
      void queryClient.invalidateQueries({ queryKey: ['password-reset-requests'] })
    },
    onError: (error) => message.error(error.message),
  })

  const users = usersQuery.data?.content ?? []

  const openManage = (user: User) => {
    setManaged(user)
    setEmailDraft(user.email)
    editForm.setFieldsValue({
      fullName: user.fullName,
      position: user.position ?? '',
      departmentId: user.departmentId ?? undefined,
      phone: user.phone ?? '',
    })
  }

  const confirmReset = (user: ResetTarget) =>
    modal.confirm({
      title: `Đặt lại mật khẩu cho ${user.fullName}?`,
      content:
        'Hệ thống tạo một mật khẩu tạm và chỉ hiện một lần. Các phiên đang đăng nhập của người này bị đăng xuất, và họ phải đổi mật khẩu ở lần đăng nhập tới.',
      okText: 'Đặt lại',
      cancelText: 'Hủy',
      onOk: () => resetMutation.mutateAsync(user),
    })

  const confirmStatus = (user: User) =>
    modal.confirm({
      title: user.active ? `Khóa tài khoản ${user.email}?` : `Mở khóa tài khoản ${user.email}?`,
      content: user.active
        ? 'Người này bị đăng xuất ngay ở lần thao tác tiếp theo và không đăng nhập được nữa.'
        : 'Người này đăng nhập lại được bằng mật khẩu hiện có.',
      okText: user.active ? 'Khóa' : 'Mở khóa',
      okButtonProps: { danger: user.active },
      cancelText: 'Hủy',
      onOk: () => statusMutation.mutateAsync({ id: user.id, active: !user.active }),
    })

  const updateRoleFilter = (role: string) => {
    const next = new URLSearchParams(searchParams)
    if (role) next.set('role', role)
    else next.delete('role')
    setSearchParams(next, { replace: true })
  }

  const openCreate = () => {
    setCreateOpen(true)
    const next = new URLSearchParams(searchParams)
    next.set('new', '1')
    setSearchParams(next, { replace: true })
  }

  const closeCreate = () => {
    setCreateOpen(false)
    createForm.resetFields()
    const next = new URLSearchParams(searchParams)
    next.delete('new')
    setSearchParams(next, { replace: true })
  }

  const columns: TableProps<User>['columns'] = [
    {
      title: 'Người dùng',
      key: 'user',
      render: (_, user) => (
        <div className="row" style={{ gap: 10 }}>
          <Avatar style={{ background: 'var(--brand-50)', color: 'var(--brand-700)', fontWeight: 600 }}>
            {initials(user.fullName)}
          </Avatar>
          <div className="table-title-cell">
            <span className="table-title">
              {user.fullName}
              {user.id === session?.id ? (
                <Tag color="blue" style={{ marginLeft: 6 }}>
                  Bạn
                </Tag>
              ) : null}
              {waitingReset.has(user.id) ? (
                <Tag color="gold" style={{ marginLeft: 6 }}>
                  Chờ đặt lại mật khẩu
                </Tag>
              ) : null}
            </span>
            <span className="table-sub">{user.email}</span>
            {user.position || user.department ? (
              <span className="table-sub">
                {[user.position, user.department].filter(Boolean).join(' · ')}
              </span>
            ) : null}
            <span className="mobile-only" style={{ marginTop: 2 }}>
              <RoleTag role={user.role} />
            </span>
          </div>
        </div>
      ),
    },
    {
      title: 'Vai trò',
      dataIndex: 'role',
      key: 'role',
      width: 140,
      responsive: ['md'],
      render: (role: Role) => <RoleTag role={role} />,
    },
    {
      title: 'Quản lý trực tiếp',
      key: 'manager',
      width: 200,
      responsive: ['lg'],
      render: (_, user) =>
        user.role === 'ADMIN' ? (
          <span className="muted">—</span>
        ) : user.managerName ? (
          user.managerName
        ) : (
          <span className="muted">Chưa có · QTV duyệt</span>
        ),
    },
    {
      title: 'Trạng thái',
      key: 'status',
      width: 160,
      responsive: ['lg'],
      render: (_, user) => (
        <div className="table-title-cell">
          <Badge
            className="nowrap"
            status={user.active ? 'success' : 'default'}
            text={user.active ? 'Đang hoạt động' : 'Đã khóa'}
          />
          {user.mustChangePassword ? (
            <Tag color="orange" style={{ marginTop: 4, width: 'fit-content' }}>
              Chờ đổi mật khẩu
            </Tag>
          ) : null}
        </div>
      ),
    },
    {
      title: 'Ngày tạo',
      dataIndex: 'createdAt',
      key: 'createdAt',
      width: 130,
      responsive: ['xl'],
      render: (value: string) => formatDate(value),
    },
    {
      title: '',
      key: 'actions',
      width: 120,
      align: 'right',
      render: (_, user) => (
        <Button
          size="small"
          icon={<SettingOutlined />}
          onClick={() => openManage(user)}
          aria-label={`Quản lý tài khoản ${user.fullName}`}
        >
          Quản lý
        </Button>
      ),
    },
  ]

  const hasFilters = Boolean(query || roleFilter || departmentId)

  return (
    <div>
      <PageHeader
        title="Người dùng"
        description="Quản lý tài khoản nội bộ, vai trò truy cập và trạng thái hoạt động."
        actions={
          <div className="row" style={{ gap: 8 }}>
            <ImportEmployees />
            <Button type="primary" icon={<UserAddOutlined />} onClick={openCreate}>
              Thêm người dùng
            </Button>
          </div>
        }
      />

      {resetRequests.length > 0 ? (
        <Alert
          type="warning"
          showIcon
          icon={<KeyOutlined />}
          style={{ marginBottom: 16 }}
          title={`${resetRequests.length} yêu cầu đặt lại mật khẩu đang chờ`}
          description={
            <div className="stack" style={{ gap: 8, marginTop: 6 }}>
              <span className="muted text-sm">
                Xác minh người yêu cầu ngoài hệ thống (gọi số điện thoại trong hồ sơ hoặc gặp trực tiếp) trước khi
                cấp mật khẩu tạm. Không xác minh được thì từ chối.
              </span>
              {resetRequests.map((request) => (
                <div key={request.id} className="row row--wrap" style={{ gap: 8 }}>
                  <strong>{request.fullName}</strong>
                  <span className="muted">
                    {request.email}
                    {request.department ? ` · ${request.department}` : ''}
                    {request.phone ? ` · ${request.phone}` : ''} · {formatDateTime(request.requestedAt)}
                  </span>
                  {request.note ? <span>“{request.note}”</span> : null}
                  <span style={{ marginLeft: 'auto' }} className="row" >
                    <Button
                      size="small"
                      type="primary"
                      icon={<KeyOutlined />}
                      onClick={() =>
                        confirmReset({ id: request.userId, fullName: request.fullName, email: request.email })
                      }
                    >
                      Đặt lại mật khẩu
                    </Button>
                    <Popconfirm
                      title="Từ chối yêu cầu này?"
                      description="Người yêu cầu không nhận được mật khẩu tạm."
                      okText="Từ chối"
                      cancelText="Hủy"
                      onConfirm={() => rejectResetMutation.mutate(request.id)}
                    >
                      <Button size="small">Từ chối</Button>
                    </Popconfirm>
                  </span>
                </div>
              ))}
            </div>
          }
        />
      ) : null}

      <div className="kpi-grid">
        <KpiCard label="Tổng người dùng" value={counts?.total ?? '—'} hint="Tất cả tài khoản" />
        <KpiCard label="Đang hoạt động" value={counts?.active ?? '—'} hint="Có thể đăng nhập" />
        <KpiCard label="Quản trị viên" value={counts?.admins ?? '—'} hint="Toàn quyền hệ thống" />
        <KpiCard label="Hỗ trợ IT" value={counts?.itSupport ?? '—'} hint="Xử lý yêu cầu kỹ thuật" />
      </div>

      <Tabs
        activeKey={tab}
        onChange={(next) => setTab(next as 'accounts' | 'departments')}
        items={[
          { key: 'accounts', label: 'Tài khoản' },
          { key: 'departments', label: 'Phòng ban' },
        ]}
      />
      {tab === 'departments' ? (
        <DepartmentManager managers={managers} />
      ) : (
        <>
          <div className="toolbar">
            <Input
              prefix={<SearchOutlined />}
              placeholder="Tìm theo tên, email, chức vụ"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              allowClear
              style={{ maxWidth: 330 }}
              aria-label="Tìm người dùng"
            />
            <ChoiceButtons
              ariaLabel="Lọc theo vai trò"
              allLabel="Mọi vai trò"
              value={roleFilter}
              onChange={(value) => updateRoleFilter(value)}
              options={ASSIGNABLE_ROLES.map((role) => ({
                value: role,
                label: ROLE_LABELS[role],
              }))}
            />
            <DepartmentSelect value={departmentId} onChange={setDepartmentId} />
            <div className="toolbar__right muted text-sm">
              {usersQuery.data?.totalElements ?? 0} tài khoản
            </div>
          </div>

          {usersQuery.isError ? (
            <ErrorState
              message="Không tải được danh sách người dùng."
              onRetry={() => usersQuery.refetch()}
            />
          ) : (
            <div className="table-card">
              <Table<User>
                rowKey="id"
                columns={columns}
                dataSource={users}
                loading={usersQuery.isLoading}
                pagination={{
                  current: page,
                  pageSize: PAGE_SIZE,
                  total: usersQuery.data?.totalElements ?? 0,
                  onChange: (next) => setPaging({ filterKey, page: next }),
                  showSizeChanger: false,
                }}
                locale={{
                  emptyText: (
                    <EmptyState
                      title="Không có người dùng phù hợp"
                      description="Thử thay đổi từ khóa hoặc bộ lọc vai trò."
                      action={
                        hasFilters ? (
                          <Button
                            onClick={() => {
                              setQuery('')
                              updateRoleFilter('')
                              setDepartmentId(undefined)
                            }}
                          >
                            Xóa bộ lọc
                          </Button>
                        ) : null
                      }
                    />
                  ),
                }}
              />
            </div>
          )}

        </>
      )}

      <div className="docs-footnote">
        <IdcardOutlined /> Tài khoản do quản trị viên cấp (không có tự đăng ký). Mật khẩu ban
        đầu và mật khẩu đặt lại là mật khẩu tạm: người dùng phải đổi ở lần đăng nhập đầu.
        Vai trò quyết định quyền truy cập tài liệu, phê duyệt và hàng đợi IT.
      </div>

      <Modal
        title="Thêm người dùng"
        open={createOpen}
        onCancel={closeCreate}
        okText="Tạo tài khoản"
        cancelText="Hủy"
        confirmLoading={createMutation.isPending}
        onOk={() => createForm.submit()}
        destroyOnHidden
      >
        <Form
          form={createForm}
          layout="vertical"
          requiredMark={false}
          initialValues={{ role: 'EMPLOYEE' }}
          onFinish={(values) => createMutation.mutate(values)}
        >
          <Form.Item
            label="Họ và tên"
            name="fullName"
            rules={[
              { required: true, message: 'Vui lòng nhập họ tên.' },
              { min: 3, message: 'Họ tên tối thiểu 3 ký tự.' },
              { max: 100, message: 'Họ tên tối đa 100 ký tự.' },
            ]}
          >
            <Input placeholder="Nguyễn Văn A" />
          </Form.Item>
          <Form.Item
            label="Email"
            name="email"
            rules={[
              { required: true, message: 'Vui lòng nhập email.' },
              { type: 'email', message: 'Email không hợp lệ.' },
            ]}
          >
            <Input placeholder="nhanvien@congty.vn" />
          </Form.Item>
          <div className="muted text-sm" style={{ marginTop: -14, marginBottom: 14 }}>
            Email công ty (@congty.vn); email ngoài tên miền công ty không được nhận.
          </div>
          <Form.Item label="Chức vụ" name="position" rules={[{ max: 120 }]}>
            <Input placeholder="Ví dụ: Chuyên viên" />
          </Form.Item>
          <Form.Item label="Phòng ban" name="departmentId">
            <DepartmentSelect placeholder="Chưa có phòng ban" style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item
            label="Mật khẩu tạm"
            name="password"
            extra={
              <span className="muted text-sm">
                {PASSWORD_RULES.hint} Người dùng phải đổi mật khẩu này ở lần đăng nhập đầu.
              </span>
            }
            rules={[
              { required: true, message: 'Vui lòng nhập mật khẩu.' },
              { min: PASSWORD_RULES.minLength, message: `Mật khẩu tối thiểu ${PASSWORD_RULES.minLength} ký tự.` },
              { pattern: PASSWORD_RULES.pattern, message: 'Cần có cả chữ và số.' },
            ]}
          >
            <Input.Password placeholder="Ví dụ: Tam12345" autoComplete="new-password" />
          </Form.Item>
          <Form.Item
            label="Vai trò"
            name="role"
            rules={[{ required: true, message: 'Chọn vai trò.' }]}
            extra={
              <span className="muted text-sm">
                {ROLE_DESCRIPTIONS[selectedRole]}
              </span>
            }
          >
            <Radio.Group
              className="choice-group"
              optionType="button"
              buttonStyle="solid"
              options={ASSIGNABLE_ROLES.map((role) => ({
                value: role,
                label: ROLE_LABELS[role],
              }))}
            />
          </Form.Item>
          <div className="role-hint">
            <TeamOutlined />
            <span>
              {ROLE_DESCRIPTIONS.EMPLOYEE} · {ROLE_DESCRIPTIONS.MANAGER} ·{' '}
              {ROLE_DESCRIPTIONS.IT_SUPPORT} · {ROLE_DESCRIPTIONS.ADMIN}
            </span>
          </div>
        </Form>
      </Modal>

      <Drawer
        title="Quản lý tài khoản"
        placement="right"
        size={440}
        open={managed !== null}
        onClose={() => setManaged(null)}
        destroyOnHidden
      >
        {managed ? (
          <>
            <div className="user-drawer__head">
              <Avatar size={48} style={{ background: 'var(--brand-50)', color: 'var(--brand-700)', fontWeight: 600 }}>
                {initials(managed.fullName)}
              </Avatar>
              <div>
                <div className="user-drawer__name">{managed.fullName}</div>
                <div className="user-drawer__email">{managed.email}</div>
                <div className="row" style={{ gap: 6, marginTop: 4 }}>
                  <RoleTag role={managed.role} />
                  {managed.active ? <Tag color="green">Đang hoạt động</Tag> : <Tag>Đã khóa</Tag>}
                  {managed.mustChangePassword ? <Tag color="orange">Chờ đổi mật khẩu</Tag> : null}
                </div>
              </div>
            </div>

            <section className="user-drawer__section">
              <h4>Thông tin</h4>
              <Form
                form={editForm}
                layout="vertical"
                requiredMark={false}
                onFinish={(values) =>
                  detailsMutation.mutate({
                    id: managed.id,
                    input: {
                      fullName: values.fullName.trim(),
                      position: values.position?.trim() || null,
                      departmentId: values.departmentId || null,
                      phone: values.phone?.trim() || null,
                    },
                  })
                }
              >
                <Form.Item
                  label="Họ và tên"
                  name="fullName"
                  rules={[
                    { required: true, message: 'Vui lòng nhập họ tên.' },
                    { min: 3, message: 'Họ tên tối thiểu 3 ký tự.' },
                    { max: 120, message: 'Họ tên tối đa 120 ký tự.' },
                  ]}
                >
                  <Input />
                </Form.Item>
                <Form.Item label="Chức vụ" name="position" rules={[{ max: 120 }]}>
                  <Input placeholder="Ví dụ: Chuyên viên" />
                </Form.Item>
                <Form.Item label="Phòng ban" name="departmentId">
                  <DepartmentSelect placeholder="Chưa có phòng ban" style={{ width: '100%' }} />
                </Form.Item>
                <Form.Item
                  label="Số điện thoại"
                  name="phone"
                  rules={[{ pattern: /^$|^[0-9+ ().-]{6,30}$/, message: 'Số điện thoại không hợp lệ.' }]}
                >
                  <Input placeholder="Ví dụ: 0912 345 678" />
                </Form.Item>
                <Button type="primary" htmlType="submit" loading={detailsMutation.isPending}>
                  Lưu thông tin
                </Button>
              </Form>
            </section>

            <section className="user-drawer__section">
              <h4>Email đăng nhập</h4>
              <div className="row" style={{ gap: 8 }}>
                <Input
                  value={emailDraft}
                  onChange={(event) => setEmailDraft(event.target.value)}
                  placeholder="ten@congty.vn"
                  aria-label={`Email đăng nhập của ${managed.fullName}`}
                  onPressEnter={() => confirmEmail(managed)}
                />
                <Button
                  disabled={!emailDraft.trim() || emailDraft.trim().toLowerCase() === managed.email.toLowerCase()}
                  loading={emailMutation.isPending}
                  onClick={() => confirmEmail(managed)}
                >
                  Đổi email
                </Button>
              </div>
              <div className="muted text-sm" style={{ marginTop: 6 }}>
                Dùng khi tạo nhầm email. Chỉ nhận email công ty; người dùng phải đăng nhập lại bằng email mới.
              </div>
            </section>

            <section className="user-drawer__section">
              <h4>Vai trò</h4>
              <Radio.Group
                className="choice-group"
                optionType="button"
                buttonStyle="solid"
                value={managed.role}
                disabled={managed.id === session?.id || roleMutation.isPending}
                aria-label={`Vai trò của ${managed.fullName}`}
                options={ASSIGNABLE_ROLES.map((role) => ({ value: role, label: ROLE_LABELS[role] }))}
                onChange={(event) => roleMutation.mutate({ id: managed.id, role: event.target.value as Role })}
              />
              <div className="muted text-sm" style={{ marginTop: 6 }}>
                {managed.id === session?.id
                  ? 'Không thể đổi vai trò của chính bạn.'
                  : ROLE_DESCRIPTIONS[managed.role]}
              </div>
            </section>

            {managed.role !== 'ADMIN' ? (
              <section className="user-drawer__section">
                <h4>Quản lý trực tiếp</h4>
                <Select
                  style={{ width: '100%' }}
                  value={managed.managerId ?? ''}
                  disabled={managerMutation.isPending}
                  loading={managerMutation.isPending}
                  aria-label={`Quản lý trực tiếp của ${managed.fullName}`}
                  showSearch={{ optionFilterProp: 'search' }}
                  onChange={(value: string) => confirmManager(managed, value || null)}
                  options={managerOptions(managed, managers)}
                />
                <div className="muted text-sm" style={{ marginTop: 6 }}>
                  Người duyệt đơn nghỉ phép của {managed.fullName}. Quản lý cùng phòng được xếp trước;
                  không chọn ai thì quản trị viên duyệt.
                </div>
              </section>
            ) : null}

            <section className="user-drawer__section">
              <h4>Bảo mật</h4>
              <div className="row" style={{ gap: 8, flexWrap: 'wrap' }}>
                <Button
                  icon={<KeyOutlined />}
                  loading={resetMutation.isPending}
                  onClick={() => confirmReset(managed)}
                >
                  Đặt lại mật khẩu
                </Button>
                <Button
                  danger={managed.active}
                  icon={managed.active ? <LockOutlined /> : <UnlockOutlined />}
                  disabled={managed.id === session?.id}
                  loading={statusMutation.isPending}
                  onClick={() => confirmStatus(managed)}
                >
                  {managed.active ? 'Khóa tài khoản' : 'Mở khóa tài khoản'}
                </Button>
              </div>
              {managed.id === session?.id ? (
                <div className="muted text-sm" style={{ marginTop: 6 }}>
                  Không thể tự khóa tài khoản đang đăng nhập.
                </div>
              ) : null}
            </section>
          </>
        ) : null}
      </Drawer>

      <Modal
        title="Mật khẩu tạm"
        open={tempPassword !== null}
        onCancel={() => setTempPassword(null)}
        footer={
          <Button type="primary" onClick={() => setTempPassword(null)}>
            Đã ghi lại
          </Button>
        }
      >
        {tempPassword ? (
          <>
            <p style={{ margin: 0 }}>
              Gửi mật khẩu này cho <strong>{tempPassword.name}</strong> ({tempPassword.email}) qua kênh an toàn.
              Mật khẩu chỉ hiện <strong>một lần</strong>; người dùng phải đổi khi đăng nhập.
            </p>
            <div className="temp-password">
              <span aria-label="Mật khẩu tạm">{tempPassword.value}</span>
              <Button
                icon={<CopyOutlined />}
                onClick={() => {
                  void navigator.clipboard
                    ?.writeText(tempPassword.value)
                    .then(() => message.success('Đã sao chép mật khẩu tạm.'))
                    .catch(() => message.warning('Không sao chép được, hãy chép tay.'))
                }}
              >
                Sao chép
              </Button>
            </div>
          </>
        ) : null}
      </Modal>
    </div>
  )
}

/**
 * Managers who can be chosen, those of the employee's department first, each
 * shown with their department; "Chưa có" sends the employee's leave to the administrators.
 */
function managerOptions(employee: User, managers: ManagerOption[]) {
  const candidates = managers.filter((candidate) => candidate.id !== employee.id)
  const toOption = (candidate: ManagerOption) => ({
    value: candidate.id,
    label: candidate.department ? `${candidate.fullName} · ${candidate.department}` : candidate.fullName,
    search: `${candidate.fullName} ${candidate.department ?? ''}`,
  })
  const same = candidates.filter((candidate) => employee.departmentId && candidate.departmentId === employee.departmentId)
  const others = candidates.filter((candidate) => !same.includes(candidate))
  const none = { value: '', label: 'Chưa có — quản trị viên duyệt đơn nghỉ', search: 'chua co quan tri' }
  if (same.length === 0) return [none, ...others.map(toOption)]
  return [
    none,
    { label: `Cùng phòng (${employee.department})`, title: 'same', options: same.map(toOption) },
    { label: 'Phòng khác', title: 'others', options: others.map(toOption) },
  ].filter((group) => !('options' in group) || group.options.length > 0)
}
