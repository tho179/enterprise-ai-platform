import { useEffect, useState } from 'react'
import { ArrowRightOutlined, LockOutlined, MailOutlined } from '@ant-design/icons'
import { Alert, Button, Form, Input, Modal, Result, Tag, Typography } from 'antd'
import { useNavigate } from 'react-router-dom'
import { FORGOT_PASSWORD_SENT, authApi } from '@/api/auth'
import { loginErrorMessage, normalizeError } from '@/api/errors'
import { useAuth } from '@/auth/AuthContext'
import { DEMO_MODE, ROLE_LABELS, defaultRouteForRole } from '@/lib/constants'
import { usePageTitle } from '@/lib/usePageTitle'
import { demoAccounts, demoUsers } from '@/mocks/fixtures'

interface LoginFormValues {
  email: string
  password: string
}

const DEMO_PASSWORD = 'Demo@123'

export function LoginPage() {
  usePageTitle('Đăng nhập')
  const [form] = Form.useForm<LoginFormValues>()
  const { session, login } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [forgotOpen, setForgotOpen] = useState(false)
  const [forgotSent, setForgotSent] = useState<string | null>(null)
  const [forgotBusy, setForgotBusy] = useState(false)
  const [forgotForm] = Form.useForm<{ email: string; note?: string }>()

  // "Quên mật khẩu" (ADR 0012): the request goes to the administrators, who verify
  // the person outside the system and give a temporary password.
  const openForgot = () => {
    forgotForm.setFieldsValue({ email: form.getFieldValue('email') || '', note: '' })
    setForgotSent(null)
    setForgotOpen(true)
  }

  const sendForgot = async (values: { email: string; note?: string }) => {
    setForgotBusy(true)
    try {
      setForgotSent(await authApi.forgotPassword(values.email, values.note))
    } catch {
      // one answer whatever happened, as the server gives
      setForgotSent(FORGOT_PASSWORD_SENT)
    } finally {
      setForgotBusy(false)
    }
  }

  // Every sign-in lands on the overview. Returning to the page the last session
  // was on sent the next person, with another role, to a page they may not open.
  useEffect(() => {
    if (session) {
      navigate(defaultRouteForRole(session.role), { replace: true })
    }
  }, [session, navigate])

  const handleSubmit = async (values: LoginFormValues) => {
    setSubmitting(true)
    setError(null)
    try {
      const next = await login(values.email, values.password)
      navigate(defaultRouteForRole(next.role), { replace: true })
    } catch (caught) {
      setError(loginErrorMessage(normalizeError(caught)))
    } finally {
      setSubmitting(false)
    }
  }

  // One centred card on a blurred office background (assets/login-background.jpg,
  // drawn by scripts/make-login-background.py).
  return (
    <div className="login-page">
      <main className="login-card login-card--panel">
        <div className="login-card__brand">
          <span className="login-card__logo" aria-hidden="true">E</span>
          <span>
            <span className="login-card__product">EAKWP</span>
            <span className="login-card__tagline">Tri thức doanh nghiệp</span>
          </span>
        </div>
        <h2 className="login-card__title">Đăng nhập</h2>
        <p className="login-card__desc">
          Sử dụng tài khoản doanh nghiệp để truy cập không gian làm việc.
        </p>

        {error ? (
          <Alert
            type="error"
            showIcon
            title={error}
            style={{ marginBottom: 16 }}
            closable
            onClose={() => setError(null)}
          />
        ) : null}

        <Form
          form={form}
          layout="vertical"
          requiredMark={false}
          onFinish={handleSubmit}
          initialValues={{ email: '', password: '' }}
        >
          <Form.Item
            label="Email"
            name="email"
            rules={[
              { required: true, message: 'Vui lòng nhập email.' },
              { type: 'email', message: 'Email không hợp lệ.' },
            ]}
          >
            <Input
              size="large"
              prefix={<MailOutlined />}
              placeholder="ten.ban@congty.vn"
              autoComplete="username"
              aria-label="Email"
            />
          </Form.Item>
          <Form.Item
            label="Mật khẩu"
            name="password"
            rules={[
              { required: true, message: 'Vui lòng nhập mật khẩu.' },
              { min: 6, message: 'Mật khẩu tối thiểu 6 ký tự.' },
            ]}
          >
            <Input.Password
              size="large"
              prefix={<LockOutlined />}
              placeholder="Nhập mật khẩu"
              autoComplete="current-password"
              aria-label="Mật khẩu"
            />
          </Form.Item>
          <div className="login-card__forgot">
            <Button type="link" size="small" onClick={openForgot}>
              Quên mật khẩu?
            </Button>
          </div>
          <Button
            type="primary"
            htmlType="submit"
            size="large"
            block
            loading={submitting}
            icon={<ArrowRightOutlined />}
            iconPlacement="end"
          >
            Đăng nhập
          </Button>
        </Form>

        {DEMO_MODE ? (
          <div className="login-card__demo">
            <div className="row" style={{ justifyContent: 'space-between' }}>
              <strong style={{ color: 'var(--text-2)', fontSize: 12 }}>
                Tài khoản demo
              </strong>
              <Tag color="gold" style={{ margin: 0 }}>
                Mật khẩu: {DEMO_PASSWORD}
              </Tag>
            </div>
            <div className="demo-account-list">
              {demoAccounts.map((account) => {
                const user = demoUsers.find((item) => item.id === account.userId)
                if (!user) return null
                return (
                  <button
                    key={account.email}
                    type="button"
                    className="demo-account"
                    onClick={() => {
                      form.setFieldsValue({
                        email: account.email,
                        password: DEMO_PASSWORD,
                      })
                      setError(null)
                    }}
                  >
                    <span>
                      <span className="demo-account__email">{account.email}</span>
                      <span className="demo-account__name">{user.fullName}</span>
                    </span>
                    <Tag style={{ margin: 0 }}>{ROLE_LABELS[user.role]}</Tag>
                  </button>
                )
              })}
            </div>
          </div>
        ) : null}

        <p className="login-card__provision">
          Chưa có tài khoản? Tài khoản do quản trị viên cấp, hãy liên hệ bộ phận IT.
        </p>

        <Typography.Paragraph className="login-card__meta">
          Bằng việc đăng nhập, bạn đồng ý tuân thủ chính sách an toàn thông tin và
          quy định sử dụng dữ liệu nội bộ của công ty.
        </Typography.Paragraph>
      </main>
      <Modal
        title="Quên mật khẩu"
        open={forgotOpen}
        onCancel={() => setForgotOpen(false)}
        footer={null}
        destroyOnHidden
      >
        {forgotSent ? (
          <Result
            status="success"
            title="Đã gửi yêu cầu"
            subTitle={forgotSent}
            extra={
              <Button type="primary" onClick={() => setForgotOpen(false)}>
                Đóng
              </Button>
            }
          />
        ) : (
          <Form form={forgotForm} layout="vertical" requiredMark={false} onFinish={sendForgot}>
            <p className="muted" style={{ marginTop: 0 }}>
              Tài khoản do quản trị viên cấp. Gửi yêu cầu, quản trị viên sẽ xác minh bạn (qua số điện thoại trong
              hồ sơ hoặc gặp trực tiếp) và cấp mật khẩu tạm; bạn đặt mật khẩu mới ở lần đăng nhập tới.
            </p>
            <Form.Item
              label="Email đăng nhập"
              name="email"
              rules={[
                { required: true, message: 'Vui lòng nhập email.' },
                { type: 'email', message: 'Email không hợp lệ.' },
              ]}
            >
              <Input prefix={<MailOutlined />} placeholder="ten.ban@congty.vn" aria-label="Email cần đặt lại mật khẩu" />
            </Form.Item>
            <Form.Item label="Lời nhắn cho quản trị viên (không bắt buộc)" name="note" rules={[{ max: 500 }]}>
              <Input.TextArea rows={3} maxLength={500} placeholder="Ví dụ: số máy lẻ hoặc giờ có thể liên hệ" />
            </Form.Item>
            <Button type="primary" htmlType="submit" block loading={forgotBusy}>
              Gửi yêu cầu đặt lại mật khẩu
            </Button>
          </Form>
        )}
      </Modal>
      <footer className="login-page__foot">EAKWP Console v1.0 · Enterprise AI Knowledge Workspace</footer>
    </div>
  )
}
