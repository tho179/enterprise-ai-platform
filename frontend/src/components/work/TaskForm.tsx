import { useEffect, useState } from 'react'
import { App as AntApp, Form, Input, InputNumber, Modal, Select } from 'antd'
import dayjs from 'dayjs'
import type { Dayjs } from 'dayjs'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { TicketPriority } from '@/api/types'
import { tasksApi, type TaskInput, type WorkTask } from '@/api/work'
import { ChoiceButtons } from '@/components/ui/ChoiceButtons'
import { StableRangePicker } from '@/components/ui/StablePicker'
import { TICKET_PRIORITIES, TICKET_PRIORITY_LABELS } from '@/lib/constants'
import { useDebounced } from '@/lib/useDebounced'

interface Values {
  assigneeId: string
  title: string
  description?: string
  priority: TicketPriority
  range: [Dayjs, Dayjs]
  estimatedHours: number
}

/** Assign a new task, or correct one that has not been handed in yet. */
export function TaskForm({ open, task, onClose }: { open: boolean; task?: WorkTask; onClose: () => void }) {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const [form] = Form.useForm<Values>()
  const [search, setSearch] = useState('')
  const q = useDebounced(search)
  const peopleQuery = useQuery({
    queryKey: ['work', 'people', q],
    queryFn: () => tasksApi.people(q),
    enabled: open,
    placeholderData: keepPreviousData,
  })

  useEffect(() => {
    if (!open) return
    form.setFieldsValue(
      task
        ? {
            assigneeId: task.assignee.id,
            title: task.title,
            description: task.description ?? '',
            priority: task.priority,
            range: [dayjs(task.startDate), dayjs(task.dueDate)],
            estimatedHours: task.estimatedHours,
          }
        : { priority: 'MEDIUM', range: [dayjs(), dayjs().add(7, 'day')], estimatedHours: 8 },
    )
  }, [open, task, form])

  const close = () => {
    form.resetFields()
    setSearch('')
    onClose()
  }

  const mutation = useMutation({
    mutationFn: (input: TaskInput) => (task ? tasksApi.update(task.id, input) : tasksApi.create(input)),
    onSuccess: (saved) => {
      message.success(task ? 'Đã cập nhật công việc.' : `Đã giao việc cho ${saved.assignee.fullName}.`)
      void queryClient.invalidateQueries({ queryKey: ['work'] })
      close()
    },
    onError: (error) => message.error(error.message),
  })

  const people = peopleQuery.data ?? []
  // The current assignee stays selectable even when a search hides them.
  const options = task && !people.some((person) => person.id === task.assignee.id) ? [task.assignee, ...people] : people

  return (
    <Modal
      title={task ? 'Sửa công việc' : 'Giao việc'}
      open={open}
      onCancel={close}
      okText={task ? 'Lưu' : 'Giao việc'}
      cancelText="Hủy"
      confirmLoading={mutation.isPending}
      onOk={() => form.submit()}
      destroyOnHidden
    >
      <Form
        form={form}
        layout="vertical"
        requiredMark={false}
        onFinish={({ range, ...values }) =>
          mutation.mutate({
            ...values,
            startDate: range[0].format('YYYY-MM-DD'),
            dueDate: range[1].format('YYYY-MM-DD'),
          })
        }
      >
        <Form.Item name="assigneeId" label="Người thực hiện" rules={[{ required: true, message: 'Vui lòng chọn người nhận việc.' }]}>
          <Select
            showSearch={{ filterOption: false, onSearch: setSearch }}
            placeholder="Tìm theo tên hoặc email"
            loading={peopleQuery.isFetching}
            notFoundContent="Không có nhân viên phù hợp trong phạm vi bạn quản lý"
            options={options.map((person) => ({
              value: person.id,
              label: [person.fullName, person.position, person.department].filter(Boolean).join(' · '),
            }))}
          />
        </Form.Item>
        <Form.Item name="title" label="Tên công việc" rules={[{ required: true, whitespace: true, message: 'Vui lòng nhập tên công việc.' }]}>
          <Input maxLength={200} />
        </Form.Item>
        <Form.Item name="description" label="Mô tả và yêu cầu kết quả">
          <Input.TextArea rows={4} maxLength={4000} />
        </Form.Item>
        <Form.Item name="range" label="Bắt đầu và hạn hoàn thành" rules={[{ required: true, message: 'Vui lòng chọn thời gian.' }]}>
          <StableRangePicker format="DD/MM/YYYY" allowClear={false} style={{ width: '100%' }} />
        </Form.Item>
        <Form.Item
          name="estimatedHours"
          label="Giờ ước lượng"
          rules={[{ required: true, message: 'Vui lòng nhập số giờ ước lượng.' }]}
          extra="Dùng để so với giờ thực tế khi công việc hoàn thành."
        >
          <InputNumber min={0.5} max={1000} step={0.5} decimalSeparator="," style={{ width: 160 }} />
        </Form.Item>
        <Form.Item name="priority" label="Mức ưu tiên" rules={[{ required: true }]}>
          <PriorityChoice />
        </Form.Item>
      </Form>
    </Modal>
  )
}

function PriorityChoice({ value, onChange }: { value?: TicketPriority; onChange?: (value: TicketPriority) => void }) {
  return (
    <ChoiceButtons<TicketPriority>
      ariaLabel="Mức ưu tiên"
      size="middle"
      value={value}
      onChange={(next) => next && onChange?.(next)}
      options={TICKET_PRIORITIES.map((priority) => ({ value: priority, label: TICKET_PRIORITY_LABELS[priority] }))}
    />
  )
}
