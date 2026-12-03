import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import type { Role } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'

export function RequireAuth({ children }: { children: ReactNode }) {
  const { session } = useAuth()
  const location = useLocation()

  if (!session) {
    // No "from": a sign-in always lands on the overview (defaultRouteForRole).
    return <Navigate to="/login" replace />
  }

  // A password the administrator set is replaced before anything else (ADR 0012).
  if (session.mustChangePassword && location.pathname !== '/change-password') {
    return <Navigate to="/change-password" replace />
  }

  return children
}

export function RequireRole({ roles, children }: { roles: readonly Role[]; children: ReactNode }) {
  const { session } = useAuth()

  if (!session) {
    return <Navigate to="/login" replace />
  }

  if (!roles.includes(session.role)) {
    return <Navigate to="/forbidden" replace />
  }

  return children
}
