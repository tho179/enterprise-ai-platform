"""Domain knowledge as read from the knowledge base.

The ontology (00_ontology.cypher) and the rules (08_rules.cypher) are the only
place domain knowledge is written. This module holds no knowledge of its own:

  * at run time it reads the ontology from Neo4j (ONTOLOGY_READ), so the KB
    is what the extractor actually uses;
  * when Neo4j is unreachable (graph disabled, unit tests without a database)
    it reads the data lists of the same .cypher files with a small reader for
    Cypher literals, so both paths see identical knowledge.

test_ontology.py checks that the two paths return the same ontology.
"""
from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from .cypher_loader import load_queries

logger = logging.getLogger(__name__)

NEO4J_TTL_S = 300.0   # re-read the KB every 5 minutes
FILE_TTL_S = 30.0     # retry Neo4j soon after falling back to the file


@dataclass(frozen=True)
class Ontology:
    """Snapshot of the TBox used by extraction and perception."""

    aliases: Tuple[Dict[str, Any], ...]          # ordered: vi (concept, alias order), then en
    gazetteer: Tuple[str, ...]
    confidence: Dict[str, float]                  # ExtractionMethod.name -> confidence
    source_trust: Dict[str, float]                # SourceType.name -> trust
    attributes: Tuple[Dict[str, Any], ...]        # single-valued attributes, ordered
    lexicons: Dict[str, Tuple[str, ...]]
    local_types: Tuple[str, ...]
    origin: str = "neo4j"                         # neo4j | file
    _forms: Dict[str, List[str]] = field(default_factory=dict, compare=False, repr=False)

    def forms_of(self, canonical: str) -> List[str]:
        """Every surface form of a concept: its name, Vietnamese and English aliases."""
        if not self._forms:
            for row in self.aliases:
                self._forms.setdefault(row["canonical"], [row["canonical"]]).append(row["alias"])
        return self._forms.get(canonical, [canonical])

    def lexicon(self, name: str) -> Tuple[str, ...]:
        return self.lexicons.get(name, ())

    def as_comparable(self) -> Dict[str, Any]:
        return {
            "aliases": [dict(row) for row in self.aliases],
            "gazetteer": sorted(self.gazetteer),
            "confidence": dict(sorted(self.confidence.items())),
            "source_trust": dict(sorted(self.source_trust.items())),
            "attributes": [dict(row) for row in self.attributes],
            "lexicons": {name: list(words) for name, words in sorted(self.lexicons.items())},
            "local_types": sorted(self.local_types),
        }


def from_row(row: Dict[str, Any], origin: str = "neo4j") -> Ontology:
    """Build an Ontology from the single row of ONTOLOGY_READ."""
    return Ontology(
        aliases=tuple(
            {
                "canonical": item["canonical"],
                "type": item["type"],
                "alias": item["alias"],
                "lang": item["lang"],
                "kind": item["kind"],
                "excluded_after": tuple(item.get("excluded_after") or ()),
            }
            for item in row["aliases"]
        ),
        gazetteer=tuple(row["gazetteer"]),
        confidence={name: float(value) for name, value in row["methods"]},
        source_trust={name: float(value) for name, value in row["source_trust"]},
        attributes=tuple(
            {
                "name": item["name"],
                "phrase": item["phrase"],
                "kind": item["kind"],
                "keywords": tuple(item.get("keywords") or ()),
                "check": item.get("check"),
            }
            for item in row["attributes"]
        ),
        lexicons={name: tuple(words) for name, words in row["lexicons"]},
        local_types=tuple(row["local_types"]),
        origin=origin,
    )


# --------------------------------------------------------- Cypher literal reader
class _LiteralReader:
    """Parse one Cypher literal: list, map, string, number, true/false/null."""

    def __init__(self, text: str, pos: int):
        self.text, self.pos = text, pos

    def _skip(self) -> None:
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                self.pos = self.text.find("\n", self.pos)
                if self.pos < 0:
                    self.pos = len(self.text)
            else:
                return

    def value(self) -> Any:
        self._skip()
        char = self.text[self.pos]
        if char == "[":
            return self._sequence("]", self.value)
        if char == "{":
            return dict(self._sequence("}", self._pair))
        if char in "'\"":
            return self._string(char)
        for word, result in (("true", True), ("false", False), ("null", None)):
            if self.text.startswith(word, self.pos):
                self.pos += len(word)
                return result
        start = self.pos
        while self.pos < len(self.text) and (self.text[self.pos].isdigit() or self.text[self.pos] in "+-.eE"):
            self.pos += 1
        number = self.text[start:self.pos]
        if not number:
            raise ValueError(f"Unexpected Cypher literal at {start}: {self.text[start:start + 30]!r}")
        return float(number) if any(c in number for c in ".eE") else int(number)

    def _sequence(self, close: str, item: Callable[[], Any]) -> List[Any]:
        self.pos += 1
        items: List[Any] = []
        while True:
            self._skip()
            if self.text[self.pos] == close:
                self.pos += 1
                return items
            items.append(item())
            self._skip()
            if self.text[self.pos] == ",":
                self.pos += 1

    def _pair(self) -> Tuple[str, Any]:
        self._skip()
        start = self.pos
        while self.text[self.pos] not in ":":
            self.pos += 1
        key = self.text[start:self.pos].strip().strip("`")
        self.pos += 1
        return key, self.value()

    def _string(self, quote: str) -> str:
        self.pos += 1
        out = []
        while self.text[self.pos] != quote:
            if self.text[self.pos] == "\\":
                self.pos += 1
            out.append(self.text[self.pos])
            self.pos += 1
        self.pos += 1
        return "".join(out)


