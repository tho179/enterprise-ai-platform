import { App as AntApp, Form, Input, Modal } from 'antd'
import type { Dayjs } from 'dayjs'
import dayjs from 'dayjs'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { evaluationsApi, type Period, type PeriodInput } from '@/api/evaluations'
import { StableDatePicker, StableRangePicker } from '@/components/ui/StablePicker'

interface Values {
  name: string
  range: [Dayjs, Dayjs]
  selfDue: Dayjs
  reviewDue: Dayjs
}

const iso = (day: Dayjs) => day.format('YYYY-MM-DD')

/** Opens a period: everyone gets an evaluation with the criteria of their department. */
export function PeriodForm({ open, onClose, onOpened }: { open: boolean; onClose: () => void; onOpened: (period: Period) => void }) {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const [form] = Form.useForm<Values>()
  const mutation = useMutation({
    mutationFn: (input: PeriodInput) => evaluationsApi.openPeriod(input),
    onSuccess: (period) => {
      message.success(`Đã mở kỳ ${period.name} và thông báo cho nhân viên.`)
      void queryClient.invalidateQueries({ queryKey: ['evaluations'] })
      form.resetFields()
      onOpened(period)
    },
    onError: (error) => message.error(error.message),
  })
  const required = [{ required: true, message: 'Vui lòng chọn ngày.' }]
  return (
    <Modal
      title="Mở kỳ đánh giá"
      open={open}
      onCancel={onClose}
      okText="Mở kỳ"
      cancelText="Hủy"
      confirmLoading={mutation.isPending}
      onOk={() => form.submit()}
      destroyOnHidden
    >
      <Form
        form={form}
        layout="vertical"
        requiredMark={false}
        onFinish={({ name, range, selfDue, reviewDue }) =>
          mutation.mutate({ name, startDate: iso(range[0]), endDate: iso(range[1]), selfDue: iso(selfDue), reviewDue: iso(reviewDue) })
        }
      >
        <Form.Item name="name" label="Tên kỳ" rules={[{ required: true, whitespace: true, message: 'Vui lòng nhập tên kỳ đánh giá.' }]}>
          <Input maxLength={120} placeholder="Ví dụ: Quý 4 năm 2026" />
        </Form.Item>
        <Form.Item name="range" label="Thời gian được đánh giá" rules={required}>
          <StableRangePicker format="DD/MM/YYYY" style={{ width: '100%' }} />
        </Form.Item>
        <Form.Item name="selfDue" label="Hạn nhân viên tự đánh giá" rules={required} extra="Từ ngày kết thúc kỳ trở đi.">
          <StableDatePicker format="DD/MM/YYYY" disabledDate={(day) => day.isBefore(dayjs(), 'day')} />
        </Form.Item>
        <Form.Item name="reviewDue" label="Hạn quản lý chấm" rules={required}>
          <StableDatePicker format="DD/MM/YYYY" disabledDate={(day) => day.isBefore(dayjs(), 'day')} />
        </Form.Item>
      </Form>
    </Modal>
  )
}
