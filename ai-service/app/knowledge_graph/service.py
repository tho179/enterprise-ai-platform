"""Bridge between the request path and Neo4j.

The graph is optional: every helper degrades to a no-op when Neo4j is off or
unreachable, so uploads and vector-only chat keep working.
"""
from __future__ import annotations

import logging
import re
import threading
import time
from typing import Any, Dict, Iterable, List, Optional

from app import document_scope
from app.answer_policy import _content_tokens
from app.config import settings
from app.embedding_service import fold_text
from app.knowledge_graph.enrich import embed_chunks, enrich_entities
from app.knowledge_graph.extract import build_record_from_ingest_chunks, extract_entities
from app.knowledge_graph.pipeline import KB
from app.knowledge_graph.store import Neo4jStore

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_store: Optional[Neo4jStore] = None
_disabled_until = 0.0


def get_store() -> Neo4jStore:
    """Return one shared driver, creating the schema on first use."""
    global _store
    with _lock:
        if _store is None:
            store = Neo4jStore(
                uri=settings.NEO4J_URI,
                user=settings.NEO4J_USER,
                password=settings.NEO4J_PASSWORD,
                database=settings.NEO4J_DATABASE,
            )
            try:
                store.verify()
                store.init_schema()
            except Exception:
                store.close()
                raise
            _store = store
        return _store


def reset_store() -> None:
    """Close the shared driver (tests/reloads)."""
    global _store
    with _lock:
        if _store is not None:
            _store.close()
            _store = None


def _mark_unavailable(exc: Exception) -> None:
    global _disabled_until
    _disabled_until = time.time() + 30.0
    logger.warning("Neo4j unavailable; graph features paused for 30s: %s", exc)


def _graph_enabled() -> bool:
    return settings.GRAPH_ENABLED and time.time() >= _disabled_until


def sync_ingest_chunks(
    chunks: Iterable[Dict[str, Any]],
    store: Optional[Neo4jStore] = None,
    force: bool = False,
) -> int:
    """Upsert backend chunks into Neo4j using the same chunk_id as Qdrant."""
    chunks = list(chunks)
    if not chunks:
        return 0
    if store is None and not force and not _graph_enabled():
        return 0

    records = build_record_from_ingest_chunks(chunks)
    if not records:
        return 0

    owns_store = store is None
    synced = 0
    try:
        store = store or get_store()
        for record in records:
            try:
                store.upsert_record(KB, "EAKWP Knowledge Base", record)
                synced += len(record["chunks"])
            except Exception as exc:  # one bad document must not drop the batch
                logger.warning(
                    "Graph sync failed for document %s: %s",
                    record["doc"].get("doc_id"),
                    exc,
                )
    except Exception as exc:
        if owns_store:
            _mark_unavailable(exc)
        else:
            logger.warning("Graph sync skipped: %s", exc)
    if synced:
        document_scope.invalidate()  # a new title can be named at once
    return synced


def enrich_new_entities(embedder: Any, store: Optional[Neo4jStore] = None) -> int:
    """Best effort: a missing description or chunk embedding must never fail an upload."""
    if store is None and not _graph_enabled():
        return 0
    try:
        store = store or get_store()
        enriched = enrich_entities(store, embedder)
        backfill_chunk_embeddings(embedder, store)
        return enriched
    except Exception as exc:
        logger.warning("Entity enrichment skipped: %s", exc)
        return 0


def backfill_chunk_embeddings(embedder: Any, store: Optional[Neo4jStore] = None) -> int:
    """Embed graph chunks that have no embedding yet (KB1/KB2 built by scripts,
    or a KB restored from a backup). Runs at start-up and after each upload."""
    if not settings.GRAPH_VECTOR_SEARCH or (store is None and not _graph_enabled()):
        return 0
    try:
        return embed_chunks(store or get_store(), embedder)
    except Exception as exc:
        logger.warning("Chunk embedding skipped: %s", exc)
        return 0


def delete_graph_document(
    document_id: str,
    version_id: Optional[str] = None,
    store: Optional[Neo4jStore] = None,
) -> int:
    """Remove graph chunks for one version, or the whole document."""
    if store is None and not _graph_enabled():
        return 0
    owns_store = store is None
    try:
        store = store or get_store()
        deleted = store.delete_document(document_id, version_id=version_id)
        document_scope.invalidate()
        return deleted
    except Exception as exc:
        if owns_store:
            _mark_unavailable(exc)
        else:
            logger.warning("Graph delete skipped for %s: %s", document_id, exc)
        return 0


