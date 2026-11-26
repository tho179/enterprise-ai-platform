import { useEffect } from 'react'
import { App as AntApp } from 'antd'
import { useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import type { AppNotification } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { DEMO_MODE } from '@/lib/constants'

const MIN_RETRY_MS = 2_000
const MAX_RETRY_MS = 30_000

/** ws://host/ws/notifications?token=… on the same origin (nginx or the Vite proxy forwards it). */
export function notificationSocketUrl(token: string, location: Pick<Location, 'protocol' | 'host'>): string {
  const scheme = location.protocol === 'https:' ? 'wss' : 'ws'
  return `${scheme}://${location.host}/ws/notifications?token=${encodeURIComponent(token)}`
}

/** Parses one server message; anything unexpected is ignored. */
export function parseSocketMessage(raw: unknown): AppNotification | null {
  if (typeof raw !== 'string') return null
  try {
    const data = JSON.parse(raw) as { type?: string; notification?: AppNotification }
    if (data.type !== 'notification' || !data.notification?.id) return null
    return { ...data.notification, read: Boolean(data.notification.read) }
  } catch {
    return null
  }
}

/**
 * Real-time notifications: a leave request reaches its manager, a decision its
 * employee, a ticket the IT staff, the moment they happen. The bell list and the
 * pages that show the request are refreshed; the database stays the source, so
 * a missed message is still in the bell on the next load. Reconnects with a
 * growing delay after a drop (backend restart, network).
 */
export function useNotificationSocket() {
  const { session } = useAuth()
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const { notification } = AntApp.useApp()
  const token = session?.accessToken

  useEffect(() => {
    if (!token || (DEMO_MODE && token.startsWith('mock-token-')) || typeof WebSocket === 'undefined') {
      return undefined
    }
    let socket: WebSocket | null = null
    let retryMs = MIN_RETRY_MS
    let retryTimer: ReturnType<typeof setTimeout> | undefined
    let stopped = false

    const onNotification = (item: AppNotification) => {
      queryClient.setQueryData<AppNotification[]>(['notifications'], (current) =>
        current ? [item, ...current.filter((existing) => existing.id !== item.id)] : current,
      )
      void queryClient.invalidateQueries({ queryKey: ['notifications'] })
      void queryClient.invalidateQueries({ queryKey: ['leave'] })
      void queryClient.invalidateQueries({ queryKey: ['tickets'] })
      void queryClient.invalidateQueries({ queryKey: ['leave-history'] })
      void queryClient.invalidateQueries({ queryKey: ['ticket-history'] })
      notification.info({
        key: item.id,
        title: item.title,
        description: item.body,
        placement: 'bottomRight',
        duration: 6,
        onClick: item.href ? () => navigate(item.href as string) : undefined,
        style: item.href ? { cursor: 'pointer' } : undefined,
      })
    }

    const connect = () => {
      socket = new WebSocket(notificationSocketUrl(token, window.location))
      socket.onopen = () => {
        retryMs = MIN_RETRY_MS
      }
      socket.onmessage = (event) => {
        const item = parseSocketMessage(event.data)
        if (item) onNotification(item)
      }
      socket.onclose = () => {
        if (stopped) return
        retryTimer = setTimeout(connect, retryMs)
        retryMs = Math.min(retryMs * 2, MAX_RETRY_MS)
      }
    }

    connect()
    return () => {
      stopped = true
      if (retryTimer) clearTimeout(retryTimer)
      socket?.close()
    }
  }, [token, queryClient, navigate, notification])
}
