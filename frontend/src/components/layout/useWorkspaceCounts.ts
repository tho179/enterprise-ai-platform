import { useQuery } from '@tanstack/react-query'
import { canApproveLeave, canHandleTickets, canReviewDocuments } from '@/lib/permissions'
import { documentsApi } from '@/api/documents'
import { leaveApi } from '@/api/leave'
import { ticketsApi } from '@/api/tickets'
import { tasksApi } from '@/api/work'
import { useAuth } from '@/auth/AuthContext'
import { documentState } from '@/lib/documentState'

export interface WorkspaceDocument {
  id: string
  title: string
}

export interface WorkspaceCounts {
  documents: number
  /** Ingested documents, sorted by title — what the assistant can cite. */
  ingestedDocuments: WorkspaceDocument[]
  failedDocuments: number
  pendingApprovals: number
  /** Document versions waiting for a reviewer (MANAGER, ADMIN). */
  pendingReviews: number
  queueOpen: number
  myOpenTasks: number
  /** Results handed in by the people this person leads. */
  tasksToAccept: number
  categories: Record<string, number>
}

export function useWorkspaceCounts(): WorkspaceCounts {
  const { session } = useAuth()

  const documentsQuery = useQuery({
    queryKey: ['documents'],
    queryFn: () => documentsApi.list({}),
    enabled: session !== null,
  })

  const pendingQuery = useQuery({
    queryKey: ['leave', 'counts'],
    queryFn: leaveApi.counts,
    enabled: canApproveLeave(session?.role),
  })

  const reviewsQuery = useQuery({
    queryKey: ['document-reviews'],
    queryFn: () => documentsApi.pendingReviews(),
    enabled: canReviewDocuments(session?.role),
    refetchInterval: 60_000,
  })

  const queueQuery = useQuery({
    queryKey: ['tickets', 'counts'],
    queryFn: ticketsApi.counts,
    enabled: canHandleTickets(session?.role),
  })

  const tasksQuery = useQuery({
    queryKey: ['work', 'counts'],
    queryFn: tasksApi.counts,
    enabled: session !== null,
  })

  const documents = documentsQuery.data?.items ?? []
  const categories: Record<string, number> = {}
  for (const document of documents) {
    categories[document.category] = (categories[document.category] ?? 0) + 1
  }

  const ingestedDocuments = documents
    .filter((document) => documentState(document) === 'READY')
    .map((document) => ({ id: document.id, title: document.title }))
    .sort((a, b) => a.title.localeCompare(b.title, 'vi'))

  return {
    documents: documents.length,
    ingestedDocuments,
    failedDocuments: documents.filter(
      (document) => document.currentVersion.status === 'FAILED',
    ).length,
    pendingApprovals: pendingQuery.data?.pending ?? 0,
    pendingReviews: reviewsQuery.data?.length ?? 0,
    queueOpen: (queueQuery.data?.toAssign ?? 0) + (queueQuery.data?.inProgress ?? 0),
    myOpenTasks: tasksQuery.data?.myOpen ?? 0,
    tasksToAccept: tasksQuery.data?.toAccept ?? 0,
    categories,
  }
}
