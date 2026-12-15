# ADR 0019 — Circuit breakers and distributed tracing

- Status: accepted (2026-12-12)
- Related: `platform-common` (`ServiceClients`, `CircuitBreakerInterceptor`,
  `TraceHeader`, `TracingConfig`), `api-gateway` (`UnavailableService`),
  `ai-service/app/observability.py`, compose profile `tracing`

## Context

With several services a request can fail in more places. Two things were missing:
a service that hangs made every caller wait for a timeout, and `X-Request-Id`
tied log lines of one HTTP request together but ended at RabbitMQ.

## Decision

### Circuit breakers

| Where | Guards | Opens when | Retries |
|---|---|---|---|
| api-gateway, one per route | the service behind the route | half of the last 10 calls (at least 5) could not connect or timed out | 2 trial requests after 10 s |
| api-gateway, account check | identity-service | same | same |
| `AiGatewayClient` | ai-service, for calls a person waits for | same | 2 trial calls after 30 s |

- An error status is an answer and does not count: a service that returns 500
  for one request still serves the others.
- While a route is open the gateway answers `503` with a message a person can
  read; the other routes are not affected.
- A refused call in `AiGatewayClient` is an `IOException`, like the connection
  failure it stands for, so the callers' existing handling covers both.
- Not guarded: document ingestion (it runs in the background and is retried,
  ADR 0014), the startup loads (events follow), and the notification WebSocket
  (a connection stays open for hours and is no measure of a trial request).

### Tracing

- Micrometer with OpenTelemetry, W3C `traceparent`. The trace starts at the
  gateway and goes through every HTTP call.
- **Through the outbox.** An event leaves later, from the relay's thread, so
  `EventPublisher` stores the `traceparent` in the envelope and `OutboxRelay`
  sends it as a header. The consumer's work appears under the request that
  caused it.
- Every log line carries the trace id, also in ai-service, whether or not spans
  are collected.
- Spans are collected only with `TRACING_ENABLED=true` and
  `docker compose --profile tracing up -d` (Jaeger, http://localhost:16686).
  Spring Boot's own switch `management.tracing.export.enabled=false` also stops
  the trace from being passed on, so only the OTLP exporter is switched.

## Measured (2026-12-11, whole stack in Docker on one laptop)

- work-service stopped: the first five requests waited 1 to 5 s each, the
  following ones were answered in 0.03 s. Leave requests kept working.
- A leave request approved while work-service was stopped reached it after it
  started again.
- work-service answered through the gateway 12 s after its container started.

## Consequences

- The breaker's state is kept per instance, in memory.
- Jaeger keeps its traces in memory: they are gone after a restart.
- ai-service writes the trace id to its log but does not send spans of its own;
  its time shows as the caller's span.
