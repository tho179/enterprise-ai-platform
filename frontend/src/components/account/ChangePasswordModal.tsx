import { LockOutlined } from '@ant-design/icons'
import { App as AntApp, Modal } from 'antd'
import { useQueryClient } from '@tanstack/react-query'
import { ChangePasswordForm } from '@/components/account/ChangePasswordForm'

/**
 * The password form appears only when the person asks for it ("Đổi mật khẩu"),
 * in a modal with a mask: it closes on Hủy / X, never on a stray click.
 */
export function ChangePasswordModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  return (
    <Modal
      title={
        <span>
          <LockOutlined /> Đổi mật khẩu
        </span>
      }
      open={open}
      onCancel={onClose}
      footer={null}
      maskClosable={false}
      destroyOnHidden
      width={440}
    >
      <p className="muted text-sm" style={{ marginTop: 0 }}>
        Sau khi đổi, các phiên đăng nhập khác (máy khác, trình duyệt khác) sẽ bị đăng xuất.
      </p>
      <ChangePasswordForm
        onChanged={() => {
          void message.success('Đã đổi mật khẩu.')
          void queryClient.invalidateQueries({ queryKey: ['me'] })
          onClose()
        }}
      />
    </Modal>
  )
}
