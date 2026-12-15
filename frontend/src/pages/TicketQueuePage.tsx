import { useState } from 'react'
import {
  BulbOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CustomerServiceOutlined,
  ExclamationCircleOutlined,
  EditOutlined,
  FileSearchOutlined,
  ToolOutlined,
} from '@ant-design/icons'
import { Button, Form, Input, Modal, Radio, Skeleton, Table, Tag, App as AntApp } from 'antd'
import type { TableProps } from 'antd'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import { ticketsApi } from '@/api/tickets'
import type { Citation, Ticket, TicketCategory, TicketPriority, TicketStatus } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { CitationCard, CitationModal } from '@/components/citations/CitationList'
import { KpiCard } from '@/components/ui/KpiCard'
import { DecisionTimeline } from '@/components/workflow/DecisionTimeline'
import { ExternalAiHelp } from '@/components/workflow/ExternalAiHelp'
import { ProposeGuide } from '@/components/workflow/ProposeGuide'
import { TicketAttachment } from '@/components/workflow/TicketAttachment'
import { ChoiceButtons } from '@/components/ui/ChoiceButtons'
import { PageHeader } from '@/components/ui/PageHeader'
import { Panel } from '@/components/ui/Panel'
import { EmptyState, ErrorState } from '@/components/ui/States'
import { PriorityTag, StatusTag } from '@/components/ui/Tags'
import {
  STATUS_LABELS,
  TICKET_CATEGORY_LABELS,
  TICKET_PRIORITY_LABELS,
} from '@/lib/constants'
import { formatDateTime } from '@/lib/dates'
import { formatPercent } from '@/lib/format'
import { useDebounced } from '@/lib/useDebounced'
import { usePageTitle } from '@/lib/usePageTitle'

const PAGE_SIZE = 10

const ACTIVE_STATUSES: Ticket['status'][] = ['OPEN', 'REOPENED', 'IN_PROGRESS']
const STATUS_OPTIONS: Ticket['status'][] = [
  'OPEN',
  'IN_PROGRESS',
  'RESOLVED',
  'CLOSED',
  'REOPENED',
]

