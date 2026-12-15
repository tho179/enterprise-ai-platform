import { useState } from 'react'
import { DeleteOutlined, PlusOutlined } from '@ant-design/icons'
import { App as AntApp, Button, Form, Input, Popconfirm, Table } from 'antd'
import type { TableProps } from 'antd'
import type { Dayjs } from 'dayjs'
import dayjs from 'dayjs'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { holidaysApi } from '@/api/holidays'
import type { PublicHoliday } from '@/api/holidays'
import { ChoiceButtons } from '@/components/ui/ChoiceButtons'
import { Panel } from '@/components/ui/Panel'
import { StableDatePicker } from '@/components/ui/StablePicker'
import { EmptyState, ErrorState } from '@/components/ui/States'
import { formatDate, weekdayLabel } from '@/lib/dates'

interface HolidayFormValues {
  day: Dayjs
  name: string
}

/** The paid holidays of a year. Everyone reads the list; the administrator edits it. */
export function HolidayCalendar({ editable }: { editable: boolean }) {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const [form] = Form.useForm<HolidayFormValues>()
  const thisYear = dayjs().year()
  const [year, setYear] = useState(thisYear)
  const query = useQuery({ queryKey: ['holidays', year], queryFn: () => holidaysApi.list(year) })

  const refresh = () => void queryClient.invalidateQueries({ queryKey: ['holidays'] })
  const addMutation = useMutation({
    mutationFn: holidaysApi.add,
    onSuccess: (holiday) => {
      message.success(`Đã thêm ${holiday.name} (${formatDate(holiday.day)}).`)
      form.resetFields()
      setYear(dayjs(holiday.day).year())
      refresh()
    },
    onError: (error) => message.error(error.message),
  })
  const removeMutation = useMutation({
    mutationFn: holidaysApi.remove,
    onSuccess: () => {
      message.success('Đã xóa ngày lễ.')
      refresh()
    },
    onError: (error) => message.error(error.message),
  })

  const columns: TableProps<PublicHoliday>['columns'] = [
    {
      title: 'Ngày',
      dataIndex: 'day',
      key: 'day',
      width: 220,
      render: (day: string) => `${weekdayLabel(day)}, ${formatDate(day)}`,
    },
    { title: 'Ngày lễ', dataIndex: 'name', key: 'name' },
    ...(editable
      ? [
          {
            title: '',
            key: 'actions',
            width: 70,
            align: 'right' as const,
            render: (_: unknown, holiday: PublicHoliday) => (
              <Popconfirm
                title="Xóa ngày lễ này?"
                description="Đơn nghỉ gửi từ bây giờ sẽ tính ngày này là ngày làm việc."
                okText="Xóa"
                cancelText="Hủy"
                okButtonProps={{ danger: true }}
                onConfirm={() => removeMutation.mutate(holiday.day)}
              >
                <Button size="small" danger icon={<DeleteOutlined />} aria-label={`Xóa ${holiday.name}`} />
              </Popconfirm>
            ),
          },
        ]
      : []),
  ]

  return (
    <div className="stack">
      <div className="toolbar">
        <ChoiceButtons
          ariaLabel="Năm"
          value={year}
          onChange={(value) => setYear(Number(value) || thisYear)}
          options={[thisYear - 1, thisYear, thisYear + 1].map((value) => ({ value, label: `Năm ${value}` }))}
        />
        <div className="toolbar__right muted text-sm">
          Nghỉ hưởng nguyên lương, không trừ vào ngày phép
        </div>
      </div>

      {editable ? (
        <Panel title="Thêm ngày lễ">
          <Form
            form={form}
            layout="inline"
            onFinish={(values) =>
              addMutation.mutate({ day: values.day.format('YYYY-MM-DD'), name: values.name.trim() })
            }
          >
            <Form.Item name="day" rules={[{ required: true, message: 'Chọn ngày.' }]}>
              <StableDatePicker
                format="DD/MM/YYYY"
                disabledDate={(current) => current.day() === 0 || current.day() === 6}
              />
            </Form.Item>
            <Form.Item
              name="name"
              rules={[{ required: true, whitespace: true, message: 'Nhập tên ngày lễ.' }, { max: 120 }]}
            >
              <Input placeholder="Ví dụ: Quốc khánh" style={{ width: 280 }} aria-label="Tên ngày lễ" />
            </Form.Item>
            <Button type="primary" htmlType="submit" icon={<PlusOutlined />} loading={addMutation.isPending}>
              Thêm
            </Button>
          </Form>
          <div className="muted text-sm mt-16">
            Chỉ nhập ngày trong tuần. Ngày lễ trùng cuối tuần thì nhập ngày nghỉ bù. Đơn đã gửi giữ nguyên số ngày.
          </div>
        </Panel>
      ) : null}

      {query.isError ? (
        <ErrorState message="Không tải được lịch nghỉ lễ." onRetry={() => query.refetch()} />
      ) : (
        <div className="table-card">
          <Table<PublicHoliday>
            rowKey="day"
            columns={columns}
            dataSource={query.data ?? []}
            loading={query.isLoading}
            pagination={false}
            locale={{
              emptyText: (
                <EmptyState
                  title={`Chưa có lịch nghỉ lễ năm ${year}`}
                  description="Quản trị viên nhập lịch sau khi có thông báo chính thức."
                />
              ),
            }}
          />
        </div>
      )}
    </div>
  )
}
