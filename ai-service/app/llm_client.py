"""One place to resolve and call the configured LLM.

Every provider except Claude is reached through the OpenAI-compatible API;
Claude goes through the Anthropic SDK (app/llm_anthropic.py).

Two ways to configure it:
  * LLM_CHAIN (recommended): an ordered list of "provider:model" entries. A
    model that is rate limited (429), failing (5xx), unreachable or empty rests
    for LLM_COOLDOWN_S and the next entry answers. Free tiers of several models
    and providers therefore add up instead of stopping at the first quota.
  * Without LLM_CHAIN, the single model picked by precedence: LLM_BASE_URL
    (Ollama, vLLM, ...), then Gemini, then OpenAI.
With nothing usable `resolve_llm` returns None and callers answer extractively.

`last_model()` and `last_usage()` tell the caller which model answered the
latest call in this context and how many tokens it used.
"""
import contextvars
import json
import logging
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from openai import OpenAI

from app.config import settings

logger = logging.getLogger(__name__)

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

# provider -> (settings attribute holding the key, OpenAI-compatible base URL)
OPENAI_COMPATIBLE = {
    "gemini": ("GEMINI_API_KEY", GEMINI_BASE_URL),
    "openai": ("OPENAI_API_KEY", None),
    "deepseek": ("DEEPSEEK_API_KEY", "https://api.deepseek.com"),
    "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1"),
    "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1"),
}

_last_model: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("llm_last_model", default=None)
_last_usage: contextvars.ContextVar[Optional[Dict[str, int]]] = contextvars.ContextVar("llm_last_usage", default=None)


@dataclass
class LLM:
    client: Any
    model: str
    provider: str
    extra_params: Dict[str, Any] = field(default_factory=dict)
    # Set on a chain: the members tried in order.
    members: List["LLM"] = field(default_factory=list)

    @property
    def name(self) -> str:
        return f"{self.provider}:{self.model}"


def _usable(key: str) -> bool:
    key = (key or "").strip()
    return bool(key) and not key.startswith("your_")


def _client(api_key: str, base_url: Optional[str] = None, max_retries: int = 3) -> OpenAI:
    return OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=settings.LLM_TIMEOUT_S,
        max_retries=max_retries,
    )


def build_member(provider: str, model: str) -> Optional[LLM]:
    """One chain entry, or None when its key (or endpoint) is not configured."""
    provider = provider.strip().lower()
    # "model@effort" sets Gemini's reasoning effort for this entry only: some
    # models reject the global "none" (gemini-3.5-flash-lite needs "minimal").
    model, _, effort = model.strip().partition("@")
    model = model.strip()
    if not model:
        return None
    # Inside a chain a failing model is skipped, not retried (max_retries=0):
    # retrying a rate-limited free model only waits on the same queue, while
    # the next model in the chain can answer at once.
    if provider == "anthropic":
        if not _usable(settings.ANTHROPIC_API_KEY):
            return None
        try:
            from app.llm_anthropic import make_client
        except ImportError:  # pragma: no cover - package not installed
            logger.warning("ANTHROPIC_API_KEY is set but the anthropic package is missing")
            return None
        return LLM(make_client(settings.ANTHROPIC_API_KEY.strip(), settings.LLM_TIMEOUT_S, 0), model, "anthropic")
    if provider == "local":
        if not settings.LLM_BASE_URL.strip():
            return None
        return LLM(_client(settings.LLM_API_KEY or "local", settings.LLM_BASE_URL.strip(), 0), model, "local")
    if provider not in OPENAI_COMPATIBLE:
        logger.warning("Unknown LLM provider %r in LLM_CHAIN", provider)
        return None
    key_name, base_url = OPENAI_COMPATIBLE[provider]
    key = getattr(settings, key_name)
    if not _usable(key):
        return None
    extra = {"reasoning_effort": effort.strip() or settings.GEMINI_REASONING_EFFORT} if provider == "gemini" else {}
    return LLM(_client(key.strip(), base_url, 0), model, provider, extra)


def parse_chain(spec: str) -> List[LLM]:
    members = []
    for entry in (spec or "").split(","):
        if ":" not in entry:
            continue
        provider, model = entry.split(":", 1)
        member = build_member(provider, model)
        if member is not None:
            members.append(member)
    return members


def resolve_llm() -> Optional[LLM]:
    if settings.LLM_CHAIN.strip():
        members = parse_chain(settings.LLM_CHAIN)
        if len(members) == 1:
            return members[0]
        if members:
            return LLM(client=None, model=members[0].model, provider="chain", members=members)
        logger.warning("LLM_CHAIN has no usable entry; falling back to the single-model settings")
    if settings.LLM_BASE_URL.strip() and settings.LLM_MODEL.strip():
        return LLM(
            client=_client(settings.LLM_API_KEY or "local", settings.LLM_BASE_URL.strip()),
            model=settings.LLM_MODEL.strip(),
            provider="openai-compatible",
        )
    if _usable(settings.GEMINI_API_KEY):
        return LLM(
            client=_client(settings.GEMINI_API_KEY.strip(), GEMINI_BASE_URL),
            model=settings.GEMINI_MODEL,
            provider="gemini",
            extra_params={"reasoning_effort": settings.GEMINI_REASONING_EFFORT},
        )
    if _usable(settings.OPENAI_API_KEY):
        return LLM(
            client=_client(settings.OPENAI_API_KEY.strip()),
            model=settings.OPENAI_MODEL,
            provider="openai",
        )
    return None


