"""Reference implementation of the EAKWP knowledge-graph layer.

  - the knowledge itself is Cypher: ontology (cypher/00_ontology.cypher),
    rules (08_rules.cypher) and inference (09_inference.cypher); Python only
    measures text and calls those queries;
  - ontology.py reads the ontology from Neo4j (or the same .cypher file when
    Neo4j is down), so builders (extract.py) still run without a database;
  - the Neo4j adapter (store.py) is used by the CLI and the ingest/chat path;
  - pipeline.py wires KB1 (PDF), KB2 (links), merge and graph retrieval;
  - service.py syncs backend chunks and fuses graph hits into RAG.
"""
from .pipeline import KB, KB1, KB2, graph_context, load_links, load_pdf, merge, rrf_fuse

__all__ = ["KB", "KB1", "KB2", "graph_context", "load_links", "load_pdf", "merge", "rrf_fuse"]
