# ADR 0001 — Hybrid GraphRAG with a rule-based agent, answers only with evidence

- Status: accepted (recorded 2026-11-28; the decision predates the ADR series)
- Related: `ai-service/app/rag_service.py`, `retriever.py`, `answer_policy.py`,
  `agent/`, `knowledge_graph/`, `docs/engineering/evaluation/graphrag.md`

## Context

Employees ask about internal regulations (charter, HR rules, IT security
policy) and expect an answer they can trust and check. The documents are
Vietnamese, often scanned PDFs, with a legal structure (Chương, Điều, Khoản)
and many cross-references and synonyms (HĐQT = Hội đồng Quản trị). A wrong
answer that sounds right is worse than no answer.

## Decision

1. **Two services.** The backend (Spring Boot) owns identity, roles, document
   lifecycle, history and audit; the ai-service (FastAPI) owns extraction,
   retrieval and generation. The ai-service listens on localhost only and
   accepts calls carrying the internal token; it never decides who the user is.
2. **Hybrid retrieval.** Dense vectors (multilingual E5, Qdrant and Neo4j),
   full-text with accent folding, entity lookup through an ontology of
   concepts and aliases, and graph expansion (same article, references) are
   fused by reciprocal rank and re-scored by a multilingual cross-encoder.
3. **Evidence policy before generation.** `answer_policy.select_evidence`
   keeps a passage only when it has the kind of information asked (a count, a
   period, a ratio, an article, a list) and clears a score gate. No passage,
   no answer: the assistant refuses rather than guesses.
4. **Rule-based agent.** A transparent agent (perception → rules R1–R9 →
   action) picks the mode per question (KB attribute, article lookup, vector,
   hybrid, retry, refuse) and records each step, so every answer can be
   explained.
5. **LLM as writer, not source.** The LLM writes from fenced passages only and
   a second call verifies the answer against them; with no LLM available the
   answer is extractive. Every answer carries citations to document, section
   and page.

## Alternatives rejected

- Vector-only RAG: misses exact articles and numbers, and has no structure to
  explain an answer (ablation in `docs/engineering/evaluation/graphrag.md`).
- LLM agent with free tool use: harder to audit, non-deterministic, more
  prompt-injection surface.
- Fine-tuning a model on the documents: no citations, stale on every change.

## Consequences

- Retrieval quality is measured by a 100-question benchmark and a quality gate
  in CI (ADR 0002); a refusal is counted correct only for out-of-scope questions.
- More moving parts (two stores, two services) than a single RAG script; the
  stores are rebuildable indexes, PostgreSQL and the original files are the record.
