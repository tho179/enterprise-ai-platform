"""Answer policy: decide which retrieved passages may support an answer.

Three layers, from generic to corpus-specific:
1. `_answer_shape`: the passage must contain the *kind* of information asked
   for (a number for "bao nhiêu", a duration for "bao lâu", ...).
2. `select_evidence`: cross-encoder scoring of short answer windows and the
   refuse-or-answer gate.
3. `app.answer_rules`: optional topic rules tuned on the current corpus. They
   only tighten the decision and can be switched off with
   ANSWER_DOMAIN_RULES=false.
"""
import logging
import math
import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

from app import answer_rules as rules
from app.config import settings
from app.document_scope import LEGAL_NUMBER_RE
from app.embedding_service import fold_text

logger = logging.getLogger(__name__)

# Từ chức năng khi chọn câu trả lời trích xuất; giữ nguyên từ chuyên môn.
_STOPWORDS = {
    "la", "cua", "co", "va", "duoc", "bao", "nhieu", "gi", "nao", "the", "nhu",
    "khi", "cho", "trong", "mot", "cac", "nhung", "nay", "do", "de", "voi",
    "hay", "hoac", "thi", "ma", "o", "ra", "vao", "len", "xuong", "roi", "da",
    "dang", "se", "toi", "ban", "minh", "tren", "duoi", "tu", "den", "ve",
    "tai", "boi", "vi", "nen", "cung", "chi", "con", "ai", "lam", "sao", "phai",
    "khong", "bi", "moi", "vay", "nhi", "rat", "qua", "hon", "nua", "day", "kia",
    "ay", "no", "ho", "chung",
}
# English function words, for the English handbooks and NIST guides: without
# them "What is Queenbee used for?" scored every NIST window that says "what"
# and "is" above the one passage naming Queenbee. Words that are also folded
# Vietnamese syllables stay out: "it" (ít nhất), "to" (tổ chức), "an" (an
# toàn), "can" (cần), "on" (ổn), "in" (in ấn), "be" (bé), "my" (Mỹ).
_STOPWORDS |= {
    "is", "are", "was", "were", "has", "have", "had", "does", "did", "what",
    "which", "how", "why", "when", "where", "who", "whom", "for", "of", "and",
    "or", "with", "from", "by", "this", "that", "these", "those", "its", "our",
    "we", "you", "your", "they", "their", "there", "if", "as", "into", "about",
    "should", "would", "could", "any", "at",
}


# "mấy" without accents is also "máy" (máy tính, máy in): it asks for a number
# only before one of these.
_AMOUNT_UNITS = "lan|nguoi|buoc|loai|muc|cach|bac|thanh vien"
COUNT_UNITS = rf"(?:ngay|thang|nam|gio|phut|tuan|{_AMOUNT_UNITS})"
# Not "mấy ngày" (a duration: the rules for "bao nhiêu ngày" would change which
# source answers), "mấy quy định này" (some), "thứ mấy" (which weekday), "mười mấy".
_HOW_MANY = re.compile(
    r"(?<!thứ )(?<!mười )\bmấy\b"
    r"(?!\s+(?:ngày|tháng|năm|giờ|phút|tuần|hôm)\b)"
    r"(?!\s+(?:\w+\s+){0,3}(?:nay|này|đó|kia|ấy)\b)",
    re.IGNORECASE,
)
_HOW_MANY_PLAIN = re.compile(rf"\bmay(?=\s+(?:{_AMOUNT_UNITS})\b)", re.IGNORECASE)


def count_wording(question: str) -> str:
    """"có mấy người" -> "có bao nhiêu người": one wording for questions about an amount.

    The rules below recognise a count by "bao nhiêu". Asked with "mấy", the board's
    size was looked for as an ordinary topic, and a textbook was quoted although the
    company's own regulation states it.
    """
    text = unicodedata.normalize("NFC", question or "")
    if text.isascii():
        return _HOW_MANY_PLAIN.sub("bao nhieu", text)
    return _HOW_MANY.sub("bao nhiêu", text)


# Words that mean something but lose it with their accents: "hôn" folds to the
# stopword "hơn", and "nghỉ kết hôn" was searched as "nghỉ kết".
_MEANINGFUL = {"hôn", "con", "đẻ", "vay", "bán", "đền", "mã"}


def _content_tokens(text: str) -> List[str]:
    tokens: List[str] = []
    for word in re.findall(r"\w+", unicodedata.normalize("NFC", text or "").lower()):
        tokens.extend(
            token
            for token in re.findall(r"[0-9a-z]+", fold_text(word))
            if len(token) > 1 and (token not in _STOPWORDS or word in _MEANINGFUL)
        )
    return tokens


def _content_terms(text: str) -> set[str]:
    return set(_content_tokens(text))


# Words that frame a question without naming its topic: "nội quy về chính
# sách thưởng" asks about "thưởng". The frame words match many document titles
# ("Chính sách nhân quyền", "Chính sách an ninh thông tin") and crowd the
# company's own clause on the topic out of the evidence.
_FRAME_HEAD = re.compile(
    # "Nội quy lao động", "Quy chế hoạt động/quản trị" are document titles, not frames.
    r"^\s*(?:(?:nội quy(?!\s+lao động)|quy định|chính sách|chế độ|quy chế(?!\s+(?:hoạt động|quản trị)))"
    r"(?:\s+(?:về|của công ty))?\s+)+",
    re.IGNORECASE,
)
_FRAME_TAIL = re.compile(
    r"\s+(?:của|tại)\s+công ty(?:\s+(?:là gì|thế nào|như thế nào|ra sao))?\s*\??\s*$",
    re.IGNORECASE,
)


