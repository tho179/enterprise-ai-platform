import { useState } from 'react'
import { App as AntApp, Button, Form, Input, Modal } from 'antd'
import { BookOutlined } from '@ant-design/icons'
import { useMutation } from '@tanstack/react-query'
import { documentsApi } from '@/api/documents'
import type { Ticket } from '@/api/types'

/** Starting text of a guide: what went wrong and how it was fixed, for the IT staff to complete. */
function guideDraft(ticket: Ticket): string {
  return `## Hiện tượng\n\n${ticket.description}\n\n## Cách xử lý\n\n${ticket.resolutionNote ?? ''}`
}

/** Turns the solution of a resolved ticket into a knowledge-base document, after an administrator's review. */
export function ProposeGuide({ ticket }: { ticket: Ticket }) {
  const { message } = AntApp.useApp()
  const [form] = Form.useForm<{ title: string; content: string }>()
  const [open, setOpen] = useState(false)

  const propose = useMutation({
    mutationFn: (values: { title: string; content: string }) =>
      documentsApi.proposeItGuide({ ticketCode: ticket.ticketCode, ...values }),
    onSuccess: () => {
      message.success('Đã gửi. Quản trị viên duyệt xong, AI sẽ dùng được tài liệu này.')
      setOpen(false)
    },
    onError: (error) => message.error(error.message),
  })

  return (
    <>
      <Button
        icon={<BookOutlined />}
        onClick={() => {
          form.setFieldsValue({ title: `Xử lý sự cố: ${ticket.title}`, content: guideDraft(ticket) })
          setOpen(true)
        }}
      >
        Đưa vào kho tri thức
      </Button>
      <Modal
        title="Đưa cách xử lý vào kho tri thức"
        open={open}
        onCancel={() => !propose.isPending && setOpen(false)}
        okText="Gửi duyệt"
        cancelText="Hủy"
        confirmLoading={propose.isPending}
        onOk={() => form.submit()}
        width={640}
        forceRender
      >
        <p className="muted text-sm" style={{ marginTop: 0 }}>
          Viết lại để người khác làm theo được và bỏ tên, email của người gửi. Chỉ bộ phận IT và quản trị viên xem
          được tài liệu này.
        </p>
        <Form form={form} layout="vertical" requiredMark={false} onFinish={(values) => propose.mutate(values)}>
          <Form.Item
            label="Tiêu đề"
            name="title"
            rules={[{ required: true, whitespace: true, message: 'Vui lòng nhập tiêu đề.' }]}
          >
            <Input maxLength={200} />
          </Form.Item>
          <Form.Item
            label="Nội dung"
            name="content"
            rules={[{ required: true, whitespace: true, message: 'Vui lòng nhập nội dung.' }]}
          >
            <Input.TextArea rows={12} maxLength={20000} />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}
