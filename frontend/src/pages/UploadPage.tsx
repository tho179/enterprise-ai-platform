import { useEffect, useRef, useState } from 'react'
import {
  ArrowLeftOutlined,
  AuditOutlined,
  CloudUploadOutlined,
  FilePdfOutlined,
  FileTextOutlined,
  InboxOutlined,
  ReloadOutlined,
} from '@ant-design/icons'
import {
  Alert,
  App as AntApp,
  Button,
  Checkbox,
  Form,
  Input,
  Progress,
  Radio,
  Result,
  Steps,
  Tag,
  Upload,
} from 'antd'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { documentsApi } from '@/api/documents'
import type { UploadTicket } from '@/api/types'
import { PageHeader } from '@/components/ui/PageHeader'
import { Panel } from '@/components/ui/Panel'
import type { Authority, Domain, Role, Sensitivity } from '@/api/types'
import {
  AUTHORITY_LABELS,
  DOCUMENT_CATEGORIES,
  DOMAIN_LABELS,
  MAX_UPLOAD_BYTES,
  ROLE_LABELS,
  SENSITIVITY_LABELS,
} from '@/lib/constants'
import { DOCUMENT_ACCEPT, DOCUMENT_FORMATS_HINT, isSupportedDocument } from '@/lib/documentFormats'
import { formatNumber } from '@/lib/format'
import { usePageTitle } from '@/lib/usePageTitle'
import { canReviewDocuments } from '@/lib/permissions'
import { useAuth } from '@/auth/AuthContext'

const READER_ROLES: Role[] = ['EMPLOYEE', 'MANAGER', 'IT_SUPPORT']

interface UploadFormValues {
  documentCode: string
  title: string
  category: string
  allowedRoles?: Role[]
  authority: Authority
  domain: Domain
  sensitivity: Sensitivity
  ownerEmail?: string
}

const toOptions = <T extends string>(labels: Record<T, string>) =>
  (Object.keys(labels) as T[]).map((value) => ({ value, label: labels[value] }))

// What really happens (ADR 0003, 0012): nothing reaches the AI stores before a review.
const PIPELINE_STEPS = [
  { title: 'Tải tệp lên', description: 'Lưu tệp và kiểm tra định dạng, dung lượng.' },
  { title: 'Trích xuất văn bản', description: 'Đọc cấu trúc trang và tiêu đề mục (OCR nếu là PDF scan).' },
  { title: 'Chia đoạn', description: 'Chia theo Chương/Điều/mục, giữ ngữ cảnh và số trang.' },
  { title: 'Chờ duyệt', description: 'Quản trị viên duyệt (quản trị viên được tự duyệt bản mình tải); chưa dùng để trả lời.' },
  { title: 'Tạo embedding', description: 'Vector hóa đoạn trích bằng mô hình đa ngữ.' },
  { title: 'Ghi Qdrant và Neo4j', description: 'Vector vào Qdrant; tài liệu, đoạn, thực thể vào đồ thị tri thức. Thành phiên bản hiện hành.' },
]

const AUTHORITY_HINTS: Record<Authority, string> = {
  noi_bo_bat_buoc: 'Quy định bắt buộc: luôn được ưu tiên khi trả lời.',
  noi_bo_huong_dan: 'Hướng dẫn nội bộ: dùng khi không có quy định bắt buộc nói về việc đó.',
  tham_khao_ngoai: 'Tài liệu bên ngoài: câu trả lời ghi rõ "tham khảo, không phải quy định của công ty".',
}

const SENSITIVITY_HINTS: Record<Sensitivity, string> = {
  mat: 'Chỉ mô hình AI chạy nội bộ được đọc tài liệu này.',
  noi_bo: 'Dành cho người trong công ty; mọi mô hình AI đã cấu hình được đọc.',
  cong_khai: 'Không giới hạn mô hình AI.',
}

/** Backend step (1-5) and status -> index in PIPELINE_STEPS. */
function stepIndex(step: number | undefined, awaitingReview: boolean, done: boolean): number {
  if (awaitingReview) return 3
  if (done) return 5
  if (!step || step <= 1) return 1
  if (step <= 3) return 2
  return 4
}

