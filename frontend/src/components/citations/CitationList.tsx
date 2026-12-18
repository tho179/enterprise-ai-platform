import { FileTextOutlined, GlobalOutlined, LinkOutlined, LoadingOutlined } from '@ant-design/icons'
import { Alert, Modal, Spin, Tag } from 'antd'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { documentsApi } from '@/api/documents'
import { normalizeError } from '@/api/errors'
import type { Citation } from '@/api/types'
import { AUTHORITY_COLORS, AUTHORITY_LABELS } from '@/lib/constants'
import { formatLabel, isPdfFormat } from '@/lib/documentFormats'
import { formatRelevance } from '@/lib/format'

/** Citations without a source_type come from Qdrant, i.e. uploaded documents. */
export function isUploadCitation(citation: Citation): boolean {
  return !citation.source_type || citation.source_type === 'upload'
}

const SOURCE_LABELS: Record<string, string> = {
  upload: 'Tài liệu tải lên',
  pdf: 'KB1 · PDF',
  web: 'KB2 · Web',
}

export function sourceLabel(citation: Citation): string {
  return SOURCE_LABELS[citation.source_type || 'upload'] ?? 'Nguồn khác'
}

function isWebUrl(uri?: string | null): uri is string {
  return !!uri && /^https?:\/\//i.test(uri)
}

/** A passage of a KB1 PDF: document-service opens its original file with the passage highlighted. */
function isKbPdfCitation(citation: Citation): boolean {
  return citation.source_type === 'pdf' && !!citation.chunk_id && !isWebUrl(citation.source_uri)
}

export function CitationCard({
  citation,
  active,
  onSelect,
}: {
  citation: Citation
  active?: boolean
  onSelect?: (citation: Citation) => void
}) {
  const section = citation.section_path?.join(' ')
  return (
    <button
      type="button"
      className={`citation-card${active ? ' citation-card--active' : ''}`}
      aria-pressed={active}
      onClick={() => onSelect?.(citation)}
    >
      <div className="citation-card__head">
        <span className="citation-card__index">{citation.index}</span>
        <span className="citation-card__path">
          {/* Several documents may state the same rule: the name tells them apart. */}
          {citation.title || section || 'Đoạn trích'}
        </span>
        {typeof citation.score === 'number' ? (
          <span className="score-pill" style={{ marginLeft: 'auto' }} title="Điểm liên quan của đoạn trích">
            {formatRelevance(citation.score)}
          </span>
        ) : null}
      </div>
      {citation.title && section ? <div className="citation-card__section">{section}</div> : null}
      <div className="citation-card__meta">
        {citation.authority ? (
          // ADR 0003: a binding rule, internal guidance or an external reference.
          <Tag color={AUTHORITY_COLORS[citation.authority]} style={{ marginInlineEnd: 0 }}>
            {AUTHORITY_LABELS[citation.authority]}
          </Tag>
        ) : null}
        <span>{sourceLabel(citation)}</span>
        <span>{citation.pages || 'Không rõ trang'}</span>
      </div>
      <div className="citation-card__snippet">{citation.snippet}</div>
    </button>
  )
}

type PdfState =
  | { status: 'loading' }
  | { status: 'ready'; url: string }
  | { status: 'error'; message: string }

function ChunkPdfViewer({ citation }: { citation: Citation }) {
  const [pdf, setPdf] = useState<PdfState>({ status: 'loading' })

  const kb = isKbPdfCitation(citation)

  useEffect(() => {
    let revoked: string | null = null
    if (!citation.chunk_id || (!kb && !citation.document_id)) {
      setPdf({
        status: 'error',
        message: 'Trích dẫn này thiếu mã tài liệu để mở PDF.',
      })
      return
    }
    setPdf({ status: 'loading' })
    const load = kb
      ? documentsApi.kbChunkPdfUrl(citation.chunk_id)
      : documentsApi.chunkPdfUrl(citation.document_id as string, citation.chunk_id)
    load
      .then((url) => {
        revoked = url
        setPdf({ status: 'ready', url })
      })
      .catch((error) => {
        const problem = normalizeError(error)
        // 415: the document is not a PDF (ADR 0006), e.g. a citation saved
        // in the chat history before the format was recorded.
        setPdf({
          status: 'error',
          message:
            problem.status === 415
              ? 'Tài liệu này không phải PDF nên không có bản tô vàng; nội dung đoạn trích ở bên dưới.'
              : problem.message,
        })
      })
    return () => {
      if (revoked) URL.revokeObjectURL(revoked)
    }
  }, [kb, citation.document_id, citation.chunk_id])

  if (pdf.status === 'loading') {
    return (
      <div className="citation-preview citation-preview--loading">
        <Spin
          indicator={<LoadingOutlined spin />}
          tip={
            kb
              ? 'Đang đọc trang gốc và tô vàng đoạn trích (lần đầu có thể mất vài giây)…'
              : 'Đang tạo PDF với đoạn trích tô vàng…'
          }
        />
      </div>
    )
  }
  if (pdf.status === 'error') {
    return (
      <Alert
        type="warning"
        showIcon
        title="Không mở được PDF"
        description={pdf.message}
      />
    )
  }
  return (
    <div className="citation-preview">
      <iframe
        title={`PDF gốc đã tô vàng: ${citation.pages}`}
        src={`${pdf.url}#nameddest=evidence`}
      />
      <div className="citation-preview__foot">
        <span className="muted">PDF gốc đã tô vàng đoạn dẫn chứng.</span>
        <a
          href={`${pdf.url}#nameddest=evidence`}
          target="_blank"
          rel="noopener noreferrer"
        >
          Mở tab mới
        </a>
      </div>
    </div>
  )
}