_throttle_lock = threading.Lock()
_next_call_at = 0.0


def _wait_for_slot() -> None:
    global _next_call_at
    interval = settings.LLM_MIN_INTERVAL_S
    if interval <= 0:
        return
    with _throttle_lock:
        now = time.monotonic()
        wait = max(0.0, _next_call_at - now)
        _next_call_at = max(now, _next_call_at) + interval
    if wait:
        time.sleep(wait)


# member name -> monotonic time until which it is skipped
_resting: Dict[str, float] = {}
# An attempt with less time than this left is not worth starting.
MIN_ATTEMPT_S = 4.0
_resting_lock = threading.Lock()


def _rest_seconds(error: Exception) -> float:
    """How long a failed model sits out, by what went wrong."""
    detail = f"{error} {getattr(getattr(error, 'response', None), 'text', '')}"
    if "PerDay" in detail:              # spent daily quota: back only after the reset
        return max(settings.LLM_COOLDOWN_S, 3600.0)
    if getattr(error, "status_code", None) == 429 or "PerMinute" in detail:
        return 65.0                     # per-minute limit: free again within a minute
    if isinstance(error, TimeoutError) or "Timeout" in type(error).__name__:
        return 120.0                    # slow right now; try it again soon
    return settings.LLM_COOLDOWN_S


def _rest(member: LLM, error: Exception) -> None:
    seconds = _rest_seconds(error)
    with _resting_lock:
        _resting[member.name] = time.monotonic() + seconds
    logger.warning("LLM %s unavailable (%s); resting %.0f s", member.name, type(error).__name__, seconds)


def _is_resting(member: LLM) -> bool:
    with _resting_lock:
        until = _resting.get(member.name, 0.0)
    return time.monotonic() < until


def resting_members() -> List[str]:
    now = time.monotonic()
    with _resting_lock:
        return sorted(name for name, until in _resting.items() if until > now)


def _call_one(
    llm: LLM,
    messages: List[Dict[str, str]],
    temperature: float,
    max_tokens: int,
    timeout: Optional[float] = None,
) -> str:
    _wait_for_slot()
    # OpenAI and Anthropic SDK clients take a per-request timeout this way;
    # any other client (tests, custom adapters) is used as it is.
    client = llm.client.with_options(timeout=timeout) if timeout and hasattr(llm.client, "with_options") else llm.client
    if llm.provider == "anthropic":
        from app.llm_anthropic import complete

        content, usage = complete(client, llm.model, messages, max_tokens)
    else:
        completion = client.chat.completions.create(
            model=llm.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **llm.extra_params,
        )
        content = (completion.choices[0].message.content or "").strip()
        if not content:
            raise ValueError(f"Empty LLM reply (finish_reason={completion.choices[0].finish_reason})")
        raw_usage = getattr(completion, "usage", None)
        usage = {
            "input_tokens": getattr(raw_usage, "prompt_tokens", 0) or 0,
            "output_tokens": getattr(raw_usage, "completion_tokens", 0) or 0,
        }
    _last_model.set(llm.model)
    _last_usage.set(usage)
    return content


def chat_completion(
    llm: LLM,
    messages: List[Dict[str, str]],
    temperature: float = 0.2,
    max_tokens: Optional[int] = None,
    budget_s: Optional[float] = None,
) -> str:
    """Return the reply text; raises when no model could answer, so callers can fall back.

    `budget_s` bounds the whole call, every model of the chain included: each
    attempt gets at most what is left (and at most LLM_TIMEOUT_S, or
    LLM_FAILOVER_S while another model of the chain can take over), and once
    under MIN_ATTEMPT_S is left no further model is tried.
    """
    limit = max_tokens or settings.LLM_MAX_TOKENS
    deadline = time.monotonic() + budget_s if budget_s else None

    def attempt_timeout() -> float:
        if deadline is None:
            return settings.LLM_TIMEOUT_S
        return max(0.0, min(settings.LLM_TIMEOUT_S, deadline - time.monotonic()))

    if not llm.members:
        return _call_one(llm, messages, temperature, limit, attempt_timeout())

    last_error: Optional[Exception] = None
    for position, member in enumerate(llm.members):
        if _is_resting(member):
            continue
        timeout = attempt_timeout()
        # A slow model is dropped for the next one, except the model on this
        # machine (slow by nature) and the last one able to answer.
        if member.provider != "local" and any(not _is_resting(other) for other in llm.members[position + 1:]):
            timeout = min(timeout, settings.LLM_FAILOVER_S)
        if timeout < MIN_ATTEMPT_S:
            last_error = last_error or TimeoutError(f"LLM budget of {budget_s:.0f} s spent")
            break
        try:
            return _call_one(member, messages, temperature, limit, timeout)
        except Exception as exc:  # any failure: rest this member, try the next one
            last_error = exc
            _rest(member, exc)
    if last_error is None:
        raise RuntimeError("Every model in LLM_CHAIN is resting after recent failures")
    raise last_error


def last_model() -> Optional[str]:
    """Model that answered the latest successful call in this context."""
    return _last_model.get()


def last_usage() -> Optional[Dict[str, int]]:
    """Token usage of the latest successful call in this context."""
    return _last_usage.get()


def parse_json_object(raw: str) -> Optional[Dict[str, Any]]:
    """Read the first JSON object from a reply that may be wrapped in prose."""
    match = re.search(r"\{.*\}", raw or "", re.DOTALL)
    if not match:
        return None
    try:
        value = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None
