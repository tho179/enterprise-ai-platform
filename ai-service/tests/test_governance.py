"""Document governance on the answer path (ADR 0003, ADR 0004).

- labels reach the citations; internal rules come before external references
- the LLM policy keeps confidential text away from providers not approved for it
- the scope selector restricts retrieval on both stores
"""
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app import llm_policy
from app.config import settings
from app.domain_router import detect_domain
from app.knowledge_graph.service import graph_search
from app.llm_client import LLM
from app.main import app
from app.rag_service import RAGService
from app.retriever import VectorRetriever


def chain(*providers):
    members = [LLM(client=None, model=f"m-{name}", provider=name) for name in providers]
    return LLM(client=None, model=members[0].model, provider="chain", members=members)


# ------------------------------------------------------------------ LLM policy
def test_policy_parses_and_any_means_every_provider():
    policy = llm_policy.parse_policy("mat=local;noi_bo=groq, gemini;cong_khai=*")
    assert policy == {"mat": {"local"}, "noi_bo": {"groq", "gemini"}, "cong_khai": None}


def test_the_strictest_label_wins_and_a_missing_label_is_internal():
    assert llm_policy.strictest(["cong_khai", "mat", "noi_bo"]) == "mat"
    assert llm_policy.strictest(["cong_khai", None]) == "noi_bo"
    assert llm_policy.strictest([]) == "noi_bo"


def test_internal_documents_never_reach_free_tiers_by_default():
    restricted = llm_policy.restrict(chain("groq", "openrouter", "gemini", "deepseek"), "noi_bo")
    assert [member.provider for member in restricted.members] == ["groq", "gemini"]
    assert llm_policy.restrict(chain("groq", "openrouter"), "cong_khai").provider == "chain"


def test_confidential_documents_need_an_approved_provider(monkeypatch):
    assert llm_policy.restrict(chain("groq", "gemini"), "mat") is None
    monkeypatch.setattr(settings, "LLM_BASE_URL", "http://ollama:11434/v1")
    local = LLM(client=None, model="qwen2.5:3b", provider="openai-compatible")
    assert llm_policy.restrict(local, "mat") is local
    monkeypatch.setattr(settings, "LLM_BASE_URL", "https://api.example.com/v1")
    assert llm_policy.restrict(local, "mat") is None


def test_an_unlisted_label_allows_no_provider(monkeypatch):
    monkeypatch.setattr(settings, "LLM_ALLOWED_PROVIDERS", "cong_khai=*")
    assert llm_policy.restrict(chain("groq"), "noi_bo") is None


# ------------------------------------------------------- answers and citations
def hit(chunk_id, text, **labels):
    return {"chunk_id": chunk_id, "content": text, "score": 1.0,
            "metadata": {"title": chunk_id, "section_path": ["Điều 4. Mật khẩu"], **labels}}


def ask(hits, llm=None, question="Điều 4 quy định mật khẩu tối thiểu bao nhiêu ký tự?", scope=None):
    rag = RAGService.__new__(RAGService)
    rag.retriever = SimpleNamespace(reranker=SimpleNamespace(enabled=False))
    rag.graph_source_type = None
    calls = []

    def fake_completion(model, messages, **kwargs):
        calls.append((model, messages))
        return "Mật khẩu tối thiểu 12 ký tự [1]."

    with patch.object(RAGService, "retrieve_hits", return_value=(hits, hits, [])), \
            patch("app.rag_service.resolve_llm", return_value=llm), \
            patch("app.rag_service.chat_completion", side_effect=fake_completion), \
            patch.object(RAGService, "_verify_answer", return_value=True):
        return rag.ask(question, scope=scope), calls


def test_internal_rule_is_cited_before_an_external_reference():
    hits = [
        hit("nist", "Điều 4. Mật khẩu tối thiểu 8 ký tự theo NIST.", authority="tham_khao_ngoai", sensitivity="cong_khai"),
        hit("attt", "Điều 4. Mật khẩu tối thiểu 12 ký tự.", authority="noi_bo_bat_buoc", sensitivity="noi_bo"),
    ]
    response, _ = ask(hits)
    assert [c.chunk_id for c in response.citations][0] == "attt"
    assert response.citations[0].authority == "noi_bo_bat_buoc"


