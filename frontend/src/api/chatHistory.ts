import { api } from '@/api/client'
import type { Citation } from '@/api/types'

/** A stored conversation (backend ChatHistoryService, ADR 0005). */
export interface ChatSessionSummary {
  id: string
  title: string
  createdAt: string
  updatedAt: string
  messageCount: number
}

export interface StoredMessage {
  id: string
  question: string
  answer: string
  status: 'ANSWERED' | 'REFUSED'
  modelUsed?: string | null
  verified?: boolean | null
  latencyMs: number
  feedback?: 1 | -1 | null
  createdAt: string
  citations: Citation[]
}

export interface StoredSession {
  id: string
  title: string
  messages: StoredMessage[]
}

export const chatHistoryApi = {
  async sessions(): Promise<ChatSessionSummary[]> {
    const { data } = await api.get<ChatSessionSummary[]>('/api/chat/sessions')
    return data
  },

  async session(id: string): Promise<StoredSession> {
    const { data } = await api.get<StoredSession>(`/api/chat/sessions/${id}`)
    return data
  },

  async delete(id: string): Promise<void> {
    await api.delete(`/api/chat/sessions/${id}`)
  },

  async feedback(messageId: string, value: 1 | -1, note?: string): Promise<void> {
    await api.post(`/api/chat/messages/${messageId}/feedback`, { value, note })
  },
}
