-- Who uploaded a version, by account id. created_by keeps the display name; two
-- people can share a name, so the self-review check and the "your version was
-- reviewed" notice use the id. Versions from before this column keep it empty.
ALTER TABLE document_versions ADD COLUMN created_by_id uuid;
