# ADR 0020 — Answers rest on the documents in force, and on all of them

- Status: accepted (2026-12-12)
- Related: `INFER_RENAMED_EDITIONS`, `DOCUMENT_TITLES` (Cypher), `app/document_scope.py`,
  `app/answer_policy.select_evidence`, AgentRule nodes R1–R8 (`08_rules.cypher`),
  `ANSWER_SOURCES`, `scripts/33_refresh_gold.py`
- Changes: the order of the agent's searches (it used to try vectors first, the graph on retry)

## Context

Four faults showed up together when a user asked "Hội đồng quản trị có mấy người":

- A file named "Phụ lục sửa đổi điều lệ lần khác" is the full text of the April 2021
  charter. Its name has no year, so `INFER_SERIES` left it current and answers cited it.
- A question naming "Điều lệ 2021" was refused: the 2021 edition is replaced, so its
  title was unknown and its passages were filtered out.
- The agent searched Qdrant first. The charter in force and the governance code live only
  in Neo4j, so an answer found in one uploaded document hid the others that state the
  same rule, and a law could answer where the company's own charter does.
- The benchmark still expected passages of the replaced 2021 charter, so it punished
  correct answers and rewarded outdated ones.

## Decision

1. **Old editions under another name.** A document that overlaps a replaced edition by at
   least `renamed_overlap` (0.9, on the rule node `VS_chuoi_phien_ban`), more than it
   overlaps the edition in force, and is older than the edition in force, is an old
   edition too. It runs after `INFER_SERIES`, on the `SIMILAR_TO` links already measured.
2. **Naming a replaced edition leads to the one in force.** `DOCUMENT_TITLES` returns old
   editions with the document that replaced them; the search runs there and the answer
   ends with a note saying so. "Điều lệ 2021" and "điều lệ năm 2021" name the
   edition too, not only its full title.
3. **All documents first.** The agent starts with the hybrid search (R5). It checks again
   with vectors alone (R6) when the gate refused or only external references answered,
   keeps the better of the two (internal over external over none), and answers from an
   external reference only when no company document does (R7).
4. **Every company document that states the rule is cited**, up to `ANSWER_SOURCES` (3):
   a further document counts when its window has the same shape, clears the gate, and
   scores within the margin or repeats the statement. A law on the same topic is named
   apart, as "Tham khảo thêm"; it is not evidence and the benchmark ignores it.
5. **Gold labels follow the documents in force.** `33_refresh_gold.py` replaces stale gold
   passages by passages that share at least half of their 4-word runs and contain every
   answer fact. It reads the knowledge base only, never an answer of the system. Two
   questions once marked out of scope (q004, q009) are answerable now and were relabelled
   by hand, with the reason in their `note`.
6. **One copy of the same text.** Of two identical uploads the binding one is kept
   (`INFER_DUPLICATES` ranks `noi_bo_bat_buoc` above the guidance label). The copy is
   hidden from the vector search too (`AMENDMENT_FLAGS`), but only when everybody who may
   read the copy may read the kept document.

## Alternatives measured (agent, no LLM, refreshed labels)

| Variant | Passed | Gold documents cited |
|---|---:|---:|
| Vector first, one source (as before) | 92 | 48% |
| Vector first, several sources | 92 | 53% |
| Vector first, graph when only external references answer | 93 | 63% |
| Hybrid only, several sources | 93 | 75% |
| **Hybrid first, vector check (chosen)** | 95 | 82% |

A wider cross-encoder pool (20 instead of 10) changed nothing and cost 0.4 s.

## Consequences

- "Gold documents cited" is measured on the hand-labelled questions: the share of the
  documents holding the answer that the answer cites.
- An old edition is never an answer any more, not even for "what did the 2021 charter
  say". Its text stays in the document library.
- A misnamed old edition is found only once the overlaps are measured (`pipeline.maintain`),
  not right after an upload.
