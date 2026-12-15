# ADR 0022 — A language model proposes the fields of the upload form

- Status: accepted (2026-12-12)
- Related: `app/document_fields.py`, `POST /api/v1/suggest-fields`, `AiFieldClient`,
  `POST /api/documents/suggest-fields`, `useFieldSuggestions.ts`, `SuggestionStatus.tsx`
- Builds on: ADR 0003 (labels), ADR 0004 (which provider reads what), ADR 0021 (comparison)

## Context

Whoever uploads a document chooses its category and how binding it is. Both decide which
document wins when two disagree, and the form had defaults ("Nội quy", binding, internal), so a
label nobody had thought about looked like a decision. The same procedure is in the store twice,
once as binding and once as guidance.

## Decision

1. **The person chooses the sensitivity first; the AI never guesses it.** The file cannot be
   chosen before. It decides which providers may read the text, and a confidential file is not
   sent to an outside provider. The form has no default labels any more.
2. **The model reads the opening only**: at most 6,000 characters of the first pages, masked
   (`app/pii.py`) and fenced. The file is not stored and its name is not sent. Scanned pages are
   read by OCR, three at most, also when a signature line gives the page a little text.
3. **No proposal without proof.** Each one quotes the file. A quote that is not in the file, a
   value outside the list, a title with a word the file does not have: dropped.
4. **What a program can check, the model does not decide.**
   - A document counts as the company's own only when its opening carries the company's name
     (`COMPANY_NAME`). "Our policy" in another company's handbook does not.
   - A category only company documents can have needs the company as issuer.
   - The number of a scanned decree is read five ways; unless most readings agree, the title is
     dropped. On government decrees the number is often written by hand.
5. **A field is filled in only if it was right at least nine times in ten** on the documents
   already in the store. The others are not: see below.
6. **The person's entry always wins.** A filled field is marked "AI gợi ý" with its quote until
   the person changes it. When the AI fails the form works as before.

## Measured

On the 31 uploaded documents against the labels they carry, and on 28 company documents from the
folder that were not looked at while the prompt was written (binding level only; they carry no
category). "Right" counts proposals; a dropped proposal is neither right nor wrong.

| Field | 31 uploaded | 28 from the folder | In the form |
|---|---|---|---|
| Binding level | 28 of 29 (97%) | 26 of 28 (93%) | filled in |
| Category | 25 of 29 (86%) | no labels | offered, one click to use |
| Title | 24 of 27 (89%), judged by hand | amendments all named alike | offered, one click to use |
| Who may read | no restricted document to measure | none | not asked |

- The same 31 documents gave the category 27 of 29 one round earlier, with nearly the same
  prompt: the models of the chain do not agree, and the line between "Hướng dẫn" and "Tham khảo"
  is thin for outside documents. The last round, with the final code, decides.
- The one wrong binding level among the uploaded is the procedure filed twice with two labels.
  The two in the folder: labour rules whose file opens with the ministry's notice, and a
  complaints handbook the model takes for guidance.
- Titles go wrong where a logo or a neighbouring column is read into the name, and where the
  document does not write its year or which amendment it is.
- The model takes about 2 s, at most 21 s when the first ones are busy; reading a scan 6 to 13 s.

Repeat with `ai-service/scripts/34_eval_document_fields.py`.

## Consequences

- The text of an internal document goes to an outside provider before anyone has reviewed the
  document. The uploader has chosen the sensitivity by then, and the same providers read it
  later when it answers questions. Names of people are not masked.
- `COMPANY_NAME` must be set. Left empty, the model alone decides whose document it is.
- Who may read a document stays with the person: every document measured is open to everyone, so
  there was nothing to measure a proposal against.
- After a change of model or prompt the measurement has to be repeated.
