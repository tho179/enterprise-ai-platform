"""Answer style per chat scope (ADR 0009).

Which documents a scope covers is decided by the backend (`ChatScope.java`),
which sends the matching `domains` / `authorities` filters with the scope key.
Here the key only adds how to write the answer for that kind of question.
"""
from __future__ import annotations

from typing import Dict, Literal, Optional

Scope = Literal["chung"]

# One scope since 2026-12-03 (ADR 0009): "Chung" keeps the default style. Answers
# citing only outside references are flagged by answer_policy and the client.
STYLES: Dict[str, str] = {}


def style(scope: Optional[str]) -> str:
    return STYLES.get(scope or "", "")
