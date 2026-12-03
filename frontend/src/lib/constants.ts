import type {
  Authority,
  Domain,
  ReviewStatus,
  Role,
  Sensitivity,
  TicketCategory,
  TicketPriority,
  TicketStatus,
} from '@/api/types'

export const DEMO_MODE = import.meta.env.VITE_USE_MOCKS === 'true'
export const MAX_UPLOAD_BYTES = 25 * 1024 * 1024

export const ROLE_LABELS: Record<Role, string> = {
  EMPLOYEE: 'Nhân viên',
  MANAGER: 'Quản lý',
  ADMIN: 'Quản trị viên',
  IT_SUPPORT: 'Hỗ trợ IT',
}

export const ROLE_DESCRIPTIONS: Record<Role, string> = {
  EMPLOYEE: 'Tra cứu tri thức, tạo đơn nghỉ phép và yêu cầu IT',
  MANAGER: 'Duyệt đơn nghỉ của đội ngũ, tải tài liệu lên (chờ quản trị viên duyệt) và xem thống kê',
  ADMIN: 'Duyệt và quản lý tài liệu, người dùng; duyệt đơn nghỉ của người chưa có quản lý',
  IT_SUPPORT: 'Tiếp nhận và xử lý yêu cầu hỗ trợ IT',
}

export const STATUS_LABELS: Record<string, string> = {
  UPLOADED: 'Đã tải lên',
  PROCESSING: 'Đang xử lý',
  INGESTED: 'Đã nạp',
  FAILED: 'Nạp lỗi',
  PENDING: 'Chờ duyệt',
  APPROVED: 'Đã duyệt',
  REJECTED: 'Từ chối',
  CANCELLED: 'Đã hủy',
  OPEN: 'Mới',
  IN_PROGRESS: 'Đang xử lý',
  RESOLVED: 'Đã xử lý',
  CLOSED: 'Đã đóng',
  REOPENED: 'Mở lại',
}

export const TICKET_CATEGORY_LABELS: Record<TicketCategory, string> = {
  NETWORK: 'Mạng',
  HARDWARE: 'Phần cứng',
  SOFTWARE: 'Phần mềm',
  ACCOUNT: 'Tài khoản',
  OTHER: 'Khác',
  UNCLASSIFIED: 'Chưa phân loại',
}

export const TICKET_PRIORITY_LABELS: Record<TicketPriority, string> = {
  LOW: 'Thấp',
  MEDIUM: 'Trung bình',
  HIGH: 'Cao',
  URGENT: 'Khẩn cấp',
}

export const TICKET_STATUS_LABELS: Record<TicketStatus, string> = {
  OPEN: 'Mới',
  IN_PROGRESS: 'Đang xử lý',
  RESOLVED: 'Đã xử lý',
  CLOSED: 'Đã đóng',
  REOPENED: 'Mở lại',
}

export const DOCUMENT_CATEGORIES = ['Nội quy', 'Quy chế', 'Chính sách IT', 'Hướng dẫn', 'Tham khảo'] as const

// ---------------------------------------------- governance (ADR 0003, 0004)

export const AUTHORITY_LABELS: Record<Authority, string> = {
  noi_bo_bat_buoc: 'Quy định nội bộ',
  noi_bo_huong_dan: 'Hướng dẫn nội bộ',
  tham_khao_ngoai: 'Tham khảo bên ngoài',
}

/** Badge colour per authority: blue = binding rule, green = guidance, gold = reference. */
export const AUTHORITY_COLORS: Record<Authority, string> = {
  noi_bo_bat_buoc: 'blue',
  noi_bo_huong_dan: 'green',
  tham_khao_ngoai: 'gold',
}

export const DOMAIN_LABELS: Record<Domain, string> = {
  nhan_su: 'Nhân sự – Lao động',
  quan_tri: 'Quản trị công ty',
  cong_nghe_thong_tin: 'IT – An toàn thông tin',
  kinh_doanh_marketing: 'Kinh doanh – Marketing',
  tai_chinh_ke_toan: 'Tài chính – Kế toán',
  van_hanh: 'Vận hành',
  phap_che: 'Pháp chế',
  chung: 'Chung',
}

export const SENSITIVITY_LABELS: Record<Sensitivity, string> = {
  mat: 'Mật (chỉ AI nội bộ)',
  noi_bo: 'Nội bộ',
  cong_khai: 'Công khai',
}

export const REVIEW_STATUS_LABELS: Record<ReviewStatus, string> = {
  PENDING_REVIEW: 'Chờ duyệt',
  APPROVED: 'Đã duyệt',
  REJECTED: 'Bị từ chối',
}

/**
 * The scope of a question (ADR 0009): one, "Chung". Every document the user may read,
 * internal rules first, outside references labelled; ChatScope.java decides the filters.
 */
export type ChatScopeKey = 'chung'

export const CHAT_SCOPE: { key: ChatScopeKey; label: string; placeholder: string } = {
  key: 'chung',
  label: 'Chung',
  placeholder: 'Đặt câu hỏi về quy định, quy trình, hướng dẫn của công ty…',
}

export const TICKET_CATEGORIES: TicketCategory[] = [
  'NETWORK',
  'HARDWARE',
  'SOFTWARE',
  'ACCOUNT',
  'OTHER',
  'UNCLASSIFIED',
]

export const TICKET_PRIORITIES: TicketPriority[] = ['LOW', 'MEDIUM', 'HIGH', 'URGENT']

/**
 * Where a sign-in lands: the overview, whatever the role. Each role's overview
 * lists its own work (approvals, IT queue, documents to review), and every role
 * may open it, so a sign-in never lands on a page the role is refused.
 * A reload keeps the current page (the session is kept in localStorage).
 */
export function defaultRouteForRole(_role?: Role): string {
  return '/dashboard'
}
