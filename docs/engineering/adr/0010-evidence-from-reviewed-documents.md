# ADR 0010 — Evidence only from reviewed documents; contextual embeddings measured

- Status: accepted (2026-11-29)
- Related: `retriever.py` (Qdrant filter), `scripts/31_reembed.py`,
  `EMBED_SECTION_CONTEXT`, ADR 0003 (review gate)

## Context

Qdrant held 152 points `DOC-001-CHUNK-*`: a debug bootstrap copy of the charter
loaded straight into the collection, never through the backend. They had no
title, no labels, no document code and no review. Their stored vectors were
precomputed and weak, so they rarely surfaced. When every vector was
recomputed (below), they were embedded properly and began to outrank the
reviewed charter: "Hội đồng Quản trị gồm bao nhiêu thành viên?" cited
`DOC-001-CHUNK-0102`, and the quality gate fell to 91/100.

Deleting the points (or restoring a snapshot) was refused by the automation's
permission policy and is left to the operator.

## Decision

1. **Only documents ingested by the backend are evidence.** Every Qdrant search
   excludes points without `document_code`. The backend writes it with every
   reviewed, labelled version; exactly the 152 debug points lack it. This holds
   with or without a scope or role filter, and makes the review gate of
   ADR 0003 true for the vector store as well, not only for what the backend
   sends.
2. **Contextual embeddings stay off.** `EMBED_SECTION_CONTEXT` embeds a chunk as
   `"<document> › <section path>\n<text>"` in Qdrant and Neo4j alike;
   `scripts/31_reembed.py --context on|off` recomputes both stores. Measured
   with the filter above (same questions, no LLM, same stores):

   | | context off | context on |
   |---|---|---|
   | agent R@5 / pass | 0.929 / 0.93 | 0.929 / 0.93 |
   | hybrid R@5 / pass | 0.953 / 0.86 | 0.953 / 0.86 |
   | quality gate | 93/100 | 93/100 |
   | tabs | identical | identical |

   No gain, so the default stays off and the stores were re-embedded without
   context. The first run (without the filter) looked worse (91/100); that
   drop came from the debug points, not from the context.

## Consequences

- The debug points no longer affect answers, but they still occupy the
  collection. Operator action, after a snapshot:
  `POST /collections/enterprise_documents/points/delete` with filter
  `document_id = DOC-001`.
- q014 ("chia sẻ mật khẩu" asked, "chia sẻ bí mật chứng thực" written) is a
  vocabulary gap the small E5 model does not bridge, with or without context.
  Remaining options: a larger multilingual embedding model, or an alias
  "bí mật chứng thực" → "mật khẩu" used for query expansion.
- Anything written to Qdrant outside the backend is invisible to the assistant
  by design.