def test_the_prompt_tells_the_llm_which_passage_is_binding():
    hits = [hit("attt", "Điều 4. Mật khẩu tối thiểu 12 ký tự.", authority="noi_bo_bat_buoc", sensitivity="noi_bo")]
    _, calls = ask(hits, llm=chain("groq"))
    prompt = calls[0][1][-1]["content"]
    assert "Loại nguồn: Quy định nội bộ (bắt buộc)" in prompt


def test_each_chat_tab_adds_its_answer_style_to_the_prompt():
    hits = [hit("attt", "Điều 4. Mật khẩu tối thiểu 12 ký tự.", authority="noi_bo_bat_buoc", sensitivity="noi_bo")]
    _, it_calls = ask(hits, llm=chain("groq"), scope="it")
    _, general = ask(hits, llm=chain("groq"), scope="chung")
    _, external = ask(hits, llm=chain("groq"), scope="tham_khao")
    assert "các bước đánh số" in it_calls[0][1][0]["content"]
    assert "Phạm vi:" not in general[0][1][0]["content"]
    assert "không phải quy định của công ty" in external[0][1][0]["content"]


def test_unknown_chat_tab_is_rejected():
    response = TestClient(app).post("/api/v1/chat/ask", json={"query": "q", "scope": "bi_mat"})
    assert response.status_code in (400, 422)


def test_scope_counts_add_up_per_domain_and_authority():
    rows = [
        {"domain": "cong_nghe_thong_tin", "authority": "noi_bo_bat_buoc", "documents": 1},
        {"domain": "cong_nghe_thong_tin", "authority": "tham_khao_ngoai", "documents": 4},
        {"domain": "nhan_su", "authority": "noi_bo_bat_buoc", "documents": 2},
    ]
    store = SimpleNamespace(scope_counts=lambda kb, roles: rows)
    with patch("app.api.v1.chat._graph_enabled", return_value=True), \
            patch("app.api.v1.chat.get_store", return_value=store):
        body = TestClient(app).get("/api/v1/chat/scopes", params={"roles": ["EMPLOYEE"]}).json()
    assert body == {"total": 7, "domains": {"cong_nghe_thong_tin": 5, "nhan_su": 2},
                    "authorities": {"noi_bo_bat_buoc": 3, "tham_khao_ngoai": 4}}


def test_confidential_passages_are_answered_verbatim_not_by_a_cloud_llm():
    hits = [hit("luong", "Điều 4. Mật khẩu tối thiểu 12 ký tự.", authority="noi_bo_bat_buoc", sensitivity="mat")]
    response, calls = ask(hits, llm=chain("groq", "gemini"))
    assert calls == []
    assert "policy:no_llm_for_mat" in response.guardrail_flags
    assert response.citations and response.model_used == "extractive-fallback"


def test_internal_passages_go_to_approved_providers_only():
    hits = [hit("attt", "Điều 4. Mật khẩu tối thiểu 12 ký tự.", authority="noi_bo_bat_buoc", sensitivity="noi_bo")]
    _, calls = ask(hits, llm=chain("openrouter", "groq"))
    used = calls[0][0]
    providers = [m.provider for m in used.members] if used.provider == "chain" else [used.provider]
    assert providers == ["groq"]


# ------------------------------------------------------------------- scope filter
def test_scope_filter_reaches_qdrant():
    captured = {}

    class FakeQdrantClient:
        def query_points(self, collection_name, query, query_filter, limit):
            captured["filter"] = query_filter
            return SimpleNamespace(points=[])

    retriever = VectorRetriever.__new__(VectorRetriever)
    retriever.embedding = SimpleNamespace(embed_query=lambda text: [0.0])
    retriever.qdrant = SimpleNamespace(client=FakeQdrantClient(), collection_name="c")
    retriever.reranker = SimpleNamespace(enabled=False)
    retriever.search("Mật khẩu?", domains=["cong_nghe_thong_tin"], authorities=["noi_bo_bat_buoc"], use_reranker=False)

    keys = {condition.key: set(condition.match.any) for condition in captured["filter"].must}
    assert keys == {"domain": {"cong_nghe_thong_tin"}, "authority": {"noi_bo_bat_buoc"}}


