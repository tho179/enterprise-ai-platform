import { useState } from 'react'
import { Badge, Button, Input, Tabs } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import { useSearchParams } from 'react-router-dom'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { tasksApi, type TaskStatus, type WorkTask } from '@/api/work'
import { ChoiceButtons } from '@/components/ui/ChoiceButtons'
import { PageHeader } from '@/components/ui/PageHeader'
import { ErrorState } from '@/components/ui/States'
import { TaskDrawer } from '@/components/work/TaskDrawer'
import { TaskForm } from '@/components/work/TaskForm'
import { TaskTable } from '@/components/work/TaskTable'
import { TeamFigures } from '@/components/work/TeamFigures'
import { TimeReview } from '@/components/work/TimeReview'
import { useDebounced } from '@/lib/useDebounced'
import { usePageTitle } from '@/lib/usePageTitle'
import { TASK_STATUS } from '@/lib/work'

const PAGE_SIZE = 10
const TABS = ['tasks', 'time', 'figures'] as const

export function TeamWorkPage() {
  usePageTitle('Công việc đội ngũ')
  const [searchParams, setSearchParams] = useSearchParams()
  const tab = TABS.find((key) => key === searchParams.get('tab')) ?? 'tasks'
  const personId = searchParams.get('person') ?? undefined
  const [form, setForm] = useState<{ task?: WorkTask }>()
  const countsQuery = useQuery({ queryKey: ['work', 'counts'], queryFn: tasksApi.counts })

  return (
    <div>
      <PageHeader
        title="Công việc đội ngũ"
        description="Giao việc, nghiệm thu, xác nhận giờ làm và xem số liệu của nhân viên bạn quản lý trực tiếp hoặc thuộc phòng bạn làm trưởng phòng."
        actions={
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setForm({})}>Giao việc</Button>
        }
      />
      <Tabs
        activeKey={tab}
        onChange={(key) => setSearchParams(key === 'tasks' ? {} : { tab: key }, { replace: true })}
        destroyOnHidden
        items={[
          {
            key: 'tasks',
            label: (
              <span>
                Công việc <Badge count={countsQuery.data?.toAccept ?? 0} size="small" title="Chờ nghiệm thu" />
              </span>
            ),
            children: <TeamTasks initialSearch={searchParams.get('q') ?? ''} onEdit={(task) => setForm({ task })} />,
          },
          {
            key: 'time',
            label: 'Xác nhận giờ làm',
            children: (
              <TimeReview
                person={personId ? { id: personId, name: searchParams.get('name') ?? '' } : undefined}
                onClearPerson={() => setSearchParams({ tab: 'time' }, { replace: true })}
              />
            ),
          },
          { key: 'figures', label: 'Số liệu', children: <TeamFigures /> },
        ]}
      />
      <TaskForm open={form !== undefined} task={form?.task} onClose={() => setForm(undefined)} />
    </div>
  )
}

type Filter = TaskStatus | 'OVERDUE'

function TeamTasks({ initialSearch, onEdit }: { initialSearch: string; onEdit: (task: WorkTask) => void }) {
  const [filter, setFilter] = useState<Filter | ''>('')
  const [search, setSearch] = useState(initialSearch)
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState<WorkTask>()
  const q = useDebounced(search)
  const query = useQuery({
    queryKey: ['work', 'tasks', 'team', filter, q, page],
    queryFn: () =>
      tasksApi.list({
        status: filter && filter !== 'OVERDUE' ? [filter] : undefined,
        overdue: filter === 'OVERDUE',
        q,
        page: page - 1,
        size: PAGE_SIZE,
      }),
    placeholderData: keepPreviousData,
  })
  return (
    <div>
      <div className="toolbar">
        <Input.Search
          className="toolbar__search"
          allowClear
          placeholder="Tìm công việc hoặc nhân viên"
          aria-label="Tìm công việc hoặc nhân viên"
          value={search}
          onChange={(event) => { setSearch(event.target.value); setPage(1) }}
        />
        <ChoiceButtons<Filter>
          ariaLabel="Trạng thái công việc"
          allLabel="Tất cả"
          value={filter}
          onChange={(next) => { setFilter(next); setPage(1) }}
          options={[
            ...(Object.keys(TASK_STATUS) as TaskStatus[]).map((key) => ({ value: key as Filter, label: TASK_STATUS[key].label })),
            { value: 'OVERDUE', label: 'Quá hạn' },
          ]}
        />
      </div>
      {query.isError ? (
        <ErrorState message="Không tải được công việc của đội ngũ." onRetry={() => query.refetch()} />
      ) : (
        <TaskTable team data={query.data} loading={query.isLoading} page={page} pageSize={PAGE_SIZE} onPage={setPage} onOpen={setSelected} />
      )}
      <TaskDrawer
        task={selected}
        own={false}
        onClose={() => setSelected(undefined)}
        onEdit={(task) => { setSelected(undefined); onEdit(task) }}
      />
    </div>
  )
}
