"""Fusion, graph traversal and graph enrichment without a live Neo4j."""
from app.adaptive_chunker import AdaptiveChunker
from app.knowledge_graph.enrich import describe_entity, embed_chunks, enrich_entities
from app.knowledge_graph.extract import (
    extract_entities,
    heading_entity,
    link_chunks,
    own_article,
    pages_to_nodes,
)
from app.config import settings
from app.knowledge_graph.pipeline import rrf_fuse
from app.knowledge_graph.service import graph_search, text_query


def chunk(chunk_id, text, section_path):
    return {
        "chunk_id": chunk_id,
        "text": text,
        "section_path": section_path,
        "entities": extract_entities(text),
    }


class FakeStore:
    def __init__(self):
        self.candidate_args = None
        self.expand_args = None

    def entity_names(self, kb_id="KB", limit=5000):
        return ["Cổ tức"]

    def similar_entities(self, vector, min_score, k=5):
        return ["Nghỉ hằng năm"]

    def graph_candidates(self, names, kb_ids, limit, **filters):
        self.candidate_args = {"names": names, **filters}
        return [{"chunk_id": "direct", "content": "a", "matched": 2, "related": 0, "via": "entity"}]

    def expand_from_chunks(self, seed_ids, limit, max_entity_df, **filters):
        self.expand_args = {"seed_ids": seed_ids, **filters}
        return [
            {"chunk_id": "direct", "content": "a", "matched": 1, "related": 1, "via": "references"},
            {"chunk_id": "cited", "content": "b", "matched": 1, "related": 1, "via": "references"},
        ]


def test_rrf_rewards_agreement_between_sources():
    vector = [{"chunk_id": "a"}, {"chunk_id": "b"}]
    graph = [{"chunk_id": "b"}]
    fused = rrf_fuse(vector, graph, graph_weight=1.0)
    assert [hit["chunk_id"] for hit in fused] == ["b", "a"]


def test_rrf_weight_zero_keeps_vector_order():
    vector = [{"chunk_id": "a"}, {"chunk_id": "b"}]
    graph = [{"chunk_id": "b"}, {"chunk_id": "c"}]
    fused = rrf_fuse(vector, graph, graph_weight=0.0)
    assert [hit["chunk_id"] for hit in fused][:2] == ["a", "b"]


def test_graph_search_merges_entity_and_traversal_hits():
    store = FakeStore()
    hits = graph_search(
        "Cổ tức trả khi nào?",
        store=store,
        query_vector=[0.1],
        seed_chunk_ids=["seed"],
        document_id="d1",
        allowed_roles=["EMPLOYEE"],
    )
    assert [hit["chunk_id"] for hit in hits] == ["direct", "cited"]
    assert hits[1]["graph_via"] == "references"
    assert "Nghỉ hằng năm" in store.candidate_args["names"]
    assert store.candidate_args["document_id"] == "d1"
    assert store.expand_args["allowed_roles"] == ["EMPLOYEE"]


def test_graph_search_traverses_when_question_has_no_entity():
    class NoEntities(FakeStore):
        def entity_names(self, kb_id="KB", limit=5000):
            return []

        def similar_entities(self, vector, min_score, k=5):
            return []

    hits = graph_search("Câu hỏi chung chung", store=NoEntities(), seed_chunk_ids=["seed"])
    assert {hit["chunk_id"] for hit in hits} == {"direct", "cited"}


class KeywordStore(FakeStore):
    def __init__(self):
        super().__init__()
        self.text_args = None

    def text_candidates(self, text_query, kb_ids, limit, **filters):
        self.text_args = {"text_query": text_query, **filters}
        return [{"chunk_id": "keyword", "content": "Bản thân kết hôn: nghỉ 03 ngày", "via": "text"}]


def test_text_query_folds_accents_and_boosts_adjacent_words():
    query = text_query("Người lao động kết hôn được nghỉ mấy ngày?")
    assert '"ket hon"^2' in query
    assert query.split()[-1] == "ngay"
    assert "duoc" not in query.split()  # stopword
    assert text_query("được không?") == ""


def test_graph_search_adds_keyword_hits_with_the_same_filters():
    store = KeywordStore()
    hits = graph_search(
        "Kết hôn được nghỉ mấy ngày?",
        store=store,
        query_vector=[0.1],
        seed_chunk_ids=["seed"],
        allowed_roles=["EMPLOYEE"],
    )
    assert [hit["chunk_id"] for hit in hits] == ["direct", "keyword", "cited"]
    assert hits[1]["graph_via"] == "text"
    assert store.text_args["allowed_roles"] == ["EMPLOYEE"]