def test_points_not_ingested_by_the_backend_are_never_evidence():
    # A debug bootstrap copy of the charter (DOC-001) sat in Qdrant without a
    # document_code, outside the review gate; re-embedded, it outranked the
    # reviewed charter. Every search excludes such points, with or without scope.
    captured = {}

    class FakeQdrantClient:
        def query_points(self, collection_name, query, query_filter, limit):
            captured["filter"] = query_filter
            return SimpleNamespace(points=[])

    retriever = VectorRetriever.__new__(VectorRetriever)
    retriever.embedding = SimpleNamespace(embed_query=lambda text: [0.0])
    retriever.qdrant = SimpleNamespace(client=FakeQdrantClient(), collection_name="c")
    retriever.reranker = SimpleNamespace(enabled=False)
    retriever.search("Hội đồng Quản trị gồm bao nhiêu thành viên?", use_reranker=False)

    assert captured["filter"].must is None
    assert [condition.is_empty.key for condition in captured["filter"].must_not] == ["document_code"]


def test_scope_filter_reaches_the_graph():
    seen = {}

    class Store:
        def graph_candidates(self, names, kb_ids, limit, **filters):
            return []

        def text_candidates(self, text_query, kb_ids, limit, **filters):
            seen.update(filters)
            return [{"chunk_id": "c", "content": "x", "authority": "noi_bo_bat_buoc", "domain": "nhan_su", "sensitivity": "noi_bo"}]

    hits = graph_search("Nghỉ phép năm bao nhiêu ngày?", store=Store(), domains=["nhan_su"], authorities=["noi_bo_bat_buoc"])
    assert seen["domains"] == ["nhan_su"] and seen["authorities"] == ["noi_bo_bat_buoc"]
    assert hits[0]["metadata"]["sensitivity"] == "noi_bo"


def test_unknown_scope_codes_are_rejected():
    client = TestClient(app)
    response = client.post("/api/v1/chat/ask", json={"query": "q", "domains": ["bi_mat_tuyet_doi"]})
    assert response.status_code in (400, 422)


@pytest.mark.parametrize("question, domain", [
    ("Quên mật khẩu email thì làm sao?", "cong_nghe_thong_tin"),
    ("Người lao động kết hôn được nghỉ mấy ngày?", "nhan_su"),
    ("Hội đồng quản trị có bao nhiêu thành viên?", "quan_tri"),
    ("Nên bán hàng trên sàn thương mại điện tử nào?", "kinh_doanh_marketing"),
    ("Hôm nay trời đẹp không?", None),
])
def test_domain_router_suggests_a_scope(question, domain):
    assert detect_domain(question) == domain


def test_agent_skips_unlabelled_kb_attributes_under_a_scope():
    from app.agent import RuleBasedAgent

    agent = RuleBasedAgent.__new__(RuleBasedAgent)
    called = {}
    agent.kb_attribute = lambda *args: called.setdefault("kb", True)
    agent.retrieve = lambda query, mode, **kwargs: SimpleNamespace(citations=[], agent_trace=[], execution_time_ms=0)
    agent._graph_available = False
    agent._store_factory = lambda: None
    with patch("app.agent.agent.perceive", return_value=SimpleNamespace(
            attribute="von_dieu_le", as_dict=lambda: {})), \
            patch("app.agent.agent.match", side_effect=[
                SimpleNamespace(name="R1", action="kb_attribute"), SimpleNamespace(name="R9", action="refuse")]):
        agent.ask("Vốn điều lệ là bao nhiêu?", domains=["cong_nghe_thong_tin"])
    assert "kb" not in called
