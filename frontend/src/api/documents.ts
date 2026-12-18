import { api } from '@/api/client'
import type {
  DocumentChunk,
  DocumentDetail,
  DocumentGovernance,
  DocumentListParams,
  DocumentSummary,
  DocumentVersion,
  FieldSuggestions,
  IngestionStatus,
  PendingReview,
  Sensitivity,
  UploadTicket,
  VersionComparison,
  VersionRelation,
} from '@/api/types'

/** The backend stores a chunk's heading path as one string: "CHƯƠNG I > Điều 1". */
type RawDocumentChunk = Omit<DocumentChunk, 'sectionPath'> & { sectionPath: unknown }

export function toSectionPath(value: unknown): string[] {
  if (Array.isArray(value)) return value.map(String).filter(Boolean)
  if (typeof value !== 'string') return []
  return value
    .split(/\s+>\s+/)
    .map((part) => part.trim())
    .filter(Boolean)
}

interface DocumentListResponse {
  items: DocumentSummary[]
  total: number
}

type RawList = DocumentListResponse | DocumentSummary[] | { content?: DocumentSummary[]; totalElements?: number }

function normalizeList(data: RawList): DocumentListResponse {
  if (Array.isArray(data)) return { items: data, total: data.length }
  if ('items' in data && Array.isArray(data.items)) return data
  if ('content' in data && Array.isArray(data.content)) {
    return { items: data.content, total: data.totalElements ?? data.content.length }
  }
  return { items: [], total: 0 }
}

