# ADR 0008 — Feedback loop: rated answers become reviewed test questions

- Status: accepted (2026-11-28)
- Related: migration `V9__qa_suggestions.sql`, `QaSuggestionService`,
  `/api/knowledge/suggestions`, ADR 0005 (history, 👍/👎), Law 91/2025/QH15,
  OWASP LLM04 (data and model poisoning)

## Context

Users rate answers 👍/👎 (ADR 0005). Two tempting shortcuts were rejected:

- Feeding rated AI answers back into the knowledge base. A wrong answer rated
  👍 by mistake, or on purpose, would become a "source" and be cited as if it
  were a company document (knowledge poisoning). Answers also go stale when
  the document they quote changes.
- Serving rated answers as an FAQ. Same staleness problem; the answer cache
  (ADR 0007) already serves repeats while the documents are unchanged.

What a 👍 does prove: for this question, these passages were the right
evidence. That is exactly a regression test.

## Decision

- A 👍 on an answer with citations creates a suggestion: the question and answer
  with e-mails, phone numbers and ID/account numbers masked (`PiiMasker`), the
  cited chunk ids and document titles. A later 👎 withdraws a pending one. The
  asker's identity is not shown to reviewers.
- Reviewers (MANAGER, ADMIN) see the queue at "Đề xuất từ người dùng". They
  accept a suggestion as a test question (gold = the cited passages) or reject
  it with a reason. Nobody reviews their own question (four eyes, as ADR 0003).
- Accepted questions are exported in the benchmark format, group
  `tu_nguoi_dung`, to be merged into `data/eval/` and checked by the quality
  gate. They test the assistant; the assistant never cites them.
- Vocabulary gaps found while reviewing (users say "phép năm", documents say
  "nghỉ hằng năm") are fixed as ontology aliases in `00_ontology.cypher`,
  through code review, not from the UI.
- Privacy: the chat tooltip says a 👍 answer may be used anonymously as a test
  question; deleting the conversation (or the retention purge) deletes the
  suggestion (FK cascade). An accepted, exported question is a masked copy.

## Evidence (2026-11-28)

E2E: question containing an e-mail and phone number → 👍 → the manager's queue
shows `[email]`, `[số điện thoại]`; an employee gets 403; accept → exported with
five gold chunks; a second accept → 409.

## Consequences

- The regression set grows with real questions in users' own words, which is
  what the hand-written benchmark lacks.
- `PiiMasker` does not recognise names; reviewers reject suggestions that still
  identify a person.
