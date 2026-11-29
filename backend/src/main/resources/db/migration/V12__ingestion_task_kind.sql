-- Which job a task runs (PROCESS, REINDEX, PUBLISH), so a task left PROCESSING
-- by a restart can be run again (IngestionQueue).
ALTER TABLE ingestion_tasks
    ADD COLUMN kind character varying(16) NOT NULL DEFAULT 'PROCESS';

CREATE INDEX idx_tasks_status ON ingestion_tasks (status);
