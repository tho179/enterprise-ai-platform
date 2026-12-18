"""Thin Neo4j adapter used by both the CLI and the FastAPI request path."""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from . import schema


class Neo4jStore:
    def __init__(self, uri: str, user: str, password: str, database: str = "neo4j"):
        from neo4j import GraphDatabase  # lazy: pure functions stay importable

        self.database = database
        self.driver = GraphDatabase.driver(
            uri,
            auth=(user, password),
            connection_timeout=3.0,
            # One retry window per transaction, not the 30 s default: a question runs
            # several graph queries, and with Neo4j down they used to hold it for
            # 180 s before the vector fallback could answer.
            max_transaction_retry_time=1.0,
            # Schema-less writes warn about properties that do not exist yet.
            notifications_min_severity="OFF",
        )

    def close(self) -> None:
        self.driver.close()

    def verify(self) -> None:
        self.driver.verify_connectivity()

    def _run(self, query: str, **params) -> List[Dict[str, Any]]:
        with self.driver.session(database=self.database) as session:
            return session.execute_write(lambda tx: [dict(row) for row in tx.run(query, **params)])

    def init_schema(self) -> None:
        """Constraints and indexes, then the ontology and rules (00, 08)."""
        with self.driver.session(database=self.database) as session:
            for statement in schema.CONSTRAINTS + schema.INDEXES:
                session.run(statement).consume()
        self.seed_knowledge()
        self._run(schema.BACKFILL_DOCUMENT_LABELS)

    def seed_knowledge(self) -> None:
        """Load 00_ontology.cypher and 08_rules.cypher in one transaction.

        The files are the authored source: the old ontology and rules are
        replaced, so readers see either the previous or the new KB, never a
        half-loaded one."""

        def write(tx) -> None:
            for name in schema.SEED_BLOCKS:
                tx.run(schema.QUERIES[name]).consume()

        with self.driver.session(database=self.database) as session:
            session.execute_write(write)
        from . import ontology  # lazy: avoid an import cycle with extract

        ontology.invalidate()

    def upsert_record(self, kb_id: str, kb_name: str, record: Dict[str, Any]) -> Dict[str, Any]:
        rows = self._run(
            schema.UPSERT_DOCUMENT,
            kb_id=kb_id,
            kb_name=kb_name,
            doc=record["doc"],
            chunks=record["chunks"],
        )
        self._run(schema.UPSERT_ENTITIES, chunks=record["chunks"])
        self._run(schema.UPSERT_REFERENCES, chunks=record["chunks"])
        self._run(schema.UPSERT_APPLIES_TO, chunks=record["chunks"])
        self._run(schema.PROPAGATE_TO_MERGED, kb_id=kb_id, doc_id=record["doc"]["doc_id"])
        return rows[0] if rows else {"doc_id": record["doc"]["doc_id"], "chunks": 0}

    def query(self, name: str, **params) -> List[Dict[str, Any]]:
        """Run any named query from the .cypher files."""
        return self._run(schema.QUERIES[name], **params)

    # ----------------------------------------------------- integration problems
    def recompute_relation_weights(self) -> Dict[str, Any]:
        rows = self._run(schema.RECOMPUTE_RELATION_WEIGHTS)
        deleted = self._run(schema.DELETE_STALE_RELATIONS)
        return {**(rows[0] if rows else {}), "deleted": deleted[0]["deleted"] if deleted else 0}

    # Inference (09_inference.cypher). Each CLEAR_* runs first so a re-run
    # replaces the previous machine decisions; manual ones are kept.
    def infer_entity_resolution(self) -> List[Dict[str, Any]]:
        self._run(schema.CLEAR_ENTITY_RESOLUTION)
        return self._run(schema.INFER_ENTITY_RESOLUTION)

    def aliases_of(self, names: Iterable[str]) -> List[str]:
        return [row["name"] for row in self._run(schema.ALIASES_OF, names=list(names))]

    def document_texts(self) -> List[Dict[str, Any]]:
        rows = self._run(schema.DOCUMENT_TEXTS)
        return [{"doc_id": row["doc_id"], "text": "\n".join(row["texts"] or [])} for row in rows]

    def infer_source_trust(self) -> int:
        rows = self._run(schema.INFER_SOURCE_TRUST)
        return int(rows[0]["documents"]) if rows else 0

    def infer_duplicates(self, overlaps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        self._run(schema.CLEAR_DUPLICATES)
        return self._run(schema.INFER_DUPLICATES, overlaps=overlaps) if overlaps else []

    def infer_series(self) -> List[Dict[str, Any]]:
        """Editions grouped by title, then those a reviewer declared, then old
        editions filed under another name."""
        self._run(schema.CLEAR_SERIES)
        return (
            self._run(schema.INFER_SERIES)
            + self._run(schema.INFER_DECLARED_EDITIONS)
            + self._run(schema.INFER_RENAMED_EDITIONS)
        )

    def compare_documents(self) -> List[Dict[str, Any]]:
        return self._run(schema.COMPARE_DOCUMENTS)

    def compare_rule(self) -> Dict[str, Any]:
        return self._run(schema.COMPARE_RULE)[0]

    def amendment_source_documents(self) -> List[Dict[str, Any]]:
        return self._run(schema.AMENDMENT_SOURCE_DOCUMENTS)

    def infer_amendments(
        self,
        articles: List[Dict[str, Any]],
        directives: List[Dict[str, Any]],
        mentions: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Rules AM2 (consolidated into a newer edition) then AM1 (article replaced)."""
        self._run(schema.SET_CHUNK_ARTICLES, rows=articles)
        self._run(schema.CLEAR_AMENDMENTS)
        consolidated = self._run(schema.INFER_CONSOLIDATED, mentions=mentions) if mentions else []
        links = self._run(schema.INFER_AMENDMENTS, directives=directives, mentions=mentions) if directives else []
        applied = self._run(schema.APPLY_AMENDMENTS)
        chains = self._run(schema.APPLY_AMENDMENT_CHAINS)
        return {
            "consolidated": consolidated,
            "links": links,
            "amended_chunks": applied[0]["amended"] if applied else 0,
            "superseded_chunks": (applied[0]["superseded"] if applied else 0)
            + (chains[0]["superseded"] if chains else 0),
        }

    def amendment_flags(self) -> List[Dict[str, Any]]:
        return self._run(schema.AMENDMENT_FLAGS)

    def claim_source_chunks(self) -> List[Dict[str, Any]]:
        return self._run(schema.CLAIM_SOURCE_CHUNKS)

    def infer_claims(self, claims: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Write raw claims, then derive confidence and resolve conflicts."""
        self._run(schema.CLEAR_CLAIMS)
        written = self._run(schema.WRITE_CLAIMS, claims=claims) if claims else []
        self._run(schema.INFER_CLAIM_FEATURES)
        conflicts = self._run(schema.INFER_CONFLICTS)
        self._run(schema.INFER_UNRESOLVED_WINNERS)
        return {
            "written": int(written[0]["written"]) if written else 0,
            "conflicts": conflicts,
            "claims": self._run(schema.CLAIMS),
        }

    # ------------------------------------------------------------- agent rules
    def select_agent_rule(self, obs: Dict[str, Any], state: Dict[str, Any], flags: List[str]) -> Optional[Dict[str, Any]]:
        rows = self._run(schema.SELECT_AGENT_RULE, obs=obs, state=state, flags=flags)
        return rows[0] if rows else None

    def agent_rules(self) -> List[Dict[str, Any]]:
        return [row["rule"] for row in self._run(schema.AGENT_RULES)]

    def attribute_values(self, attribute: str, allowed_roles: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        return self._run(schema.ATTRIBUTE_VALUES, attribute=attribute, roles=allowed_roles)

    # ------------------------------------------------------------------ update
    def retire_missing(self, kb_id: str, source_type: str, prefix: str, present: Iterable[str]) -> List[str]:
        rows = self._run(
            schema.RETIRE_MISSING,
            kb_id=kb_id,
            source_type=source_type,
            prefix=prefix,
            present=list(present),
        )
        return list(rows[0]["retired"]) if rows else []

    def log_run(self, **fields) -> None:
        self._run(schema.LOG_RUN, **fields)

    def quality(self) -> Dict[str, List[Dict[str, Any]]]:
        with self.driver.session(database=self.database) as session:
            return {
                name: [dict(row) for row in session.run(query)]
                for name, query in schema.QUALITY_QUERIES.items()
            }

    def merge_kbs(self, sources: Iterable[str], target: str, target_name: str = "KB hợp nhất") -> int:
        rows = self._run(
            schema.MERGE_KBS,
            sources=list(sources),
            target=target,
            target_name=target_name,
        )
        return int(rows[0]["documents"]) if rows else 0

    def find_current(self, source_uri: str) -> Optional[Dict[str, Any]]:
        rows = self._run(schema.FIND_CURRENT, source_uri=source_uri)
        return rows[0]["doc"] if rows else None

    def supersede(self, source_uri: str) -> Optional[str]:
        rows = self._run(schema.SUPERSEDE_DOCUMENT, source_uri=source_uri)
        return rows[0]["old_doc_id"] if rows else None

    def link_version(self, old_doc_id: str, new_doc_id: str) -> None:
        self._run(schema.LINK_VERSION, old_doc_id=old_doc_id, new_doc_id=new_doc_id)

    def graph_candidates(
        self,
        names: Iterable[str],
        kb_ids: Iterable[str],
        limit: int = 10,
        source_type: Optional[str] = None,
        document_id: Optional[str] = None,
        allowed_roles: Optional[List[str]] = None,
        domains: Optional[List[str]] = None,
        authorities: Optional[List[str]] = None,
        min_confidence: float = 0.0,
    ) -> List[Dict[str, Any]]:
        return self._run(
            schema.GRAPH_CANDIDATES,
            names=list(names),
            kb_ids=list(kb_ids),
            limit=limit,
            source_type=source_type,
            document_id=document_id,
            roles=allowed_roles,
            domains=domains,
            authorities=authorities,
            min_confidence=min_confidence,
        )

    def expand_from_chunks(
        self,
        seed_ids: Iterable[str],
        limit: int = 10,
        source_type: Optional[str] = None,
        document_id: Optional[str] = None,
        allowed_roles: Optional[List[str]] = None,
        domains: Optional[List[str]] = None,
        authorities: Optional[List[str]] = None,
        max_entity_df: int = 25,
        min_confidence: float = 0.0,
    ) -> List[Dict[str, Any]]:
        """1-2 hops from chunks found by vector search."""
        params = {
            "seed_ids": list(seed_ids),
            "limit": limit,
            "source_type": source_type,
            "document_id": document_id,
            "roles": allowed_roles,
            "domains": domains,
            "authorities": authorities,
        }
        shared_params = {**params, "min_confidence": min_confidence}
        return [
            *self._run(schema.EXPAND_REFERENCES, **params),
            *self._run(schema.EXPAND_SHARED_ENTITIES, max_df=max_entity_df, **shared_params),
        ]

    def text_candidates(
        self,
        text_query: str,
        kb_ids: Iterable[str],
        limit: int = 10,
        source_type: Optional[str] = None,
        document_id: Optional[str] = None,
        allowed_roles: Optional[List[str]] = None,
        domains: Optional[List[str]] = None,
        authorities: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Keyword search over chunk text (Lucene syntax, full-text index chunk_text).

        The index ranks the whole KB before the Cypher filters run, so inside one
        document the pool must reach that document's chunks, not just the global top."""
        return self._run(
            schema.TEXT_CANDIDATES,
            text_query=text_query,
            kb_ids=list(kb_ids),
            limit=limit,
            pool=limit * 5 if document_id is None else 5000,
            source_type=source_type,
            document_id=document_id,
            roles=allowed_roles,
            domains=domains,
            authorities=authorities,
        )

    def vector_candidates(
        self,
        vector: List[float],
        kb_ids: Iterable[str],
        limit: int = 10,
        min_score: float = 0.0,
        source_type: Optional[str] = None,
        document_id: Optional[str] = None,
        allowed_roles: Optional[List[str]] = None,
        domains: Optional[List[str]] = None,
        authorities: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Chunks nearest to the question embedding (vector index chunk_embedding)."""
        return self._run(
            schema.VECTOR_CANDIDATES,
            vector=vector,
            kb_ids=list(kb_ids),
            limit=limit,
            # As in text_candidates: inside one document, reach its chunks.
            pool=limit * 5 if document_id is None else 2000,
            min_score=min_score,
            source_type=source_type,
            document_id=document_id,
            roles=allowed_roles,
            domains=domains,
            authorities=authorities,
        )

    def kb_source_chunk(self, chunk_id: str, roles: Optional[List[str]]) -> Optional[Dict[str, Any]]:
        """A passage of a KB1 PDF the roles may read, with its file and pages; else None."""
        rows = self._run(schema.KB_SOURCE_CHUNK, chunk_id=chunk_id, roles=roles)
        return rows[0] if rows else None

    def next_to_chunks(self, chunk_ids: List[str], ahead: int = 2) -> List[Dict[str, Any]]:
        """The passages before and after these in the same article, in reading order."""
        return self._run(schema.NEXT_TO_CHUNKS, chunk_ids=chunk_ids, ahead=ahead)

    def chunks_missing_embedding(self, limit: int = 128) -> List[Dict[str, Any]]:
        return self._run(schema.CHUNKS_MISSING_EMBEDDING, limit=limit)

    def set_chunk_embeddings(self, rows: List[Dict[str, Any]]) -> None:
        self._run(schema.SET_CHUNK_EMBEDDINGS, rows=rows)

    def similar_entities(self, vector: List[float], min_score: float, k: int = 5) -> List[str]:
        rows = self._run(schema.SIMILAR_ENTITIES, vector=vector, min_score=min_score, k=k)
        return [row["name"] for row in rows if row.get("name")]

    def entities_missing_embedding(self, limit: int = 128) -> List[Dict[str, Any]]:
        return self._run(schema.ENTITIES_MISSING_EMBEDDING, limit=limit)

    def set_entity_enrichment(self, rows: List[Dict[str, Any]]) -> None:
        self._run(schema.SET_ENTITY_ENRICHMENT, rows=rows)

    def document_titles(self, kb_id: str) -> List[Dict[str, Any]]:
        """Documents a question may name: doc_id, title, source_type and, for a
        replaced edition, current_id and current_title of the one in force."""
        return self._run(schema.DOCUMENT_TITLES, kb_id=kb_id)

    def scope_counts(self, kb_id: str, roles: Optional[List[str]]) -> List[Dict[str, Any]]:
        """Readable documents per (domain, authority) label (ADR 0009)."""
        return self._run(schema.SCOPE_COUNTS, kb_id=kb_id, roles=roles)

    def entity_names(self, kb_id: str, limit: int = 5000) -> List[str]:
        rows = self._run(schema.ENTITY_NAMES, kb_id=kb_id, limit=limit)
        return [row["name"] for row in rows if row.get("name")]

    def delete_document(self, document_id: str, version_id: Optional[str] = None) -> int:
        rows = self._run(
            schema.DELETE_DOCUMENT_CHUNKS,
            document_id=document_id,
            version_id=version_id,
        )
        deleted = int(rows[0]["deleted"]) if rows else 0
        if version_id is None:
            self._run(schema.DELETE_DOCUMENT_NODE, document_id=document_id)
        else:
            # Deleting the last version must not leave an empty Document node.
            self._run(schema.DELETE_EMPTY_DOCUMENT, document_id=document_id)
        self._run(schema.DELETE_ORPHAN_ENTITIES)
        self._run(schema.DELETE_ORPHAN_CLAIMS)
        return deleted

    def stats(self, kb_id: str) -> Dict[str, int]:
        rows = self._run(schema.STATS, kb_id=kb_id)
        return {key: int(value) for key, value in (rows[0] if rows else {}).items()}

    def sample(self, kb_id: str, chunk_limit: int = 5) -> Dict[str, Any]:
        docs = self._run(schema.SAMPLE_DOCUMENTS, kb_id=kb_id)
        chunks = self._run(schema.SAMPLE_CHUNKS, kb_id=kb_id, limit=chunk_limit)
        entities = self._run(schema.SAMPLE_ENTITIES, kb_id=kb_id)
        return {
            "kb": kb_id,
            "documents": [row["doc"] for row in docs],
            "chunks": [{**row["chunk"], "document_title": row["title"]} for row in chunks],
            "entities": [row["entity"] for row in entities],
            "stats": self.stats(kb_id),
        }