export function UploadPage() {
  usePageTitle('Tải tài liệu')
  const [form] = Form.useForm<UploadFormValues>()
  const { message } = AntApp.useApp()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [file, setFile] = useState<File | null>(null)
  const [fileError, setFileError] = useState<string | null>(null)
  const [task, setTask] = useState<UploadTicket | null>(null)
  const invalidatedRef = useRef(false)
  const { session } = useAuth()
  // A manager's upload is theirs to look after and waits for an administrator.
  const isAdmin = canReviewDocuments(session?.role)

  const uploadMutation = useMutation({
    mutationFn: (formData: FormData) => documentsApi.upload(formData),
    onSuccess: (ticket) => {
      setTask(ticket)
      invalidatedRef.current = false
    },
  })

  const statusQuery = useQuery({
    queryKey: ['ingestion', task?.taskId],
    queryFn: () => documentsApi.ingestionStatus(task?.taskId as string),
    enabled: Boolean(task?.taskId),
    refetchInterval: (query) =>
      query.state.data?.status === 'PROCESSING' ? 1400 : false,
    retry: 1,
  })

  const status = statusQuery.data
  const phase = uploadMutation.isPending
    ? 'uploading'
    : task
      ? (status?.status ?? 'PROCESSING')
      : 'idle'
  const failed = phase === 'FAILED' || statusQuery.isError
  const finished = phase === 'INGESTED'
  // With the review gate the pipeline stops after chunking: the version waits for a reviewer.
  const awaitingReview = finished && /chờ duyệt/i.test(status?.message ?? '')
  const succeeded = finished && !awaitingReview
  const activeStep = task ? stepIndex(status?.step, awaitingReview, succeeded) : 0
  const authority = (Form.useWatch('authority', form) ?? 'noi_bo_bat_buoc') as Authority
  const sensitivity = (Form.useWatch('sensitivity', form) ?? 'noi_bo') as Sensitivity

  useEffect(() => {
    if (finished && !invalidatedRef.current) {
      invalidatedRef.current = true
      void queryClient.invalidateQueries({ queryKey: ['documents'] })
      if (task?.documentId) {
        void queryClient.invalidateQueries({ queryKey: ['document', task.documentId] })
      }
      if (awaitingReview) message.info('Đã tải lên. Tài liệu đang chờ duyệt.')
      else message.success('Tài liệu đã vào Qdrant và đồ thị tri thức.')
    }
  }, [finished, awaitingReview, queryClient, task?.documentId, message])

  const handleSubmit = (values: UploadFormValues) => {
    if (uploadMutation.isPending || task) return
    if (!file) {
      setFileError('Vui lòng chọn tệp tài liệu.')
      return
    }
    if (!isSupportedDocument(file.name)) {
      setFileError(`Chỉ hỗ trợ ${DOCUMENT_FORMATS_HINT}.`)
      return
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setFileError('Tệp vượt quá 25 MB.')
      return
    }
    setFileError(null)
    const formData = new FormData()
    formData.append('documentCode', values.documentCode.trim().toUpperCase())
    formData.append('title', values.title.trim())
    formData.append('category', values.category)
    if (values.allowedRoles?.length) {
      formData.append('allowedRoles', values.allowedRoles.join(','))
    }
    formData.append('authority', values.authority)
    formData.append('domain', values.domain)
    formData.append('sensitivity', values.sensitivity)
    if (isAdmin && values.ownerEmail?.trim()) {
      formData.append('ownerEmail', values.ownerEmail.trim())
    }
    formData.append('file', file)
    uploadMutation.mutate(formData)
  }

  const resetUpload = () => {
    setTask(null)
    setFile(null)
    setFileError(null)
    uploadMutation.reset()
    form.resetFields()
    invalidatedRef.current = false
  }

  const percent = finished || failed ? 100 : Math.min(90, 12 + activeStep * 16)

  return (
    <div>
      <Button
        type="text"
        icon={<ArrowLeftOutlined />}
        onClick={() => navigate('/documents')}
        style={{ paddingLeft: 0, marginBottom: 8 }}
      >
        Kho tài liệu
      </Button>
      <PageHeader
        title="Tải tài liệu"
        description="Đưa tài liệu mới (PDF, Word, Excel, Markdown, HTML, TXT) vào kho tri thức. Tài liệu chỉ được dùng để trả lời sau khi được duyệt và ghi vào Qdrant, Neo4j."
        actions={
          <Button icon={<FileTextOutlined />} onClick={() => navigate('/documents')}>
            Danh sách tài liệu
          </Button>
        }
      />

      <div className="upload-layout">
        <div className="stack">
          {finished ? (
            <Panel title="Kết quả nạp tài liệu">
              <Result
                status={awaitingReview ? 'info' : 'success'}
                title={awaitingReview ? 'Đã tải lên, đang chờ duyệt' : 'Nạp tài liệu thành công'}
                subTitle={
                  awaitingReview
                    ? isAdmin
                      ? `Đã tạo ${formatNumber(status?.chunkCount ?? 0)} đoạn trích. Tài liệu sẽ vào Qdrant và đồ thị tri thức Neo4j ngay khi được duyệt ở trang Duyệt tài liệu (bạn có thể tự duyệt).`
                      : `Đã tạo ${formatNumber(status?.chunkCount ?? 0)} đoạn trích. Quản trị viên đã được báo; bạn nhận thông báo khi tài liệu được duyệt hoặc bị từ chối.`
                    : `Đã tạo ${formatNumber(status?.chunkCount ?? 0)} đoạn trích, ghi vào Qdrant và đồ thị tri thức Neo4j.`
                }
                extra={[
                  ...(awaitingReview && isAdmin
                    ? [
                        <Button key="review" type="primary" icon={<AuditOutlined />} onClick={() => navigate('/documents/reviews')}>
                          Duyệt ngay
                        </Button>,
                      ]
                    : []),
                  <Button
                    key="view"
                    type={awaitingReview ? 'default' : 'primary'}
                    icon={<FileTextOutlined />}
                    onClick={() =>
                      navigate(
                        task?.documentId
                          ? `/documents/${task.documentId}`
                          : '/documents',
                      )
                    }
                  >
                    Xem tài liệu
                  </Button>,
                  <Button key="more" onClick={resetUpload}>
                    Tải tài liệu khác
                  </Button>,
                ]}
              />
            </Panel>
          ) : failed ? (
            <Panel title="Kết quả nạp tài liệu">
              <Result
                status="error"
                title="Nạp tài liệu thất bại"
                subTitle={
                  statusQuery.isError
                    ? 'Không kiểm tra được trạng thái nạp. Kiểm tra kết nối dịch vụ AI rồi thử lại.'
                    : status?.message ??
                      'Pipeline dừng trước khi hoàn tất. Kiểm tra dịch vụ AI và kho vector.'
                }
                extra={[
                  <Button
                    key="retry"
                    type="primary"
                    icon={<ReloadOutlined />}
                    onClick={resetUpload}
                  >
                    Thử lại
                  </Button>,
                  <Button key="back" onClick={() => navigate('/documents')}>
                    Về kho tài liệu
                  </Button>,
                ]}
              />
            </Panel>
          ) : (
            <Panel title="Thông tin tài liệu">
              {task && !finished ? (
                <div style={{ marginBottom: 18 }}>
                  <Alert
                    type="info"
                    showIcon
                    title="Pipeline đang xử lý tài liệu"
                    description="Trạng thái được cập nhật tự động. Không đóng trình duyệt nếu muốn theo dõi tiến trình."
                  />
                  <Progress
                    percent={percent}
                    status="active"
                    style={{ marginTop: 14 }}
                  />
                  <div className="row row--wrap" style={{ marginTop: 8 }}>
                    <Tag color="processing">
                      {PIPELINE_STEPS[activeStep]?.title ?? 'Đang xử lý'}
                    </Tag>
                    <span className="muted text-sm">
                      Bước {activeStep + 1}/{PIPELINE_STEPS.length}
                    </span>
                  </div>
                </div>
              ) : null}

              <Form
                form={form}
                layout="vertical"
                requiredMark={false}
                onFinish={handleSubmit}
                initialValues={{
                  category: 'Nội quy',
                  authority: 'noi_bo_bat_buoc',
                  domain: 'chung',
                  sensitivity: 'noi_bo',
                }}
                disabled={phase !== 'idle'}
              >
                <div className="form-grid form-grid--code">
                  <Form.Item
                    label="Mã tài liệu"
                    name="documentCode"
                    rules={[
                      { required: true, message: 'Vui lòng nhập mã tài liệu.' },
                      {
                        pattern: /^[A-Za-z0-9-]+$/,
                        message: 'Chỉ dùng chữ, số và dấu gạch ngang.',
                      },
                      { max: 32, message: 'Tối đa 32 ký tự.' },
                    ]}
                  >
                    <Input placeholder="DOC-NQLD" style={{ textTransform: 'uppercase' }} />
                  </Form.Item>
                  <Form.Item
                    label="Tiêu đề tài liệu"
                    name="title"
                    rules={[
                      { required: true, message: 'Vui lòng nhập tiêu đề.' },
                      { min: 5, message: 'Tiêu đề tối thiểu 5 ký tự.' },
                      { max: 200, message: 'Tiêu đề tối đa 200 ký tự.' },
                    ]}
                  >
                    <Input placeholder="Ví dụ: Nội quy Lao động 2026" />
                  </Form.Item>
                </div>

                {/*
                  Short lists are buttons, not dropdowns: every choice is visible, and
                  nothing can close a list before it is picked (some browser
                  extensions send stray clicks that closed the dropdowns here).
                */}
                <Form.Item
                  label="Danh mục"
                  name="category"
                  rules={[{ required: true, message: 'Chọn danh mục.' }]}
                >
                  <Radio.Group
                    className="choice-group"
                    optionType="button"
                    buttonStyle="solid"
                    options={DOCUMENT_CATEGORIES.map((item) => ({ value: item, label: item }))}
                    // The category suggests how binding the document is; the field
                    // below can still be changed.
                    onChange={(event) => {
                      const category = event.target.value as string
                      form.setFieldValue(
                        'authority',
                        category === 'Tham khảo'
                          ? 'tham_khao_ngoai'
                          : category === 'Hướng dẫn'
                            ? 'noi_bo_huong_dan'
                            : 'noi_bo_bat_buoc',
                      )
                    }}
                  />
                </Form.Item>
                <Form.Item
                  label="Mức ràng buộc"
                  name="authority"
                  rules={[{ required: true, message: 'Chọn mức ràng buộc.' }]}
                  extra={AUTHORITY_HINTS[authority]}
                >
                  <Radio.Group
                    className="choice-group"
                    optionType="button"
                    buttonStyle="solid"
                    options={toOptions(AUTHORITY_LABELS)}
                  />
                </Form.Item>
                <Form.Item
                  label="Lĩnh vực"
                  name="domain"
                  rules={[{ required: true, message: 'Chọn lĩnh vực.' }]}
                >
                  <Radio.Group
                    className="choice-group"
                    optionType="button"
                    buttonStyle="solid"
                    options={toOptions(DOMAIN_LABELS)}
                  />
                </Form.Item>
                <div className="form-grid">
                  <Form.Item
                    label="Mức nhạy cảm"
                    name="sensitivity"
                    rules={[{ required: true, message: 'Chọn mức nhạy cảm.' }]}
                    extra={SENSITIVITY_HINTS[sensitivity]}
                  >
                    <Radio.Group
                      className="choice-group"
                      optionType="button"
                      buttonStyle="solid"
                      options={toOptions(SENSITIVITY_LABELS)}
                    />
                  </Form.Item>
                  <Form.Item
                    label="Vai trò được xem"
                    name="allowedRoles"
                    extra="Không chọn: mọi người dùng đã đăng nhập. Quản trị viên luôn xem được."
                  >
                    <Checkbox.Group
                      className="choice-checks"
                      options={READER_ROLES.map((role) => ({ value: role, label: ROLE_LABELS[role] }))}
                    />
                  </Form.Item>
                </div>
                {isAdmin ? (
                  <Form.Item
                    label="Người chịu trách nhiệm"
                    name="ownerEmail"
                    rules={[{ type: 'email', message: 'Email không hợp lệ.' }]}
                    extra="Để trống: người tải lên."
                  >
                    <Input placeholder="ten@congty.vn" style={{ maxWidth: 420 }} />
                  </Form.Item>
                ) : (
                  <Form.Item label="Người chịu trách nhiệm" extra="Bạn phụ trách tài liệu này và tải được các phiên bản sau của nó.">
                    <Input value={session?.email} disabled style={{ maxWidth: 420 }} />
                  </Form.Item>
                )}

                <Form.Item label="Tệp tài liệu" required>
                  <Upload.Dragger
                    accept={DOCUMENT_ACCEPT}
                    maxCount={1}
                    showUploadList={false}
                    disabled={phase !== 'idle'}
                    beforeUpload={(selected) => {
                      setFile(selected)
                      setFileError(
                        selected.size > MAX_UPLOAD_BYTES
                          ? 'Tệp vượt quá 25 MB.'
                          : !isSupportedDocument(selected.name)
                            ? `Chỉ hỗ trợ ${DOCUMENT_FORMATS_HINT}.`
                            : null,
                      )
                      return false
                    }}
                  >
                    <p className="ant-upload-drag-icon">
                      <InboxOutlined />
                    </p>
                    <p className="ant-upload-text">
                      Kéo thả tệp vào đây hoặc bấm để chọn
                    </p>
                    <p className="ant-upload-hint">
                      {DOCUMENT_FORMATS_HINT} · Tối đa 25 MB · Giữ nguyên cấu trúc mục (PDF giữ cả số trang)
                    </p>
                  </Upload.Dragger>
                </Form.Item>

                {file ? (
                  <div className="upload-file">
                    <FilePdfOutlined style={{ color: 'var(--danger)' }} />
                    <div className="grow">
                      <div style={{ fontWeight: 500 }}>{file.name}</div>
                      <div className="muted text-sm">
                        {formatNumber(Math.round(file.size / 1024))} KB
                      </div>
                    </div>
                    <Button
                      size="small"
                      onClick={() => setFile(null)}
                      disabled={phase !== 'idle'}
                    >
                      Bỏ chọn
                    </Button>
                  </div>
                ) : null}

                {fileError ? (
                  <Alert
                    type="warning"
                    showIcon
                    title={fileError}
                    style={{ marginTop: 12 }}
                  />
                ) : null}
                {uploadMutation.isError ? (
                  <Alert
                    type="error"
                    showIcon
                    title={uploadMutation.error.message}
                    style={{ marginTop: 12 }}
                  />
                ) : null}

                <Button
                  type="primary"
                  htmlType="submit"
                  icon={<CloudUploadOutlined />}
                  loading={uploadMutation.isPending}
                  disabled={phase !== 'idle'}
                  className="mt-16"
                >
                  Bắt đầu nạp tài liệu
                </Button>
              </Form>
            </Panel>
          )}

          <Panel title="Lưu ý trước khi nạp">
            <ul className="plain-list">
              <li>Tài liệu nên có cấu trúc chương/mục rõ ràng để trích dẫn chính xác.</li>
              <li>Không tải lên tài liệu chứa dữ liệu cá nhân chưa được phép xử lý.</li>
              <li>Mỗi mã tài liệu chỉ dùng cho một tài liệu; phiên bản mới dùng chức năng “Tải phiên bản mới”.</li>
              <li>Quá trình nạp có thể mất vài phút tùy số trang và tải của dịch vụ AI.</li>
            </ul>
          </Panel>
        </div>

        <Panel title="Quy trình nạp" className="stepper-card">
          <Steps
            direction="vertical"
            size="small"
            current={activeStep}
            status={failed ? 'error' : succeeded ? 'finish' : awaitingReview ? 'wait' : 'process'}
            items={PIPELINE_STEPS}
          />
          <div className="step-note">
            <strong>Duyệt trước khi dùng:</strong> bản mới chỉ được trợ lý AI dùng và thay
            bản hiện hành sau khi được duyệt và ghi xong vào Qdrant, Neo4j. Chỉ quản trị
            viên duyệt: bản do quản lý tải lên chờ quản trị viên; quản trị viên được tự duyệt
            bản của mình (lịch sử ghi "Tự duyệt").
          </div>
          {succeeded ? (
            <Tag color="success" icon={<FileTextOutlined />} style={{ marginTop: 12 }}>
              Sẵn sàng tìm kiếm
            </Tag>
          ) : awaitingReview ? (
            <Tag color="gold" style={{ marginTop: 12 }}>
              Đang chờ duyệt
            </Tag>
          ) : null}
        </Panel>
      </div>
    </div>
  )
}
