# ADR 0015 — Four services with their own databases, one gateway, events through RabbitMQ

- Status: accepted (2026-11-29); amends ADR 0001 (one backend in front of ai-service);
  amended by ADR 0018 (work-service) and ADR 0019 (circuit breakers, tracing)
- Related: `backend/` (Maven modules), `platform-common`, `api-gateway`,
  `docker-compose.yml`, `deploy/postgres/init`, `scripts/split-database.ps1`

## Context

The Java backend was one Spring Boot application over one PostgreSQL database:
accounts, documents, the assistant, leave, tickets, notifications and reports
shared every table and were deployed together. The code was already grouped by
feature, and few of the groups reached into each other: the document review
told reviewers through the notification classes and cleared the assistant's
answer cache directly; leave, tickets and reports read the `users` table.

## Decision

### Services

| Service | Owns | Database | Port |
|---|---|---|---|
| identity-service | accounts, sign-in, profiles; signs tokens | identity_db: `users` | 8081 |
| document-service | documents, versions, review, ingestion pipeline | document_db: `documents`, `document_versions`, `document_chunks`, `ingestion_tasks` | 8082 |
| assistant-service | questions to ai-service, chat history, answer cache, AI audit | assistant_db: `ai_audit_logs`, `chat_*`, `qa_suggestions` (+ Redis) | 8083 |
| workplace-service | leave, approvals, IT tickets, notifications (+ WebSocket), reports | workplace_db: `leave_requests`, `it_tickets`, `approvals`, `notifications`, `user_directory` | 8084 |
| api-gateway | routes, request ids, account check | — | 8080 (published) |
| ai-service (unchanged) | extraction, retrieval, LLM | Qdrant, Neo4j | 8001 |

Leave, approvals, tickets, notifications and reports stay together: they share
the approval log and the manager rule, and splitting them would turn one
transaction into several remote calls.

Each service is its own Spring Boot application with its own login and database
on the shared PostgreSQL server; a login cannot open another service's database.
`platform-common` is a library, not a service: token verification, the error
format, the internal token, and the event outbox and inbox.

### Who is calling

identity-service signs a token with `sub` (e-mail), `uid`, `name` and `role`.
Every service verifies it and reads the caller from these claims, without a
database lookup.

The account may change after the token is issued, so api-gateway asks
identity-service on every request that carries a token
(`GET /internal/auth/check`). It answers 401 when the account is gone or locked,
when the password changed after the token was issued, or when the role changed,
and 403 `PASSWORD_CHANGE_REQUIRED` while an administrator-set password waits to
be replaced (ADR 0012). The gateway relays that answer unchanged. A lock or role
change therefore still takes effect on the very next request, as in the monolith.

### Between services

- **Synchronous, internal:** `/internal/**` carries the `X-Internal-Token` that
  ai-service already required. The gateway has no route to these paths and drops
  the header if a caller sends it.
- **Events:** RabbitMQ topic exchange `enterprise.events`, payloads in
  `platform-common` `Events`:

| Event | From | To | Effect |
|---|---|---|---|
| `user.upserted` | identity | workplace | the account copy (`user_directory`) takes the account's current state |
| `document.index-changed` | document | assistant | cached answers are dropped (ADR 0007) |
| `notification.requested` | document | workplace | reviewers are told a version waits (ADR 0003) |

- **Outbox:** an event is written to `outbox_events` in the transaction of the
  change it reports. `OutboxRelay` sends it every second, in order, so a change
  is never committed without its event and a stopped broker loses nothing.
- **Inbox:** delivery is at least once, so a consumer whose effect is not
  idempotent records the event id in `processed_events` within its own
  transaction. Notifications use it; the account copy and the cache do not need
  it, since they rewrite the full state or drop everything.
- **Failures:** a handler is retried 5 times with backoff. After that the message
  goes to `<queue>.dlq`, where it can be inspected in the management UI, and is
  not redelivered for ever.
- **The account copy** is also reloaded from `GET /internal/users` at startup,
  and an e-mail not yet in it is fetched on demand. A copy that missed events
  while its service was down therefore catches up.

### Data

Each service's `V1__tables_from_the_monolith.sql` is its tables exactly as they
stood at the split. `scripts/split-database.ps1` copies the monolith's tables
with their rows into the new databases and checks the row counts; Flyway then
baselines those databases at 1 and applies only the later migrations. In
workplace_db, V3 turns the copied `users` into `user_directory`, without
passwords. The monolith's database is left untouched.

## Consequences

- Each service can be built, tested, deployed and restarted on its own, and a
  fault in one (a stuck OCR, say) no longer takes accounts or leave down with it.
- Five JVMs instead of one: about 1.5 GB of memory instead of 768 MB.
- Reports that need data from two services must ask both; today none does.
- Tokens are HMAC-signed with a secret every service holds, so any service could
  mint one. Signing with a private key that only identity-service holds (RS256
  and a JWKS endpoint) is the next step if a service is ever run by another team.
- One machine and one instance per service are still assumed. The ingestion
  sweep (ADR 0014) needs row claiming before document-service can run twice.
