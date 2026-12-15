import { api } from '@/api/client'

export interface Department {
  id: string
  code: string
  name: string
  field?: string | null
  headId?: string | null
  headName?: string | null
  members: number
}

export interface DepartmentInput {
  code: string
  name: string
  field?: string | null
  headId?: string | null
}

export const departmentsApi = {
  async list(): Promise<Department[]> {
    const { data } = await api.get<Department[]>('/api/departments')
    return data
  },

  async create(input: DepartmentInput): Promise<Department> {
    const { data } = await api.post<Department>('/api/departments', input)
    return data
  },

  async update(id: string, input: DepartmentInput): Promise<Department> {
    const { data } = await api.put<Department>(`/api/departments/${id}`, input)
    return data
  },

  async remove(id: string): Promise<void> {
    await api.delete(`/api/departments/${id}`)
  },
}
