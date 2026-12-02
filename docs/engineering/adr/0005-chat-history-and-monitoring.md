# ADR 0005 — Server-side chat history, feedback and AI monitoring

- Status: accepted (2026-11-27)
- Related: migration `V8__chat_history.sql`, `ChatHistoryService`, `AiMonitoringService`,
  Law 91/2025/QH15 (personal data), OWASP LLM01

## Context

Conversations lived only in the browser's localStorage: lost on another device,
invisible to quality review, and the conversation context sent to the model came
from the browser, so a forged earlier "assistant" turn could steer the answer.
Administrators had no view of refusals, latency, guardrail flags or ratings.

## Decision

- PostgreSQL stores each conversation (`chat_sessions`), each question and answer
  (`chat_messages`: status, model, latency, guardrail flags, 👍/👎) and each cited
  passage as it read at the time (`chat_citations`: chunk, document, version,
  snippet, source, authority). A citation can be re-read even after the document
  gets a new version or is retired.
- `/api/ai/chat` goes through `ChatHistoryService`: the context sent to the AI is
  rebuilt from the stored history (last two questions and answers); history sent
  by the browser is ignored.
- A user reads, rates and deletes only their own conversations (others' look
  missing: 404). Retention: `app.chat.retention-days` (365), purged nightly.
- The AI audit log masks e-mails, phone numbers and ID/account numbers
  (`PiiMasker`) and stores the guardrail flags.
- `/api/ai/monitoring` (ADMIN): questions, refusal rate, average/p95 latency,
  errors, rate limiting, flagged requests, ratings, the most frequent unanswered
  questions (documents to add) and the most cited documents.

## Consequences

- The browser cache stays as a convenience; the server is the record.
- Unanswered questions and 👎 answers are the input for new benchmark questions
  and new documents (human-reviewed; never AI answers fed back into the KB).
- Personal data in a user's own history is kept as written and deleted with it;
  administrators see masked text only.
