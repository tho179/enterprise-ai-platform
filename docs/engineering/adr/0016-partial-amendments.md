# ADR 0016 — Partial amendments are linked article by article (rules AM1, AM2)

- Status: accepted (2026-12-04)
- Related: `app/knowledge_graph/amendments.py`, Rule nodes `AM1_sua_doi_tung_dieu`
  and `AM2_da_hop_nhat` (`08_rules.cypher`), `INFER_CONSOLIDATED`,
  `INFER_AMENDMENTS`, `APPLY_AMENDMENTS`, `APPLY_AMENDMENT_CHAINS`,
  `AMENDMENT_FLAGS` (`09_inference.cypher`), `pipeline.resolve_amendments`,
  `service.schedule_amendments`, `QdrantService.set_amendment_flags`,
  `AMENDMENT_SYNC_DELAY`

## Context

Versions were handled for whole documents only: an upload's new version
replaces the old one (`DocumentService.setCurrent`), and `VS_chuoi_phien_ban` links editions that
share a title ("Điều lệ 2025", "Điều lệ 2026"). A partial amendment fits
neither. "Bản điều chỉnh Điều lệ lần thứ tư" lists directives ("Sửa đổi, bổ
sung Điều 13.3 và 13.4 Điều lệ như sau: …") and has a title of its own, so:

- stored as a document of its own, it left the amended article of the base
  document looking current, and an answer could quote superseded text without
  warning;
- uploaded as a new version of the base, it replaced the whole base, and every
  article it did not mention disappeared from the answers;
- the 22 charter amendments of KB1 (2012–2024) were all current, although the
  2025 and 2026 charters consolidate them.

## Decision

1. **Python measures, Cypher decides** (as for duplicates and claims).
   `amendments.measure` reads, on folded text so that OCR damage such as "Sửa
   đôi, bô sung" still matches, the directives of every chunk (action, article,
   clauses) and the base documents an amendment names in its opening (a series
   key of at least three words). A directive counts only when "như sau" or a
   colon follows it before the next directive, so a law that cites the article
   that once amended it is not an amendment. `Chunk.article` is the last
   "Điều N" of the section path.
2. **AM2:** when the base series has an edition newer than the amendment, the
   amendment is consolidated into the earliest such edition (`CONSOLIDATES`)
   and stops being current.
3. **AM1:** an amendment newer than the current base links each directive to
   the base chunks of that article (`AMENDS`). A whole article changed or
   repealed sets `superseded_by` on those chunks, and every retrieval query
   skips them; a clause-level change keeps them with `amended_note`, which
   reaches the LLM context, the citation and the end of the answer. A later
   amendment of the same whole article supersedes the earlier one.
4. The rules re-run, debounced (`AMENDMENT_SYNC_DELAY`, 5 s), after uploads and
   deletions, and in `maintain()`. Their decisions on uploaded chunks are
   mirrored into Qdrant (`superseded`, `amended_note`), which the vector search
   filters on.
5. The new-version dialog tells the user to upload a partial amendment as a new
   document, not as a version.

## Consequences

- On the live KB (2026-12-04) the reader finds 21 amendments and 39 directives;
  the 22nd "phụ lục" is a full 2021 charter and is rightly not an amendment.
  AM2 consolidates all 21; their 97 chunks are no longer evidence. The
  100-question benchmark is unchanged (agent 93/100): no question had failed
  because of them, though two had cited one.
- AM1 has no live case yet (nothing amends the 2026 charter); it is covered by
  Neo4j tests (`tests/test_kb_inference.py`).
- Dates come from titles or opening text (`effective_date`); an amendment
  signed the same year as a charter titled only by year is ordered by those
  dates.
- Not handled: a base named only by number ("Nghị định 52/2013") when the KB
  holds no document with that series key, and a new article inserted between
  two existing ones (it is simply new evidence).
