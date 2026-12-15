import { api } from '@/api/client'
import type { PageResponse, TicketPriority } from '@/api/types'

export interface Person {
  id: string
  fullName: string
  position?: string | null
  department?: string | null
}

/** One person the manager leads, with what is waiting on the manager (GET /api/work/team). */
export interface TeamMember {
  id: string
  fullName: string
  email: string
  position?: string | null
  department?: string | null
  managerName?: string | null
  /** DIRECT: you are their direct manager; DEPARTMENT: you head their department; ADMIN: you are an administrator. */
  relation: 'DIRECT' | 'DEPARTMENT' | 'ADMIN'
  openTasks: number
  tasksToAccept: number
  pendingHours: number
  /** From the first of this month until today. */
  confirmedHours: number
}

/** Who confirms your hours; relation ADMIN means any administrator (fullName is then null). */
export interface TimeReviewer {
  id?: string | null
  fullName?: string | null
  relation: 'DIRECT' | 'DEPARTMENT' | 'ADMIN'
}

export type TaskStatus = 'TODO' | 'IN_PROGRESS' | 'SUBMITTED' | 'DONE' | 'CANCELLED'

export interface WorkTask {
  id: string
  title: string
  description?: string | null
  creator: Person
  assignee: Person
  priority: TicketPriority
  status: TaskStatus
  startDate: string
  dueDate: string
  estimatedHours: number
  /** Hours logged on it, without the rejected ones. */
  loggedHours: number
  progress: number
  resultNote?: string | null
  submittedAt?: string | null
  completedAt?: string | null
  createdAt: string
  /** Past its due date, or handed in after it. */
  overdue: boolean
  /** The viewer leads the person who does it. */
  canManage: boolean
}

export interface TaskInput {
  assigneeId: string
  title: string
  description?: string
  priority: TicketPriority
  startDate: string
  dueDate: string
  estimatedHours: number
}

export interface TaskUpdate {
  action: string
  actorName: string
  progress: number
  note?: string | null
  createdAt: string
}

export interface TaskCounts {
  myOpen: number
  myOverdue: number
  toAccept: number
}

export type Activity = 'TASK' | 'TICKET' | 'MEETING' | 'TRAINING' | 'OTHER'
export type TimeStatus = 'PENDING' | 'CONFIRMED' | 'REJECTED'

export interface WorkItem {
  id: string
  title: string
}

export interface TimeEntry {
  id: string
  user: Person
  workDate: string
  hours: number
  activity: Activity
  workItem?: WorkItem | null
  note?: string | null
  status: TimeStatus
  reviewerName?: string | null
  reviewNote?: string | null
  createdAt: string
}

export interface TimeEntryInput {
  workDate: string
  hours: number
  activity: Activity
  workItemId?: string
  note?: string
}

export interface TimesheetDay {
  date: string
  kind: 'WORKDAY' | 'WEEKEND' | 'HOLIDAY' | 'LEAVE'
  holiday?: string | null
}

export interface Timesheet {
  days: TimesheetDay[]
  requiredHours: number
  loggedHours: number
  confirmedHours: number
  entries: TimeEntry[]
}

/** What the system counted for one person; a ratio is null when there is nothing to divide by. */
export interface Figures {
  requiredHours: number
  confirmedHours: number
  pendingHours: number
  tasksDue: number
  tasksOnTime: number
  tasksDone: number
  estimatedHours: number
  actualHours: number
  ticketsResolved: number
  ticketsReopened: number
  averageHandlingHours: number | null
  utilisation: number | null
  onTimeRate: number | null
  estimateRatio: number | null
  reopenRate: number | null
}

export interface PersonFigures {
  userId: string
  fullName: string
  position?: string | null
  department?: string | null
  figures: Figures
}

interface TaskFilter {
  mine?: boolean
  status?: TaskStatus[]
  assigneeId?: string
  overdue?: boolean
  q?: string
  page?: number
  size?: number
}

