import { App as AntApp, Button, Empty, Space, Table, Tag } from 'antd'
import type { TableProps } from 'antd'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { documentsApi } from '@/api/documents'
import type { PendingReview } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/ui/PageHeader'
import { ErrorState } from '@/components/ui/States'
import { AUTHORITY_COLORS, AUTHORITY_LABELS, DOMAIN_LABELS, SENSITIVITY_LABELS } from '@/lib/constants'
import { formatDateTime } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { usePageTitle } from '@/lib/usePageTitle'

/**
 * Versions waiting for a reviewer before they reach the AI assistant (ADR 0003).
 * Approving publishes the version; rejecting needs a reason and is done on the
 * document page, where the reviewer can read the content first.
 */
export function ReviewQueuePage() {
  usePageTitle('Duyệt tài liệu')
  const { session } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { message, modal } = AntApp.useApp()

  const pendingQuery = useQuery({
    queryKey: ['document-reviews'],
    queryFn: () => documentsApi.pendingReviews(),
    refetchInterval: 30000,
  })

  const approve = useMutation({
    mutationFn: (versionId: string) => documentsApi.approve(versionId),
    onSuccess: () => {
      message.success('Đã duyệt. Phiên bản đang được đưa vào trợ lý AI.')
      void queryClient.invalidateQueries({ queryKey: ['document-reviews'] })
      void queryClient.invalidateQueries({ queryKey: ['documents'] })
    },
    onError: (error) => message.error(error.message),
  })

  // Only administrators review. An administrator may approve their own upload
  // (ADR 0013); they confirm it, and the history then records "Tự duyệt".
  // Managers' uploads always come here and wait for an administrator.
  const approveRow = (row: PendingReview, ownUpload: boolean) => {
    if (!ownUpload) {
      approve.mutate(row.versionId)
      return
    }
    modal.confirm({
      title: `Tự duyệt "${row.title}"?`,
      content:
        'Bạn là người tải lên phiên bản này. Sau khi duyệt, tài liệu được ghi vào Qdrant và đồ thị tri thức Neo4j, và trợ lý AI bắt đầu dùng. Lịch sử phiên bản ghi "Tự duyệt".',
      okText: 'Tự duyệt',
      cancelText: 'Hủy',
      onOk: () => approve.mutateAsync(row.versionId),
    })
  }

  const columns: TableProps<PendingReview>['columns'] = [
    {
      title: 'Tài liệu',
      key: 'title',
      render: (_, row) => (
        <Space direction="vertical" size={0}>
          <a onClick={() => navigate(`/documents/${row.documentId}`)}>{row.title}</a>
          <span className="muted mono">
            {row.documentCode} · v{row.versionNumber}
          </span>
        </Space>
      ),
    },
    {
      title: 'Nhãn',
      key: 'labels',
      render: (_, row) => (
        <Space wrap size={[4, 4]}>
          <Tag color={AUTHORITY_COLORS[row.governance.authority]}>{AUTHORITY_LABELS[row.governance.authority]}</Tag>
          <Tag>{DOMAIN_LABELS[row.governance.domain]}</Tag>
          <Tag color={row.governance.sensitivity === 'mat' ? 'red' : undefined}>
            {SENSITIVITY_LABELS[row.governance.sensitivity]}
          </Tag>
        </Space>
      ),
    },
    {
      title: 'Nội dung',
      key: 'size',
      responsive: ['md'],
      render: (_, row) => `${formatNumber(row.pageCount)} trang · ${formatNumber(row.chunkCount)} đoạn`,
    },
    {
      title: 'Tải lên',
      key: 'uploaded',
      render: (_, row) => (
        <Space direction="vertical" size={0}>
          <span>{row.uploadedBy}</span>
          <span className="muted">{formatDateTime(row.uploadedAt)}</span>
        </Space>
      ),
    },
    {
      title: '',
      key: 'actions',
      align: 'right',
      render: (_, row) => {
        // By account id; versions from before ids were kept fall back to the name.
        const ownUpload = row.uploadedById ? row.uploadedById === session?.id : session?.fullName === row.uploadedBy
        return (
          <Space>
            <Button size="small" onClick={() => navigate(`/documents/${row.documentId}`)}>
              Xem và từ chối
            </Button>
            {ownUpload ? <Tag color="blue">Bạn tải lên</Tag> : null}
            <Button
              size="small"
              type="primary"
              loading={approve.isPending && approve.variables === row.versionId}
              onClick={() => approveRow(row, ownUpload)}
            >
              {ownUpload ? 'Tự duyệt' : 'Duyệt'}
            </Button>
          </Space>
        )
      },
    },
  ]

  return (
    <div>
      <PageHeader
        title="Duyệt tài liệu"
        description='Phiên bản mới chỉ được trợ lý AI dùng sau khi quản lý hoặc quản trị viên duyệt. Người tải lên được tự duyệt; lịch sử ghi rõ "Tự duyệt".'
      />
      {pendingQuery.isError ? (
        <ErrorState message="Không tải được danh sách chờ duyệt." onRetry={() => pendingQuery.refetch()} />
      ) : (
        <div className="table-card">
          <Table
            rowKey="versionId"
            loading={pendingQuery.isLoading}
            columns={columns}
            dataSource={pendingQuery.data ?? []}
            pagination={false}
            locale={{ emptyText: <Empty description="Không có phiên bản nào chờ duyệt." /> }}
          />
        </div>
      )}
    </div>
  )
}
