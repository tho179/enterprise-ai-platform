# ADR 0003 — Document governance: labels, review gate, lifecycle

- Status: accepted (2026-11-27); self-review default changed by ADR 0013
- Deciders: project owner; reviewers MANAGER/ADMIN
- Related: ADR 0004 (LLM provider policy), migration `V7__document_governance.sql`

## Context

Every uploaded PDF reached the AI assistant as soon as it was processed, with no
owner, no review and no way to tell a binding company rule from an external
handbook. With IT guides, marketing handbooks and public standards entering the
knowledge base, an answer could cite a NIST recommendation where the company's
own policy says otherwise, and a wrong upload was live immediately.

## Decision

**Labels** on every document (PostgreSQL is the source of truth; the labels
travel with each chunk to Qdrant and Neo4j):

| Label | Values | Used for |
|---|---|---|
| `authority` | `noi_bo_bat_buoc` (binding rule), `noi_bo_huong_dan` (internal guidance), `tham_khao_ngoai` (external reference) | ordering of evidence, source badge, conflict rule in the prompt |
| `domain` | `nhan_su`, `quan_tri`, `cong_nghe_thong_tin`, `kinh_doanh_marketing`, `tai_chinh_ke_toan`, `van_hanh`, `phap_che`, `chung` | chat scope selector, domain suggestion |
| `sensitivity` | `mat`, `noi_bo`, `cong_khai` | which LLM providers may read it (ADR 0004) |
| `owner_email`, `next_review_date` | | accountability, periodic review (12 months) |

**Review gate per version**: a new version is processed (OCR, chunks) but stays
out of the AI stores until a MANAGER or ADMIN other than the uploader approves
it (four eyes; `app.documents.allow-self-review` for a one-person installation).
Until then the previous approved version keeps answering. Rejection needs a
reason. `app.documents.review-required=false` restores the old behaviour.

**Lifecycle**: a document is ACTIVE or RETIRED. Retiring removes it from the AI
stores; the record, versions and files stay for the audit trail. Restoring
republishes the approved current version.

**Answering**: binding rules come before guidance before external references;
the prompt tells the model the binding rule wins a conflict and to say what is
only a reference. The chat offers one assistant with a scope selector instead
of separate chats, and suggests a domain without ever applying it silently.

## Consequences

- An upload is not answerable until reviewed: reviewers get a notification and
  a queue (`/documents/reviews`).
- KB1/KB2 documents built by scripts get labels from `BACKFILL_DOCUMENT_LABELS`
  (only missing labels are filled); `scripts/28_sync_labels.py` repairs drift.
- `setCurrent`, `reindex` and `publish` all refuse unapproved versions and
  retired documents, so there is no path around the gate.
- Claims (KB attribute answers) are not labelled by domain; under a scope filter
  the agent answers from filtered retrieval instead.

## Alternatives considered

- Two separate chats (regulations vs. everything else): users cannot tell which
  one a question belongs to; the binding/reference distinction is per document,
  not per chat.
- Review at document level only: a new version of a binding rule would go live
  unreviewed.
