"""Neo4j schema and Cypher for the KB1/KB2/KB knowledge graph.

The Cypher itself lives in ./cypher/*.cypher (one named block per query) so it
can be read, reviewed and run directly in Neo4j Browser. This module exposes
each block as a module constant, e.g. schema.UPSERT_DOCUMENT.

  00_ontology.cypher          ontology (TBox): concepts, aliases, attributes, trust
  01_schema.cypher            constraints, indexes
  02_ingest.cypher            document, chunks, entities, references
  03_merge_and_resolve.cypher KB merge, clean-up before inference
  04_update.cypher            versions, retire, ingest log, deletes
  05_retrieval.cypher         GraphRAG queries
  06_quality.cypher           KB quality metrics
  07_explore.cypher           demo queries (not loaded by name)
  08_rules.cypher             rules as nodes: conflict R1-R5, resolution, agent R1-R9
  09_inference.cypher         inference: duplicates, series, entity resolution,
                              claims and conflicts, agent rule selection
"""
from __future__ import annotations

from .cypher_loader import load_queries, split_statements

QUERIES = load_queries()

CONSTRAINTS = split_statements(QUERIES["CONSTRAINTS"])
INDEXES = split_statements(QUERIES["INDEXES"])

REQUIRED = (
    "UPSERT_DOCUMENT", "PROPAGATE_TO_MERGED", "UPSERT_ENTITIES", "UPSERT_REFERENCES",
    "UPSERT_APPLIES_TO", "MERGE_KBS", "RECOMPUTE_RELATION_WEIGHTS", "DELETE_STALE_RELATIONS",
    "CLEAR_ENTITY_RESOLUTION", "ALIASES_OF", "DOCUMENT_TEXTS", "CLEAR_DUPLICATES",
    "CLEAR_SERIES", "COMPARE_DOCUMENTS", "COMPARE_RULE", "CLAIM_SOURCE_CHUNKS", "CLEAR_CLAIMS", "WRITE_CLAIMS", "FIND_CURRENT",
    "SUPERSEDE_DOCUMENT", "LINK_VERSION", "RETIRE_MISSING", "LOG_RUN",
    "DELETE_DOCUMENT_CHUNKS", "DELETE_DOCUMENT_NODE", "DELETE_EMPTY_DOCUMENT",
    "DELETE_ORPHAN_ENTITIES", "DELETE_ORPHAN_CLAIMS", "GRAPH_CANDIDATES",
    "EXPAND_REFERENCES", "EXPAND_SHARED_ENTITIES", "TEXT_CANDIDATES", "SIMILAR_ENTITIES", "ENTITY_NAMES",
    "NEXT_TO_CHUNKS", "DOCUMENT_TITLES", "BACKFILL_DOCUMENT_LABELS", "VECTOR_CANDIDATES", "CHUNKS_MISSING_EMBEDDING", "SET_CHUNK_EMBEDDINGS", "SCOPE_COUNTS",
    "ATTRIBUTE_VALUES", "ENTITIES_MISSING_EMBEDDING", "SET_ENTITY_ENRICHMENT", "STATS",
    "SAMPLE_DOCUMENTS", "SAMPLE_CHUNKS", "SAMPLE_ENTITIES", "KB_SOURCE_CHUNK",
    # 09_inference.cypher
    "INFER_SOURCE_TRUST", "INFER_DUPLICATES", "INFER_SERIES", "INFER_DECLARED_EDITIONS", "INFER_RENAMED_EDITIONS", "INFER_ENTITY_RESOLUTION",
    "INFER_CLAIM_FEATURES", "INFER_CONFLICTS", "INFER_UNRESOLVED_WINNERS", "CLAIMS",
    "SELECT_AGENT_RULE", "AGENT_RULES", "ONTOLOGY_READ",
    "AMENDMENT_SOURCE_DOCUMENTS", "SET_CHUNK_ARTICLES", "CLEAR_AMENDMENTS", "INFER_CONSOLIDATED",
    "INFER_AMENDMENTS", "APPLY_AMENDMENTS", "APPLY_AMENDMENT_CHAINS", "AMENDMENT_FLAGS",
)
_missing = [name for name in REQUIRED if name not in QUERIES]
if _missing:
    raise RuntimeError(f"Missing Cypher queries: {', '.join(_missing)}")

# Seed of the ontology (00) and rules (08), in file order, run in one
# transaction by Neo4jStore.seed_knowledge(); then derived links are rebuilt.
SEED_BLOCKS = tuple(
    name for name in QUERIES
    if name.startswith(("ONTOLOGY_", "RULES_")) and name != "ONTOLOGY_READ"
) + ("INFER_SOURCE_TRUST",)
if SEED_BLOCKS[:1] != ("ONTOLOGY_RESET",) or "RULES_RESET" not in SEED_BLOCKS:
    raise RuntimeError("00_ontology.cypher / 08_rules.cypher must start with their *_RESET block")

QUALITY_QUERIES = {name: query for name, query in QUERIES.items() if name.startswith("Q_")}

globals().update({name: QUERIES[name] for name in REQUIRED})
