import { Progress, Table, Tag } from 'antd'
import type { TableProps } from 'antd'
import type { PageResponse } from '@/api/types'
import type { WorkTask } from '@/api/work'
import { PriorityTag } from '@/components/ui/Tags'
import { formatDate } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { TASK_STATUS } from '@/lib/work'

interface TaskTableProps {
  data?: PageResponse<WorkTask>
  loading: boolean
  page: number
  pageSize: number
  /** Show who does the task; otherwise who gave it. */
  team?: boolean
  onPage: (page: number) => void
  onOpen: (task: WorkTask) => void
}

export function TaskTable({ data, loading, page, pageSize, team = false, onPage, onOpen }: TaskTableProps) {
  const columns: TableProps<WorkTask>['columns'] = [
    {
      title: 'Công việc',
      key: 'title',
      render: (_, task) => (
        <div className="table-title-cell">
          <button type="button" className="link-button table-title" onClick={() => onOpen(task)}>{task.title}</button>
          <span className="table-sub">
            {team
              ? [task.assignee.fullName, task.assignee.department].filter(Boolean).join(' · ')
              : `Người giao: ${task.creator.fullName}`}
          </span>
        </div>
      ),
    },
    {
      title: 'Hạn',
      key: 'dueDate',
      width: 130,
      render: (_, task) => (
        <div className="table-title-cell">
          <span>{formatDate(task.dueDate)}</span>
          {task.overdue ? <span className="table-sub" style={{ color: 'var(--danger)' }}>{task.submittedAt ? 'Nộp trễ' : 'Quá hạn'}</span> : null}
        </div>
      ),
    },
    { title: 'Ưu tiên', key: 'priority', width: 110, render: (_, task) => <PriorityTag priority={task.priority} /> },
    {
      title: 'Trạng thái',
      key: 'status',
      width: 140,
      render: (_, task) => <Tag color={TASK_STATUS[task.status].color}>{TASK_STATUS[task.status].label}</Tag>,
    },
    { title: 'Tiến độ', key: 'progress', width: 140, render: (_, task) => <Progress percent={task.progress} size="small" /> },
    {
      title: 'Giờ ghi / ước lượng',
      key: 'hours',
      width: 150,
      align: 'right',
      render: (_, task) => `${formatNumber(task.loggedHours)} / ${formatNumber(task.estimatedHours)}`,
    },
  ]
  return (
    <div className="table-card">
      <Table<WorkTask>
        rowKey="id"
        columns={columns}
        dataSource={data?.content}
        loading={loading}
        pagination={{
          current: page,
          pageSize,
          total: data?.totalElements ?? 0,
          onChange: onPage,
          showSizeChanger: false,
          hideOnSinglePage: true,
        }}
        scroll={{ x: 900 }}
        locale={{ emptyText: 'Không có công việc phù hợp.' }}
      />
    </div>
  )
}
