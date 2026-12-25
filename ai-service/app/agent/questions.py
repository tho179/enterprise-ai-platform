"""A question that asks several things: split it, and join the answers.

"Nhiệm kỳ của HĐQT là bao lâu và Tổng Giám đốc là ai?" retrieved once fills the
evidence with the idea that scores best, and the other one is answered from
passages that never speak of it. Each idea is therefore asked on its own.

An LLM does the splitting, because the second idea often borrows its topic from
the first ("... và mức phạt là bao nhiêu?"). It may only rearrange the words of
the question: anything added or lost, and the question is asked whole.
"""
from __future__ import annotations

import logging
import re
from typing import Dict, List, Optional, Set, Tuple

from app import llm_policy
from app.config import settings
from app.embedding_service import fold_text
from app.llm_client import chat_completion, last_usage, parse_json_object, resolve_llm
from app.schemas import AskResponse, CitationItem

logger = logging.getLogger(__name__)

MAX_PARTS = 3

# Asked in words, not by meaning: a false alarm costs one short LLM call.
_CUE = (r"(?:\bai\b|\bbao (?:nhieu|lau|gio)\b|\bnao\b|\bgi\b|\bra sao\b|\b(?:lam|tai|vi) sao\b|\bo dau\b|\bliet ke\b"
        r"|\bmay (?:ngay|thang|nam|gio|lan|nguoi|buoc|loai|muc|cap|bac|thanh vien)\b"
        r"|\bkhong(?= *(?:[?,;]|va\b|$)))")
_SEVERAL = re.compile(rf"{_CUE}.*?(?:[?;,]|\bva\b|\bcon\b|\bdong thoi\b|\bvoi lai\b).*?{_CUE}")

# Words a standalone question may need that the original did not spell out.
_GLUE = set("la cua co thi ve trong cho khi duoc nhu the nao gi bao nhieu lau ai cong ty nhung cac bi theo o".split())
# Words that join or frame the ideas and belong to none.
_FRAME = set("va con dong thoi voi lai cho toi minh em hoi biet xin giup nhe a ban hay vui long cung ngoai ra thi la".split())

# A model greets in every answer; under a heading that reads as a second start.
# "> **Lưu ý:** ..." lines that rag_service appends to an answer.
_NOTE = re.compile(r"^> \*\*Lưu ý:\*\*.*$", re.MULTILINE)
_GREETING = re.compile(r"^(?:Dạ,? *)?(?:Xin )?[Cc]hào (?:bạn|anh/chị)[,.!]?\s+")

_PROMPT = """Tách CÂU HỎI của người dùng thành các câu hỏi riêng, mỗi câu hỏi đúng một ý.
Quy tắc:
- Mỗi câu phải hiểu được khi đứng một mình. Nếu ý sau nói tiếp về chủ đề của ý trước, chép lại chủ đề đó vào câu sau.
- Nếu câu hỏi nêu tên tài liệu hoặc điều kiện chung cho mọi ý, chép lại vào từng câu.
- Giữ nguyên từ ngữ, số liệu, tên riêng và chữ viết tắt của người dùng. Không thêm, không bỏ ý, không trả lời.
- Nếu chỉ có một ý, trả về đúng một câu.
Ví dụ: "Đi muộn bị xử lý thế nào và ai quyết định?" -> {"questions": ["Đi muộn bị xử lý thế nào?", "Ai quyết định xử lý đi muộn?"]}
Chỉ trả về JSON: {"questions": ["...", "..."]}"""


def asks_several_things(question: str) -> bool:
    """Two question words with a joint between them. "AI" (trợ lý AI) is not "ai"."""
    folded = fold_text(re.sub(r"\bAI\b", " ", question or ""))
    return bool(_SEVERAL.search(" ".join(folded.split())))


def _tokens(text: str) -> Set[str]:
    return set(re.findall(r"[a-z0-9]+", fold_text(text)))


