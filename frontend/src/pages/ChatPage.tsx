import { useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import {
  AppstoreOutlined,
  BookOutlined,
  CloseOutlined,
  CustomerServiceOutlined,
  GlobalOutlined,
  RiseOutlined,
  TeamOutlined,
  DeleteOutlined,
  DislikeOutlined,
  LikeOutlined,
  FileSearchOutlined,
  HistoryOutlined,
  MessageOutlined,
  PlusOutlined,
  ReloadOutlined,
  RobotOutlined,
  SafetyCertificateOutlined,
  SendOutlined,
} from '@ant-design/icons'
import { Alert, App as AntApp, Button, Drawer, Empty, Grid, Input, Popconfirm, Select, Spin, Tag, Tooltip } from 'antd'
import { useSearchParams } from 'react-router-dom'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeSanitize from 'rehype-sanitize'
import dayjs from 'dayjs'
import { chatApi } from '@/api/chat'
import { chatHistoryApi } from '@/api/chatHistory'
import { normalizeError } from '@/api/errors'
import type { AgentTraceStep, Citation, ChatTurn } from '@/api/types'
import { AgentTrace } from '@/components/chat/AgentTrace'
import { useAuth } from '@/auth/AuthContext'
import { CitationCard, CitationModal } from '@/components/citations/CitationList'
import { CHAT_SUGGESTIONS } from '@/components/layout/navConfig'
import { linkCitationMarkers } from '@/lib/citations'
import { CHAT_SCOPES, type ChatScopeKey, DOMAIN_LABELS, chatScope } from '@/lib/constants'
import type { Domain } from '@/api/types'
import { useQuery } from '@tanstack/react-query'
import { formatRelative } from '@/lib/dates'
import { initials, truncate } from '@/lib/format'
import { readChatStorage, writeChatStorage } from '@/lib/storage'
import { usePageTitle } from '@/lib/usePageTitle'

interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  createdAt: string
  citations?: Citation[]
  model?: string
  executionTimeMs?: number
  agentTrace?: AgentTraceStep[]
  /** Stored answer on the server (ADR 0005), for feedback. */
  serverId?: string
  feedback?: 1 | -1 | null
}

/** Questions asked in a conversation, also before its messages are fetched. */
function questionsIn(session: ChatSession): number {
  const asked = session.messages.filter((message) => message.role === 'user').length
  return asked > 0 ? asked : (session.questionCount ?? 0)
}

interface ChatSession {
  id: string
  title: string
  createdAt: string
  updatedAt: string
  messages: ChatMessage[]
  /** Stored conversation on the server; local-only until the first answer. */
  serverId?: string
  /** Messages fetched from the server (sessions listed from another device). */
  loaded?: boolean
  /** Questions stored on the server, shown before the messages are fetched. */
  questionCount?: number
  /** Chat tab (ADR 0009); fixed once the conversation has a question. */
  scope?: ChatScopeKey
}

/** Every cited passage is an external reference (ADR 0009): say so above the answer. */
function isExternalOnly(citations?: Citation[]): boolean {
  return Boolean(citations?.length) && citations!.every((item) => item.authority === 'tham_khao_ngoai')
}

/** Where the cited passages come from, for the citation panel. */
function sourceNote(citations: Citation[]): string {
  if (!citations.length) return ''
  if (isExternalOnly(citations)) return 'Nội dung trích từ tài liệu tham khảo bên ngoài, không phải quy định của công ty.'
  return 'Nội dung trích từ kho tri thức của công ty.'
}

function createId(prefix: string): string {
  return `${prefix}-${Date.now()}-${Math.random().toString(16).slice(2, 7)}`
}

function citationKey(citation: Citation): string {
  return citation.chunk_id ?? `${citation.document_id ?? 'doc'}-${citation.index}`
}

// One icon per chat tab (ADR 0009), shown in the tab list beside the conversation.
const SCOPE_ICONS: Record<ChatScopeKey, ReactNode> = {
  chung: <AppstoreOutlined />,
  quy_che: <BookOutlined />,
  nhan_su: <TeamOutlined />,
  it: <CustomerServiceOutlined />,
  marketing: <RiseOutlined />,
  tham_khao: <GlobalOutlined />,
}

