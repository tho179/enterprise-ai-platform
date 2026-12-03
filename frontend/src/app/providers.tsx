import { useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { App as AntApp, ConfigProvider } from 'antd'
import viVN from 'antd/locale/vi_VN'
import dayjs from 'dayjs'
import 'dayjs/locale/vi'
import { antdTheme } from '@/styles/antd-theme'

dayjs.locale('vi')

const REDUCE_MOTION = '(prefers-reduced-motion: reduce)'

/**
 * Whether the person asked the system for less motion (Windows: Animation effects
 * off). antd then drops its own animations through token.motion; a CSS rule forcing
 * them to ~0 ms instead left its popups off screen (see global.css).
 */
function usePrefersReducedMotion(): boolean {
  const query = useMemo(
    () => (typeof window !== 'undefined' && window.matchMedia ? window.matchMedia(REDUCE_MOTION) : null),
    [],
  )
  const [reduce, setReduce] = useState(() => query?.matches ?? false)
  useEffect(() => {
    if (!query) return
    const update = () => setReduce(query.matches)
    query.addEventListener?.('change', update)
    return () => query.removeEventListener?.('change', update)
  }, [query])
  return reduce
}

export function AppProviders({ children }: { children: ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 30_000,
            retry: 1,
            refetchOnWindowFocus: false,
          },
        },
      }),
  )

  const reduceMotion = usePrefersReducedMotion()
  const theme = useMemo(
    () => (reduceMotion ? { ...antdTheme, token: { ...antdTheme.token, motion: false } } : antdTheme),
    [reduceMotion],
  )

  return (
    <QueryClientProvider client={queryClient}>
      <ConfigProvider theme={theme} locale={viVN}>
        <AntApp>{children}</AntApp>
      </ConfigProvider>
    </QueryClientProvider>
  )
}
