import { api, AI_TIMEOUT_MS } from '@/api/client'
import type {
  Classification,
  DecisionEntry,
  ExternalHelp,
  PageResponse,
  Ticket,
  TicketCategory,
  TicketPriority,
  TicketStatus,
  TicketSuggestion,
} from '@/api/types'

interface PageParams {
  status?: TicketStatus[]
  priority?: string
  q?: string
  page?: number
  size?: number
}

/** The IT queue at a glance; `mine` are the tickets the signed-in person is working on. */
export interface QueueCounts {
  toAssign: number
  inProgress: number
  done: number
  urgent: number
  mine: number
}

/** The most the server returns at once. */
const ALL_MINE = 200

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
  /** The tickets the signed-in person sent. */
  async mine(): Promise<Ticket[]> {
    const { data } = await api.get<PageResponse<Ticket>>('/api/it-requests', {
      params: { mine: true, size: ALL_MINE },
    })
    return data.content
  },

  /** The IT queue, unfinished and most urgent first, one page at a time. */
  async page({ status, ...params }: PageParams): Promise<PageResponse<Ticket>> {
    const { data } = await api.get<PageResponse<Ticket>>('/api/it-requests', {
      params: { ...params, status: status?.join(',') },
    })
    return data
  },

  async counts(): Promise<QueueCounts> {
    const { data } = await api.get<QueueCounts>('/api/it-requests/counts')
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
    const { data } = await api.get<TicketSuggestion>(`/api/it-requests/${id}/suggestions`, {
      timeout: AI_TIMEOUT_MS,
    })
    return data
  },

  /** The masked text that would be sent to the outside AI; nothing is sent by this call. */
  async externalHelpDraft(id: string): Promise<string> {
    const { data } = await api.get<{ text: string }>(`/api/it-requests/${id}/external-help`)
    return data.text
  },

  async askExternalAi(id: string, text: string, tried: string): Promise<ExternalHelp> {
    const { data } = await api.post<ExternalHelp>(`/api/it-requests/${id}/external-help`, { text, tried }, {
      timeout: AI_TIMEOUT_MS,
    })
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
