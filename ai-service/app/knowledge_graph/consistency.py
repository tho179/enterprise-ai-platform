"""Text measurements for the problems that appear once sources are merged.

Python measures, Cypher decides. This module holds no thresholds and no
rules; it turns text into numbers that 09_inference.cypher reasons about:

1. Duplicates   word 5-gram shingle overlap of every document pair
                -> INFER_DUPLICATES (Rule DUP_trung_lap) decides DUPLICATE_OF /
                SIMILAR_TO and which copy is kept.
2. Versions     nothing to measure: INFER_SERIES groups titles in Cypher.
3. Conflicts    numeric values stated for a single-valued Attribute
                ("Vốn điều lệ = 10.623.648.220.000 đồng"), read with regexes
                -> INFER_CLAIM_FEATURES and INFER_CONFLICTS (Rules R1-R5)
                give each Claim its confidence and status.
"""
from __future__ import annotations

import re
from itertools import combinations
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set

from .ids import digest, fold, fold_keep_length

# ---------------------------------------------------------------- duplicates

SHINGLE = 5


def shingles(text: str, size: int = SHINGLE) -> Set[int]:
    words = re.findall(r"[a-z0-9]+", fold(text))
    if len(words) < size:
        return {hash(" ".join(words))} if words else set()
    return {hash(" ".join(words[i:i + size])) for i in range(len(words) - size + 1)}


def overlap(a: Set[int], b: Set[int]) -> float:
    """Containment of the smaller set: a 30-page copy of a 31-page file is a duplicate."""
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def measure_overlaps(docs: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """[{first, second, score, len_first, len_second}] for every pair with any
    shared shingle, first < second. Input rows: {doc_id, text}."""
    sets = {doc["doc_id"]: shingles(doc.get("text") or "") for doc in docs}
    lengths = {doc["doc_id"]: len(doc.get("text") or "") for doc in docs}
    pairs: List[Dict[str, Any]] = []
    for first, second in combinations(sorted(sets), 2):
        score = overlap(sets[first], sets[second])
        if score > 0:
            pairs.append(
                {
                    "first": first,
                    "second": second,
                    "score": score,
                    "len_first": lengths[first],
                    "len_second": lengths[second],
                }
            )
    return pairs


# ----------------------------------------------------------------- claims

_MONEY_BIG = re.compile(
    r"(\d{1,3}(?:[.,]\d{3}){3,})\s*(?:\([^)]{0,200}\)\s*)?(?:đồng|đông|dong|VNĐ|VND)",
    re.IGNORECASE,
)
_MONEY_SMALL = re.compile(r"(\d{1,3}(?:[.,]\d{3})+|\d+)\s*(?:\([^)]{0,80}\)\s*)?(?:đồng|đông|dong|VNĐ|VND)", re.IGNORECASE)
_SHARES = re.compile(r"chia\s+thành\s*:?\s*(\d{1,3}(?:[.,]\d{3})+)", re.IGNORECASE)
_PAR = re.compile(r"mệnh\s+giá\s*(?:là\s*)?:?\s*(\d{1,3}(?:[.,]\d{3})+)", re.IGNORECASE)
_SENTENCE = re.compile(r"(?<=[;!?])\s+|(?<=\.)\s+(?=[A-ZĐÀ-Ỹ_\-\d])|\n+")

SHARES_X_PAR = "so_co_phan_x_menh_gia"     # Attribute.check in 00_ontology.cypher
MISMATCH_FLAG = "lech_so_co_phan_x_menh_gia"
FOLDED_FLAG = "khop_khong_dau"


def _number(raw: str) -> int:
    return int(re.sub(r"[.,]", "", raw))


def _value_after(sentence: str, start: int, kind: str) -> Optional[int]:
    pattern = _MONEY_BIG if kind == "money" else _MONEY_SMALL
    match = pattern.search(sentence, start)
    if not match or match.start() - start > 160:
        return None
    return _number(match.group(1))


def extract_claims(chunk: Dict[str, Any], attributes: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Raw claims stated by one chunk, for the single-valued `attributes` of
    the ontology. Only measurements: the value, whether the trigger phrase
    matched with its accents (exact) and whether the cross-check held
    (plausible). Confidence and status are inferred in Cypher."""
    attributes = list(attributes)
    text = chunk.get("text") or ""
    claims: List[Dict[str, Any]] = []
    shares = _SHARES.search(text)
    par = _PAR.search(text)
    for sentence in _SENTENCE.split(text):
        folded_sentence = fold_keep_length(sentence)
        for attribute in attributes:
            # Match accent-free so OCR forms ("Vôn Điều Lệ") still count.
            position = folded_sentence.find(fold(attribute["phrase"]))
            if position < 0:
                continue
            value = _value_after(sentence, position, attribute["kind"])
            if value is None:
                continue
            flags: List[str] = []
            plausible = True
            if attribute.get("check") == SHARES_X_PAR and shares and par:
                implied = _number(shares.group(1)) * _number(par.group(1))
                if implied and abs(implied - value) / value > 0.001:
                    plausible = False
                    flags.append(MISMATCH_FLAG)
            exact = attribute["phrase"] in sentence.casefold()
            if not exact:
                flags.append(FOLDED_FLAG)
            claims.append(
                {
                    "claim_id": "clm-" + digest(chunk["chunk_id"], attribute["name"], str(value)),
                    "attribute": attribute["name"],
                    "value": value,
                    "text": sentence.strip()[:300],
                    "exact": exact,
                    "plausible": plausible,
                    "flags": flags,
                    "chunk_id": chunk["chunk_id"],
                }
            )
    # One claim per (chunk, attribute, value).
    unique = {claim["claim_id"]: claim for claim in claims}
    return list(unique.values())
