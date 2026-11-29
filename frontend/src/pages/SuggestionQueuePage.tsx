import { DownloadOutlined } from '@ant-design/icons'
import { App as AntApp, Button, Empty, Input, Modal, Segmented, Space, Table, Tag } from 'antd'
import type { TableProps } from 'antd'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { type QaSuggestion, suggestionsApi } from '@/api/suggestions'
import { PageHeader } from '@/components/ui/PageHeader'
import { ErrorState } from '@/components/ui/States'
import { formatDateTime } from '@/lib/dates'
import { usePageTitle } from '@/lib/usePageTitle'

const STATUS_LABELS: Record<QaSuggestion['status'], string> = {
  PENDING: 'Chờ duyệt',
  ACCEPTED: 'Đã nhận',
  REJECTED: 'Đã loại',
}

/**
 * Answers users rated 👍, offered as regression questions (ADR 0008). Accepting
 * one adds it to the test set with the passages it cited as gold; nothing is
 * added to the knowledge base. Personal data is masked; the asker cannot
 * review their own question.
 */
export function SuggestionQueuePage() {
  usePageTitle('Đề xuất từ người dùng')
  const queryClient = useQueryClient()
  const { message } = AntApp.useApp()
  const [status, setStatus] = useState<QaSuggestion['status']>('PENDING')
  const [rejecting, setRejecting] = useState<QaSuggestion | null>(null)
  const [reason, setReason] = useState('')

  const listQuery = useQuery({
    queryKey: ['qa-suggestions', status],
    queryFn: () => suggestionsApi.list(status),
  })
  const refresh = () => void queryClient.invalidateQueries({ queryKey: ['qa-suggestions'] })

  const accept = useMutation({
    mutationFn: (id: string) => suggestionsApi.accept(id),
    onSuccess: () => {
      message.success('Đã nhận vào bộ câu hỏi kiểm thử.')
      refresh()
    },
    onError: (error) => message.error(error.message),
  })
  const reject = useMutation({
    mutationFn: ({ id, note }: { id: string; note: string }) => suggestionsApi.reject(id, note),
    onSuccess: () => {
      message.success('Đã loại đề xuất.')
      setRejecting(null)
      setReason('')
      refresh()
    },
    onError: (error) => message.error(error.message),
  })

  const download = async () => {
    try {
      const items = await suggestionsApi.exportAccepted()
      const blob = new Blob([JSON.stringify(items, null, 1)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = 'eval_questions_tu_nguoi_dung.json'
      link.click()
      URL.revokeObjectURL(url)
    } catch (error) {
      message.error((error as Error).message)
    }
  }

  const columns: TableProps<QaSuggestion>['columns'] = [
    {
      title: 'Câu hỏi',
      key: 'question',
      width: '28%',
      render: (_, row) => (
        <Space direction="vertical" size={2}>
          <span style={{ fontWeight: 500 }}>{row.question}</span>
          <span className="muted text-sm">{formatDateTime(row.createdAt)}</span>
        </Space>
      ),
    },
    {
      title: 'Câu trả lời được đánh giá hữu ích',
      key: 'answer',
      render: (_, row) => (
        <div className="text-sm" style={{ whiteSpace: 'pre-wrap', maxHeight: 160, overflow: 'auto' }}>
          {row.answer}
        </div>
      ),
    },
    {
      title: 'Nguồn (gold)',
      key: 'sources',
      responsive: ['md'],
      width: '22%',
      render: (_, row) => (
        <Space direction="vertical" size={2}>
          <span>{row.documentTitles || '—'}</span>
          <span className="muted mono text-sm">{row.chunkIds.length} đoạn trích</span>
        </Space>
      ),
    },
    {
      title: '',
      key: 'actions',
      align: 'right',
      render: (_, row) =>
        row.status === 'PENDING' ? (
          <Space>
            <Button size="small" onClick={() => setRejecting(row)}>
              Loại
            </Button>
            <Button
              size="small"
              type="primary"
              loading={accept.isPending && accept.variables === row.id}
              onClick={() => accept.mutate(row.id)}
            >
              Nhận làm câu kiểm thử
            </Button>
          </Space>
        ) : (
          <Space direction="vertical" size={0} style={{ textAlign: 'right' }}>
            <Tag color={row.status === 'ACCEPTED' ? 'green' : undefined}>{STATUS_LABELS[row.status]}</Tag>
            <span className="muted text-sm">{row.reviewedBy}</span>
            {row.reviewNote ? <span className="muted text-sm">{row.reviewNote}</span> : null}
          </Space>
        ),
    },
  ]

  return (
    <div>
      <PageHeader
        title="Đề xuất từ người dùng"
        description="Câu trả lời được người hỏi đánh giá hữu ích (đã che dữ liệu cá nhân). Nhận một đề xuất thêm nó vào bộ câu hỏi kiểm thử; kho tri thức không thay đổi."
        actions={
          <Button icon={<DownloadOutlined />} onClick={() => void download()}>
            Tải bộ câu kiểm thử
          </Button>
        }
      />
      <Segmented
        style={{ marginBottom: 12 }}
        value={status}
        onChange={(value) => setStatus(value as QaSuggestion['status'])}
        options={(Object.keys(STATUS_LABELS) as QaSuggestion['status'][]).map((value) => ({
          value,
          label: STATUS_LABELS[value],
        }))}
      />
      {listQuery.isError ? (
        <ErrorState message="Không tải được danh sách đề xuất." onRetry={() => listQuery.refetch()} />
      ) : (
        <div className="table-card">
          <Table
            rowKey="id"
            size="small"
            loading={listQuery.isLoading}
            columns={columns}
            dataSource={listQuery.data ?? []}
            pagination={{ pageSize: 20, hideOnSinglePage: true }}
            locale={{ emptyText: <Empty description="Chưa có đề xuất nào." /> }}
          />
        </div>
      )}
      <Modal
        open={rejecting !== null}
        title="Loại đề xuất"
        okText="Loại"
        cancelText="Hủy"
        okButtonProps={{ disabled: !reason.trim(), loading: reject.isPending }}
        onCancel={() => setRejecting(null)}
        onOk={() => rejecting && reject.mutate({ id: rejecting.id, note: reason.trim() })}
      >
        <p className="muted text-sm">Ví dụ: câu trả lời đúng nhưng trích sai mục, câu hỏi quá riêng tư, trùng câu đã có.</p>
        <Input.TextArea rows={3} value={reason} maxLength={1000} onChange={(event) => setReason(event.target.value)} />
      </Modal>
    </div>
  )
}
