import { useState } from 'react'
import { Input, Table, Tag } from 'antd'
import type { TableProps } from 'antd'
import { Link } from 'react-router-dom'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { teamApi, type TeamMember } from '@/api/work'
import { PageHeader } from '@/components/ui/PageHeader'
import { ErrorState } from '@/components/ui/States'
import { formatNumber } from '@/lib/format'
import { useDebounced } from '@/lib/useDebounced'
import { usePageTitle } from '@/lib/usePageTitle'

const PAGE_SIZE = 20

const RELATION: Record<TeamMember['relation'], { label: string; color: string }> = {
  DIRECT: { label: 'Quản lý trực tiếp', color: 'blue' },
  DEPARTMENT: { label: 'Trưởng phòng', color: 'geekblue' },
  ADMIN: { label: 'Quản trị viên', color: 'default' },
}

/** The people the manager leads and what each of them is waiting on; accounts are changed by administrators. */
export function TeamPage() {
  usePageTitle('Đội ngũ của tôi')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const q = useDebounced(search)
  const query = useQuery({
    queryKey: ['work', 'team-members', q, page],
    queryFn: () => teamApi.members({ q, page: page - 1, size: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  })

  const columns: TableProps<TeamMember>['columns'] = [
    {
      title: 'Nhân viên',
      key: 'fullName',
      render: (_, member) => (
        <div className="table-title-cell">
          <span className="table-title">{member.fullName}</span>
          <span className="table-sub">{[member.position, member.department].filter(Boolean).join(' · ') || member.email}</span>
        </div>
      ),
    },
    {
      title: 'Bạn là',
      key: 'relation',
      width: 170,
      render: (_, member) => (
        <div className="table-title-cell">
          <span><Tag color={RELATION[member.relation].color}>{RELATION[member.relation].label}</Tag></span>
          {member.relation !== 'DIRECT' && member.managerName ? (
            <span className="table-sub">Quản lý trực tiếp: {member.managerName}</span>
          ) : null}
        </div>
      ),
    },
    { title: 'Việc đang làm', dataIndex: 'openTasks', key: 'openTasks', width: 120, align: 'right' },
    {
      title: 'Chờ nghiệm thu',
      key: 'tasksToAccept',
      width: 130,
      align: 'right',
      render: (_, member) =>
        member.tasksToAccept ? <Link to={`/work/team?q=${encodeURIComponent(member.fullName)}`}>{member.tasksToAccept}</Link> : 0,
    },
    {
      title: 'Giờ chờ xác nhận',
      key: 'pendingHours',
      width: 140,
      align: 'right',
      render: (_, member) =>
        member.pendingHours ? (
          <Link to={`/work/team?tab=time&person=${member.id}&name=${encodeURIComponent(member.fullName)}`}>
            {formatNumber(member.pendingHours)}
          </Link>
        ) : (
          0
        ),
    },
    {
      title: 'Giờ đã xác nhận tháng này',
      key: 'confirmedHours',
      width: 150,
      align: 'right',
      render: (_, member) => formatNumber(member.confirmedHours),
    },
  ]

  return (
    <div>
      <PageHeader
        title="Đội ngũ của tôi"
        description="Nhân viên bạn quản lý trực tiếp và nhân viên thuộc phòng bạn làm trưởng phòng. Bạn không nằm trong danh sách này: giờ làm và công việc của bạn do cấp trên của bạn xác nhận."
      />
      <div className="toolbar">
        <Input.Search
          className="toolbar__search"
          allowClear
          placeholder="Tìm theo tên hoặc email"
          aria-label="Tìm nhân viên"
          value={search}
          onChange={(event) => { setSearch(event.target.value); setPage(1) }}
        />
      </div>
      {query.isError ? (
        <ErrorState message="Không tải được danh sách đội ngũ." onRetry={() => query.refetch()} />
      ) : (
        <div className="table-card">
          <Table<TeamMember>
            rowKey="id"
            columns={columns}
            dataSource={query.data?.content}
            loading={query.isLoading}
            pagination={{
              current: page,
              pageSize: PAGE_SIZE,
              total: query.data?.totalElements ?? 0,
              onChange: setPage,
              showSizeChanger: false,
              hideOnSinglePage: true,
            }}
            scroll={{ x: 860 }}
            locale={{ emptyText: 'Chưa có nhân viên nào do bạn quản lý. Quản trị viên gán quản lý trực tiếp trong trang Người dùng.' }}
          />
        </div>
      )}
    </div>
  )
}
