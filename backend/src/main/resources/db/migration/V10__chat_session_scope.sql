-- Each conversation belongs to one chat tab (ADR 0009): its follow-up questions
-- are searched in the same scope, and reopening it restores the tab.
ALTER TABLE chat_sessions ADD COLUMN scope varchar(32) NOT NULL DEFAULT 'chung';
