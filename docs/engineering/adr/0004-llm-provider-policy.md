# ADR 0004 — Which LLM providers may read which documents

- Status: accepted (2026-11-27); the provider list is the data owner's decision
- Related: ADR 0003, `ai-service/app/llm_policy.py`, Law 91/2025/QH15 on
  personal data protection (in force 2026-01-01), Law 134/2025/QH15 on AI
  (in force 2026-03-01), OWASP LLM02

## Context

The answer path sends the question and the cited passages to an LLM. The
fallback chain mixes providers with different terms: paid APIs, free tiers that
may keep or train on prompts, and servers in several countries. Sending internal
documents, or personal data inside them, abroad is a cross-border transfer that
Law 91/2025 requires to be assessed before it happens.

## Decision

Each document's `sensitivity` decides which providers may read passages from it;
the strictest label among the passages of one answer wins, and a passage without
a label counts as internal. The mapping is configuration
(`LLM_ALLOWED_PROVIDERS`), default:

| Sensitivity | Allowed providers (default) | Why |
|---|---|---|
| `mat` (confidential) | `local` (Ollama on the company machine) | the text never leaves the machine |
| `noi_bo` (internal) | `local`, `groq`, `gemini`, `anthropic`, `openai` | main providers; free tiers that may keep prompts (OpenRouter free) and providers not yet assessed (DeepSeek) excluded |
| `cong_khai` (public) | any | already public |

The text of an IT ticket counts as `noi_bo`, for the automatic classification as
well as for the outside help of ADR 0017, and is masked first.

No allowed provider: the answer is the verbatim excerpt (extractive), flagged
`policy:no_llm_for_<label>`; below the evidence gate (LLM rescue) it is a refusal.

## Consequences

- With the current `.env` (Groq + Gemini keys), internal documents are answered
  by Groq/Gemini; OpenRouter and DeepSeek only see public pages.
- A `mat` document is answered verbatim until a local model is configured
  (`docker compose --profile local-llm up -d ollama`, `LLM_BASE_URL`).
- Before production use with real employee data: run the cross-border transfer
  impact assessment for every provider in the `noi_bo` list (legal sign-off),
  and record the AI system's risk level under Law 134/2025.

## Alternatives considered

- One provider for everything: simplest, but either every answer leaves the
  machine or every answer runs on a small local model.
- Filtering by user role instead of document label: the risk is in the text
  sent, not in who asks.