function loadSessions(userId: string | undefined): ChatSession[] {
  if (!userId) return []
  return readChatStorage<ChatSession[]>(userId) ?? []
}

function InspectorBody({
  message,
  activeCitationKey,
  onSelectCitation,
}: {
  message: ChatMessage
  activeCitationKey: string | null
  onSelectCitation: (citation: Citation) => void
}) {
  const citations = message.citations ?? []
  return (
    <div className="inspector__body">
      {citations.length > 0 ? (
        citations.map((citation) => (
          <CitationCard
            key={`${message.id}-${citation.index}-${citation.chunk_id}`}
            citation={citation}
            active={citationKey(citation) === activeCitationKey}
            onSelect={onSelectCitation}
          />
        ))
      ) : (
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description="Câu trả lời này chưa có trích dẫn."
        />
      )}
      <div className="inspector__note">
        <SafetyCertificateOutlined /> {sourceNote(citations)} Bấm vào trích dẫn để
        xem toàn văn.
      </div>
    </div>
  )
}

export function ChatPage() {
  usePageTitle('Trợ lý AI')
  const { session } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const qParam = searchParams.get('q') ?? ''
  const draftParam = searchParams.get('draft') ?? ''
  const screens = Grid.useBreakpoint()
  const isWide = screens.xl ?? false

  const [sessions, setSessions] = useState<ChatSession[]>(() =>
    loadSessions(session?.id),
  )
  const [activeId, setActiveId] = useState<string | null>(
    () => loadSessions(session?.id)[0]?.id ?? null,
  )
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  // Chat tab (ADR 0009) for a new conversation, and the domain the AI suggests.
  const { modal } = AntApp.useApp()
  const [newScope, setNewScope] = useState<ChatScopeKey>('chung')
  const [suggestedDomain, setSuggestedDomain] = useState<Domain | null>(null)
  // Tabs with no document the user may read are hidden ("Chung" always shows).
  const scopesQuery = useQuery({
    queryKey: ['chat-scopes'],
    queryFn: () => chatHistoryApi.scopes(),
    staleTime: 5 * 60 * 1000,
  })
  const documentsIn = (key: string) => scopesQuery.data?.find((item) => item.key === key)?.documents ?? null
  const visibleScopes = CHAT_SCOPES.filter((item) => item.key === 'chung' || documentsIn(item.key) !== 0)
  const [pendingSessionId, setPendingSessionId] = useState<string | null>(null)
  const [sendError, setSendError] = useState<string | null>(null)
  const [retryState, setRetryState] = useState<{
    question: string
    sessionId: string
  } | null>(null)
  const [inspectorMessageId, setInspectorMessageId] = useState<string | null>(null)
  const [inspectorOpen, setInspectorOpen] = useState(true)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [sessionsOpen, setSessionsOpen] = useState(false)
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null)
  const [activeCitationKey, setActiveCitationKey] = useState<string | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)
  const composerRef = useRef<HTMLTextAreaElement>(null)
  const handledQRef = useRef<string | null>(null)

  const sortedSessions = useMemo(
    () =>
      [...sessions].sort((a, b) => b.updatedAt.localeCompare(a.updatedAt)),
    [sessions],
  )
  const activeSession = sessions.find((item) => item.id === activeId) ?? null
  // A conversation stays in the tab it started in; the selector shows that tab.
  const activeStarted = Boolean(activeSession && (activeSession.messages.length > 0 || activeSession.serverId))
  const scope: ChatScopeKey = activeStarted ? (activeSession?.scope ?? 'chung') : newScope
  const suggestedScope = suggestedDomain
    ? visibleScopes.find((item) => item.domain === suggestedDomain && item.key !== scope)
    : undefined
  const messages = activeSession?.messages ?? []
  const latestAnswer = [...messages]
    .reverse()
    .find(
      (message) =>
        message.role === 'assistant' && (message.citations?.length ?? 0) > 0,
    )
  const inspectorMessage =
    (inspectorMessageId
      ? messages.find((message) => message.id === inspectorMessageId)
      : null) ?? latestAnswer
  const citations = inspectorMessage?.citations ?? []
  // The sources column stays while the window is wide and it is open, also when the
  // conversation has no answer yet: switching tab used to remove a whole column.
  const showInspector = isWide && inspectorOpen

  useEffect(() => {
    if (session) writeChatStorage(session.id, sessions)
  }, [sessions, session])

  // Server-side history (ADR 0005): conversations from other devices appear here;
  // localStorage is only a cache of what the server keeps.
  useEffect(() => {
    if (!session) return
    let cancelled = false
    chatHistoryApi
      .sessions()
      .then((stored) => {
        if (cancelled) return
        setSessions((previous) => {
          const known = new Set(previous.map((item) => item.serverId).filter(Boolean))
          const fresh: ChatSession[] = stored
            .filter((item) => !known.has(item.id))
            .map((item) => ({
              id: item.id,
              serverId: item.id,
              title: item.title,
              createdAt: item.createdAt,
              updatedAt: item.updatedAt,
              messages: [],
              loaded: false,
              questionCount: item.messageCount,
              scope: chatScope(item.scope).key,
            }))
          return fresh.length > 0 ? [...previous, ...fresh] : previous
        })
      })
      .catch(() => undefined)
    return () => {
      cancelled = true
    }
  }, [session])

  const activeServerId = activeSession?.serverId
  const activeNeedsLoad = Boolean(activeServerId && activeSession && !activeSession.loaded && activeSession.messages.length === 0)
  useEffect(() => {
    if (!activeNeedsLoad || !activeServerId) return
    let cancelled = false
    chatHistoryApi
      .session(activeServerId)
      .then((stored) => {
        if (cancelled) return
        const restored: ChatMessage[] = stored.messages.flatMap((item) => [
          { id: `${item.id}-q`, role: 'user' as const, content: item.question, createdAt: item.createdAt },
          {
            id: item.id,
            serverId: item.id,
            role: 'assistant' as const,
            content: item.answer,
            createdAt: item.createdAt,
            citations: item.citations,
            model: item.modelUsed ?? undefined,
            executionTimeMs: item.latencyMs,
            feedback: item.feedback ?? null,
          },
        ])
        setSessions((previous) =>
          previous.map((entry) =>
            entry.serverId === activeServerId ? { ...entry, messages: restored, loaded: true } : entry,
          ),
        )
      })
      .catch(() => undefined)
    return () => {
      cancelled = true
    }
  }, [activeNeedsLoad, activeServerId])

  useEffect(() => {
    const element = scrollRef.current
    if (element) element.scrollTop = element.scrollHeight
  }, [activeId, activeSession?.messages.length, sending])

  async function sendQuestion(
    question: string,
    options: {
      createNew?: boolean
      appendUser?: boolean
      sessionId?: string
    } = {},
  ): Promise<void> {
    const trimmed = question.trim()
    if (!trimmed || sending || !session) return

    setSendError(null)
    setRetryState(null)
    setSending(true)

    const now = new Date().toISOString()
    const appendUser = options.appendUser ?? true
    const userMessage: ChatMessage = {
      id: createId('msg'),
      role: 'user',
      content: trimmed,
      createdAt: now,
    }

    let targetId: string
    if (options.sessionId) targetId = options.sessionId
    else if (options.createNew || !activeId) targetId = createId('chat')
    else targetId = activeId

    const target = sessions.find((item) => item.id === targetId) ?? null

    if (!target) {
      const newSession: ChatSession = {
        id: targetId,
        title: truncate(trimmed, 56),
        createdAt: now,
        updatedAt: now,
        messages: appendUser ? [userMessage] : [],
        scope: newScope,
      }
      setSessions((previous) => [newSession, ...previous])
      setActiveId(targetId)
    } else if (appendUser) {
      setSessions((previous) =>
        previous.map((item) =>
          item.id === targetId
            ? {
              ...item,
              title:
                item.messages.length === 0 ? truncate(trimmed, 56) : item.title,
              messages: [...item.messages, userMessage],
              updatedAt: now,
            }
            : item,
        ),
      )
    }

    const history: ChatTurn[] = (target?.messages ?? [])
      .filter(
        (message) => message.role === 'assistant' || message.content !== trimmed,
      )
      .slice(-4)
      .map((message) => ({ role: message.role, content: message.content }))

    setPendingSessionId(targetId)
    setInspectorMessageId(null)
    setActiveCitationKey(null)

    try {
      const askedScope = target?.scope ?? newScope
      const response = await chatApi.ask({
        question: trimmed,
        history,
        sessionId: target?.serverId,
        scope: askedScope,
      })
      // A suggestion only (ADR 0003): narrowing is the user's choice.
      setSuggestedDomain(askedScope === 'chung' ? (response.detected_domain ?? null) : null)
      const answer: ChatMessage = {
        id: createId('msg'),
        role: 'assistant',
        content: response.answer,
        createdAt: new Date().toISOString(),
        citations: response.citations,
        model: response.model_used,
        executionTimeMs: response.execution_time_ms,
        agentTrace: response.agent_trace,
        serverId: response.message_id,
      }
      setSessions((previous) =>
        previous.map((item) =>
          item.id === targetId
            ? {
              ...item,
              serverId: response.session_id ?? item.serverId,
              loaded: true,
              messages: [...item.messages, answer],
              updatedAt: new Date().toISOString(),
            }
            : item,
        ),
      )
      setInspectorMessageId(answer.id)
      if (isWide && (response.citations?.length ?? 0) > 0) {
        setInspectorOpen(true)
      }
    } catch (error) {
      setSendError(normalizeError(error).message)
      setRetryState({ question: trimmed, sessionId: targetId })
    } finally {
      setSending(false)
      setPendingSessionId(null)
    }
  }

  useEffect(() => {
    if (!qParam || handledQRef.current === qParam) return
    handledQRef.current = qParam
    void sendQuestion(qParam, { createNew: true })
    setSearchParams({}, { replace: true })
    // qParam is the only trigger; sendQuestion intentionally uses current state.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [qParam])

  // ?draft= pre-fills the composer (e.g. "Trong tài liệu X, …") without sending,
  // so the user finishes the question themselves.
  useEffect(() => {
    if (!draftParam) return
    setActiveId(null)
    setInput(draftParam)
    setSearchParams({}, { replace: true })
    requestAnimationFrame(() => {
      const element = composerRef.current
      if (!element) return
      element.focus()
      element.setSelectionRange(draftParam.length, draftParam.length)
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [draftParam])

  const resetChatState = () => {
    setActiveId(null)
    setInput('')
    setSendError(null)
    setRetryState(null)
  }

  const startNewChat = () => {
    resetChatState()
  }

  // ADR 0009: a conversation belongs to one tab, so another tab means a new
  // conversation; `reask` puts the last question back in the composer.
  const switchScope = (key: ChatScopeKey, reask = false) => {
    const lastQuestion = [...(activeSession?.messages ?? [])].reverse().find((item) => item.role === 'user')?.content
    if (activeStarted) resetChatState()
    setNewScope(key)
    setSuggestedDomain(null)
    if (reask && lastQuestion) setInput(lastQuestion)
  }

  // Another tab means another conversation: confirm when this one has content,
  // so a click on the tab list never wipes the screen by surprise.
  const requestScope = (key: ChatScopeKey) => {
    if (key === scope) return
    if (!activeStarted) {
      switchScope(key)
      return
    }
    modal.confirm({
      title: `Chuyển sang tab "${chatScope(key).label}"?`,
      content:
        'Cuộc trò chuyện hiện tại vẫn được lưu trong Lịch sử. Tab mới mở một cuộc trò chuyện mới và chỉ tìm trong tài liệu của tab đó.',
      okText: 'Chuyển tab',
      cancelText: 'Ở lại',
      onOk: () => switchScope(key),
    })
  }

  const scopeList = (
    <nav className="chat-scopes" aria-label="Phạm vi hỏi đáp">
      <div className="chat-scopes__head">Phạm vi hỏi đáp</div>
      <div role="radiogroup" aria-label="Phạm vi tài liệu" className="chat-scopes__list">
        {visibleScopes.map((item) => {
          const documents = documentsIn(item.key)
          const active = item.key === scope
          return (
            <button
              key={item.key}
              type="button"
              role="radio"
              aria-checked={active}
              className={`chat-scope-item chat-scope-item--${item.key}${active ? ' chat-scope-item--active' : ''}`}
              onClick={() => requestScope(item.key)}
            >
              <span className="chat-scope-item__icon" aria-hidden>
                {SCOPE_ICONS[item.key]}
              </span>
              <span className="chat-scope-item__label">{item.label}</span>
              {documents !== null ? <span className="chat-scope-item__count">{documents}</span> : null}
            </button>
          )
        })}
      </div>
    </nav>
  )

  if (!session) return null

  const handleSend = () => {
    const question = input.trim()
    if (!question || sending) return
    setInput('')
    void sendQuestion(question)
  }

  const handleSuggestion = (question: string) => {
    if (sending) return
    void sendQuestion(question, { createNew: true })
  }

  const deleteSession = (id: string) => {
    const serverId = sessions.find((item) => item.id === id)?.serverId
    if (serverId) void chatHistoryApi.delete(serverId).catch(() => undefined)
    setSessions((previous) => previous.filter((item) => item.id !== id))
    if (activeId === id) setActiveId(null)
  }

  // 👍/👎 on a stored answer (ADR 0005): feeds the benchmark and the admin monitor.
  const rate = (message: ChatMessage, value: 1 | -1) => {
    if (!message.serverId) return
    const serverId = message.serverId
    setSessions((previous) =>
      previous.map((item) => ({
        ...item,
        messages: item.messages.map((entry) => (entry.id === message.id ? { ...entry, feedback: value } : entry)),
      })),
    )
    void chatHistoryApi.feedback(serverId, value).catch(() => undefined)
  }

  const openCitations = (message: ChatMessage) => {
    setInspectorMessageId(message.id)
    setActiveCitationKey(null)
    if (isWide) setInspectorOpen(true)
    else setDrawerOpen(true)
  }

  const openCitation = (citation: Citation) => {
    setActiveCitationKey(citationKey(citation))
    setSelectedCitation(citation)
  }

  const retry = () => {
    if (!retryState) return
    void sendQuestion(retryState.question, {
      appendUser: false,
      sessionId: retryState.sessionId,
    })
  }

  const markdownComponents = (message: ChatMessage) => ({
    a: ({ href, children }: { href?: string; children?: ReactNode }) => {
      if (href?.startsWith('#citation-')) {
        const index = Number(href.replace('#citation-', ''))
        return (
          <button
            type="button"
            className="citation-marker"
            onClick={() => {
              const citation = message.citations?.find(
                (item) => item.index === index,
              )
              setInspectorMessageId(message.id)
              if (isWide) setInspectorOpen(true)
              else setDrawerOpen(true)
              if (citation) openCitation(citation)
            }}
            title={`Xem trích dẫn ${index}`}
          >
            {children}
          </button>
        )
      }
      return (
        <a href={href} target="_blank" rel="noreferrer">
          {children}
        </a>
      )
    },
  })

  const selectSession = (id: string) => {
    setActiveId(id)
    setSendError(null)
    setRetryState(null)
    setSessionsOpen(false)
  }

  const renderSessions = () =>
    sortedSessions.length > 0 ? (
      sortedSessions.map((item) => (
        <div
          key={item.id}
          className={`chat-session-row${item.id === activeId ? ' chat-session-row--active' : ''}`}
        >
          <button
            type="button"
            className="chat-session"
            onClick={() => selectSession(item.id)}
          >
            <span className="chat-session__body">
              <span className="chat-session__title">
                {item.scope && item.scope !== 'chung' ? (
                  <Tag style={{ marginInlineEnd: 4, fontSize: 10, lineHeight: '16px' }}>{chatScope(item.scope).label}</Tag>
                ) : null}
                {item.title}
              </span>
              <span className="chat-session__meta">
                {questionsIn(item)} câu hỏi · {formatRelative(item.updatedAt)}
                {pendingSessionId === item.id ? ' · đang trả lời…' : ''}
              </span>
            </span>
          </button>
          <Popconfirm
            title="Xóa cuộc trò chuyện?"
            description="Toàn bộ tin nhắn trong cuộc trò chuyện này sẽ bị xóa."
            okText="Xóa"
            cancelText="Hủy"
            onConfirm={() => deleteSession(item.id)}
            disabled={pendingSessionId === item.id}
          >
            <Button
              type="text"
              size="small"
              className="chat-session__delete"
              icon={<DeleteOutlined />}
              aria-label="Xóa cuộc trò chuyện"
              disabled={pendingSessionId === item.id}
            />
          </Popconfirm>
        </div>
      ))
    ) : (
      <div className="chat-sessions__empty">
        <MessageOutlined />
        <span>Chưa có cuộc trò chuyện nào.</span>
      </div>
    )

  return (
    <div className="chat-page">
      <div className={`chat-workspace${showInspector ? ' chat-workspace--inspector' : ''}`}>
        <aside className="chat-sessions">
          {scopeList}
          <Button
            type="primary"
            className="chat-sessions__new"
            icon={<PlusOutlined />}
            onClick={startNewChat}
          >
            Cuộc trò chuyện mới
          </Button>
          <div className="chat-sessions__head">
            <div style={{ fontWeight: 600, fontSize: 13 }}>Lịch sử trò chuyện</div>
            <div className="muted" style={{ fontSize: 11 }}>
              {sessions.length} cuộc
            </div>
          </div>
          <div className="chat-sessions__list">{renderSessions()}</div>
        </aside>

        <section className="chat-thread">
          <div className="chat-thread__head">
            <div style={{ minWidth: 0, flex: 1 }}>
              <h2 className="chat-thread__title">
                {activeSession?.title ?? 'Cuộc trò chuyện mới'}
              </h2>
              <div className="chat-thread__meta">
                <span className={`chat-scope-badge chat-scope-badge--${scope}`}>
                  {SCOPE_ICONS[scope]} {chatScope(scope).label}
                </span>
                {activeStarted && scope !== 'chung'
                  ? ' · Cuộc trò chuyện chỉ tìm trong tab này'
                  : ' · Trích dẫn từ kho tri thức nội bộ'}
              </div>
            </div>
            <Select
              className="chat-scope-compact"
              size="small"
              value={scope}
              onChange={(value: ChatScopeKey) => requestScope(value)}
              aria-label="Phạm vi tài liệu (màn hình hẹp)"
              options={visibleScopes.map((item) => ({ value: item.key, label: item.label }))}
              popupMatchSelectWidth={false}
            />
            <Tooltip title="Lịch sử trò chuyện">
              <Button
                className="chat-history-trigger"
                size="small"
                icon={<HistoryOutlined />}
                onClick={() => setSessionsOpen(true)}
              >
                Lịch sử
              </Button>
            </Tooltip>
            <Tooltip title="Cuộc trò chuyện mới">
              <Button
                className="chat-new-session"
                size="small"
                icon={<PlusOutlined />}
                onClick={startNewChat}
                aria-label="Cuộc trò chuyện mới"
              />
            </Tooltip>
            {latestAnswer && (latestAnswer.citations?.length ?? 0) > 0 ? (
              <Button
                size="small"
                icon={<FileSearchOutlined />}
                onClick={() => openCitations(latestAnswer)}
              >
                Nguồn ({latestAnswer.citations?.length})
              </Button>
            ) : null}
          </div>

          <div className="chat-messages" ref={scrollRef}>
            {messages.length === 0 && !sending ? (
              <div className="chat-empty">
                <div className="chat-empty__icon">
                  <RobotOutlined />
                </div>
                <h2 className="chat-empty__title">Hỏi trợ lý về tri thức nội bộ</h2>
                <p className="chat-empty__desc">
                  Câu trả lời được tổng hợp từ tài liệu đã nạp và luôn kèm trích
                  dẫn để bạn đối chiếu.
                </p>
                <div className="suggestion-grid">
                  {CHAT_SUGGESTIONS.map((suggestion) => (
                    <button
                      key={suggestion.label}
                      type="button"
                      className="suggestion"
                      onClick={() => handleSuggestion(suggestion.question)}
                    >
                      {suggestion.label}
                      <span className="suggestion__source">{suggestion.source}</span>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <>
                {messages.map((message) => (
                  <article
                    key={message.id}
                    className={`chat-message chat-message--${message.role}`}
                  >
                    <div className="chat-message__avatar">
                      {message.role === 'assistant' ? (
                        <RobotOutlined />
                      ) : (
                        initials(session.fullName)
                      )}
                    </div>
                    <div className="chat-message__body">
                      <div className="chat-message__head">
                        <span className="chat-message__name">
                          {message.role === 'assistant'
                            ? 'Trợ lý EAKWP'
                            : session.fullName}
                        </span>
                        <span className="chat-message__time">
                          {dayjs(message.createdAt).format('HH:mm')}
                        </span>
                      </div>
                      {message.role === 'assistant' && isExternalOnly(message.citations) ? (
                        <Alert
                          type="warning"
                          showIcon
                          style={{ marginBottom: 8 }}
                          title="Trả lời từ tài liệu tham khảo bên ngoài — không phải quy định của công ty."
                        />
                      ) : null}
                      {message.role === 'assistant' ? (
                        <div className="chat-answer">
                          <ReactMarkdown
                            remarkPlugins={[remarkGfm]}
                            rehypePlugins={[rehypeSanitize]}
                            components={markdownComponents(message)}
                          >
                            {linkCitationMarkers(message.content)}
                          </ReactMarkdown>
                        </div>
                      ) : (
                        <div className="chat-message__text">{message.content}</div>
                      )}
                      {message.role === 'assistant' ? (
                        <div className="chat-message__foot">
                          {(message.citations?.length ?? 0) > 0 ? (
                            <button
                              type="button"
                              className="chat-source-button"
                              onClick={() => openCitations(message)}
                            >
                              <FileSearchOutlined /> {message.citations?.length}{' '}
                              nguồn trích dẫn
                            </button>
                          ) : (
                            <span>Không có trích dẫn cho câu trả lời này.</span>
                          )}
                          {message.executionTimeMs !== undefined ? (
                            <span>{message.executionTimeMs} ms</span>
                          ) : null}
                          {message.model ? <span className="mono">{message.model}</span> : null}
                          {message.serverId ? (
                            <span className="chat-feedback">
                              {/* ADR 0008: a 👍 answer may become an anonymised test question. */}
                              <Tooltip title="Câu trả lời đúng — có thể được dùng ẩn danh làm câu hỏi kiểm thử">
                                <Button
                                  size="small"
                                  type={message.feedback === 1 ? 'primary' : 'text'}
                                  icon={<LikeOutlined />}
                                  aria-label="Câu trả lời đúng"
                                  onClick={() => rate(message, 1)}
                                />
                              </Tooltip>
                              <Tooltip title="Câu trả lời sai hoặc thiếu">
                                <Button
                                  size="small"
                                  type={message.feedback === -1 ? 'primary' : 'text'}
                                  danger={message.feedback === -1}
                                  icon={<DislikeOutlined />}
                                  aria-label="Câu trả lời sai"
                                  onClick={() => rate(message, -1)}
                                />
                              </Tooltip>
                            </span>
                          ) : null}
                        </div>
                      ) : null}
                      {message.role === 'assistant' ? (
                        <AgentTrace trace={message.agentTrace} />
                      ) : null}
                    </div>
                  </article>
                ))}
                {sending && pendingSessionId === activeId ? (
                  <div className="chat-message chat-message--assistant">
                    <div className="chat-message__avatar">
                      <RobotOutlined />
                    </div>
                    <div className="chat-message__body">
                      <div className="chat-typing">
                        <Spin size="small" /> Đang tra cứu kho tri thức…
                      </div>
                    </div>
                  </div>
                ) : null}
              </>
            )}
          </div>

          <div className="chat-composer">
            {sendError ? (
              <Alert
                type="error"
                showIcon
                title={sendError}
                style={{ marginBottom: 8 }}
                action={
                  retryState ? (
                    <Button
                      size="small"
                      icon={<ReloadOutlined />}
                      onClick={retry}
                      loading={sending}
                    >
                      Thử lại
                    </Button>
                  ) : null
                }
                closable
                onClose={() => {
                  setSendError(null)
                  setRetryState(null)
                }}
              />
            ) : null}
            {suggestedScope ? (
              <div className="chat-scope-suggestion">
                <Button size="small" type="link" onClick={() => switchScope(suggestedScope.key, true)}>
                  Câu hỏi về {DOMAIN_LABELS[suggestedDomain as Domain]}? Hỏi lại trong tab {suggestedScope.label}
                </Button>
              </div>
            ) : null}
            <div className="chat-composer__inner">
              <Input.TextArea
                ref={(instance) => {
                  composerRef.current = instance?.resizableTextArea?.textArea ?? null
                }}
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onPressEnter={(event) => {
                  if (!event.shiftKey) {
                    event.preventDefault()
                    handleSend()
                  }
                }}
                placeholder={chatScope(scope).placeholder}
                autoSize={{ minRows: 1, maxRows: 6 }}
                maxLength={2000}
                aria-label="Câu hỏi cho trợ lý AI"
              />
              <div className="chat-composer__bar">
                <span className="chat-composer__hint">
                  Enter để gửi · Shift + Enter để xuống dòng
                </span>
                <span className="chat-composer__count">{input.length}/2000</span>
                <Button
                  type="primary"
                  size="small"
                  icon={<SendOutlined />}
                  onClick={handleSend}
                  loading={sending}
                  disabled={!input.trim() || sending}
                >
                  Gửi
                </Button>
              </div>
            </div>
            <div className="chat-disclaimer">
              Trợ lý có thể mắc lỗi. Hãy kiểm tra trích dẫn trước khi sử dụng thông
              tin cho quyết định quan trọng.
            </div>
          </div>
        </section>

        {showInspector ? (
          <aside className="inspector chat-inspector">
            <div className="inspector__head">
              <FileSearchOutlined />
              <h2 className="inspector__title">Nguồn trích dẫn</h2>
              <span className="muted text-sm">{citations.length}</span>
              <Button
                type="text"
                size="small"
                icon={<CloseOutlined />}
                style={{ marginLeft: 'auto' }}
                onClick={() => setInspectorOpen(false)}
                aria-label="Đóng nguồn trích dẫn"
              />
            </div>
            {inspectorMessage ? (
              <InspectorBody
                message={inspectorMessage}
                activeCitationKey={activeCitationKey}
                onSelectCitation={openCitation}
              />
            ) : (
              <div className="inspector__body">
                <Empty
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                  description="Nguồn trích dẫn của câu trả lời sẽ hiện ở đây."
                />
              </div>
            )}
            <div className="inspector__foot">
              <Tag
                icon={<SafetyCertificateOutlined />}
                color={isExternalOnly(citations) ? 'orange' : 'green'}
              >
                {isExternalOnly(citations) ? 'Trích từ tài liệu tham khảo bên ngoài' : 'Trích từ kho tri thức công ty'}
              </Tag>
            </div>
          </aside>
        ) : null}
      </div>

      <Drawer
        title="Nguồn trích dẫn"
        placement="right"
        size={360}
        open={!isWide && drawerOpen && citations.length > 0}
        onClose={() => setDrawerOpen(false)}
        styles={{ body: { padding: 0 } }}
      >
        {inspectorMessage ? (
          <InspectorBody
            message={inspectorMessage}
            activeCitationKey={activeCitationKey}
            onSelectCitation={openCitation}
          />
        ) : null}
      </Drawer>

      <Drawer
        title="Lịch sử trò chuyện"
        placement="left"
        size={320}
        open={sessionsOpen}
        onClose={() => setSessionsOpen(false)}
        styles={{ body: { display: 'flex', flexDirection: 'column', gap: 8, padding: 12 } }}
      >
        <Button
          block
          icon={<PlusOutlined />}
          onClick={() => {
            startNewChat()
            setSessionsOpen(false)
          }}
        >
          Cuộc trò chuyện mới
        </Button>
        <div style={{ flex: 1, minHeight: 0, overflow: 'auto' }}>
          {renderSessions()}
        </div>
      </Drawer>

      <CitationModal
        citation={selectedCitation}
        open={selectedCitation !== null}
        onClose={() => setSelectedCitation(null)}
      />
    </div>
  )
}
