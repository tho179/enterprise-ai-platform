"""Perception: turn a question into the facts the rules reason about."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional

from app.embedding_service import fold_text
from app.knowledge_graph import ontology
from app.knowledge_graph.extract import extract_entities, local_entity_types

# Question words that ask for the value of an attribute, not for a procedure.
_VALUE_CUES = ("bao nhieu", "la gi", "hien nay", "hien tai", "hien hanh", "muc", "la bao")
# "mấy" folds to "may" like "máy" (máy tính, máy in), so it counts only before
# a unit. How-to questions ("làm thế nào", "hướng dẫn") ask for steps: a list.
_SHAPES = (
    ("count", r"\bbao nhieu\b|\bmay\s+(ngay|thang|nam|lan|nguoi|buoc|loai|muc|gio|phut|tuan|cach|bac|thanh vien)\b"),
    ("time", r"\b(khi nao|bao lau|thoi han|luc nao|ngay nao)\b"),
    ("yes_no", r"\b(co|duoc)\b.*\bkhong\s*\??$"),
    ("list", r"\b(gom nhung|nhung gi|cac buoc|nhung buoc|bao gom|quy trinh|lam the nao|lam sao|huong dan|cach nao)\b"),
)


@dataclass
class Observation:
    question: str
    folded: str
    shape: str = "open"
    article: Optional[str] = None
    attribute: Optional[str] = None
    entities: List[str] = field(default_factory=list)
    content_words: int = 0

    @property
    def has_semantic_entity(self) -> bool:
        return bool(self.entities)

    def as_dict(self) -> dict:
        return {
            "shape": self.shape,
            "article": self.article,
            "attribute": self.attribute,
            "entities": self.entities,
            "content_words": self.content_words,
        }


def perceive(question: str) -> Observation:
    folded = fold_text(question or "")
    observation = Observation(question=question, folded=folded)
    observation.content_words = len(re.findall(r"[a-z0-9]{2,}", folded))

    for shape, pattern in _SHAPES:
        if re.search(pattern, folded):
            observation.shape = shape
            break

    article = re.search(r"\bdieu\s+(\d{1,3})\b", folded)
    if article:
        observation.article = str(int(article.group(1)))
        observation.shape = "article"

    # Single-valued attributes are Attribute nodes of the KB (00_ontology.cypher).
    for attribute in ontology.get().attributes:
        if fold_text(attribute["phrase"]) in folded and any(cue in folded for cue in _VALUE_CUES):
            observation.attribute = attribute["name"]
            break

    observation.entities = [
        entity["name"]
        for entity in extract_entities(question)
        if entity["type"] not in local_entity_types()
    ]
    return observation
