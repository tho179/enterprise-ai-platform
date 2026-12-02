import { DownloadOutlined, LoadingOutlined, MessageOutlined } from '@ant-design/icons'
import { Alert, Button, Modal, Spin } from 'antd'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { documentsApi } from '@/api/documents'
import { normalizeError } from '@/api/errors'
import { downloadExtension, type FileView, viewOf } from '@/lib/documentFormats'

export interface PdfTarget {
  id: string
  title: string
}

function DocumentFile({ id, title }: PdfTarget) {
  const [view, setView] = useState<FileView>({ status: 'loading' })
  const [downloadName, setDownloadName] = useState('tai-lieu')

  useEffect(() => {
    let url: string | null = null
    let cancelled = false
    documentsApi
      .file(id)
      .then(async (blob) => {
        const next = await viewOf(blob)
        if ('url' in next) url = next.url
        if (cancelled) {
          if (url) URL.revokeObjectURL(url)
          return
        }
        setDownloadName(`${title}.${downloadExtension(blob)}`)
        setView(next)
      })
      .catch((error) => {
        if (!cancelled) setView({ status: 'error', message: normalizeError(error).message })
      })
    return () => {
      cancelled = true
      if (url) URL.revokeObjectURL(url)
    }
  }, [id, title])

  if (view.status === 'loading') {
    return (
      <div className="citation-preview citation-preview--loading">
        <Spin indicator={<LoadingOutlined spin />} tip="Đang tải tệp…" />
      </div>
    )
  }
  if (view.status === 'error') {
    return <Alert type="warning" showIcon title="Không mở được tệp" description={view.message} />
  }
  if (view.status === 'text') {
    return (
      <div className="citation-preview">
        <pre className="chunk-content" style={{ maxHeight: '64vh', overflow: 'auto', whiteSpace: 'pre-wrap' }}>
          {view.text}
        </pre>
      </div>
    )
  }
  if (view.status === 'html') {
    return (
      <div className="citation-preview">
        <iframe className="document-pdf__frame" title={`Tệp HTML: ${title}`} src={view.url} sandbox="" />
        <div className="citation-preview__foot">
          <span className="muted">Phiên bản hiện hành · hiển thị an toàn, không chạy script</span>
        </div>
      </div>
    )
  }
  if (view.status === 'download') {
    return (
      <Alert
        type="info"
        showIcon
        title="Trình duyệt không xem trực tiếp được tệp Word/Excel"
        description={
          <span>
            Nội dung đã trích xuất có ở tab <b>Nội dung</b> của trang chi tiết.{' '}
            <a href={view.url} download={downloadName}>
              <DownloadOutlined /> Tải tệp gốc
            </a>
          </span>
        }
      />
    )
  }
  return (
    <div className="citation-preview">
      <iframe className="document-pdf__frame" title={`PDF: ${title}`} src={view.url} />
      <div className="citation-preview__foot">
        <span className="muted">Phiên bản hiện hành</span>
        <a href={view.url} target="_blank" rel="noopener noreferrer">
          Mở tab mới
        </a>
      </div>
    </div>
  )
}

/** Original file of a document, with a shortcut to ask the assistant about it. */
export function DocumentPdfModal({
  target,
  onClose,
  onAsk,
}: {
  target: PdfTarget | null
  onClose: () => void
  onAsk?: (target: PdfTarget) => void
}) {
  return (
    <Modal
      open={target !== null}
      onCancel={onClose}
      title={<span className="document-pdf__title">{target?.title}</span>}
      width={960}
      destroyOnHidden
      // "Hỏi về tài liệu này" moves focus to the chat composer; returning it to
      // the sidebar link on close would steal it back.
      focusTriggerAfterClose={false}
      footer={
        target ? (
          <div className="document-pdf__actions">
            <Link to={`/documents/${target.id}`} onClick={onClose}>
              Chi tiết tài liệu
            </Link>
            {onAsk ? (
              <Button type="primary" icon={<MessageOutlined />} onClick={() => onAsk(target)}>
                Hỏi về tài liệu này
              </Button>
            ) : null}
          </div>
        ) : null
      }
    >
      {target ? <DocumentFile key={target.id} id={target.id} title={target.title} /> : null}
    </Modal>
  )
}
