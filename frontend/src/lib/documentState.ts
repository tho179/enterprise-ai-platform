import type { DocumentSummary, DocumentVersion } from '@/api/types'

/**
 * What a person needs to know about a document, from the pipeline status and the
 * review status together. "INGESTED" alone only means the text was split into
 * chunks: before a reviewer approves it, the assistant does not use it (ADR 0003).
 */
export type DocumentState =
  | 'READY'
  | 'PENDING_REVIEW'
  | 'REJECTED'
  | 'PROCESSING'
  | 'FAILED'
  | 'UPLOADED'
  | 'RETIRED'

/** Order of the filters and counts. */
export const DOCUMENT_STATES: DocumentState[] = [
  'READY',
  'PENDING_REVIEW',
  'PROCESSING',
  'FAILED',
  'REJECTED',
  'RETIRED',
]

export const DOCUMENT_STATE_LABELS: Record<DocumentState, string> = {
  READY: 'Đã nạp',
  PENDING_REVIEW: 'Chờ duyệt',
  REJECTED: 'Bị từ chối',
  PROCESSING: 'Đang xử lý',
  FAILED: 'Nạp lỗi',
  UPLOADED: 'Đã tải lên',
  RETIRED: 'Ngừng hiệu lực',
}

export const DOCUMENT_STATE_HINTS: Record<DocumentState, string> = {
  READY: 'Đã duyệt và ghi vào Qdrant, Neo4j; trợ lý AI đang dùng.',
  PENDING_REVIEW: 'Đã chia đoạn, chờ quản lý hoặc quản trị viên duyệt; trợ lý AI chưa dùng.',
  REJECTED: 'Phiên bản bị từ chối; trợ lý AI không dùng.',
  PROCESSING: 'Đang trích xuất, chia đoạn hoặc ghi kho.',
  FAILED: 'Nạp lỗi; mở chi tiết để xem lý do và thử lại.',
  UPLOADED: 'Đã nhận tệp, chưa xử lý.',
  RETIRED: 'Đã ngừng hiệu lực; trợ lý AI không dùng.',
}

export const DOCUMENT_STATE_COLORS: Record<DocumentState, string> = {
  READY: 'success',
  PENDING_REVIEW: 'gold',
  REJECTED: 'volcano',
  PROCESSING: 'processing',
  FAILED: 'error',
  UPLOADED: 'default',
  RETIRED: 'default',
}

export function versionState(version: Pick<DocumentVersion, 'status' | 'reviewStatus'>): DocumentState {
  if (version.status === 'PROCESSING') return 'PROCESSING'
  if (version.status === 'FAILED') return 'FAILED'
  if (version.status === 'UPLOADED') return 'UPLOADED'
  if (version.reviewStatus === 'PENDING_REVIEW') return 'PENDING_REVIEW'
  if (version.reviewStatus === 'REJECTED') return 'REJECTED'
  return 'READY'
}

export function documentState(document: Pick<DocumentSummary, 'currentVersion' | 'governance'>): DocumentState {
  if (document.governance?.lifecycleStatus === 'RETIRED') return 'RETIRED'
  return versionState(document.currentVersion)
}
