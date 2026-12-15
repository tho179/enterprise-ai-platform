-- How often the requester said the problem was still there. work-service reports it next to
-- the number of tickets resolved; the past is counted from the approvals log.
ALTER TABLE it_tickets ADD COLUMN reopen_count integer NOT NULL DEFAULT 0;

UPDATE it_tickets t
SET reopen_count = (SELECT count(*) FROM approvals a
                    WHERE a.request_type = 'IT' AND a.request_id = t.id AND a.decision = 'REOPENED');
