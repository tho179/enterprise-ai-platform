// =====================================================================
// 05_retrieval.cypher - Truy xuất đồ thị cho luồng RAG (GraphRAG)
//
// Mọi truy vấn lọc qua cùng điều kiện:
//   - tài liệu hiện hành (is_current), không phải bản trùng (duplicate_of), và
//     đoạn chưa bị một văn bản sửa đổi thay thế (superseded_by, luật AM1)
//   - bộ lọc quyền: source_type, document_id, allowed_roles
//   - MENTIONS có độ tin cậy >= $min_confidence
// Kết quả trả về cùng dạng cột để service.graph_hit_from_row() chuyển thành
// hit giống Qdrant, rồi được trộn với vector hits bằng RRF.
// =====================================================================

// Bước 1: thực thể trong câu hỏi -> chunk nhắc đến thực thể đó, hoặc
// thực thể kề nó một bước. Thực thể đánh số ("Điều 5") không được đi tiếp
// sang hàng xóm vì nó xuất hiện ở mọi tài liệu.
// :name GRAPH_CANDIDATES
MATCH (seed:Entity)
WHERE seed.name IN $names
MATCH (seed)-[:RELATES_TO*0..1]-(e:Entity)<-[m:MENTIONS]-(c:Chunk)<-[:HAS_CHUNK]-(d:Document)
MATCH (kb:KnowledgeBase)-[:HAS_DOCUMENT]->(d)
WHERE kb.kb_id IN $kb_ids
  AND coalesce(m.confidence, 1.0) >= $min_confidence
  AND (seed = e OR NOT EXISTS { MATCH (:EntityType {name: seed.type, local: true}) })
  AND coalesce(d.is_current, true) AND d.duplicate_of IS NULL AND c.superseded_by IS NULL
  AND ($source_type IS NULL OR d.source_type = $source_type)
  AND ($document_id IS NULL OR d.doc_id = $document_id)
  AND ($roles IS NULL OR any(role IN coalesce(d.allowed_roles, []) WHERE role IN $roles OR role = '*'))
  AND ($domains IS NULL OR d.domain IN $domains)
  AND ($authorities IS NULL OR d.authority IN $authorities)
WITH c, d,
     count(DISTINCT CASE WHEN seed = e THEN seed END) AS matched,
     count(DISTINCT CASE WHEN seed <> e THEN e END) AS related,
     count { (c)-[:APPLIES_TO]->(x:Entity) WHERE x.name IN $names } AS heading_matches
WITH c, d, matched + heading_matches AS matched, related
WHERE matched > 0 OR related > 0
RETURN c.chunk_id AS chunk_id, c.text AS content, d.doc_id AS document_id,
       d.title AS title, d.document_type AS document_type,
       d.authority AS authority, d.domain AS domain, d.sensitivity AS sensitivity,
       d.source_type AS source_type, d.source_uri AS source_uri,
       c.page_start AS page_start, c.amended_note AS amended_note, c.amended_by AS amended_by,
       c.page_end AS page_end, c.section_path AS section_path,
       matched, related, 'entity' AS via
ORDER BY matched DESC, related ASC, c.chunk_index
LIMIT $limit;

// Bước 2a: điều khoản được dẫn chiếu bởi (hoặc dẫn chiếu tới) các chunk mà
// vector search đã tìm thấy, tối đa 2 bước.
// :name EXPAND_REFERENCES
UNWIND $seed_ids AS seed_id
MATCH (seed:Chunk {chunk_id: seed_id})-[:REFERENCES*1..2]-(c:Chunk)<-[:HAS_CHUNK]-(d:Document)
WHERE NOT c.chunk_id IN $seed_ids
  AND coalesce(d.is_current, true) AND d.duplicate_of IS NULL AND c.superseded_by IS NULL
  AND ($source_type IS NULL OR d.source_type = $source_type)
  AND ($document_id IS NULL OR d.doc_id = $document_id)
  AND ($roles IS NULL OR any(role IN coalesce(d.allowed_roles, []) WHERE role IN $roles OR role = '*'))
  AND ($domains IS NULL OR d.domain IN $domains)
  AND ($authorities IS NULL OR d.authority IN $authorities)