def graph_hit_from_row(row: Dict[str, Any], question: str = "") -> Dict[str, Any]:
    """Map a Cypher row to the same shape as a Qdrant hit."""
    content = str(row.get("content") or "")
    matched = int(row.get("matched") or 1)
    related = int(row.get("related") or 0)
    folded_content = fold_text(content)
    articles = re.findall(r"\bdieu\s+(\d{1,3})\b", fold_text(question))
    article_match = any(
        re.search(rf"\bdieu\s+{re.escape(article)}\b", folded_content)
        for article in articles
    )
    return {
        "chunk_id": row.get("chunk_id"),
        "content": content,
        "score": round(min(0.8, 0.55 + 0.05 * matched + (0.03 if related == 0 else 0.01)), 4),
        "graph_via": row.get("via", "entity"),
        "metadata": {
            "document_id": row.get("document_id"),
            "title": row.get("title"),
            "document_type": row.get("document_type"),
            # Governance labels (ADR 0003): LLM policy, ordering and source badges.
            "authority": row.get("authority"),
            "domain": row.get("domain"),
            "sensitivity": row.get("sensitivity"),
            "source_type": row.get("source_type"),
            "source_uri": row.get("source_uri"),
            "page_start": row.get("page_start"),
            "page_end": row.get("page_end"),
            "section_path": [
                str(item).strip()
                for item in (row.get("section_path") or [])
                if str(item).strip()
            ],
        },
        "from_graph": True,
        "article_match": article_match,
        "graph_related": related,
        # Cosine of the question to the chunk, for hits of the vector index only.
        "similarity": row.get("similarity"),
    }


def text_query(question: str) -> str:
    """Lucene query for chunk_text: adjacent-word phrases (boosted) plus the words.

    Words are accent-folded like the index, so they hold only [0-9a-z] and need
    no escaping. Phrases keep stopwords: folding turns "hôn" into the stopword
    "hơn", and "kết hôn" must survive. "kết hôn được nghỉ mấy ngày" ->
    '"ket hon"^2 "hon duoc"^2 ... ket nghi may ngay'.
    """
    words = _content_tokens(question)
    if not words:
        return ""
    folded = [token for token in re.findall(r"[0-9a-z]+", fold_text(question)) if len(token) > 1]
    phrases = [f'"{left} {right}"^2' for left, right in zip(folded, folded[1:])]
    return " ".join(dict.fromkeys(phrases + words))


def graph_search(
    question: str,
    limit: Optional[int] = None,
    document_id: Optional[str] = None,
    store: Optional[Neo4jStore] = None,
    enabled: Optional[bool] = None,
    source_type: Optional[str] = None,
    query_vector: Optional[List[float]] = None,
    seed_chunk_ids: Optional[List[str]] = None,
    allowed_roles: Optional[List[str]] = None,
    domains: Optional[List[str]] = None,
    authorities: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """Question entities -> chunks, keyword hits, then 1-2 hops out from the seed chunks.

    domains / authorities restrict the documents like allowed_roles does (ADR 0003).
    """
    if enabled is None:
        enabled = True if store is not None else _graph_enabled()
    if not enabled or not (question or "").strip():
        return []

    limit = limit or settings.GRAPH_SEARCH_LIMIT
    filters = {
        "source_type": source_type,
        "document_id": document_id,
        "allowed_roles": allowed_roles,
        "domains": domains,
        "authorities": authorities,
    }
    names = {entity["name"] for entity in extract_entities(question)}
    owns_store = store is None
    rows: List[Dict[str, Any]] = []
    try:
        store = store or get_store()
        lookup = getattr(store, "entity_names", None)
        if lookup is not None:
            folded_question = fold_text(question)
            for name in lookup(KB):
                folded_name = fold_text(name)
                if len(folded_name) < 3:
                    continue
                if re.search(
                    rf"(?<!\w){re.escape(folded_name)}(?!\w)",
                    folded_question,
                ):
                    names.add(name)
        similar = getattr(store, "similar_entities", None)
        if similar is not None and query_vector is not None:
            names.update(similar(query_vector, settings.GRAPH_ENTITY_MIN_SCORE))
        aliases = getattr(store, "aliases_of", None)
        if aliases is not None and names:
            # Entities merged by fuzzy resolution (SAME_AS) answer for each other.
            names.update(aliases(sorted(names)))
        min_confidence = settings.GRAPH_MIN_MENTION_CONFIDENCE
        if names:
            rows.extend(
                store.graph_candidates(
                    names=sorted(names),
                    kb_ids=(KB,),
                    limit=limit,
                    min_confidence=min_confidence,
                    **filters,
                )
            )
        search_text = getattr(store, "text_candidates", None)
        lucene = text_query(question) if settings.GRAPH_TEXT_SEARCH else ""
        if search_text is not None and lucene:
            rows.extend(search_text(lucene, kb_ids=(KB,), limit=limit, **filters))
        search_vector = getattr(store, "vector_candidates", None)
        if search_vector is not None and query_vector is not None and settings.GRAPH_VECTOR_SEARCH:
            rows.extend(search_vector(
                query_vector,
                kb_ids=(KB,),
                limit=limit,
                min_score=settings.GRAPH_VECTOR_MIN_SCORE,
                **filters,
            ))
        expand = getattr(store, "expand_from_chunks", None)
        if expand is not None and seed_chunk_ids:
            rows.extend(
                expand(
                    seed_chunk_ids,
                    limit=limit,
                    max_entity_df=settings.GRAPH_MAX_ENTITY_DF,
                    min_confidence=min_confidence,
                    **filters,
                )
            )
    except Exception as exc:
        if owns_store:
            _mark_unavailable(exc)
        else:
            logger.warning("Graph search skipped: %s", exc)
        return []

    hits: List[Dict[str, Any]] = []
    seen = set()
    for row in rows:
        chunk_id = row.get("chunk_id")
        if not chunk_id or chunk_id in seen:
            continue
        seen.add(chunk_id)
        hits.append(graph_hit_from_row(row, question))
    return hits
