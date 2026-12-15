# ADR 0007 — Cached answers for repeated questions

- Status: accepted (2026-11-28)
- Related: `AiAnswerCache`, `AiGatewayService`, `AiIngestClient`, ADR 0003 (roles,
  review gate), ADR 0005 (history, monitoring)

## Context

Every question ran the whole pipeline: retrieval, cross-encoder, LLM answer and
LLM verification, 2–8 s and one or two calls to an external LLM. Employees ask
the same questions ("nghỉ phép bao nhiêu ngày", "cách kết nối VPN") over and
over; the documents behind the answer change rarely.

## Decision

- The backend keeps answers in Redis, keyed by SHA-256 of: the knowledge-base
  version, the user's role, the normalised question (NFC, lower case, single
  spaces, no final `?.!…`) and the scope (`top_k`, `document_id`, `min_score`,
  `domains`, `authorities`). TTL 24 h (`app.ai.answer-cache.ttl-hours`), switch
  `app.ai.answer-cache.enabled`.
- Exact repeats only. A "similar question" cache was rejected: questions one
  word apart ("nghỉ phép" / "nghỉ ốm", "Điều 12" / "Điều 13") need different
  answers, and checking similarity safely costs about as much as the retrieval
  it would save.
- Stored only when the answer is safe to repeat: a standalone question (no
  earlier turns: a follow-up depends on its conversation), answered with at
  least one citation (refusals are not stored, a new document may answer them)
  and without guardrail flags.
- Invalidation by version: `AiIngestClient` is the only path that adds or
  removes what the assistant may cite (ingest, delete version, delete or retire
  document, re-index, label changes, approval), and it increments
  `ai:answers:version` after each change. Old entries are never read again and
  expire with their TTL. Scripts that change the KB directly (e.g.
  `scripts/29_fix_ocr_text.py`) end with `redis-cli INCR ai:answers:version`.
- The version is read once, before the question is answered (2026-12-12): an
  answer prepared while a document changed is stored under the version it was
  read from, so it is not served after the change.
- Not stored while the amendment rules (ADR 0016) have yet to run over an
  upload: they start `AMENDMENT_SYNC_DELAY` after the last batch, later than the
  version change, and until then an amended article still looks current.
  ai-service says so with `cacheable: false` (`amendments_pending`).
- A cached answer is still a new message in the user's history, still counts
  against the rate limit and is audited with model `cache:<model>`. The
  monitoring page shows the share of questions served from the cache.
- A Redis outage turns the cache off; it never fails a question.

## Evidence (2026-11-28)

Repeat of a pilot question: 3.97 s → 0.02 s; the same question inside a
conversation, from another role, or after the cited document was re-ingested
was answered fresh.

## Consequences

- An answer can be served for up to 24 h after an LLM provider policy or
  prompt change; bump the version after such a deployment.
- Roles are part of the key, so a cached answer never reveals a document the
  asker may not read.
