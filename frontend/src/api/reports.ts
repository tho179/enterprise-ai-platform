import { api } from '@/api/client'
import type { ReportSummary } from '@/api/types'

export const reportsApi = {
  async summary(year?: number): Promise<ReportSummary> {
    const { data } = await api.get<ReportSummary>('/api/reports/summary', {
      params: year ? { year } : {},
    })
    return data
  },
}
