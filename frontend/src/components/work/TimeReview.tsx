import { useState } from 'react'
import { App as AntApp, Button, Input, Modal, Table, Tag } from 'antd'
import type { TableProps } from 'antd'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { timeApi, type TimeEntry, type TimeStatus } from '@/api/work'
import { ChoiceButtons } from '@/components/ui/ChoiceButtons'
import { ErrorState } from '@/components/ui/States'
import { formatDate, weekdayLabel } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { ACTIVITY_LABELS, TIME_STATUS } from '@/lib/work'

const PAGE_SIZE = 50

/** The team's hours: tick several entries and confirm them, or reject them with a reason; person narrows it to one employee. */
export function TimeReview({ person, onClearPerson }: { person?: { id: string; name: string }; onClearPerson?: () => void } = {}) {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const [status, setStatus] = useState<TimeStatus>('PENDING')
  const [page, setPage] = useState(1)
  const [chosen, setChosen] = useState<React.Key[]>([])
  const [reason, setReason] = useState<string>()
  const query = useQuery({
    queryKey: ['work', 'time-review', status, person?.id, page],
    queryFn: () => timeApi.toReview({ status, userId: person?.id, page: page - 1, size: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  })
  const mutation = useMutation({
    mutationFn: ({ decision, note }: { decision: 'CONFIRMED' | 'REJECTED'; note?: string }) =>
      timeApi.review(chosen.map(String), decision, note),
    onSuccess: (_, { decision }) => {
      message.success(decision === 'CONFIRMED' ? `Đã xác nhận ${chosen.length} dòng.` : `Đã từ chối ${chosen.length} dòng.`)
      setChosen([])
      setReason(undefined)
      void queryClient.invalidateQueries({ queryKey: ['work'] })
    },
    onError: (error) => message.error(error.message),
  })

  const columns: TableProps<TimeEntry>['columns'] = [
    {
      title: 'Nhân viên',
      key: 'user',
      width: 200,
      render: (_, entry) => (
        <div className="table-title-cell">
          <span className="table-title">{entry.user.fullName}</span>
          {entry.user.department ? <span className="table-sub">{entry.user.department}</span> : null}
        </div>
      ),
    },
    { title: 'Ngày', key: 'workDate', width: 170, render: (_, entry) => `${weekdayLabel(entry.workDate)}, ${formatDate(entry.workDate)}` },
    {
      title: 'Nội dung',
      key: 'content',
      render: (_, entry) => (
        <div className="table-title-cell">
          <span>{entry.workItem?.title ?? ACTIVITY_LABELS[entry.activity]}</span>
          {entry.note ? <span className="table-sub">{entry.note}</span> : null}
        </div>
      ),
    },
    { title: 'Số giờ', dataIndex: 'hours', key: 'hours', width: 90, align: 'right', render: formatNumber },
    {
      title: 'Trạng thái',
      key: 'status',
      width: 200,
      render: (_, entry) => (
        <div className="table-title-cell">
          <span><Tag color={TIME_STATUS[entry.status].color}>{TIME_STATUS[entry.status].label}</Tag></span>
          {entry.reviewerName ? <span className="table-sub">{entry.reviewerName}{entry.reviewNote ? `: ${entry.reviewNote}` : ''}</span> : null}
        </div>
      ),
    },
  ]

  return (
    <div>
      <div className="toolbar">
        <ChoiceButtons<TimeStatus>
          ariaLabel="Trạng thái giờ làm"
          value={status}
          onChange={(next) => {
            setStatus(next || 'PENDING')
            setPage(1)
            setChosen([])
          }}
          options={(Object.keys(TIME_STATUS) as TimeStatus[]).map((key) => ({ value: key, label: TIME_STATUS[key].label }))}
        />
        {person ? (
          <Tag closable onClose={() => { setChosen([]); setPage(1); onClearPerson?.() }}>Chỉ giờ của {person.name}</Tag>
        ) : null}
        <div className="toolbar__right">
          {status !== 'CONFIRMED' ? (
            <Button type="primary" disabled={chosen.length === 0} loading={mutation.isPending} onClick={() => mutation.mutate({ decision: 'CONFIRMED' })}>
              Xác nhận{chosen.length ? ` ${chosen.length} dòng` : ''}
            </Button>
          ) : null}
          {status !== 'REJECTED' ? (
            <Button danger disabled={chosen.length === 0} onClick={() => setReason('')}>Từ chối</Button>
          ) : null}
        </div>
      </div>
      {query.isError ? (
        <ErrorState message="Không tải được giờ làm của đội ngũ." onRetry={() => query.refetch()} />
      ) : (
        <div className="table-card">
          <Table<TimeEntry>
            rowKey="id"
            columns={columns}
            dataSource={query.data?.content}
            loading={query.isLoading}
            rowSelection={{ selectedRowKeys: chosen, onChange: setChosen }}
            pagination={{
              current: page,
              pageSize: PAGE_SIZE,
              total: query.data?.totalElements ?? 0,
              showSizeChanger: false,
              hideOnSinglePage: true,
              onChange: (next) => {
                setPage(next)
                setChosen([])
              },
            }}
            scroll={{ x: 860 }}
            locale={{ emptyText: status === 'PENDING' ? 'Không có giờ làm chờ xác nhận.' : 'Không có dòng nào.' }}
          />
        </div>
      )}
      <Modal
        title={`Từ chối ${chosen.length} dòng giờ làm`}
        open={reason !== undefined}
        onCancel={() => setReason(undefined)}
        okText="Từ chối"
        cancelText="Hủy"
        okButtonProps={{ danger: true, disabled: !reason?.trim() }}
        confirmLoading={mutation.isPending}
        onOk={() => mutation.mutate({ decision: 'REJECTED', note: reason })}
      >
        <Input.TextArea
          rows={3}
          maxLength={500}
          aria-label="Lý do từ chối"
          placeholder="Nêu rõ điều cần sửa; nhân viên sẽ nhận được thông báo"
          value={reason}
          onChange={(event) => setReason(event.target.value)}
        />
      </Modal>
    </div>
  )
}
