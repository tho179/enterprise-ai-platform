import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { useEffect } from 'react'
import { AppShell } from '@/components/layout/AppShell'
import { RequireAuth, RequireRole } from '@/auth/guards'
import { useAuth } from '@/auth/AuthContext'
import { defaultRouteForRole } from '@/lib/constants'
import { ROLE_RULES } from '@/lib/permissions'
import { LoginPage } from '@/pages/LoginPage'
import { DashboardPage } from '@/pages/DashboardPage'
import { ChatPage } from '@/pages/ChatPage'
import { SearchPage } from '@/pages/SearchPage'
import { DocumentsPage } from '@/pages/DocumentsPage'
import { DocumentDetailPage } from '@/pages/DocumentDetailPage'
import { UploadPage } from '@/pages/UploadPage'
import { ReviewQueuePage } from '@/pages/ReviewQueuePage'
import { SuggestionQueuePage } from '@/pages/SuggestionQueuePage'
import { AiMonitoringPage } from '@/pages/AiMonitoringPage'
import { UsersPage } from '@/pages/UsersPage'
import { ReportsPage } from '@/pages/ReportsPage'
import { LeavePage } from '@/pages/LeavePage'
import { ApprovalsPage } from '@/pages/ApprovalsPage'
import { TicketsPage } from '@/pages/TicketsPage'
import { TicketQueuePage } from '@/pages/TicketQueuePage'
import { MyTasksPage } from '@/pages/MyTasksPage'
import { MyTimePage } from '@/pages/MyTimePage'
import { TeamWorkPage } from '@/pages/TeamWorkPage'
import { TeamPage } from '@/pages/TeamPage'
import { MyEvaluationsPage } from '@/pages/MyEvaluationsPage'
import { TeamEvaluationsPage } from '@/pages/TeamEvaluationsPage'
import { EvaluationDetailPage } from '@/pages/EvaluationDetailPage'
import { ForbiddenPage } from '@/pages/ForbiddenPage'
import { NotFoundPage } from '@/pages/NotFoundPage'
import { ProfilePage } from '@/pages/ProfilePage'
import { ChangePasswordPage } from '@/pages/ChangePasswordPage'

function ScrollToTop() {
  const { pathname } = useLocation()
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' })
    // .app-content owns the console scroll, so window scroll alone leaves stale offsets.
    document.querySelector<HTMLElement>('.app-content')?.scrollTo({
      top: 0,
      behavior: 'auto',
    })
  }, [pathname])
  return null
}

function RoleHome() {
  const { session } = useAuth()
  return <Navigate to={defaultRouteForRole(session?.role)} replace />
}

export function AppRoutes() {
  return (
    <>
      <ScrollToTop />
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        {/* First sign-in with an administrator-set password (ADR 0012): outside the shell. */}
        <Route
          path="/change-password"
          element={
            <RequireAuth>
              <ChangePasswordPage />
            </RequireAuth>
          }
        />
        <Route
          element={
            <RequireAuth>
              <AppShell />
            </RequireAuth>
          }
        >
          <Route index element={<RoleHome />} />
          <Route path="dashboard" element={<DashboardPage />} />
          <Route path="chat" element={<ChatPage />} />
          <Route path="search" element={<SearchPage />} />
          <Route path="documents" element={<DocumentsPage />} />
          <Route
            path="documents/upload"
            element={
              <RequireRole roles={ROLE_RULES.uploadDocuments}>
                <UploadPage />
              </RequireRole>
            }
          />
          <Route
            path="documents/reviews"
            element={
              <RequireRole roles={ROLE_RULES.reviewDocuments}>
                <ReviewQueuePage />
              </RequireRole>
            }
          />
          <Route
            path="ai/suggestions"
            element={
              <RequireRole roles={ROLE_RULES.suggestions}>
                <SuggestionQueuePage />
              </RequireRole>
            }
          />
          <Route path="documents/:id" element={<DocumentDetailPage />} />
          <Route
            path="ai/monitoring"
            element={
              <RequireRole roles={ROLE_RULES.aiMonitoring}>
                <AiMonitoringPage />
              </RequireRole>
            }
          />
          <Route path="leave" element={<LeavePage />} />
          <Route
            path="approvals"
            element={
              <RequireRole roles={ROLE_RULES.decideLeave}>
                <ApprovalsPage />
              </RequireRole>
            }
          />
          <Route path="tickets" element={<TicketsPage />} />
          <Route
            path="tickets/queue"
            element={
              <RequireRole roles={ROLE_RULES.handleTickets}>
                <TicketQueuePage />
              </RequireRole>
            }
          />
          <Route
            path="work/tasks"
            element={
              <RequireRole roles={ROLE_RULES.doWork}>
                <MyTasksPage />
              </RequireRole>
            }
          />
          <Route
            path="work/time"
            element={
              <RequireRole roles={ROLE_RULES.doWork}>
                <MyTimePage />
              </RequireRole>
            }
          />
          <Route
            path="team"
            element={
              <RequireRole roles={ROLE_RULES.leadWork}>
                <TeamPage />
              </RequireRole>
            }
          />
          <Route
            path="work/team"
            element={
              <RequireRole roles={ROLE_RULES.leadWork}>
                <TeamWorkPage />
              </RequireRole>
            }
          />
          <Route
            path="evaluations"
            element={
              <RequireRole roles={ROLE_RULES.doWork}>
                <MyEvaluationsPage />
              </RequireRole>
            }
          />
          <Route
            path="evaluations/team"
            element={
              <RequireRole roles={ROLE_RULES.leadWork}>
                <TeamEvaluationsPage />
              </RequireRole>
            }
          />
          <Route path="evaluations/:id" element={<EvaluationDetailPage />} />
          <Route
            path="evaluations/team/:id"
            element={
              <RequireRole roles={ROLE_RULES.leadWork}>
                <EvaluationDetailPage />
              </RequireRole>
            }
          />
          <Route
            path="reports"
            element={
              <RequireRole roles={ROLE_RULES.reports}>
                <ReportsPage />
              </RequireRole>
            }
          />
          <Route
            path="users"
            element={
              <RequireRole roles={ROLE_RULES.manageUsers}>
                <UsersPage />
              </RequireRole>
            }
          />
          <Route path="profile" element={<ProfilePage />} />
          <Route path="forbidden" element={<ForbiddenPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </>
  )
}
