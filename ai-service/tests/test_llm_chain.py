"""LLM fallback chain and the Claude adapter, with fake clients (no network, no tokens)."""
from types import SimpleNamespace

import pytest

from app import llm_anthropic, llm_client
from app.config import settings
from app.llm_client import LLM, chat_completion, last_model, last_usage


class FakeOpenAI:
    """Mimics client.chat.completions.create; `error` is raised instead of answering."""

    def __init__(self, reply="ok", error=None, usage=(120, 30)):
        self.calls = 0
        self.reply, self.error, self.usage = reply, error, usage
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        self.timeouts = []
        self.delay = 0.0

    def with_options(self, timeout=None):
        self.timeouts.append(timeout)
        return self

    def _create(self, **params):
        self.calls += 1
        if self.delay:
            llm_client.time.sleep(self.delay)
        if self.error:
            raise self.error
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self.reply), finish_reason="stop")],
            usage=SimpleNamespace(prompt_tokens=self.usage[0], completion_tokens=self.usage[1]),
        )


class QuotaError(Exception):
    status_code = 429

    def __init__(self, body):
        super().__init__("Error code: 429")
        self.response = SimpleNamespace(text=body)


def chain(*members):
    return LLM(client=None, model=members[0].model, provider="chain", members=list(members))


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    llm_client._resting.clear()
    monkeypatch.setattr(settings, "LLM_COOLDOWN_S", 600.0)
    monkeypatch.setattr(settings, "LLM_MIN_INTERVAL_S", 0.0)
    yield
    llm_client._resting.clear()


def test_a_rate_limited_model_hands_over_to_the_next_one():
    first = LLM(FakeOpenAI(error=QuotaError("GenerateRequestsPerMinute")), "gemini-3.5-flash", "gemini")
    second = LLM(FakeOpenAI(reply="Câu trả lời", usage=(900, 60)), "gemini-3.5-flash-lite", "gemini")

    assert chat_completion(chain(first, second), [{"role": "user", "content": "q"}]) == "Câu trả lời"
    assert last_model() == "gemini-3.5-flash-lite"
    assert last_usage() == {"input_tokens": 900, "output_tokens": 60}


def test_a_failed_model_rests_and_is_not_called_again_during_its_cooldown():
    failing = FakeOpenAI(error=QuotaError("GenerateRequestsPerMinute"))
    first = LLM(failing, "a", "gemini")
    second = LLM(FakeOpenAI(), "b", "gemini")
    llm = chain(first, second)

    chat_completion(llm, [{"role": "user", "content": "q1"}])
    chat_completion(llm, [{"role": "user", "content": "q2"}])

    assert failing.calls == 1
    assert llm_client.resting_members() == ["gemini:a"]


def test_a_spent_daily_quota_rests_for_at_least_an_hour(monkeypatch):
    monkeypatch.setattr(settings, "LLM_COOLDOWN_S", 60.0)
    first = LLM(FakeOpenAI(error=QuotaError('"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"')), "a", "gemini")
    chat_completion(chain(first, LLM(FakeOpenAI(), "b", "gemini")), [{"role": "user", "content": "q"}])

    remaining = llm_client._resting["gemini:a"] - llm_client.time.monotonic()
    assert remaining > 3500


def test_a_per_minute_limit_rests_the_model_about_a_minute_not_ten():
    first = LLM(FakeOpenAI(error=QuotaError("GenerateRequestsPerMinutePerProjectPerModel-FreeTier")), "a", "gemini")
    chat_completion(chain(first, LLM(FakeOpenAI(), "b", "gemini")), [{"role": "user", "content": "q"}])

    remaining = llm_client._resting["gemini:a"] - llm_client.time.monotonic()
    assert 50 < remaining <= 65


def test_each_attempt_gets_only_the_time_left_in_the_budget(monkeypatch):
    monkeypatch.setattr(settings, "LLM_TIMEOUT_S", 90.0)
    answering = FakeOpenAI()
    chat_completion(chain(LLM(answering, "a", "gemini")), [{"role": "user", "content": "q"}], budget_s=15)
    assert 0 < answering.timeouts[0] <= 15


def test_a_slow_model_is_cut_short_only_while_another_can_take_over(monkeypatch):
    monkeypatch.setattr(settings, "LLM_TIMEOUT_S", 90.0)
    monkeypatch.setattr(settings, "LLM_FAILOVER_S", 8.0)
    ask = [{"role": "user", "content": "q"}]
    slow, last = FakeOpenAI(error=TimeoutError("slow")), FakeOpenAI()
    assert chat_completion(chain(LLM(slow, "a", "groq"), LLM(last, "b", "gemini")), ask, budget_s=45)
    assert slow.timeouts[0] == 8.0 and 8.0 < last.timeouts[0] <= 45
    on_this_machine = FakeOpenAI()
    chat_completion(chain(LLM(on_this_machine, "c", "local"), LLM(FakeOpenAI(), "d", "gemini")), ask, budget_s=45)
    assert 8.0 < on_this_machine.timeouts[0] <= 45


