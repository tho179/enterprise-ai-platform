-- Business workflows: leave requests (CN-07, CN-08), IT tickets (CN-09, CN-10)
-- and the in-app notifications both of them raise.
--
-- Users are referenced with ON DELETE RESTRICT: an account is locked, never
-- deleted (UserService), so the history of requests keeps its people.

CREATE TABLE leave_requests (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    start_date date NOT NULL,
    end_date date NOT NULL,
    total_days double precision NOT NULL,
    reason character varying(1000) NOT NULL,
    status character varying(16) NOT NULL,
    approver_id uuid REFERENCES users (id) ON DELETE RESTRICT,
    decision_comment character varying(1000),
    decided_at timestamp(6) without time zone,
    created_at timestamp(6) without time zone NOT NULL,
    CONSTRAINT ck_leave_dates CHECK (end_date >= start_date),
    CONSTRAINT ck_leave_days CHECK (total_days > 0),
    CONSTRAINT ck_leave_status CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'CANCELLED'))
);

CREATE INDEX idx_leave_user ON leave_requests (user_id, start_date);
CREATE INDEX idx_leave_status ON leave_requests (status, created_at);

-- Ticket codes are IT-<year>-<number>; the number comes from this sequence.
CREATE SEQUENCE it_ticket_number_seq START 1;

CREATE TABLE it_tickets (
    id uuid PRIMARY KEY,
    ticket_code character varying(32) NOT NULL UNIQUE,
    requester_id uuid NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    assignee_id uuid REFERENCES users (id) ON DELETE RESTRICT,
    title character varying(300) NOT NULL,
    description character varying(5000) NOT NULL,
    attachment_name character varying(255),
    category character varying(16) NOT NULL,
    priority character varying(16) NOT NULL,
    -- What the AI proposed, kept apart from what the employee finally chose.
    ai_category character varying(16),
    ai_priority character varying(16),
    ai_confidence double precision,
    status character varying(16) NOT NULL,
    resolution_note character varying(5000),
    created_at timestamp(6) without time zone NOT NULL,
    assigned_at timestamp(6) without time zone,
    resolved_at timestamp(6) without time zone,
    closed_at timestamp(6) without time zone,
    CONSTRAINT ck_ticket_status CHECK (status IN ('OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED', 'REOPENED')),
    CONSTRAINT ck_ticket_priority CHECK (priority IN ('LOW', 'MEDIUM', 'HIGH', 'URGENT'))
);

CREATE INDEX idx_ticket_requester ON it_tickets (requester_id, created_at);
CREATE INDEX idx_ticket_queue ON it_tickets (status, priority, created_at);

CREATE TABLE notifications (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    title character varying(255) NOT NULL,
    body character varying(1000) NOT NULL,
    href character varying(255),
    is_read boolean NOT NULL DEFAULT false,
    created_at timestamp(6) without time zone NOT NULL
);

CREATE INDEX idx_notification_user ON notifications (user_id, created_at DESC);
