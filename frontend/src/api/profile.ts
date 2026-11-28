import { api } from '@/api/client'
import { normalizeError } from '@/api/errors'
import { toSession } from '@/api/auth'
import type { AuthSession, Role } from '@/api/types'

/** The signed-in person's own account (backend MeController, ADR 0012). */
export interface Profile {
  id: string
  fullName: string
  email: string
  role: Role
  position?: string | null
  department?: string | null
  phone?: string | null
  managerName?: string | null
  createdAt: string
  passwordChangedAt?: string | null
  mustChangePassword: boolean
}

export const profileApi = {
  async me(): Promise<Profile> {
    try {
      const { data } = await api.get<Profile>('/api/me')
      return data
    } catch (error) {
      throw normalizeError(error)
    }
  },

  /** Only the phone is the user's to edit; the rest is HR data kept by the administrator. */
  async update(phone: string): Promise<Profile> {
    try {
      const { data } = await api.patch<Profile>('/api/me', { phone })
      return data
    } catch (error) {
      throw normalizeError(error)
    }
  },

  /** Returns a new session: tokens issued before the change stop working. */
  async changePassword(currentPassword: string, newPassword: string): Promise<AuthSession> {
    try {
      const { data } = await api.patch('/api/me/password', { currentPassword, newPassword })
      return toSession(data)
    } catch (error) {
      throw normalizeError(error)
    }
  },
}

/** Same rules as the backend PasswordPolicy. */
export const PASSWORD_RULES = {
  minLength: 8,
  pattern: /^(?=.*\p{L})(?=.*\d)\S(?:.*\S)?$/u,
  hint: 'Tối thiểu 8 ký tự, có cả chữ và số, không bắt đầu hay kết thúc bằng khoảng trắng.',
}
