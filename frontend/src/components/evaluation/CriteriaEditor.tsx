import { useState } from 'react'
import { Alert, App as AntApp, Button, Input, InputNumber } from 'antd'
import { DeleteOutlined, PlusOutlined } from '@ant-design/icons'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { evaluationsApi, type CriteriaSet, type Criterion } from '@/api/evaluations'
import { DepartmentSelect } from '@/components/ui/DepartmentSelect'
import { Panel } from '@/components/ui/Panel'
import { ErrorState } from '@/components/ui/States'

const MAX_CRITERIA = 12

/** The criteria of one department, or the company's when none is chosen. */
export function CriteriaEditor() {
  const [departmentId, setDepartmentId] = useState<string>()
  const query = useQuery({
    queryKey: ['evaluations', 'criteria', departmentId],
    queryFn: () => evaluationsApi.criteria(departmentId),
  })
  return (
    <Panel
      title="Tiêu chí và trọng số"
      extra={<DepartmentSelect value={departmentId} onChange={setDepartmentId} placeholder="Bộ chung của công ty" />}
    >
      {query.isError ? (
        <ErrorState message="Không tải được bộ tiêu chí." onRetry={() => query.refetch()} />
      ) : query.data ? (
        <Rows key={`${departmentId ?? 'company'}-${query.dataUpdatedAt}`} departmentId={departmentId} set={query.data} />
      ) : (
        <div className="chart-skeleton" />
      )}
    </Panel>
  )
}

function Rows({ departmentId, set }: { departmentId?: string; set: CriteriaSet }) {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const [rows, setRows] = useState<Criterion[]>(set.criteria)
  const total = rows.reduce((sum, row) => sum + (row.weight || 0), 0)
  const ready = total === 100 && rows.every((row) => row.name.trim())
  const mutation = useMutation({
    mutationFn: (criteria: Criterion[]) => evaluationsApi.saveCriteria(departmentId, criteria),
    onSuccess: () => {
      message.success('Đã lưu bộ tiêu chí; áp dụng từ kỳ đánh giá mở sau này.')
      void queryClient.invalidateQueries({ queryKey: ['evaluations', 'criteria'] })
    },
    onError: (error) => message.error(error.message),
  })
  const change = (index: number, part: Partial<Criterion>) =>
    setRows(rows.map((row, at) => (at === index ? { ...row, ...part } : row)))

  return (
    <div className="stack" style={{ gap: 12 }}>
      {set.inherited ? (
        <Alert
          type="info"
          showIcon
          title={set.canEdit ? 'Phòng này đang dùng bộ chung. Lưu thay đổi để tạo bộ riêng.' : 'Phòng này đang dùng bộ chung của công ty.'}
        />
      ) : null}
      {rows.map((row, index) => (
        <div key={index} className="criteria-row">
          <Input value={row.name} disabled={!set.canEdit} maxLength={200} placeholder="Tên tiêu chí" aria-label={`Tên tiêu chí ${index + 1}`}
            onChange={(event) => change(index, { name: event.target.value })} />
          <Input value={row.description ?? ''} disabled={!set.canEdit} maxLength={500} placeholder="Cách hiểu tiêu chí" aria-label={`Mô tả tiêu chí ${index + 1}`}
            onChange={(event) => change(index, { description: event.target.value })} />
          <InputNumber value={row.weight} disabled={!set.canEdit} min={1} max={100} suffix="%" aria-label={`Trọng số tiêu chí ${index + 1}`}
            onChange={(value) => change(index, { weight: value ?? 0 })} />
          {set.canEdit ? (
            <Button type="text" danger icon={<DeleteOutlined />} aria-label={`Xóa tiêu chí ${index + 1}`} disabled={rows.length === 1}
              onClick={() => setRows(rows.filter((_, at) => at !== index))} />
          ) : null}
        </div>
      ))}
      {set.canEdit ? (
        <div className="row row--wrap" style={{ gap: 8 }}>
          <Button icon={<PlusOutlined />} disabled={rows.length >= MAX_CRITERIA} onClick={() => setRows([...rows, { name: '', weight: Math.max(1, 100 - total) }])}>
            Thêm tiêu chí
          </Button>
          <Button type="primary" disabled={!ready} loading={mutation.isPending} onClick={() => mutation.mutate(rows)}>Lưu</Button>
          {departmentId && !set.inherited ? (
            <Button loading={mutation.isPending} onClick={() => mutation.mutate([])}>Dùng lại bộ chung</Button>
          ) : null}
          <span className="table-sub">Tổng trọng số {total}%{total === 100 ? '' : ', cần đúng 100%'}</span>
        </div>
      ) : null}
    </div>
  )
}
