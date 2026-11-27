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

## Consequences

- Narrow tabs refuse out-of-scope questions better than "Chung" (15/15 vs 12/15).
- The IT misses q014/q020 come from the OCR of the bilingual "Chính sách an
  ninh thông tin" (English text read with the Vietnamese model); a text-layer
  PDF of that policy would fix them. Marketing has one external page and no
  test question: add documents and questions before relying on that tab.
- `30_eval_scopes.py` mirrors the tab filters of `ChatScope.java`; change both
  together.
