import { useEffect, useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import { Sidebar } from '@/components/layout/Sidebar'
import { Topbar } from '@/components/layout/Topbar'
import { PageErrorBoundary } from '@/components/ui/PageErrorBoundary'
import { useWorkspaceCounts } from '@/components/layout/useWorkspaceCounts'
import { useNotificationSocket } from '@/lib/useNotificationSocket'

export function AppShell() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const { pathname } = useLocation()
  const counts = useWorkspaceCounts()
  useNotificationSocket()

  useEffect(() => {
    setSidebarOpen(false)
  }, [pathname])

  return (
    <div className="app-shell">
      <Sidebar
        open={sidebarOpen}
        counts={counts}
        onNavigate={() => setSidebarOpen(false)}
        onClose={() => setSidebarOpen(false)}
      />
      {sidebarOpen ? (
        <button
          type="button"
          className="sidebar-backdrop"
          aria-label="Đóng thanh điều hướng"
          onClick={() => setSidebarOpen(false)}
        />
      ) : null}
      <div className="app-main">
        <Topbar onToggleSidebar={() => setSidebarOpen((value) => !value)} />
        <main className="app-content">
          <PageErrorBoundary key={pathname}>
            <Outlet />
          </PageErrorBoundary>
        </main>
      </div>
    </div>
  )
}
