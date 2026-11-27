-- Feedback loop (ADR 0008): an answer rated 👍 becomes a suggestion that a
-- reviewer may accept as a regression question (gold = the passages it cited).
-- Nothing here reaches the knowledge base: documents remain the only source.
-- Question and answer are copied with personal data masked; deleting the
-- conversation deletes the suggestion (cascade), as Law 91/2025 requires.

CREATE TABLE qa_suggestions (
    id              uuid PRIMARY KEY,
    message_id      uuid          NOT NULL UNIQUE REFERENCES chat_messages (id) ON DELETE CASCADE,
    question        varchar(2000) NOT NULL,
    answer          text          NOT NULL,
    chunk_ids       varchar(2000) NOT NULL,
    document_titles varchar(2000),
    status          varchar(16)   NOT NULL DEFAULT 'PENDING',
    created_at      timestamp     NOT NULL,
    reviewed_by     varchar(255),
    reviewed_at     timestamp,
    review_note     varchar(1000),
    CONSTRAINT chk_qa_suggestions_status CHECK (status IN ('PENDING', 'ACCEPTED', 'REJECTED'))
);
CREATE INDEX idx_qa_suggestions_status ON qa_suggestions (status, created_at DESC);
