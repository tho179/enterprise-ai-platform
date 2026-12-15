"""Fair KB ablation: a Qdrant collection that holds every source, not only uploads.

    docker compose exec ai-service python scripts/32_build_fair_collection.py
    docker compose exec -e QDRANT_COLLECTION=eval_all_sources ai-service \
        python scripts/25_eval_by_group.py --tag fair

The production collection holds only the documents uploaded through the backend;
the 35 PDF of KB1 and the 10 web pages of KB2 live only in Neo4j. Compared with
that, "no KB" (flat_rag) fails every KB1/KB2 question because it never sees those
documents, which measures the data, not the graph. This script copies the
production collection into a separate one (the live collection is only read)
and adds every current, non-duplicate KB1/KB2 chunk with the E5 vector Neo4j
already holds (Chunk.embedding: same model, same passage text as Qdrant,
app/knowledge_graph/enrich.py), so flat_rag can find the same documents the
graph can.
"""
from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from qdrant_client import QdrantClient  # noqa: E402
from qdrant_client.models import Distance, PointStruct, VectorParams  # noqa: E402

from app.config import settings  # noqa: E402
from app.knowledge_graph.service import get_store  # noqa: E402

KB_CHUNKS = """
MATCH (d:Document)-[:HAS_CHUNK]->(c:Chunk)
WHERE d.source_type IN ['pdf', 'web']
  AND coalesce(d.is_current, true) AND d.duplicate_of IS NULL
  AND c.embedding IS NOT NULL AND c.text IS NOT NULL
RETURN c.chunk_id AS chunk_id, c.text AS content, c.embedding AS vector,
       c.page_start AS page_start, c.page_end AS page_end, c.section_path AS section_path,
       d.doc_id AS document_id, d.title AS title, d.document_type AS document_type,
       d.authority AS authority, d.domain AS domain, d.sensitivity AS sensitivity,
       d.allowed_roles AS allowed_roles, d.source_type AS source_type
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", default="eval_all_sources")
    args = parser.parse_args()
    source = settings.QDRANT_COLLECTION
    if args.target == source:
        raise SystemExit("the target must not be the production collection")

    client = QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY or None, timeout=60.0)
    size = client.get_collection(source).config.params.vectors.size
    if client.collection_exists(args.target):
        client.delete_collection(args.target)
    client.create_collection(args.target, vectors_config=VectorParams(size=size, distance=Distance.COSINE))

    copied, offset = 0, None
    while True:
        points, offset = client.scroll(source, limit=256, offset=offset, with_payload=True, with_vectors=True)
        if points:
            client.upsert(args.target, [PointStruct(id=p.id, vector=p.vector, payload=p.payload) for p in points])
            copied += len(points)
        if offset is None:
            break

    rows = get_store()._run(KB_CHUNKS)
    by_source: dict = {}
    batch = []
    for row in rows:
        if len(row["vector"]) != size:
            raise SystemExit(f"{row['chunk_id']}: vector size {len(row['vector'])}, expected {size}")
        by_source[row["source_type"]] = by_source.get(row["source_type"], 0) + 1
        payload = {key: row[key] for key in (
            "chunk_id", "content", "page_start", "page_end", "section_path", "document_id",
            "title", "document_type", "authority", "domain", "sensitivity", "source_type")}
        payload["allowed_roles"] = row["allowed_roles"] or ["*"]
        # retriever.search skips points without a document code (ADR 0003).
        payload["document_code"] = row["document_id"]
        batch.append(PointStruct(id=str(uuid.uuid5(uuid.NAMESPACE_URL, row["chunk_id"])),
                                 vector=row["vector"], payload=payload))
        if len(batch) == 256:
            client.upsert(args.target, batch)
            batch = []
    if batch:
        client.upsert(args.target, batch)

    total = client.count(args.target, exact=True).count
    print(f"{args.target}: {copied} points copied from {source}, KB chunks added {by_source}, total {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
