import { useState } from 'react'
import { Alert, App as AntApp, Button, Form, Input, Modal, Popconfirm, Select, Space, Tag } from 'antd'
import { StableDatePicker } from '@/components/ui/StablePicker'
import { useMutation } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import dayjs from 'dayjs'
import { documentsApi } from '@/api/documents'
import type { Authority, DocumentDetail, Sensitivity } from '@/api/types'
import {
  AUTHORITY_COLORS,
  AUTHORITY_LABELS,
  REVIEW_STATUS_LABELS,
  SENSITIVITY_LABELS,
} from '@/lib/constants'
import { formatDate } from '@/lib/dates'
import { ComparisonPanel } from '@/components/documents/ComparisonPanel'

interface GovernancePanelProps {
  document: DocumentDetail
  role?: string
  /** Signed-in account: an administrator approving their own upload confirms a "Tự duyệt". */
  userId?: string
  /** Fallback for versions uploaded before the uploader's id was kept. */
  userName?: string
  onChanged: () => void
}

interface LabelsForm {
  authority: Authority
  sensitivity: Sensitivity
  ownerEmail?: string
  nextReviewDate?: dayjs.Dayjs
}

const toOptions = <T extends string>(labels: Record<T, string>) =>
  (Object.keys(labels) as T[]).map((value) => ({ value, label: labels[value] }))

/**
 * Labels, lifecycle and review of a document (ADR 0003): which LLM may read it,
 * how binding it is, and the versions waiting for a reviewer.
 */
