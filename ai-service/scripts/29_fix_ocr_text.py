"""Apply the OCR phrase corrections (app/ocr_correction.py) to text already in the KB.

    docker compose exec ai-service python scripts/29_fix_ocr_text.py            # dry run
    docker compose exec ai-service python scripts/29_fix_ocr_text.py --apply    # write

New uploads are corrected while they are read; this repairs what was ingested
before. Neo4j chunks are rewritten in place: the chunk id stays the same (it is
a hash of the original text, and the benchmark refers to it), the text changes
and the embedding is recomputed for the changed chunks only.

Uploaded documents (Qdrant + PostgreSQL) are not rewritten here: their text and
word boxes live in the backend, so they are re-read with "Lập chỉ mục lại" on
the document page; the dry run lists how many of their chunks would change.
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.api.v1.chat import get_rag_service  # noqa: E402
from app.config import settings  # noqa: E402
from app.knowledge_graph.enrich import embed_chunks  # noqa: E402
from app.knowledge_graph.service import get_store  # noqa: E402
from app.ocr_correction import correct_text  # noqa: E402
from app.qdrant_service import QdrantService  # noqa: E402

BATCH = 200


def graph_changes(store):
    rows = store._run(
        "MATCH (d:Document)-[:HAS_CHUNK]->(c:Chunk) WHERE c.text IS NOT NULL "
        "RETURN c.chunk_id AS chunk_id, c.text AS text, d.title AS title"
    )
    changes, per_document, fixes = [], Counter(), 0
    for row in rows:
        text, count = correct_text(row["text"])
        if count:
            changes.append({"chunk_id": row["chunk_id"], "text": text})
            per_document[row["title"]] += count
            fixes += count
    return len(rows), changes, per_document, fixes


def upload_changes():
    qdrant = QdrantService()
    offset, chunks, changed, per_document = None, 0, 0, Counter()
    while True:
        points, offset = qdrant.client.scroll(
            collection_name=settings.QDRANT_COLLECTION, limit=256, offset=offset,
            with_payload=["content", "title", "document_id"], with_vectors=False,
        )
        for point in points:
            chunks += 1
            _, count = correct_text((point.payload or {}).get("content", ""))
            if count:
                changed += 1
                payload = point.payload or {}
                per_document[f"{payload.get('title')} ({payload.get('document_id')})"] += count
        if offset is None:
            return chunks, changed, per_document


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="write the corrected text to Neo4j")
    args = parser.parse_args()

    store = get_store()
    total, changes, per_document, fixes = graph_changes(store)
    print(f"Neo4j: {len(changes)}/{total} chunks change, {fixes} words corrected")
    for title, count in per_document.most_common(15):
        print(f"   {count:5}  {title}")

    chunks, changed, uploads = upload_changes()
    print(f"Uploads (Qdrant): {changed}/{chunks} chunks would change; re-index these documents:")
    for title, count in uploads.most_common(15):
        print(f"   {count:5}  {title}")

    if not args.apply:
        print("Dry run: nothing written. Add --apply to rewrite the Neo4j chunks.")
        return 0
    for start in range(0, len(changes), BATCH):
        store._run(
            "UNWIND $rows AS row MATCH (c:Chunk {chunk_id: row.chunk_id}) "
            # text_raw keeps the OCR output, so the change can be undone:
            # MATCH (c:Chunk) WHERE c.text_raw IS NOT NULL
            # SET c.text = c.text_raw, c.embedding = null REMOVE c.text_raw
            "SET c.text_raw = coalesce(c.text_raw, c.text), c.text = row.text, c.embedding = null",
            rows=changes[start:start + BATCH],
        )
    embedded = embed_chunks(store, get_rag_service().retriever.embedding)
    print(f"Rewrote {len(changes)} chunks, re-embedded {embedded}. Then clear the caches:")
    print("  docker compose restart ai-service")
    print("  docker compose exec redis redis-cli INCR ai:answers:version   # cached answers (ADR 0007)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
