import {
  AppstoreOutlined,
  AuditOutlined,
  LikeOutlined,
  RadarChartOutlined,
  BarChartOutlined,
  CalendarOutlined,
  CheckSquareOutlined,
  CloudUploadOutlined,
  CustomerServiceOutlined,
  ClockCircleOutlined,
  ContactsOutlined,
  ProfileOutlined,
  ScheduleOutlined,
  SolutionOutlined,
  TrophyOutlined,
  FileTextOutlined,
  MessageOutlined,
  SearchOutlined,
  TeamOutlined,
  ToolOutlined,
} from '@ant-design/icons'
import type { ReactNode } from 'react'
import type { Role } from '@/api/types'
import { ROLE_RULES } from '@/lib/permissions'

export interface RailItem {
  key: string
  label: string
  to: string
  icon: ReactNode
  roles?: readonly Role[]
}

export const RAIL_ITEMS: RailItem[] = [
  { key: 'dashboard', label: 'Tổng quan', to: '/dashboard', icon: <AppstoreOutlined /> },
  { key: 'chat', label: 'Trợ lý AI', to: '/chat', icon: <MessageOutlined /> },
  { key: 'search', label: 'Tìm kiếm tri thức', to: '/search', icon: <SearchOutlined /> },
  { key: 'documents', label: 'Kho tài liệu', to: '/documents', icon: <FileTextOutlined /> },
  {
    key: 'upload',
    label: 'Tải tài liệu lên',
    to: '/documents/upload',
    icon: <CloudUploadOutlined />,
    roles: ROLE_RULES.uploadDocuments,
  },
  {
    key: 'reviews',
    label: 'Duyệt tài liệu',
    to: '/documents/reviews',
    icon: <AuditOutlined />,
    roles: ROLE_RULES.reviewDocuments,
  },
  {
    key: 'suggestions',
    label: 'Đề xuất từ người dùng',
    to: '/ai/suggestions',
    icon: <LikeOutlined />,
    roles: ROLE_RULES.suggestions,
  },
  {
    key: 'my-tasks',
    label: 'Công việc của tôi',
    to: '/work/tasks',
    icon: <ProfileOutlined />,
    roles: ROLE_RULES.doWork,
  },
  {
    key: 'my-time',
    label: 'Giờ làm',
    to: '/work/time',
    icon: <ClockCircleOutlined />,
    roles: ROLE_RULES.doWork,
  },
  {
    key: 'team',
    label: 'Đội ngũ của tôi',
    to: '/team',
    icon: <ContactsOutlined />,
    roles: ROLE_RULES.leadWork,
  },
  {
    key: 'team-work',
    label: 'Công việc đội ngũ',
    to: '/work/team',
    icon: <ScheduleOutlined />,
    roles: ROLE_RULES.leadWork,
  },
  {
    key: 'my-evaluations',
    label: 'Đánh giá của tôi',
    to: '/evaluations',
    icon: <TrophyOutlined />,
    roles: ROLE_RULES.doWork,
  },
  {
    key: 'team-evaluations',
    label: 'Đánh giá đội ngũ',
    to: '/evaluations/team',
    icon: <SolutionOutlined />,
    roles: ROLE_RULES.leadWork,
  },
  {
    key: 'leave',
    label: 'Nghỉ phép',
    to: '/leave',
    icon: <CalendarOutlined />,
    roles: ROLE_RULES.requestLeave,
  },
  {
    key: 'approvals',
    label: 'Phê duyệt nghỉ phép',
    to: '/approvals',
    icon: <CheckSquareOutlined />,
    roles: ROLE_RULES.decideLeave,
  },
  {
    key: 'tickets',
    label: 'Yêu cầu IT',
    to: '/tickets',
    icon: <CustomerServiceOutlined />,
  },
  {
    key: 'queue',
    label: 'Hàng đợi IT',
    to: '/tickets/queue',
    icon: <ToolOutlined />,
    roles: ROLE_RULES.handleTickets,
  },
  {
    key: 'reports',
    label: 'Thống kê',
    to: '/reports',
    icon: <BarChartOutlined />,
    roles: ROLE_RULES.reports,
  },
  {
    key: 'ai-monitoring',
    label: 'Giám sát AI',
    to: '/ai/monitoring',
    icon: <RadarChartOutlined />,
    roles: ROLE_RULES.aiMonitoring,
  },
  {
    key: 'users',
    label: 'Người dùng',
    to: '/users',
    icon: <TeamOutlined />,
    roles: ROLE_RULES.manageUsers,
  },
]

export function isRailItemActive(pathname: string, to: string): boolean {
  if (to === '/tickets') return pathname === '/tickets'
  // Upload and review have their own rail items under /documents.
  if (to === '/documents' && (pathname === '/documents/upload' || pathname === '/documents/reviews')) return false
  return pathname === to || pathname.startsWith(`${to}/`)
}

export interface ChatSuggestion {
  label: string
  question: string
  /** Document that holds the answer, shown under the label. */
  source: string
}

/**
 * Each question was checked against the live knowledge base (Nov 2026): the
 * answer is stated in the cited document and every citation opens its PDF.
 * Re-check when the document set changes.
 */