export function GovernancePanel({ document, role, userId, userName, onChanged }: GovernancePanelProps) {
  const { message, modal } = AntApp.useApp()
  const [editing, setEditing] = useState(false)
  const [rejecting, setRejecting] = useState<string | null>(null)
  const [reason, setReason] = useState('')
  const [form] = Form.useForm<LabelsForm>()
  const governance = document.governance
  const isAdmin = role === 'ADMIN'
  // Only administrators review; a manager's upload waits for one (ADR 0013).
  const isReviewer = role === 'ADMIN'
  const retired = governance?.lifecycleStatus === 'RETIRED'
  const pending = document.versions.filter(
    (version) => version.reviewStatus === 'PENDING_REVIEW' && version.status === 'INGESTED',
  )

  const done = (text: string) => () => {
    message.success(text)
    onChanged()
  }
  const failed = (error: Error) => message.error(error.message)

  const approve = useMutation({
    mutationFn: (versionId: string) => documentsApi.approve(versionId),
    onSuccess: done('Đã duyệt. Phiên bản đang được đưa vào trợ lý AI.'),
    onError: failed,
  })
  const reject = useMutation({
    mutationFn: ({ versionId, note }: { versionId: string; note: string }) => documentsApi.reject(versionId, note),
    onSuccess: () => {
      setRejecting(null)
      setReason('')
      done('Đã từ chối phiên bản.')()
    },
    onError: failed,
  })
  const saveLabels = useMutation({
    mutationFn: (values: LabelsForm) =>
      documentsApi.updateLabels(document.id, {
        ...values,
        nextReviewDate: values.nextReviewDate ? values.nextReviewDate.format('YYYY-MM-DD') : undefined,
      }),
    onSuccess: () => {
      setEditing(false)
      done('Đã cập nhật nhãn; trợ lý AI dùng nhãn mới sau ít giây.')()
    },
    onError: failed,
  })
  const lifecycle = useMutation({
    mutationFn: () => (retired ? documentsApi.restore(document.id) : documentsApi.retire(document.id)),
    onSuccess: done(retired ? 'Đã khôi phục tài liệu.' : 'Tài liệu đã hết hiệu lực và được gỡ khỏi trợ lý AI.'),
    onError: failed,
  })

  if (!governance) return null
  const overdue = governance.nextReviewDate ? dayjs(governance.nextReviewDate).isBefore(dayjs(), 'day') : false

  return (
    <div style={{ marginBottom: 16 }}>
      <Space wrap size={[6, 6]} style={{ marginBottom: 8 }}>
        <Tag color={AUTHORITY_COLORS[governance.authority]}>{AUTHORITY_LABELS[governance.authority]}</Tag>
        <Tag color={governance.sensitivity === 'mat' ? 'red' : undefined}>
          {SENSITIVITY_LABELS[governance.sensitivity]}
        </Tag>
        {retired ? <Tag color="default">Hết hiệu lực</Tag> : null}
        {governance.ownerEmail ? <span className="muted">Phụ trách: {governance.ownerEmail}</span> : null}
        {governance.nextReviewDate ? (
          overdue ? (
            <Tag color="red">Quá hạn rà soát từ {formatDate(governance.nextReviewDate)}</Tag>
          ) : (
            <span className="muted">· Rà soát trước {formatDate(governance.nextReviewDate)}</span>
          )
        ) : null}
        {isAdmin ? (
          <>
            <Button
              size="small"
              onClick={() => {
                form.setFieldsValue({
                  authority: governance.authority,
                  sensitivity: governance.sensitivity,
                  ownerEmail: governance.ownerEmail ?? undefined,
                  nextReviewDate: governance.nextReviewDate ? dayjs(governance.nextReviewDate) : undefined,
                })
                setEditing(true)
              }}
            >
              Sửa nhãn
            </Button>
            <Popconfirm
              title={retired ? 'Khôi phục tài liệu?' : 'Cho tài liệu hết hiệu lực?'}
              description={
                retired
                  ? 'Phiên bản đã duyệt sẽ được đưa lại vào trợ lý AI.'
                  : 'Trợ lý AI sẽ không trích tài liệu này nữa; hồ sơ và tệp vẫn được giữ.'
              }
              onConfirm={() => lifecycle.mutate()}
            >
              <Button size="small" danger={!retired} loading={lifecycle.isPending}>
                {retired ? 'Khôi phục' : 'Cho hết hiệu lực'}
              </Button>
            </Popconfirm>
          </>
        ) : null}
      </Space>

      {document.replacedBy ? (
        <Alert
          type="info"
          showIcon
          style={{ marginBottom: 12 }}
          title={
            <>
              Đã có bản mới hơn
              {document.replacedBy.title ? (
                <>
                  :{' '}
                  {document.replacedBy.id ? (
                    <Link to={`/documents/${document.replacedBy.id}`}>{document.replacedBy.title}</Link>
                  ) : (
                    document.replacedBy.title
                  )}
                </>
              ) : null}
            </>
          }
          description="Trợ lý AI trả lời theo bản mới; tài liệu này được giữ để tra cứu."
        />
      ) : null}

      {pending.length > 0 ? (
        <Alert
          type="warning"
          showIcon
          title={`${pending.length} phiên bản chờ duyệt — chưa có trong trợ lý AI`}
          description={
            <Space direction="vertical" style={{ width: '100%' }}>
              {pending.map((version) => {
                const ownUpload = version.createdById ? version.createdById === userId : userName === version.createdBy
                return (
                  <div key={version.id}>
                    <Space wrap>
                      <span className="mono">v{version.versionNumber}</span>
                      <span className="muted">tải lên bởi {version.createdBy}</span>
                      <Tag>{REVIEW_STATUS_LABELS.PENDING_REVIEW}</Tag>
                      {isReviewer ? (
                        <>
                          <Button
                            size="small"
                            type="primary"
                            loading={approve.isPending && approve.variables === version.id}
                            onClick={() =>
                              ownUpload
                                ? modal.confirm({
                                    title: `Tự duyệt phiên bản v${version.versionNumber}?`,
                                    content:
                                      'Bạn là người tải lên phiên bản này. Sau khi duyệt, tài liệu được ghi vào Qdrant và Neo4j, và trợ lý AI bắt đầu dùng. Lịch sử ghi "Tự duyệt".',
                                    okText: 'Tự duyệt',
                                    cancelText: 'Hủy',
                                    onOk: () => approve.mutateAsync(version.id),
                                  })
                                : approve.mutate(version.id)
                            }
                          >
                            {ownUpload ? 'Tự duyệt' : 'Duyệt'}
                          </Button>
                          <Button size="small" onClick={() => setRejecting(version.id)}>
                            Từ chối
                          </Button>
                        </>
                      ) : (
                        <span className="muted">Chờ quản trị viên duyệt</span>
                      )}
                    </Space>
                    {/* Who may see it and choose is checked by the server. */}
                    {role && role !== 'EMPLOYEE' ? (
                      <ComparisonPanel versionId={version.id} onChanged={onChanged} />
                    ) : null}
                  </div>
                )
              })}
            </Space>
          }
        />
      ) : null}

      <Modal
        title="Nhãn tài liệu"
        open={editing}
        okText="Lưu"
        confirmLoading={saveLabels.isPending}
        onOk={() => form.submit()}
        onCancel={() => setEditing(false)}
      >
        <Form form={form} layout="vertical" onFinish={(values) => saveLabels.mutate(values)}>
          <Form.Item label="Mức ràng buộc" name="authority" rules={[{ required: true }]}>
            <Select options={toOptions(AUTHORITY_LABELS)} />
          </Form.Item>
          <Form.Item
            label="Mức nhạy cảm"
            name="sensitivity"
            rules={[{ required: true }]}
            extra="Mật: chỉ mô hình AI chạy nội bộ được đọc."
          >
            <Select options={toOptions(SENSITIVITY_LABELS)} />
          </Form.Item>
          <Form.Item label="Người chịu trách nhiệm" name="ownerEmail" rules={[{ type: 'email' }]}>
            <Input placeholder="ten@congty.vn" />
          </Form.Item>
          <Form.Item label="Hạn rà soát" name="nextReviewDate">
            <StableDatePicker format="DD/MM/YYYY" style={{ width: '100%' }} />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="Từ chối phiên bản"
        open={rejecting !== null}
        okText="Từ chối"
        okButtonProps={{ danger: true, disabled: !reason.trim() }}
        confirmLoading={reject.isPending}
        onOk={() => rejecting && reject.mutate({ versionId: rejecting, note: reason.trim() })}
        onCancel={() => setRejecting(null)}
      >
        <Input.TextArea
          rows={3}
          maxLength={1000}
          placeholder="Lý do (bắt buộc), ví dụ: sai số hiệu văn bản"
          value={reason}
          onChange={(event) => setReason(event.target.value)}
        />
      </Modal>
    </div>
  )
}