def topic_of(query: str) -> Optional[str]:
    """The question without its frame words, or None when nothing was removed."""
    topic = _FRAME_TAIL.sub("", _FRAME_HEAD.sub("", query)).strip(" ?")
    if not topic or not _content_terms(topic) or fold_text(topic) == fold_text(query.strip(" ?")):
        return None
    return topic


def _bigrams(text: str) -> set[str]:
    tokens = _content_tokens(text)
    return {
        f"{left} {right}"
        for left, right in zip(tokens, tokens[1:])
    }


# Các cụm danh từ nghiệp vụ thường gặp. Dùng để kiểm tra câu trả lời có đúng
# *loại thông tin* người dùng hỏi hay không (số lượng, thời hạn, tỷ lệ...).
_ENTITY_TERMS = (
    "co dong",
    "co phan",
    "thanh vien",
    "hoi dong quan tri",
    "uy ban kiem toan",
    "tong giam doc",
    "hop dong",
    "giao dich",
    "co tuc",
    "nguoi lao dong",
    "nhan vien",
    "tai san",
    "von dieu le",
)

_NUMBER = r"(?:\d{1,3}|mot|hai|ba|bon|nam|sau|bay|tam|chin|muoi)"
# Tháng/năm hoặc ngày/tháng/năm; không cắt "6/2015" ra khỏi "10/6/2015".
_DATE = re.compile(r"(?<![\d/])\d{1,2}(?:/\d{1,2})?/\d{4}(?![\d/])")
_TIME_UNIT = r"(?:ngay|thang|nam|gio|phut|tuan)"
_ROLE_TERMS = (
    "tong giam doc",
    "hoi dong quan tri",
    "chu tich",
    "nguoi dai dien",
    "dai hoi dong",
    "giam doc",
    "ke toan truong",
)


def _near(text: str, anchor: str, pattern: str, window: int = 160) -> bool:
    """True nếu `pattern` xuất hiện trong vùng lân cận của `anchor`."""
    for match in re.finditer(anchor, text):
        start = max(0, match.start() - window)
        end = min(len(text), match.end() + window)
        if re.search(pattern, text[start:end]):
            return True
    return False


def _counted_noun(q: str) -> List[str]:
    """"có bao nhiêu chi nhánh" -> ["chi nhanh"] for nouns outside the lexicon."""
    match = re.search(r"bao nhieu ((?:[a-z0-9]+ ?){1,2})", q)
    if not match:
        return []
    words = match.group(1).split()
    while words and words[-1] in _STOPWORDS:
        words.pop()
    return [" ".join(words)] if words else []


def _on_topic(query: str, content: str) -> bool:
    """Enough of the question's own words stand in the passage."""
    query_terms = _content_terms(query)
    content_terms = _content_terms(content)
    if not query_terms:
        return False
    # Một từ khóa dài (>= 4 ký tự) phải thực sự xuất hiện; tránh trường hợp
    # "pizza hải sản" khớp nhầm nhãn "Hải Sản" trong bảng giá.
    # Vietnamese syllables are mostly shorter than that ("mẫu chữ ký", "tạo"),
    # so two of the question's word pairs found in the passage count as well:
    # stronger than one long word, and one shared pair ("hải sản") is not enough.
    if not any(len(term) >= 4 and term in content_terms for term in query_terms):
        if len(_bigrams(query) & _bigrams(content)) < 2:
            return False
    overlap = len(query_terms & content_terms) / len(query_terms)
    return overlap >= 0.3


def _names_the_topic(query: str, window: str) -> bool:
    """A short topic ("phụ cấp", "nghỉ phép năm") stands whole in the window.
    Its syllables are too short for _on_topic, which wants a long word or two
    shared word pairs; the LLM rescue still has its verifier."""
    pairs = _bigrams(query)
    return bool(pairs) and len(_content_terms(query)) <= 3 and pairs <= _bigrams(window)


