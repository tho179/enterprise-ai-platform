// =====================================================================
// 09_inference.cypher - Suy diễn trên cơ sở tri thức
//
// Mọi quyết định của KB nằm ở đây, đọc tham số từ bản thể (00_ontology) và
// luật (08_rules). Python chỉ đo đạc văn bản (OCR, regex, shingle) rồi truyền
// số đo vào; nó không chứa ngưỡng hay luật nào.
//
//   INFER_SOURCE_TRUST         Document.source_trust <- SourceType.trust
//   INFER_DUPLICATES           DUPLICATE_OF / SIMILAR_TO     (Rule DUP_trung_lap)
//   INFER_SERIES               NEW_VERSION_OF theo chuỗi     (Rule VS_chuoi_phien_ban)
//   INFER_DECLARED_EDITIONS    NEW_VERSION_OF do người duyệt xác nhận khi tải lên
//   INFER_RENAMED_EDITIONS     NEW_VERSION_OF theo nội dung  (Rule VS_chuoi_phien_ban)
//   INFER_ENTITY_RESOLUTION    SAME_AS / POSSIBLY_SAME_AS    (Rule ER_hop_nhat_mo)
//   INFER_CLAIM_FEATURES       độ tin cậy, ngữ cảnh dữ kiện  (Rule CF_do_tin_cay_du_kien)
//   INFER_CONFLICTS            accepted / superseded / unresolved (Rule R1-R5)
//   SELECT_AGENT_RULE          luật tác tử được kích hoạt    (AgentRule R1-R8)
//
// Bỏ dấu tiếng Việt trong Cypher (tương đương ids.fold của Python):
//   trim(apoc.text.replace(toLower(replace(replace(
//     apoc.text.replace(normalize(s, NFD), '\\p{M}+', ''), 'đ', 'd'), 'Đ', 'D')),
//     '(?U)\\s+', ' '))
// =====================================================================

// ---------------------------------------------------------------------
// Độ tin cậy của tài liệu suy ra từ loại nguồn. Đổi SourceType.trust rồi chạy
// lại truy vấn này là mọi tài liệu cập nhật theo. Tài liệu chưa có quyền đọc
// nhận SourceType.default_roles (KB1/KB2 công khai -> '*').
// :name INFER_SOURCE_TRUST
MATCH (d:Document)
OPTIONAL MATCH (st:SourceType {name: d.source_type})
OPTIONAL MATCH (fallback:SourceType {name: 'unknown'})
WITH d, coalesce(st, fallback) AS source
SET d.source_trust = coalesce(source.trust, 0.5),
    d.allowed_roles = coalesce(d.allowed_roles, source.default_roles, [])
WITH d, source
WHERE source IS NOT NULL
MERGE (d)-[:FROM_SOURCE]->(source)
RETURN count(d) AS documents;

// ---------------------------------------------------------------------
// (1) Tài liệu trùng. $overlaps: [{first, second, score, len_first, len_second}]
// là số đo shingle do Python tính cho từng cặp (first < second). Luật quyết
// định: ngưỡng, bản nào được giữ, mỗi bản trùng chỉ gắn với một bản giữ.
// :name INFER_DUPLICATES
MATCH (rule:Rule {id: 'DUP_trung_lap'})
UNWIND $overlaps AS o
WITH rule, o
WHERE o.score >= rule.similar
MATCH (x:Document {doc_id: o.first})
MATCH (y:Document {doc_id: o.second})
// Lựa chọn của người duyệt thắng phép đo: "tài liệu riêng" không bị ẩn như bản trùng;
// bản mới chỉ sửa vài con số vẫn giống bản cũ (và bản sao của bản cũ) trên 95%.
WHERE NOT coalesce(x.standalone, false) AND NOT coalesce(y.standalone, false)
  AND NOT (x.replaces IS NOT NULL AND (y.doc_id = x.replaces OR any(p IN $overlaps WHERE
        p.score >= rule.duplicate AND p.first IN [y.doc_id, x.replaces] AND p.second IN [y.doc_id, x.replaces])))
  AND NOT (y.replaces IS NOT NULL AND (x.doc_id = y.replaces OR any(p IN $overlaps WHERE
        p.score >= rule.duplicate AND p.first IN [x.doc_id, y.replaces] AND p.second IN [x.doc_id, y.replaces])))
