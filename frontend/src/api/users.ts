import { api } from '@/api/client'
import { normalizeError } from '@/api/errors'
import type { PageResponse, Role, User } from '@/api/types'

interface CreateUserInput {
  fullName: string
  email: string
  password: string
  role: Role
  position?: string
  departmentId?: string
  phone?: string
}

export interface UpdateUserInput {
  fullName: string
  position?: string | null
  departmentId?: string | null
  phone?: string | null
}

interface UserPageParams {
  q?: string
  role?: string
  departmentId?: string
  active?: boolean
  page: number
  size: number
}

export interface UserCounts {
  total: number
  active: number
  admins: number
  itSupport: number
}

/** An active manager, to choose a direct manager or a department head from. */
export interface ManagerOption {
  id: string
  fullName: string
  departmentId?: string | null
  department?: string | null
}

export interface ImportRow {
  row: number
  fullName: string
  email: string
  role?: Role | null
  department?: string | null
  managerEmail?: string | null
  errors: string[]
  temporaryPassword?: string | null
}

export interface ImportResult {
  committed: boolean
  total: number
  invalid: number
  rows: ImportRow[]
}

/** A "Quên mật khẩu" request waiting for an administrator (identity-service). */
export interface PasswordResetRequest {
  id: string
  userId: string
  fullName: string
  email: string
  department?: string | null
  phone?: string | null
  note?: string | null
  requestedAt: string
}

/** Hashing a temporary password for each of up to 500 people takes a while. */
const IMPORT_TIMEOUT_MS = 60_000

export const usersApi = {
  async resetRequests(): Promise<PasswordResetRequest[]> {
    const { data } = await api.get<PasswordResetRequest[]>('/api/users/password-reset-requests')
    return data
  },

  async rejectResetRequest(id: string, reason?: string): Promise<void> {
    await api.post(`/api/users/password-reset-requests/${id}/reject`, { reason: reason || null })
  },

  async page(params: UserPageParams): Promise<PageResponse<User>> {
    const { data } = await api.get<PageResponse<User>>('/api/users', { params })
    return data
  },

  async counts(): Promise<UserCounts> {
    const { data } = await api.get<UserCounts>('/api/users/counts')
    return data
  },

  async managers(): Promise<ManagerOption[]> {
    const { data } = await api.get<ManagerOption[]>('/api/users/managers')
    return data
  },

  /** Checks an Excel file; with commit, creates every account in it or none. */
  async importExcel(file: File, commit: boolean): Promise<ImportResult> {
    const form = new FormData()
    form.append('file', file)
    const { data } = await api.post<ImportResult>('/api/users/import', form, {
      params: { commit },
      timeout: IMPORT_TIMEOUT_MS,
    })
    return data
  },

  async create(input: CreateUserInput): Promise<User> {
    try {
      const { data } = await api.post<User>('/api/users', input)
      return { ...data, active: data.active ?? true }
    } catch (error) {
      throw normalizeError(error)
    }
  },

  /** Name and HR details (role and status have their own calls). */
  async update(id: string, input: UpdateUserInput): Promise<User> {
    try {
      const { data } = await api.patch<User>(`/api/users/${id}`, input)
      return data
    } catch (error) {
      throw normalizeError(error)
    }
  },

  /** A temporary password, shown once; the person must replace it at the next sign-in. */
  async resetPassword(id: string): Promise<string> {
    try {
      const { data } = await api.post<{ temporaryPassword: string }>(`/api/users/${id}/reset-password`)
      return data.temporaryPassword
    } catch (error) {
      throw normalizeError(error)
    }
  },

  async updateRole(id: string, role: Role): Promise<User> {
    try {
      const { data } = await api.patch<User>(`/api/users/${id}/role`, { role })
      return data
    } catch (error) {
      throw normalizeError(error)
    }
  },

  /** A new sign-in e-mail (company domain only); the person's sessions end. */
  async updateEmail(id: string, email: string): Promise<User> {
    try {
      const { data } = await api.patch<User>(`/api/users/${id}/email`, { email: email.trim() })
      return data
    } catch (error) {
      throw normalizeError(error)
    }
  },

  async setManager(id: string, managerId: string | null): Promise<User> {
    try {
      const { data } = await api.patch<User>(`/api/users/${id}/manager`, { managerId })
      return data
    } catch (error) {
      throw normalizeError(error)
    }
  },

  async setActive(id: string, active: boolean): Promise<User> {
    try {
      const { data } = await api.patch<User>(`/api/users/${id}/status`, { active })
      return data
    } catch (error) {
      throw normalizeError(error)
    }
  },
}
