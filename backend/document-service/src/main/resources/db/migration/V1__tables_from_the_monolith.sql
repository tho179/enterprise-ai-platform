-- document-service: its tables as they stood in the monolith when it was split
-- (ADR 0015). A database copied from the monolith already has them and
-- starts at version 1 (baseline-on-migrate); an empty one is created here.

CREATE TABLE documents (
    id uuid NOT NULL,
    category character varying(64) NOT NULL,
    created_at timestamp(6) without time zone NOT NULL,
    created_by character varying(255) NOT NULL,
    document_code character varying(64) NOT NULL,
    title character varying(255) NOT NULL,
    updated_at timestamp(6) without time zone NOT NULL,
    allowed_roles character varying(255) DEFAULT '*'::character varying NOT NULL,
    authority character varying(32) DEFAULT 'noi_bo_bat_buoc'::character varying NOT NULL,
    domain character varying(32) DEFAULT 'chung'::character varying NOT NULL,
    sensitivity character varying(16) DEFAULT 'noi_bo'::character varying NOT NULL,
    owner_email character varying(255),
    lifecycle_status character varying(16) DEFAULT 'ACTIVE'::character varying NOT NULL,
    next_review_date date,
    CONSTRAINT chk_documents_authority CHECK (((authority)::text = ANY ((ARRAY['noi_bo_bat_buoc'::character varying, 'noi_bo_huong_dan'::character varying, 'tham_khao_ngoai'::character varying])::text[]))),
    CONSTRAINT chk_documents_domain CHECK (((domain)::text = ANY ((ARRAY['nhan_su'::character varying, 'quan_tri'::character varying, 'cong_nghe_thong_tin'::character varying, 'kinh_doanh_marketing'::character varying, 'tai_chinh_ke_toan'::character varying, 'van_hanh'::character varying, 'phap_che'::character varying, 'chung'::character varying])::text[]))),
    CONSTRAINT chk_documents_lifecycle CHECK (((lifecycle_status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'RETIRED'::character varying])::text[]))),
    CONSTRAINT chk_documents_sensitivity CHECK (((sensitivity)::text = ANY ((ARRAY['mat'::character varying, 'noi_bo'::character varying, 'cong_khai'::character varying])::text[])))
);

CREATE TABLE document_versions (
    id uuid NOT NULL,
    chunk_count integer NOT NULL,
    created_at timestamp(6) without time zone NOT NULL,
    created_by character varying(255) NOT NULL,
    is_current boolean NOT NULL,
    document_id uuid NOT NULL,
    error_message character varying(2000),
    file_hash character varying(64) NOT NULL,
    file_name character varying(255) NOT NULL,
    page_count integer NOT NULL,
    status character varying(32) NOT NULL,
    storage_path character varying(1024) NOT NULL,
    version_number integer NOT NULL,
    review_status character varying(16) DEFAULT 'APPROVED'::character varying NOT NULL,
    reviewed_by character varying(255),
    reviewed_at timestamp without time zone,
    review_note character varying(1000),
    CONSTRAINT chk_document_versions_review CHECK (((review_status)::text = ANY ((ARRAY['PENDING_REVIEW'::character varying, 'APPROVED'::character varying, 'REJECTED'::character varying])::text[])))
);

CREATE TABLE document_chunks (
    id uuid NOT NULL,
    chunk_id character varying(128) NOT NULL,
    chunk_index integer NOT NULL,
    content text NOT NULL,
    document_id uuid NOT NULL,
    heading_level integer NOT NULL,
    page_end integer NOT NULL,
    page_start integer NOT NULL,
    section_path character varying(512) NOT NULL,
    vector_id character varying(128) NOT NULL,
    version_id uuid NOT NULL,
    highlight_json text
);

CREATE TABLE ingestion_tasks (
    id character varying(64) NOT NULL,
    chunk_count integer NOT NULL,
    document_id uuid NOT NULL,
    message character varying(2000),
    status character varying(32) NOT NULL,
    step integer NOT NULL,
    updated_at timestamp(6) without time zone NOT NULL,
    version_id uuid NOT NULL,
    kind character varying(16) DEFAULT 'PROCESS'::character varying NOT NULL
);

ALTER TABLE ONLY document_chunks
    ADD CONSTRAINT document_chunks_pkey PRIMARY KEY (id);

ALTER TABLE ONLY document_versions
    ADD CONSTRAINT document_versions_pkey PRIMARY KEY (id);

ALTER TABLE ONLY documents
    ADD CONSTRAINT documents_pkey PRIMARY KEY (id);

ALTER TABLE ONLY ingestion_tasks
    ADD CONSTRAINT ingestion_tasks_pkey PRIMARY KEY (id);

ALTER TABLE ONLY documents
    ADD CONSTRAINT uk_documents_code UNIQUE (document_code);

ALTER TABLE ONLY document_chunks
    ADD CONSTRAINT ukij984dg41rekmyjy849kt6jge UNIQUE (chunk_id);

ALTER TABLE ONLY document_chunks
    ADD CONSTRAINT fk_chunks_document FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE;

ALTER TABLE ONLY document_chunks
    ADD CONSTRAINT fk_chunks_version FOREIGN KEY (version_id) REFERENCES document_versions(id) ON DELETE CASCADE;

ALTER TABLE ONLY ingestion_tasks
    ADD CONSTRAINT fk_tasks_document FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE;

ALTER TABLE ONLY ingestion_tasks
    ADD CONSTRAINT fk_tasks_version FOREIGN KEY (version_id) REFERENCES document_versions(id) ON DELETE CASCADE;

ALTER TABLE ONLY document_versions
    ADD CONSTRAINT fk_versions_document FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE;

CREATE INDEX idx_chunks_document ON document_chunks USING btree (document_id);

CREATE INDEX idx_chunks_version ON document_chunks USING btree (version_id);

CREATE INDEX idx_document_versions_review ON document_versions USING btree (review_status);

CREATE INDEX idx_tasks_document ON ingestion_tasks USING btree (document_id);

CREATE INDEX idx_tasks_status ON ingestion_tasks USING btree (status);

CREATE INDEX idx_versions_current ON document_versions USING btree (document_id, is_current);

CREATE INDEX idx_versions_document ON document_versions USING btree (document_id);