// Khóa giữ lại: upload (mở được trong trình xem) > hiện hành > quy định bắt buộc
// (hai bản tải lên cùng nội dung, một bản gắn nhãn hướng dẫn) > tin cậy > dài hơn.
WITH rule, o, x, y,
     [x.source_type = 'upload', coalesce(x.is_current, true),
      coalesce(x.authority, '') = 'noi_bo_bat_buoc', coalesce(x.source_trust, 0.5), o.len_first, x.doc_id] AS kx,
     [y.source_type = 'upload', coalesce(y.is_current, true),
      coalesce(y.authority, '') = 'noi_bo_bat_buoc', coalesce(y.source_trust, 0.5), o.len_second, y.doc_id] AS ky
WITH rule, o,
     CASE WHEN kx > ky THEN x ELSE y END AS keep,
     CASE WHEN kx > ky THEN y ELSE x END AS dup,
     CASE WHEN o.score >= rule.duplicate
            AND toFloat(apoc.coll.min([o.len_first, o.len_second]))
                >= rule.min_length_ratio * apoc.coll.max([o.len_first, o.len_second])
          THEN 'DUPLICATE_OF' ELSE 'SIMILAR_TO' END AS relation
ORDER BY o.first, o.second
WITH rule, dup, relation, collect({keep: keep, o: o}) AS candidates
// Một bản trùng chỉ trỏ tới bản giữ của cặp đầu tiên; SIMILAR_TO giữ tất cả.
UNWIND (CASE WHEN relation = 'DUPLICATE_OF' THEN candidates[0..1] ELSE candidates END) AS c
WITH rule, dup, relation, c.keep AS keep, c.o AS o,
     CASE WHEN relation = 'DUPLICATE_OF' THEN rule.duplicate ELSE rule.similar END AS threshold
FOREACH (_ IN CASE WHEN relation = 'DUPLICATE_OF' THEN [1] ELSE [] END |
  MERGE (dup)-[r:DUPLICATE_OF]->(keep)
  SET r.overlap = round(o.score, 4), r.reason = 'shingle_overlap>=' + toString(threshold),
      r.rule = rule.id, dup.duplicate_of = keep.doc_id)
FOREACH (_ IN CASE WHEN relation = 'SIMILAR_TO' THEN [1] ELSE [] END |
  MERGE (dup)-[r:SIMILAR_TO]->(keep)
  SET r.overlap = round(o.score, 4), r.reason = 'shingle_overlap>=' + toString(threshold),
      r.rule = rule.id)
RETURN dup.doc_id AS duplicate, keep.doc_id AS keep, dup.title AS duplicate_title,
       keep.title AS keep_title, round(o.score, 4) AS overlap, relation;

// ---------------------------------------------------------------------
// (3) Chuỗi phiên bản: "Điều lệ 2021", "Điều lệ 2025" là hai phiên bản của một
// văn bản. Khóa chuỗi = tiêu đề bỏ dấu, bỏ năm. Chạy sau CLEAR_SERIES.
// :name INFER_SERIES
MATCH (rule:Rule {id: 'VS_chuoi_phien_ban'})
MATCH (d:Document)
WHERE d.source_type IN rule.source_types
  AND d.effective_date IS NOT NULL
  AND coalesce(d.superseded_reason, 'series') = 'series'
  // Bản trùng (INFER_DUPLICATES, chạy trước) đứng sau bản được giữ: một bản Điều lệ
  // 2021 có ở cả KB1 lẫn tài liệu tải lên chỉ là một phiên bản của chuỗi.
  AND d.duplicate_of IS NULL
  AND NOT coalesce(d.standalone, false)
  AND d.title =~ '(?s).*(?:19|20)\\d{2}.*'
  AND (d)-[:HAS_CHUNK]->()
WITH rule, d,
     trim(apoc.text.replace(toLower(replace(replace(
       apoc.text.replace(normalize(d.title, NFD), '\\p{M}+', ''), 'đ', 'd'), 'Đ', 'D')),
       '(?U)\\s+', ' ')) AS folded
WITH rule, d,
     apoc.text.join([g IN apoc.text.regexGroups(
       apoc.text.replace(folded, '(?<!\\d)(?:19|20)\\d{2}(?!\\d)', ' '), '[a-z0-9]+') | g[0]], ' ') AS series
