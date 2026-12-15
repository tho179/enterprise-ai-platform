-- The account copy now says which department a person is in and who leads it
-- (user.upserted, identity-service V4); both are filled by the reload at startup.
ALTER TABLE user_directory ADD COLUMN department_id uuid;
ALTER TABLE user_directory ADD COLUMN department_head_id uuid;
UPDATE user_directory SET active = true WHERE active IS NULL;

CREATE INDEX idx_directory_department ON user_directory (department_id);
CREATE INDEX idx_directory_head ON user_directory (department_head_id);

-- Lists and reports now filter and page in the database.
CREATE INDEX idx_leave_start ON leave_requests (start_date);
CREATE INDEX idx_ticket_created ON it_tickets (created_at);
CREATE INDEX idx_ticket_assignee ON it_tickets (assignee_id, status);
