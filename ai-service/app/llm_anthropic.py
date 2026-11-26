"""Claude through the official Anthropic SDK, as one member of the LLM chain.

Kept apart from llm_client.py, which speaks the OpenAI-compatible protocol to
every other provider. The package is imported lazily, so the service runs
without it when no ANTHROPIC_API_KEY is set.

Differences from the OpenAI-style call that matter here:
  * system messages go in the top-level `system` field, not in `messages`;
  * current models reject `temperature`, so it is not sent;
  * thinking cannot be switched off; `effort` (ANTHROPIC_EFFORT) bounds it, and
    because thinking counts against `max_tokens`, small caps such as the 40
    tokens of the verifier are raised to a floor that leaves room for it;
  * a safety refusal comes back as stop_reason "refusal" (HTTP 200) and is
    treated as a failed call, so the chain moves on.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

from app.config import settings

# Thinking and the answer share max_tokens; the verifier's 40 would cut it off.
MIN_MAX_TOKENS = 4000
# Server-side refusal fallback (beta); not offered for Haiku.
FALLBACK_BETA = "server-side-fallback-2026-07-01"


def make_client(api_key: str, timeout: float, max_retries: int):
    import anthropic

    return anthropic.Anthropic(api_key=api_key, timeout=timeout, max_retries=max_retries)


def split_messages(messages: List[Dict[str, str]]) -> Tuple[str, List[Dict[str, str]]]:
    """OpenAI-style list -> (system text, user/assistant turns)."""
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    turns = [{"role": m["role"], "content": m["content"]} for m in messages if m["role"] != "system"]
    return system, turns


def complete(client: Any, model: str, messages: List[Dict[str, str]], max_tokens: int) -> Tuple[str, Dict[str, int]]:
    """Return (reply text, usage). Raises on an empty reply or a refusal."""
    system, turns = split_messages(messages)
    params: Dict[str, Any] = {
        "model": model,
        "max_tokens": max(max_tokens, MIN_MAX_TOKENS),
        "messages": turns,
        "output_config": {"effort": settings.ANTHROPIC_EFFORT},
    }
    if system:
        params["system"] = system
    if "haiku" in model:
        response = client.messages.create(**params)
    else:
        response = client.beta.messages.create(betas=[FALLBACK_BETA], fallbacks="default", **params)

    if response.stop_reason == "refusal":
        raise ValueError(f"Claude declined the request ({getattr(response, 'stop_details', None)})")
    text = "".join(block.text for block in response.content if block.type == "text").strip()
    if not text:
        raise ValueError(f"Empty Claude reply (stop_reason={response.stop_reason})")
    usage = {
        "input_tokens": response.usage.input_tokens,
        # Includes the thinking tokens, which are billed as output.
        "output_tokens": response.usage.output_tokens,
    }
    return text, usage
