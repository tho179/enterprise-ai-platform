# ADR 0002 — Security baseline for the AI assistant

- Status: accepted (recorded 2026-11-28; implemented in commit 95f5767)
- Related: `ai-service/app/guardrails.py`, `AiGatewayService`, `.github/workflows/ci.yml`,
  `scripts/26_quality_gate.py`, `docs/engineering/release-process.md`,
  OWASP Top 10 for LLM Applications 2025

## Context

The assistant reads company documents and sends parts of them to external
LLMs. Its inputs (questions, uploaded documents) are untrusted; its output is
read as company guidance.

## Decision

- **Input limits and field whitelist.** The backend forwards only known
  fields, caps the question (2 000 chars) and history (8 turns × 2 000 chars,
  `user`/`assistant` only) and sets the user's roles itself. The ai-service
  enforces the same limits.
- **Prompt-injection defence (LLM01).** Retrieved passages are fenced in
  `<tai_lieu>` blocks and the system prompt treats them as data; questions are
  scanned for injection patterns, which are flagged, audited and never cached.
- **Service boundary.** The ai-service is bound to localhost and requires
  `X-Internal-Token`; errors returned to clients are generic.
- **Secrets.** Keys live in `.env` (not in git) or Docker secrets
  (`/run/secrets/NAME`, `NAME_FILE`); `scripts/llm-keys-to-secrets.ps1` moves them.
- **Supply chain (LLM03).** Python dependencies locked
  (`requirements.lock.txt`), model revisions pinned by commit hash, container
  images pinned by digest or data version.
- **Quality gate.** CI runs the unit tests of the three components; a release
  runs `scripts/26_quality_gate.py` against the live stores with per-group
  floors (`data/eval/quality_gate.json`), including out-of-scope refusals.

## Consequences

- An LLM provider change or a retrieval change cannot ship if a question
  group falls below its floor.
- Pattern-based injection detection is a tripwire, not a guarantee: the
  fencing, the evidence policy and the verifier are the actual controls.
