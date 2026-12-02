import { Component, type ErrorInfo, type ReactNode } from 'react'
import { ErrorState } from '@/components/ui/States'

interface Props {
  children: ReactNode
}

interface State {
  error: Error | null
}

/**
 * Keeps a render error inside one page: the shell (sidebar, topbar) stays and the
 * user can navigate away. Without it React unmounts the whole tree and the screen
 * goes blank. AppShell remounts it per route (key = pathname), which clears the error.
 */
export class PageErrorBoundary extends Component<Props, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('Page render error', error, info.componentStack)
  }

  render() {
    if (this.state.error) {
      return (
        <ErrorState
          message="Trang gặp lỗi khi hiển thị."
          onRetry={() => this.setState({ error: null })}
        />
      )
    }
    return this.props.children
  }
}