ORDER BY d.effective_date, d.doc_id
WITH rule, series, collect(d) AS members
WHERE size(members) >= 2
UNWIND range(0, size(members) - 2) AS i
WITH rule, series, members[i] AS old, members[i + 1] AS new
MERGE (new)-[r:NEW_VERSION_OF]->(old)
SET r.method = 'series', r.series = series, r.rule = rule.id,
    old.is_current = false, old.superseded_by = new.doc_id,
    old.superseded_reason = 'series', old.superseded_at = datetime()
RETURN series, old.doc_id AS old, new.doc_id AS new, old.title AS old_title, new.title AS new_title;

// ---------------------------------------------------------------------
// (3a) Người duyệt xác nhận khi tải lên: "đây là bản mới của X" (d.replaces) hay
// "bản cũ của X" (d.replaced_by, do document-service gửi kèm các đoạn). Cùng loại cạnh với INFER_SERIES nên mọi truy
// vấn đọc chuỗi phiên bản dùng được ngay. Chạy sau INFER_SERIES; bỏ qua khi chuỗi
// theo tên đã xếp X mới hơn (không tạo vòng).
// :name INFER_DECLARED_EDITIONS
MATCH (rule:Rule {id: 'VS_chuoi_phien_ban'})
CALL () {
  MATCH (new:Document)
  WHERE new.replaces IS NOT NULL AND new.duplicate_of IS NULL AND (new)-[:HAS_CHUNK]->()
  MATCH (named:Document {doc_id: new.replaces})
  MATCH (old:Document {doc_id: coalesce(named.duplicate_of, named.doc_id)})
  RETURN new, old
  UNION
  // "Đây là bản cũ của X": chỉ khi chuỗi theo tên chưa xếp được nó.
  MATCH (old:Document)
  WHERE old.replaced_by IS NOT NULL AND old.duplicate_of IS NULL AND coalesce(old.is_current, true)
  MATCH (named:Document {doc_id: old.replaced_by})
  MATCH (new:Document {doc_id: coalesce(named.duplicate_of, named.doc_id)})
  RETURN new, old
}
WITH rule, new, old
WHERE old <> new AND NOT (old)-[:NEW_VERSION_OF*1..20]->(new)
MERGE (new)-[r:NEW_VERSION_OF]->(old)
SET r.method = 'series', r.declared = true, r.rule = rule.id,
    old.is_current = false, old.superseded_by = new.doc_id,
    old.superseded_reason = 'series', old.superseded_at = datetime()
RETURN old.doc_id AS old, new.doc_id AS new, old.title AS old_title, new.title AS new_title;

// ---------------------------------------------------------------------
// (3b) Bản cũ mang tên khác: tệp "Phụ lục sửa đổi điều lệ lần khác" thực ra là
// toàn văn một bản Điều lệ cũ. Tên không cùng chuỗi nên INFER_SERIES bỏ sót;
// nội dung thì gần trùng (>= rule.renamed_overlap) một bản đã bị thay, gần hơn
// so với bản hiện hành, và ban hành trước bản hiện hành -> cũng là bản cũ.
// Chạy sau INFER_SERIES, trên SIMILAR_TO của INFER_DUPLICATES.
// :name INFER_RENAMED_EDITIONS
MATCH (rule:Rule {id: 'VS_chuoi_phien_ban'})
MATCH (d:Document)-[s:SIMILAR_TO]-(copy:Document)
WHERE d.source_type IN rule.source_types AND s.overlap >= rule.renamed_overlap
  AND d.duplicate_of IS NULL AND coalesce(d.is_current, true)
  AND NOT coalesce(d.standalone, false)
  AND NOT (d)-[:NEW_VERSION_OF]-()
MATCH (edition:Document {doc_id: coalesce(copy.duplicate_of, copy.doc_id)})
MATCH (head:Document)-[:NEW_VERSION_OF* {method: 'series'}]->(edition)
WHERE NOT ()-[:NEW_VERSION_OF {method: 'series'}]->(head)
  AND d.effective_date < head.effective_date
