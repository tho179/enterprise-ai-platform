# ADR 0009 — Chat tabs: one conversation, one scope

- Status: accepted (2026-11-28)
- Supersedes: the scope selector of ADR 0003 (client-side filters)
- Related: `ChatScope.java`, `app/chat_scopes.py`, `/api/ai/scopes`, migration
  `V10__chat_session_scope.sql`, `scripts/30_eval_scopes.py`

## Context

Employees ask different kinds of questions: binding regulations, HR rules,
IT how-tos, sales and marketing, and external references (laws, standards).
One search over everything mixes them: an IT question can surface the charter,
and an external guideline can read like company policy. The first scope
selector (ADR 0003) sent filters from the browser, so the tabs and the filters
could drift, and a conversation could change scope between two questions.

## Decision

- Six tabs, defined once in the backend (`ChatScope`):

  | Tab | Documents |
  |---|---|
  | Chung (default) | all, internal rules ranked first |
  | Quy chế – Quy định | authority `noi_bo_bat_buoc`, every domain |
  | Nhân sự | domain `nhan_su` |
  | IT | domain `cong_nghe_thong_tin` |
  | Marketing – Kinh doanh | domain `kinh_doanh_marketing` |
  | Tham khảo bên ngoài | authority `tham_khao_ngoai` |

  Two label axes meet: a binding IT security policy is in both "Quy chế" and
  "IT". That is intended and stated in the UI.
- The client sends only the tab key; the backend replaces any filters with the
  tab's. An unknown key is a 400.
- A conversation belongs to the tab it started in (`chat_sessions.scope`):
  follow-ups are searched there whatever the client sends; switching tab
  starts a new conversation; reopening restores the tab.
- Tabs without a document the user may read are hidden (`/api/ai/scopes`,
  counted in Neo4j with the user's roles); "Chung" always shows. If the counts
  are unavailable, every tab shows.
- Answer style per tab (`app/chat_scopes.py`): rules cite Điều/Khoản and say
  when nothing is regulated; IT gives numbered steps; external answers open
  with "Theo tài liệu tham khảo bên ngoài (không phải quy định của công ty)".
  The UI also shows a warning above any answer whose sources are all external,
  independent of the LLM.
- "Hỏi đáp ngoài" means external *documents* with citations. Free answers from
  the model's general knowledge were rejected: no citations, every question
  leaves the company (Law 91/2025), and they would need separate AI-content
  labelling (Law 134/2025).
- The tab is part of the answer-cache key (ADR 0007).

## Evidence (2026-11-28)

`scripts/30_eval_scopes.py --tag 20261128` (100 benchmark + 14 DOCX/Markdown
questions, no LLM):

| Tab | Citations inside the tab | In-tab questions cited correctly | Out-of-scope refused |
|---|---|---|---|
| quy_che | 100 % (79) | 65/70 | 12/15 |
| nhan_su | 100 % (23) | 22/22 | 15/15 |
| it | 100 % (11) | 9/12 | 15/15 |
| marketing | 100 % (0) | – (no question yet) | 15/15 |
| tham_khao | 100 % (29) | 28/29 | 15/15 |

Quality gate (Chung): 93/100, unchanged. E2E: an IT conversation stays in IT
when a follow-up is sent with another tab; "Tham khảo" answers open with the
disclaimer; an unknown tab is refused.

## Follow-up (2026-11-28): weak spots fixed

| Weak spot | Root cause (measured) | Fix |
|---|---|---|
| IT: password questions q014/q020 | "3. Mật khẩu/ Passwords" was not a section, so the rule sat inside a chunk led by OCR'd English. Dropping the English was tested: no gain (CE −4.40 → −4.62) | Bilingual "N. Tiêu đề / English Title" lines are sub-sections of their Điều; the policy was re-indexed (2 gold ids re-found by content) |
| IT: "vSign-web đáp ứng những chuẩn nào?" | The right section (a list of standard names) scores −3.07; a weaker neighbour scoring higher made the whole question refuse | A section whose title the question names (Vietnamese half, ≥ 2 words) is structural evidence (shape "heading", gate −4.0), and a weak best window no longer hides it |
| Marketing: no content | No marketing document | Two public Vietnamese references ingested (UNDP code of conduct for e-commerce, UN Women e-commerce handbook) + 10 test questions with content-based gold |
| Regression caught by the gate after adding them | External code answered "tiêu chí lựa chọn nhà cung cấp" over the company procedure, and "bảo hành xe máy điện" (out of scope) | Internal first: an internal window clearing its gate in the top 3 removes external ones; an external-only answer needs `EXTERNAL_GATE` −1.0 (provisional, read off data/eval) |

After: quality gate 93/100; tabs — Quy chế 65/70, Nhân sự 22/22, IT 11/12,
Marketing 10/10, Tham khảo 39/39; out-of-scope refused 15/15 in every narrow
tab; citations inside the tab 100 % everywhere.

Still open: q014 ("chia sẻ mật khẩu" vs the document's "chia sẻ bí mật
chứng thực") is missed by vector search. Embedding the section path with each
chunk ("ĐIỀU 4 › 3. Mật khẩu: …") is the standard fix; it needs every chunk
re-embedded and the whole benchmark re-run, so it is a separate change.

## Consequences

- Narrow tabs refuse out-of-scope questions better than "Chung" (15/15 vs 12/15).
- The IT misses q014/q020 come from the OCR of the bilingual "Chính sách an
  ninh thông tin" (English text read with the Vietnamese model); a text-layer
  PDF of that policy would fix them. Marketing has one external page and no
  test question: add documents and questions before relying on that tab.
- `30_eval_scopes.py` mirrors the tab filters of `ChatScope.java`; change both
  together.

## Amendment (2026-12-03): two tabs

The topic tabs (Quy chế – Quy định, Nhân sự, IT, Marketing – Kinh doanh) are
removed; only "Chung" and "Tham khảo bên ngoài" remain. A topic tab filtered by
subject but did not limit who may read: everyone could read the same documents
through "Chung", so the tabs suggested a separation by department that did not
exist. "Chung" already puts internal documents first (separate internal
candidates in `rag_service`, refusal of company questions backed only by
outside sources), and "Tham khảo bên ngoài" is the one split that changes how an
answer is written. Restricting documents to a department belongs to the access
labels of a document, not to a tab.

Conversations saved in a former topic tab continue in "Chung": `ChatScope.of`
maps their keys to `CHUNG`, and the client's `chatScope()` does the same.
The topic-tab figures of 2026-11-29 stay in `data/eval/results/scopes_20261129.md`.

## Amendment (2026-12-03, later): one scope, no tabs

The external tab is removed as well; questions are asked in one scope, "Chung".
A tab was a bet on where the answer lives, which employees cannot make: a leave
question answered by the internal rules was refused, or answered worse, when asked
in the wrong tab. "Chung" already orders the evidence by authority (binding rules,
then guidance, then outside references), refuses company questions backed only by
outside sources, and marks an answer that cites only outside references
("không phải quy định của công ty") in the answer and the source panel.

`ChatScope` keeps the single value `CHUNG` (every former key maps to it), so a
scope could come back without changing the clients; the chat page no longer shows
a scope selector. `scripts/30_eval_scopes.py` is removed with the tabs it measured.
