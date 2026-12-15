// =====================================================================
// 03_merge_and_resolve.cypher - Gộp KB1 + KB2 -> KB và xử lý các vấn đề
// phát sinh khi tích hợp nhiều nguồn:
//   (1) trùng lặp tài liệu       -> DUPLICATE_OF
//   (2) cùng thực thể, khác tên  -> SAME_AS / POSSIBLY_SAME_AS (hợp nhất mờ)
//   (3) nhiều phiên bản một văn bản -> NEW_VERSION_OF (chuỗi văn bản)
//   (4) dữ kiện mâu thuẫn        -> Claim + CONFLICTS_WITH
//   (5) độ tin cậy quan hệ        -> RELATES_TO.weight / confidence
// Tệp này chứa phần gộp KB và các truy vấn dọn dẹp (CLEAR_*) chạy trước mỗi
// lần suy diễn. Bản thân suy diễn (ngưỡng, luật ưu tiên) nằm ở 09_inference.cypher.
// =====================================================================

// :name MERGE_KBS
MERGE (target:KnowledgeBase {kb_id: $target})
  ON CREATE SET target.name = $target_name, target.created_at = datetime()
SET target.updated_at = datetime()
WITH target
UNWIND $sources AS sid
MATCH (src:KnowledgeBase {kb_id: sid})
MERGE (src)-[:MERGED_INTO]->(target)
WITH DISTINCT target
MATCH (src:KnowledgeBase)-[:HAS_DOCUMENT]->(d:Document)
WHERE src.kb_id IN $sources
MERGE (target)-[:HAS_DOCUMENT]->(d)
RETURN count(DISTINCT d) AS documents;

// ---------------------------------------------------------------------
// (5) Trọng số quan hệ đồng xuất hiện: weight = số chunk nhắc cả hai,
// confidence = Jaccard(chunk(a), chunk(b)). Tính lại toàn bộ nên idempotent.
// :name RECOMPUTE_RELATION_WEIGHTS
MATCH (a:Entity)-[r:RELATES_TO]-(b:Entity)
WHERE a.entity_id < b.entity_id
WITH a, b, r,
     COUNT { (a)<-[:MENTIONS]-(:Chunk)-[:MENTIONS]->(b) } AS together,
     COUNT { (a)<-[:MENTIONS]-(:Chunk) } AS na,
     COUNT { (b)<-[:MENTIONS]-(:Chunk) } AS nb
SET r.weight = together,
    r.confidence = CASE WHEN na + nb - together <= 0 THEN 0.0
                        ELSE round(toFloat(together) / (na + nb - together), 4) END
RETURN count(r) AS relationships, round(avg(r.confidence), 4) AS avg_confidence;

// :name DELETE_STALE_RELATIONS
MATCH (:Entity)-[r:RELATES_TO]-(:Entity)
WHERE r.weight = 0
DELETE r
RETURN count(r) AS deleted;

// :name CLEAR_ENTITY_RESOLUTION
MATCH (:Entity)-[r:SAME_AS|POSSIBLY_SAME_AS]-(:Entity)
WHERE coalesce(r.method, '') <> 'manual'
DELETE r
RETURN count(r) AS deleted;

// Tên đồng nghĩa của các thực thể trong câu hỏi, dùng khi truy xuất.
// :name ALIASES_OF
UNWIND $names AS name
MATCH (:Entity {name: name})-[:SAME_AS]-(alias:Entity)
RETURN DISTINCT alias.name AS name;

// ---------------------------------------------------------------------
// (1) Trùng lặp: nội dung từng tài liệu, để Python đo độ chồng lấp shingle.
// Quyết định trùng hay không nằm ở INFER_DUPLICATES (09_inference.cypher).
// :name DOCUMENT_TEXTS
MATCH (d:Document)-[:HAS_CHUNK]->(c:Chunk)
WITH d, c ORDER BY c.chunk_index
RETURN d.doc_id AS doc_id, collect(c.text) AS texts;