def _faithful(question: str, parts: List[str]) -> bool:
    """The parts use the words of the question, all of them, and nothing else."""
    asked = _tokens(question)
    kept = set().union(*map(_tokens, parts))
    return kept <= asked | _GLUE and asked <= kept | _FRAME


def split(question: str) -> Tuple[List[str], Dict[str, int]]:
    """(the standalone questions, tokens spent); no questions = ask it whole."""
    if not asks_several_things(question):
        return [], {}
    # The sensitivity of the passages is not known yet; a question is treated as
    # internal text, so no free tier that may keep prompts reads it (ADR 0004).
    llm = llm_policy.restrict(resolve_llm(), llm_policy.DEFAULT_SENSITIVITY)
    if llm is None:
        return [], {}
    try:
        raw = chat_completion(
            llm,
            [{"role": "system", "content": _PROMPT}, {"role": "user", "content": f"CÂU HỎI: {question}"}],
            temperature=0.0,
            max_tokens=300,
            budget_s=settings.LLM_VERIFY_BUDGET_S,
        )
    except Exception as exc:
        logger.warning("Question not split: %s", exc)
        return [], {}
    usage = dict(last_usage() or {})
    if usage:
        usage["calls"] = 1
    found = (parse_json_object(raw) or {}).get("questions")
    parts = [" ".join(part.split()) for part in found if isinstance(part, str) and part.strip()] \
        if isinstance(found, list) else []
    parts = list(dict.fromkeys(parts))
    if not 2 <= len(parts) <= MAX_PARTS or not _faithful(question, parts):
        logger.info("Asked whole; split was %r", parts)
        return [], usage
    return parts, usage


def _capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def _sum(counts: List[Dict]) -> Dict:
    total: Dict = {}
    for count in counts:
        for key, value in count.items():
            total[key] = total.get(key, 0) + value
    return total


def join(question: str, parts: List[str], answers: List[AskResponse]) -> AskResponse:
    """One answer: each idea under its own question, sources numbered throughout."""
    citations: List[CitationItem] = []
    places: Dict[Tuple, int] = {}
    blocks: List[str] = []
    notes: List[str] = []
    for part, answer in zip(parts, answers):
        numbers: Dict[int, int] = {}
        for citation in answer.citations:
            # The same passage read for two ideas is one source; another excerpt
            # of it, or the law named as further reading, is listed apart.
            key = (citation.chunk_id, citation.snippet, citation.further_reading)
            if key not in places:
                places[key] = len(citations) + 1
                citations.append(citation.model_copy(update={"index": places[key]}))
            numbers[citation.index] = places[key]

        def renumber(match: re.Match) -> str:
            number = numbers.get(int(match.group(1)))
            return f"[{number}]" if number else ""

        text = _GREETING.sub("", re.sub(r"\[(\d+)\]", renumber, answer.answer).strip())
        # A note of the whole answer (an amendment, a replaced edition) is said
        # once, after the last idea, not under every heading.
        notes.extend(_NOTE.findall(text))
        text = _NOTE.sub("", text).strip()
        blocks.append(f"**{_capital(part)}**\n\n{_capital(text)}")

    checks = [answer.verified for answer in answers if answer.citations]
    verified: Optional[bool] = None if None in checks or not checks else all(checks)
    return AskResponse(
        success=True,
        query=question,
        answer="\n\n".join([*blocks, *dict.fromkeys(notes)]),
        citations=citations,
        execution_time_ms=0.0,
        model_used=" + ".join(dict.fromkeys(answer.model_used for answer in answers))[:128],
        graph_candidates=sum(answer.graph_candidates for answer in answers),
        verified=verified,
        timings_ms=_sum([answer.timings_ms for answer in answers]),
        guardrail_flags=sorted({flag for answer in answers for flag in answer.guardrail_flags}),
        llm_usage=_sum([answer.llm_usage for answer in answers]),
        cacheable=all(answer.cacheable for answer in answers),
        retrieved_chunk_ids=[item for answer in answers for item in answer.retrieved_chunk_ids],
        retrieved_contents=[item for answer in answers for item in answer.retrieved_contents],
    )
