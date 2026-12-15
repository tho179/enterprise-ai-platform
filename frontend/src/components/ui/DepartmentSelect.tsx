import { Select } from 'antd'
import { useQuery } from '@tanstack/react-query'
import { departmentsApi } from '@/api/departments'

interface DepartmentSelectProps {
  /** Filled in by Form.Item, or passed directly for a filter. */
  value?: string | null
  onChange?: (departmentId: string | undefined) => void
  placeholder?: string
  id?: string
  style?: React.CSSProperties
}

/** Picks one department of the catalogue; clearing it means "none" in a form and "all" in a filter. */
export function DepartmentSelect({ value, onChange, placeholder = 'Mọi phòng ban', id, style }: DepartmentSelectProps) {
  const query = useQuery({ queryKey: ['departments'], queryFn: departmentsApi.list, staleTime: 5 * 60_000 })
  return (
    <Select
      id={id}
      allowClear
      showSearch={{ optionFilterProp: 'label' }}
      placeholder={placeholder}
      aria-label="Phòng ban"
      loading={query.isLoading}
      value={value ?? undefined}
      onChange={(next?: string) => onChange?.(next)}
      options={(query.data ?? []).map((department) => ({ value: department.id, label: department.name }))}
      style={{ minWidth: 220, ...style }}
    />
  )
}