WITH c, d, count(DISTINCT seed) AS matched
RETURN c.chunk_id AS chunk_id, c.text AS content, d.doc_id AS document_id,
       d.title AS title, d.document_type AS document_type,
       d.authority AS authority, d.domain AS domain, d.sensitivity AS sensitivity,
       d.source_type AS source_type, d.source_uri AS source_uri,
       c.page_start AS page_start, c.amended_note AS amended_note, c.amended_by AS amended_by,
       c.page_end AS page_end, c.section_path AS section_path,
       matched, 1 AS related, 'references' AS via
ORDER BY matched DESC, c.chunk_index
LIMIT $limit;

// Bước 2b: chunk chia sẻ thực thể "hiếm" (df <= $max_df) với các chunk hạt giống.
// :name EXPAND_SHARED_ENTITIES
UNWIND $seed_ids AS seed_id
MATCH (seed:Chunk {chunk_id: seed_id})-[:MENTIONS]->(e:Entity)
WHERE NOT EXISTS { MATCH (:EntityType {name: e.type, local: true}) }
  AND count { (e)<-[:MENTIONS]-(:Chunk) } <= $max_df
MATCH (e)<-[m:MENTIONS]-(c:Chunk)<-[:HAS_CHUNK]-(d:Document)
WHERE NOT c.chunk_id IN $seed_ids
  AND coalesce(m.confidence, 1.0) >= $min_confidence
  AND coalesce(d.is_current, true) AND d.duplicate_of IS NULL AND c.superseded_by IS NULL
  AND ($source_type IS NULL OR d.source_type = $source_type)
  AND ($document_id IS NULL OR d.doc_id = $document_id)
  AND ($roles IS NULL OR any(role IN coalesce(d.allowed_roles, []) WHERE role IN $roles OR role = '*'))
  AND ($domains IS NULL OR d.domain IN $domains)
  AND ($authorities IS NULL OR d.authority IN $authorities)
WITH c, d, count(DISTINCT e) AS matched
RETURN c.chunk_id AS chunk_id, c.text AS content, d.doc_id AS document_id,
       d.title AS title, d.document_type AS document_type,
       d.authority AS authority, d.domain AS domain, d.sensitivity AS sensitivity,
       d.source_type AS source_type, d.source_uri AS source_uri,
       c.page_start AS page_start, c.amended_note AS amended_note, c.amended_by AS amended_by,
       c.page_end AS page_end, c.section_path AS section_path,
       matched, 2 AS related, 'shared_entity' AS via
ORDER BY matched DESC, c.chunk_index
LIMIT $limit;

// Bước 3: tìm theo từ khóa trên chỉ mục full-text chunk_text, cho câu hỏi
// không gọi đúng tên thực thể nào ("kết hôn được nghỉ mấy ngày" -> Điều 13
// Nội quy, chỉ gắn với thực thể "Nghỉ việc riêng"). $pool > $limit để còn đủ
// kết quả sau bộ lọc quyền và bản trùng.
// :name TEXT_CANDIDATES
CALL db.index.fulltext.queryNodes('chunk_text', $text_query, {limit: $pool})
YIELD node AS c, score
MATCH (kb:KnowledgeBase)-[:HAS_DOCUMENT]->(d:Document)-[:HAS_CHUNK]->(c)
WHERE kb.kb_id IN $kb_ids
  AND coalesce(d.is_current, true) AND d.duplicate_of IS NULL AND c.superseded_by IS NULL
  AND ($source_type IS NULL OR d.source_type = $source_type)
  AND ($document_id IS NULL OR d.doc_id = $document_id)
  AND ($roles IS NULL OR any(role IN coalesce(d.allowed_roles, []) WHERE role IN $roles OR role = '*'))
  AND ($domains IS NULL OR d.domain IN $domains)
  AND ($authorities IS NULL OR d.authority IN $authorities)
