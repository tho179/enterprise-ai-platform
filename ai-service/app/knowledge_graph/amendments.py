"""Measure amendments: which document changes which article of which other one.

A charter amendment ("Bản điều chỉnh Điều lệ lần thứ tư") does not restate the
charter; it lists directives such as "1.2. Sửa đổi, bổ sung Điều 13.3 và 13.4
Điều lệ như sau: “Điều 13. …”" or "Bãi bỏ Điều 20". Stored as a document of
its own, it leaves the amended article of the base document looking current.

This module only reads text, like consistency.measure_overlaps: it finds the
directives of each chunk and the documents an amendment names in its opening.
Every decision (is the amendment already consolidated into a newer edition,
which chunks it replaces) is a Cypher query driven by a Rule node
(INFER_AMENDMENTS in 09_inference.cypher, Rule AM_van_ban_sua_doi).
"""
from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional

from .ids import fold, fold_keep_length

# "sửa đổi, bổ sung", "sửa đổi", "bãi bỏ", "bổ sung", after fold(); OCR often
# turns "sửa đổi" into "sửa đôi" / "sửa đối", which fold to the same text.
_ACTION = r"(?P<action>sua doi(?:\s*,?\s*(?:va\s+)?bo sung)?|bai bo|bo sung)"
# "khoản 2 Điều 15", "các khoản 3, 4 Điều 13", "Điều 13.3 và 13.4", "Điều 15a"
_TARGET = (
    r"(?:(?:cac\s+)?khoan\s+(?P<clauses>\d+(?:\s*(?:,|va)\s*\d+)*)\s+(?:cua\s+)?)?"
    r"dieu\s+(?P<article>\d+[a-z]?)"
    r"(?P<dotted>\.\d+(?:\s*(?:,|va)\s*(?:\d+\.)?\d+)*)?"
)
# A directive announces the new text ("… như sau:", "…: “Điều 3.") or repeals.
DIRECTIVE_RE = re.compile(
    rf"\b{_ACTION}\s+(?:noi dung\s+)?(?:tai\s+)?{_TARGET}(?=(?P<tail>[^;]{{0,90}}))"
)
_ANNOUNCES = re.compile(r"nhu sau|:")
_NEXT_ACTION = re.compile(r"\b(?:sua doi|bai bo|bo sung)\b")
# An amendment says so in its opening lines.
AMENDMENT_OPENING_RE = re.compile(r"\b(sua doi|dieu chinh|bai bo)\b")
OPENING_CHARS = 3000
ARTICLE_RE = re.compile(r"^\s*dieu\s+(\d+[a-z]?)\b")
YEAR_RE = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
# A base document is named by its title without the year; shorter keys such as
# "dieu le" would match almost any legal text.
MIN_KEY_WORDS = 3

ACTIONS = {"sua doi": "sua_doi", "bai bo": "bai_bo", "bo sung": "bo_sung"}


def _action(raw: str) -> str:
    raw = re.sub(r"\s+", " ", raw)
    return "sua_doi" if raw.startswith("sua doi") else ACTIONS[raw]


def _numbers(raw: Optional[str]) -> List[str]:
    return re.findall(r"\d+", raw or "")


def extract_directives(text: str) -> List[Dict[str, Any]]:
    """Directives of one chunk: [{action, article, clauses}], in text order.

    "Điều 13.3 và 13.4" names clauses 3 and 4 of article 13; a directive with
    no clause replaces (or repeals) the whole article.
    """
    folded = fold(text)
    found: List[Dict[str, Any]] = []
    for match in DIRECTIVE_RE.finditer(folded):
        action = _action(match.group("action"))
        # Only up to the next directive: "Bổ sung Điều 5. 2. Sửa đổi Điều 6 như
        # sau" must not lend the second directive's "như sau" to the first.
        tail = _NEXT_ACTION.split(match.group("tail") or "", maxsplit=1)[0]
        if action != "bai_bo" and not _ANNOUNCES.search(tail):
            continue  # a citation of an earlier change, not a directive
        clauses = _numbers(match.group("clauses"))
        dotted = match.group("dotted")
        if dotted:
            # ".3 va 13.4" -> 3, 4: the number after each dot is the clause.
            clauses += re.findall(r"\.(\d+)", dotted)
        directive = {
            "action": action,
            "article": match.group("article"),
            "clauses": sorted(set(clauses), key=int),
        }
        if directive not in found:
            found.append(directive)
    return found


_QUOTES = {"\u201c": "\u201d", '"': '"'}


