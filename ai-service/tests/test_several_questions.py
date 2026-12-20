"""A question with several ideas is answered idea by idea (app/agent/questions.py)."""
import time

import pytest

from app.agent import RuleBasedAgent, questions
from app.rag_service import BUSY_TEXT, REFUSAL_TEXT, _without_labels
from app.schemas import AskResponse, CitationItem

TWO = "Nhiệm kỳ của HĐQT là bao lâu và Tổng Giám đốc là ai?"
PARTS = ["Nhiệm kỳ của HĐQT là bao lâu?", "Tổng Giám đốc là ai?"]


def reply(monkeypatch, parts):
    calls = []

    def chat(llm, messages, **kwargs):
        calls.append(messages)
        if isinstance(parts, Exception):
            raise parts
        return parts

    monkeypatch.setattr(questions, "resolve_llm", lambda: object())
    monkeypatch.setattr(questions.llm_policy, "restrict", lambda llm, label: llm)
    monkeypatch.setattr(questions, "chat_completion", chat)
    monkeypatch.setattr(questions, "last_usage", lambda: {"total_tokens": 7})
    return calls


def as_json(*parts):
    import json
    return json.dumps({"questions": list(parts)}, ensure_ascii=False)


@pytest.mark.parametrize("question", [
    TWO,
    "nhiem ky hdqt la bao lau va tong giam doc la ai",
    "Đi muộn bị xử lý thế nào, ai là người quyết định?",
    "Nghỉ phép năm được mấy ngày? Nghỉ cưới được mấy ngày?",
    "Nhân viên có được mang laptop về nhà không và cần xin phép ai?",
])
def test_two_question_words_with_a_joint_are_several_things(question):
    assert questions.asks_several_things(question)


@pytest.mark.parametrize("question", [
    "Tổng Giám đốc là ai?",
    "Quy trình lựa chọn và đánh giá nhà cung cấp gồm những bước nào?",
    "Quyền và nghĩa vụ của người lao động là gì?",
    "Trợ lý AI và chatbot là gì?",
    "Nhân viên có được nghỉ phép và nghỉ bù không?",
])
def test_one_question_word_is_one_question(question, monkeypatch):
    calls = reply(monkeypatch, as_json("a", "b"))
    assert questions.split(question) == ([], {}) and not calls


def test_the_split_may_copy_the_topic_but_not_add_or_lose_words(monkeypatch):
    question = "Đi muộn bị xử lý thế nào và ai quyết định?"
    good = ["Đi muộn bị xử lý thế nào?", "Ai quyết định xử lý đi muộn?"]
    reply(monkeypatch, as_json(*good))
    assert questions.split(question) == (good, {"total_tokens": 7, "calls": 1})
    for bad in (
        as_json("Đi muộn bị xử lý thế nào?", "Giám đốc nhân sự là ai?"),     # invented
        as_json("Đi muộn bị xử lý thế nào?", "Ai xử lý đi muộn?"),           # "quyết định" lost
        as_json(question),                                                   # one idea
        as_json("Đi muộn thế nào?", "Bị xử lý thế nào?", "Ai quyết định?", "Ai xử lý?"),
        "không phải JSON", '{"questions": "x"}',
    ):
        reply(monkeypatch, bad)
        assert questions.split(question)[0] == [], bad
    reply(monkeypatch, RuntimeError("429"))
    assert questions.split(question) == ([], {})


class FakeRAG:
    retriever = None

    def __init__(self, answers):
        self.answers, self.asked = answers, []

    def ask(self, query, retrieval_mode, **kwargs):
        self.asked.append(query)
        text, sources = self.answers.get(query, (REFUSAL_TEXT, []))
        return AskResponse(
            query=query, answer=text, execution_time_ms=1.0, model_used="m1" if "ai" in query else "m2",
            verified=True if sources else None, llm_usage={"total_tokens": 10}, timings_ms={"embed": 2.0},
            citations=[CitationItem(index=n, chunk_id=c, score=0.9, pages="Trang 1", snippet=c,
                                    authority="noi_bo_bat_buoc") for n, c in sources])