export function TicketQueuePage() {
  usePageTitle('Hàng đợi IT')
  const { message } = AntApp.useApp()
  const { session } = useAuth()
  const queryClient = useQueryClient()
  const [searchParams, setSearchParams] = useSearchParams()
  const [resolveForm] = Form.useForm<{ note: string }>()
  const [query, setQuery] = useState('')
  const [priorityFilter, setPriorityFilter] = useState('')
  const [chosenId, setChosenId] = useState<string | null>(null)
  const [resolveOpen, setResolveOpen] = useState(false)
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null)
  const statusFilter = searchParams.get('status') ?? ''

  const search = useDebounced(query.trim())
  const filterKey = `${statusFilter}|${priorityFilter}|${search}`
  // A new filter starts again at the first page.
  const [paging, setPaging] = useState({ filterKey, page: 1 })
  const page = paging.filterKey === filterKey ? paging.page : 1

  const ticketsQuery = useQuery({
    queryKey: ['tickets', 'queue', statusFilter, priorityFilter, search, page],
    queryFn: () =>
      ticketsApi.page({
        status: statusFilter ? [statusFilter as TicketStatus] : ACTIVE_STATUSES,
        priority: priorityFilter || undefined,
        q: search || undefined,
        page: page - 1,
        size: PAGE_SIZE,
      }),
    placeholderData: keepPreviousData,
  })
  const countsQuery = useQuery({ queryKey: ['tickets', 'counts'], queryFn: ticketsApi.counts })
  const counts = countsQuery.data

  const tickets = ticketsQuery.data?.content ?? []
  const total = ticketsQuery.data?.totalElements ?? 0
  const selectedTicket = tickets.find((ticket) => ticket.id === chosenId) ?? tickets[0] ?? null
  const selectedId = selectedTicket?.id ?? null

  // A suggestion runs a knowledge-base search (and an LLM call): only when asked
  // for, not on every ticket the IT staff click through.
  const [suggestionRequested, setSuggestionRequested] = useState<Set<string>>(() => new Set())
  const suggestionsQuery = useQuery({
    queryKey: ['ticket-suggestions', selectedId],
    queryFn: () => ticketsApi.suggestions(selectedId as string),
    enabled: Boolean(selectedId) && suggestionRequested.has(selectedId as string),
    staleTime: 5 * 60_000,
    retry: 0,
  })

  const refreshQueue = () => {
    void queryClient.invalidateQueries({ queryKey: ['tickets'] })
    void queryClient.invalidateQueries({ queryKey: ['notifications'] })
  }

  const assignMutation = useMutation({
    mutationFn: ticketsApi.assign,
    onSuccess: () => {
      message.success('Đã nhận xử lý ticket.')
      refreshQueue()
    },
    onError: (error) => {
      message.error(error.message)
      refreshQueue()
    },
  })

  const resolveMutation = useMutation({
    mutationFn: ({ id, note }: { id: string; note: string }) =>
      ticketsApi.resolve(id, note),
    onSuccess: () => {
      message.success('Đã đánh dấu ticket xử lý xong.')
      setResolveOpen(false)
      resolveForm.resetFields()
      refreshQueue()
    },
    onError: (error) => message.error(error.message),
  })

  const [reclassifyForm] = Form.useForm<{
    category: TicketCategory
    priority: TicketPriority
    comment?: string
  }>()
  const [reclassifyOpen, setReclassifyOpen] = useState(false)
  const reclassifyMutation = useMutation({
    mutationFn: ({ id, ...input }: { id: string; category: TicketCategory; priority: TicketPriority; comment?: string }) =>
      ticketsApi.reclassify(id, input),
    onSuccess: () => {
      message.success('Đã phân loại lại ticket.')
      setReclassifyOpen(false)
      refreshQueue()
      void queryClient.invalidateQueries({ queryKey: ['ticket-history'] })
    },
    onError: (error) => message.error(error.message),
  })

  const closeMutation = useMutation({
    mutationFn: ticketsApi.close,
    onSuccess: () => {
      message.success('Đã đóng ticket.')
      refreshQueue()
    },
    onError: (error) => message.error(error.message),
  })

  const setStatusFilter = (value: string) => {
    const next = new URLSearchParams(searchParams)
    if (value) next.set('status', value)
    else next.delete('status')
    setSearchParams(next, { replace: true })
  }

  const columns: TableProps<Ticket>['columns'] = [
    {
      title: 'Ticket',
      key: 'ticket',
      render: (_, ticket) => (
        <div className="table-title-cell">
          <span className="table-title">{ticket.title}</span>
          <span className="table-sub">
            {ticket.ticketCode} · {ticket.requesterName}
          </span>
        </div>
      ),
    },
    {
      title: 'Ưu tiên',
      key: 'priority',
      width: 100,
      render: (_, ticket) => <PriorityTag priority={ticket.priority} />,
    },
    {
      title: 'Trạng thái',
      key: 'status',
      width: 110,
      render: (_, ticket) => <StatusTag status={ticket.status} />,
    },
    {
      title: 'Phụ trách',
      key: 'assignee',
      width: 150,
      render: (_, ticket) => ticket.assigneeName ?? '—',
    },
  ]

  const suggestion = suggestionsQuery.data

  return (
    <div>
      <PageHeader
        title="Hàng đợi IT"
        description="Tiếp nhận, ưu tiên và xử lý yêu cầu hỗ trợ. Gợi ý xử lý được tổng hợp từ kho tri thức nội bộ."
        actions={
          <Tag icon={<ToolOutlined />} color="blue">
            {session?.fullName}
          </Tag>
        }
      />

      <div className="kpi-grid">
        <KpiCard label="Cần tiếp nhận" value={counts?.toAssign ?? '—'} hint="Mới hoặc mở lại" />
        <KpiCard label="Đang xử lý" value={counts?.inProgress ?? '—'} hint="Đã có người phụ trách" />
        <KpiCard label="Đã xử lý" value={counts?.done ?? '—'} hint="Chờ đóng hoặc đã đóng" />
        <KpiCard label="Khẩn cấp" value={counts?.urgent ?? '—'} hint="Chưa xử lý xong" />
      </div>

      <div className="queue-layout">
        <div className="queue-main">
          <div className="toolbar">
            <Input
              prefix={<FileSearchOutlined />}
              placeholder="Tìm mã ticket, tiêu đề hoặc người gửi"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              allowClear
              style={{ maxWidth: 340 }}
              aria-label="Tìm ticket"
            />
            <div className="toolbar__right muted text-sm">
              {total} ticket
            </div>
          </div>
          <div className="filter-rows">
            <div className="filter-row">
              <span className="filter-row__label">Trạng thái</span>
              <ChoiceButtons
                ariaLabel="Lọc theo trạng thái"
                allLabel="Chưa xong"
                value={statusFilter}
                onChange={(value) => setStatusFilter(value)}
                options={STATUS_OPTIONS.map((status) => ({
                  value: status,
                  label: STATUS_LABELS[status],
                }))}
              />
            </div>
            <div className="filter-row">
              <span className="filter-row__label">Ưu tiên</span>
              <ChoiceButtons
                ariaLabel="Lọc theo ưu tiên"
                allLabel="Tất cả"
                value={priorityFilter}
                onChange={(value) => setPriorityFilter(value)}
                options={(['URGENT', 'HIGH', 'MEDIUM', 'LOW'] as const).map((priority) => ({
                  value: priority,
                  label: TICKET_PRIORITY_LABELS[priority],
                }))}
              />
            </div>
          </div>

          {ticketsQuery.isError ? (
            <ErrorState
              message="Không tải được hàng đợi IT."
              onRetry={() => ticketsQuery.refetch()}
            />
          ) : tickets.length > 0 || ticketsQuery.isLoading ? (
            <div className="table-card">
              <Table<Ticket>
                rowKey="id"
                columns={columns}
                dataSource={tickets}
                loading={ticketsQuery.isLoading}
                pagination={{
                  current: page,
                  pageSize: PAGE_SIZE,
                  total,
                  onChange: (next) => setPaging({ filterKey, page: next }),
                  showSizeChanger: false,
                  hideOnSinglePage: true,
                }}
                scroll={{ x: 560 }}
                rowClassName={(ticket) =>
                  ticket.id === selectedId ? 'table-row--selected' : ''
                }
                onRow={(ticket) => ({
                  onClick: () => setChosenId(ticket.id),
                  style: { cursor: 'pointer' },
                })}
              />
            </div>
          ) : (
            <EmptyState
              title="Hàng đợi đang trống"
              description="Không có ticket phù hợp bộ lọc hiện tại."
            />
          )}
        </div>

        <aside className="queue-detail">
          {selectedTicket ? (
            <Panel
              title={
                <span className="row" style={{ gap: 8 }}>
                  {selectedTicket.ticketCode}
                  <StatusTag status={selectedTicket.status} />
                </span>
              }
              extra={<PriorityTag priority={selectedTicket.priority} />}
            >
              <div className="stack" style={{ gap: 14 }}>
                <div>
                  <h3 style={{ margin: 0, fontSize: 15 }}>{selectedTicket.title}</h3>
                  <div className="muted text-sm mt-8">
                    {selectedTicket.requesterName} ·{' '}
                    {formatDateTime(selectedTicket.createdAt)}
                  </div>
                </div>

                <div className="row row--wrap">
                  <Tag>{TICKET_CATEGORY_LABELS[selectedTicket.category]}</Tag>
                  {selectedTicket.aiConfidence !== null &&
                  selectedTicket.aiConfidence !== undefined ? (
                    <Tag color="cyan">
                      AI {formatPercent(selectedTicket.aiConfidence)}
                    </Tag>
                  ) : null}
                  <Tag>{selectedTicket.assigneeName ?? 'Chưa phân công'}</Tag>
                </div>

                <div>
                  <div className="muted text-sm">Mô tả</div>
                  <div className="chunk-content mt-8">
                    {selectedTicket.description}
                  </div>
                </div>

                <TicketAttachment ticket={selectedTicket} />

                {selectedTicket.resolutionNote ? (
                  <div>
                    <div className="muted text-sm">Kết quả xử lý</div>
                    <div className="chunk-content mt-8">
                      {selectedTicket.resolutionNote}
                    </div>
                  </div>
                ) : null}

                <div className="row row--wrap">
                  {selectedTicket.status === 'OPEN' ||
                  selectedTicket.status === 'REOPENED' ? (
                    <Button
                      type="primary"
                      icon={<CustomerServiceOutlined />}
                      loading={assignMutation.isPending}
                      onClick={() => assignMutation.mutate(selectedTicket.id)}
                    >
                      Nhận xử lý
                    </Button>
                  ) : null}
                  {selectedTicket.status === 'IN_PROGRESS' ? (
                    <Button
                      type="primary"
                      icon={<CheckCircleOutlined />}
                      onClick={() => {
                        resolveForm.resetFields()
                        setResolveOpen(true)
                      }}
                    >
                      Xử lý xong
                    </Button>
                  ) : null}
                  {selectedTicket.status === 'RESOLVED' ? (
                    <Button
                      icon={<CheckCircleOutlined />}
                      loading={closeMutation.isPending}
                      onClick={() => closeMutation.mutate(selectedTicket.id)}
                    >
                      Đóng ticket
                    </Button>
                  ) : null}
                  {selectedTicket.status === 'CLOSED' ? (
                    <Tag color="default" icon={<CheckCircleOutlined />}>
                      Ticket đã đóng
                    </Tag>
                  ) : (
                    <Button
                      icon={<EditOutlined />}
                      onClick={() => {
                        reclassifyForm.setFieldsValue({
                          category:
                            selectedTicket.category === 'UNCLASSIFIED' ? 'OTHER' : selectedTicket.category,
                          priority: selectedTicket.priority,
                          comment: '',
                        })
                        setReclassifyOpen(true)
                      }}
                    >
                      Phân loại lại
                    </Button>
                  )}
                  {selectedTicket.resolutionNote &&
                  (selectedTicket.status === 'RESOLVED' || selectedTicket.status === 'CLOSED') ? (
                    <ProposeGuide key={selectedTicket.id} ticket={selectedTicket} />
                  ) : null}
                </div>

                <div className="queue-suggestion">
                  <div className="queue-suggestion__head">
                    <Tag color="cyan" icon={<BulbOutlined />}>
                      AI gợi ý xử lý
                    </Tag>
                    <span className="muted text-sm">
                      {suggestion?.source === 'checklist'
                        ? 'Danh sách kiểm tra theo danh mục — kho tri thức chưa có tài liệu phù hợp'
                        : 'Dựa trên kho tri thức nội bộ'}
                    </span>
                  </div>
                  {!suggestionRequested.has(selectedTicket.id) && !suggestion ? (
                    <div className="stack" style={{ gap: 8, alignItems: 'flex-start' }}>
                      <span className="muted text-sm">
                        AI tìm trong kho tri thức các bước xử lý cho sự cố này (có thể mất vài chục giây).
                      </span>
                      <Button
                        icon={<BulbOutlined />}
                        onClick={() =>
                          setSuggestionRequested((current) => new Set(current).add(selectedTicket.id))
                        }
                      >
                        Lấy gợi ý từ AI
                      </Button>
                    </div>
                  ) : suggestionsQuery.isLoading ? (
                    <Skeleton active paragraph={{ rows: 3 }} />
                  ) : suggestionsQuery.isError ? (
                    <ErrorState
                      message="Không tải được gợi ý xử lý."
                      onRetry={() => suggestionsQuery.refetch()}
                    />
                  ) : suggestion ? (
                    <div className="stack" style={{ gap: 12 }}>
                      <div className="suggestion-steps">
                        {suggestion.steps.map((step, index) => (
                          <div key={step} className="suggestion-step">
                            <span className="suggestion-step__index">{index + 1}</span>
                            <span className="suggestion-step__text">{step}</span>
                          </div>
                        ))}
                      </div>
                      {suggestion.citations.length > 0 ? (
                        <div>
                          <div className="muted text-sm" style={{ marginBottom: 6 }}>
                            Nguồn tham khảo
                          </div>
                          {suggestion.citations.map((citation) => (
                            <CitationCard
                              key={`${citation.index}-${citation.chunk_id}`}
                              citation={citation}
                              onSelect={setSelectedCitation}
                            />
                          ))}
                        </div>
                      ) : (
                        <div className="muted text-sm">
                          Không tìm thấy tài liệu tham khảo phù hợp.
                        </div>
                      )}
                    </div>
                  ) : null}
                  {selectedTicket.status !== 'RESOLVED' && selectedTicket.status !== 'CLOSED' ? (
                    <div className="mt-8">
                      <ExternalAiHelp
                        key={selectedTicket.id}
                        ticket={selectedTicket}
                        prominent={Boolean(suggestion) && suggestion?.source !== 'kb'}
                      />
                    </div>
                  ) : null}
                </div>

                <div>
                  <div className="muted text-sm" style={{ marginBottom: 8 }}>
                    Nhật ký xử lý
                  </div>
                  <DecisionTimeline
                    queryKey={['ticket-history', selectedTicket.id, selectedTicket.status, selectedTicket.category, selectedTicket.priority]}
                    load={() => ticketsApi.history(selectedTicket.id)}
                  />
                </div>
              </div>
            </Panel>
          ) : (
            <Panel title="Chi tiết ticket">
              <EmptyState
                title="Chọn một ticket"
                description="Chọn ticket bên trái để xem chi tiết và gợi ý xử lý."
              />
            </Panel>
          )}
        </aside>
      </div>

      <Modal
        title="Hoàn tất xử lý"
        open={resolveOpen}
        onCancel={() => {
          if (resolveMutation.isPending) return
          setResolveOpen(false)
          resolveForm.resetFields()
        }}
        okText="Đánh dấu đã xử lý"
        cancelText="Hủy"
        confirmLoading={resolveMutation.isPending}
        onOk={() => resolveForm.submit()}
        destroyOnHidden
      >
        <p className="muted text-sm" style={{ marginTop: 0 }}>
          Ghi lại kết quả để người gửi và bộ phận IT có thể tra cứu sau này.
        </p>
        <Form
          form={resolveForm}
          layout="vertical"
          requiredMark={false}
          onFinish={(values) => {
            if (!selectedTicket) return
            resolveMutation.mutate({ id: selectedTicket.id, note: values.note.trim() })
          }}
        >
          <Form.Item
            label="Kết quả xử lý"
            name="note"
            rules={[
              { required: true, message: 'Vui lòng nhập kết quả.' },
              { min: 10, message: 'Kết quả tối thiểu 10 ký tự.' },
              { max: 1000, message: 'Kết quả tối đa 1000 ký tự.' },
            ]}
          >
            <Input.TextArea
              rows={4}
              maxLength={1000}
              showCount
              placeholder="Ví dụ: Đã cấp lại quyền truy cập, xác nhận với người dùng qua điện thoại."
            />
          </Form.Item>
        </Form>
      </Modal>

      <CitationModal
        citation={selectedCitation}
        open={selectedCitation !== null}
        onClose={() => setSelectedCitation(null)}
      />

      <div className="docs-footnote">
        <ClockCircleOutlined /> Ticket khẩn cấp nên được ưu tiên theo thứ tự: Khẩn
        cấp → Cao → Trung bình → Thấp.
        <ExclamationCircleOutlined style={{ marginLeft: 8 }} /> Chỉ đóng ticket sau
        khi người gửi xác nhận.
      </div>
      <Modal
        title={selectedTicket ? `Phân loại lại ${selectedTicket.ticketCode}` : 'Phân loại lại'}
        open={reclassifyOpen && selectedTicket !== null}
        onCancel={() => setReclassifyOpen(false)}
        okText="Lưu phân loại"
        cancelText="Hủy"
        confirmLoading={reclassifyMutation.isPending}
        onOk={() => reclassifyForm.submit()}
        destroyOnHidden
      >
        {selectedTicket?.aiCategory ? (
          <div className="muted text-sm" style={{ marginBottom: 12 }}>
            AI đề xuất ban đầu: {TICKET_CATEGORY_LABELS[selectedTicket.aiCategory]}
            {selectedTicket.aiPriority ? ` · ${TICKET_PRIORITY_LABELS[selectedTicket.aiPriority]}` : ''}
          </div>
        ) : null}
        <Form
          form={reclassifyForm}
          layout="vertical"
          requiredMark={false}
          onFinish={(values) =>
            selectedTicket && reclassifyMutation.mutate({ id: selectedTicket.id, ...values })
          }
        >
          <Form.Item label="Danh mục" name="category" rules={[{ required: true }]}>
            <Radio.Group
              className="choice-group"
              optionType="button"
              buttonStyle="solid"
              options={(['NETWORK', 'HARDWARE', 'SOFTWARE', 'ACCOUNT', 'OTHER'] as TicketCategory[]).map(
                (value) => ({ value, label: TICKET_CATEGORY_LABELS[value] }),
              )}
            />
          </Form.Item>
          <Form.Item label="Mức ưu tiên" name="priority" rules={[{ required: true }]}>
            <Radio.Group
              className="choice-group"
              optionType="button"
              buttonStyle="solid"
              options={(['URGENT', 'HIGH', 'MEDIUM', 'LOW'] as TicketPriority[]).map((value) => ({
                value,
                label: TICKET_PRIORITY_LABELS[value],
              }))}
            />
          </Form.Item>
          <Form.Item label="Lý do (không bắt buộc)" name="comment" rules={[{ max: 1000 }]}>
            <Input.TextArea rows={2} maxLength={1000} placeholder="Ví dụ: lỗi do tài khoản hết hạn, không phải mạng" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
