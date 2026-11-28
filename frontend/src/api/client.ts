import axios from 'axios'
import { normalizeError } from '@/api/errors'
import { clearAuthSession, readAuthSession } from '@/lib/storage'
import { DEMO_MODE } from '@/lib/constants'

export const api = axios.create({
  baseURL: (import.meta.env.VITE_API_BASE_URL as string | undefined) || '',
  timeout: 20_000,
})

// Questions can take as long as the slowest configured LLM.
export const AI_TIMEOUT_MS = 190_000

api.interceptors.request.use((config) => {
  const session = readAuthSession()
  if (session?.accessToken) {
    config.headers.Authorization = `Bearer ${session.accessToken}`
    config.headers['X-Demo-User'] = session.id
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    const normalized = normalizeError(error)
    const isLogin = axios.isAxiosError(error) && error.config?.url?.includes('/auth/login')
    const session = readAuthSession()
    const isDemoSession = DEMO_MODE && session?.accessToken.startsWith('mock-token-')
    if (normalized.status === 401 && !isLogin && !isDemoSession) {
      clearAuthSession()
      window.dispatchEvent(new Event('eakwp:unauthorized'))
    }
    // The administrator set this password: the app sends the person to change it (ADR 0012).
    if (normalized.status === 403 && normalized.code === 'PASSWORD_CHANGE_REQUIRED') {
      window.dispatchEvent(new Event('eakwp:password-change-required'))
    }
    return Promise.reject(normalized)
  },
)
