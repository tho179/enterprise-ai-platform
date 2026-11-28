import {
  ApartmentOutlined,
  CalendarOutlined,
  IdcardOutlined,
  LockOutlined,
  MailOutlined,
  PhoneOutlined,
  SafetyCertificateOutlined,
  TeamOutlined,
  UserOutlined,
} from '@ant-design/icons'
import { App as AntApp, Avatar, Button, Form, Input, Skeleton } from 'antd'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { profileApi } from '@/api/profile'
import { ChangePasswordModal } from '@/components/account/ChangePasswordModal'
import { PageHeader } from '@/components/ui/PageHeader'
import { ErrorState } from '@/components/ui/States'
import { RoleTag } from '@/components/ui/Tags'
import { formatDate, formatDateTime } from '@/lib/dates'
import { initials } from '@/lib/format'
import { usePageTitle } from '@/lib/usePageTitle'

function Field({ icon, label, value }: { icon: ReactNode; label: string; value?: ReactNode }) {
  return (
    <div className="profile-field">
      <span className="profile-field__icon">{icon}</span>
      <span className="profile-field__text">
        <span className="profile-field__label">{label}</span>
        <span className="profile-field__value">{value || <span className="muted">Chưa cập nhật</span>}</span>
      </span>
    </div>
  )
}

export function ProfilePage() {
  usePageTitle('Hồ sơ cá nhân')
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const [phoneForm] = Form.useForm<{ phone: string }>()
  const profileQuery = useQuery({ queryKey: ['me'], queryFn: profileApi.me })
  const profile = profileQuery.data
  const [passwordOpen, setPasswordOpen] = useState(false)

  useEffect(() => {
    if (profile) phoneForm.setFieldsValue({ phone: profile.phone ?? '' })
  }, [profile, phoneForm])

  const phoneMutation = useMutation({
    mutationFn: (phone: string) => profileApi.update(phone),
    onSuccess: (next) => {
      queryClient.setQueryData(['me'], next)
      void message.success('Đã lưu số điện thoại.')
    },
    onError: (error) => void message.error(error.message),
  })

  return (
    <div>
      <PageHeader
        title="Hồ sơ cá nhân"
        description="Thông tin tài khoản của bạn. Họ tên, chức vụ và phòng ban do quản trị viên cập nhật."
      />
      <ChangePasswordModal open={passwordOpen} onClose={() => setPasswordOpen(false)} />

      {profileQuery.isError ? (
        <ErrorState message="Không tải được hồ sơ." onRetry={() => profileQuery.refetch()} />
      ) : !profile ? (
        <div className="profile-layout">
          <section className="panel profile-id">
            <Skeleton active avatar paragraph={{ rows: 4 }} />
          </section>
          <section className="panel profile-card">
            <Skeleton active paragraph={{ rows: 6 }} />
          </section>
        </div>
      ) : (
        <div className="profile-layout">
          {/* Left: who you are, and the password action. */}
          <section className="panel profile-id">
            <Avatar size={88} style={{ background: 'var(--brand-700)', fontSize: 28, fontWeight: 600 }}>
              {initials(profile.fullName)}
            </Avatar>
            <div className="profile-id__name">{profile.fullName}</div>
            <div className="profile-id__job">
              {[profile.position, profile.department].filter(Boolean).join(' · ') || 'Chưa có chức vụ'}
            </div>
            <RoleTag role={profile.role} />
            <div className="profile-id__email">
              <MailOutlined /> {profile.email}
            </div>

            <div className="profile-id__security">
              <div className="profile-id__security-title">
                <SafetyCertificateOutlined /> Bảo mật
              </div>
              <div className="profile-id__security-row">
                <span className="muted">Đổi mật khẩu lần cuối</span>
                <strong>{profile.passwordChangedAt ? formatDateTime(profile.passwordChangedAt) : 'Chưa đổi'}</strong>
              </div>
              <Button block icon={<LockOutlined />} onClick={() => setPasswordOpen(true)}>
                Đổi mật khẩu
              </Button>
            </div>
          </section>

          {/* Right: work details (kept by the administrator) and the phone (yours). */}
          <div className="profile-main">
            <section className="panel profile-card">
              <h3 className="profile-card__title">Thông tin công việc</h3>
              <div className="profile-fields">
                <Field icon={<UserOutlined />} label="Họ và tên" value={profile.fullName} />
                <Field icon={<MailOutlined />} label="Email đăng nhập" value={profile.email} />
                <Field icon={<IdcardOutlined />} label="Chức vụ" value={profile.position} />
                <Field icon={<ApartmentOutlined />} label="Phòng ban" value={profile.department} />
                <Field icon={<TeamOutlined />} label="Quản lý trực tiếp" value={profile.managerName} />
                <Field icon={<CalendarOutlined />} label="Ngày cấp tài khoản" value={formatDate(profile.createdAt)} />
              </div>
              <p className="profile-card__note">
                Cần sửa họ tên, chức vụ hoặc phòng ban? Liên hệ quản trị viên.
              </p>
            </section>

            <section className="panel profile-card">
              <h3 className="profile-card__title">Liên hệ</h3>
              <Form
                form={phoneForm}
                layout="vertical"
                requiredMark={false}
                onFinish={(values) => phoneMutation.mutate(values.phone?.trim() ?? '')}
              >
                <Form.Item
                  label="Số điện thoại"
                  extra={<span className="muted text-sm">Thông tin duy nhất bạn tự cập nhật.</span>}
                  style={{ marginBottom: 0 }}
                >
                  <div className="profile-phone">
                    <Form.Item
                      name="phone"
                      noStyle
                      rules={[{ pattern: /^$|^[0-9+ ().-]{6,30}$/, message: 'Số điện thoại không hợp lệ.' }]}
                    >
                      <Input prefix={<PhoneOutlined />} placeholder="Ví dụ: 0912 345 678" allowClear />
                    </Form.Item>
                    <Button type="primary" htmlType="submit" loading={phoneMutation.isPending}>
                      Lưu
                    </Button>
                  </div>
                </Form.Item>
              </Form>
            </section>
          </div>
        </div>
      )}
    </div>
  )
}
