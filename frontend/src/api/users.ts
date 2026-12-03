import { api } from '@/api/client'
import { normalizeError } from '@/api/errors'
import type { Role, User } from '@/api/types'
import { DEMO_MODE } from '@/lib/constants'
import { demoUsers } from '@/mocks/fixtures'

let fallbackUsers: User[] = [...demoUsers]

function backendUnavailable(error: unknown): boolean {
  return DEMO_MODE && normalizeError(error).status === 0
}

interface CreateUserInput {
  fullName: string
  email: string
  password: string
  role: Role
  position?: string
  department?: string
  phone?: string
}

export interface UpdateUserInput {
  fullName: string
  position?: string | null
  department?: string | null
  phone?: string | null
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

export const usersApi = {
  async resetRequests(): Promise<PasswordResetRequest[]> {
    const { data } = await api.get<PasswordResetRequest[]>('/api/users/password-reset-requests')
    return data
  },

  async rejectResetRequest(id: string, reason?: string): Promise<void> {
    await api.post(`/api/users/password-reset-requests/${id}/reject`, { reason: reason || null })
  },

  async list(): Promise<User[]> {
    try {
      const { data } = await api.get<User[] | { content?: User[] }>('/api/users')
      const items: User[] = Array.isArray(data)
        ? data
        : Array.isArray(data?.content)
        ? data.content
        : []
      return items.map((user) => ({ ...user, active: user.active ?? true }))
    } catch (error) {
      if (backendUnavailable(error)) return fallbackUsers
      throw normalizeError(error)
    }
  },

  async create(input: CreateUserInput): Promise<User> {
    try {
      const { data } = await api.post<User>('/api/users', input)
      return { ...data, active: data.active ?? true }
    } catch (error) {
      if (backendUnavailable(error)) {
        const created: User = {
          id: `u-local-${Date.now()}`,
          fullName: input.fullName,
          email: input.email,
          role: input.role,
          active: true,
          createdAt: new Date().toISOString(),
        }
        fallbackUsers = [created, ...fallbackUsers]
        return created
      }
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
      if (backendUnavailable(error)) {
        fallbackUsers = fallbackUsers.map((item) => (item.id === id ? { ...item, role } : item))
        const found = fallbackUsers.find((item) => item.id === id)
        if (found) return found
      }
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
      if (backendUnavailable(error)) {
        fallbackUsers = fallbackUsers.map((item) => (item.id === id ? { ...item, active } : item))
        const found = fallbackUsers.find((item) => item.id === id)
        if (found) return found
      }
      throw normalizeError(error)
    }
  },
}