WITH DISTINCT c, d, score
RETURN c.chunk_id AS chunk_id, c.text AS content, d.doc_id AS document_id,
       d.title AS title, d.document_type AS document_type,
       d.authority AS authority, d.domain AS domain, d.sensitivity AS sensitivity,
       d.source_type AS source_type, d.source_uri AS source_uri,
       c.page_start AS page_start, c.amended_note AS amended_note, c.amended_by AS amended_by,
       c.page_end AS page_end, c.section_path AS section_path,
       1 AS matched, 0 AS related, 'text' AS via
ORDER BY score DESC
LIMIT $limit;

// Bước 4: chunk gần nghĩa với câu hỏi theo embedding (chỉ mục chunk_embedding),
// cho câu hỏi dùng từ khác văn bản ("đi muộn" / "đi trễ"). Như TEXT_CANDIDATES,
// chỉ mục xếp hạng toàn KB trước khi lọc nên $pool lớn khi lọc theo tài liệu.
// :name VECTOR_CANDIDATES
CALL db.index.vector.queryNodes('chunk_embedding', $pool, $vector)
YIELD node AS c, score
WHERE score >= $min_score
MATCH (kb:KnowledgeBase)-[:HAS_DOCUMENT]->(d:Document)-[:HAS_CHUNK]->(c)
WHERE kb.kb_id IN $kb_ids
  AND coalesce(d.is_current, true) AND d.duplicate_of IS NULL AND c.superseded_by IS NULL
  AND ($source_type IS NULL OR d.source_type = $source_type)
  AND ($document_id IS NULL OR d.doc_id = $document_id)
  AND ($roles IS NULL OR any(role IN coalesce(d.allowed_roles, []) WHERE role IN $roles OR role = '*'))
  AND ($domains IS NULL OR d.domain IN $domains)
  AND ($authorities IS NULL OR d.authority IN $authorities)
WITH DISTINCT c, d, score
RETURN c.chunk_id AS chunk_id, c.text AS content, d.doc_id AS document_id,
       d.title AS title, d.document_type AS document_type,
       d.authority AS authority, d.domain AS domain, d.sensitivity AS sensitivity,
       d.source_type AS source_type, d.source_uri AS source_uri,
       c.page_start AS page_start, c.amended_note AS amended_note, c.amended_by AS amended_by,
       c.page_end AS page_end, c.section_path AS section_path,
       1 AS matched, 0 AS related, 'vector' AS via, score AS similarity
ORDER BY score DESC
LIMIT $limit;

// :name CHUNKS_MISSING_EMBEDDING
MATCH (c:Chunk)
WHERE c.embedding IS NULL AND c.text IS NOT NULL
OPTIONAL MATCH (d:Document)-[:HAS_CHUNK]->(c)
WITH c, head(collect(d.title)) AS title
RETURN c.chunk_id AS chunk_id, c.text AS text, title, c.section_path AS section_path
LIMIT $limit;

// :name SET_CHUNK_EMBEDDINGS
UNWIND $rows AS row
MATCH (c:Chunk {chunk_id: row.chunk_id})
SET c.embedding = row.embedding;

// Thực thể gần nghĩa với câu hỏi theo embedding (câu hỏi không gọi đúng tên).
// :name SIMILAR_ENTITIES
CALL db.index.vector.queryNodes('entity_embedding', $k, $vector)
YIELD node, score
WHERE score >= $min_score
RETURN node.name AS name, score
ORDER BY score DESC;

// Tài liệu có thể được gọi tên trong câu hỏi ("Theo Nội quy lao động, ...").
// Bản trùng bị loại. Bản cũ trong một chuỗi phiên bản vẫn gọi tên được, nhưng
// dẫn tới bản hiện hành (current_id): câu trả lời luôn theo bản đang có hiệu lực.
// :name DOCUMENT_TITLES
MATCH (kb:KnowledgeBase {kb_id: $kb_id})-[:HAS_DOCUMENT]->(d:Document)
WHERE d.duplicate_of IS NULL AND d.title IS NOT NULL
  AND (coalesce(d.is_current, true) OR d.superseded_reason = 'series')
