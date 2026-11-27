"""Warm the service up right after start, so the first user does not pay for it.

Right after a start nothing is in memory: the embedding and reranker models
are not loaded, and Qdrant and Neo4j read their indexes from disk. Measured on
the 16 GB laptop, the first question then spent ~3 minutes in the graph step
alone (later ones: under 1 s). One retrieval run in the background - embed,
vector search, graph search, rerank, no LLM call, so no tokens - loads all of
it before anyone asks.
"""
import logging
import sys
import threading
import time

from app.config import settings

logger = logging.getLogger(__name__)

WARMUP_QUERY = "Vốn điều lệ và Hội đồng quản trị của công ty"


def warm_up() -> None:
    started = time.monotonic()
    try:
        from app.api.v1.chat import get_rag_service

        rag = get_rag_service()          # loads the models once (app/singleton.py)
        rag.retrieve_hits(WARMUP_QUERY, top_k=3, retrieval_mode="hybrid_rag" if settings.GRAPH_ENABLED else "flat_rag")
        logger.info("Warm-up finished in %.1f s", time.monotonic() - started)
        if settings.GRAPH_ENABLED:
            from app.knowledge_graph.service import backfill_chunk_embeddings

            embedded = backfill_chunk_embeddings(rag.retriever.embedding)
            if embedded:
                logger.info("Embedded %d graph chunks in %.1f s", embedded, time.monotonic() - started)
    except Exception as exc:  # a store still starting: the first question warms it instead
        logger.warning("Warm-up skipped after %.1f s: %s", time.monotonic() - started, exc)


def start_in_background() -> None:
    if not settings.AI_WARMUP_ON_START or "pytest" in sys.modules:
        return
    threading.Thread(target=warm_up, name="warm-up", daemon=True).start()