def _answer_shape(query: str, content: str) -> Optional[str]:
    """
    Xác định câu trả lời có đúng dạng thông tin câu hỏi cần không.

    Đây là lớp chặn false-positive rẻ tiền nhưng hiệu quả với văn bản pháp lý:
    câu hỏi "bao nhiêu cổ đông" không được trả lời bằng một đoạn chỉ nói về
    quyền của cổ đông, dù đoạn đó có điểm rerank cao.
    """
    q = fold_text(query)
    c = fold_text(content)
    if not q or not c:
        return None

    # "Cuộc họp lần thứ ba" phải lấy đúng đoạn nói về lần thứ ba, không phải
    # đoạn lần thứ hai đứng ngay trước.
    meeting = re.search(r"lan thu (nhat|hai|ba|bon|nam|sau|bay|tam|chin|muoi)", q)
    if meeting:
        ordinal = meeting.group(1)
        return "meeting" if re.search(rf"\blan thu {ordinal}\b", c) else None

    article = re.search(r"\bdieu\s+(\d{1,3})\b", q)
    if article:
        return "article" if re.search(rf"\bdieu\s+{article.group(1)}\b", c) else None

    # Một mốc ngày cụ thể ("4/1996", "10/6/2015") là dấu hiệu chính xác nhất;
    # các từ khung câu hỏi ("sự kiện", "diễn ra") thường không có trong văn bản.
    # Đoạn thiếu mốc vẫn được xét tiếp theo các dạng bên dưới.
    for anchor in _DATE.findall(q):
        if re.search(rf"(?<![\d/]){re.escape(anchor)}(?![\d/])", c):
            return "anchor"

    time_asked = bool(
        re.search(r"bao lau|khi nao|thoi han|thoi gian|toi da", q)
        or re.search(r"bao nhieu (?:ngay|thang|nam|gio|phut|tuan)", q)
    )
    ratio_asked = bool(re.search(r"ty le|phan tram|%", q))
    value_asked = bool(re.search(r"gia tri.*bao nhieu|bao nhieu tien|so tien", q))
    count_asked = "bao nhieu" in q and not time_asked and not ratio_asked

    if ratio_asked or value_asked:
        if settings.ANSWER_DOMAIN_RULES:
            verdict = rules.ratio_rule(q, c)
            if verdict is not rules.NO_RULE:
                return verdict

        anchors = [
            term for term in (
                "ty le", "phan tram", "gia tri", "hop dong", "giao dich",
                "co phan", "co dong", "phieu",
            )
            if term in q and term in c
        ]
        for anchor in anchors:
            if _near(c, anchor, r"%|phan tram", 180):
                return "ratio"
        # Đoạn đúng có thể chỉ nêu "65% ... biểu quyết" mà không lặp lại chữ
        # "tỷ lệ"; vẫn nhận nếu con số % nằm cạnh hành động liên quan.
        for key in ("bieu quyet", "nghi quyet", "co phan", "co dong", "phieu"):
            if key in q and key in c and _near(c, key, r"%", 220):
                return "ratio"
        # A rate of something the lists above do not name ("bao nhiêu phần trăm
        # lương"): a passage on the topic that states a percentage.
        return "ratio" if re.search(r"\d\s*%", c) and _on_topic(query, content) else None

    if count_asked:
        if "cuoc hop" in q or "hop" in q:
            if re.search(r"(?:it nhat|moi quy|moi nam|hang nam).{0,50}(?:hop|cuoc hop|lan)", c) or re.search(r"(?:hop|cuoc hop).{0,50}(?:it nhat|moi quy|moi nam|lan)", c):
                return "count"
        entities = [term for term in _ENTITY_TERMS if term in q] or _counted_noun(q)
        # "Hội đồng quản trị có bao nhiêu người": the rule counts "thành viên".
        if re.search(r"bao nhieu nguoi\b", q) and re.search(r"\b(?:hoi dong|uy ban|ban)\b", q):
            entities = [*entities, "thanh vien"]
        if not entities:
            # Nothing is counted: "được trả thêm bao nhiêu" asks for an amount, and
            # so does "giá cổ phiếu hôm nay bao nhiêu" (select_evidence).
            return "amount" if re.search(r"\d", c) and _on_topic(query, content) else None
        entity_pattern = "|".join(re.escape(term) for term in entities)
        # Chỉ chấp nhận số đứng ngay trước danh từ ("có từ 03 đến 11 thành viên")
        # hoặc "số lượng ... là 05". Cách này loại được "10% tổng số cổ phần".
        direct = re.compile(
            rf"(?<![\d/]){_NUMBER}(?:\s+den\s+{_NUMBER})?\s+"
            rf"(?:nguoi\s+)?(?:{entity_pattern})\b"
        )
        explicit = re.compile(
            rf"(?:so luong|tong so).{{0,35}}(?:{entity_pattern})"
            rf".{{0,20}}(?:la|gom|co)?\s*{_NUMBER}\b"
        )
        if direct.search(c) or explicit.search(c):
            return "count"
        return None

    if time_asked:
        anchors = None
        if settings.ANSWER_DOMAIN_RULES:
            verdict = rules.time_rule(q, c)
            if verdict is not rules.NO_RULE:
                return verdict
            anchors = rules.time_anchors(q, c)
        if anchors is None:
            anchors = [
                term for term in (
                    "thoi han", "thoi gian", "tra", "hieu luc", "to chuc",
                    "thong bao", "hop", "nhiem ky", "hoan",
                )
                if term in q and term in c
            ]
            if not anchors and not settings.ANSWER_DOMAIN_RULES:
                anchors = sorted(
                    term for term in _content_terms(q) & _content_terms(c)
                    if len(term) >= 4
                )
        # "bao nhiêu ngày" cần một số ngày: "đủ 12 tháng làm việc" không trả lời.
        asked_unit = re.search(r"bao nhieu (ngay|thang|nam|gio|phut|tuan)\b", q)
        for anchor in anchors:
            # Nhiệm kỳ phải đi với đơn vị năm/tháng, không phải "bảy ngày" của
            # cuộc họp bầu Chủ tịch.
            if anchor == "nhiem ky":
                unit = r"(?:nam|thang)"
            else:
                unit = asked_unit.group(1) if asked_unit else _TIME_UNIT
            if _near(c, anchor, rf"\b{_NUMBER}\s*{unit}\b|khong qua|cham nhat|vo thoi han", 200):
                return "time"
            if "khi nao" in q and _near(c, anchor, r"\bkhi\b", 200):
                return "time"
        return None

    yes_no = bool(
        re.search(r"\bco\b.*\bkhong\b", q)
        or re.search(r"\bco phai\b|\bbat buoc\b|\bco the\b|\bduoc phep\b", q)
    )
    if yes_no:
        if settings.ANSWER_DOMAIN_RULES:
            verdict = rules.yesno_rule(q, c)
            if verdict is not rules.NO_RULE:
                return verdict
        keys = [term for term in _ENTITY_TERMS if term in q] or [
            bigram for bigram in sorted(_bigrams(q)) if bigram in c
        ]
        if keys:
            return "yesno" if _near(
                c, re.escape(keys[0]),
                r"\bphai\b|\bduoc\b|\bco the\b|\bkhong duoc\b|\bkhong the\b|\bchi duoc\b",
                120,
            ) else None
        return None

    if "ai" in re.findall(r"[a-z]+", q) or "nguoi nao" in q:
        if "ky" in q:
            actions = r"ky ket|ky hop dong|\bky\b"
        elif "quyet dinh" in q:
            actions = r"quyet dinh|phe duyet|chap thuan"
        elif "bo nhiem" in q:
            actions = r"bo nhiem|mien nhiem|bai nhiem"
        else:
            actions = r"quyet dinh|dai dien|dieu hanh|bo nhiem"
        for role in _ROLE_TERMS:
            if role in c and _near(c, role, actions, 150):
                return "who"
        return None

    # Câu hỏi mở chỉ cần độ phủ từ khóa đủ cao; không hạ ngưỡng xuống mức biến
    # đoạn nhiễu thành câu trả lời.
    if settings.ANSWER_DOMAIN_RULES:
        verdict = rules.open_rule(q, c)
        if verdict is not rules.NO_RULE:
            return verdict

    return "default" if _on_topic(query, content) else None


