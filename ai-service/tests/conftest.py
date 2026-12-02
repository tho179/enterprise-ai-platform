import os

import pytest

from app.config import settings


@pytest.fixture(autouse=True)
def no_internal_token(monkeypatch):
    """API tests call the app directly; the token check has its own test."""
    monkeypatch.setattr(settings, "INTERNAL_API_TOKEN", "")


# ------------------------------------------------------------------ Neo4j KB
DATA_LABELS = ("KnowledgeBase", "Document", "Chunk", "Entity", "Claim", "IngestRun")


@pytest.fixture
def kb_tx():
    """A Neo4j transaction over an empty data graph, rolled back afterwards.

    The ontology and rules (00_ontology / 08_rules) stay; documents, chunks,
    entities and claims are deleted inside the transaction, so inference
    queries see only the test's fixtures and the real KB is never changed.
    Skipped when Neo4j is not reachable.
    """
    from app.knowledge_graph.service import get_store

    try:
        store = get_store()
    except Exception as exc:  # pragma: no cover - depends on the environment
        pytest.skip(f"Neo4j not reachable: {exc}")
    session = store.driver.session(database=store.database)
    tx = session.begin_transaction()
    try:
        tx.run(
            "MATCH (n) WHERE any(label IN labels(n) WHERE label IN $labels) DETACH DELETE n",
            labels=list(DATA_LABELS),
        ).consume()
        yield tx
    finally:
        tx.rollback()
        session.close()


# ------------------------------------------------------------- integration
def pytest_configure(config):
    config.addinivalue_line(
        "markers", "integration: needs the running stack with the indexed corpus (Qdrant/Neo4j)"
    )


def pytest_collection_modifyitems(config, items):
    """CI runs without the stack (SKIP_INTEGRATION=1); locally everything runs."""
    if os.getenv("SKIP_INTEGRATION") != "1":
        return
    skip = pytest.mark.skip(reason="SKIP_INTEGRATION=1: no indexed corpus")
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip)
