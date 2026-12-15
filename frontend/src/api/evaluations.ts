import { api } from '@/api/client'
import type { PageResponse } from '@/api/types'
import type { Figures, Person } from '@/api/work'

export interface Criterion {
  name: string
  description?: string | null
  weight: number
}

export interface CriteriaSet {
  departmentId?: string | null
  /** The department has none of its own and uses the company's. */
  inherited: boolean
  canEdit: boolean
  criteria: Criterion[]
}

export interface Period {
  id: string
  name: string
  startDate: string
  endDate: string
  selfDue: string
  reviewDue: string
  status: 'OPEN' | 'CLOSED'
}

export type PeriodInput = Omit<Period, 'id' | 'status'>

export type EvaluationStatus = 'SELF' | 'REVIEW' | 'FEEDBACK' | 'DONE'

export interface EvaluationRow {
  id: string
  period: Period
  employee: Person
  /** null = the administrators score. */
  reviewerName?: string | null
  status: EvaluationStatus
  finalScore?: number | null
  employeeAgrees?: boolean | null
}

export interface ScoreRow {
  id: string
  name: string
  description?: string | null
  weight: number
  selfScore?: number | null
  managerScore?: number | null
}

export interface EvaluationDetail {
  summary: EvaluationRow
  scores: ScoreRow[]
  selfComment?: string | null
  selfSubmittedAt?: string | null
  managerComment?: string | null
  reviewedAt?: string | null
  employeeResponse?: string | null
  respondedAt?: string | null
  figures: Figures
  /** The figures the manager scored with; otherwise counted now. */
  figuresFinal: boolean
  canReview: boolean
}

export interface StatusCount {
  status: EvaluationStatus
  total: number
  averageScore: number | null
}

interface ScoreInput {
  scores: { id: string; score: number }[]
  comment?: string
}

export const evaluationsApi = {
  async criteria(departmentId?: string): Promise<CriteriaSet> {
    const { data } = await api.get<CriteriaSet>('/api/evaluations/criteria', { params: { departmentId } })
    return data
  },

  async saveCriteria(departmentId: string | undefined, criteria: Criterion[]): Promise<CriteriaSet> {
    const { data } = await api.put<CriteriaSet>('/api/evaluations/criteria', { departmentId, criteria })
    return data
  },

  async periods(): Promise<Period[]> {
    const { data } = await api.get<Period[]>('/api/evaluations/periods')
    return data
  },

  async openPeriod(input: PeriodInput): Promise<Period> {
    const { data } = await api.post<Period>('/api/evaluations/periods', input)
    return data
  },

  async closePeriod(id: string): Promise<Period> {
    const { data } = await api.patch<Period>(`/api/evaluations/periods/${id}/close`)
    return data
  },

  async progress(periodId: string): Promise<StatusCount[]> {
    const { data } = await api.get<StatusCount[]>(`/api/evaluations/periods/${periodId}/progress`)
    return data
  },

  async mine(): Promise<EvaluationRow[]> {
    const { data } = await api.get<EvaluationRow[]>('/api/evaluations/mine')
    return data
  },

  async team(params: {
    periodId: string
    status?: EvaluationStatus
    departmentId?: string
    q?: string
    page: number
    size: number
  }): Promise<PageResponse<EvaluationRow>> {
    const { data } = await api.get<PageResponse<EvaluationRow>>('/api/evaluations', { params })
    return data
  },

  async detail(id: string): Promise<EvaluationDetail> {
    const { data } = await api.get<EvaluationDetail>(`/api/evaluations/${id}`)
    return data
  },

  async score(id: string, by: 'self' | 'review', input: ScoreInput): Promise<EvaluationDetail> {
    const { data } = await api.patch<EvaluationDetail>(`/api/evaluations/${id}/${by}`, input)
    return data
  },

  async answer(id: string, agrees: boolean, response?: string): Promise<EvaluationDetail> {
    const { data } = await api.patch<EvaluationDetail>(`/api/evaluations/${id}/answer`, { agrees, response })
    return data
  },
}
