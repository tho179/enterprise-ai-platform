/**
 * Formats a document may be uploaded in (ADR 0006); mirrors DocumentFormats.java.
 * Only PDF has pages and word boxes, so only PDF opens with the passage highlighted.
 */
export const DOCUMENT_EXTENSIONS = ['pdf', 'docx', 'xlsx', 'md', 'html', 'htm', 'txt'] as const

export const DOCUMENT_ACCEPT = DOCUMENT_EXTENSIONS.map((extension) => `.${extension}`).join(',')

export const DOCUMENT_FORMATS_HINT = 'PDF, Word (.docx), Excel (.xlsx), Markdown, HTML hoặc .txt'

export function extensionOf(name?: string | null): string {
  const match = /\.([a-z0-9]+)$/i.exec(name ?? '')
  return match ? match[1].toLowerCase() : ''
}

export function isSupportedDocument(name?: string | null): boolean {
  return (DOCUMENT_EXTENSIONS as readonly string[]).includes(extensionOf(name))
}

/** A missing format means PDF: everything ingested before ADR 0006 was PDF. */
export function isPdfFormat(format?: string | null): boolean {
  return !format || format.toLowerCase() === 'pdf'
}

export function formatLabel(format?: string | null): string {
  const value = (format || 'pdf').toLowerCase()
  return value === 'htm' ? 'HTML' : value === 'md' ? 'Markdown' : value.toUpperCase()
}

/**
 * How the original file is shown (ADR 0006). An uploaded HTML file is never
 * rendered with the app's origin: a blob URL inherits it, so its scripts could
 * act as the signed-in user. It goes into a sandboxed frame (no scripts, opaque
 * origin) and gets no "open in new tab" link. Text is shown as text; Office
 * files can only be downloaded.
 */
export type FileView =
  | { status: 'loading' }
  | { status: 'pdf'; url: string }
  | { status: 'html'; url: string }
  | { status: 'text'; text: string }
  | { status: 'download'; url: string }
  | { status: 'error'; message: string }

const OFFICE_EXTENSIONS: Record<string, string> = {
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'xlsx',
}

/** Picks the safe way to show a document's original file. */
export async function viewOf(blob: Blob): Promise<FileView> {
  const type = blob.type.split(';')[0].trim().toLowerCase()
  if (type === 'application/pdf') return { status: 'pdf', url: URL.createObjectURL(blob) }
  if (type === 'text/html') return { status: 'html', url: URL.createObjectURL(blob) }
  if (type.startsWith('text/')) return { status: 'text', text: await blob.text() }
  return { status: 'download', url: URL.createObjectURL(blob) }
}

export function downloadExtension(blob: Blob): string {
  return OFFICE_EXTENSIONS[blob.type.split(';')[0].trim().toLowerCase()] ?? 'bin'
}
