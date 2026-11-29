-- assistant-service: its tables as they stood in the monolith when it was split
-- (ADR 0015). A database copied from the monolith already has them and
-- starts at version 1 (baseline-on-migrate); an empty one is created here.

CREATE TABLE ai_audit_logs (
    id uuid NOT NULL,
    user_email character varying(255) NOT NULL,
    user_role character varying(64) NOT NULL,
    action character varying(32) NOT NULL,
    query_text character varying(2000) NOT NULL,
    document_id character varying(64),
    status character varying(32) NOT NULL,
    model_used character varying(128),
    result_count integer NOT NULL,
    latency_ms bigint NOT NULL,
    created_at timestamp(6) without time zone NOT NULL,
    guardrail_flags character varying(500)
);

CREATE TABLE chat_sessions (
    id uuid NOT NULL,
    user_email character varying(255) NOT NULL,
    title character varying(200) NOT NULL,
    created_at timestamp without time zone NOT NULL,
    updated_at timestamp without time zone NOT NULL,
    scope character varying(32) DEFAULT 'chung'::character varying NOT NULL
);

CREATE TABLE chat_messages (
    id uuid NOT NULL,
    session_id uuid NOT NULL,
    question character varying(2000) NOT NULL,
    answer text NOT NULL,
    status character varying(16) NOT NULL,
    model_used character varying(128),
    verified boolean,
    latency_ms bigint NOT NULL,
    guardrail_flags character varying(500),
    feedback smallint,
    feedback_note character varying(1000),
    created_at timestamp without time zone NOT NULL,
    CONSTRAINT chk_chat_messages_feedback CHECK (((feedback IS NULL) OR (feedback = ANY (ARRAY['-1'::integer, 1])))),
    CONSTRAINT chk_chat_messages_status CHECK (((status)::text = ANY ((ARRAY['ANSWERED'::character varying, 'REFUSED'::character varying])::text[])))
);

CREATE TABLE chat_citations (
    id uuid NOT NULL,
    message_id uuid NOT NULL,
    citation_index integer NOT NULL,
    chunk_id character varying(255) NOT NULL,
    document_id character varying(64),
    document_version_id character varying(64),
    title character varying(255),
    pages character varying(64),
    section_path character varying(1000),
    snippet text NOT NULL,
    source_type character varying(16),
    source_uri character varying(1024),
    authority character varying(32)
);

CREATE TABLE qa_suggestions (
    id uuid NOT NULL,
    message_id uuid NOT NULL,
    question character varying(2000) NOT NULL,
    answer text NOT NULL,
    chunk_ids character varying(2000) NOT NULL,
    document_titles character varying(2000),
    status character varying(16) DEFAULT 'PENDING'::character varying NOT NULL,
    created_at timestamp without time zone NOT NULL,
    reviewed_by character varying(255),
    reviewed_at timestamp without time zone,
    review_note character varying(1000),
    CONSTRAINT chk_qa_suggestions_status CHECK (((status)::text = ANY ((ARRAY['PENDING'::character varying, 'ACCEPTED'::character varying, 'REJECTED'::character varying])::text[])))
);

ALTER TABLE ONLY ai_audit_logs
    ADD CONSTRAINT ai_audit_logs_pkey PRIMARY KEY (id);

ALTER TABLE ONLY chat_citations
    ADD CONSTRAINT chat_citations_pkey PRIMARY KEY (id);

ALTER TABLE ONLY chat_messages
    ADD CONSTRAINT chat_messages_pkey PRIMARY KEY (id);

ALTER TABLE ONLY chat_sessions
    ADD CONSTRAINT chat_sessions_pkey PRIMARY KEY (id);

ALTER TABLE ONLY qa_suggestions
    ADD CONSTRAINT qa_suggestions_message_id_key UNIQUE (message_id);

ALTER TABLE ONLY qa_suggestions
    ADD CONSTRAINT qa_suggestions_pkey PRIMARY KEY (id);

ALTER TABLE ONLY chat_citations
    ADD CONSTRAINT chat_citations_message_id_fkey FOREIGN KEY (message_id) REFERENCES chat_messages(id) ON DELETE CASCADE;

ALTER TABLE ONLY chat_messages
    ADD CONSTRAINT chat_messages_session_id_fkey FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE;

ALTER TABLE ONLY qa_suggestions
    ADD CONSTRAINT qa_suggestions_message_id_fkey FOREIGN KEY (message_id) REFERENCES chat_messages(id) ON DELETE CASCADE;

CREATE INDEX idx_ai_audit_created ON ai_audit_logs USING btree (created_at DESC);

CREATE INDEX idx_chat_citations_document ON chat_citations USING btree (document_id);

CREATE INDEX idx_chat_citations_message ON chat_citations USING btree (message_id);

CREATE INDEX idx_chat_messages_created ON chat_messages USING btree (created_at);

CREATE INDEX idx_chat_messages_session ON chat_messages USING btree (session_id, created_at);

CREATE INDEX idx_chat_sessions_user ON chat_sessions USING btree (user_email, updated_at DESC);

CREATE INDEX idx_qa_suggestions_status ON qa_suggestions USING btree (status, created_at DESC);