/** A KB1 PDF or KB2 web page: not stored by the backend, opened by its source_uri. */
function KbSource({ citation }: { citation: Citation }) {
  const web = isWebUrl(citation.source_uri)
  return (
    <div>
      <div className="muted text-sm">Nguồn trong cơ sở tri thức</div>
      <div className="row" style={{ marginTop: 4, flexWrap: 'wrap' }}>
        <Tag icon={web ? <GlobalOutlined /> : <FileTextOutlined />}>{sourceLabel(citation)}</Tag>
        <span style={{ fontWeight: 600 }}>{citation.title || 'Không rõ tiêu đề'}</span>
      </div>
      {web ? (
        <a
          href={citation.source_uri as string}
          target="_blank"
          rel="noopener noreferrer"
          style={{ display: 'inline-block', marginTop: 6 }}
        >
          <LinkOutlined /> Mở trang nguồn
        </a>
      ) : citation.source_uri ? (
        <div className="mono text-sm" style={{ marginTop: 6, wordBreak: 'break-all' }}>
          {citation.source_uri}
        </div>
      ) : null}
    </div>
  )
}

export function CitationModal({
  citation,
  open,
  onClose,
}: {
  citation: Citation | null
  open: boolean
  onClose: () => void
}) {
  return (
    <Modal
      open={open}
      onCancel={onClose}
      title={
        citation ? (
          <span>
            Trích dẫn [{citation.index}] · {citation.pages}
          </span>
        ) : (
          'Trích dẫn'
        )
      }
      width={960}
      styles={{ body: { maxHeight: '76vh', overflowY: 'auto' } }}
      footer={
        citation?.document_id && isUploadCitation(citation) ? (
          <Link to={`/documents/${citation.document_id}`} onClick={onClose}>
            <Tag color="blue" style={{ cursor: 'pointer', margin: 0 }}>
              <FileTextOutlined /> Thông tin tài liệu gốc
            </Tag>
          </Link>
        ) : null
      }
    >
      {citation ? (
        <div className="stack" style={{ gap: 14 }}>
          {citation.amended_note ? (
            <Alert type="warning" showIcon title="Điều này đã được sửa đổi" description={`${citation.amended_note}.`} />
          ) : null}
          {isUploadCitation(citation) && isPdfFormat(citation.file_format) ? (
            <div>
              <div className="muted text-sm">PDF gốc với đoạn trích được tô vàng</div>
              <ChunkPdfViewer citation={citation} />
            </div>
          ) : isUploadCitation(citation) ? (
            <Alert
              type="info"
              showIcon
              title={`Tài liệu nội bộ dạng ${formatLabel(citation.file_format)}`}
              description="Định dạng này không có trang để tô vàng; đoạn trích bên dưới là nguyên văn của mục được trích dẫn. Mở tệp gốc ở “Thông tin tài liệu gốc”."
            />
          ) : isKbPdfCitation(citation) ? (
            <div className="stack" style={{ gap: 8 }}>
              <KbSource citation={citation} />
              <div className="muted text-sm">PDF gốc với đoạn trích được tô vàng</div>
              <ChunkPdfViewer citation={citation} />
            </div>
          ) : (
            <KbSource citation={citation} />
          )}
          <div>
            <div className="muted text-sm">Đường dẫn mục</div>
            <div style={{ fontWeight: 600, marginTop: 2 }}>
              {citation.section_path?.join(' ') || '—'}
            </div>
          </div>
          <div>
            <div className="muted text-sm">Nội dung đoạn trích</div>
            <div className="chunk-content mt-8">{citation.snippet}</div>
          </div>
          <div className="row">
            {typeof citation.score === 'number' ? <Tag>Điểm liên quan: {citation.score.toFixed(3)}</Tag> : null}
            <Tag className="mono">Chunk: {citation.chunk_id}</Tag>
          </div>
        </div>
      ) : null}
    </Modal>
  )
}
