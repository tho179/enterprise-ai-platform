import { api } from '@/api/client'
import type { EmployeeLeaveFigures, PageResponse, ReportSummary } from '@/api/types'

export const reportsApi = {
  async summary(year: number, departmentId?: string): Promise<ReportSummary> {
    const { data } = await api.get<ReportSummary>('/api/reports/summary', { params: { year, departmentId } })
    return data
  },

  async employees(params: {
    year: number
    departmentId?: string
    q?: string
    page: number
    size: number
  }): Promise<PageResponse<EmployeeLeaveFigures>> {
    const { data } = await api.get<PageResponse<EmployeeLeaveFigures>>('/api/reports/employees', { params })
    return data
  },
}
