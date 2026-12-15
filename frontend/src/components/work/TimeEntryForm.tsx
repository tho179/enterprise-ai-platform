import { useEffect } from 'react'
import { App as AntApp, Form, Input, InputNumber, Modal, Select } from 'antd'
import dayjs from 'dayjs'
import type { Dayjs } from 'dayjs'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { timeApi, type Activity, type TimeEntry, type TimeEntryInput } from '@/api/work'
import { StableDatePicker } from '@/components/ui/StablePicker'
import { ACTIVITY_LABELS } from '@/lib/work'

interface Values {
  workDate: Dayjs
  hours: number
  activity: Activity
  workItemId?: string
  note?: string
}

/** Days back the server still accepts (TimeService.DAYS_BACK). */
const DAYS_BACK = 31

export function TimeEntryForm({ open, day, entry, onClose }: {
  open: boolean
  /** Day a new entry starts on. */
  day: string
  entry?: TimeEntry
  onClose: () => void
}) {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const [form] = Form.useForm<Values>()
  const activity = Form.useWatch('activity', form)
  const optionsQuery = useQuery({ queryKey: ['work', 'time-options'], queryFn: timeApi.options, enabled: open })
  const tickets = optionsQuery.data?.tickets ?? []
  const items = activity === 'TICKET' ? tickets : (optionsQuery.data?.tasks ?? [])
  const onItem = activity === 'TASK' || activity === 'TICKET'

  useEffect(() => {
    if (!open) return
    form.setFieldsValue(
      entry
        ? {
            workDate: dayjs(entry.workDate),
            hours: entry.hours,
            activity: entry.activity,
            workItemId: entry.workItem?.id,
            note: entry.note ?? '',
          }
        : { workDate: dayjs(day), hours: 8, activity: 'TASK' },
    )
  }, [open, day, entry, form])

  const close = () => {
    form.resetFields()
    onClose()
  }
  const mutation = useMutation({
    mutationFn: (input: TimeEntryInput) => timeApi.save(input, entry?.id),
    onSuccess: () => {
      message.success('Đã ghi giờ làm, chờ quản lý xác nhận.')
      void queryClient.invalidateQueries({ queryKey: ['work'] })
      close()
    },
    onError: (error) => message.error(error.message),
  })

  return (
    <Modal
      title={entry ? 'Sửa giờ làm' : 'Ghi giờ làm'}
      open={open}
      onCancel={close}
      okText="Lưu"
      cancelText="Hủy"
      confirmLoading={mutation.isPending}
      onOk={() => form.submit()}
      destroyOnHidden
    >
      <Form
        form={form}
        layout="vertical"
        requiredMark={false}
        onFinish={({ workDate, workItemId, ...values }) =>
          mutation.mutate({ ...values, workItemId: onItem ? workItemId : undefined, workDate: workDate.format('YYYY-MM-DD') })
        }
      >
        <div className="row" style={{ gap: 16, alignItems: 'flex-start' }}>
          <Form.Item name="workDate" label="Ngày" rules={[{ required: true, message: 'Vui lòng chọn ngày.' }]}>
            <StableDatePicker
              format="DD/MM/YYYY"
              allowClear={false}
              disabledDate={(date) => date.isAfter(dayjs(), 'day') || date.isBefore(dayjs().subtract(DAYS_BACK, 'day'), 'day')}
            />
          </Form.Item>
          <Form.Item name="hours" label="Số giờ" rules={[{ required: true, message: 'Vui lòng nhập số giờ.' }]}>
            <InputNumber min={0.25} max={12} step={0.25} decimalSeparator="," />
          </Form.Item>
        </div>
        <Form.Item name="activity" label="Loại công việc" rules={[{ required: true }]}>
          <Select
            onChange={() => form.setFieldValue('workItemId', undefined)}
            options={(Object.keys(ACTIVITY_LABELS) as Activity[])
              .filter((key) => key !== 'TICKET' || tickets.length > 0 || entry?.activity === 'TICKET')
              .map((key) => ({ value: key, label: ACTIVITY_LABELS[key] }))}
          />
        </Form.Item>
        {onItem ? (
          <Form.Item
            name="workItemId"
            label={activity === 'TICKET' ? 'Yêu cầu IT' : 'Công việc'}
            rules={[{ required: true, message: 'Vui lòng chọn một mục.' }]}
          >
            <Select
              showSearch={{ optionFilterProp: 'label' }}
              loading={optionsQuery.isLoading}
              notFoundContent="Bạn chưa có mục nào; hãy chọn loại công việc khác."
              options={items.map((item) => ({ value: item.id, label: item.title }))}
            />
          </Form.Item>
        ) : null}
        <Form.Item
          name="note"
          label={onItem ? 'Nội dung (không bắt buộc)' : 'Nội dung'}
          rules={onItem ? [] : [{ required: true, whitespace: true, message: 'Vui lòng ghi rõ nội dung công việc.' }]}
        >
          <Input.TextArea rows={2} maxLength={500} />
        </Form.Item>
      </Form>
    </Modal>
  )
}
