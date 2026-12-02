"""Inference of the knowledge base, run as Cypher on Neo4j.

Every test works inside the rolled-back transaction of the `kb_tx` fixture:
the data graph is empty, the ontology (00) and rules (08) are the real ones,
and the queries are the real ones of 09_inference.cypher.
"""
import itertools
import random

import pytest

from app.agent import rules as agent_rules
from app.knowledge_graph import consistency, ontology, schema

Q = schema.QUERIES


def run(tx, name, **params):
    return [dict(row) for row in tx.run(Q[name], **params)]


# ------------------------------------------------------------ the ontology
def test_neo4j_and_file_hold_the_same_ontology(kb_tx):
    [row] = run(kb_tx, "ONTOLOGY_READ")
    assert ontology.from_row(row).as_comparable() == ontology.from_files().as_comparable()


def test_ontology_is_a_graph(kb_tx):
    [row] = kb_tx.run(
        """
        MATCH (a:Alias {text: 'Board of Directors', lang: 'en'})-[:ALIAS_OF]->(c:Concept)
              -[:INSTANCE_OF]->(t:EntityType)
        MATCH (:Attribute {name: 'Vốn điều lệ', single_valued: true})-[:DESCRIBES]->(v:Concept)
        MATCH (web:SourceType {name: 'web'})
        RETURN c.name AS concept, t.name AS type, v.name AS attribute_of, web.trust AS trust
        """
    )
    assert dict(row) == {"concept": "Hội đồng Quản trị", "type": "chuc_danh",
                         "attribute_of": "Vốn điều lệ", "trust": 0.6}


# ------------------------------------------------------ entity resolution
def _resolve(tx, names, entity_type="tieu_de", manual=()):
    for index, name in enumerate(names):
        tx.run(
            "CREATE (:Chunk {chunk_id: $cid})-[:MENTIONS]->(:Entity {entity_id: $eid, name: $name, type: $type})",
            cid=f"c{index}", eid=f"e{index}", name=name, type=entity_type,
        ).consume()
    for first, second, relation in manual:
        tx.run(
            f"MATCH (a:Entity {{entity_id: $a}}), (b:Entity {{entity_id: $b}}) "
            f"CREATE (a)-[:{relation} {{method: 'manual'}}]->(b)",
            a=first, b=second,
        ).consume()
    run(tx, "CLEAR_ENTITY_RESOLUTION")
    return run(tx, "INFER_ENTITY_RESOLUTION")


def test_case_and_punctuation_variants_are_same_as(kb_tx):
    [pair] = _resolve(kb_tx, ["Quyền và nghĩa vụ của cổ đông", "Quyền, nghĩa vụ của Cổ đông"])
    assert pair["relation"] == "SAME_AS" and pair["membership"] == 1.0


def test_ocr_damaged_heading_is_merged(kb_tx):
    [pair] = _resolve(kb_tx, ["Vẫn điều lệ, cổ phần, các loại chứng khoán khác",
                              "Vôn điều lệ, cô phân, các loại chứng khoán khác"])
    assert pair["relation"] == "SAME_AS"


def test_close_but_different_titles_go_to_review(kb_tx):
    [pair] = _resolve(kb_tx, ["Nhiệm vụ của Tổng Giám đốc", "Nhiệm vụ của Giám đốc"])
    assert pair["relation"] == "POSSIBLY_SAME_AS" and 0 < pair["membership"] < 1


def test_unrelated_titles_sharing_a_frame_are_not_matched(kb_tx):
    # Pairs the old SequenceMatcher rule sent to review although they differ.
    assert _resolve(kb_tx, ["Mối quan hệ với Ban điều hành", "Mối quan hệ với Ủy ban Kiểm toán"]) == []


def test_different_numbers_never_match(kb_tx):
    assert _resolve(kb_tx, ["Nghị định 155/2020/NĐ-CP", "Nghị định 156/2020/NĐ-CP"], "van_ban") == []


def test_negation_blocks_automatic_merge(kb_tx):
    # Real pair from the corpus: almost identical strings, opposite meaning.
    [pair] = _resolve(kb_tx, ["Quy trình xử lý vụ việc chưa xác định người vi phạm",
                              "Quy trình xử lý vụ việc đã xác định người vi phạm"])
    assert pair["relation"] == "POSSIBLY_SAME_AS" and pair["guard"] == "phu_dinh"


def test_manual_decisions_are_never_overridden(kb_tx):
    names = ["Quyền của cổ đông", "Quyền của Cổ đông."]
    assert _resolve(kb_tx, names, manual=[("e0", "e1", "NOT_SAME_AS")]) == []


def test_numbered_types_are_not_fuzzy_matched(kb_tx):
    assert _resolve(kb_tx, ["Điều 7", "Điều 17"], "dieu_khoan") == []


# ---------------------------------------------------- duplicates, versions
BODY = " ".join(f"điều khoản số {i} quy định nội dung quản trị công ty" for i in range(60))


