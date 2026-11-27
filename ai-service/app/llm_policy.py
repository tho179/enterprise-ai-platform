"""Which LLM providers may read which documents (ADR 0004, OWASP LLM02).

Every document carries a sensitivity label (ADR 0003):
  mat        confidential   only providers approved for it; by default the local
                            model (Ollama). None configured: verbatim answer, the
                            text never leaves the machine
  noi_bo     internal       the main providers, not free tiers that may keep or
                            train on prompts (OpenRouter free models)
  cong_khai  public         any provider

The strictest label among the passages sent decides, and a passage without a
label counts as internal. The mapping is LLM_ALLOWED_PROVIDERS, e.g.
  "mat=local;noi_bo=local,groq,gemini,anthropic,openai;cong_khai=*".
Changing it is a decision for the data owner (legal: Law 91/2025/QH15 on personal
data, cross-border transfer), recorded in docs/engineering/adr/0004.
"""
from __future__ import annotations

import logging
from typing import Dict, Iterable, Optional, Set

from app.config import settings
from app.llm_client import LLM

logger = logging.getLogger(__name__)

SENSITIVITY_RANK = {"cong_khai": 0, "noi_bo": 1, "mat": 2}
DEFAULT_SENSITIVITY = "noi_bo"
ANY = "*"
# The single-model setting (LLM_BASE_URL) is "local" only when it points here.
_LOCAL_HOSTS = ("ollama", "localhost", "127.0.0.1", "host.docker.internal")


def parse_policy(spec: str) -> Dict[str, Optional[Set[str]]]:
    """"mat=local;noi_bo=groq,gemini;cong_khai=*" -> {label: providers or None for any}."""
    policy: Dict[str, Optional[Set[str]]] = {}
    for part in (spec or "").split(";"):
        if "=" not in part:
            continue
        label, providers = (item.strip() for item in part.split("=", 1))
        names = {name.strip().lower() for name in providers.split(",") if name.strip()}
        policy[label] = None if ANY in names else names
    return policy


def strictest(labels: Iterable[Optional[str]]) -> str:
    """The most sensitive label; missing or unknown labels count as internal."""
    best = None
    for label in labels:
        label = label if label in SENSITIVITY_RANK else DEFAULT_SENSITIVITY
        if best is None or SENSITIVITY_RANK[label] > SENSITIVITY_RANK[best]:
            best = label
    return best or DEFAULT_SENSITIVITY


def provider_of(llm: LLM) -> str:
    if llm.provider == "openai-compatible":
        base = (settings.LLM_BASE_URL or "").lower()
        return "local" if any(host in base for host in _LOCAL_HOSTS) else "custom"
    return llm.provider


def allowed_providers(sensitivity: str) -> Optional[Set[str]]:
    """Providers allowed for this label; None means any. Unlisted labels allow none."""
    policy = parse_policy(settings.LLM_ALLOWED_PROVIDERS)
    return policy.get(sensitivity, set())


def restrict(llm: Optional[LLM], sensitivity: str) -> Optional[LLM]:
    """The LLM (or chain) cut down to the providers allowed for the label; None if none."""
    if llm is None:
        return None
    allowed = allowed_providers(sensitivity)
    if allowed is None:
        return llm
    if llm.provider == "chain":
        members = [member for member in llm.members if provider_of(member) in allowed]
        if not members:
            logger.info("LLM policy: no provider allowed for %s documents", sensitivity)
            return None
        if len(members) == 1:
            return members[0]
        return LLM(client=None, model=members[0].model, provider="chain", members=members)
    if provider_of(llm) in allowed:
        return llm
    logger.info("LLM policy: %s not allowed for %s documents", provider_of(llm), sensitivity)
    return None