OPTIONAL MATCH (d)-[h:SIMILAR_TO]-(head)
WITH rule, d, s, edition, head, coalesce(h.overlap, 0.0) AS to_head
WHERE s.overlap > to_head
ORDER BY s.overlap DESC
WITH rule, d, collect({edition: edition, head: head, overlap: s.overlap})[0] AS best
WITH rule, d, best.edition AS edition, best.head AS head, best.overlap AS overlap
MERGE (head)-[r:NEW_VERSION_OF]->(d)
SET r.method = 'series', r.rule = rule.id, r.overlap = overlap, r.same_text_as = edition.doc_id,
    d.is_current = false, d.superseded_by = head.doc_id,
    d.superseded_reason = 'series', d.superseded_at = datetime()
RETURN d.doc_id AS old, head.doc_id AS new, d.title AS old_title, head.title AS new_title,
       edition.title AS same_text_as, overlap;

// ---------------------------------------------------------------------
// (2) Hợp nhất thực thể mờ, toàn bộ bằng Cypher + APOC.
//   s = 1                      nếu tên bỏ dấu trùng nhau
//     = 0                      nếu tập số khác nhau (Nghị định 155/2020 vs 156/2020)
//     = max((Dice + Levenshtein) / 2, Jaccard từ nội dung)   còn lại
// Quyết định thủ công (method = 'manual') không bao giờ bị ghi đè.
// Chạy sau CLEAR_ENTITY_RESOLUTION.
// :name INFER_ENTITY_RESOLUTION
MATCH (rule:Rule {id: 'ER_hop_nhat_mo'})
MATCH (stop:Lexicon {name: 'resolution_stopwords'})
MATCH (pol:Lexicon {name: 'polarity'})
MATCH (e:Entity)
WHERE e.type IN rule.types AND (e)<-[:MENTIONS]-(:Chunk)
WITH rule, stop, pol, e,
     trim(apoc.text.replace(toLower(replace(replace(
       apoc.text.replace(normalize(e.name, NFD), '\\p{M}+', ''), 'đ', 'd'), 'Đ', 'D')),
       '(?U)\\s+', ' ')) AS f
WITH rule, stop, pol, e, f, [g IN apoc.text.regexGroups(f, '[a-z0-9]+') | g[0]] AS words
WITH rule, pol, e, f,
     apoc.coll.toSet([w IN words WHERE NOT w IN stop.words]) AS toks,
     apoc.coll.sort(apoc.coll.toSet(
       [g IN apoc.text.regexGroups(f, '\\d+') | apoc.text.replace(g[0], '^0+(?=\\d)', '')])) AS nums
WITH rule, pol, collect({e: e, f: f, toks: toks, nums: nums}) AS items
UNWIND items AS a
UNWIND items AS b
WITH rule, pol, a, b, a.e AS ea, b.e AS eb
WHERE ea.type = eb.type AND ea.entity_id < eb.entity_id
  AND NOT EXISTS {
    MATCH (ea)-[m:SAME_AS|POSSIBLY_SAME_AS|NOT_SAME_AS]-(eb) WHERE m.method = 'manual'
  }
WITH rule, pol, a, b, ea, eb, size([t IN a.toks WHERE t IN b.toks]) AS shared
WITH rule, pol, a, b, ea, eb,
     CASE WHEN size(a.toks) = 0 OR size(b.toks) = 0 THEN 0.0
          ELSE toFloat(shared) / (size(a.toks) + size(b.toks) - shared) END AS jaccard,
     (apoc.text.sorensenDiceSimilarity(a.f, b.f) + apoc.text.levenshteinSimilarity(a.f, b.f)) / 2.0 AS chars
WITH rule, pol, a, b, ea, eb,
     CASE WHEN a.f = b.f THEN 1.0
          WHEN a.nums <> b.nums THEN 0.0
          ELSE round(CASE WHEN chars > jaccard THEN chars ELSE jaccard END, 4) END AS score
// Hàm thuộc mờ μ(s).
WITH rule, pol, a, b, ea, eb, score,
     CASE WHEN score <= rule.low THEN 0.0
          WHEN score >= rule.high THEN 1.0
          ELSE round((score - rule.low) / (rule.high - rule.low), 4) END AS mu
WHERE mu > 0
// "đã xác định" / "chưa xác định": khác một từ phủ định, nghĩa ngược nhau.
WITH rule, ea, eb, score, mu,
     any(t IN [x IN a.toks WHERE NOT x IN b.toks] + [x IN b.toks WHERE NOT x IN a.toks]
         WHERE t IN pol.words) AS polarity
