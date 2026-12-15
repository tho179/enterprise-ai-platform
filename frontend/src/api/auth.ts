import { api } from '@/api/client'
import { ApiError, normalizeError } from '@/api/errors'
import type { AuthSession, Role } from '@/api/types'
import { ROLES } from '@/api/types'

interface LoginInput {
  email: string
  password: string
}

interface RawAuthResponse {
  id?: string
  fullName?: string
  email?: string
  role?: string
  accessToken?: string
  token?: string
  mustChangePassword?: boolean
}

function isRole(value: string | undefined): value is Role {
  return value !== undefined && (ROLES as readonly string[]).includes(value)
}

export function toSession(raw: RawAuthResponse): AuthSession {
  const token = raw.accessToken ?? raw.token
  if (!raw.id || !raw.fullName || !raw.email || !isRole(raw.role) || !token) {
    throw new ApiError('Phản hồi đăng nhập không hợp lệ.', { status: 500 })
  }
  return {
    id: raw.id,
    fullName: raw.fullName,
    email: raw.email,
    role: raw.role,
    accessToken: token,
    mustChangePassword: Boolean(raw.mustChangePassword),
  }
}

export const FORGOT_PASSWORD_SENT =
  'Nếu email thuộc một tài khoản đang hoạt động, quản trị viên sẽ liên hệ để xác minh và cấp mật khẩu tạm.'

export const authApi = {
  /**
   * "Quên mật khẩu": the answer is the same whether or not the address has an account,
   * so the page shows one text in every case (ADR 0012).
   */
  async forgotPassword(email: string, note?: string): Promise<string> {
    const { data } = await api.post<{ message?: string }>('/api/auth/forgot-password', {
      email: email.trim(),
      note: note?.trim() || null,
    })
    return data?.message ?? FORGOT_PASSWORD_SENT
  },

  async login(input: LoginInput): Promise<AuthSession> {
    try {
      const { data } = await api.post<RawAuthResponse>('/api/auth/login', {
        email: input.email.trim(),
        password: input.password,
      })
      return toSession(data)
    } catch (error) {
      throw normalizeError(error)
    }
  },
}
