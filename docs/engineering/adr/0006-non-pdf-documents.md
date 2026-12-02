# ADR 0006 — Documents other than PDF: DOCX, XLSX, Markdown, HTML, TXT

- Status: accepted (2026-11-28)
- Related: `DocumentFormats.java`, `ai-service/app/office_parser.py`,
  `/api/v1/extract`, ADR 0003 (labels), OWASP A03 (injection) / A05 (misconfiguration)

## Context

Only PDF could be uploaded. IT guides, onboarding notes, handbooks and KPI
sheets are usually written in Word, Markdown, HTML or Excel; converting them to
PDF loses the structure the chunker needs (headings become guessed from font
sizes) and adds an OCR risk to text that was already digital.

## Decision

- Accepted formats: `.pdf`, `.docx`, `.xlsx`, `.md`, `.html`/`.htm`, `.txt`, max 25 MB.
  The backend checks the first bytes against the extension (`%PDF-`, ZIP `PK\3\4`
  for Office, no NUL byte for text) and keeps the original extension on disk.
- The AI service picks the reader by extension. Non-PDF readers use only the
  Python standard library (no new dependency, no image rebuild):
  - DOCX: heading styles (`Heading N`, `Title`, outline level) give the section
    path; files without styles fall back to fully bold short lines, then to the
    PDF heading rules (Chương/Điều, 1., 1.1).
  - XLSX: one part per visible sheet, the sheet name heads the section path; a
    header row labels every value (`Chỉ số: Tỷ lệ chuyển đổi; Mục tiêu: 0.035`) so
    a row read alone still says what its numbers mean.
  - Markdown: `#` and underlined headings, lists, tables (labelled like XLSX),
    code blocks; front matter dropped.
  - HTML: `h1`–`h6`; scripts, styles, navigation, forms and footers dropped.
  - TXT: UTF-8, else Windows-1258; text is NFC-normalised (Windows-1258 and macOS
    write accents as combining marks, the index and queries use precomposed letters).
- Hardening: an OOXML part with a DOCTYPE is refused (entity expansion), the
  unpacked size of a ZIP is capped at 200 MB, sheets at 20 000 rows.
- Citations carry `file_format`. Only PDF has pages and word boxes, so only PDF
  gets the highlighted page (`/preview`, `/highlighted` return 415 otherwise);
  other formats cite by section path (`Tệp DOCX`, `Sheet 2`).
- The original file: PDF opens inline; other formats are sent as attachments
  with `Content-Security-Policy: sandbox` and `nosniff`. The UI never renders an
  uploaded HTML file with the app's origin (a blob URL inherits it): it goes into
  a sandboxed frame without scripts; text is shown as text; Office files download.
- The PDFBox fallback stays PDF-only: a non-PDF the AI service cannot read fails
  with the AI service's message.
- Questions: "làm thế nào", "hướng dẫn", "những bước", "cách nào" are list
  questions; "mấy" counts only before a unit ("máy tính" folds to the same
  letters). The ontology gains IT and marketing concepts (VPN, MFA, SSO, mật
  khẩu, email, laptop, helpdesk, sao lưu, mã độc, phishing, onboarding, thương
  hiệu, chiến dịch, mạng xã hội, khách hàng tiềm năng) with Vietnamese,
  abbreviated and English names.
- Evidence check: a passage of short Vietnamese words (no query word of 4+
  letters) is accepted when it shares at least two of the question's word pairs.

## Evidence

- Pilot (real files, labelled `tham_khao_ngoai`): one Vietnamese DOCX guide and
  three Markdown handbook pages (CC BY 4.0), 14 questions in Vietnamese and
  English: 14/14 cite the right document and the right sub-section
  (e.g. `3.2 > c. Cấu hình mẫu chữ ký PDF > Tạo mới mẫu chữ ký như thế nào?`).
- Benchmark quality gate unchanged: 92/100, same failures as before.

## Consequences

- Old PDF citations have no `file_format` and are treated as PDF.
- Word files with images keep only their text; scanned images inside DOCX are
  not OCR'd. `.doc`/`.xls` (binary Office) are not accepted: save as DOCX/XLSX.
- Highlighting inside non-PDF formats would need the original rendered with
  positions; not planned.
