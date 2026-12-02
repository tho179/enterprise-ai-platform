"""Copy document labels from PostgreSQL (the source of truth) to Qdrant and Neo4j.

    docker compose exec -T postgres psql -U admin -d enterprise_ai_db -tAc \
      "select json_object_agg(id, json_build_object('authority', authority, \
       'domain', domain, 'sensitivity', sensitivity)) from documents" \
      | docker compose exec -T ai-service python scripts/28_sync_labels.py

A repair job (ADR 0003): the backend sends the labels with every ingest, so this
is needed only for chunks ingested before the labels existed, or to fix drift.
It rewrites payload fields only: no re-embedding, no change to the chunks.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from qdrant_client.models import FieldCondition, Filter, MatchValue  # noqa: E402

from app.config import settings  # noqa: E402
from app.knowledge_graph.service import get_store  # noqa: E402
from app.qdrant_service import QdrantService  # noqa: E402

FIELDS = ("authority", "domain", "sensitivity")


def main() -> int:
    labels = json.loads(sys.stdin.read() or "{}")
    if not labels:
        print("No labels on stdin.")
        return 1
    qdrant = QdrantService()
    store = get_store()
    for document_id, values in labels.items():
        payload = {field: values[field] for field in FIELDS if values.get(field)}
        qdrant.client.set_payload(
            collection_name=settings.QDRANT_COLLECTION,
            payload=payload,
            points=Filter(must=[FieldCondition(key="document_id", match=MatchValue(value=document_id))]),
        )
        rows = store._run(
            "MATCH (d:Document {doc_id: $id}) SET d += $labels RETURN count(d) AS n",
            id=document_id, labels=payload,
        )
        print(f"{document_id}: qdrant payload set, neo4j documents {rows[0]['n'] if rows else 0} | {payload}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
