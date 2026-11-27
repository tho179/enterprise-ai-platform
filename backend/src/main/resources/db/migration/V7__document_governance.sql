-- Document governance (docs/engineering/adr/0003-document-governance.md):
--   labels     authority (how binding), domain, sensitivity (which LLM may read it), owner
--   lifecycle  a document is ACTIVE or RETIRED (retired = removed from the AI stores)
--   review     each version is reviewed before it reaches the AI stores

ALTER TABLE documents
    ADD COLUMN authority        varchar(32)  NOT NULL DEFAULT 'noi_bo_bat_buoc',
    ADD COLUMN domain           varchar(32)  NOT NULL DEFAULT 'chung',
    ADD COLUMN sensitivity      varchar(16)  NOT NULL DEFAULT 'noi_bo',
    ADD COLUMN owner_email      varchar(255),
    ADD COLUMN lifecycle_status varchar(16)  NOT NULL DEFAULT 'ACTIVE',
    ADD COLUMN next_review_date date;

ALTER TABLE documents
    ADD CONSTRAINT chk_documents_authority
        CHECK (authority IN ('noi_bo_bat_buoc', 'noi_bo_huong_dan', 'tham_khao_ngoai')),
    ADD CONSTRAINT chk_documents_domain
        CHECK (domain IN ('nhan_su', 'quan_tri', 'cong_nghe_thong_tin', 'kinh_doanh_marketing',
                          'tai_chinh_ke_toan', 'van_hanh', 'phap_che', 'chung')),
    ADD CONSTRAINT chk_documents_sensitivity
        CHECK (sensitivity IN ('mat', 'noi_bo', 'cong_khai')),
    ADD CONSTRAINT chk_documents_lifecycle
        CHECK (lifecycle_status IN ('ACTIVE', 'RETIRED'));

-- Versions already in the AI stores were published before review existed.
ALTER TABLE document_versions
    ADD COLUMN review_status varchar(16) NOT NULL DEFAULT 'APPROVED',
    ADD COLUMN reviewed_by   varchar(255),
    ADD COLUMN reviewed_at   timestamp,
    ADD COLUMN review_note   varchar(1000);

ALTER TABLE document_versions
    ADD CONSTRAINT chk_document_versions_review
        CHECK (review_status IN ('PENDING_REVIEW', 'APPROVED', 'REJECTED'));

CREATE INDEX idx_document_versions_review ON document_versions (review_status);

-- Labels for the documents that exist today, from their title and category.
UPDATE documents SET authority = 'noi_bo_huong_dan' WHERE category = 'Hướng dẫn';
UPDATE documents SET domain = CASE
        WHEN lower(title) LIKE '%an ninh thông tin%' OR category = 'Chính sách IT' THEN 'cong_nghe_thong_tin'
        WHEN lower(title) LIKE '%điều lệ%' OR lower(title) LIKE '%hội đồng quản trị%' THEN 'quan_tri'
        WHEN lower(title) LIKE '%lao động%' OR lower(title) LIKE '%nhân quyền%' OR lower(title) LIKE '%nội quy%' THEN 'nhan_su'
        WHEN lower(title) LIKE '%nhà cung cấp%' OR lower(title) LIKE '%vụ việc%' THEN 'van_hanh'
        ELSE 'chung'
    END;
UPDATE documents SET next_review_date = (created_at + interval '12 months')::date;
