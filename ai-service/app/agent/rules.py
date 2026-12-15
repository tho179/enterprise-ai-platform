"""The agent's policy: production rules stored in the knowledge base.

The rules are (:AgentRule) nodes written in 08_rules.cypher. Each one is
IF <conditions on observation and state> THEN <action>; the rule with the
smallest priority whose conditions all hold fires. Selection is the Cypher
query SELECT_AGENT_RULE (09_inference.cypher), so this module contains no rule.

When Neo4j cannot be reached the same table is read from 08_rules.cypher and
evaluated by `holds()`, which mirrors SELECT_AGENT_RULE condition by condition
(tests/test_kb_inference.py checks that both give the same answer).

Actions
  refuse                  answer with the refusal text, no citation
  kb_attribute            read the resolved value from the KB (Claim nodes)
  retrieve:<mode>         run the RAG pipeline with flat_rag / hybrid_rag
  respond                 return the last observation as the answer
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from app.config import settings
from app.knowledge_graph.cypher_loader import load_queries
from app.knowledge_graph.ontology import literal_rows

from .perception import Observation

logger = logging.getLogger(__name__)


@dataclass
class AgentState:
    steps: int = 0
    tried: List[str] = field(default_factory=list)
    last_action: Optional[str] = None
    last_answered: Optional[bool] = None   # None: nothing tried yet
    last_internal: Optional[bool] = None   # the answer rests on company documents
    attribute_found: Optional[bool] = None
    graph_available: bool = True


@dataclass(frozen=True)
class Rule:
    name: str
    description: str
    action: str
    priority: int


# --------------------------------------------------------------- parameters
def observation_params(obs: Observation) -> Dict[str, Any]:
    return {
        "content_words": obs.content_words,
        "attribute": obs.attribute or None,
        "article": obs.article or None,
        "entities": list(obs.entities),
    }


def state_params(state: AgentState) -> Dict[str, Any]:
    found = "unknown" if state.attribute_found is None else str(bool(state.attribute_found)).lower()
    return {
        "graph_available": bool(state.graph_available),
        "last_action": state.last_action,
        "last_answered": state.last_answered,
        "last_internal": state.last_internal,
        "attribute_found": found,
        "tried": list(state.tried),
    }


def enabled_flags() -> List[str]:
    """Boolean settings that are switched on; AgentRule.flag must be one of them."""
    return sorted(
        name for name in dir(settings)
        if name.isupper() and getattr(settings, name, None) is True
    )


# ----------------------------------------------------------- the rule table
def rules_from_file() -> List[Dict[str, Any]]:
    return sorted(literal_rows(load_queries()["RULES_AGENT"]), key=lambda row: row["priority"])


def holds(rule: Dict[str, Any], obs: Dict[str, Any], state: Dict[str, Any], flags: List[str]) -> bool:
    """The WHERE clause of SELECT_AGENT_RULE, for the offline path."""
    def absent_or(key: str, test: Callable[[Any], bool]) -> bool:
        return rule.get(key) is None or test(rule[key])

    return (
        absent_or("max_content_words", lambda v: obs["content_words"] <= v)
        and absent_or("needs_attribute", lambda v: v == (obs["attribute"] is not None))
        and absent_or("needs_article", lambda v: v == (obs["article"] is not None))
        and absent_or("needs_entity", lambda v: v == (len(obs["entities"]) > 0))
        and absent_or("needs_graph", lambda v: v == state["graph_available"])
        and absent_or("flag", lambda v: v in flags)
        and absent_or("last_action", lambda v: v == state["last_action"])
        and absent_or("last_action_prefix", lambda v: (state["last_action"] or "").startswith(v))
        # Cypher: null = true is null (false), so an unknown result never matches.
        and absent_or("last_answered", lambda v: state["last_answered"] is not None and v == state["last_answered"])
        and absent_or("last_internal", lambda v: state["last_internal"] is not None and v == state["last_internal"])
        and absent_or("attribute_found", lambda v: v == state["attribute_found"])
        and absent_or("not_tried", lambda v: v not in state["tried"])
        and absent_or("nothing_tried", lambda v: v == (len(state["tried"]) == 0))
    )


def _as_rule(row: Dict[str, Any]) -> Rule:
    return Rule(row["id"], row.get("description", ""), row["action"], int(row["priority"]))


def _select_offline(obs: Dict[str, Any], state: Dict[str, Any]) -> Rule:
    flags = enabled_flags()
    for row in rules_from_file():
        if holds(row, obs, state, flags):
            return _as_rule(row)
    raise RuntimeError("08_rules.cypher must end with a catch-all AgentRule")


def match(observation: Observation, state: AgentState, store=None) -> Rule:
    """Fire the first applicable rule: Cypher on the KB, else the file table."""
    obs, st = observation_params(observation), state_params(state)
    if store is not None:
        try:
            row = store.select_agent_rule(obs, st, enabled_flags())
            if row is not None:
                return _as_rule(row)
            logger.warning("No AgentRule matched in Neo4j; using 08_rules.cypher")
        except Exception as exc:
            logger.warning("Agent rules: Neo4j unavailable (%s); using 08_rules.cypher", exc)
    return _select_offline(obs, st)


def describe(store=None) -> List[Dict[str, Any]]:
    """The rule table, for documentation and the /agent/rules endpoint."""
    table: Optional[List[Dict[str, Any]]] = None
    if store is not None:
        try:
            table = store.agent_rules()
        except Exception as exc:
            logger.warning("Agent rules: Neo4j unavailable (%s); using 08_rules.cypher", exc)
    table = table or rules_from_file()
    skip = {"id", "priority", "action", "description"}
    return [
        {
            "priority": row["priority"],
            "name": row["id"],
            "if": row.get("description", ""),
            "conditions": {key: value for key, value in sorted(row.items()) if key not in skip},
            "then": row["action"],
        }
        for row in table
    ]