export const tasksApi = {
  async list({ status, ...params }: TaskFilter): Promise<PageResponse<WorkTask>> {
    const { data } = await api.get<PageResponse<WorkTask>>('/api/work/tasks', {
      params: { ...params, status: status?.join(',') },
    })
    return data
  },

  async counts(): Promise<TaskCounts> {
    const { data } = await api.get<TaskCounts>('/api/work/tasks/counts')
    return data
  },

  async history(id: string): Promise<TaskUpdate[]> {
    const { data } = await api.get<TaskUpdate[]>(`/api/work/tasks/${id}/history`)
    return data
  },

  async create(input: TaskInput): Promise<WorkTask> {
    const { data } = await api.post<WorkTask>('/api/work/tasks', input)
    return data
  },

  async update(id: string, input: TaskInput): Promise<WorkTask> {
    const { data } = await api.put<WorkTask>(`/api/work/tasks/${id}`, input)
    return data
  },

  async progress(id: string, progress: number, note?: string): Promise<WorkTask> {
    const { data } = await api.patch<WorkTask>(`/api/work/tasks/${id}/progress`, { progress, note })
    return data
  },

  /** submit: hand in the result; accept, return, cancel: the manager's decisions. */
  async decide(id: string, step: 'submit' | 'accept' | 'return' | 'cancel', note?: string): Promise<WorkTask> {
    const { data } = await api.patch<WorkTask>(`/api/work/tasks/${id}/${step}`, { note })
    return data
  },

  /** The people this manager can assign work to. */
  async people(q: string): Promise<Person[]> {
    const { data } = await api.get<Person[]>('/api/work/people', { params: { q } })
    return data
  },
}

export const teamApi = {
  async members(params: { q?: string; page: number; size: number }): Promise<PageResponse<TeamMember>> {
    const { data } = await api.get<PageResponse<TeamMember>>('/api/work/team', { params })
    return data
  },
}

export const timeApi = {
  async reviewer(): Promise<TimeReviewer> {
    const { data } = await api.get<TimeReviewer>('/api/work/time/reviewer')
    return data
  },

  async mine(from: string, to: string): Promise<Timesheet> {
    const { data } = await api.get<Timesheet>('/api/work/time/mine', { params: { from, to } })
    return data
  },

  /** Own running tasks and the tickets the person handles. */
  async options(): Promise<{ tasks: WorkItem[]; tickets: WorkItem[] }> {
    const { data } = await api.get<{ tasks: WorkItem[]; tickets: WorkItem[] }>('/api/work/time/options')
    return data
  },

  async save(input: TimeEntryInput, id?: string): Promise<TimeEntry> {
    const { data } = id
      ? await api.put<TimeEntry>(`/api/work/time/${id}`, input)
      : await api.post<TimeEntry>('/api/work/time', input)
    return data
  },

  async remove(id: string): Promise<void> {
    await api.delete(`/api/work/time/${id}`)
  },

  async toReview(params: { status?: TimeStatus; userId?: string; page: number; size: number }): Promise<PageResponse<TimeEntry>> {
    const { data } = await api.get<PageResponse<TimeEntry>>('/api/work/time/review', { params })
    return data
  },

  async review(ids: string[], decision: 'CONFIRMED' | 'REJECTED', note?: string): Promise<void> {
    await api.post('/api/work/time/review', { ids, decision, note })
  },
}

export const figuresApi = {
  async mine(from: string, to: string): Promise<PersonFigures> {
    const { data } = await api.get<PersonFigures>('/api/work/figures/me', { params: { from, to } })
    return data
  },

  async team(params: {
    from: string
    to: string
    departmentId?: string
    q?: string
    page: number
    size: number
  }): Promise<PageResponse<PersonFigures>> {
    const { data } = await api.get<PageResponse<PersonFigures>>('/api/work/figures', { params })
    return data
  },
}
