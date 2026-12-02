"""Recompute every chunk embedding in Qdrant and Neo4j the same way.

    docker compose exec ai-service python scripts/31_reembed.py --context on    # "<doc> › <path>\\n<text>"
    docker compose exec ai-service python scripts/31_reembed.py --context off   # text only (before)

Run after changing EMBED_SECTION_CONTEXT, and set the variable to match, or
new uploads are embedded differently from the rest. Only vectors change: ids,
payloads, chunk text and the benchmark gold stay as they are. Snapshot Qdrant
first; `--context off` restores the previous vectors exactly.
Then: docker compose restart ai-service; redis-cli INCR ai:answers:version.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from qdrant_client.models import PointVectors  # noqa: E402

from app.config import settings  # noqa: E402
from app.embedding_service import EmbeddingService, passage_text  # noqa: E402
from app.knowledge_graph.service import get_store  # noqa: E402
from app.qdrant_service import QdrantService  # noqa: E402

BATCH = 64


def reembed_qdrant(embedder: EmbeddingService, contextual: bool) -> int:
    qdrant = QdrantService()
    offset, total = None, 0
    while True:
        points, offset = qdrant.client.scroll(
            collection_name=settings.QDRANT_COLLECTION, limit=BATCH, offset=offset,
            with_payload=["content", "title", "section_path"], with_vectors=False,
        )
        if points:
            texts = [passage_text((p.payload or {}).get("content", ""), (p.payload or {}).get("title"),
                                  (p.payload or {}).get("section_path"), contextual=contextual)
                     for p in points]
            vectors = embedder.embed_documents(texts)
            qdrant.client.update_vectors(
                collection_name=settings.QDRANT_COLLECTION,
                points=[PointVectors(id=p.id, vector=v) for p, v in zip(points, vectors)],
            )
            total += len(points)
        if offset is None:
            return total


def reembed_graph(embedder: EmbeddingService, contextual: bool) -> int:
    store = get_store()
    rows = store._run(
        "MATCH (c:Chunk) WHERE c.text IS NOT NULL OPTIONAL MATCH (d:Document)-[:HAS_CHUNK]->(c) "
        "WITH c, head(collect(d.title)) AS title "
        "RETURN c.chunk_id AS chunk_id, c.text AS text, title, c.section_path AS section_path"
    )
    for start in range(0, len(rows), BATCH):
        batch = rows[start:start + BATCH]
        vectors = embedder.embed_documents([
            passage_text(r["text"], r.get("title"), r.get("section_path"), contextual=contextual)
            for r in batch
        ])
        store.set_chunk_embeddings([{"chunk_id": r["chunk_id"], "embedding": v} for r, v in zip(batch, vectors)])
    return len(rows)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--context", choices=["on", "off"], required=True)
    args = parser.parse_args()
    contextual = args.context == "on"
    if contextual != settings.EMBED_SECTION_CONTEXT:
        print(f"Note: EMBED_SECTION_CONTEXT is {settings.EMBED_SECTION_CONTEXT}; set it to "
              f"{contextual} so new uploads match.")
    embedder = EmbeddingService()
    started = time.time()
    print(f"Qdrant: {reembed_qdrant(embedder, contextual)} points re-embedded", flush=True)
    print(f"Neo4j: {reembed_graph(embedder, contextual)} chunks re-embedded", flush=True)
    print(f"done in {time.time() - started:.0f} s (context {args.context})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