def _documents(tx, docs):
    for doc in docs:
        tx.run(
            """
            CREATE (d:Document {doc_id: $id, title: $title, source_type: $type,
                                effective_date: $date, is_current: true})
            CREATE (d)-[:HAS_CHUNK]->(:Chunk {chunk_id: $id + '-0', chunk_index: 0, text: $text})
            """,
            id=doc["doc_id"], title=doc["title"], type=doc["source_type"],
            date=doc.get("effective_date"), text=doc.get("text", doc["title"]),
        ).consume()
    run(tx, "INFER_SOURCE_TRUST")


def _duplicates(tx, docs):
    _documents(tx, docs)
    texts = [{"doc_id": r["doc_id"], "text": "\n".join(r["texts"])} for r in run(tx, "DOCUMENT_TEXTS")]
    run(tx, "CLEAR_DUPLICATES")
    return run(tx, "INFER_DUPLICATES", overlaps=consistency.measure_overlaps(texts))


def test_upload_copy_is_kept_over_offline_pdf(kb_tx):
    pairs = _duplicates(kb_tx, [
        {"doc_id": "pdf", "title": "Dieu le 2021", "source_type": "pdf", "text": BODY},
        {"doc_id": "up", "title": "Điều lệ - 2021", "source_type": "upload", "text": BODY + " thêm"},
        {"doc_id": "other", "title": "Nội quy", "source_type": "pdf", "text": "nội quy lao động " * 40},
    ])
    assert [(p["duplicate"], p["keep"], p["relation"]) for p in pairs] == [("pdf", "up", "DUPLICATE_OF")]


def test_partial_overlap_is_similar_not_duplicate(kb_tx):
    kept = " ".join(f"điều khoản số {i} quy định nội dung quản trị công ty" for i in range(50))
    new = kept + " " + " ".join(f"khoản bổ sung thứ {i} về tăng vốn" for i in range(10))  # ~84% shared
    [pair] = _duplicates(kb_tx, [
        {"doc_id": "v2021", "title": "Dieu le 2021", "source_type": "pdf", "text": BODY},
        {"doc_id": "v2025", "title": "Dieu le 2025", "source_type": "pdf", "text": new},
    ])
    assert pair["relation"] == "SIMILAR_TO"


def test_series_orders_versions_by_effective_date(kb_tx):
    _documents(kb_tx, [
        {"doc_id": "d25", "title": "Dieu le cong ty 2025", "source_type": "pdf", "effective_date": "2025-01-01"},
        {"doc_id": "d21", "title": "Điều lệ công ty 2021", "source_type": "pdf", "effective_date": "2021-01-01"},
        {"doc_id": "d26", "title": "Dieu le cong ty 2026", "source_type": "pdf", "effective_date": "2026-01-01"},
        {"doc_id": "up", "title": "Điều lệ công ty - 2021", "source_type": "upload", "effective_date": "2021-01-01"},
    ])
    run(kb_tx, "CLEAR_SERIES")
    links = run(kb_tx, "INFER_SERIES")
    assert sorted((link["new"], link["old"]) for link in links) == [("d25", "d21"), ("d26", "d25")]
    [row] = kb_tx.run("MATCH (d:Document {doc_id: 'd26'}) RETURN d.is_current AS current")
    assert row["current"] is True


# ------------------------------------------------------------------ claims
ATTRIBUTES = ontology.from_files().attributes


def test_claim_extracted_through_ocr_noise():
    claims = consistency.extract_claims(
        {"chunk_id": "c1", "text": "Vôn Điều Lệ của Công Tỳ là 5.431.327.770.000 đồng (Năm nghìn bốn trăm tỷ đồng)."},
        ATTRIBUTES,
    )
    capital = [c for c in claims if c["attribute"] == "Vốn điều lệ"][0]
    assert capital["value"] == 5_431_327_770_000
    assert capital["exact"] is False and "khop_khong_dau" in capital["flags"]


def test_share_count_mismatch_is_flagged():
    # Real OCR case: 135.553.179 shares x 10.000 đ != 7.355.531.790.000 đ.
    claims = consistency.extract_claims({"chunk_id": "c1", "text": (
        "Vốn Điều Lệ của Công Ty là 7.355.531.790.000 đồng. "
        "Vốn Điều Lệ của Công Ty được chia thành 135.553.179 cổ phần với mệnh giá là 10.000 đồng."
    )}, ATTRIBUTES)
    capital = [c for c in claims if c["attribute"] == "Vốn điều lệ"][0]
    assert capital["plausible"] is False and "lech_so_co_phan_x_menh_gia" in capital["flags"]


def _resolve_claims(tx, chunks):
    _documents(tx, [
        {"doc_id": cid, "title": cid, "source_type": source, "effective_date": date, "text": text}
        for cid, text, date, source in chunks
    ])
    claims = [
        claim
        for row in run(tx, "CLAIM_SOURCE_CHUNKS")
        for claim in consistency.extract_claims(row, ATTRIBUTES)
    ]
    run(tx, "CLEAR_CLAIMS")
    run(tx, "WRITE_CLAIMS", claims=claims)
    run(tx, "INFER_CLAIM_FEATURES")
    conflicts = run(tx, "INFER_CONFLICTS")
    run(tx, "INFER_UNRESOLVED_WINNERS")
    status = {row["doc_id"]: row["status"] for row in run(tx, "CLAIMS")}
    return status, conflicts


