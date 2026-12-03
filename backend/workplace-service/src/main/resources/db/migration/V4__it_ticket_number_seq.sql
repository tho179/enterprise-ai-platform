-- Ticket codes are IT-<year>-<number>; TicketRepository.nextNumber reads this sequence.
-- The monolith created it (V4__leave_tickets_notifications.sql) but the split into
-- services left it out, so every new IT request failed with "relation does not exist".
-- It continues after the highest number already copied over, so no code is reused.
CREATE SEQUENCE IF NOT EXISTS it_ticket_number_seq START 1;

SELECT setval(
    'it_ticket_number_seq',
    COALESCE((
        SELECT max(split_part(ticket_code, '-', 3)::bigint)
        FROM it_tickets
        WHERE ticket_code ~ '^IT-[0-9]+-[0-9]+$'
    ), 0) + 1,
    false);
