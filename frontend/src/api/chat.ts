import { AI_TIMEOUT_MS, api } from '@/api/client'
import { normalizeError } from '@/api/errors'
import type { AskResponse, Authority, ChatTurn, Domain } from '@/api/types'
import { DEMO_MODE } from '@/lib/constants'

interface AskInput {
  question: string
  history?: ChatTurn[]
  /** Stored conversation to continue (ADR 0005); its context is rebuilt server-side. */
  sessionId?: string
  /** Scope selector (ADR 0003); undefined = every document. */
  domains?: Domain[]
  authorities?: Authority[]
}

export const chatApi = {
  async ask(input: AskInput): Promise<AskResponse> {
    try {
      const { data } = await api.post<AskResponse>(
        '/api/ai/chat',
        {
          query: input.question,
          top_k: 3,
          min_score: 0.25,
          history: input.history?.slice(-4) ?? [],
          ...(input.sessionId ? { session_id: input.sessionId } : {}),
          ...(input.domains ? { domains: input.domains } : {}),
          ...(input.authorities ? { authorities: input.authorities } : {}),
        },
        { timeout: AI_TIMEOUT_MS },
      )
      return data
    } catch (error) {
      const normalized = normalizeError(error)
      if (
        DEMO_MODE &&
        (normalized.status === 0 ||
          normalized.status === 404 ||
          normalized.status >= 500)
      ) {
        const { mockChatAnswer } = await import('@/mocks/chat-fallback')
        return mockChatAnswer(input.question)
      }
      throw normalized
    }
  },
}
