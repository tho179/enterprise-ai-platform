// =====================================================================
// 01_schema.cypher - Lược đồ đồ thị tri thức EAKWP (Neo4j 5, LPG)
//
//   (:KnowledgeBase)-[:HAS_DOCUMENT]->(:Document)-[:HAS_CHUNK]->(:Chunk)
//   (:Chunk)-[:MENTIONS {confidence, method}]->(:Entity)
//   (:Chunk)-[:APPLIES_TO]->(:Entity)        thực thể là chủ đề của mục
//   (:Chunk)-[:REFERENCES]->(:Chunk)         điều khoản dẫn chiếu điều khoản
//   (:Entity)-[:RELATES_TO {weight, confidence}]-(:Entity)   đồng xuất hiện
//   (:Entity)-[:SAME_AS | POSSIBLY_SAME_AS {score}]-(:Entity) hợp nhất mờ
//   (:Document)-[:NEW_VERSION_OF]->(:Document)                phiên bản
//   (:Document)-[:DUPLICATE_OF {overlap}]->(:Document)        trùng nội dung
//   (:Chunk)-[:ASSERTS]->(:Claim)-[:OF_ATTRIBUTE]->(:Attribute) dữ kiện số
//   (:Claim)-[:CONFLICTS_WITH {resolution, reason}]->(:Claim) mâu thuẫn
//   (:IngestRun)                                              nhật ký cập nhật
//
// Tầng bản thể và luật (00_ontology.cypher, 08_rules.cypher):
//   (:Entity)-[:REALIZES]->(:Concept)-[:INSTANCE_OF]->(:EntityType)
//   (:Alias)-[:ALIAS_OF]->(:Concept)
//   (:Document)-[:FROM_SOURCE]->(:SourceType {trust})
//   (:Attribute), (:ExtractionMethod), (:Lexicon), (:Rule), (:AgentRule)
//
// Thứ tự nạp: 01 -> 00 -> 08 (lược đồ, bản thể, luật), sau đó dữ liệu.
// Chạy bằng: cypher-shell -f 01_schema.cypher, hoặc store.init_schema().
// Mỗi khối "// :name X" là một truy vấn có tên được Python nạp theo tên.
// =====================================================================

// :name CONSTRAINTS
CREATE CONSTRAINT kb_id IF NOT EXISTS FOR (k:KnowledgeBase) REQUIRE k.kb_id IS UNIQUE;
CREATE CONSTRAINT doc_id IF NOT EXISTS FOR (d:Document) REQUIRE d.doc_id IS UNIQUE;
CREATE CONSTRAINT chunk_id IF NOT EXISTS FOR (c:Chunk) REQUIRE c.chunk_id IS UNIQUE;
CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.entity_id IS UNIQUE;
CREATE CONSTRAINT claim_id IF NOT EXISTS FOR (c:Claim) REQUIRE c.claim_id IS UNIQUE;
CREATE CONSTRAINT run_id IF NOT EXISTS FOR (r:IngestRun) REQUIRE r.run_id IS UNIQUE;
CREATE CONSTRAINT entity_type_name IF NOT EXISTS FOR (t:EntityType) REQUIRE t.name IS UNIQUE;
CREATE CONSTRAINT concept_name IF NOT EXISTS FOR (c:Concept) REQUIRE c.name IS UNIQUE;
CREATE CONSTRAINT alias_text_lang IF NOT EXISTS FOR (a:Alias) REQUIRE (a.text, a.lang) IS UNIQUE;
CREATE CONSTRAINT attribute_name IF NOT EXISTS FOR (a:Attribute) REQUIRE a.name IS UNIQUE;
CREATE CONSTRAINT source_type_name IF NOT EXISTS FOR (s:SourceType) REQUIRE s.name IS UNIQUE;
CREATE CONSTRAINT method_name IF NOT EXISTS FOR (m:ExtractionMethod) REQUIRE m.name IS UNIQUE;
CREATE CONSTRAINT lexicon_name IF NOT EXISTS FOR (l:Lexicon) REQUIRE l.name IS UNIQUE;
CREATE CONSTRAINT rule_id IF NOT EXISTS FOR (r:Rule) REQUIRE r.id IS UNIQUE;
CREATE CONSTRAINT agent_rule_id IF NOT EXISTS FOR (r:AgentRule) REQUIRE r.id IS UNIQUE;

// :name INDEXES
CREATE INDEX doc_title IF NOT EXISTS FOR (d:Document) ON (d.title);
CREATE INDEX doc_source IF NOT EXISTS FOR (d:Document) ON (d.source_uri);
CREATE INDEX doc_current IF NOT EXISTS FOR (d:Document) ON (d.is_current);
CREATE INDEX entity_name IF NOT EXISTS FOR (e:Entity) ON (e.name);
CREATE INDEX chunk_version IF NOT EXISTS FOR (c:Chunk) ON (c.version_id);
CREATE INDEX claim_attribute IF NOT EXISTS FOR (c:Claim) ON (c.attribute);
CREATE VECTOR INDEX entity_embedding IF NOT EXISTS
FOR (e:Entity) ON (e.embedding)
OPTIONS {indexConfig: {`vector.dimensions`: 384, `vector.similarity_function`: 'cosine'}};
// Nhúng E5 của chunk: chunk KB1/KB2 không có trong Qdrant, nên đây là đường
// tìm theo nghĩa duy nhất của chúng ("đi muộn" -> đoạn viết "đi trễ").
CREATE VECTOR INDEX chunk_embedding IF NOT EXISTS
FOR (c:Chunk) ON (c.embedding)
OPTIONS {indexConfig: {`vector.dimensions`: 384, `vector.similarity_function`: 'cosine'}};
// Toàn văn chunk, bỏ dấu ("kết hôn" = "ket hon" = OCR "kêt hôn"): chunk KB1/KB2
// không có trong Qdrant nên đây là đường tìm theo từ khóa duy nhất của chúng.
CREATE FULLTEXT INDEX chunk_text IF NOT EXISTS
FOR (c:Chunk) ON EACH [c.text]
OPTIONS {indexConfig: {`fulltext.analyzer`: 'standard-folding'}};
