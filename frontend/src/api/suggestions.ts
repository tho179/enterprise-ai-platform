import { api } from '@/api/client'

/** A 👍-rated answer waiting for a reviewer (backend QaSuggestionService, ADR 0008). */
export interface QaSuggestion {
  id: string
  question: string
  answer: string
  chunkIds: string[]
  documentTitles?: string | null
  status: 'PENDING' | 'ACCEPTED' | 'REJECTED'
  createdAt: string
  reviewedBy?: string | null
  reviewedAt?: string | null
  reviewNote?: string | null
}

export const suggestionsApi = {
  async list(status: QaSuggestion['status'] = 'PENDING'): Promise<QaSuggestion[]> {
    const { data } = await api.get<QaSuggestion[]>('/api/knowledge/suggestions', { params: { status } })
    return data
  },

  async accept(id: string, note?: string): Promise<QaSuggestion> {
    const { data } = await api.post<QaSuggestion>(`/api/knowledge/suggestions/${id}/accept`, { note })
    return data
  },

  async reject(id: string, note: string): Promise<QaSuggestion> {
    const { data } = await api.post<QaSuggestion>(`/api/knowledge/suggestions/${id}/reject`, { note })
    return data
  },

  /** Accepted questions in the benchmark format (data/eval/eval_questions_kb.json). */
  async exportAccepted(): Promise<unknown[]> {
    const { data } = await api.get<unknown[]>('/api/knowledge/suggestions/export')
    return data
  },
}
