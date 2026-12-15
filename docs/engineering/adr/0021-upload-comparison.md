# ADR 0021 — Every upload is compared with the knowledge base before it is approved

- Status: accepted (2026-12-12)
- Related: `app/knowledge_graph/compare.py`, `POST /api/v1/compare`, `INFER_DECLARED_EDITIONS`,
  `DocumentComparisonService`, migration `V4__upload_comparison.sql`, `ComparisonPanel.tsx`
- Builds on: ADR 0003 (review), ADR 0013 (who reviews), ADR 0016 (amendments), ADR 0020 (documents in force)

## Context

The person who uploads a file had to know whether it was already there, which document it
replaced and which articles it changed. The rules of the knowledge base find editions by
title and year only, so "Quy chế chi tiêu (bản ký lại)" and the text it replaced both stayed in
force. A copy was discovered after it had been approved.

## Decision

1. **The same file is refused at upload** by its SHA-256, whatever its name.
2. **Every processed version is compared** with all documents of the knowledge base and
   with the other versions waiting for review. No language model: word 5-gram overlap, titles,
   years, "thay thế …", "Sửa đổi Điều …". The same file always gets the same result and a
   confidential one never leaves the machine.
3. **The verdict is a suggestion.**

   | Verdict | Signs |
   |---|---|
   | Duplicate | at least 95% alike, no sentence says the same words with other numbers |
   | New edition | same name and a later year, or "thay thế <name>", or same name and added text |
   | Old edition | same name, an earlier year than the edition in force |
   | Amendment | names a document in its opening and lists "Sửa đổi / Bổ sung / Bãi bỏ Điều …" |
   | Unsure | at least 80% alike with none of the signs, or a near copy whose figures differ |
   | Own document | everything else |

   The thresholds are on the rule node `DUP_trung_lap` (`duplicate`, `similar`,
   `min_length_ratio`), the same ones `INFER_DUPLICATES` reads.
4. **A person settles it before approval.** The uploader or an administrator chooses; approval
   answers 409 until then. "Duplicate" withdraws the version. Only a document in force can be
   replaced. A result older than the last approval is measured again first.
5. **The choice takes effect on approval.** It is stored on the version row and travels with
   the chunks (`replaces`, `replaced_by`, `amends`, `standalone`); Cypher applies it. After each
   upload or deletion the copies, editions, amendments and facts are settled again, so
   removing the new edition puts the old one back in force.
6. **What the viewer may not read is not named.** Such an uploader learns that a match exists
   and cannot choose; an administrator decides.

## Measured on the 76 documents of the knowledge base

Each document was taken out and compared as if it had just been uploaded: 37 documents of
their own, 21 amendments, 13 duplicates, 2 new editions, 2 old editions, 1 unsure (the
charter filed as "Phụ lục … lần khác"). Nothing was wrongly called a duplicate. A comparison
takes about 1.5 s, of which 1.1 s loads the texts.

Overlap alone cannot decide: editions of the charter share 83–91% of their text and two
different amendments share 85%.

## Consequences

- The next version of a published document is compared but not held back: its place among
  the others was settled with its first version, and it keeps that relation.
- If the AI service cannot compare, the upload succeeds and the approval asks to compare again;
  choosing "own document" by hand goes on without it.
- A new edition that rewrites the text and has neither the same name nor "thay thế …" is seen
  as its own document. The uploader can still choose the document it replaces from the list of
  close ones (30% alike or more).
- The text is loaded from Neo4j for each comparison. With thousands of documents the shingles
  would have to be kept instead.
