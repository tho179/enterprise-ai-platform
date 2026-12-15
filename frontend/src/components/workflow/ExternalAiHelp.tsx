import { useState } from 'react'
import { App as AntApp, Alert, Button, Form, Input, Modal, Tag } from 'antd'
import { GlobalOutlined, WarningOutlined } from '@ant-design/icons'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ticketsApi } from '@/api/tickets'
import type { ExternalHelp, Ticket } from '@/api/types'

interface ExternalAiHelpProps {
  ticket: Ticket
  /** The knowledge base has no document for this incident: make the button stand out. */
  prominent: boolean
}

/**
 * When the knowledge base does not help, the IT staff may ask an outside AI. They
 * see and edit the masked text before it leaves the company, and the answer is
 * marked as unverified: it is general knowledge, not a company document.
 */
export function ExternalAiHelp({ ticket, prominent }: ExternalAiHelpProps) {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const [form] = Form.useForm<{ text: string; tried?: string }>()
  const [open, setOpen] = useState(false)
  const [help, setHelp] = useState<ExternalHelp | null>(null)

  const draft = useMutation({
    mutationFn: () => ticketsApi.externalHelpDraft(ticket.id),
    onSuccess: (text) => {
      form.setFieldsValue({ text, tried: '' })
      setOpen(true)
    },
    onError: (error) => message.error(error.message),
  })

  const ask = useMutation({
    mutationFn: (values: { text: string; tried?: string }) =>
      ticketsApi.askExternalAi(ticket.id, values.text.trim(), values.tried?.trim() ?? ''),
    onSuccess: (result) => {
      setHelp(result)
      setOpen(false)
      void queryClient.invalidateQueries({ queryKey: ['ticket-history'] })
    },
    onError: (error) => message.error(error.message),
  })

  return (
    <div className="stack" style={{ gap: 10, alignItems: 'flex-start' }}>
      <Button
        icon={<GlobalOutlined />}
        type={prominent ? 'primary' : 'default'}
        ghost={prominent}
        loading={draft.isPending}
        onClick={() => draft.mutate()}
      >
        {help ? 'Hỏi lại AI bên ngoài' : 'Hỏi AI bên ngoài'}
      </Button>

      {help ? (
        <div className="stack" style={{ gap: 10, width: '100%' }}>
          <Alert
            type="warning"
            showIcon
            title="Gợi ý từ AI bên ngoài, chưa kiểm chứng"
            description={`Kiến thức chung của mô hình ${help.model}, không phải tài liệu của công ty. Kiểm tra trước khi làm theo.`}
          />
          {help.causes.length > 0 ? (
            <div>
              <div className="muted text-sm">Nguyên nhân có thể</div>
              <ul style={{ margin: '6px 0 0', paddingLeft: 20 }}>
                {help.causes.map((cause) => (
                  <li key={cause}>{cause}</li>
                ))}
              </ul>
            </div>
          ) : null}
          <div className="suggestion-steps">
            {help.steps.map((step, index) => (
              <div key={step.text} className="suggestion-step">
                <span className="suggestion-step__index">{index + 1}</span>
                <span className="suggestion-step__text">
                  {step.text}{' '}
                  {step.risk === 'careful' ? (
                    <Tag color="orange" icon={<WarningOutlined />}>
                      Cẩn thận
                    </Tag>
                  ) : null}
                </span>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      <Modal
        title="Hỏi AI bên ngoài"
        open={open}
        onCancel={() => !ask.isPending && setOpen(false)}
        okText="Gửi"
        cancelText="Hủy"
        confirmLoading={ask.isPending}
        onOk={() => form.submit()}
        destroyOnHidden
        forceRender
      >
        <Alert
          type="info"
          showIcon
          style={{ marginBottom: 14 }}
          title="Nội dung dưới đây sẽ được gửi ra ngoài công ty"
          description="Email, số điện thoại, địa chỉ IP, tên máy chủ và mật khẩu đã được che. Hãy đọc lại và xóa những gì không nên gửi."
        />
        <Form form={form} layout="vertical" requiredMark={false} onFinish={(values) => ask.mutate(values)}>
          <Form.Item
            label="Nội dung gửi"
            name="text"
            rules={[{ required: true, whitespace: true, message: 'Vui lòng nhập nội dung.' }]}
          >
            <Input.TextArea rows={7} maxLength={6000} />
          </Form.Item>
          <Form.Item label="Đã thử (không bắt buộc)" name="tried">
            <Input.TextArea
              rows={3}
              maxLength={2000}
              placeholder="Ví dụ: đã khởi động lại máy, đã thử mạng khác"
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
