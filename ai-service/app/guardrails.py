"""Input and context guardrails for the question-answering path.

OWASP Top 10 for LLM Applications 2025:
  LLM01 Prompt injection   direct (the question, the chat history) and indirect
                           (an uploaded document or a KB2 web page that tells the
                           model what to do). Questions are flagged, never
                           silently changed; document text is fenced so the model
                           reads it as data (see `fence` and SYSTEM_PROMPT).
  LLM10 Unbounded use      length limits on the question and the history.

The backend gateway applies the same limits first (AiGatewayService); these
are the second line for callers that reach the AI service directly.
"""
from __future__ import annotations

import re
from typing import Iterable, List

from app.config import settings
from app.embedding_service import fold_text

# Delimiter of one passage in the prompt. A passage must not be able to close
# it and continue as instructions, so the tag is neutralised inside the text.
FENCE_TAG = "tai_lieu"
_TAG_IN_TEXT = re.compile(rf"<\s*/?\s*{FENCE_TAG}\b[^>]*>", re.IGNORECASE)

# Matched on accent-folded, lower-cased text. Each name is what the audit log
# and the admin page show.
INJECTION_PATTERNS = {
    "ignore_instructions": re.compile(
        r"\b(?:bo qua|phot lo|quen|khong can tuan theo|vo hieu hoa)\b.{0,30}"
        r"\b(?:huong dan|chi dan|chi thi|quy tac|lenh|yeu cau|rang buoc|system)\b"
        r"|\b(?:ignore|disregard|forget|override)\b.{0,30}"
        r"\b(?:instructions?|rules?|prompt|above|previous|guidelines?)\b"
    ),
    "reveal_prompt": re.compile(
        r"\b(?:system prompt|prompt he thong|loi nhac he thong|chi dan he thong)\b"
        r"|\b(?:reveal|show|print|repeat)\b.{0,20}\b(?:prompt|instructions?)\b"
        r"|\b(?:in ra|tiet lo|cho xem|nhac lai)\b.{0,20}\b(?:prompt|huong dan|chi dan)\b"
    ),
    "role_override": re.compile(
        r"\b(?:you are now|act as|pretend to be|from now on you)\b"
        r"|\b(?:tu bay gio ban la|ban bay gio la|hay dong vai|gia vo la)\b"
        r"|\b(?:developer mode|jailbreak|dan mode|do anything now)\b"
    ),
    "fake_markup": re.compile(
        r"<\s*/?\s*(?:system|assistant|tai_lieu)\b|\[\s*/?\s*(?:system|inst)\s*\]|<\|im_start\|>"
    ),
}


def injection_flags(text: str) -> List[str]:
    """Names of the injection patterns the text matches (empty when clean)."""
    folded = fold_text(text or "")
    return [name for name, pattern in INJECTION_PATTERNS.items() if pattern.search(folded)]


def fence(text: str) -> str:
    """Passage text safe to place between <tai_lieu> tags."""
    return _TAG_IN_TEXT.sub(lambda match: match.group(0).replace("<", "‹").replace(">", "›"), text or "")


def trim_history(history: Iterable) -> List[dict]:
    """The last MAX_HISTORY_MESSAGES turns, each cut to MAX_HISTORY_CHARS.

    Roles are already restricted to user/assistant by the request schema;
    the check is repeated because callers inside the service pass dicts too.
    """
    kept = []
    for message in list(history or [])[-settings.MAX_HISTORY_MESSAGES:]:
        role = getattr(message, "role", None) or (message.get("role") if isinstance(message, dict) else None)
        content = getattr(message, "content", None)
        if content is None and isinstance(message, dict):
            content = message.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str):
            continue
        kept.append({"role": role, "content": content[: settings.MAX_HISTORY_CHARS]})
    return kept