export const CHAT_SUGGESTIONS: ChatSuggestion[] = [
  {
    label: 'Thời hạn của thỏa ước lao động',
    question: 'Thỏa ước lao động tập thể có hiệu lực trong bao lâu?',
    source: 'Thỏa ước lao động tập thể',
  },
  {
    label: 'Xử lý khi bị lộ mật khẩu',
    question: 'Nhân viên phải làm gì khi bị lộ mật khẩu hoặc quyền truy cập?',
    source: 'Chính sách an ninh thông tin',
  },
  {
    label: 'Cách chọn nhà cung cấp mới',
    question: 'Nhà cung cấp mới được lựa chọn như thế nào sau khi đánh giá?',
    source: 'Quy trình đánh giá nhà cung cấp',
  },
  {
    label: 'Thành viên và nhiệm kỳ HĐQT',
    question: 'Hội đồng Quản trị có bao nhiêu thành viên và nhiệm kỳ bao lâu?',
    source: 'Điều lệ công ty - 2021',
  },
  {
    label: 'Tần suất họp HĐQT',
    question: 'Hội đồng Quản trị có bao nhiêu cuộc họp mỗi năm?',
    source: 'Quy chế hoạt động HĐQT',
  },
  {
    label: 'Cam kết về lao động cưỡng bức',
    question: 'Chính sách nhân quyền cam kết gì về lao động cưỡng bức và lao động trẻ em?',
    source: 'Chính sách nhân quyền',
  },
]

export const SEARCH_SUGGESTIONS = [
  'thời hạn thỏa ước lao động',
  'thời gian thử việc',
  'kỷ luật lao động',
  'mật khẩu',
  'VPN',
  'cổ tức',
]

export function getShellMeta(pathname: string): { title: string; subtitle: string } {
  if (pathname === '/dashboard') {
    return {
      title: 'Tổng quan',
      subtitle: 'Sức khỏe vận hành và các việc cần xử lý trong ngày',
    }
  }
  if (pathname === '/chat') {
    return {
      title: 'Trợ lý AI',
      subtitle: 'Hỏi đáp có trích dẫn từ kho tri thức nội bộ',
    }
  }
  if (pathname === '/search') {
    return {
      title: 'Tìm kiếm tri thức',
      subtitle: 'Tìm theo ngữ nghĩa trên toàn bộ tài liệu đã nạp',
    }
  }
  if (pathname === '/documents/upload') {
    return {
      title: 'Tải tài liệu',
      subtitle: 'Đưa tài liệu mới vào pipeline nạp tri thức',
    }
  }
  if (pathname === '/ai/monitoring') {
    return {
      title: 'Giám sát AI',
      subtitle: 'Từ chối, độ trễ, cảnh báo an toàn và đánh giá của người dùng',
    }
  }
  if (pathname === '/ai/suggestions') {
    return {
      title: 'Đề xuất từ người dùng',
      subtitle: 'Câu trả lời được đánh giá hữu ích, chờ duyệt thành câu hỏi kiểm thử',
    }
  }
  if (pathname === '/documents/reviews') {
    return {
      title: 'Duyệt tài liệu',
      subtitle: 'Phiên bản chờ duyệt trước khi đưa vào trợ lý AI',
    }
  }
  if (pathname.startsWith('/documents/')) {
    return {
      title: 'Chi tiết tài liệu',
      subtitle: 'Phiên bản, đoạn trích và trạng thái xử lý',
    }
  }
  if (pathname === '/documents') {
    return {
      title: 'Kho tài liệu',
      subtitle: 'Quản lý tài liệu, phiên bản và trạng thái nạp',
    }
  }
  if (pathname === '/leave') {
    return {
      title: 'Nghỉ phép',
      subtitle: 'Theo dõi số ngày phép và gửi đơn nghỉ',
    }
  }
  if (pathname === '/approvals') {
    return {
      title: 'Phê duyệt nghỉ phép',
      subtitle: 'Đơn nghỉ của nhân viên do bạn quản lý trực tiếp',
    }
  }
  if (pathname === '/tickets/queue') {
    return {
      title: 'Hàng đợi IT',
      subtitle: 'Tiếp nhận, phân loại và xử lý yêu cầu hỗ trợ',
    }
  }
  if (pathname === '/tickets') {
    return {
      title: 'Yêu cầu IT',
      subtitle: 'Gửi và theo dõi yêu cầu hỗ trợ kỹ thuật',
    }
  }
  if (pathname === '/work/tasks') {
    return { title: 'Công việc của tôi', subtitle: 'Việc được giao, tiến độ và số liệu trong tháng' }
  }
  if (pathname === '/work/time') {
    return { title: 'Giờ làm', subtitle: 'Ghi giờ làm mỗi ngày để quản lý xác nhận' }
  }
  if (pathname === '/team') {
    return { title: 'Đội ngũ của tôi', subtitle: 'Nhân viên bạn quản lý và việc đang chờ bạn' }
  }
  if (pathname === '/work/team') {
    return { title: 'Công việc đội ngũ', subtitle: 'Giao việc, nghiệm thu, xác nhận giờ làm và số liệu' }
  }
  if (pathname === '/evaluations/team') {
    return { title: 'Đánh giá đội ngũ', subtitle: 'Kỳ đánh giá, tiêu chí và kết quả của nhân viên' }
  }
  if (pathname.startsWith('/evaluations')) {
    return { title: 'Đánh giá', subtitle: 'Tự đánh giá, kết quả và phản hồi' }
  }
  if (pathname === '/reports') {
    return {
      title: 'Thống kê',
      subtitle: 'Nghỉ phép của đội ngũ và tình hình xử lý yêu cầu IT',
    }
  }
  if (pathname === '/users') {
    return {
      title: 'Người dùng',
      subtitle: 'Quản lý tài khoản, vai trò và trạng thái truy cập',
    }
  }
  return { title: 'EAKWP Console', subtitle: 'Nền tảng tri thức doanh nghiệp' }
}
