import { useState } from 'react'
import {
  AppstoreOutlined,
  BellOutlined,
  LockOutlined,
  LogoutOutlined,
  MenuOutlined,
  SearchOutlined,
  UserOutlined,
} from '@ant-design/icons'
import { Avatar, Badge, Button, Drawer, Empty, Input, Spin, Tag, Tooltip } from 'antd'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useLocation, useNavigate } from 'react-router-dom'
import { notificationsApi } from '@/api/notifications'
import { profileApi } from '@/api/profile'
import { ChangePasswordModal } from '@/components/account/ChangePasswordModal'
import { useAuth } from '@/auth/AuthContext'
import { DEMO_MODE, ROLE_LABELS } from '@/lib/constants'
import { formatRelative } from '@/lib/dates'
import { initials } from '@/lib/format'
import { getShellMeta } from '@/components/layout/navConfig'

export function Topbar({ onToggleSidebar }: { onToggleSidebar: () => void }) {
  const { session, logout } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const queryClient = useQueryClient()
  const [query, setQuery] = useState('')
  const [notifOpen, setNotifOpen] = useState(false)
  const [accountOpen, setAccountOpen] = useState(false)
  const [passwordOpen, setPasswordOpen] = useState(false)
  // Position and department for the account drawer, fetched when it opens.
  const meQuery = useQuery({ queryKey: ['me'], queryFn: profileApi.me, enabled: accountOpen && Boolean(session) })

  const notificationsQuery = useQuery({
    queryKey: ['notifications'],
    queryFn: notificationsApi.list,
    enabled: session !== null,
  })

  if (!session) return null

  const unread = notificationsQuery.data?.filter((item) => !item.read).length ?? 0
  const meta = getShellMeta(pathname)

  const openNotification = (id: string, href?: string) => {
    void notificationsApi.markRead(id).then(() => {
      void queryClient.invalidateQueries({ queryKey: ['notifications'] })
    })
    if (href) {
      setNotifOpen(false)
      navigate(href)
    }
  }

  const markAllRead = () => {
    void notificationsApi.markAllRead().then(() => {
      void queryClient.invalidateQueries({ queryKey: ['notifications'] })
    })
  }

  const signOut = () => {
    setAccountOpen(false)
    logout()
    navigate('/login', { replace: true })
  }

  const notificationContent = (
    <div className="notif-panel">
      <div className="notif-panel__head">
        <div>
          <div className="notif-panel__title">Thông báo</div>
          <div className="text-sm muted">{unread} chưa đọc</div>
        </div>
        <Button type="link" size="small" disabled={unread === 0} onClick={markAllRead}>
          Đánh dấu tất cả
        </Button>
      </div>
      <div className="notif-panel__list">
        {notificationsQuery.isLoading ? (
          <div style={{ padding: 24, textAlign: 'center' }}>
            <Spin size="small" />
          </div>
        ) : notificationsQuery.data && notificationsQuery.data.length > 0 ? (
          notificationsQuery.data.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`notif-item${item.read ? '' : ' notif-item--unread'}`}
              onClick={() => openNotification(item.id, item.href)}
            >
              <span className="notif-item__dot" />
              <span className="notif-item__body">
                <span className="notif-item__title">{item.title}</span>
                <span className="notif-item__text">{item.body}</span>
                <span className="notif-item__time">{formatRelative(item.createdAt)}</span>
              </span>
            </button>
          ))
        ) : (
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="Không có thông báo mới"
            style={{ padding: '18px 0' }}
          />
        )}
      </div>
    </div>
  )

  return (
    <header className="topbar">
      <button
        type="button"
        className="topbar__icon-btn sidebar-toggle"
        onClick={onToggleSidebar}
        aria-label="Mở thanh điều hướng"
      >
        <MenuOutlined />
      </button>
      <div className="topbar__left">
        <h1 className="topbar__title" title={meta.title}>
          {meta.title}
        </h1>
        <p className="topbar__subtitle hide-tablet">{meta.subtitle}</p>
        {/* The page names itself below; on a desktop the bar holds search, not a second title. */}
        <Input
          className="topbar__search hide-tablet"
          placeholder="Tìm tài liệu, câu hỏi…"
          prefix={<SearchOutlined />}
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          onPressEnter={() => {
            const value = query.trim()
            if (!value) return
            navigate(`/search?q=${encodeURIComponent(value)}`)
            setQuery('')
          }}
          allowClear
          aria-label="Tìm kiếm nhanh"
        />
      </div>
      <div className="topbar__actions">
        {DEMO_MODE ? (
          <Tooltip title="Một số phân hệ dùng dữ liệu mô phỏng (MSW).">
            <Tag color="gold" className="hide-tablet" style={{ margin: 0 }}>
              Demo
            </Tag>
          </Tooltip>
        ) : null}
        {/*
          A drawer with a mask, not a popover: it closes only on its mask or X.
          A popover closes on any outside mousedown, and some browser extensions
          send those to the page, so the bell looked dead on such machines.
        */}
        <button
          type="button"
          className="topbar__icon-btn"
          aria-label="Thông báo"
          aria-haspopup="dialog"
          aria-expanded={notifOpen}
          onClick={() => setNotifOpen(true)}
        >
          <Badge count={unread} size="small" offset={[-2, 2]}>
            <BellOutlined />
          </Badge>
        </button>
        <Drawer
          title="Thông báo"
          placement="right"
          size={400}
          open={notifOpen}
          onClose={() => setNotifOpen(false)}
          styles={{ body: { padding: 0 } }}
        >
          {notificationContent}
        </Drawer>
        {/* Same reason as the bell: a drawer, not a dropdown that any stray mousedown closes. */}
        <button
          type="button"
          className="topbar__user"
          aria-haspopup="dialog"
          aria-expanded={accountOpen}
          onClick={() => setAccountOpen(true)}
        >
          <Avatar
            size={30}
            style={{ background: 'var(--brand-700)', fontSize: 11, fontWeight: 600 }}
          >
            {initials(session.fullName)}
          </Avatar>
          <span className="topbar__user-meta">
            <span className="topbar__user-name">{session.fullName}</span>
            <span className="topbar__user-role">{ROLE_LABELS[session.role]}</span>
          </span>
        </button>
        <Drawer
          title="Tài khoản"
          placement="right"
          size={340}
          open={accountOpen}
          onClose={() => setAccountOpen(false)}
        >
          <div className="account-panel">
            <Avatar size={56} style={{ background: 'var(--brand-700)', fontSize: 18, fontWeight: 600 }}>
              {initials(session.fullName)}
            </Avatar>
            <div className="account-panel__name">{session.fullName}</div>
            <div className="account-panel__email">{session.email}</div>
            {meQuery.data?.position || meQuery.data?.department ? (
              <div className="account-panel__job">
                {[meQuery.data.position, meQuery.data.department].filter(Boolean).join(' · ')}
              </div>
            ) : null}
            <Tag color="blue">{ROLE_LABELS[session.role]}</Tag>
            <div className="account-panel__actions">
              <Button
                block
                icon={<UserOutlined />}
                onClick={() => {
                  setAccountOpen(false)
                  navigate('/profile')
                }}
              >
                Hồ sơ cá nhân
              </Button>
              <Button
                block
                icon={<LockOutlined />}
                onClick={() => {
                  setAccountOpen(false)
                  setPasswordOpen(true)
                }}
              >
                Đổi mật khẩu
              </Button>
              <Button
                block
                icon={<AppstoreOutlined />}
                onClick={() => {
                  setAccountOpen(false)
                  navigate('/dashboard')
                }}
              >
                Tổng quan
              </Button>
              <Button block danger icon={<LogoutOutlined />} onClick={signOut}>
                Đăng xuất
              </Button>
            </div>
          </div>
        </Drawer>
        <ChangePasswordModal open={passwordOpen} onClose={() => setPasswordOpen(false)} />
      </div>
    </header>
  )
}