def literal_rows(query: str) -> List[Any]:
    """The first list literal of a seed statement (`UNWIND [...]` / `WITH [...]`)."""
    return _LiteralReader(query, query.index("[")).value()


def from_files(queries: Optional[Dict[str, str]] = None) -> Ontology:
    """Read the ontology straight from 00_ontology.cypher, mirroring the seed."""
    queries = queries or load_queries()
    concepts = literal_rows(queries["ONTOLOGY_CONCEPTS"])
    vi, en = [], []
    for concept in concepts:
        base = {"canonical": concept["name"], "type": concept["type"],
                "excluded_after": tuple(concept.get("excluded_after") or ())}
        vi += [{**base, "alias": text, "lang": "vi", "kind": "full"} for text in concept.get("vi", [])]
        vi += [{**base, "alias": text, "lang": "vi", "kind": "abbrev"} for text in concept.get("abbr", [])]
        en += [{**base, "alias": text, "lang": "en", "kind": "full"} for text in concept.get("en", [])]
    attributes = sorted(literal_rows(queries["ONTOLOGY_ATTRIBUTES"]), key=lambda row: row["ord"])
    row = {
        "aliases": [
            {key: item[key] for key in ("canonical", "type", "alias", "lang", "kind", "excluded_after")}
            for item in vi + en
        ],
        "gazetteer": sorted(literal_rows(queries["ONTOLOGY_LAW_GAZETTEER"])),
        "methods": [(m["name"], m["confidence"]) for m in literal_rows(queries["ONTOLOGY_EXTRACTION_METHODS"])],
        "source_trust": [(s["name"], s["trust"]) for s in literal_rows(queries["ONTOLOGY_SOURCE_TYPES"])],
        "attributes": attributes,
        "lexicons": [(l["name"], l["words"]) for l in literal_rows(queries["ONTOLOGY_LEXICONS"])],
        "local_types": sorted(t["name"] for t in literal_rows(queries["ONTOLOGY_ENTITY_TYPES"]) if t["local"]),
    }
    return from_row(row, origin="file")


# ------------------------------------------------------------------- cache
# Guards only the two cache variables; never held while calling Neo4j.
_lock = threading.Lock()
_cached: Optional[Ontology] = None
_expires = 0.0


def _read_from_neo4j() -> Optional[Ontology]:
    try:
        from app.knowledge_graph.service import _graph_enabled, _mark_unavailable, get_store
    except Exception:  # scripts without the app package
        return None
    if not _graph_enabled():
        return None
    try:
        rows = get_store().query("ONTOLOGY_READ")
    except Exception as exc:
        logger.warning("Ontology: Neo4j unavailable, reading 00_ontology.cypher (%s)", exc)
        _mark_unavailable(exc)
        return None
    if not rows or not rows[0]["aliases"]:
        logger.warning("Ontology: Neo4j holds no ontology yet, reading 00_ontology.cypher")
        return None
    return from_row(rows[0])


def get() -> Ontology:
    """The current ontology; Neo4j first, the .cypher file as fallback.

    Neo4j is read without holding the lock: get_store() seeds the KB on first
    use and calls invalidate(), so holding the lock here would invert the
    lock order with service._lock and deadlock two concurrent first requests.
    """
    global _cached, _expires
    with _lock:
        if _cached is not None and time.time() < _expires:
            return _cached
    ontology = _read_from_neo4j() or from_files()
    with _lock:
        _cached = ontology
        _expires = time.time() + (NEO4J_TTL_S if ontology.origin == "neo4j" else FILE_TTL_S)
    return ontology


def invalidate() -> None:
    """Forget the cached ontology (after the KB was re-seeded)."""
    global _cached, _expires
    with _lock:
        _cached, _expires = None, 0.0


def use(ontology: Optional[Ontology]) -> None:
    """Pin an ontology (tests); None returns to normal loading."""
    global _cached, _expires
    with _lock:
        _cached = ontology
        _expires = float("inf") if ontology is not None else 0.0
