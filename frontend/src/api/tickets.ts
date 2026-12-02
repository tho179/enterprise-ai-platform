import { api } from '@/api/client'
import type {
  Classification,
  DecisionEntry,
  Ticket,
  TicketCategory,
  TicketPriority,
  TicketSuggestion,
} from '@/api/types'

interface ListParams {
  mine?: boolean
  status?: string
  priority?: string
  q?: string
}

interface CreateTicketInput {
  title: string
  description: string
  category: TicketCategory
  priority: TicketPriority
  attachmentName?: string | null
  aiConfidence?: number | null
  aiCategory?: TicketCategory | null
  aiPriority?: TicketPriority | null
}

export const ticketsApi = {
  async list(params: ListParams = {}): Promise<Ticket[]> {
    const { data } = await api.get<Ticket[]>('/api/it-requests', { params })
    return data
  },

  async classify(title: string, description: string): Promise<Classification> {
    const { data } = await api.post<Classification>('/api/it-requests/classify-preview', {
      title,
      description,
    })
    return data
  },

  async create(input: CreateTicketInput): Promise<Ticket> {
    const { data } = await api.post<Ticket>('/api/it-requests', input)
    return data
  },

  async assign(id: string): Promise<Ticket> {
    const { data } = await api.patch<Ticket>(`/api/it-requests/${id}/assign`)
    return data
  },

  async suggestions(id: string): Promise<TicketSuggestion> {
    const { data } = await api.get<TicketSuggestion>(`/api/it-requests/${id}/suggestions`)
    return data
  },

  async resolve(id: string, resolutionNote: string): Promise<Ticket> {
    const { data } = await api.patch<Ticket>(`/api/it-requests/${id}/resolve`, {
      resolutionNote,
    })
    return data
  },

  async reclassify(
    id: string,
    input: { category: TicketCategory; priority: TicketPriority; comment?: string },
  ): Promise<Ticket> {
    const { data } = await api.patch<Ticket>(`/api/it-requests/${id}/classify`, input)
    return data
  },

  async uploadAttachment(id: string, file: File): Promise<Ticket> {
    const form = new FormData()
    form.append('file', file)
    const { data } = await api.post<Ticket>(`/api/it-requests/${id}/attachment`, form)
    return data
  },

  /** Downloads through the authenticated client, then hands the file to the browser. */
  async downloadAttachment(ticket: Pick<Ticket, 'id' | 'attachmentName'>): Promise<void> {
    const { data } = await api.get<Blob>(`/api/it-requests/${ticket.id}/attachment`, {
      responseType: 'blob',
    })
    const url = URL.createObjectURL(data)
    const link = document.createElement('a')
    link.href = url
    link.download = ticket.attachmentName || 'tep-dinh-kem'
    document.body.appendChild(link)
    link.click()
    link.remove()
    setTimeout(() => URL.revokeObjectURL(url), 10_000)
  },

  async history(id: string): Promise<DecisionEntry[]> {
    const { data } = await api.get<DecisionEntry[]>(`/api/it-requests/${id}/history`)
    return data
  },

  async close(id: string): Promise<Ticket> {
    const { data } = await api.patch<Ticket>(`/api/it-requests/${id}/close`)
    return data
  },

  async reopen(id: string): Promise<Ticket> {
    const { data } = await api.patch<Ticket>(`/api/it-requests/${id}/reopen`)
    return data
  },
}