WITH rule, ea, eb, score, mu,
     CASE WHEN mu >= 1.0 AND NOT polarity THEN 'SAME_AS' ELSE 'POSSIBLY_SAME_AS' END AS relation,
     CASE WHEN mu >= 1.0 AND polarity THEN 'phu_dinh' END AS guard
FOREACH (_ IN CASE WHEN relation = 'SAME_AS' THEN [1] ELSE [] END |
  MERGE (ea)-[r:SAME_AS]-(eb)
  SET r.score = score, r.membership = mu, r.method = 'fuzzy_lexical', r.rule = rule.id)
FOREACH (_ IN CASE WHEN relation = 'POSSIBLY_SAME_AS' THEN [1] ELSE [] END |
  MERGE (ea)-[r:POSSIBLY_SAME_AS]-(eb)
  SET r.score = score, r.membership = mu, r.method = 'fuzzy_lexical', r.rule = rule.id,
      r.guard = guard)
RETURN ea.entity_id AS a, eb.entity_id AS b, ea.name AS a_name, eb.name AS b_name,
       score, mu AS membership, relation, guard
ORDER BY score DESC, a_name, b_name;

// ---------------------------------------------------------------------
// (4) Dữ kiện và mâu thuẫn.
// Chunk có thể chứa dữ kiện: lọc theo keywords của Attribute, bỏ tài liệu trùng.
// :name CLAIM_SOURCE_CHUNKS
MATCH (a:Attribute {single_valued: true})
UNWIND a.keywords AS keyword
WITH collect(DISTINCT keyword) AS keywords
MATCH (d:Document)-[:HAS_CHUNK]->(c:Chunk)
WHERE d.duplicate_of IS NULL
  AND any(k IN keywords WHERE toLower(c.text) CONTAINS k)
RETURN c.chunk_id AS chunk_id, c.text AS text;

// Python chỉ ghi số đo thô của dữ kiện (giá trị, khớp đúng dấu hay không, có
// khớp số cổ phần x mệnh giá không); ngữ cảnh và độ tin cậy suy ra ở đây.
// :name WRITE_CLAIMS
UNWIND $claims AS cl
MATCH (ch:Chunk {chunk_id: cl.chunk_id})
MATCH (a:Attribute {name: cl.attribute})
MERGE (x:Claim {claim_id: cl.claim_id})
SET x.attribute = cl.attribute, x.value = cl.value, x.unit = a.unit,
    x.text = cl.text, x.exact = cl.exact, x.plausible = cl.plausible, x.flags = cl.flags
MERGE (ch)-[:ASSERTS]->(x)
MERGE (x)-[:OF_ATTRIBUTE]->(a)
RETURN count(x) AS written;

// :name INFER_CLAIM_FEATURES
MATCH (rule:Rule {id: 'CF_do_tin_cay_du_kien'})
MATCH (d:Document)-[:HAS_CHUNK]->(:Chunk)-[:ASSERTS]->(x:Claim)
MATCH (m:ExtractionMethod {name: CASE WHEN x.exact THEN 'claim_exact' ELSE 'claim_folded' END})
WITH rule, d, x, m, coalesce(d.source_trust, 0.5) AS trust
SET x.doc_id = d.doc_id,
    x.effective_date = d.effective_date,
    x.is_current = coalesce(d.is_current, true),
    x.source_trust = trust,
    x.confidence = round(m.confidence * trust
                         * CASE WHEN x.plausible THEN 1.0 ELSE rule.implausible_factor END, 3)
RETURN count(x) AS claims;

// Xếp hạng dữ kiện cùng thuộc tính theo luật R1..R5 (thứ tự priority), dữ kiện
// đứng đầu thắng. Bên thua mang lý do = luật decisive đầu tiên mà bên thắng
// hơn hẳn; không có thì "khong_phan_dinh_duoc" (cần người duyệt).
// :name INFER_CONFLICTS
MATCH (r:Rule {kind: 'conflict'})
WITH r ORDER BY r.priority
WITH collect(r) AS rules
MATCH (x:Claim)
WITH rules, x, [r IN rules | coalesce(x[r.property], '')] AS rank
ORDER BY x.attribute, rank DESC, x.claim_id
WITH rules, x.attribute AS attribute, collect(x) AS ranked
WITH rules, ranked, head(ranked) AS winner
UNWIND ranked AS x
WITH winner, x,
     head([r IN rules WHERE r.decisive
           AND coalesce(winner[r.property], '') > coalesce(x[r.property], '')]) AS decided_by
