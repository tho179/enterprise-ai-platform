# ADR 0014 — The ingestion_tasks table is the ingestion queue; research endpoints behind a flag

- Status: accepted (2026-11-29)
- Related: `IngestionQueue`, `IngestionService.process` / `publish`,
  `IngestionTaskEntity.Kind`, migration `V12__ingestion_task_kind.sql`,
  `app.ingestion.sweep-interval-ms`; ai-service `RESEARCH_API_ENABLED`

## Context

Parsing, chunking and publishing ran through `@Async("ingestionExecutor")`, a
thread pool whose queue lives in memory (4 workers, 50 waiting). Two failures
followed from that:

- A backend restart while a task ran or waited (a deploy, an out-of-memory kill)
  left the task and its version `PROCESSING` for good. Such a document could be
  neither deleted, given a new version, nor retried: retry accepts `FAILED` only.
- With the pool full, the `@Async` call threw `TaskRejectedException` inside
  `upload`, whose error path deleted the stored file while the version row stayed
  `PROCESSING` and pointed at it.

Separately, ai-service served its research endpoints (`/eval/*`,
`/knowledge-graph/*` loaders and stats) next to the production API, though the
backend never calls them.

## Decision

1. **The table is the queue.** A task row is written `PROCESSING` with its job
   (`kind`: `PROCESS`, `REINDEX`, `PUBLISH`) before any worker sees it.
   `IngestionQueue.submit` hands it to the pool and remembers which tasks the
   pool holds. A full pool is no error: the row simply waits.
2. **Sweep.** At startup and every minute (`app.ingestion.sweep-interval-ms`),
   `IngestionQueue.sweep` submits every `PROCESSING` task the pool does not hold.
   Only the newest task of a version runs; an older one, or one whose version is
   no longer `PROCESSING`, is closed as `FAILED` with a note.
3. **Jobs can run twice.** `process` deletes the version's chunks before saving
   new ones (`chunk_id` is unique), and only `REINDEX` drops the version's
   vectors. Publishing upserts by chunk id, so a repeat writes the same points.
4. **Research endpoints off in compose.** `RESEARCH_API_ENABLED` (default `true`
   for tests and the CLI, `false` in `docker-compose.yml`) decides whether
   `/eval` and `/knowledge-graph` are mounted.

## Consequences

- No task is lost to a restart or a busy pool; the worst case is a re-run of a
  job that was cut short (OCR is repeated for an interrupted `PROCESS`).
- One backend instance is assumed. Two instances would both sweep the same rows;
  that would need row claiming (`SELECT … FOR UPDATE SKIP LOCKED`) or a broker.
- Swagger demos of the research endpoints need `RESEARCH_API_ENABLED=true` in `.env`.
