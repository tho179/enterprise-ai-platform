import { LockOutlined } from '@ant-design/icons'
import { Alert, Button, Form, Input } from 'antd'
import { useState } from 'react'
import type { AuthSession } from '@/api/types'
import { PASSWORD_RULES, profileApi } from '@/api/profile'
import { useAuth } from '@/auth/AuthContext'

interface Values {
  currentPassword: string
  newPassword: string
  confirmPassword: string
}

/**
 * Current password, new password twice. On success the new token replaces the
 * old one (sessions opened before the change end on the server).
 */
export function ChangePasswordForm({
  currentLabel = 'Mật khẩu hiện tại',
  submitLabel = 'Đổi mật khẩu',
  onChanged,
}: {
  currentLabel?: string
  submitLabel?: string
  onChanged?: (session: AuthSession) => void
}) {
  const [form] = Form.useForm<Values>()
  const { replaceSession } = useAuth()
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const submit = async (values: Values) => {
    setSaving(true)
    setError(null)
    try {
      const next = await profileApi.changePassword(values.currentPassword, values.newPassword)
      replaceSession(next)
      form.resetFields()
      onChanged?.(next)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Không đổi được mật khẩu.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Form form={form} layout="vertical" requiredMark={false} onFinish={submit} className="password-form">
      {error ? (
        <Alert type="error" showIcon title={error} style={{ marginBottom: 16 }} closable onClose={() => setError(null)} />
      ) : null}
      <Form.Item
        label={currentLabel}
        name="currentPassword"
        rules={[{ required: true, message: 'Nhập mật khẩu hiện tại.' }]}
      >
        <Input.Password prefix={<LockOutlined />} autoComplete="current-password" />
      </Form.Item>
      <Form.Item
        label="Mật khẩu mới"
        name="newPassword"
        extra={<span className="muted text-sm">{PASSWORD_RULES.hint}</span>}
        rules={[
          { required: true, message: 'Nhập mật khẩu mới.' },
          { min: PASSWORD_RULES.minLength, message: `Tối thiểu ${PASSWORD_RULES.minLength} ký tự.` },
          { pattern: PASSWORD_RULES.pattern, message: 'Cần có cả chữ và số, không có khoảng trắng ở hai đầu.' },
          ({ getFieldValue }) => ({
            validator: async (_, value: string) => {
              if (value && value === getFieldValue('currentPassword')) {
                throw new Error('Mật khẩu mới phải khác mật khẩu hiện tại.')
              }
            },
          }),
        ]}
      >
        <Input.Password prefix={<LockOutlined />} autoComplete="new-password" />
      </Form.Item>
      <Form.Item
        label="Nhập lại mật khẩu mới"
        name="confirmPassword"
        dependencies={['newPassword']}
        rules={[
          { required: true, message: 'Nhập lại mật khẩu mới.' },
          ({ getFieldValue }) => ({
            validator: async (_, value: string) => {
              if (value && value !== getFieldValue('newPassword')) {
                throw new Error('Hai mật khẩu mới không khớp.')
              }
            },
          }),
        ]}
      >
        <Input.Password prefix={<LockOutlined />} autoComplete="new-password" />
      </Form.Item>
      <Button type="primary" htmlType="submit" loading={saving} block>
        {submitLabel}
      </Button>
    </Form>
  )
}