def test_keyword_search_can_be_switched_off(monkeypatch):
    monkeypatch.setattr(settings, "GRAPH_TEXT_SEARCH", False)
    store = KeywordStore()
    hits = graph_search("Kết hôn được nghỉ mấy ngày?", store=store)
    assert store.text_args is None
    assert "keyword" not in {hit["chunk_id"] for hit in hits}


def test_references_link_clauses_of_the_same_document():
    chunks = [
        chunk("a", "Điều 5. Cổ tức được trả theo quy định tại Điều 9.", ["ĐIỀU 5. CỔ TỨC"]),
        chunk("b", "Điều 9. Thủ tục chi trả.", ["ĐIỀU 9. THỦ TỤC CHI TRẢ"]),
    ]
    link_chunks(chunks)
    assert chunks[0]["references"] == [{"target": "b", "article": "Điều 9"}]
    assert chunks[1]["references"] == []


def test_article_of_an_external_law_is_not_a_reference():
    chunks = [
        chunk("a", "Áp dụng theo Điều 9 Luật Doanh nghiệp.", ["ĐIỀU 5. ÁP DỤNG"]),
        chunk("b", "Điều 9. Thủ tục.", ["ĐIỀU 9. THỦ TỤC NỘI BỘ"]),
    ]
    link_chunks(chunks)
    assert chunks[0]["references"] == []


def test_own_article_prefers_section_path():
    assert own_article(["CHƯƠNG II", "ĐIỀU 7. X"], "Theo Điều 3") == "7"
    assert own_article([], "Điều 3. Nội dung") == "3"
    assert own_article(["Trang 4"], "Nội dung") is None


def test_heading_topic_is_normalised():
    entity = heading_entity(["ĐIỀU 12. QUYỀN CỦA CỔ ĐÔNG"])
    assert entity["name"] == "Quyền của cổ đông"
    assert entity["type"] == "tieu_de"
    assert heading_entity(["Trang 4"]) is None


def test_heading_equal_to_canonical_entity_is_not_duplicated():
    assert heading_entity(["ĐIỀU 3. HỘI ĐỒNG QUẢN TRỊ"]) is None


def test_applies_to_points_at_the_section_subject():
    chunks = [chunk("a", "Nội dung về nhiệm vụ.", ["ĐIỀU 3. NHIỆM VỤ CỦA HỘI ĐỒNG QUẢN TRỊ"])]
    link_chunks(chunks)
    names = {entity["entity_id"]: entity["name"] for entity in extract_entities("Hội đồng Quản trị")}
    assert set(names) <= set(chunks[0]["applies_to"])


def test_aliases_resolve_to_one_entity():
    long_form = extract_entities("Hội đồng Quản trị họp mỗi quý")
    short_form = extract_entities("HĐQT họp mỗi quý")
    assert [e["entity_id"] for e in long_form] == [e["entity_id"] for e in short_form]


def test_legal_documents_are_extracted():
    names = {e["name"] for e in extract_entities(
        "Căn cứ Luật Doanh nghiệp và Nghị định 155/2020/NĐ-CP của Chính phủ."
    )}
    assert "Luật Doanh nghiệp" in names
    assert "Nghị định 155/2020/NĐ-CP" in names


def test_description_comes_from_source_text():
    text = "Phần đầu không liên quan. Cổ tức được trả bằng tiền mặt. Phần cuối."
    assert describe_entity("Cổ tức", [text]) == "Cổ tức được trả bằng tiền mặt."


def test_enrichment_is_idempotent():
    class Store:
        def __init__(self):
            self.pending = [{"entity_id": "e1", "name": "Cổ tức", "samples": ["Cổ tức trả sau."]}]
            self.saved = []

        def entities_missing_embedding(self, limit):
            pending, self.pending = self.pending, []
            return pending

        def set_entity_enrichment(self, rows):
            self.saved.extend(rows)

    class Embedder:
        def embed_documents(self, texts):
            return [[0.5] for _ in texts]

    store = Store()
    assert enrich_entities(store, Embedder()) == 1
    assert enrich_entities(store, Embedder()) == 0
    assert store.saved[0]["embedding"] == [0.5]


def _paths(lines):
    nodes = pages_to_nodes([{"page": 1, "text": chr(10).join(lines)}])
    return {node["text"]: node["section_path"] for node in nodes}


def test_ordinary_text_is_not_a_heading():
    paths = _paths([
        "CHƯƠNG II. CỔ PHẦN",
        "phần vốn góp hoặc cổ phần;",
        "điều lệ.",
        "Điều 51 của Điều lệ này quy định việc giải thể.",
    ])
    assert all(path == ["CHƯƠNG II. CỔ PHẦN"] for path in paths.values())


def test_articles_are_siblings_not_nested():
    paths = _paths(["Điều 1: Đối tượng", "Nội dung một.", "", "Điều 2: Thời hạn", "Nội dung hai."])
    assert paths["Nội dung hai."] == ["Điều 2: Thời hạn"]


