# ADR 0013 — Reviewers may approve their own upload; one document state for people

- Status: accepted (2026-11-29); amends ADR 0003 (four eyes by default)
- Related: `DocumentReviewService.approve`, `DocumentService` (`publishedToCurrentUser`,
  `isReviewer`), `app.documents.allow-self-review`; frontend `lib/documentState.ts`,
  `DocumentStateTag`, `DocumentsPage`, `DashboardPage`, `ReviewQueuePage`, `Sidebar`

## Context

The installation has one administrator, who uploads every document. With four
eyes (ADR 0003) only the manager could approve, and the review page was not in
the sidebar at all, so uploads waited with no visible way forward.

The document list showed "Đã nạp" for a version waiting for review: the UI read
only the pipeline status (`INGESTED` = text split into chunks), not the review
status, while such a version is in neither Qdrant nor Neo4j. Employees also saw
these unpublished documents and could open their text and PDF.

## Decision

1. **Self-review allowed.** `app.documents.allow-self-review` defaults to `true`
   (env `DOCUMENT_ALLOW_SELF_REVIEW`). A MANAGER or ADMIN may approve their own
   upload after a confirmation; the version note then reads "Tự duyệt (người tải
   lên)." or "Tự duyệt: <note>", so the history shows that nobody else looked.
   `false` restores four eyes.
2. **One state for people** (`lib/documentState.ts`), from pipeline and review together:
   `Đã nạp` (approved and in the AI stores), `Chờ duyệt`, `Bị từ chối`,
   `Đang xử lý`, `Nạp lỗi`, `Ngừng hiệu lực`. Every list, tile, filter and
   counter uses it; "Đã nạp" never counts an unapproved version.
3. **Unpublished documents are visible to reviewers only.** For other roles the
   backend lists a document only if its current version is approved, lists only
   approved versions, and answers 404 for the text, chunks and file of an
   unpublished one (`publishedToCurrentUser` in `findDocument`).
4. **The review queue is reachable.** Sidebar group "Kiểm duyệt" (Duyệt tài liệu
   with a pending count, Đề xuất từ người dùng, Giám sát AI by role); dashboard
   tiles and tasks for pending reviews; "Duyệt ngay" after an upload.
5. **Filters without dropdowns.** Status and category filters on the document
   list are button rows with counts (a stray click from a browser extension
   closed the dropdowns before a choice was made).

## Consequences

- A single administrator can publish without a second person; the control left
  is the confirmation and the "Tự duyệt" record. Organisations with several
  reviewers should set `DOCUMENT_ALLOW_SELF_REVIEW=false`.
- Employees no longer see a document until it is published, which is also when
  the assistant can cite it.

## Verification

- `DocumentReviewServiceTest`: four eyes when the flag is off; self-review note
  when on. `DocumentServiceTest.aDocumentWaitingForReviewIsHiddenFromEmployeesButNotFromReviewers`.
- `docs/thesis/submission/tools/ui_review_states.cjs`: tags, counts, filters
  (after stray clicks), sidebar, dashboard, self-review confirmation, per role,
  without writing data.

## Amendment (2026-12-03): managers upload, administrators review

The installation now has managers who upload documents for their departments.
Rules:

- `MANAGER` and `ADMIN` upload (`POST /api/documents/upload`). A manager's upload
  names the manager as owner; a manager adds a version only to a document they
  own (`DocumentService.requireMayAddVersion`).
- Only `ADMIN` approves or rejects, and only administrators are told a version
  waits. A manager's upload therefore always has a second person looking at it.
  An administrator may still approve their own upload (self-review note,
  `app.documents.allow-self-review`).
- The uploader is recognised by account id (`document_versions.created_by_id`,
  migration V3) rather than by display name, which two people may share; versions
  from before the column fall back to the name. The uploader is notified of the
  decision (`notification.requested` to that user), with the reason on rejection.
