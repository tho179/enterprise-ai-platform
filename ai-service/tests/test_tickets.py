"""IT ticket classification and handling suggestions (no network, no tokens)."""
from types import SimpleNamespace

from app import tickets
from app.llm_client import LLM


def no_llm():
    return None


def test_a_vpn_problem_is_a_network_ticket_with_high_priority():
    result = tickets.classify("Không kết nối được VPN", "Sau khi đổi mật khẩu thì VPN báo lỗi", no_llm)
    assert result["category"] == "NETWORK"
    assert result["priority"] == "HIGH"
    assert result["source"] == "rules"


def test_accents_do_not_matter():
    with_accents = tickets.classify_by_rules("Máy in không in được", "")
    without = tickets.classify_by_rules("May in khong in duoc", "")
    assert with_accents["category"] == without["category"] == "HARDWARE"


def test_a_locked_account_is_an_account_ticket():
    assert tickets.classify("Tài khoản ERP bị khóa", "Nhập sai mật khẩu nhiều lần", no_llm)["category"] == "ACCOUNT"


def test_a_whole_department_outage_is_urgent():
    result = tickets.classify("Mất mạng cả phòng kế toán", "Toàn bộ máy không vào được internet", no_llm)
    assert (result["category"], result["priority"]) == ("NETWORK", "URGENT")


def test_a_request_for_guidance_is_low_priority():
    assert tickets.classify("Đề nghị hướng dẫn cài phần mềm Zoom", "", no_llm)["priority"] == "LOW"


def test_no_keyword_gives_other_with_low_confidence():
    result = tickets.classify("Cần hỗ trợ", "Phòng họp tầng 3", no_llm)
    assert result["category"] == "OTHER"
    assert result["confidence"] < tickets.LLM_CONFIDENCE_THRESHOLD


def test_a_word_inside_another_word_does_not_count():
    # "ram" must not match inside "chương trình" (chuong trinh) or "khram".
    assert tickets.classify_by_rules("Chương trình đào tạo", "")["category"] == "OTHER"


class FakeLLMClient:
    def __init__(self, reply):
        self.reply = reply
        self.calls = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **params):
        self.calls += 1
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self.reply), finish_reason="stop")],
            usage=None,
        )


def test_the_llm_decides_only_when_the_rules_are_unsure():
    client = FakeLLMClient('{"category": "HARDWARE", "priority": "MEDIUM", "confidence": 0.8}')
    llm = LLM(client, "m", "gemini")

    unsure = tickets.classify("Cần hỗ trợ", "Phòng họp tầng 3 không chiếu được", lambda: llm)
    sure = tickets.classify("Không kết nối được VPN", "VPN lỗi", lambda: llm)

    assert unsure == {"category": "HARDWARE", "priority": "MEDIUM", "confidence": 0.8, "source": "llm"}
    assert sure["source"] == "rules"
    assert client.calls == 1


def test_an_invalid_llm_reply_keeps_the_rules_answer():
    llm = LLM(FakeLLMClient('{"category": "PRINTER"}'), "m", "gemini")
    assert tickets.classify("Cần hỗ trợ", "", lambda: llm)["source"] == "rules"


def citation():
    return SimpleNamespace(index=1, chunk_id="c1", score=0.9, pages="5", snippet="...", section_path=[])


def test_suggestions_come_from_the_kb_when_it_has_cited_passages():
    answer = "1. Kiểm tra tài khoản VPN [1].\n2. Cài lại phần mềm VPN [1]."
    result = tickets.suggest("VPN lỗi", "", "NETWORK", lambda q: SimpleNamespace(answer=answer, citations=[citation()]))
    assert result["source"] == "kb"
    assert result["steps"] == ["Kiểm tra tài khoản VPN [1].", "Cài lại phần mềm VPN [1]."]
    assert len(result["citations"]) == 1


def test_without_kb_passages_the_category_checklist_is_used():
    refusal = SimpleNamespace(answer="Chưa tìm thấy thông tin trong tài liệu.", citations=[citation()])
    result = tickets.suggest("Máy in kẹt giấy", "", "HARDWARE", lambda q: refusal)
    assert result == {"steps": tickets.CHECKLISTS["HARDWARE"], "citations": [], "source": "checklist"}


def test_a_kb_failure_still_gives_a_checklist():
    def broken(query):
        raise RuntimeError("qdrant down")

    assert tickets.suggest("Quên mật khẩu", "", None, broken)["steps"] == tickets.CHECKLISTS["ACCOUNT"]


def test_a_slow_kb_lookup_falls_back_to_the_checklist(monkeypatch):
    import time as _time

    from fastapi.testclient import TestClient

    from app.api.v1 import tickets as api
    from app.config import settings
    from app.main import app

    class SlowRag:
        def ask(self, **kwargs):
            _time.sleep(1.0)
            return SimpleNamespace(answer="1. Bước [1].", citations=[citation()])

    monkeypatch.setattr(api, "get_rag_service", lambda: SlowRag())
    monkeypatch.setattr(settings, "TICKET_SUGGEST_BUDGET_S", 0.2)
    monkeypatch.setattr(settings, "INTERNAL_API_TOKEN", "")
    started = _time.monotonic()
    response = TestClient(app).post("/api/v1/tickets/suggest", json={"title": "Máy in kẹt giấy", "category": "HARDWARE"})
    assert response.status_code == 200
    assert response.json()["source"] == "checklist"
    assert _time.monotonic() - started < 1.0
