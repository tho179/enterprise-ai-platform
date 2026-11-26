-- Workflow details from the design (chapter 2 scenarios of CN-07..CN-10).

-- Direct manager: a leave request goes to the requester's own manager.
ALTER TABLE users ADD COLUMN manager_id uuid REFERENCES users (id) ON DELETE SET NULL;
CREATE INDEX idx_users_manager ON users (manager_id);

-- Working days beyond the yearly allowance, accepted by the employee as unpaid leave.
ALTER TABLE leave_requests ADD COLUMN unpaid_days double precision NOT NULL DEFAULT 0;
ALTER TABLE leave_requests ADD CONSTRAINT ck_leave_unpaid CHECK (unpaid_days >= 0 AND unpaid_days <= total_days);

-- Decision log of both workflows: who decided what on which request, and when.
-- LEAVE: APPROVED, REJECTED, CANCELLED.
-- IT: ASSIGNED, RECLASSIFIED, RESOLVED, CLOSED, REOPENED.
CREATE TABLE approvals (
    id uuid PRIMARY KEY,
    request_type character varying(8) NOT NULL,
    request_id uuid NOT NULL,
    actor_id uuid NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    decision character varying(16) NOT NULL,
    comment character varying(2000),
    created_at timestamp(6) without time zone NOT NULL,
    CONSTRAINT ck_approval_type CHECK (request_type IN ('LEAVE', 'IT'))
);
CREATE INDEX idx_approvals_request ON approvals (request_type, request_id, created_at);

-- The attached file itself, not only its name.
ALTER TABLE it_tickets ADD COLUMN attachment_path character varying(1024);
ALTER TABLE it_tickets ADD COLUMN attachment_size bigint;
ALTER TABLE it_tickets ADD COLUMN attachment_type character varying(128);
