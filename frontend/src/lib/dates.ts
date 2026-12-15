import dayjs from 'dayjs'
import relativeTime from 'dayjs/plugin/relativeTime'

dayjs.extend(relativeTime)

/**
 * Monday to Friday between the two dates, both included, without the public
 * holidays given as YYYY-MM-DD (the server counts the same way, HolidayCalendar).
 */
export function countWorkingDays(
  startDate: string,
  endDate: string,
  holidays: readonly string[] = [],
): number {
  const start = dayjs(startDate).startOf('day')
  const end = dayjs(endDate).startOf('day')
  if (!start.isValid() || !end.isValid() || end.isBefore(start, 'day')) return 0
  let days = 0
  for (let day = start; !day.isAfter(end, 'day'); day = day.add(1, 'day')) {
    const weekday = day.day()
    if (weekday !== 0 && weekday !== 6 && !holidays.includes(day.format('YYYY-MM-DD'))) days += 1
  }
  return days
}

export function rangesOverlap(
  startA: string,
  endA: string,
  startB: string,
  endB: string,
): boolean {
  const aStart = dayjs(startA)
  const aEnd = dayjs(endA)
  const bStart = dayjs(startB)
  const bEnd = dayjs(endB)
  if (!aStart.isValid() || !aEnd.isValid() || !bStart.isValid() || !bEnd.isValid()) return false
  return !aEnd.isBefore(bStart, 'day') && !bEnd.isBefore(aStart, 'day')
}

export function formatDate(value: string | undefined | null): string {
  if (!value) return '—'
  const date = dayjs(value)
  return date.isValid() ? date.format('DD/MM/YYYY') : '—'
}

const WEEKDAYS = ['Chủ nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy']

export function weekdayLabel(value: string): string {
  return WEEKDAYS[dayjs(value).day()] ?? ''
}

export function formatDateTime(value: string | undefined | null): string {
  if (!value) return '—'
  const date = dayjs(value)
  return date.isValid() ? date.format('DD/MM/YYYY HH:mm') : '—'
}

export function formatRelative(value: string | undefined | null): string {
  if (!value) return '—'
  const date = dayjs(value)
  return date.isValid() ? date.fromNow() : '—'
}

export function todayIso(): string {
  return dayjs().format('YYYY-MM-DD')
}
