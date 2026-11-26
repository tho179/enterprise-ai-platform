-- Physical foreign keys between the document tables.
--
-- V1 created the tables without them; the services always wrote parents first
-- and deleted children first, so the data is consistent, but nothing in the
-- database enforced it. ON DELETE CASCADE is a safety net: DocumentService.delete
-- still removes tasks, chunks and versions explicitly before the document.
-- users and ai_audit_logs stay unlinked on purpose: the audit log keeps the
-- e-mail of the caller even after the account is deleted.

ALTER TABLE document_versions
    ADD CONSTRAINT fk_versions_document
    FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE;

ALTER TABLE document_chunks
    ADD CONSTRAINT fk_chunks_document
    FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE;

ALTER TABLE document_chunks
    ADD CONSTRAINT fk_chunks_version
    FOREIGN KEY (version_id) REFERENCES document_versions (id) ON DELETE CASCADE;

ALTER TABLE ingestion_tasks
    ADD CONSTRAINT fk_tasks_document
    FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE;

ALTER TABLE ingestion_tasks
    ADD CONSTRAINT fk_tasks_version
    FOREIGN KEY (version_id) REFERENCES document_versions (id) ON DELETE CASCADE;
