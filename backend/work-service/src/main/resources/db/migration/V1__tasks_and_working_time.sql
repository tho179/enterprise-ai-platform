-- work-service: work assigned to people and the time they spend on it (ADR 0018).

-- A copy of the accounts, kept by platform-directory's UserDirectorySync; no passwords.
-- Events may bring an employee before their manager: no foreign key inside the copy.
CREATE TABLE user_directory (
    id uuid PRIMARY KEY,
    full_name character varying(255) NOT NULL,
    email character varying(255) NOT NULL UNIQUE,
    role character varying(255) NOT NULL,
    active boolean,
    created_at timestamp without time zone NOT NULL,
    manager_id uuid,
    "position" character varying(120),
    department character varying(120),
    department_id uuid,
    department_head_id uuid,
    phone character varying(30),
    must_change_password boolean DEFAULT false NOT NULL,
    password_changed_at timestamp without time zone,
    updated_at timestamp without time zone
);
CREATE INDEX idx_directory_manager ON user_directory (manager_id);
CREATE INDEX idx_directory_department ON user_directory (department_id);
CREATE INDEX idx_directory_head ON user_directory (department_head_id);

-- Copies of what workplace-service owns (WorkplaceFeed): the days nobody has to work,
-- the days a person is on approved leave, and the IT tickets a person handles.
CREATE TABLE public_holidays (
    day date PRIMARY KEY,
    name character varying(120) NOT NULL
);

CREATE TABLE approved_leaves (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL
);
CREATE INDEX idx_approved_leaves_user ON approved_leaves (user_id, start_date);

CREATE TABLE handled_tickets (
    id uuid PRIMARY KEY,
    ticket_code character varying(32) NOT NULL,
    title character varying(300) NOT NULL,
    priority character varying(16) NOT NULL,
    status character varying(16) NOT NULL,
    assignee_id uuid NOT NULL,
    created_at timestamp without time zone NOT NULL,
    assigned_at timestamp without time zone,
    resolved_at timestamp without time zone,
    reopen_count integer NOT NULL
);
CREATE INDEX idx_handled_tickets_assignee ON handled_tickets (assignee_id, resolved_at);

CREATE TABLE work_tasks (
    id uuid PRIMARY KEY,
    version bigint NOT NULL,
    title character varying(200) NOT NULL,
    description character varying(4000),
    creator_id uuid NOT NULL REFERENCES user_directory (id),
    assignee_id uuid NOT NULL REFERENCES user_directory (id),
    priority character varying(16) NOT NULL CHECK (priority IN ('LOW', 'MEDIUM', 'HIGH', 'URGENT')),
    status character varying(16) NOT NULL
        CHECK (status IN ('TODO', 'IN_PROGRESS', 'SUBMITTED', 'DONE', 'CANCELLED')),
    start_date date NOT NULL,
    due_date date NOT NULL,
    estimated_hours double precision NOT NULL CHECK (estimated_hours > 0),
    progress integer NOT NULL CHECK (progress BETWEEN 0 AND 100),
    result_note character varying(2000),
    submitted_at timestamp without time zone,
    completed_at timestamp without time zone,
    created_at timestamp without time zone NOT NULL,
    CHECK (due_date >= start_date)
);
CREATE INDEX idx_tasks_assignee ON work_tasks (assignee_id, due_date);
CREATE INDEX idx_tasks_status ON work_tasks (status, due_date);

-- What happened to a task, oldest first: the employee's progress notes and the manager's decisions.
CREATE TABLE task_updates (
    id uuid PRIMARY KEY,
    task_id uuid NOT NULL REFERENCES work_tasks (id) ON DELETE CASCADE,
    actor_id uuid NOT NULL REFERENCES user_directory (id),
    action character varying(16) NOT NULL,
    progress integer NOT NULL,
    note character varying(2000),
    created_at timestamp without time zone NOT NULL
);
CREATE INDEX idx_task_updates_task ON task_updates (task_id, created_at);

CREATE TABLE time_entries (
    id uuid PRIMARY KEY,
    version bigint NOT NULL,
    user_id uuid NOT NULL REFERENCES user_directory (id),
    work_date date NOT NULL,
    -- At most 12 hours a day with overtime (Labour Code 2019, Article 107); the sum per day is checked in TimeService.
    hours double precision NOT NULL CHECK (hours > 0 AND hours <= 12),
    activity character varying(16) NOT NULL CHECK (activity IN ('TASK', 'TICKET', 'MEETING', 'TRAINING', 'OTHER')),
    task_id uuid REFERENCES work_tasks (id),
    ticket_id uuid REFERENCES handled_tickets (id),
    note character varying(500),
    status character varying(16) NOT NULL CHECK (status IN ('PENDING', 'CONFIRMED', 'REJECTED')),
    reviewer_id uuid REFERENCES user_directory (id),
    review_note character varying(500),
    reviewed_at timestamp without time zone,
    created_at timestamp without time zone NOT NULL,
    CHECK ((activity = 'TASK') = (task_id IS NOT NULL)),
    CHECK ((activity = 'TICKET') = (ticket_id IS NOT NULL))
);
CREATE INDEX idx_time_user ON time_entries (user_id, work_date);
CREATE INDEX idx_time_status ON time_entries (status, work_date);
CREATE INDEX idx_time_task ON time_entries (task_id);

-- Events this service sends (transactional outbox) and has handled (inbox), platform-common messaging.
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