def _coverage(query: str, text: str) -> float:
    query_terms = _content_terms(query)
    if not query_terms:
        return 0.0
    return len(query_terms & _content_terms(text)) / len(query_terms)


def _term_weights(query: str, hits: List[Dict[str, Any]]) -> Dict[str, float]:
    """IDF thô trên tập ứng viên: từ hiếm như "mật khẩu", "trẻ em" có trọng số cao."""
    terms = _content_terms(query)
    if not terms or not hits:
        return {term: 1.0 for term in terms}
    total = len(hits)
    df = {
        term: sum(1 for hit in hits if term in _content_terms(hit.get("content", "")))
        for term in terms
    }
    return {
        term: math.log((total + 1) / (df[term] + 1)) + 1.0
        for term in terms
    }


def _weighted_coverage(query: str, text: str, weights: Dict[str, float]) -> float:
    query_terms = _content_terms(query)
    if not query_terms:
        return 0.0
    text_terms = _content_terms(text)
    total = sum(weights.get(term, 1.0) for term in query_terms)
    matched = sum(
        weights.get(term, 1.0) for term in query_terms if term in text_terms
    )
    return matched / total if total else 0.0


def _bigram_weights(
    query: str, hits: List[Dict[str, Any]]
) -> Tuple[Dict[str, float], Dict[str, int]]:
    query_bigrams = _bigrams(query)
    if not query_bigrams or not hits:
        return {bigram: 1.0 for bigram in query_bigrams}, {
            bigram: 0 for bigram in query_bigrams
        }
    total = len(hits)
    df = {
        bigram: sum(
            1 for hit in hits
            if bigram in _bigrams(hit.get("content", ""))
        )
        for bigram in query_bigrams
    }
    weights = {
        bigram: math.log((total + 1) / (df[bigram] + 1)) + 1.0
        for bigram in query_bigrams
    }
    return weights, df


def _weighted_bigram_coverage(
    query: str, text: str, weights: Dict[str, float]
) -> float:
    query_bigrams = _bigrams(query)
    if not query_bigrams:
        return 0.0
    text_bigrams = _bigrams(text)
    total = sum(weights.get(bigram, 1.0) for bigram in query_bigrams)
    matched = sum(
        weights.get(bigram, 1.0)
        for bigram in query_bigrams
        if bigram in text_bigrams
    )
    return matched / total if total else 0.0


def _answer_window_spans(content: str, max_chars: int = 800):
    """
    Sinh các cửa sổ 1-4 câu để cross-encoder chấm đúng câu trả lời, kèm chỉ số
    câu đầu/cuối (để biết hai cửa sổ có chung câu nào không).

    Chunk 1.400 ký tự thường trộn nhiều quy định; chấm cả chunk làm câu đúng bị
    pha loãng bởi OCR và các đoạn không liên quan.
    """
    normalized = re.sub(r"\s+", " ", content).strip()
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?;:])\s+", normalized)
        if sentence.strip()
    ]
    if not sentences:
        yield content, None
        return

    seen = set()
    for start in range(len(sentences)):
        parts = []
        for end in range(start, min(len(sentences), start + 4)):
            parts.append(sentences[end])
            window = " ".join(parts).strip()
            if len(window) > max_chars:
                break
            key = fold_text(window)
            if key in seen:
                continue
            seen.add(key)
            yield window, (start, end)


def _answer_windows(content: str, max_chars: int = 800):
    for window, _ in _answer_window_spans(content, max_chars):
        yield window


_ITEM = r"(?:\d{1,2}(?:\.\d{1,2})*\.|[a-zđ]\)|[-–•+])"
_LIST_OPENS = re.compile(rf":\s+(?={_ITEM}\s)")


def _whole_list(window: str, content: str, max_chars: int = 900) -> str:
    """The window with the list it opens or belongs to.

    Scoring works on a few sentences. One line of a list ("1.2. Con đẻ, con nuôi
    kết hôn: nghỉ 01 ngày") says whose case it is only next to its neighbours, and
    "theo các hình thức sau:" says nothing without what follows.
    """
    text = re.sub(r"\s+", " ", content).strip()
    start = text.find(window)
    if start < 0:
        return window
    end = start + len(window)
    if re.match(rf"{_ITEM}\s", window) or re.search(rf"(?:^|\s){_ITEM}\s$", text[:start]):
        opening = [match.start() for match in _LIST_OPENS.finditer(text, 0, start + 1)]
        if opening and start - opening[-1] <= max_chars - len(window):
            sentence = max(text.rfind(mark, 0, opening[-1]) for mark in (". ", "; "))
            start = max(sentence + 2 if sentence >= 0 else 0, opening[-1] - 250)
        end = max(end, start + max_chars)
    elif window.endswith(":"):
        end = max(end, start + max_chars)
    if end >= len(text):
        return text[start:]
    cut = max(text.rfind(mark, start + len(window), end) for mark in (". ", "; ", " "))
    return text[start:cut if cut > 0 else end].strip() if end > start + len(window) else text[start:end]


