-- workplace-service: its tables as they stood in the monolith when it was split
-- (ADR 0015). A database copied from the monolith already has them and
-- starts at version 1 (baseline-on-migrate); an empty one is created here.

CREATE TABLE users (
    id uuid NOT NULL,
    created_at timestamp(6) without time zone NOT NULL,
    email character varying(255) NOT NULL,
    full_name character varying(255) NOT NULL,
    password character varying(255) NOT NULL,
    role character varying(255) NOT NULL,
    active boolean,
    manager_id uuid,
    "position" character varying(120),
    department character varying(120),
    phone character varying(30),
    must_change_password boolean DEFAULT false NOT NULL,
    password_changed_at timestamp without time zone,
    updated_at timestamp without time zone
);

CREATE TABLE approvals (
    id uuid NOT NULL,
    request_type character varying(8) NOT NULL,
    request_id uuid NOT NULL,
    actor_id uuid NOT NULL,
    decision character varying(16) NOT NULL,
    comment character varying(2000),
    created_at timestamp(6) without time zone NOT NULL,
    CONSTRAINT ck_approval_type CHECK (((request_type)::text = ANY ((ARRAY['LEAVE'::character varying, 'IT'::character varying])::text[])))
);

CREATE TABLE it_tickets (
    id uuid NOT NULL,
    ticket_code character varying(32) NOT NULL,
    requester_id uuid NOT NULL,
    assignee_id uuid,
    title character varying(300) NOT NULL,
    description character varying(5000) NOT NULL,
    attachment_name character varying(255),
    category character varying(16) NOT NULL,
    priority character varying(16) NOT NULL,
    ai_category character varying(16),
    ai_priority character varying(16),
    ai_confidence double precision,
    status character varying(16) NOT NULL,
    resolution_note character varying(5000),
    created_at timestamp(6) without time zone NOT NULL,
    assigned_at timestamp(6) without time zone,
    resolved_at timestamp(6) without time zone,
    closed_at timestamp(6) without time zone,
    attachment_path character varying(1024),
    attachment_size bigint,
    attachment_type character varying(128),
    version bigint DEFAULT 0 NOT NULL,
    CONSTRAINT ck_ticket_priority CHECK (((priority)::text = ANY ((ARRAY['LOW'::character varying, 'MEDIUM'::character varying, 'HIGH'::character varying, 'URGENT'::character varying])::text[]))),
    CONSTRAINT ck_ticket_status CHECK (((status)::text = ANY ((ARRAY['OPEN'::character varying, 'IN_PROGRESS'::character varying, 'RESOLVED'::character varying, 'CLOSED'::character varying, 'REOPENED'::character varying])::text[])))
);

CREATE TABLE leave_requests (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    total_days double precision NOT NULL,
    reason character varying(1000) NOT NULL,
    status character varying(16) NOT NULL,
    approver_id uuid,
    decision_comment character varying(1000),
    decided_at timestamp(6) without time zone,
    created_at timestamp(6) without time zone NOT NULL,
    unpaid_days double precision DEFAULT 0 NOT NULL,
    version bigint DEFAULT 0 NOT NULL,
    CONSTRAINT ck_leave_dates CHECK ((end_date >= start_date)),
    CONSTRAINT ck_leave_days CHECK ((total_days > (0)::double precision)),
    CONSTRAINT ck_leave_status CHECK (((status)::text = ANY ((ARRAY['PENDING'::character varying, 'APPROVED'::character varying, 'REJECTED'::character varying, 'CANCELLED'::character varying])::text[]))),
    CONSTRAINT ck_leave_unpaid CHECK (((unpaid_days >= (0)::double precision) AND (unpaid_days <= total_days)))
);

CREATE TABLE notifications (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    title character varying(255) NOT NULL,
    body character varying(1000) NOT NULL,
    href character varying(255),
    is_read boolean DEFAULT false NOT NULL,
    created_at timestamp(6) without time zone NOT NULL
);

ALTER TABLE ONLY approvals
    ADD CONSTRAINT approvals_pkey PRIMARY KEY (id);

ALTER TABLE ONLY it_tickets
    ADD CONSTRAINT it_tickets_pkey PRIMARY KEY (id);

ALTER TABLE ONLY it_tickets
    ADD CONSTRAINT it_tickets_ticket_code_key UNIQUE (ticket_code);

ALTER TABLE ONLY leave_requests
    ADD CONSTRAINT leave_requests_pkey PRIMARY KEY (id);

ALTER TABLE ONLY notifications
    ADD CONSTRAINT notifications_pkey PRIMARY KEY (id);

ALTER TABLE ONLY users
    ADD CONSTRAINT uk6dotkott2kjsp8vw4d0m25fb7 UNIQUE (email);

ALTER TABLE ONLY users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);

ALTER TABLE ONLY approvals
    ADD CONSTRAINT approvals_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES users(id) ON DELETE RESTRICT;

ALTER TABLE ONLY it_tickets
    ADD CONSTRAINT it_tickets_assignee_id_fkey FOREIGN KEY (assignee_id) REFERENCES users(id) ON DELETE RESTRICT;

ALTER TABLE ONLY it_tickets
    ADD CONSTRAINT it_tickets_requester_id_fkey FOREIGN KEY (requester_id) REFERENCES users(id) ON DELETE RESTRICT;

ALTER TABLE ONLY leave_requests
    ADD CONSTRAINT leave_requests_approver_id_fkey FOREIGN KEY (approver_id) REFERENCES users(id) ON DELETE RESTRICT;

ALTER TABLE ONLY leave_requests
    ADD CONSTRAINT leave_requests_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT;

ALTER TABLE ONLY notifications
    ADD CONSTRAINT notifications_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;

ALTER TABLE ONLY users
    ADD CONSTRAINT users_manager_id_fkey FOREIGN KEY (manager_id) REFERENCES users(id) ON DELETE SET NULL;

CREATE INDEX idx_approvals_request ON approvals USING btree (request_type, request_id, created_at);

CREATE INDEX idx_leave_status ON leave_requests USING btree (status, created_at);

CREATE INDEX idx_leave_user ON leave_requests USING btree (user_id, start_date);

CREATE INDEX idx_notification_user ON notifications USING btree (user_id, created_at DESC);

CREATE INDEX idx_ticket_queue ON it_tickets USING btree (status, priority, created_at);

CREATE INDEX idx_ticket_requester ON it_tickets USING btree (requester_id, created_at);

CREATE INDEX idx_users_manager ON users USING btree (manager_id);
