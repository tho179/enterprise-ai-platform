import { useState } from 'react'
import { DownloadOutlined, PaperClipOutlined } from '@ant-design/icons'
import { App as AntApp, Button } from 'antd'
import { ticketsApi } from '@/api/tickets'
import type { Ticket } from '@/api/types'
import { formatBytes } from '@/lib/format'

/** The file attached to a ticket, downloadable by the requester and the IT staff. */
export function TicketAttachment({ ticket }: { ticket: Ticket }) {
  const { message } = AntApp.useApp()
  const [loading, setLoading] = useState(false)
  if (!ticket.attachmentName) return null

  const download = async () => {
    setLoading(true)
    try {
      await ticketsApi.downloadAttachment(ticket)
    } catch (error) {
      message.error(error instanceof Error ? error.message : 'Không tải được tệp đính kèm.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="upload-file">
      <PaperClipOutlined />
      <div className="grow">
        <div style={{ fontWeight: 500 }}>{ticket.attachmentName}</div>
        <div className="muted text-sm">
          {ticket.hasAttachment
            ? `Tệp đính kèm${ticket.attachmentSize ? ` · ${formatBytes(ticket.attachmentSize)}` : ''}`
            : 'Tệp chưa được tải lên máy chủ'}
        </div>
      </div>
      {ticket.hasAttachment ? (
        <Button size="small" icon={<DownloadOutlined />} loading={loading} onClick={() => void download()}>
          Tải về
        </Button>
      ) : null}
    </div>
  )
}