export const documentsApi = {
  async list(params: DocumentListParams): Promise<DocumentListResponse> {
    const { data } = await api.get<RawList>('/api/documents', { params })
    return normalizeList(data)
  },

  async get(id: string): Promise<DocumentDetail> {
    const { data } = await api.get<DocumentDetail>(`/api/documents/${id}`)
    return data
  },

  async versions(id: string): Promise<DocumentVersion[]> {
    const { data } = await api.get<DocumentVersion[]>(`/api/documents/${id}/versions`)
    return data
  },

  async chunks(id: string, q?: string): Promise<DocumentChunk[]> {
    const { data } = await api.get<RawDocumentChunk[]>(`/api/documents/${id}/chunks`, {
      params: q ? { q } : undefined,
    })
    return data.map((chunk) => ({ ...chunk, sectionPath: toSectionPath(chunk.sectionPath) }))
  },

  async upload(formData: FormData): Promise<UploadTicket> {
    const { data } = await api.post<UploadTicket>('/api/documents/upload', formData)
    return data
  },

  /** An AI model reads the opening of the file and proposes the form's fields; nothing is stored (ADR 0022). */
  async suggestFields(file: File, sensitivity: Sensitivity): Promise<FieldSuggestions> {
    const formData = new FormData()
    formData.append('sensitivity', sensitivity)
    formData.append('file', file)
    const { data } = await api.post<FieldSuggestions>('/api/documents/suggest-fields', formData, { timeout: 60_000 })
    return data
  },

  /** The IT staff write up a ticket's solution; an administrator reviews it before the AI uses it. */
  async proposeItGuide(guide: { ticketCode: string; title: string; content: string }): Promise<UploadTicket> {
    const { data } = await api.post<UploadTicket>('/api/documents/it-guides', guide)
    return data
  },

  async uploadVersion(id: string, formData: FormData): Promise<UploadTicket> {
    const { data } = await api.post<UploadTicket>(`/api/documents/${id}/versions`, formData)
    return data
  },

  async ingestionStatus(taskId: string): Promise<IngestionStatus> {
    const { data } = await api.get<IngestionStatus>(`/api/ai/status/${taskId}`)
    return data
  },

  async retry(versionId: string): Promise<UploadTicket> {
    const { data } = await api.post<UploadTicket>(`/api/documents/versions/${versionId}/retry`)
    return data
  },

  async setCurrent(versionId: string): Promise<DocumentVersion> {
    const { data } = await api.patch<DocumentVersion>(
      `/api/documents/versions/${versionId}/current`,
    )
    return data
  },

  async delete(ids: string[]): Promise<number> {
    const { data } = await api.delete<{ deleted: number }>('/api/documents', {
      data: ids,
    })
    return data.deleted
  },

  /**
   * Ảnh trang PDF chứa đoạn trích (đã tô vàng vùng dẫn chứng) dưới dạng object URL.
   * Người gọi chịu trách nhiệm revoke URL khi không còn dùng.
   */
  async chunkPreviewUrl(id: string, chunkId: string): Promise<string> {
    const { data } = await api.get(`/api/documents/${id}/chunks/${chunkId}/preview`, {
      responseType: 'blob',
    })
    return URL.createObjectURL(data as Blob)
  },

  /**
   * PDF gốc (toàn bộ tài liệu) đã tô vàng đoạn trích, dùng để nhúng trình xem
   * PDF thật. Người gọi chịu trách nhiệm revoke URL khi không còn dùng.
   */
  async chunkPdfUrl(id: string, chunkId: string): Promise<string> {
    const { data } = await api.get(`/api/documents/${id}/chunks/${chunkId}/highlighted`, {
      responseType: 'blob',
    })
    return URL.createObjectURL(data as Blob)
  },

  /**
   * PDF gốc của một trích dẫn từ cơ sở tri thức (KB1) đã tô vàng đoạn trích.
   * Lần mở đầu tiên máy chủ OCR trang chứa đoạn nên chậm vài giây.
   */
  async kbChunkPdfUrl(chunkId: string): Promise<string> {
    const { data } = await api.get(`/api/documents/kb-sources/${encodeURIComponent(chunkId)}/highlighted`, {
      responseType: 'blob',
      timeout: 120_000,
    })
    return URL.createObjectURL(data as Blob)
  },

  /**
   * Tệp gốc (phiên bản hiện hành): PDF, DOCX, XLSX, Markdown, HTML hoặc TXT
   * (ADR 0006). Trả Blob để trình xem chọn cách hiển thị an toàn theo loại tệp.
   */
  async file(id: string): Promise<Blob> {
    const { data } = await api.get(`/api/documents/${id}/file`, {
      responseType: 'blob',
    })
    return data as Blob
  },

  // ------------------------------------------------ governance (ADR 0003)

  async pendingReviews(): Promise<PendingReview[]> {
    const { data } = await api.get<PendingReview[]>('/api/documents/reviews/pending')
    return data
  },

  /** What the upload turned out to be (ADR 0021). */
  async comparison(versionId: string): Promise<VersionComparison> {
    const { data } = await api.get<VersionComparison>(`/api/documents/versions/${versionId}/comparison`)
    return data
  },

  async compareAgain(versionId: string): Promise<VersionComparison> {
    const { data } = await api.post<VersionComparison>(`/api/documents/versions/${versionId}/comparison`)
    return data
  },

  async chooseRelation(versionId: string, relation: VersionRelation, targetId?: string): Promise<VersionComparison> {
    const { data } = await api.put<VersionComparison>(`/api/documents/versions/${versionId}/relation`, {
      relation,
      targetId,
    })
    return data
  },

  async approve(versionId: string, note?: string): Promise<UploadTicket> {
    const { data } = await api.post<UploadTicket>(`/api/documents/versions/${versionId}/approve`, { note })
    return data
  },

  async reject(versionId: string, note: string): Promise<void> {
    await api.post(`/api/documents/versions/${versionId}/reject`, { note })
  },

  async updateLabels(
    id: string,
    labels: Partial<Pick<DocumentGovernance, 'authority' | 'sensitivity' | 'ownerEmail' | 'nextReviewDate'>>,
  ): Promise<DocumentGovernance> {
    const { data } = await api.patch<DocumentGovernance>(`/api/documents/${id}/labels`, labels)
    return data
  },

  async retire(id: string): Promise<DocumentGovernance> {
    const { data } = await api.post<DocumentGovernance>(`/api/documents/${id}/retire`)
    return data
  },

  async restore(id: string): Promise<DocumentGovernance> {
    const { data } = await api.post<DocumentGovernance>(`/api/documents/${id}/restore`)
    return data
  },
}
