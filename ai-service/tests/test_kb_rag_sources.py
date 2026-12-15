"""RAG reads the whole KB: uploads, KB1 (pdf) and KB2 (web).

Who may read a document is ontology knowledge (SourceType.default_roles in
00_ontology.cypher); the retrieval queries filter on it and every hit carries
its source so the citation can be opened. Runs in the rolled-back `kb_tx`.
"""
from app.agent.tools import KBAttributeTool
from app.knowledge_graph import schema
from app.rag_service import RAGService

Q = schema.QUERIES


def _ingest(tx, doc_id, source_type, roles=None, entity="Hội đồng Quản trị"):
    doc = {"doc_id": doc_id, "title": f"Tài liệu {doc_id}", "source_type": source_type,
           "source_uri": f"{source_type}://{doc_id}"}
    if roles is not None:
        doc["allowed_roles"] = roles
    chunk = {"chunk_id": f"{doc_id}-c0", "text": f"{entity} của {doc_id}", "chunk_index": 0,
             "page_start": 1, "page_end": 1, "section_path": [], "content_hash": doc_id,
             "version_id": None}
    tx.run(Q["UPSERT_DOCUMENT"], kb_id="KB", kb_name="KB", doc=doc, chunks=[chunk]).consume()
    tx.run(
        "MATCH (c:Chunk {chunk_id: $cid}) MERGE (e:Entity {name: $name, type: 'chuc_danh'}) "
        "MERGE (c)-[:MENTIONS {confidence: 0.9}]->(e)",
        cid=chunk["chunk_id"], name=entity,
    ).consume()


def _roles(tx):
    return {row["id"]: row["roles"] for row in tx.run(
        "MATCH (d:Document) RETURN d.doc_id AS id, d.allowed_roles AS roles")}


def _candidates(tx, roles):
    return list(tx.run(Q["GRAPH_CANDIDATES"], names=["Hội đồng Quản trị"], kb_ids=["KB"], limit=10,
                       source_type=None, document_id=None, roles=roles, min_confidence=0.0,
                       domains=None, authorities=None))


def test_read_permission_comes_from_the_source_type(kb_tx):
    _ingest(kb_tx, "kb1", "pdf")
    _ingest(kb_tx, "kb2", "web")
    _ingest(kb_tx, "up", "upload", roles=["MANAGER"])
    _ingest(kb_tx, "odd", "scraped")       # unknown source: ADMIN only
    assert _roles(kb_tx) == {"kb1": ["*"], "kb2": ["*"], "up": ["MANAGER"], "odd": []}


def test_employee_reaches_kb1_and_kb2_but_not_restricted_uploads(kb_tx):
    for doc_id, source_type, roles in (("kb1", "pdf", None), ("kb2", "web", None),
                                       ("up", "upload", ["MANAGER"])):
        _ingest(kb_tx, doc_id, source_type, roles)
    employee = {row["document_id"]: row for row in _candidates(kb_tx, ["EMPLOYEE"])}
    assert set(employee) == {"kb1", "kb2"}
    assert employee["kb2"]["source_uri"] == "web://kb2"
    admin = {row["document_id"] for row in _candidates(kb_tx, None)}
    assert admin == {"kb1", "kb2", "up"}


def test_source_trust_query_backfills_roles_of_old_documents(kb_tx):
    kb_tx.run("CREATE (:Document {doc_id: 'old', source_type: 'web'})").consume()
    kb_tx.run(Q["INFER_SOURCE_TRUST"]).consume()
    assert _roles(kb_tx)["old"] == ["*"]


def test_attribute_values_respect_roles(kb_tx):
    _ingest(kb_tx, "kb1", "pdf")
    _ingest(kb_tx, "up", "upload", roles=["MANAGER"])
    for doc_id in ("kb1", "up"):
        kb_tx.run(
            "MATCH (c:Chunk {chunk_id: $cid}) "
            "CREATE (c)-[:ASSERTS]->(:Claim {claim_id: $cid, attribute: 'Vốn điều lệ', value: 1, status: 'accepted'})",
            cid=f"{doc_id}-c0",
        ).consume()
    visible = lambda roles: {row["document_id"] for row in kb_tx.run(  # noqa: E731
        Q["ATTRIBUTE_VALUES"], attribute="Vốn điều lệ", roles=roles)}
    assert visible(["EMPLOYEE"]) == {"kb1"}
    assert visible(None) == {"kb1", "up"}


# ------------------------------------------------------------- citations
class _Store:
    def __init__(self, rows):
        self.rows, self.roles = rows, "unset"

    def attribute_values(self, attribute, allowed_roles=None):
        self.roles = allowed_roles
        return self.rows


def test_kb_attribute_citation_points_to_its_source():
    store = _Store([{
        "value": 13074049490000, "status": "accepted", "confidence": 0.95, "text": "Vốn điều lệ ...",
        "chunk_id": "c1", "page": 8, "page_end": 9, "section_path": ["Điều 6"],
        "document_id": "doc-1", "title": "Dieu le cong ty 2026", "source_type": "pdf",
        "source_uri": "data/documents/dieu_le_cong_ty/Dieu_le_cong_ty_2026.pdf",
        "effective_date": "2026-01-01", "date_source": "title",
    }])
    response = KBAttributeTool(lambda: store)("Vốn điều lệ", "Vốn điều lệ?", ["EMPLOYEE"])
    assert store.roles == ["EMPLOYEE"]
    [citation] = response.citations
    # The stored ASCII title is shown accented (app/knowledge_graph/titles.py).
    assert (citation.source_type, citation.title) == ("pdf", "Điều lệ công ty 2026")
    # Amendments that share a number are told apart by the year they took effect.
    from app.knowledge_graph.titles import display_title
    assert display_title("Phu luc sua doi dieu le lan 1 1") == "Phụ lục sửa đổi điều lệ lần 1 (2016)"
    assert display_title("Quy chế hoạt động Hội đồng Quản trị") == "Quy chế hoạt động Hội đồng Quản trị"
    assert citation.source_uri.endswith("Dieu_le_cong_ty_2026.pdf")


def test_context_names_the_source_and_vector_hits_are_uploads():
    rag = RAGService.__new__(RAGService)
    hits = [
        {"chunk_id": "v1", "content": "Nội dung upload", "metadata": {"document_id": "u1", "title": "Nội quy"}},
        {"chunk_id": "g1", "content": "Nội dung web", "from_graph": True,
         "metadata": {"document_id": "w1", "title": "Giới thiệu", "source_type": "web",
                      "source_uri": "https://example.com/a"}},
    ]
    context, citations = rag._build_context_and_citations(hits, "câu hỏi")
    assert "Tài liệu: Nội quy" in context and "Tài liệu: Giới thiệu" in context
    assert [(c.source_type, c.source_uri) for c in citations] == [
        ("upload", None), ("web", "https://example.com/a")]