def test_article_stays_under_its_chapter():
    paths = _paths(["CHƯƠNG I. CHUNG", "Điều 1. A", "Một.", "", "CHƯƠNG II. RIÊNG", "Điều 2. B", "Hai."])
    assert paths["Hai."] == ["CHƯƠNG II. RIÊNG", "Điều 2. B"]


def test_ocr_lowercase_l_article_is_a_heading():
    paths = _paths(["Điều l. Phạm vi", "Nội dung."])
    assert paths["Nội dung."] == ["Điều l. Phạm vi"]


def test_numbered_titles_structure_policy_documents():
    paths = _paths(["V. QUY TRÌNH THỰC HIỆN", "5.1 XỬ LÝ VỤ VIỆC", "Nội dung.", "", "VI. HIỆU LỰC THI HÀNH", "Cuối."])
    assert paths["Nội dung."] == ["V. QUY TRÌNH THỰC HIỆN", "5.1 XỬ LÝ VỤ VIỆC"]
    assert paths["Cuối."] == ["VI. HIỆU LỰC THI HÀNH"]


def test_numbered_clause_inside_an_article_is_body_text():
    paths = _paths(["Điều 3. Quyền", "1. CỔ ĐÔNG LỚN CÓ QUYỀN", "Nội dung."])
    assert paths["Nội dung."] == ["Điều 3. Quyền"]


def test_heading_stays_with_its_long_body():
    long_body = "Câu nội dung của điều khoản này khá dài. " * 60
    chunks = AdaptiveChunker(chunk_size=800)._fallback_split("Điều 26. Thành phần" + chr(10) * 2 + long_body)
    assert chunks[0].startswith("Điều 26. Thành phần")
    assert len(chunks[0]) > 100


class SemanticStore(KeywordStore):
    def __init__(self):
        super().__init__()
        self.vector_args = None

    def vector_candidates(self, vector, kb_ids, limit, min_score=0.0, **filters):
        self.vector_args = {"vector": vector, "min_score": min_score, **filters}
        return [{"chunk_id": "synonym", "content": "Đi trễ, về sớm từ 03 lần", "via": "vector"}]


def test_graph_search_adds_semantic_hits_when_the_question_is_embedded():
    store = SemanticStore()
    hits = graph_search("Đi làm muộn bị xử lý ra sao?", store=store, query_vector=[0.2], document_id="noiquy")
    assert "synonym" in {hit["chunk_id"] for hit in hits}
    assert store.vector_args["vector"] == [0.2] and store.vector_args["document_id"] == "noiquy"


def test_semantic_search_needs_a_vector_and_can_be_switched_off(monkeypatch):
    store = SemanticStore()
    graph_search("Đi làm muộn bị xử lý ra sao?", store=store)
    assert store.vector_args is None
    monkeypatch.setattr(settings, "GRAPH_VECTOR_SEARCH", False)
    graph_search("Đi làm muộn bị xử lý ra sao?", store=store, query_vector=[0.2])
    assert store.vector_args is None


def test_chunk_embedding_backfill_is_idempotent():
    class Store:
        def __init__(self):
            self.missing = [{"chunk_id": "a", "text": "x"}, {"chunk_id": "b", "text": "y"}]
            self.written = []

        def chunks_missing_embedding(self, limit):
            batch, self.missing = self.missing[:limit], self.missing[limit:]
            return batch

        def set_chunk_embeddings(self, rows):
            self.written.extend(rows)

    class Embedder:
        def embed_documents(self, texts):
            return [[float(len(text))] for text in texts]

    store = Store()
    assert embed_chunks(store, Embedder(), batch_size=1) == 2
    assert [row["chunk_id"] for row in store.written] == ["a", "b"]
    assert embed_chunks(store, Embedder()) == 0


def test_contextual_passages_carry_the_document_and_section():
    from app.embedding_service import passage_text

    path = ["ĐIỀU 4 QUY ĐỊNH VỀ QUẢN LÝ TRUY CẬP", "3. Mật khẩu/ Passwords"]
    text = passage_text("Không được chia sẻ bí mật chứng thực.", "Chính sách an ninh thông tin", path,
                        contextual=True)
    assert text.splitlines()[0] == "Chính sách an ninh thông tin › ĐIỀU 4 QUY ĐỊNH VỀ QUẢN LÝ TRUY CẬP › 3. Mật khẩu/ Passwords"
    assert text.endswith("Không được chia sẻ bí mật chứng thực.")
    # Placeholder paths add nothing; off means the text alone, as before.
    assert passage_text("x", None, ["Trang 3"], contextual=True) == "x"
    assert passage_text("x", "T", path, contextual=False) == "x"