SET x.status = CASE WHEN x.value = winner.value THEN 'accepted'
                    WHEN decided_by IS NULL THEN 'unresolved'
                    ELSE 'superseded' END
WITH winner, x, decided_by
WHERE x.value <> winner.value
MERGE (x)-[c:CONFLICTS_WITH]->(winner)
SET c.resolution = x.status, c.reason = coalesce(decided_by.id, 'khong_phan_dinh_duoc')
RETURN x.claim_id AS loser, winner.claim_id AS winner, c.resolution AS resolution, c.reason AS reason;

// Có mâu thuẫn chưa phân định thì giá trị đứng đầu cũng chỉ là nghi vấn.
// :name INFER_UNRESOLVED_WINNERS
MATCH (:Claim)-[:CONFLICTS_WITH {resolution: 'unresolved'}]->(w:Claim)
SET w.status = 'unresolved'
RETURN count(DISTINCT w) AS unresolved;

// :name CLAIMS
MATCH (x:Claim)
RETURN x.claim_id AS claim_id, x.attribute AS attribute, x.value AS value,
       x.status AS status, x.confidence AS confidence, x.flags AS flags,
       x.doc_id AS doc_id, x.effective_date AS effective_date
ORDER BY attribute, status, claim_id;

// ---------------------------------------------------------------------
// Tác tử: chọn luật có priority nhỏ nhất mà mọi điều kiện đều đúng.
// $obs:   {content_words, attribute, article, entities}
// $state: {graph_available, last_action, last_answered, attribute_found, tried}
// $flags: các cờ cấu hình đang bật
// :name SELECT_AGENT_RULE
MATCH (r:AgentRule)
WHERE (r.max_content_words IS NULL OR $obs.content_words <= r.max_content_words)
  AND (r.needs_attribute IS NULL OR r.needs_attribute = ($obs.attribute IS NOT NULL))
  AND (r.needs_article IS NULL OR r.needs_article = ($obs.article IS NOT NULL))
  AND (r.needs_entity IS NULL OR r.needs_entity = (size($obs.entities) > 0))
  AND (r.needs_graph IS NULL OR r.needs_graph = $state.graph_available)
  AND (r.flag IS NULL OR r.flag IN $flags)
  AND (r.last_action IS NULL OR r.last_action = $state.last_action)
  AND (r.last_action_prefix IS NULL
       OR coalesce($state.last_action, '') STARTS WITH r.last_action_prefix)
  AND (r.last_answered IS NULL OR r.last_answered = $state.last_answered)
  AND (r.last_internal IS NULL OR r.last_internal = $state.last_internal)
  AND (r.attribute_found IS NULL OR r.attribute_found = $state.attribute_found)
  AND (r.not_tried IS NULL OR NOT r.not_tried IN $state.tried)
  AND (r.nothing_tried IS NULL OR r.nothing_tried = (size($state.tried) = 0))
RETURN r.id AS id, r.priority AS priority, r.action AS action, r.description AS description
ORDER BY r.priority
LIMIT 1;

// :name AGENT_RULES
MATCH (r:AgentRule)
RETURN properties(r) AS rule
ORDER BY r.priority;

// ---------------------------------------------------------------------
// Đọc bản thể cho bước trích xuất (extract.py) trong một lần gọi.
// :name ONTOLOGY_READ
RETURN
  COLLECT {
    MATCH (a:Alias)-[:ALIAS_OF]->(c:Concept)
    RETURN {canonical: c.name, type: c.type, alias: a.text, lang: a.lang, kind: a.kind,
            excluded_after: c.excluded_after}
    ORDER BY CASE a.lang WHEN 'vi' THEN 0 ELSE 1 END, c.ord, a.ord
  } AS aliases,
  COLLECT { MATCH (c:Concept {gazetteer: true}) RETURN c.name ORDER BY c.name } AS gazetteer,
  COLLECT { MATCH (m:ExtractionMethod) RETURN [m.name, m.confidence] } AS methods,
  COLLECT { MATCH (s:SourceType) RETURN [s.name, s.trust] } AS source_trust,
  COLLECT {
    MATCH (a:Attribute {single_valued: true})
    RETURN {name: a.name, phrase: a.phrase, kind: a.kind, keywords: a.keywords, check: a.check}
    ORDER BY a.ord
  } AS attributes,
  COLLECT { MATCH (l:Lexicon) RETURN [l.name, l.words] } AS lexicons,
  COLLECT { MATCH (t:EntityType {local: true}) RETURN t.name ORDER BY t.name } AS local_types;

