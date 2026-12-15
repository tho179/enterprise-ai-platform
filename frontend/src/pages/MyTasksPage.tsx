import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import dayjs from 'dayjs'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { figuresApi, tasksApi, type TaskStatus, type WorkTask } from '@/api/work'
import { ChoiceButtons } from '@/components/ui/ChoiceButtons'
import { PageHeader } from '@/components/ui/PageHeader'
import { ErrorState } from '@/components/ui/States'
import { FigureCards } from '@/components/work/FigureCards'
import { TaskDrawer } from '@/components/work/TaskDrawer'
import { TaskTable } from '@/components/work/TaskTable'
import { usePageTitle } from '@/lib/usePageTitle'

const PAGE_SIZE = 10
type View = 'open' | 'overdue' | 'submitted' | 'finished'
const VIEWS: { value: View; label: string; status?: TaskStatus[] }[] = [
  { value: 'open', label: 'Đang thực hiện', status: ['TODO', 'IN_PROGRESS'] },
  { value: 'overdue', label: 'Quá hạn' },
  { value: 'submitted', label: 'Chờ nghiệm thu', status: ['SUBMITTED'] },
  { value: 'finished', label: 'Đã kết thúc', status: ['DONE', 'CANCELLED'] },
]

export function MyTasksPage() {
  usePageTitle('Công việc của tôi')
  const [searchParams, setSearchParams] = useSearchParams()
  const view = VIEWS.find((item) => item.value === searchParams.get('view')) ?? VIEWS[0]
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState<WorkTask>()
  const from = dayjs().startOf('month').format('YYYY-MM-DD')
  const to = dayjs().endOf('month').format('YYYY-MM-DD')

  const figuresQuery = useQuery({ queryKey: ['work', 'figures', 'me', from, to], queryFn: () => figuresApi.mine(from, to) })
  const tasksQuery = useQuery({
    queryKey: ['work', 'tasks', 'mine', view.value, page],
    queryFn: () =>
      tasksApi.list({ mine: true, status: view.status, overdue: view.value === 'overdue', page: page - 1, size: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  })

  return (
    <div>
      <PageHeader
        title="Công việc của tôi"
        description={`Việc quản lý giao cho bạn. Số liệu tháng ${dayjs().format('M/YYYY')} do hệ thống tính để tham khảo, không phải điểm đánh giá.`}
        actions={
          <ChoiceButtons<View>
            size="middle"
            ariaLabel="Lọc công việc"
            value={view.value}
            onChange={(next) => {
              setSearchParams(next && next !== 'open' ? { view: next } : {}, { replace: true })
              setPage(1)
            }}
            options={VIEWS}
          />
        }
      />
      <FigureCards figures={figuresQuery.data?.figures} />
      {tasksQuery.isError ? (
        <ErrorState message="Không tải được danh sách công việc." onRetry={() => tasksQuery.refetch()} />
      ) : (
        <TaskTable
          data={tasksQuery.data}
          loading={tasksQuery.isLoading}
          page={page}
          pageSize={PAGE_SIZE}
          onPage={setPage}
          onOpen={setSelected}
        />
      )}
      <TaskDrawer task={selected} own onClose={() => setSelected(undefined)} />
    </div>
  )
}
