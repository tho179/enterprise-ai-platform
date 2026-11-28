"""Legal texts are found by their short name or number; internal passages keep a
place among the candidates when laws on the same topic outnumber them."""
from app.document_scope import resolve
from app.rag_service import _internal_authorities, _rerank_pool

LAWS = [
    {"doc_id": "blld", "title": "Bộ luật Lao động số 45/2019/QH14", "source_type": "upload"},
    {"doc_id": "nd81", "title": "Nghị định 81/2018/NĐ-CP quy định chi tiết Luật Thương mại về xúc tiến thương mại",
     "source_type": "upload"},
    {"doc_id": "ldn", "title": "Luật Doanh nghiệp số 59/2020/QH14", "source_type": "upload"},
    {"doc_id": "tuldtt", "title": "Thỏa ước lao động tập thể", "source_type": "upload"},
]


def test_a_law_is_named_by_its_short_name_after_theo():
    scope = resolve("Theo Bộ luật Lao động 2019, thời gian thử việc tối đa là bao lâu?", LAWS)
    assert scope.document_ids == ["blld"]
    assert "thử việc" in scope.query and "Bộ luật" not in scope.query
    assert resolve("Theo Luật Doanh nghiệp, Ban kiểm soát có bao nhiêu thành viên?", LAWS).document_ids == ["ldn"]


def test_a_decree_is_named_by_its_number():
    scope = resolve("Theo Nghị định 81/2018/NĐ-CP, giá trị khuyến mại tối đa là bao nhiêu?", LAWS)
    assert scope.document_ids == ["nd81"]


def test_the_short_name_alone_is_a_topic():
    # "Bộ luật Lao động quy định ..." without "theo" does not restrict the search.
    assert resolve("Bộ luật lao động quy định thử việc thế nào?", LAWS) is None


def _hit(chunk, authority):
    return {"chunk_id": chunk, "metadata": {"authority": authority}}


def test_internal_hits_join_a_pool_filled_by_external_ones():
    hits = [_hit(f"law{i}", "tham_khao_ngoai") for i in range(10)]
    hits += [_hit("rule1", "noi_bo_bat_buoc"), _hit("law10", "tham_khao_ngoai"), _hit("guide1", "noi_bo_huong_dan")]
    pool, rest = _rerank_pool(hits, 10, 5)
    assert [hit["chunk_id"] for hit in pool[10:]] == ["rule1", "guide1"]
    assert [hit["chunk_id"] for hit in rest] == ["law10"]


def test_pool_is_unchanged_without_external_hits_or_reserve():
    hits = [_hit(f"rule{i}", "noi_bo_bat_buoc") for i in range(12)]
    assert _rerank_pool(hits, 10, 5) == (hits[:10], hits[10:])
    mixed = [_hit("law", "tham_khao_ngoai")] + hits
    assert _rerank_pool(mixed, 10, 0) == (mixed[:10], mixed[10:])


def test_internal_search_labels_follow_the_tab():
    assert _internal_authorities(None) == ["noi_bo_bat_buoc", "noi_bo_huong_dan"]
    assert _internal_authorities(["noi_bo_bat_buoc"]) == ["noi_bo_bat_buoc"]
    assert _internal_authorities(["tham_khao_ngoai"]) is None


def test_questions_about_this_company_are_told_apart_from_general_ones():
    from app.answer_policy import about_the_company

    assert about_the_company("Công ty có bao nhiêu nhân viên?")
    assert about_the_company("Số lượng thành viên Ban Kiểm soát của công ty là bao nhiêu?")
    assert about_the_company("Nhân viên mới ở công ty mình được nghỉ phép mấy ngày?")
    assert not about_the_company("Công ty đại chúng là gì?")
    assert not about_the_company("Điều kiện thành lập công ty chứng khoán là gì?")
    assert not about_the_company("Thời gian thử việc tối đa là bao lâu?")


def test_the_graphs_best_hits_are_always_scored():
    hits = [_hit(f"v{i}", "noi_bo_bat_buoc") for i in range(30)] + [_hit("queenbee", "tham_khao_ngoai")]
    pool, rest = _rerank_pool(hits, 10, 5, graph_head=["queenbee", "v3"])
    assert [hit["chunk_id"] for hit in pool[10:]] == ["queenbee"]
    assert "queenbee" not in [hit["chunk_id"] for hit in rest] and len(pool) + len(rest) == len(hits)


def test_english_function_words_are_not_content_terms():
    from app.answer_policy import _content_terms

    assert _content_terms("What is Queenbee used for?") == {"queenbee", "used"}
    # Folded Vietnamese syllables that look English stay: "ít nhất", "tổ chức".
    assert {"it", "nhat", "to", "chuc"} <= _content_terms("ít nhất tổ chức")
