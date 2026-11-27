-- Chat history (ADR 0005): what was asked, what the assistant answered, and the
-- exact passages it cited, kept so an answer can be re-read and traced later.
-- The snippet and document version are stored with each citation: the cited
-- document may later get a new version or be retired.

CREATE TABLE chat_sessions (
    id          uuid PRIMARY KEY,
    user_email  varchar(255) NOT NULL,
    title       varchar(200) NOT NULL,
    created_at  timestamp    NOT NULL,
    updated_at  timestamp    NOT NULL
);
CREATE INDEX idx_chat_sessions_user ON chat_sessions (user_email, updated_at DESC);

CREATE TABLE chat_messages (
    id              uuid PRIMARY KEY,
    session_id      uuid         NOT NULL REFERENCES chat_sessions (id) ON DELETE CASCADE,
    question        varchar(2000) NOT NULL,
    answer          text         NOT NULL,
    status          varchar(16)  NOT NULL,
    model_used      varchar(128),
    verified        boolean,
    latency_ms      bigint       NOT NULL,
    guardrail_flags varchar(500),
    feedback        smallint,
    feedback_note   varchar(1000),
    created_at      timestamp    NOT NULL,
    CONSTRAINT chk_chat_messages_status CHECK (status IN ('ANSWERED', 'REFUSED')),
    CONSTRAINT chk_chat_messages_feedback CHECK (feedback IS NULL OR feedback IN (-1, 1))
);
CREATE INDEX idx_chat_messages_session ON chat_messages (session_id, created_at);
CREATE INDEX idx_chat_messages_created ON chat_messages (created_at);

CREATE TABLE chat_citations (
    id                  uuid PRIMARY KEY,
    message_id          uuid          NOT NULL REFERENCES chat_messages (id) ON DELETE CASCADE,
    citation_index      int           NOT NULL,
    chunk_id            varchar(255)  NOT NULL,
    document_id         varchar(64),
    document_version_id varchar(64),
    title               varchar(255),
    pages               varchar(64),
    section_path        varchar(1000),
    snippet             text          NOT NULL,
    source_type         varchar(16),
    source_uri          varchar(1024),
    authority           varchar(32)
);
CREATE INDEX idx_chat_citations_message ON chat_citations (message_id);
CREATE INDEX idx_chat_citations_document ON chat_citations (document_id);

-- Prompt-injection and LLM-policy flags of each AI call, for the admin monitor.
ALTER TABLE ai_audit_logs ADD COLUMN guardrail_flags varchar(500);
