import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { authApi } from '@/api/auth'
import type { AuthSession } from '@/api/types'
import { clearAuthSession, readAuthSession, writeAuthSession } from '@/lib/storage'

interface AuthContextValue {
  session: AuthSession | null
  isAuthenticated: boolean
  login: (email: string, password: string) => Promise<AuthSession>
  logout: () => void
  /** After a password change: the new token replaces the old one, which no longer works. */
  replaceSession: (next: AuthSession) => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(() => readAuthSession())

  const login = useCallback(async (email: string, password: string) => {
    const next = await authApi.login({ email, password })
    writeAuthSession(next)
    setSession(next)
    return next
  }, [])

  const logout = useCallback(() => {
    clearAuthSession()
    setSession(null)
  }, [])

  const replaceSession = useCallback((next: AuthSession) => {
    writeAuthSession(next)
    setSession(next)
  }, [])

  useEffect(() => {
    const onUnauthorized = () => setSession(null)
    const onPasswordChangeRequired = () =>
      setSession((current) => {
        if (!current || current.mustChangePassword) return current
        const next = { ...current, mustChangePassword: true }
        writeAuthSession(next)
        return next
      })
    window.addEventListener('eakwp:unauthorized', onUnauthorized)
    window.addEventListener('eakwp:password-change-required', onPasswordChangeRequired)
    return () => {
      window.removeEventListener('eakwp:unauthorized', onUnauthorized)
      window.removeEventListener('eakwp:password-change-required', onPasswordChangeRequired)
    }
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({ session, isAuthenticated: session !== null, login, logout, replaceSession }),
    [session, login, logout, replaceSession],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}