def agent(answers):
    rag = FakeRAG(answers)
    return RuleBasedAgent(rag=rag, graph_available=False), rag


def test_each_idea_is_searched_alone_and_the_sources_are_numbered_once(monkeypatch):
    reply(monkeypatch, as_json(*PARTS))
    bot, rag = agent({PARTS[0]: ("Năm năm [2][3].", [(2, "dieu-le"), (3, "quy-che")]),
                      PARTS[1]: ("Ông A [1], theo Điều lệ [2].", [(1, "danh-sach"), (2, "dieu-le")])})
    response = bot.ask(TWO)
    assert set(rag.asked) == set(PARTS) and response.query == TWO
    assert response.answer == (f"**{PARTS[0]}**\n\nNăm năm [1][2].\n\n**{PARTS[1]}**\n\nÔng A [3], theo Điều lệ [1].")
    assert [(c.index, c.chunk_id) for c in response.citations] == [(1, "dieu-le"), (2, "quy-che"), (3, "danh-sach")]
    assert response.verified is True and response.llm_usage["total_tokens"] == 27
    steps = [step["step"] for step in response.agent_trace]
    assert steps == list(range(len(steps))) and response.agent_trace[0]["questions"] == PARTS


def test_an_idea_without_an_answer_says_so_and_keeps_the_other(monkeypatch):
    reply(monkeypatch, as_json(*PARTS))
    bot, _ = agent({PARTS[0]: ("Năm năm [1].", [(1, "dieu-le")])})
    response = bot.ask(TWO)
    assert "Năm năm [1]." in response.answer and response.answer.endswith(REFUSAL_TEXT)
    assert len(response.citations) == 1


def test_one_greeting_less_under_each_heading():
    answer = AskResponse(query="q", answer="Chào bạn, hội đồng họp mỗi quý [1].", execution_time_ms=1.0, model_used="m",
                         citations=[CitationItem(index=1, chunk_id="c", score=1, pages="", snippet="c")])
    joined = questions.join("x", ["hđqt họp khi nào", "Hội đồng họp khi nào?"], [answer, answer])
    assert joined.answer == ("**Hđqt họp khi nào**\n\nHội đồng họp mỗi quý [1].\n\n"
                             "**Hội đồng họp khi nào?**\n\nHội đồng họp mỗi quý [1].")


def test_nothing_found_idea_by_idea_asks_the_question_whole(monkeypatch):
    reply(monkeypatch, as_json(*PARTS))
    bot, rag = agent({TWO: ("Cả câu [1].", [(1, "x")])})
    assert bot.ask(TWO).answer == "Cả câu [1]." and rag.asked[-1] == TWO


def test_without_a_model_the_question_is_asked_whole(monkeypatch):
    calls = reply(monkeypatch, as_json(*PARTS))
    bot, rag = agent({TWO: ("Cả câu [1].", [(1, "x")])})
    bot.ask(TWO, use_llm=False)
    assert not calls and set(rag.asked) == {TWO}


def test_late_ideas_are_not_started(monkeypatch):
    reply(monkeypatch, as_json(*PARTS))
    bot, rag = agent({PARTS[0]: ("Năm năm [1].", [(1, "dieu-le")])})
    quick = rag.ask
    monkeypatch.setattr(rag, "ask", lambda **kwargs: (time.sleep(0.5), quick(**kwargs))[1])
    monkeypatch.setattr("app.agent.agent.LAST_START_S", 0.4)
    response = bot.ask(TWO)
    assert set(rag.asked) == {PARTS[0]} and response.answer.endswith(BUSY_TEXT)
    assert response.cacheable is False  # the next person asking gets both


def test_the_other_citation_brackets_are_read():
    assert _without_labels("Ông A【1】【2†L3】.") == "Ông A[1][2]."
