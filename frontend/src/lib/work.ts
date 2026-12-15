import dayjs from 'dayjs'
import type { EvaluationStatus } from '@/api/evaluations'
import type { Activity, TaskStatus, TimeReviewer, TimeStatus } from '@/api/work'

export const TASK_STATUS: Record<TaskStatus, { label: string; color: string }> = {
  TODO: { label: 'Chưa làm', color: 'default' },
  IN_PROGRESS: { label: 'Đang làm', color: 'processing' },
  SUBMITTED: { label: 'Chờ nghiệm thu', color: 'warning' },
  DONE: { label: 'Hoàn thành', color: 'success' },
  CANCELLED: { label: 'Đã hủy', color: 'default' },
}

export const TIME_STATUS: Record<TimeStatus, { label: string; color: string }> = {
  PENDING: { label: 'Chờ xác nhận', color: 'warning' },
  CONFIRMED: { label: 'Đã xác nhận', color: 'success' },
  REJECTED: { label: 'Bị từ chối', color: 'error' },
}

export const ACTIVITY_LABELS: Record<Activity, string> = {
  TASK: 'Công việc được giao',
  TICKET: 'Yêu cầu IT',
  MEETING: 'Họp',
  TRAINING: 'Đào tạo',
  OTHER: 'Khác',
}

export const EVALUATION_STATUS: Record<EvaluationStatus, { label: string; color: string }> = {
  SELF: { label: 'Chờ tự đánh giá', color: 'default' },
  REVIEW: { label: 'Chờ quản lý chấm', color: 'warning' },
  FEEDBACK: { label: 'Chờ nhân viên phản hồi', color: 'processing' },
  DONE: { label: 'Hoàn tất', color: 'success' },
}

/** Monday of the week of this day (dayjs weeks start on Sunday). */
export function mondayOf(day: string): string {
  const date = dayjs(day)
  return date.subtract((date.day() + 6) % 7, 'day').format('YYYY-MM-DD')
}

/** Sum of weight times score over 100, as the server computes it; undefined until every criterion has a score. */
export function weightedScore(rows: { weight: number; score?: number | null }[]): number | undefined {
  if (rows.length === 0 || rows.some((row) => !row.score)) return undefined
  return Math.round(rows.reduce((total, row) => total + row.weight * (row.score ?? 0), 0)) / 100
}

/** Who confirms the hours, as the subject of a sentence. */
export function reviewerText(reviewer?: TimeReviewer): string {
  if (!reviewer) return 'Quản lý'
  if (reviewer.relation === 'ADMIN' || !reviewer.fullName) return 'Quản trị viên'
  return `${reviewer.fullName} (${reviewer.relation === 'DIRECT' ? 'quản lý trực tiếp' : 'trưởng phòng'})`
}
