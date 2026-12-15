import { api } from '@/api/client'
import type { DecisionEntry, LeaveRequest, LeaveStatus, PageResponse } from '@/api/types'

export interface LeaveBalance {
  total: number
  used: number
  /** Paid days of requests still waiting for a decision. */
  pending?: number
  remaining: number
}

interface PageParams {
  status?: LeaveStatus[]
  /** One employee's requests (managers): the history shown next to a pending request. */
  userId?: string
  departmentId?: string
  page?: number
  size?: number
  /** Field and direction, e.g. "decidedAt,desc"; newest request first by default. */
  sort?: string
}

/** What waits for this manager's decision and what was decided. */
export interface LeaveCounts {
  pending: number
  pendingDays: number
  approved: number
  rejected: number
}

/** More requests than one person sends in many years. */
const ALL_MINE = 500

interface CreateLeaveInput {
  startDate: string
  endDate: string
  totalDays: number
  reason: string
  /** Set after the employee confirms that days beyond the allowance are unpaid. */
  acceptUnpaid?: boolean
}

export const leaveApi = {
  /** The signed-in person's own requests. */
  async mine(): Promise<LeaveRequest[]> {
    const { data } = await api.get<PageResponse<LeaveRequest>>('/api/leave-requests', {
      params: { mine: true, size: ALL_MINE },
    })
    return data.content
  },

  /** Requests this person decides on, one page at a time. */
  async page({ status, ...params }: PageParams): Promise<PageResponse<LeaveRequest>> {
    const { data } = await api.get<PageResponse<LeaveRequest>>('/api/leave-requests', {
      params: { ...params, status: status?.join(',') },
    })
    return data
  },

  async counts(): Promise<LeaveCounts> {
    const { data } = await api.get<LeaveCounts>('/api/leave-requests/counts')
    return data
  },

  async balance(): Promise<LeaveBalance> {
    const { data } = await api.get<LeaveBalance>('/api/leave-requests/balance')
    return data
  },

  async create(input: CreateLeaveInput): Promise<LeaveRequest> {
    const { data } = await api.post<LeaveRequest>('/api/leave-requests', input)
    return data
  },

  async approve(id: string, comment: string): Promise<LeaveRequest> {
    const { data } = await api.patch<LeaveRequest>(`/api/leave-requests/${id}/approve`, { comment })
    return data
  },

  async reject(id: string, comment: string): Promise<LeaveRequest> {
    const { data } = await api.patch<LeaveRequest>(`/api/leave-requests/${id}/reject`, { comment })
    return data
  },

  async history(id: string): Promise<DecisionEntry[]> {
    const { data } = await api.get<DecisionEntry[]>(`/api/leave-requests/${id}/history`)
    return data
  },

  async cancel(id: string): Promise<LeaveRequest> {
    const { data } = await api.patch<LeaveRequest>(`/api/leave-requests/${id}/cancel`)
    return data
  },
}
