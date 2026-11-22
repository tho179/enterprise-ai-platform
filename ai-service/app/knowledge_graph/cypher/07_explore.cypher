// =====================================================================
// 07_explore.cypher - Truy vấn minh họa để chạy trong Neo4j Browser
// (http://localhost:7474). Không được code nạp; dùng để xem và chụp hình.
// =====================================================================

// 1. Toàn cảnh: KB hợp nhất và các KB nguồn
MATCH p = (src:KnowledgeBase)-[:MERGED_INTO]->(kb:KnowledgeBase {kb_id: 'KB'})
RETURN p;

// 2. Một tài liệu với chunk và thực thể (giới hạn 25 chunk)
MATCH (d:Document {title: 'Quy che hoat dong HDQT'})-[:HAS_CHUNK]->(c:Chunk)
WITH d, c ORDER BY c.chunk_index LIMIT 25
OPTIONAL MATCH p = (c)-[:MENTIONS]->(e:Entity)
WHERE NOT EXISTS { MATCH (:EntityType {name: e.type, local: true}) }
RETURN d, c, p;

// 3. Láng giềng của một thực thể qua quan hệ đồng xuất hiện mạnh
MATCH p = (e:Entity {name: 'Hội đồng Quản trị'})-[r:RELATES_TO]-(n:Entity)
WHERE r.confidence >= 0.1
RETURN p ORDER BY r.confidence DESC LIMIT 20;

// 4. Chuỗi phiên bản của Điều lệ
MATCH p = (:Document)-[:NEW_VERSION_OF*1..]->(:Document)
RETURN p;

// 5. Tài liệu trùng lặp giữa hai đường nạp (PDF offline và upload)
MATCH p = (:Document)-[:DUPLICATE_OF]->(:Document)
RETURN p;

// 6. Mâu thuẫn dữ kiện: vốn điều lệ theo từng nguồn
MATCH (x:Claim {attribute: 'Vốn điều lệ'})<-[:ASSERTS]-(:Chunk)<-[:HAS_CHUNK]-(d:Document)
OPTIONAL MATCH (x)-[cf:CONFLICTS_WITH]->(w:Claim)
RETURN d.title AS nguon, d.effective_date AS hieu_luc, x.value AS gia_tri,
       x.status AS trang_thai, x.flags AS canh_bao, cf.reason AS ly_do
ORDER BY hieu_luc;

// 7. Cặp thực thể chờ người duyệt (hợp nhất mờ chưa chắc chắn)
MATCH (a:Entity)-[r:POSSIBLY_SAME_AS]->(b:Entity)
RETURN a.name, b.name, r.score, r.membership
ORDER BY r.score DESC;

// 8. Duyệt thủ công: chấp nhận một cặp (thay tên cho phù hợp)
// MATCH (a:Entity {name: 'X'})-[r:POSSIBLY_SAME_AS]-(b:Entity {name: 'Y'})
// DELETE r MERGE (a)-[:SAME_AS {method: 'manual', score: 1.0}]-(b);

// 9. Nhật ký cập nhật KB
MATCH (r:IngestRun)-[:UPDATED]->(kb)
RETURN r.finished_at, kb.kb_id, r.source, r.inserted, r.skipped,
       r.new_version, r.retired, r.failed
ORDER BY r.finished_at DESC LIMIT 10;

// ---------------------------------------------------------------------
// Bản thể và luật (00_ontology.cypher, 08_rules.cypher)

// Đồ thị bản thể: lớp, khái niệm chuẩn và các tên gọi (Anh / Việt / viết tắt).
MATCH p = (:Alias)-[:ALIAS_OF]->(:Concept {name: 'Hội đồng Quản trị'})-[:INSTANCE_OF]->(:EntityType)
RETURN p;

// Thực thể trong tài liệu nối về khái niệm chuẩn của bản thể.
MATCH (c:Chunk)-[:MENTIONS]->(e:Entity)-[:REALIZES]->(k:Concept)<-[:ALIAS_OF]-(a:Alias {lang: 'en'})
RETURN k.name AS khai_niem, collect(DISTINCT a.text) AS ten_tieng_anh, count(DISTINCT c) AS so_chunk
ORDER BY so_chunk DESC;

// Bảng luật giải quyết mâu thuẫn, theo thứ tự ưu tiên.
MATCH (r:Rule {kind: 'conflict'})
RETURN r.priority AS uu_tien, r.id AS luat, r.property AS so_sanh, r.decisive AS quyet_dinh,
       r.description AS mo_ta
ORDER BY uu_tien;

// Giải thích một kết luận: vì sao một giá trị vốn điều lệ bị loại.
MATCH (loser:Claim)-[c:CONFLICTS_WITH]->(winner:Claim)
MATCH (rule:Rule {id: c.reason})
MATCH (ld:Document {doc_id: loser.doc_id}), (wd:Document {doc_id: winner.doc_id})
RETURN loser.attribute AS thuoc_tinh, loser.value AS gia_tri_bi_loai, ld.title AS nguon_bi_loai,
       winner.value AS gia_tri_duoc_chon, wd.title AS nguon_duoc_chon, rule.id AS luat, rule.description AS ly_do
ORDER BY thuoc_tinh, nguon_bi_loai;

// Luật tác tử: điều kiện IF và hành động THEN.
MATCH (r:AgentRule)
RETURN r.priority AS uu_tien, r.id AS luat,
       [k IN keys(r) WHERE NOT k IN ['id', 'priority', 'action', 'description'] | k + ' = ' + toString(r[k])] AS dieu_kien,
       r.action AS hanh_dong
ORDER BY uu_tien;