// ---------------------------------------------------------------------
// (6) Văn bản sửa đổi một phần. $mentions: [{amendment, key, bases}] - văn bản
// gốc mà phần mở đầu của bản sửa đổi nêu tên (bases: mọi bản của chuỗi đó);
// $directives: [{doc_id, chunk_id, action, article, clauses}] - chỉ thị trong
// từng đoạn. Cả hai do amendments.measure đọc từ văn bản. Chạy sau
// CLEAR_AMENDMENTS và sau INFER_SERIES (cần biết bản nào hiện hành).
//
// AM2: đã có bản mới hơn của văn bản gốc -> bản sửa đổi được hợp nhất vào bản
// mới gần nhất, không còn hiện hành.
// :name INFER_CONSOLIDATED
MATCH (rule:Rule {id: 'AM2_da_hop_nhat'})
UNWIND $mentions AS m
MATCH (a:Document {doc_id: m.amendment})
WHERE a.effective_date IS NOT NULL AND a.duplicate_of IS NULL
MATCH (e:Document)
WHERE e.doc_id IN m.bases AND e.doc_id <> a.doc_id AND e.duplicate_of IS NULL
  AND e.effective_date > a.effective_date
WITH rule, a, e ORDER BY e.effective_date, e.doc_id
WITH rule, a, head(collect(e)) AS edition
MERGE (edition)-[r:CONSOLIDATES]->(a)
SET r.rule = rule.id,
    a.is_current = false, a.superseded_by = edition.doc_id,
    a.superseded_reason = 'consolidated', a.superseded_at = datetime()
RETURN a.doc_id AS amendment, a.title AS amendment_title, a.effective_date AS amendment_date,
       edition.doc_id AS edition, edition.title AS edition_title, rule.id AS rule
ORDER BY amendment_date, amendment;

// AM1: bản sửa đổi còn hiện hành nối từng chỉ thị tới các đoạn của Điều bị sửa
// trong bản gốc: bản hiện hành mới nhất của chuỗi, không mới hơn bản sửa đổi.
// :name INFER_AMENDMENTS
MATCH (rule:Rule {id: 'AM1_sua_doi_tung_dieu'})
UNWIND $directives AS x
MATCH (a:Document {doc_id: x.doc_id})-[:HAS_CHUNK]->(ac:Chunk {chunk_id: x.chunk_id})
WHERE coalesce(a.is_current, true) AND a.duplicate_of IS NULL AND a.effective_date IS NOT NULL
WITH rule, x, a, ac,
     reduce(found = [], m IN [m IN $mentions WHERE m.amendment = a.doc_id] | found + m.bases) AS bases
MATCH (b:Document)
WHERE b.doc_id IN bases AND b.doc_id <> a.doc_id AND coalesce(b.is_current, true)
  AND b.duplicate_of IS NULL AND coalesce(b.effective_date, '') <= a.effective_date
  // Hai bản cùng tên cùng ngày (bản kho tri thức mất số Điều, bản tải lên còn):
  // chỉ bản có Điều cần sửa mới đáng làm bản gốc.
  AND EXISTS { (b)-[:HAS_CHUNK]->(:Chunk {article: x.article}) }
WITH rule, x, a, ac, b ORDER BY b.effective_date DESC, b.doc_id
WITH rule, x, a, ac, head(collect(b)) AS b
MATCH (b)-[:HAS_CHUNK]->(bc:Chunk {article: x.article})
MERGE (ac)-[r:AMENDS {article: x.article}]->(bc)
SET r.action = x.action, r.clauses = x.clauses, r.rule = rule.id,
    r.effective_date = a.effective_date
