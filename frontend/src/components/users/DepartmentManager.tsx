import { useState } from 'react'
import { DeleteOutlined, EditOutlined, PlusOutlined } from '@ant-design/icons'
import { App as AntApp, Button, Form, Input, Modal, Popconfirm, Select, Table } from 'antd'
import type { TableProps } from 'antd'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { departmentsApi } from '@/api/departments'
import type { Department, DepartmentInput } from '@/api/departments'
import type { ManagerOption } from '@/api/users'
import { ErrorState } from '@/components/ui/States'

/** The department catalogue: code, name, field and head. The head sees the figures of the whole department. */
export function DepartmentManager({ managers }: { managers: ManagerOption[] }) {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const [form] = Form.useForm<DepartmentInput>()
  /** null: closed; 'new': adding; a department: editing it. */
  const [editing, setEditing] = useState<Department | 'new' | null>(null)
  const query = useQuery({ queryKey: ['departments'], queryFn: departmentsApi.list })

  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ['departments'] })
    void queryClient.invalidateQueries({ queryKey: ['users'] })
  }
  const saveMutation = useMutation({
    mutationFn: (input: DepartmentInput) =>
      editing === 'new' || editing === null ? departmentsApi.create(input) : departmentsApi.update(editing.id, input),
    onSuccess: (department) => {
      message.success(`Đã lưu ${department.name}.`)
      setEditing(null)
      refresh()
    },
    onError: (error) => message.error(error.message),
  })
  const removeMutation = useMutation({
    mutationFn: departmentsApi.remove,
    onSuccess: () => {
      message.success('Đã xóa phòng ban.')
      refresh()
    },
    onError: (error) => message.error(error.message),
  })

  const open = (department: Department | 'new') => {
    form.resetFields()
    if (department !== 'new') {
      form.setFieldsValue({
        code: department.code,
        name: department.name,
        field: department.field ?? '',
        headId: department.headId ?? undefined,
      })
    }
    setEditing(department)
  }

  const columns: TableProps<Department>['columns'] = [
    { title: 'Mã', dataIndex: 'code', key: 'code', width: 110 },
    { title: 'Phòng ban', dataIndex: 'name', key: 'name' },
    { title: 'Lĩnh vực', dataIndex: 'field', key: 'field', render: (value?: string) => value || '—' },
    { title: 'Trưởng phòng', dataIndex: 'headName', key: 'headName', render: (value?: string) => value || '—' },
    { title: 'Nhân viên', dataIndex: 'members', key: 'members', align: 'right', width: 110 },
    {
      title: '',
      key: 'actions',
      align: 'right',
      width: 110,
      render: (_, department) => (
        <span className="row" style={{ gap: 4, justifyContent: 'flex-end' }}>
          <Button
            type="text"
            icon={<EditOutlined />}
            aria-label={`Sửa ${department.name}`}
            onClick={() => open(department)}
          />
          <Popconfirm
            title={`Xóa ${department.name}?`}
            okText="Xóa"
            cancelText="Hủy"
            disabled={department.members > 0}
            onConfirm={() => removeMutation.mutate(department.id)}
          >
            <Button
              type="text"
              danger
              icon={<DeleteOutlined />}
              disabled={department.members > 0}
              title={department.members > 0 ? 'Còn nhân viên nên chưa xóa được' : undefined}
              aria-label={`Xóa ${department.name}`}
            />
          </Popconfirm>
        </span>
      ),
    },
  ]

  return (
    <div className="stack" style={{ gap: 12 }}>
      <div className="toolbar">
        <span className="muted text-sm">
          Trưởng phòng xem được số liệu công việc và đánh giá của cả phòng. Đơn nghỉ vẫn do quản lý trực tiếp duyệt.
        </span>
        <div className="toolbar__right">
          <Button icon={<PlusOutlined />} onClick={() => open('new')}>
            Thêm phòng ban
          </Button>
        </div>
      </div>
      {query.isError ? (
        <ErrorState message="Không tải được phòng ban." onRetry={() => query.refetch()} />
      ) : (
        <div className="table-card">
          <Table<Department>
            rowKey="id"
            columns={columns}
            dataSource={query.data ?? []}
            loading={query.isLoading}
            pagination={{ pageSize: 10, hideOnSinglePage: true, showSizeChanger: false }}
            scroll={{ x: 760 }}
          />
        </div>
      )}

      <Modal
        title={editing === 'new' ? 'Thêm phòng ban' : 'Sửa phòng ban'}
        open={editing !== null}
        onCancel={() => setEditing(null)}
        okText="Lưu"
        cancelText="Hủy"
        confirmLoading={saveMutation.isPending}
        onOk={() => form.submit()}
        forceRender
      >
        <Form
          form={form}
          layout="vertical"
          requiredMark={false}
          onFinish={(values) =>
            saveMutation.mutate({ ...values, field: values.field || null, headId: values.headId || null })
          }
        >
          <Form.Item
            label="Mã"
            name="code"
            rules={[
              { required: true, message: 'Vui lòng nhập mã.' },
              { pattern: /^[A-Za-z0-9-]{1,20}$/, message: 'Chỉ dùng chữ không dấu, số và dấu gạch ngang.' },
            ]}
            extra="Dùng trong tệp Excel nhập nhân viên."
          >
            <Input placeholder="CNTT" maxLength={20} />
          </Form.Item>
          <Form.Item
            label="Tên phòng ban"
            name="name"
            rules={[{ required: true, whitespace: true, message: 'Vui lòng nhập tên phòng ban.' }]}
          >
            <Input placeholder="Phòng Công nghệ thông tin" maxLength={120} />
          </Form.Item>
          <Form.Item label="Lĩnh vực" name="field">
            <Input placeholder="Công nghệ thông tin" maxLength={120} />
          </Form.Item>
          <Form.Item label="Trưởng phòng" name="headId" extra="Chọn trong các tài khoản có vai trò Quản lý.">
            <Select
              allowClear
              showSearch={{ optionFilterProp: 'label' }}
              placeholder="Chưa có"
              options={managers.map((manager) => ({ value: manager.id, label: manager.fullName }))}
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
