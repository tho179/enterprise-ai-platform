"""Documents named in a question: "Theo Nội quy lao động, ..." -> search that document only.

Several documents repeat the same clauses (Điều lệ 2021 / 2026 / Phụ lục sửa
đổi): when the user names one, the answer must cite that one, and the title
words ("giới thiệu chung", "Masan Consumer") must not decide which passage of
it is picked. Titles come from the non-duplicate Document nodes of the KB;
without Neo4j nothing is scoped. Naming a replaced edition ("Điều lệ 2021")
searches the edition in force, and the answer says so.
"""
from __future__ import annotations

import logging
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from app.config import settings
from app.embedding_service import fold_text

logger = logging.getLogger(__name__)

# A title must name at least this many words; shorter ones ("Quản trị") are
# ordinary words in questions.
MIN_TITLE_TOKENS = 3
# Web pages are titled "<page> - Masan Consumer"; users drop the suffix.
SITE_SUFFIX = ("masan", "consumer")
# Words that only introduce the title: "Theo trang ...", "Theo tài liệu ...",
# "trong văn bản ...", checked one word at a time right before the title.
LEAD_IN = {"theo", "trang", "tai", "lieu", "van", "ban", "trong", "cua"}
# The words that actually name a source; "của Đại hội đồng cổ đông" does not.
NAMING = {"theo", "trang", "lieu", "ban"}
MAX_DOCUMENTS = 3
# An edition is titled "Điều lệ công ty - 2021"; people also write "Điều lệ 2021"
# or "điều lệ năm 2021".
YEAR_RE = re.compile(r"(?:19|20)\d{2}")
# The number of a Vietnamese legal text: 45/2019/QH14, 81/2018/NĐ-CP, 116/2020/TT-BTC.
LEGAL_NUMBER_RE = re.compile(r"\b\d{1,4}/\d{4}/[0-9A-Za-zĐđ]+(?:-[0-9A-Za-zĐđ]+)*")
CACHE_TTL_S = 300.0

_lock = threading.Lock()
_cache: Tuple[float, List[Dict[str, str]]] = (0.0, [])


@dataclass(frozen=True)
class Scope:
    document_ids: List[str]
    titles: List[str]
    query: str  # the question without the title, used for search and scoring
    # (named edition, edition in force) when the question names an old one.
    replaced: List[Tuple[str, str]] = field(default_factory=list)


def _tokens(text: str) -> List[str]:
    return re.findall(r"[0-9a-z]+", fold_text(text))


def title_variants(title: str) -> List[Tuple[List[str], bool]]:
    """(tokens, needs_lead_in). Without its site suffix a page title is often a
    plain topic ("Đại hội đồng cổ đông"), so it only counts after "theo"/"trang"."""
    tokens = _tokens(title)
    variants = [(tokens, False)]
    if tuple(tokens[-len(SITE_SUFFIX):]) == SITE_SUFFIX:
        variants.append((tokens[: -len(SITE_SUFFIX)], True))
    # Legal texts are named by their short name or their number, not by the full
    # title: "Theo Bộ luật Lao động, ..." for "Bộ luật Lao động số 45/2019/QH14",
    # "Theo Nghị định 81/2018/NĐ-CP" for "Nghị định 81/2018/NĐ-CP quy định ...".
    number = LEGAL_NUMBER_RE.search(title)
    if number:
        variants.append((_tokens(title[: number.end()]), False))
        name = _tokens(re.sub(r"(?i)\bsố\s*$", "", title[: number.start()].strip()))
        variants.append((name, True))
    if tokens and YEAR_RE.fullmatch(tokens[-1]):
        name, year = tokens[:-1], tokens[-1]
        short = name[:-2] if name[-2:] == ["cong", "ty"] else name
        variants += [(words + [*middle, year], False) for words in (name, short) for middle in (["nam"], [])]
    return [(variant, lead) for variant, lead in variants if len(variant) >= MIN_TITLE_TOKENS]


def _find(sequence: Sequence[str], tokens: Sequence[str]) -> int:
    for start in range(len(tokens) - len(sequence) + 1):
        if list(tokens[start:start + len(sequence)]) == list(sequence):
            return start
    return -1


def _strip_title(question: str, sequence: Sequence[str]) -> str:
    """Remove the words that spell the title, and the "Theo trang" before it."""
    words = question.split()
    owner: List[int] = []  # token index -> word index
    for index, word in enumerate(words):
        owner.extend(index for _ in _tokens(word))
    start = _find(sequence, [token for word in words for token in _tokens(word)])
    if start < 0:
        return question
    first, last = owner[start], owner[start + len(sequence) - 1]
    while first > 0 and _tokens(words[first - 1]) and set(_tokens(words[first - 1])) <= LEAD_IN:
        first -= 1
    rest = words[:first] + words[last + 1:]
    stripped = " ".join(rest).strip(" ,;:-\"'“”")
    return stripped if _tokens(stripped) else question


def _load_titles() -> List[Dict[str, str]]:
    from app.knowledge_graph.pipeline import KB
    from app.knowledge_graph.service import _graph_enabled, get_store

    if not _graph_enabled():
        return []
    return get_store().document_titles(KB)


def titles() -> List[Dict[str, str]]:
    global _cache
    with _lock:
        loaded_at, rows = _cache
        if rows and time.monotonic() - loaded_at < CACHE_TTL_S:
            return rows
    try:
        rows = _load_titles()
    except Exception as exc:
        logger.warning("Document titles unavailable: %s", exc)
        return []
    with _lock:
        _cache = (time.monotonic(), rows)
    return rows


def invalidate() -> None:
    global _cache
    with _lock:
        _cache = (0.0, [])


def resolve(question: str, documents: Optional[List[Dict[str, str]]] = None) -> Optional[Scope]:
    """The documents the question names (longest title wins), or None."""
    if not settings.DOCUMENT_SCOPE:
        return None
    tokens = _tokens(question)
    best: List[Tuple[Dict[str, str], List[str]]] = []
    best_length = 0
    for document in titles() if documents is None else documents:
        for variant, needs_lead_in in title_variants(document.get("title") or ""):
            start = _find(variant, tokens)
            if len(variant) < best_length or start < 0:
                continue
            if needs_lead_in and not (start > 0 and tokens[start - 1] in NAMING):
                continue
            if len(variant) > best_length:
                best, best_length = [], len(variant)
            best.append((document, variant))
            break
    if not best:
        return None
    best = best[:MAX_DOCUMENTS]
    # An old edition leads to the one in force; two editions named at once may
    # lead to the same document.
    targets = dict(
        (document.get("current_id") or document["doc_id"],
         document.get("current_title") or document["title"])
        for document, _ in best
    )
    return Scope(
        document_ids=list(targets),
        titles=list(targets.values()),
        query=_strip_title(question, best[0][1]),
        replaced=[
            (document["title"], document["current_title"])
            for document, _ in best if document.get("current_id")
        ],
    )
