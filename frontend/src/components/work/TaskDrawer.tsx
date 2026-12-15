import { useState } from 'react'
import { Alert, App as AntApp, Button, Drawer, Form, Input, Popconfirm, Progress, Slider, Tag, Timeline, Typography } from 'antd'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { tasksApi, type WorkTask } from '@/api/work'
import { PriorityTag } from '@/components/ui/Tags'
import { formatDate, formatDateTime } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { TASK_STATUS } from '@/lib/work'

const ACTIONS: Record<string, { label: string; color: string }> = {
  CREATED: { label: 'Giao việc', color: 'blue' },
  EDITED: { label: 'Sửa công việc', color: 'orange' },
  PROGRESS: { label: 'Cập nhật tiến độ', color: 'blue' },
  SUBMITTED: { label: 'Nộp kết quả', color: 'purple' },
  ACCEPTED: { label: 'Nghiệm thu', color: 'green' },
  RETURNED: { label: 'Yêu cầu làm lại', color: 'red' },
  CANCELLED: { label: 'Hủy công việc', color: 'gray' },
}

interface TaskDrawerProps {
  task?: WorkTask
  /** The signed-in person does this task (otherwise they manage it). */
  own: boolean
  onClose: () => void
  onEdit?: (task: WorkTask) => void
}

/** One task: what was asked, what happened so far, and the next step for whoever looks at it. */
export function TaskDrawer({ task, own, onClose, onEdit }: TaskDrawerProps) {
  return (
    <Drawer title={task?.title} open={task !== undefined} onClose={onClose} size={560} destroyOnHidden>
      {task ? <TaskDetail key={`${task.id}-${task.status}`} task={task} own={own} onClose={onClose} onEdit={onEdit} /> : null}
    </Drawer>
  )
}

function TaskDetail({ task, own, onClose, onEdit }: TaskDrawerProps & { task: WorkTask }) {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const historyQuery = useQuery({ queryKey: ['work', 'history', task.id], queryFn: () => tasksApi.history(task.id) })
  const open = task.status === 'TODO' || task.status === 'IN_PROGRESS'
  const status = TASK_STATUS[task.status]

  const mutation = useMutation({
    mutationFn: ({ run }: { run: () => Promise<WorkTask>; done: string }) => run(),
    onSuccess: (_, { done }) => {
      message.success(done)
      void queryClient.invalidateQueries({ queryKey: ['work'] })
      onClose()
    },
    onError: (error) => message.error(error.message),
  })
  const act = (done: string, run: () => Promise<WorkTask>) => mutation.mutate({ run, done })

  return (
    <div className="stack" style={{ gap: 16 }}>
      <div className="detail-list">
        <div className="detail-row">
          <span className="detail-row__label">Trạng thái</span>
          <span className="detail-row__value">
            <Tag color={status.color}>{status.label}</Tag>
            <PriorityTag priority={task.priority} />
            {task.overdue ? <Tag color="red">{task.submittedAt ? 'Nộp trễ hạn' : 'Quá hạn'}</Tag> : null}
          </span>
        </div>
        <div className="detail-row">
          <span className="detail-row__label">{own ? 'Người giao' : 'Người thực hiện'}</span>
          <span className="detail-row__value">{own ? task.creator.fullName : task.assignee.fullName}</span>
        </div>
        <div className="detail-row">
          <span className="detail-row__label">Thời gian</span>
          <span className="detail-row__value">
            {formatDate(task.startDate)} – {formatDate(task.dueDate)}
          </span>
        </div>
        <div className="detail-row">
          <span className="detail-row__label">Giờ đã ghi / ước lượng</span>
          <span className="detail-row__value">
            {formatNumber(task.loggedHours)} / {formatNumber(task.estimatedHours)} giờ
          </span>
        </div>
      </div>
      <Progress percent={task.progress} />
      {task.description ? <Typography.Paragraph style={{ whiteSpace: 'pre-wrap' }}>{task.description}</Typography.Paragraph> : null}
      {task.resultNote ? <Alert type="info" title="Kết quả đã nộp" description={task.resultNote} /> : null}

      {own && open ? <OwnSteps task={task} busy={mutation.isPending} act={act} /> : null}
      {!own && task.canManage ? (
        <ManagerSteps task={task} open={open} busy={mutation.isPending} act={act} onEdit={onEdit} />
      ) : null}

      <div>
        <h3 className="panel__title" style={{ marginBottom: 12 }}>Lịch sử</h3>
        {historyQuery.isError ? (
          <Typography.Text type="danger">Không tải được lịch sử công việc.</Typography.Text>
        ) : (
          <Timeline
            items={(historyQuery.data ?? []).map((entry) => ({
              color: ACTIONS[entry.action]?.color ?? 'blue',
              content: (
                <div>
                  <strong>{ACTIONS[entry.action]?.label ?? entry.action}</strong>
                  {entry.action === 'PROGRESS' ? ` ${entry.progress}%` : ''} · {entry.actorName}{' '}
                  <Typography.Text type="secondary">· {formatDateTime(entry.createdAt)}</Typography.Text>
                  {entry.note ? <div className="table-sub">{entry.note}</div> : null}
                </div>
              ),
            }))}
          />
        )}
      </div>
    </div>
  )
}