def test_newer_document_wins_and_older_value_is_superseded(kb_tx):
    status, conflicts = _resolve_claims(kb_tx, [
        ("c21", "Vốn Điều Lệ của Công Ty là 7.267.938.180.000 đồng.", "2021-01-01", "pdf"),
        ("c25", "Vốn Điều Lệ của Công Ty là 10.623.648.220.000 đồng.", "2025-01-01", "pdf"),
    ])
    assert status == {"c21": "superseded", "c25": "accepted"}
    assert conflicts[0]["reason"] == "R2_hieu_luc_moi_hon"


def test_official_source_beats_web_summary(kb_tx):
    status, conflicts = _resolve_claims(kb_tx, [
        ("pdf", "Vốn điều lệ là 1.000.000.000.000 đồng.", "2025-01-01", "pdf"),
        ("web", "Vốn điều lệ là 2.000.000.000.000 đồng.", "2025-01-01", "web"),
    ])
    assert status == {"pdf": "accepted", "web": "superseded"}
    assert conflicts[0]["reason"] == "R3_nguon_tin_cay_hon"


def test_tie_without_rule_is_left_for_review(kb_tx):
    status, conflicts = _resolve_claims(kb_tx, [
        ("a", "Vốn điều lệ là 1.000.000.000.000 đồng.", None, "pdf"),
        ("b", "Vốn điều lệ là 2.000.000.000.000 đồng.", None, "pdf"),
    ])
    assert set(status.values()) == {"unresolved"}
    assert conflicts[0]["reason"] == "khong_phan_dinh_duoc"


def test_agreeing_sources_are_all_accepted(kb_tx):
    status, conflicts = _resolve_claims(kb_tx, [
        ("a", "mệnh giá là 10.000 đồng/cổ phần", "2020-01-01", "pdf"),
        ("b", "mệnh giá 10.000 đồng/cổ phần", "2025-01-01", "pdf"),
    ])
    assert set(status.values()) == {"accepted"} and conflicts == []


def test_changing_a_rule_in_the_kb_changes_the_decision(kb_tx):
    # Knowledge is data: make source trust outrank the effective date.
    kb_tx.run("MATCH (r:Rule {id: 'R2_hieu_luc_moi_hon'}) SET r.priority = 4").consume()
    kb_tx.run("MATCH (r:Rule {id: 'R3_nguon_tin_cay_hon'}) SET r.priority = 2").consume()
    status, conflicts = _resolve_claims(kb_tx, [
        ("pdf2021", "Vốn điều lệ là 1.000.000.000.000 đồng.", "2021-01-01", "pdf"),
        ("web2025", "Vốn điều lệ là 2.000.000.000.000 đồng.", "2025-01-01", "web"),
    ])
    assert status == {"pdf2021": "accepted", "web2025": "superseded"}
    assert conflicts[0]["reason"] == "R3_nguon_tin_cay_hon"


# ------------------------------------------------------------- agent rules
def _cases(count=400, seed=7):
    grid = itertools.product(
        [1, 5],                                     # content words
        [None, "Vốn điều lệ"],                      # attribute
        [None, "15"],                               # article
        [[], ["Hội đồng Quản trị"]],                # entities
        [True, False],                              # graph available
        [None, "kb_attribute", "retrieve:flat_rag", "retrieve:hybrid_rag"],
        [None, True, False],                        # last answered
        ["unknown", "true", "false"],               # attribute found
        [[], ["flat_rag"], ["flat_rag", "hybrid_rag"]],
        [[], ["AGENT_ENTITY_HYBRID"]],              # flags
    )
    cases = list(grid)
    return random.Random(seed).sample(cases, count)


def test_cypher_rule_selection_matches_the_offline_table(kb_tx):
    table = agent_rules.rules_from_file()
    for words, attribute, article, entities, graph, last, answered, found, tried, flags in _cases():
        obs = {"content_words": words, "attribute": attribute, "article": article, "entities": entities}
        state = {"graph_available": graph, "last_action": last, "last_answered": answered,
                 "attribute_found": found, "tried": tried}
        [row] = run(kb_tx, "SELECT_AGENT_RULE", obs=obs, state=state, flags=flags)
        offline = next(rule for rule in table if agent_rules.holds(rule, obs, state, flags))
        assert row["id"] == offline["id"], (obs, state, flags)


def test_agent_rules_are_nodes(kb_tx):
    rows = run(kb_tx, "AGENT_RULES")
    assert [row["rule"]["id"][:2] for row in rows] == [f"R{i}" for i in range(1, 10)]
    assert rows[-1]["rule"]["action"] == "refuse"


@pytest.mark.parametrize("name", ["INFER_ENTITY_RESOLUTION", "INFER_CONFLICTS", "INFER_DUPLICATES"])
def test_thresholds_are_read_from_rule_nodes(name):
    query = Q[name]
    assert "Rule" in query
    for literal in ("0.76", "0.9", "0.95", "0.8", "R1_ban_hien_hanh"):
        assert literal not in query