RETURN a.doc_id AS amendment, b.doc_id AS base, x.article AS article,
       x.clauses AS clauses, x.action AS action, count(bc) AS chunks;

// Hệ quả của AM1 trên đoạn gốc: ghi chú của lần sửa mới nhất; đoạn bị thay khi
// có một lần sửa cả Điều (không nêu khoản) bằng hành động thay thế.
// :name APPLY_AMENDMENTS
MATCH (rule:Rule {id: 'AM1_sua_doi_tung_dieu'})
MATCH (a:Document)-[:HAS_CHUNK]->(ac:Chunk)-[r:AMENDS]->(bc:Chunk)
WITH rule, bc, r, ac, a ORDER BY r.effective_date DESC, ac.chunk_id
WITH rule, bc, collect({r: r, ac: ac, a: a}) AS changes
WITH rule, bc, changes[0] AS latest,
     [c IN changes WHERE size(c.r.clauses) = 0 AND c.r.action IN rule.replacing_actions] AS whole
WITH bc, latest, whole, split(latest.a.effective_date, '-') AS ymd
SET bc.amended_by = latest.ac.chunk_id,
    bc.amended_note = 'Điều ' + latest.r.article
      + CASE WHEN size(latest.r.clauses) > 0
             THEN ' (khoản ' + apoc.text.join(latest.r.clauses, ', ') + ')' ELSE '' END
      + CASE latest.r.action WHEN 'bai_bo' THEN ' đã bị bãi bỏ'
                             WHEN 'bo_sung' THEN ' đã được bổ sung'
                             ELSE ' đã được sửa đổi' END
      + ' bởi "' + latest.a.title + '", hiệu lực ' + ymd[2] + '/' + ymd[1] + '/' + ymd[0],
    bc.superseded_by = CASE WHEN size(whole) > 0 THEN whole[0].ac.chunk_id END
RETURN count(bc) AS amended, count(bc.superseded_by) AS superseded;

// Bản sửa đổi sau thay bản sửa đổi trước: đoạn chỉ thị cũ bị thay khi mọi Điều
// nó sửa đều đã được một bản mới hơn sửa lại cả Điều.
// :name APPLY_AMENDMENT_CHAINS
MATCH (rule:Rule {id: 'AM1_sua_doi_tung_dieu'})
MATCH (old:Chunk)-[r1:AMENDS]->(t:Chunk)
OPTIONAL MATCH (t)<-[r2:AMENDS]-(new:Chunk)
WHERE new <> old AND r2.effective_date > r1.effective_date
  AND size(r2.clauses) = 0 AND r2.action IN rule.replacing_actions
WITH old, r1, new, r2 ORDER BY r2.effective_date DESC
WITH old, r1, head(collect(new)) AS newer
WITH old, collect(newer) AS newers, count(r1) AS targets
WHERE size(newers) = targets
SET old.superseded_by = newers[0].chunk_id
RETURN count(old) AS superseded;

// Đoạn của tài liệu tải lên chịu ảnh hưởng, để chép cờ sang payload Qdrant
// (truy xuất vector không đọc Neo4j).
// :name AMENDMENT_FLAGS
// Tài liệu tải lên đã có bản mới hơn trong chuỗi phiên bản (INFER_SERIES) cũng bị
// loại khỏi Qdrant như bản đã được hợp nhất; bản sao của một tài liệu tải lên
// khác cũng vậy, khi ai đọc được bản sao cũng đọc được bản được giữ.
MATCH (d:Document {source_type: 'upload'})-[:HAS_CHUNK]->(c:Chunk)
OPTIONAL MATCH (kept:Document {doc_id: d.duplicate_of, source_type: 'upload'})
WHERE '*' IN kept.allowed_roles OR all(role IN d.allowed_roles WHERE role IN kept.allowed_roles)
WITH d, c, kept IS NOT NULL AS copied
WHERE c.superseded_by IS NOT NULL OR c.amended_note IS NOT NULL OR copied
   OR d.superseded_reason IN ['consolidated', 'series']
RETURN c.chunk_id AS chunk_id,
       (copied OR c.superseded_by IS NOT NULL
        OR coalesce(d.superseded_reason, '') IN ['consolidated', 'series']) AS superseded,
       c.amended_note AS amended_note,
       c.amended_by AS amended_by;
