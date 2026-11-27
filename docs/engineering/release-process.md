# Release process

How a change goes from a branch to `main`. Every step is required; a skipped
step is written in the pull request with the reason.

## 1. Branch and commits

- Branch from `main`: `feature/<topic>`, `bugfix/<topic>`, `docs/<topic>`.
- One logical change per commit, message in the repository style
  (`feat(rag): ...`, `fix(backend): ...`, `docs(thesis): ...`), body explaining why.
- Never commit `.env`, `secrets/`, `backups/`, `certs/*.pem` (all git-ignored).

## 2. Local checks before pushing

| Part | Command | Must be |
|---|---|---|
| AI service | `docker compose exec ai-service python -m pytest tests/ -q` | all pass |
| Backend | `cd backend && ./mvnw -B test` (needs a Postgres, see CI job) | all pass |
| Frontend | `cd frontend && npm run lint && npm test && npm run build` | no lint error, tests pass, build ok |
| Quality gate | `docker compose exec ai-service python scripts/26_quality_gate.py` | `QUALITY GATE PASSED` |

The quality gate runs the 100-question KB benchmark (no LLM, deterministic)
against the floors in `ai-service/data/eval/quality_gate.json`. A floor is
raised when a change improves a group and is **never lowered** to let a change
through; a lower floor needs its own reviewed pull request that explains why.

## 3. Pull request

- CI (`.github/workflows/ci.yml`) runs the three suites; all checks green.
  CI has no indexed corpus, so tests marked `integration` are skipped there
  and the quality gate is run locally (step 2) and pasted into the PR.
- The PR description lists: what changed, why, the quality gate output, risks,
  and how to roll back.
- One reviewer approves. Changes to `app/guardrails.py`, `app/llm_policy.py`,
  the role filter, `SYSTEM_PROMPT` or the gates (`RERANK_GATE`, `ANCHOR_GATE`,
  `LLM_RESCUE_GATE`) need the security checklist below as well.

Branch protection on `main` (GitHub → Settings → Branches): require the CI
checks and one approval, no direct pushes.

## 4. Security checklist (changes to the AI path)

- [ ] `tests/test_guardrails.py` still passes and covers the change.
- [ ] No document text reaches the LLM outside the `<tai_lieu>` fence.
- [ ] The role filter is applied on every retrieval path (Qdrant and Cypher).
- [ ] Data sensitivity is respected by the LLM gateway (no confidential or
      internal document text to a provider not approved for it).
- [ ] No secret, stack trace or internal URL in an error returned to a client.

## 5. Versions and reproducibility

- Python packages: `ai-service/requirements.lock.txt` (exact versions; torch pinned
  in the Dockerfile). Regenerate it from a tested image:
  `docker compose exec ai-service pip freeze --exclude-editable` (drop torch/pip).
- Models: Hugging Face revisions pinned in `app/config.py` (`PINNED_MODEL_REVISIONS`).
  Changing the embedding model means re-embedding Qdrant and the Neo4j chunks.
- Images: exact versions or digests in `docker-compose.yml`; databases are pinned
  to the version their volumes were written with.

## 6. Deploy and roll back

1. `.\scripts\data-volumes.ps1 backup` (volumes) before any change to data or schema.
2. `docker compose build && docker compose up -d`; Flyway applies new migrations.
3. Smoke test: log in, ask one question with a citation, open the cited PDF.
   After a change to prompts, the LLM chain or the provider policy, or a script
   that edits the KB directly, drop cached answers (ADR 0007):
   `docker compose exec redis redis-cli INCR ai:answers:version`.
4. Evaluation numbers for a report: `scripts/25_eval_by_group.py --tag <yyyymmdd>`
   writes new files and keeps the results quoted in the thesis.
5. Roll back: check out the previous tag, `docker compose up -d --build`, and
   `.\scripts\data-volumes.ps1 restore` if a migration changed data.

## 7. Secrets

LLM API keys can run as Docker secrets instead of `.env` variables:
`scripts/llm-keys-to-secrets.ps1` once, then
`docker compose -f docker-compose.yml -f docker-compose.secrets.yml up -d`.
Rotate a key at the provider, replace the file in `secrets/`, restart ai-service.
