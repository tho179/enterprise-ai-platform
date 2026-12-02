# ADR 0011 — Retrieval when external references outnumber internal documents

- Status: accepted (2026-11-28)
- Related: `rag_service.py` (`_rerank_pool`, `_internal_authorities`, company
  rule), `answer_policy.py` (`INTERNAL_FIRST_WINDOWS`, `about_the_company`,
  English stopwords), `document_scope.py` (legal names), `knowledge_graph/extract.py`
  (end of a table of contents), ADR 0003, ADR 0009, ADR 0010

## Context

Fourteen public reference documents were added through the normal upload and
review flow (labels `tham_khao_ngoai`, `cong_khai`), all from official sources:

| Domain | Documents |
|---|---|
| Governance | Luật Doanh nghiệp (VBHN 67/VBHN-VPQH, Công báo 1105–1108/2025), Luật Chứng khoán 54/2019/QH14, Nghị định 155/2020/NĐ-CP |
| HR | Bộ luật Lao động 45/2019/QH14, Nghị định 145/2020/NĐ-CP, introduction to the Labour Code (MOLISA, MOJ) |
| IT | Luật Giao dịch điện tử (VBHN 2026), Nghị định 356/2025/NĐ-CP (personal data), NIST SP 800-63B-4, NIST SP 800-61r3 |
| Marketing | Nghị định 81/2018/NĐ-CP (trade promotion), Nghị định 85/2021/NĐ-CP (e-commerce), two introductions (e-commerce rules, Consumer Protection Law 2023) |

Each one is what an internal document cites (the charter cites the Enterprise
Law, the collective agreement the Labour Code, the security policy personal
data law, the marketing material the promotion and e-commerce decrees). Qdrant
went from 651 to 3,245 points. The measurements without changes:

| | before | after adding |
|---|---|---|
| quality gate (100 questions) | 93/100, passed | 90/100, failed (`goc_26_cau`, `out_of_scope` below floor) |
| tab Marketing, in-tab recall | 13/14 | 10/16 |

Five problems were found, one at a time:

1. **Contents pages swallowed documents.** `pages_to_nodes` left table-of-contents
   mode only at "Chương / Phần / Điều 1". An English guide, or any document
   numbered "1.", "2.", lost everything after its contents page: NIST SP 800-63B
   kept 6 of 129 pages (9 chunks), SP 800-61r3 11 chunks, and the UN Women
   e-commerce handbook already in the KB had lost pages 98–163 to a form line
   of underscores.
2. **Internal passages left the candidate pool.** With laws on the same topic,
   the 60 vector candidates and the first 10 fused hits (the cross-encoder's
   pool) filled with articles of the Labour Code or the Enterprise Law. The
   internal-first rule (ADR 0003) can only prefer an internal passage that was
   scored: "Hội đồng Quản trị gồm bao nhiêu thành viên?" cited the charter's
   Audit Committee article; "Thời giờ làm việc bình thường…" cited the Labour
   Code although the collective agreement's own clause was fifth.
3. **A question about the company was answered by a law about companies.**
   "Công ty có bao nhiêu nhân viên?" cited the Securities Law's staffing
   condition for securities firms.
4. **A law named by its short name was not recognised.** "Theo Bộ luật Lao động
   2019, …" did not match the title "Bộ luật Lao động số 45/2019/QH14", so the
   question was not scoped to it and internal-first answered from the
   collective agreement.
5. **English function words counted as content.** "What is Queenbee used for?"
   kept "what", "is", "for" as terms; once NIST was in the KB, its windows
   containing them filled the 40 windows kept before cross-encoder scoring and
   the only passage naming Queenbee (graph full-text rank 1) was never scored.
   The same passage was also ranked 119th after fusion: RRF weighs the graph at
   0.2, so a graph-only hit ranks after every vector hit.

## Decision

1. A contents page ends at the first page without dot leaders.
2. Without a tab restricted to external references, a second vector search
   among internal documents (`INTERNAL_CANDIDATES`, 60) joins the candidates,
   and up to `INTERNAL_RESERVE` (5) internal hits join the cross-encoder pool
   when external hits fill it. Internal-first looks at the
   `INTERNAL_FIRST_WINDOWS` (8) strongest windows instead of 3.
3. With only external evidence, a question whose subject is this company
   ("Công ty có…", "… của công ty", "ở công ty mình") is refused, unless the
   question names a document or is asked in the "Tham khảo bên ngoài" tab.
   "Công ty đại chúng là gì?" and "công ty chứng khoán" are general and not
   affected.
4. A title with a legal number gives two more names: up to the number
   ("Nghị định 81/2018/NĐ-CP"), and the name before it ("Bộ luật Lao động"),
   the latter only after "theo / trang / tài liệu / văn bản".
5. English function words are stopwords, except those that are also folded
   Vietnamese syllables ("it" for "ít", "to" for "tổ", "an", "can", "on",
   "in", "be", "my"). The graph's three best hits always join the cross-encoder
   pool (`GRAPH_RESERVE`).

Each rule has a unit test (`tests/test_toc_end.py`,
`tests/test_legal_scope_and_internal_pool.py`). The cost is at most 5 + 3 more
cross-encoder pairs and one more Qdrant query per question.

The Enterprise Law went through three versions in the KB, which also exercised
the version flow: v1, the Government portal PDF, ended at Điều 122 (the portal
split the law); v2, a Công báo copy found elsewhere, held issue 713+714 twice
and stopped at Điều 126; v3, the consolidated text 67/VBHN-VPQH (Công báo
1105–1108, 31/8/2025), has all 218 articles and is current. Only v3 is in
Qdrant.

## Consequences

- Results after the changes are in `data/eval/results/newdocs4_20261128.log`
  and `kb_ablation_newdocs.md`. Twelve questions on the new documents were
  added to `eval_questions_tabs.json` (group `phap_luat_tham_khao`).
- Five marketing questions pointed to chunk indexes of the UN Women handbook
  before it was re-parsed (problem 1); their gold ids were remapped by the
  phrase in `ground_truth` (all shifted by 7). No question text or answer
  changed.
- The thresholds are not tuned on the benchmark: the reserves are counts of
  candidates, not scores, and the gates of ADR 0003/0009 are unchanged.