def directive_bodies(text: str) -> List[Dict[str, Any]]:
    """Directives of one chunk with the text each one puts in force.

    [{action, article, clauses, body}]. The body is what follows the
    announcement ("… như sau:"): the quoted passage when it opens with a quote,
    else everything up to the next directive. A repeal has no body.
    """
    flat = re.sub(r"\s+", " ", text or "").strip()
    folded = fold_keep_length(flat)  # same length: positions carry over to `flat`
    found = []
    for match in DIRECTIVE_RE.finditer(folded):
        action = _action(match.group("action"))
        tail = _NEXT_ACTION.split(match.group("tail") or "", maxsplit=1)[0]
        if action != "bai_bo" and not _ANNOUNCES.search(tail):
            continue
        clauses = _numbers(match.group("clauses"))
        if match.group("dotted"):
            clauses += re.findall(r"\.(\d+)", match.group("dotted"))
        found.append((match, {"action": action, "article": match.group("article"),
                              "clauses": sorted(set(clauses), key=int)}))
    result: List[Dict[str, Any]] = []
    for index, (match, directive) in enumerate(found):
        body = ""
        if directive["action"] != "bai_bo":
            end = found[index + 1][0].start() if index + 1 < len(found) else len(flat)
            rest = flat[match.end():end]
            announce = re.search(r"nh\w+ sau\s*:|:", fold_keep_length(rest))
            rest = rest[announce.end():] if announce else rest
            rest = rest.strip()
            if rest[:1] in _QUOTES:
                closing = rest.find(_QUOTES[rest[0]], 1)
                rest = rest[1:closing if closing > 0 else len(rest)]
            body = rest.strip(" \u201c\u201d\"")
        entry = {**directive, "body": body}
        if entry not in result:
            result.append(entry)
    return result


def article_of(section_path: Optional[Iterable[str]]) -> Optional[str]:
    """The article a chunk belongs to: the last "Điều N" of its section path."""
    for part in reversed(list(section_path or [])):
        match = ARTICLE_RE.match(fold(part))
        if match:
            return match.group(1)
    return None


def series_key(title: str) -> str:
    """Title without accents, years and punctuation, as INFER_SERIES groups editions."""
    folded = YEAR_RE.sub(" ", fold(title))
    return " ".join(re.findall(r"[a-z0-9]+", folded))


def measure(documents: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Directives and base mentions of every amendment among `documents`.

    documents: [{doc_id, title, amends?, standalone?, chunks: [{chunk_id, text}]}], chunks in
    order. `amends` is the base document a reviewer confirmed at upload; it counts
    as named even when the opening does not spell its title.
    Returns {"directives": [{doc_id, chunk_id, action, article, clauses}],
             "mentions":   [{amendment, key, bases}]}: `key` is the series key
    of a document that the amendment's opening names ("Căn cứ Điều lệ Công ty
    …"), `bases` every document with that key (the editions of the series).
    """
    keys = {}
    titles = {doc["doc_id"]: doc.get("title") or "" for doc in documents}
    for doc in documents:
        key = series_key(doc.get("title") or "")
        if len(key.split()) >= MIN_KEY_WORDS:
            keys.setdefault(key, set()).add(doc["doc_id"])

    directives: List[Dict[str, Any]] = []
    mentions: List[Dict[str, Any]] = []
    for doc in documents:
        chunks = doc.get("chunks") or []
        opening = fold(" ".join(chunk.get("text") or "" for chunk in chunks))[:OPENING_CHARS]
        if doc.get("standalone"):
            continue  # a reviewer settled that it changes nothing else
        declared = doc.get("amends")
        if not declared and not AMENDMENT_OPENING_RE.search(opening):
            continue
        found = [
            {"doc_id": doc["doc_id"], "chunk_id": chunk["chunk_id"], **directive}
            for chunk in chunks
            for directive in extract_directives(chunk.get("text") or "")
        ]
        if not found:
            continue
        own = series_key(doc.get("title") or "")
        named = sorted(
            key for key, members in keys.items()
            if key != own and members - {doc["doc_id"]} and re.search(rf"\b{re.escape(key)}\b", opening)
        )
        bases = {key: keys[key] - {doc["doc_id"]} for key in named}
        if declared in titles and declared != doc["doc_id"]:
            # Every edition of the confirmed base, as for a base named in the text.
            key = series_key(titles[declared])
            bases[key] = bases.get(key, set()) | (keys.get(key, set()) - {doc["doc_id"]}) | {declared}
        if not bases:
            continue  # amends something outside the KB
        directives += found
        mentions += [
            {"amendment": doc["doc_id"], "key": key, "bases": sorted(members)}
            for key, members in sorted(bases.items())
        ]
    return {"directives": directives, "mentions": mentions}


def chunk_articles(documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """[{chunk_id, article}] for every chunk whose section path names an article."""
    return [
        {"chunk_id": chunk["chunk_id"], "article": article}
        for doc in documents
        for chunk in doc.get("chunks") or []
        if (article := article_of(chunk.get("section_path")))
    ]
