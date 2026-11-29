-- Events this service sends (transactional outbox) and has handled (inbox),
-- platform-common messaging (ADR 0015).
CREATE TABLE outbox_events (
    id uuid PRIMARY KEY,
    event_type character varying(100) NOT NULL,
    envelope text NOT NULL,
    created_at timestamp without time zone NOT NULL,
    published_at timestamp without time zone,
    attempts integer NOT NULL DEFAULT 0
);
CREATE INDEX idx_outbox_pending ON outbox_events (created_at) WHERE published_at IS NULL;

CREATE TABLE processed_events (
    event_id uuid PRIMARY KEY,
    event_type character varying(100) NOT NULL,
    processed_at timestamp without time zone NOT NULL
);