LIST_MARKERS = (
    "gom nhung", "tieu chi", "cac buoc", "nhung buoc", "bao gom", "quy trinh",
    # How-to questions over guides and IT documents (ADR 0006).
    "lam the nao", "lam sao", "huong dan", "cach nao",
)
# Nearest chunks by meaning that may answer without sharing the question's words.
SEMANTIC_TOP = 3


def _list_windows(query: str, content: str, max_chars: int = 900):
    """Cửa sổ bắt đầu tại chỗ nêu chủ đề để câu trả lời không chỉ trúng mục cuối."""
    folded_query = fold_text(query)
    if not any(marker in folded_query for marker in LIST_MARKERS):
        return

    normalized = re.sub(
        r"\s+", " ", unicodedata.normalize("NFC", content)
    ).strip()
    folded = fold_text(normalized)
    if len(folded) != len(normalized):  # offsets are only valid 1:1
        return

    tokens = _content_tokens(query)
    positions = [
        folded.find(f"{left} {right}")
        for left, right in zip(tokens, tokens[1:])
    ]
    positions = [position for position in positions if position >= 0]
    if not positions:
        return

    start = min(positions)
    sentence_start = normalized.rfind(". ", 0, start)
    if sentence_start >= 0 and start - sentence_start <= 200:
        start = sentence_start + 2
    elif start <= 200:
        start = 0
    yield normalized[start:start + max_chars]


def _section_article(hit: Dict[str, Any]) -> Optional[str]:
    """Number of the article the chunk belongs to, from its section path.

    OCR reads 1 as l or i ("Điều l3" = Điều 13); such a heading still ends the
    previous article, so it is read, not skipped."""
    for part in reversed(hit.get("metadata", {}).get("section_path") or []):
        match = re.match(r"dieu\s+([0-9il]{1,3})\b", fold_text(str(part)))
        if match and re.search(r"\d", match.group(1)):
            return match.group(1).replace("l", "1").replace("i", "1")
    return None


_SECTION_NUMBER = re.compile(r"^(?:(?:dieu|chuong|muc|phan)\s+[0-9ivxlc]+|[0-9ivx]+(?:\.[0-9]+)*|[a-z])[.):\-]?\s+")


def _heading_matches(query: str, hit: Dict[str, Any]) -> bool:
    """The question names the chunk's own section: every content word of its
    title ("1.4. Các chuẩn đáp ứng" -> chuẩn, đáp, ứng), at least two, is in it.

    A list of names under that title ("X509 v3, RFC3280") shares no word with
    the question, so the cross-encoder scores it low; the title is the
    evidence, from the document's own structure (DOCX/Markdown headings)."""
    path = hit.get("metadata", {}).get("section_path") or []
    if not path:
        return False
    title = _SECTION_NUMBER.sub("", fold_text(str(path[-1])).strip())
    # Bilingual titles ("Mật khẩu/ Passwords"): the question is in Vietnamese.
    title_terms = _content_terms(title.split("/")[0])
    return len(title_terms) >= 2 and title_terms <= _content_terms(query)


def _anchor_windows(anchors: List[str], content: str, max_chars: int = 400):
    """Cửa sổ bắt đầu tại mốc ngày được hỏi: dòng thời gian trên web tách mốc
    bằng dòng trống, không có dấu câu, nên _answer_windows không cắt tại đó."""
    normalized = re.sub(r"\s+", " ", content).strip()
    for anchor in anchors:
        for match in re.finditer(rf"(?<![\d/]){re.escape(anchor)}(?![\d/])", normalized):
            window = normalized[match.start():match.start() + max_chars]
            # One timeline entry: stop at the next date.
            following = _DATE.search(window, len(anchor))
            if following:
                window = window[:following.start()]
            elif len(window) == max_chars and window.rfind(" ") > 0:
                window = window[:window.rfind(" ")]
            yield window.strip()


# "Công ty" as the subject or owner in a question means this company: "Công ty
# có bao nhiêu nhân viên?", "... của công ty là bao nhiêu?". "Công ty đại chúng
# là gì?" and "công ty chứng khoán" are about companies in general.
_COMPANY_SUBJECT_RE = re.compile(
    r"^cong ty (?:co|duoc|da|dang|se|phai|minh|ta)\b"
    r"|\b(?:cua|tai|o|trong|voi) cong ty\b(?! (?:co phan|tnhh|dai chung|chung khoan|niem yet|nuoc ngoai|me|con|khac))"
    r"|\bcong ty (?:minh|ta|chung ta|chung toi|em|toi)\b"
)


def about_the_company(query: str) -> bool:
    """Whether the question asks about this company rather than companies in general."""
    return bool(_COMPANY_SUBJECT_RE.search(" ".join(re.findall(r"[0-9a-z]+", fold_text(query)))))


def _heading_only(hit: Dict[str, Any]) -> bool:
    """A chunk holding just the title of its section, as a table of contents
    line or a heading cut off from its text: it names the article, it does not
    say what the article provides."""
    path = (hit.get("metadata") or {}).get("section_path") or []
    words = re.findall(r"\w+", hit.get("content", ""))
    return bool(path) and len(words) <= len(re.findall(r"\w+", str(path[-1]))) + 3


