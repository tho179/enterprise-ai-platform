import { SafetyCertificateOutlined } from '@ant-design/icons'
import { Alert, Button } from 'antd'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '@/auth/AuthContext'
import { ChangePasswordForm } from '@/components/account/ChangePasswordForm'
import { defaultRouteForRole } from '@/lib/constants'
import { usePageTitle } from '@/lib/usePageTitle'

/**
 * First sign-in with a password the administrator set (ADR 0012): nothing else
 * is reachable until the person chooses their own.
 */
export function ChangePasswordPage() {
  usePageTitle('Đổi mật khẩu')
  const { session, logout } = useAuth()
  const navigate = useNavigate()

  if (!session) return <Navigate to="/login" replace />
  // Also right after a successful change: the session update re-renders this page first.
  if (!session.mustChangePassword) return <Navigate to={defaultRouteForRole(session.role)} replace />

  return (
    <div className="first-password">
      <div className="login-card first-password__card">
        <div className="first-password__icon">
          <SafetyCertificateOutlined />
        </div>
        <h2 className="login-card__title">Đặt mật khẩu của bạn</h2>
        <p className="login-card__desc">
          Xin chào <strong>{session.fullName}</strong>. Mật khẩu hiện tại do quản trị viên cấp,
          hãy đổi sang mật khẩu riêng trước khi bắt đầu làm việc.
        </p>
        <Alert
          type="warning"
          showIcon
          style={{ marginBottom: 16 }}
          title="Sau khi đổi, các phiên đăng nhập khác dùng mật khẩu cũ sẽ bị đăng xuất."
        />
        <ChangePasswordForm
          currentLabel="Mật khẩu được cấp"
          submitLabel="Lưu mật khẩu và vào hệ thống"
          onChanged={(next) => navigate(defaultRouteForRole(next.role), { replace: true })}
        />
        <Button
          type="link"
          block
          style={{ marginTop: 8 }}
          onClick={() => {
            logout()
            navigate('/login', { replace: true })
          }}
        >
          Đăng xuất
        </Button>
      </div>
    </div>
  )
}