interface StepProps {
  task: WorkTask
  busy: boolean
  act: (done: string, run: () => Promise<WorkTask>) => void
}

function OwnSteps({ task, busy, act }: StepProps) {
  const [progress, setProgress] = useState(task.progress)
  const [note, setNote] = useState('')
  return (
    <Form layout="vertical">
      <Form.Item label={`Tiến độ: ${progress}%`}>
        <Slider value={progress} onChange={setProgress} step={5} aria-label="Tiến độ công việc" />
      </Form.Item>
      <Form.Item label="Ghi chú tiến độ, hoặc mô tả kết quả khi nộp">
        <Input.TextArea rows={3} maxLength={2000} value={note} onChange={(event) => setNote(event.target.value)} />
      </Form.Item>
      <div className="row row--wrap" style={{ gap: 8 }}>
        <Button loading={busy} onClick={() => act('Đã cập nhật tiến độ.', () => tasksApi.progress(task.id, progress, note))}>
          Cập nhật tiến độ
        </Button>
        <Button
          type="primary"
          loading={busy}
          disabled={!note.trim()}
          title={note.trim() ? undefined : 'Hãy mô tả kết quả trước khi nộp'}
          onClick={() => act('Đã nộp kết quả, chờ quản lý nghiệm thu.', () => tasksApi.decide(task.id, 'submit', note))}
        >
          Nộp kết quả
        </Button>
      </div>
    </Form>
  )
}

function ManagerSteps({ task, open, busy, act, onEdit }: StepProps & { open: boolean; onEdit?: (task: WorkTask) => void }) {
  const [note, setNote] = useState('')
  const submitted = task.status === 'SUBMITTED'
  if (!open && !submitted) return null
  return (
    <div className="stack" style={{ gap: 8 }}>
      {submitted ? (
        <Input.TextArea
          rows={3}
          maxLength={2000}
          value={note}
          onChange={(event) => setNote(event.target.value)}
          aria-label="Nhận xét hoặc điều cần làm lại"
          placeholder="Nhận xét; bắt buộc khi yêu cầu làm lại"
        />
      ) : null}
      <div className="row row--wrap" style={{ gap: 8 }}>
        {submitted ? (
          <>
            <Button type="primary" loading={busy} onClick={() => act('Đã nghiệm thu công việc.', () => tasksApi.decide(task.id, 'accept', note))}>
              Nghiệm thu
            </Button>
            <Button danger loading={busy} disabled={!note.trim()} onClick={() => act('Đã yêu cầu làm lại.', () => tasksApi.decide(task.id, 'return', note))}>
              Yêu cầu làm lại
            </Button>
          </>
        ) : (
          <Button onClick={() => onEdit?.(task)}>Sửa</Button>
        )}
        <Popconfirm
          title="Hủy công việc này?"
          description="Người thực hiện sẽ được báo và công việc không tính vào số liệu."
          okText="Hủy công việc"
          cancelText="Không"
          onConfirm={() => act('Đã hủy công việc.', () => tasksApi.decide(task.id, 'cancel', note))}
        >
          <Button danger type="text" loading={busy}>Hủy công việc</Button>
        </Popconfirm>
      </div>
    </div>
  )
}
