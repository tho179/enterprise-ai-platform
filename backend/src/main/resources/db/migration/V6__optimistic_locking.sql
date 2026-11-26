-- Optimistic locking for the two workflows.
--
-- Two managers approving the same leave request, or two IT staff taking the same
-- ticket, used to both succeed: the second write replaced the first decision and
-- the approvals log got two entries. With a version column the second write
-- matches no row, its transaction rolls back and the API answers 409.

ALTER TABLE leave_requests ADD COLUMN version bigint NOT NULL DEFAULT 0;
ALTER TABLE it_tickets ADD COLUMN version bigint NOT NULL DEFAULT 0;