OPTIONAL MATCH (head:Document)-[:NEW_VERSION_OF* {method: 'series'}]->(d)
WHERE coalesce(head.is_current, true)
WITH DISTINCT d, head
WHERE coalesce(d.is_current, true) OR head IS NOT NULL
RETURN d.doc_id AS doc_id, d.title AS title, d.source_type AS source_type,
       head.doc_id AS current_id, head.title AS current_title
ORDER BY title;

// :name ENTITY_NAMES
MATCH (kb:KnowledgeBase {kb_id: $kb_id})-[:HAS_DOCUMENT]->(:Document)
      -[:HAS_CHUNK]->(:Chunk)-[:MENTIONS]->(e:Entity)
RETURN DISTINCT e.name AS name
ORDER BY name
LIMIT $limit;

// Giá trị đã được chọn sau khi giải quyết mâu thuẫn, kèm các giá trị bị loại.
// $roles = null: không lọc quyền (ADMIN, script đánh giá).
// :name ATTRIBUTE_VALUES
MATCH (x:Claim {attribute: $attribute})<-[:ASSERTS]-(c:Chunk)<-[:HAS_CHUNK]-(d:Document)
WHERE $roles IS NULL OR any(role IN coalesce(d.allowed_roles, []) WHERE role IN $roles OR role = '*')
OPTIONAL MATCH (x)-[cf:CONFLICTS_WITH]->(w:Claim)
RETURN x.value AS value, x.unit AS unit, x.status AS status,
       x.confidence AS confidence, x.flags AS flags, x.text AS text,
       c.chunk_id AS chunk_id, c.page_start AS page, c.page_end AS page_end,
       c.section_path AS section_path, d.doc_id AS document_id, d.title AS title,
       d.source_type AS source_type, d.source_uri AS source_uri,
       d.effective_date AS effective_date, d.date_source AS date_source, cf.reason AS reason
// Undated claims last: Cypher sorts null first in DESC order.
ORDER BY CASE x.status WHEN 'accepted' THEN 0 ELSE 1 END, coalesce(d.effective_date, '') DESC;

// :name ENTITIES_MISSING_EMBEDDING
MATCH (e:Entity)
WHERE e.embedding IS NULL AND NOT EXISTS { MATCH (:EntityType {name: e.type, local: true}) }
OPTIONAL MATCH (e)<-[:MENTIONS]-(c:Chunk)
WITH e, collect(c.text)[..3] AS samples
RETURN e.entity_id AS entity_id, e.name AS name, e.type AS type, samples
LIMIT $limit;

// :name SET_ENTITY_ENRICHMENT
UNWIND $rows AS row
MATCH (e:Entity {entity_id: row.entity_id})
SET e.description = row.description, e.embedding = row.embedding;

// :name STATS
MATCH (kb:KnowledgeBase {kb_id: $kb_id})
OPTIONAL MATCH (kb)-[:HAS_DOCUMENT]->(d:Document)
OPTIONAL MATCH (d)-[:HAS_CHUNK]->(c:Chunk)
OPTIONAL MATCH (c)-[:MENTIONS]->(e:Entity)
OPTIONAL MATCH (e)-[r:RELATES_TO]-(:Entity)
OPTIONAL MATCH (c)-[ref:REFERENCES]->(:Chunk)
OPTIONAL MATCH (c)-[applies:APPLIES_TO]->(:Entity)
RETURN count(DISTINCT d) AS documents,
       count(DISTINCT c) AS chunks,
       count(DISTINCT e) AS entities,
       count(DISTINCT r) AS relationships,
       count(DISTINCT ref) AS references,
       count(DISTINCT applies) AS applies_to;

