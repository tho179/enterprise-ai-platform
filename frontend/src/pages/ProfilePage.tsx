import {
  ApartmentOutlined,
  CalendarOutlined,
  IdcardOutlined,
  LockOutlined,
  MailOutlined,
  PhoneOutlined,
  UserOutlined,
} from '@ant-design/icons'
import { App as AntApp, Avatar, Button, Form, Input, Skeleton } from 'antd'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import type { ReactNode } from 'react'
import { useLocation } from 'react-router-dom'
import { profileApi } from '@/api/profile'
import { ChangePasswordForm } from '@/components/account/ChangePasswordForm'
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
      <span className="profile-field__label">{label}</span>
      <span className="profile-field__value">{value || <span className="muted">Chưa cập nhật</span>}</span>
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
  const { hash } = useLocation()

  // "Đổi mật khẩu" in the account drawer opens this page at the password card.
  useEffect(() => {
    if (hash === '#doi-mat-khau' && profile) {
      document.getElementById('doi-mat-khau')?.scrollIntoView({ block: 'start' })
    }
  }, [hash, profile])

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

      {profileQuery.isError ? (
        <ErrorState message="Không tải được hồ sơ." onRetry={() => profileQuery.refetch()} />
      ) : (
        <div className="profile-grid">
          <section className="panel profile-card">
            {!profile ? (
              <Skeleton active avatar paragraph={{ rows: 6 }} />
            ) : (
              <>
                <div className="profile-card__head">
                  <Avatar size={64} style={{ background: 'var(--brand-700)', fontSize: 20, fontWeight: 600 }}>
                    {initials(profile.fullName)}
                  </Avatar>
                  <div>
                    <div className="profile-card__name">{profile.fullName}</div>
                    <div className="profile-card__sub">
                      {profile.position || 'Chưa có chức vụ'}
                      {profile.department ? ` · ${profile.department}` : ''}
                    </div>
                    <RoleTag role={profile.role} />
                  </div>
                </div>
                <div className="profile-fields">
                  <Field icon={<UserOutlined />} label="Họ và tên" value={profile.fullName} />
                  <Field icon={<MailOutlined />} label="Email đăng nhập" value={profile.email} />
                  <Field icon={<IdcardOutlined />} label="Chức vụ" value={profile.position} />
                  <Field icon={<ApartmentOutlined />} label="Phòng ban" value={profile.department} />
                  <Field icon={<UserOutlined />} label="Quản lý trực tiếp" value={profile.managerName} />
                  <Field icon={<CalendarOutlined />} label="Ngày cấp tài khoản" value={formatDate(profile.createdAt)} />
                  <Field
                    icon={<LockOutlined />}
                    label="Đổi mật khẩu lần cuối"
                    value={profile.passwordChangedAt ? formatDateTime(profile.passwordChangedAt) : null}
                  />
                </div>
                <Form
                  form={phoneForm}
                  layout="vertical"
                  requiredMark={false}
                  className="profile-phone"
                  onFinish={(values) => phoneMutation.mutate(values.phone?.trim() ?? '')}
                >
                  <Form.Item
                    label="Số điện thoại"
                    name="phone"
                    rules={[{ pattern: /^$|^[0-9+ ().-]{6,30}$/, message: 'Số điện thoại không hợp lệ.' }]}
                    extra={<span className="muted text-sm">Thông tin duy nhất bạn tự cập nhật.</span>}
                  >
                    <Input prefix={<PhoneOutlined />} placeholder="Ví dụ: 0912 345 678" allowClear />
                  </Form.Item>
                  <Button htmlType="submit" loading={phoneMutation.isPending}>
                    Lưu số điện thoại
                  </Button>
                </Form>
              </>
            )}
          </section>

          <section className="panel profile-card" id="doi-mat-khau">
            <h3 className="panel__title">
              <LockOutlined /> Đổi mật khẩu
            </h3>
            <p className="muted text-sm" style={{ marginTop: 0 }}>
              Sau khi đổi, các phiên đăng nhập khác (máy khác, trình duyệt khác) sẽ bị đăng xuất.
            </p>
            <ChangePasswordForm
              onChanged={() => {
                void message.success('Đã đổi mật khẩu.')
                void queryClient.invalidateQueries({ queryKey: ['me'] })
              }}
            />
          </section>
        </div>
      )}
    </div>
  )
}