def test_no_further_model_is_tried_once_the_budget_is_spent(monkeypatch):
    slow = FakeOpenAI(error=TimeoutError("slow"))
    slow.delay = 0.3
    never = FakeOpenAI()
    monkeypatch.setattr(llm_client, "MIN_ATTEMPT_S", 4.0)
    with pytest.raises(TimeoutError):
        chat_completion(chain(LLM(slow, "a", "gemini"), LLM(never, "b", "gemini")),
                        [{"role": "user", "content": "q"}], budget_s=4.2)
    assert never.calls == 0


def test_when_every_model_fails_the_last_error_reaches_the_caller():
    first = LLM(FakeOpenAI(error=QuotaError("x")), "a", "gemini")
    second = LLM(FakeOpenAI(error=TimeoutError("slow")), "b", "deepseek")

    with pytest.raises(TimeoutError):
        chat_completion(chain(first, second), [{"role": "user", "content": "q"}])


def test_entries_without_a_key_are_skipped(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "g-key")
    monkeypatch.setattr(settings, "DEEPSEEK_API_KEY", "")
    monkeypatch.setattr(settings, "ANTHROPIC_API_KEY", "")
    members = llm_client.parse_chain(
        "gemini:gemini-3.5-flash, deepseek:deepseek-chat, anthropic:claude-opus-5-5, gemini:gemini-3.5-flash-lite"
    )
    assert [m.name for m in members] == ["gemini:gemini-3.5-flash", "gemini:gemini-3.5-flash-lite"]


def test_an_entry_can_set_its_own_gemini_reasoning_effort(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "g-key")
    monkeypatch.setattr(settings, "GEMINI_REASONING_EFFORT", "none")
    lite, flash = llm_client.parse_chain("gemini:gemini-3.5-flash-lite@minimal,gemini:gemini-3.5-flash")
    assert (lite.model, lite.extra_params) == ("gemini-3.5-flash-lite", {"reasoning_effort": "minimal"})
    assert flash.extra_params == {"reasoning_effort": "none"}


def test_without_a_chain_the_single_model_settings_still_apply(monkeypatch):
    monkeypatch.setattr(settings, "LLM_CHAIN", "")
    monkeypatch.setattr(settings, "LLM_BASE_URL", "")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "g-key")
    llm = llm_client.resolve_llm()
    assert (llm.provider, llm.model, llm.members) == ("gemini", settings.GEMINI_MODEL, [])


# ------------------------------------------------------------------ Claude adapter

class FakeAnthropic:
    """Records the request; answers with the given content blocks and stop reason."""

    def __init__(self, blocks, stop_reason="end_turn"):
        self.requests = []
        response = SimpleNamespace(
            content=blocks,
            stop_reason=stop_reason,
            stop_details=None,
            usage=SimpleNamespace(input_tokens=1500, output_tokens=220),
        )

        def create(**params):
            self.requests.append(params)
            return response

        self.with_options = lambda timeout=None: self
        self.messages = SimpleNamespace(create=create)
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=create))


def text(value):
    return SimpleNamespace(type="text", text=value)


def test_claude_gets_the_system_prompt_apart_and_no_temperature():
    client = FakeAnthropic([SimpleNamespace(type="thinking", thinking=""), text("Có 03 đến 11 thành viên [1].")])
    reply, usage = llm_anthropic.complete(
        client,
        "claude-opus-5-5",
        [{"role": "system", "content": "Chỉ trả lời từ ngữ cảnh."}, {"role": "user", "content": "HĐQT có mấy người?"}],
        max_tokens=40,
    )

    request = client.requests[0]
    assert reply == "Có 03 đến 11 thành viên [1]."
    assert usage == {"input_tokens": 1500, "output_tokens": 220}
    assert request["system"] == "Chỉ trả lời từ ngữ cảnh."
    assert request["messages"] == [{"role": "user", "content": "HĐQT có mấy người?"}]
    assert "temperature" not in request
    assert request["max_tokens"] >= llm_anthropic.MIN_MAX_TOKENS  # room for thinking
    assert request["fallbacks"] == "default"


def test_haiku_is_called_without_the_fallback_beta():
    client = FakeAnthropic([text("ok")])
    llm_anthropic.complete(client, "claude-haiku-5-5", [{"role": "user", "content": "q"}], 100)
    assert "fallbacks" not in client.requests[0] and "betas" not in client.requests[0]


def test_a_claude_refusal_counts_as_a_failed_call_so_the_chain_moves_on():
    with pytest.raises(ValueError):
        llm_anthropic.complete(FakeAnthropic([], stop_reason="refusal"), "claude-opus-5-5", [{"role": "user", "content": "q"}], 100)