// Phần còn lại của điều khoản: đoạn liền trước và hai đoạn liền sau, cùng tài liệu,
// cùng section_path. Đoạn bị cắt theo độ dài, nên danh sách "các hình thức sau: ..."
// có thể nằm ở đoạn kế tiếp. Đoạn gốc đã qua bộ lọc quyền, và đoạn kề thuộc cùng tài liệu.
// :name NEXT_TO_CHUNKS
UNWIND range(0, size($chunk_ids) - 1) AS rank
MATCH (d:Document)-[:HAS_CHUNK]->(c:Chunk {chunk_id: $chunk_ids[rank]})
MATCH (d)-[:HAS_CHUNK]->(n:Chunk)
WHERE n.chunk_index - c.chunk_index IN [-1] + range(1, $ahead)
  AND n.section_path = c.section_path AND size(c.section_path) > 0
  AND coalesce(n.version_id, '') = coalesce(c.version_id, '')
  AND n.superseded_by IS NULL AND NOT n.chunk_id IN $chunk_ids
RETURN c.chunk_id AS of, n.chunk_index - c.chunk_index AS step, n.chunk_id AS chunk_id, n.text AS content, n.page_start AS page_start,
       n.page_end AS page_end, n.amended_note AS amended_note, n.amended_by AS amended_by
ORDER BY rank, n.chunk_index;

// Tài liệu theo nhãn mà vai trò được đọc, để giao diện ẩn tab hỏi đáp trống (ADR 0009).
// :name SCOPE_COUNTS
MATCH (kb:KnowledgeBase {kb_id: $kb_id})-[:HAS_DOCUMENT]->(d:Document)
WHERE coalesce(d.is_current, true) AND d.duplicate_of IS NULL
  AND ($roles IS NULL OR any(role IN coalesce(d.allowed_roles, []) WHERE role IN $roles OR role = '*'))
RETURN coalesce(d.domain, 'chung') AS domain, coalesce(d.authority, 'noi_bo_bat_buoc') AS authority,
       count(DISTINCT d) AS documents;

// Mẫu dữ liệu của một KB cho API /api/v1/knowledge-graph/sample: tài liệu, đoạn, thực thể.
// :name SAMPLE_DOCUMENTS
MATCH (kb:KnowledgeBase {kb_id: $kb_id})-[:HAS_DOCUMENT]->(d:Document)
RETURN d { .doc_id, .title, .source_uri, .source_type, .content_hash,
           .page_count, .version, .is_current } AS doc
ORDER BY d.title LIMIT 3;

// :name SAMPLE_CHUNKS
MATCH (kb:KnowledgeBase {kb_id: $kb_id})-[:HAS_DOCUMENT]->(d:Document)
      -[:HAS_CHUNK]->(c:Chunk)
RETURN c { .chunk_id, .chunk_index, .text, .page_start, .page_end,
           .section_path } AS chunk, d.title AS title
ORDER BY d.title, c.chunk_index LIMIT $limit;

// :name SAMPLE_ENTITIES
MATCH (kb:KnowledgeBase {kb_id: $kb_id})-[:HAS_DOCUMENT]->(:Document)
      -[:HAS_CHUNK]->(:Chunk)-[:MENTIONS]->(e:Entity)
RETURN DISTINCT e { .entity_id, .name, .type } AS entity
ORDER BY entity.type, entity.name LIMIT 20;

// Một đoạn của tài liệu PDF trong cơ sở tri thức (KB1), để mở tệp gốc có tô vàng
// khi người dùng bấm trích dẫn; cùng bộ lọc quyền như lúc truy xuất.
// :name KB_SOURCE_CHUNK
MATCH (d:Document)-[:HAS_CHUNK]->(c:Chunk {chunk_id: $chunk_id})
WHERE d.source_type = 'pdf'
  AND ($roles IS NULL OR any(role IN coalesce(d.allowed_roles, []) WHERE role IN $roles OR role = '*'))
RETURN c.chunk_id AS chunk_id, c.text AS content, c.page_start AS page_start,
       c.page_end AS page_end, d.title AS title, d.source_uri AS source_uri
LIMIT 1;
