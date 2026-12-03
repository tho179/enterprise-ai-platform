-- "Quên mật khẩu" on the sign-in page (ADR 0012, amendment 2026-12-03): the person
-- asks, an administrator checks who it is outside the system and gives a temporary
-- password through the existing reset. Only requests for active accounts are kept;
-- the page answers the same either way, so it does not reveal which e-mails exist.
CREATE TABLE password_reset_requests (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    note character varying(500),
    status character varying(16) NOT NULL,
    requested_at timestamp without time zone NOT NULL,
    handled_by character varying(255),
    handled_at timestamp without time zone,
    resolution_note character varying(500),
    CONSTRAINT ck_reset_status CHECK (status IN ('PENDING', 'DONE', 'REJECTED'))
);
CREATE INDEX idx_reset_user_time ON password_reset_requests (user_id, requested_at);
CREATE INDEX idx_reset_pending ON password_reset_requests (requested_at) WHERE status = 'PENDING';