def _is_legal_text(hit: Dict[str, Any]) -> bool:
    """A law, decree or circular (its title carries its number), not a textbook."""
    return bool(LEGAL_NUMBER_RE.search(str((hit.get("metadata") or {}).get("title") or "")))


def _document_id(hit: Dict[str, Any]) -> Any:
    return (hit.get("metadata") or {}).get("document_id")


def _repeats(statement: str, window: str) -> bool:
    """Most 4-word runs of the statement stand in the window too."""
    def runs(text: str) -> set:
        words = re.findall(r"[a-z0-9]+", fold_text(text))
        return {tuple(words[i:i + 4]) for i in range(len(words) - 3)}

    wanted = runs(statement)
    return bool(wanted) and len(wanted & runs(window)) / len(wanted) >= 0.6


# A chunk the cross-encoder scores this high with its heading in front is on the
# question's topic whatever words its clauses use ("Người dùng" for "nhân viên").
SECTION_BACKED_SCORE = 0.0
SECTION_BACKED_MAX = 2


def _with_section_backed(
    query: str,
    hits: List[Dict[str, Any]],
    selected: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Add the chunks of a section named after the question's topic.

    The word check on an answer window cannot see that the clauses under
    "3. Mật khẩu/ Passwords" answer "quản lý mật khẩu": they are written with
    other words and the window does not repeat the heading. The chunk-level
    cross-encoder score, taken with the heading, can. Only open questions, only
    internal text, only chunks whose heading shares a word pair with the
    question, only after the windows have been chosen: nothing chosen moves."""
    chosen = {hit.get("chunk_id") for hit in selected}
    pairs = _bigrams(query)
    extra = []
    for hit in hits:
        meta = hit.get("metadata") or {}
        if hit.get("chunk_id") in chosen or meta.get("authority") == "tham_khao_ngoai":
            continue
        if float(hit.get("rerank_score", float("-inf"))) < SECTION_BACKED_SCORE:
            continue
        heading = " ".join(str(part) for part in meta.get("section_path") or [] if part != "Phần mở đầu")
        if heading and pairs & _bigrams(heading):
            extra.append({**hit, "answer_window": hit.get("content", "")})
        if len(extra) >= SECTION_BACKED_MAX:
            break
    return selected + extra


def select_evidence(
    query: str,
    hits: List[Dict[str, Any]],
    top_k: int,
    reranker: Any,
    use_reranker: bool = True,
    min_evidence: int = 0,
    gate: Optional[float] = None,
    allow_semantic: bool = False,
    references: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Return the hits allowed to support an answer; empty means refuse.

    Each returned hit carries `answer_window`, the sentences that were scored.
    `min_evidence` raises the per-intent citation limit when an LLM reads the
    evidence and picks: the cross-encoder ranks "2.1. 12 ngày làm việc" below
    neighbouring clauses, the LLM does not. The gate and margin still apply.
    `gate` lowers the cross-encoder gate and `allow_semantic` admits the nearest
    chunks by meaning without the word checks; both only for RAGService's LLM
    rescue, where an LLM and a mandatory verifier decide. Alone, the
    cross-encoder lets "Giá cổ phiếu Apple" through on semantic chunks.
    `references`, when given, receives the best article of a law that answers the
    question too but stepped back for an internal rule: further reading, not evidence.
    """
    base_gate = settings.RERANK_GATE if gate is None else min(gate, settings.RERANK_GATE)
    structural_gate = settings.ANCHOR_GATE if gate is None else min(gate, settings.ANCHOR_GATE)
    query_terms = _content_terms(query)
    # The nearest chunks by meaning (vector index of the KB) may share no word
    # with the question: "đi làm muộn" is written "đi trễ". They skip the word
    # checks below and are judged by the cross-encoder gate alone. E5 cosines
    # sit in a narrow band (0.93 for "pizza", 0.945 for the right chunk), so the
    # rank, not the score, picks them.
    semantic_ids = {
        hit.get("chunk_id")
        for hit in sorted(
            (hit for hit in hits if hit.get("similarity") is not None),
            key=lambda hit: hit["similarity"],
            reverse=True,
        )[:SEMANTIC_TOP]
    } if allow_semantic else set()
    if hits and query_terms and not semantic_ids:
        # Nếu từ dài nhất của câu hỏi không xuất hiện ở bất kỳ ứng viên nào
        # (ví dụ "pizza"), câu hỏi gần như chắc chắn ngoài phạm vi tài liệu.
        corpus_terms = set().union(
            *(_content_terms(hit.get("content", "")) for hit in hits)
        )
        longest = max(len(term) for term in query_terms)
        if longest >= 4 and not any(
            term in corpus_terms
            for term in query_terms
            if len(term) == longest
        ):
            return []

    weights = _term_weights(query, hits)
    bigram_weights, _bigram_df = _bigram_weights(query, hits)
    folded_query = fold_text(query)
    date_anchors = _DATE.findall(folded_query)
    # "Điều 11" hỏi về đoạn nằm trong Điều 11, không phải đoạn của Điều 5 chỉ
    # nhắc tới "Điều 11"; phần tiếp của một điều thường không lặp lại tiêu đề.
    # "theo khoản 3 Điều 11" chỉ dẫn chiếu, câu trả lời có thể ở điều khác.
    asked_article = re.search(r"\bdieu\s+(\d{1,3})\b", folded_query)
    if asked_article and re.search(r"\bkhoan\s+\d+\s*$", folded_query[:asked_article.start()]):
        asked_article = None
    asked_article = asked_article.group(1) if asked_article else None

    def in_asked_article(hit: Dict[str, Any]) -> bool:
        return asked_article is not None and _section_article(hit) == asked_article

    if asked_article:
        hits = [hit for hit in hits if not _heading_only(hit)]
    focus = rules.required_focus(folded_query) if settings.ANSWER_DOMAIN_RULES else []

    candidates: List[Tuple[Any, ...]] = []
    for hit in hits:
        hit_score = float(hit.get("score", 0.0))
        if hit_score < 0.25 and not hit.get("article_match"):
            continue
        window_specs = [
            (window, False, span) for window, span in _answer_window_spans(hit.get("content", ""))
        ]
        window_specs.extend(
            (window, True, None) for window in _list_windows(query, hit.get("content", ""))
        )
        window_specs.extend(
            (window, False, None) for window in _anchor_windows(date_anchors, hit.get("content", ""))
        )
        windows = []
        span_of: Dict[int, Tuple[int, int]] = {}
        own_article = in_asked_article(hit)
        named_section = _heading_matches(query, hit)
        semantic = hit.get("chunk_id") in semantic_ids
        for window, is_list, span in window_specs:
            shape = _answer_shape(query, window)
            if shape == "amount":
                # A number on the topic may be any number: a model has to read it.
                shape = "default" if allow_semantic else None
            shape = (
                shape
                or ("article" if own_article else None)
                # The question names this section by its title (ADR 0009 follow-up).
                or ("heading" if named_section else None)
                or ("semantic" if semantic and _content_terms(window) & query_terms else None)
                # LLM rescue only: the window holds the whole short topic.
                or ("default" if allow_semantic and _names_the_topic(query, window) else None)
            )
            if not shape:
                continue
            if focus:
                window_folded = fold_text(window)
                if not any(phrase in window_folded for phrase in focus):
                    continue
            coverage = _coverage(query, window)
            if shape == "default" and coverage < 0.3:
                continue
            weighted = _weighted_coverage(query, window, weights)
            phrase = _weighted_bigram_coverage(query, window, bigram_weights)
            pre_score = (
                0.6 * weighted
                + 0.4 * phrase
                + 0.15 * min(hit_score, 1.2)
                + (0.10 if shape != "default" else 0.0)
                + (0.20 if is_list else 0.0)
            )
            # Mốc ngày ở đầu cửa sổ: dòng thời gian "8/2003: ..." phải được chấm
            # từ đúng mốc, không phải từ mốc 5/2000 đứng trước nó.
            if shape == "anchor" and any(anchor in fold_text(window)[:24] for anchor in date_anchors):
                pre_score += 0.5
            if own_article:
                pre_score += 0.3
            item = (pre_score, shape, coverage, hit, window, is_list, weighted, phrase)
            windows.append(item)
            if span is not None:
                span_of[id(item)] = span
        # Mỗi chunk giữ tối đa 3 cửa sổ tốt nhất và không chung câu nào (tổng
        # vẫn chặn ở 40 bên dưới): "16 ngày…", "2.3. 16 ngày…" và bản dài hơn
        # của chúng là một câu, không được chiếm hết chỗ của "2.1. 12 ngày làm
        # việc". Cửa sổ mốc ngày/danh sách (không có span) so theo nội dung.
        windows.sort(key=lambda item: item[0], reverse=True)
        keep = []
        kept_spans: List[Tuple[int, int]] = []
        kept_texts: List[str] = []
        for item in windows:
            span = span_of.get(id(item))
            folded_window = fold_text(item[4])
            if span is not None and any(span[0] <= end and start <= span[1] for start, end in kept_spans):
                continue
            if any(folded_window in kept or kept in folded_window for kept in kept_texts):
                continue
            keep.append(item)
            if span is not None:
                kept_spans.append(span)
            kept_texts.append(folded_window)
            if len(keep) == 3:
                break
        for item in windows:
            if item[5] and item not in keep:
                keep.append(item)
        candidates.extend(keep)

    candidates.sort(key=lambda item: item[0], reverse=True)
    candidates = candidates[:40] + [
        item for item in candidates[40:]
        if item[5] and item[1] == "default"
    ][:10]

    if candidates and use_reranker and reranker is not None and reranker.enabled:
        rerank_scores = reranker.score_pairs(
            query, [candidate[4] for candidate in candidates]
        )
        candidates = [
            (pre, shape, coverage, hit, window, score, weighted, phrase, is_list)
            for (pre, shape, coverage, hit, window, is_list, weighted, phrase), score
            in zip(candidates, rerank_scores)
        ]
    else:
        candidates = [
            (pre, shape, coverage, hit, window, pre, weighted, phrase, is_list)
            for (pre, shape, coverage, hit, window, is_list, weighted, phrase)
            in candidates
        ]

    def final_score(candidate: Tuple[Any, ...]) -> float:
        if candidate[1] != "default":
            return candidate[5] + (1.0 if in_asked_article(candidate[3]) else 0.0)
        # Với câu hỏi mở, cộng tín hiệu cụm từ hiếm, ưu tiên cửa sổ bắt
        # đầu danh sách và cửa sổ mở đầu bằng đúng điều khoản.
        heading_bonus = 1.5 if re.match(
            r"(?i)(?:điều|dieu|chương|chuong|mục|muc)\s+\d+",
            candidate[4].lstrip(),
        ) else 0.0
        return (
            candidate[5]
            + 1.2 * candidate[7]
            + 0.4 * candidate[6]
            + (1.5 if candidate[8] else 0.0)
            + heading_bonus
        )

    gate_active = use_reranker and reranker is not None and reranker.enabled

    def structural(candidate: Tuple[Any, ...]) -> bool:
        # An exact date, the asked article's own text or a section the question
        # names by its title is structural evidence.
        return (
            candidate[1] == "anchor"
            or in_asked_article(candidate[3])
            or _heading_matches(query, candidate[3])
        )

    def external(candidate: Tuple[Any, ...]) -> bool:
        return (candidate[3].get("metadata") or {}).get("authority") == "tham_khao_ngoai"

    def passes_gate(candidate: Tuple[Any, ...]) -> bool:
        # Raw cross-encoder score: the bonuses in final_score only rank windows.
        if structural(candidate):
            threshold = structural_gate
        elif external(candidate):
            threshold = max(base_gate, settings.EXTERNAL_GATE)
        else:
            threshold = base_gate
        return not gate_active or candidate[5] >= threshold

    article_mode = any(in_asked_article(candidate[3]) for candidate in candidates)
    if article_mode:
        candidates = [candidate for candidate in candidates if in_asked_article(candidate[3])]
    candidates.sort(key=final_score, reverse=True)

    if any(marker in folded_query for marker in ("gom nhung", "tieu chi", "cac buoc", "bao gom", "gom")):
        list_candidates = [
            candidate for candidate in candidates
            if candidate[1] == "default"
            and candidate[8]
            and passes_gate(candidate)
        ]
        if list_candidates:
            first = list_candidates[0]
            candidates = [first] + [
                candidate for candidate in candidates if candidate is not first
            ]

    # ADR 0003: an internal rule answers before an external reference. When an
    # internal window clears its gate among the strongest ones, the external
    # ones are not evidence ("tiêu chí lựa chọn nhà cung cấp": the company's own
    # procedure, not the UNDP code). The window count grew from 3 to
    # INTERNAL_FIRST_WINDOWS once laws on the same topics joined the KB: several
    # articles of the Labour Code could fill the first three places ahead of the
    # collective agreement's own clause on working hours.
    head = candidates[: settings.INTERNAL_FIRST_WINDOWS]
    if any(not external(c) and passes_gate(c) for c in head) and any(external(c) for c in candidates):
        law = next((c for c in head if external(c) and passes_gate(c) and _is_legal_text(c[3])), None)
        if references is not None and law is not None:
            references.append({**law[3], "answer_window": law[4]})
        candidates = [candidate for candidate in candidates if not external(candidate)]

    if not candidates:
        return []
    best = candidates[0]
    if not passes_gate(best):
        # The strongest window is weak evidence: refuse, unless a window with
        # structural evidence (named section, asked article, exact date) clears
        # its gate. "1.3. Các chức năng" outscoring the asked "1.4. Các chuẩn
        # đáp ứng" must not hide it.
        backed = [candidate for candidate in candidates if structural(candidate) and passes_gate(candidate)]
        if not backed:
            return []
        best = backed[0]
        candidates = [best] + [candidate for candidate in candidates if candidate is not best]
    intent = best[1]
    best_score = final_score(best)

    limit = {
        "meeting": 1,
        "article": 1,
        "anchor": 1,
        "count": 1,
        "time": 2,
        "ratio": 2,
        "yesno": 1,
        "who": 1,
        "default": min(top_k, 3),
    }.get(intent, 1)
    if settings.ANSWER_DOMAIN_RULES:
        limit = rules.citation_limit(folded_query, intent, limit)
    if article_mode:
        # An article spans several chunks; cite up to three of its own.
        limit = max(limit, min(top_k, 3))
    limit = max(limit, min_evidence)

    # Câu hỏi mở cần các đoạn gần điểm tốt nhất; câu hỏi có dạng trả lời rõ
    # ràng chỉ lấy thêm đoạn thực sự sát điểm cao nhất.
    margin = 2.5 if intent == "default" else 2.0
    selected: List[Dict[str, Any]] = []
    selected_chunks: Dict[Any, int] = {}
    for candidate in candidates:
        if final_score(candidate) < best_score - margin:
            break
        if not passes_gate(candidate):
            continue
        hit = candidate[3]
        chunk_id = hit.get("chunk_id")
        if chunk_id in selected_chunks:
            # A second qualifying window of the same chunk ("14 ngày" chosen,
            # "2.1. 12 ngày" too): an LLM reader gets the whole chunk.
            if min_evidence:
                selected[selected_chunks[chunk_id]]["answer_window"] = hit.get("content", candidate[4])
            continue
        selected_chunks[chunk_id] = len(selected)
        # "Điều 46 quy định gì?" asks for the article, not the heading sentence
        # that won the scoring: hand over the whole chunk of the article.
        window = hit.get("content", "") if article_mode else _whole_list(candidate[4], hit.get("content", ""))
        selected.append({**hit, "answer_window": window})
        if len(selected) >= limit:
            break

    if intent == "default" and selected and not article_mode and not external(best):
        selected = _with_section_backed(query, hits, selected)
    if article_mode or not selected or external(best):
        return selected
    # The same rule may stand in several company documents (Điều lệ, Quy chế quản
    # trị, Quy chế hoạt động HĐQT all give the size of the Board): one window per
    # further document that answers in the same shape and either scores as well or
    # repeats the statement already chosen, whatever heading surrounds it.
    documents = {_document_id(hit) for hit in selected}
    statement = selected[0]["answer_window"]
    for candidate in candidates:
        if len(documents) >= settings.ANSWER_SOURCES:
            break
        document = _document_id(candidate[3])
        if document in documents or external(candidate) or candidate[1] != intent or not passes_gate(candidate):
            continue
        if final_score(candidate) < best_score - margin and not _repeats(statement, candidate[4]):
            continue
        documents.add(document)
        window = _whole_list(candidate[4], candidate[3].get("content", ""))
        selected.append({**candidate[3], "answer_window": window})
    return selected
