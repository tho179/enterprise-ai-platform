import { describe, expect, it } from 'vitest'
import { notificationSocketUrl, parseSocketMessage } from '@/lib/useNotificationSocket'

describe('notification socket', () => {
  it('uses the page origin and the matching scheme', () => {
    expect(notificationSocketUrl('a b', { protocol: 'http:', host: 'localhost:3000' })).toBe(
      'ws://localhost:3000/ws/notifications?token=a%20b',
    )
    expect(notificationSocketUrl('t', { protocol: 'https:', host: 'eakwp.vn' })).toBe(
      'wss://eakwp.vn/ws/notifications?token=t',
    )
  })

  it('reads a notification message and ignores anything else', () => {
    const message = JSON.stringify({
      type: 'notification',
      notification: { id: 'n1', title: 'Đơn nghỉ phép đã được duyệt', body: 'b', createdAt: '2026-11-23T10:00:00', href: '/leave' },
    })
    expect(parseSocketMessage(message)).toMatchObject({ id: 'n1', read: false, href: '/leave' })
    expect(parseSocketMessage('not json')).toBeNull()
    expect(parseSocketMessage(JSON.stringify({ type: 'ping' }))).toBeNull()
    expect(parseSocketMessage(42)).toBeNull()
  })
})
