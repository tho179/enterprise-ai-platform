import { Alert, Button, Spin } from 'antd'
import type { Sensitivity } from '@/api/types'
import type { useFieldSuggestions } from '@/components/documents/useFieldSuggestions'

const NO_SUGGESTION = {
  no_provider: 'Không có mô hình AI nào được phép đọc tài liệu ở mức nhạy cảm này, nên tệp không được gửi đi. Bạn tự điền các trường bên dưới.',
  no_text: 'Không đọc được chữ ở phần đầu tệp. Bạn tự điền các trường bên dưới.',
  failed: 'AI chưa gợi ý được. Bạn tự điền các trường bên dưới, hoặc nhờ AI đọc lại.',
}

/** What the AI did with the chosen file; filling the form by hand is always possible. */
export function SuggestionStatus({
  state,
  sensitivity,
  onRetry,
}: {
  state: ReturnType<typeof useFieldSuggestions>['state']
  /** As chosen now: after a change, asking again may reach another model. */
  sensitivity?: Sensitivity
  onRetry: () => void
}) {
  if (state.status === 'idle') return null
  if (state.status === 'asking') {
    return (
      <Alert
        className="suggestion-status"
        type="info"
        icon={<Spin size="small" />}
        showIcon
        title="AI đang đọc phần đầu tài liệu để điền giúp"
        description="Thường mất 5 đến 20 giây. Bạn có thể tự điền luôn, AI không ghi đè."
      />
    )
  }
  if (state.status === 'none') {
    return (
      <Alert
        className="suggestion-status"
        type={state.reason === 'no_provider' ? 'info' : 'warning'}
        showIcon
        title={NO_SUGGESTION[state.reason]}
        action={
          state.reason === 'failed' || (sensitivity && sensitivity !== state.askedFor) ? (
            <Button size="small" onClick={onRetry}>
              Nhờ AI đọc lại
            </Button>
          ) : undefined
        }
      />
    )
  }
  return (
    <Alert
      className="suggestion-status"
      type="success"
      showIcon
      title="AI đã đọc phần đầu tài liệu"
      description="Trường có nhãn “AI gợi ý” đã được điền kèm câu trích, bạn kiểm tra lại. Trường có nút “Dùng” là AI chưa đủ chắc để tự điền. Trường không có gợi ý thì bạn tự điền."
    />
  )
}
