-- The relevance score of a cited passage, so a conversation opened again from the
-- history shows the score the answer had. Rows saved before this have none (NULL).
ALTER TABLE chat_citations ADD COLUMN score double precision;
