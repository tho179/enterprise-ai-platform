-- What an uploaded version turned out to be (ADR 0021): measured by the AI
-- service when the upload is processed, decided by a person before approval.
-- Versions from before this migration keep every column empty and work as before.
ALTER TABLE document_versions
    ADD COLUMN comparison text,
    ADD COLUMN comparison_verdict character varying(16),
    ADD COLUMN compared_at timestamp(6) without time zone,
    ADD COLUMN relation character varying(16),
    -- A document of the knowledge base. Text and no foreign key: documents loaded
    -- from the PDF and web sources exist only there.
    ADD COLUMN relation_target character varying(64),
    ADD COLUMN relation_target_title character varying(255),
    ADD COLUMN relation_by character varying(255),
    ADD COLUMN relation_at timestamp(6) without time zone,
    ADD CONSTRAINT chk_document_versions_relation
        CHECK (relation IN ('NEW', 'DUPLICATE', 'NEW_VERSION', 'OLD_VERSION', 'AMENDS')),
    ADD CONSTRAINT chk_document_versions_relation_target
        CHECK (relation IS NULL OR relation = 'NEW' OR relation_target IS NOT NULL);

CREATE INDEX idx_versions_relation_target ON document_versions USING btree (relation_target);
CREATE INDEX idx_versions_file_hash ON document_versions USING btree (file_hash);