// Đầu vào của bước đo văn bản sửa đổi (amendments.measure): tiêu đề và mọi
// đoạn của mỗi tài liệu, theo thứ tự.
// :name AMENDMENT_SOURCE_DOCUMENTS
MATCH (d:Document)-[:HAS_CHUNK]->(c:Chunk)
WHERE d.duplicate_of IS NULL
WITH d, c ORDER BY c.chunk_index
RETURN d.doc_id AS doc_id, d.title AS title, d.amends AS amends,
       coalesce(d.standalone, false) AS standalone,
       collect({chunk_id: c.chunk_id, text: c.text, section_path: c.section_path}) AS chunks;

// Điều mà mỗi đoạn thuộc về ("Điều 13. …" cuối cùng trong section_path), do
// Python đọc; luật sửa đổi so khớp theo thuộc tính này.
// :name SET_CHUNK_ARTICLES
UNWIND $rows AS row
MATCH (c:Chunk {chunk_id: row.chunk_id})
SET c.article = row.article;

// Xóa các quyết định của luật sửa đổi trước khi suy diễn lại (AM1, AM2).
// :name CLEAR_AMENDMENTS
CALL {
  MATCH ()-[r:AMENDS|CONSOLIDATES]->()
  DELETE r
  RETURN count(r) AS links
}
CALL {
  MATCH (c:Chunk)
  WHERE c.superseded_by IS NOT NULL OR c.amended_note IS NOT NULL
  REMOVE c.superseded_by, c.amended_by, c.amended_note
  RETURN count(c) AS chunks
}
CALL {
  MATCH (d:Document {superseded_reason: 'consolidated'})
  SET d.is_current = true
  REMOVE d.superseded_by, d.superseded_reason, d.superseded_at
  RETURN count(d) AS documents
}
RETURN links, chunks, documents;

// :name CLEAR_DUPLICATES
MATCH (d:Document)
WHERE d.duplicate_of IS NOT NULL OR (d)-[:DUPLICATE_OF|SIMILAR_TO]->()
OPTIONAL MATCH (d)-[r:DUPLICATE_OF|SIMILAR_TO]->()
DELETE r
REMOVE d.duplicate_of
RETURN count(DISTINCT d) AS cleared;

// Bản cũ được khôi phục theo superseded_reason chứ không theo cạnh: khi bản mới bị xóa
// hay hết hiệu lực thì cạnh đã mất cùng nút của nó.
// :name CLEAR_SERIES
CALL {
  MATCH ()-[r:NEW_VERSION_OF {method: 'series'}]->()
  DELETE r
  RETURN count(r) AS links
}
CALL {
  MATCH (old:Document {superseded_reason: 'series'})
  SET old.is_current = true
  REMOVE old.superseded_by, old.superseded_reason, old.superseded_at
  RETURN count(old) AS restored
}
RETURN links, restored;

// Mọi tài liệu kèm nội dung và trạng thái, để so một tệp mới tải lên với cả kho
// (knowledge_graph/compare.py).
// :name COMPARE_DOCUMENTS
MATCH (d:Document)-[:HAS_CHUNK]->(c:Chunk)
WITH d, c ORDER BY c.chunk_index
RETURN d.doc_id AS doc_id, d.title AS title, d.source_type AS source_type,
       coalesce(d.is_current, true) AS is_current, d.duplicate_of AS duplicate_of,
       d.superseded_by AS superseded_by, d.effective_date AS date,
       coalesce(d.allowed_roles, []) AS allowed_roles,
       collect({text: c.text, section_path: c.section_path}) AS chunks;

// :name COMPARE_RULE
MATCH (r:Rule {id: 'DUP_trung_lap'})
RETURN r.duplicate AS duplicate, r.similar AS similar, r.min_length_ratio AS min_ratio;

// :name CLEAR_CLAIMS
MATCH (x:Claim)
DETACH DELETE x
RETURN count(x) AS deleted;

