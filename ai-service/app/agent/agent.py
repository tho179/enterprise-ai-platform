"""The agent loop: perceive -> match a rule -> act -> observe, at most MAX_STEPS."""
from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

from app import document_scope
from app.config import settings
from app.knowledge_graph.service import _graph_enabled, get_store
from app.rag_service import BUSY_TEXT, EXTERNAL_AUTHORITY, RAGService
from app.schemas import AskResponse

from . import questions
from .perception import perceive
from .rules import AgentState, match
from .tools import KBAttributeTool, RetrieveTool, refusal

logger = logging.getLogger(__name__)

MAX_STEPS = 4
# No further idea of a question is started after this long: one answer may take a
# minute, and the caller stops waiting after AI_CHAT_TIMEOUT_MS (180 s).
LAST_START_S = 90


class RuleBasedAgent:
    """Drop-in replacement for RAGService.ask that chooses its own strategy.

    The caller's retrieval_mode is ignored: choosing it is the agent's job.
    Every decision is recorded in AskResponse.agent_trace.
    """

    def __init__(
        self,
        rag: Optional[RAGService] = None,
        store_factory=get_store,
        graph_available=None,
        source_type: Optional[str] = None,
    ):
        self.rag = rag or RAGService()
        self.retrieve = RetrieveTool(self.rag)
        self.kb_attribute = KBAttributeTool(store_factory, source_type=source_type)
        self._graph_available = graph_available
        self._store_factory = store_factory

    def _rule_store(self):
        try:
            return self._store_factory()
        except Exception as exc:
            logger.warning("Agent: Neo4j unavailable for rule selection (%s)", exc)
            return None

    @staticmethod
    def _grounding(response: AskResponse) -> int:
        """2: company documents answer; 1: external references only; 0: no answer."""
        if not response.citations:
            return 0
        return 1 if all(c.authority == EXTERNAL_AUTHORITY for c in response.citations) else 2

    @property
    def retriever(self):  # used by callers that share the cached retriever
        return self.rag.retriever

    def ask(self, query: str, retrieval_mode: Optional[str] = None, **kwargs) -> AskResponse:
        """A question that asks several things is answered idea by idea."""
        started = time.time()
        parts, spent = questions.split(query) if kwargs.get("use_llm", True) else ([], {})
        if not parts:
            response = self._ask_one(query, **kwargs)
        else:
            logger.info("Asked as %d questions: %s", len(parts), parts)
            answers = []
            for part in parts:
                if time.time() - started < LAST_START_S:
                    answers.append(self._ask_one(part, **kwargs))
                else:
                    late = refusal(part)
                    answers.append(late.model_copy(update={
                        "answer": BUSY_TEXT, "model_used": "llm-unavailable", "cacheable": False}))
            if any(answer.citations for answer in answers):
                response = questions.join(query, parts, answers)
                steps = [step for answer in answers for step in answer.agent_trace[1:]]
                response.agent_trace = [
                    {"step": 0, "perception": perceive(query).as_dict(), "questions": parts},
                    *({**step, "step": number} for number, step in enumerate(steps, 1)),
                ]
            else:  # nothing found idea by idea: the whole question may still say more
                response = self._ask_one(query, **kwargs)
        for key, value in spent.items():
            response.llm_usage[key] = response.llm_usage.get(key, 0) + value
        response.execution_time_ms = round((time.time() - started) * 1000, 2)
        return response

    def _ask_one(self, query: str, **kwargs) -> AskResponse:
        started = time.time()
        observation = perceive(query)
        graph = self._graph_available if self._graph_available is not None else _graph_enabled()
        state = AgentState(graph_available=graph)
        trace: List[Dict[str, Any]] = [{"step": 0, "perception": observation.as_dict()}]
        response: Optional[AskResponse] = None
        # In the external tab, or when the question names the text it is about,
        # an external reference is the answer asked for.
        authorities = kwargs.get("authorities")
        external_asked = authorities == [EXTERNAL_AUTHORITY] or document_scope.resolve(query) is not None

        # The policy is the AgentRule nodes of the KB; without a graph the same
        # table is read from 08_rules.cypher.
        rule_store = self._rule_store() if graph else None
        while state.steps < MAX_STEPS:
            state.steps += 1
            rule = match(observation, state, store=rule_store)
            step_started = time.time()
            entry: Dict[str, Any] = {"step": state.steps, "rule": rule.name, "action": rule.action}

            if rule.action == "respond":
                trace.append(entry)
                break
            if rule.action == "refuse":
                # Keep a gate refusal from the pipeline: it carries the
                # retrieved candidates the benchmark scores.
                if response is None or response.citations:
                    response = refusal(query)
                trace.append(entry)
                break
            if rule.action == "kb_attribute":
                # Claims are not labelled by domain: under a scope filter (ADR 0003)
                # the answer must come from the filtered retrieval instead.
                scoped = kwargs.get("domains") is not None or kwargs.get("authorities") is not None
                result = None if scoped else self.kb_attribute(
                    observation.attribute, query, kwargs.get("allowed_roles")
                )
                state.attribute_found = result is not None
                entry["result"] = "found" if result else "not_found"
                if result is not None:
                    response = result
            elif rule.action.startswith("retrieve:"):
                mode = rule.action.split(":", 1)[1]
                state.tried.append(mode)
                found = self.retrieve(query, mode, **kwargs)
                entry["result"] = "answered" if found.citations else "gate_refused"
                entry["citations"] = len(found.citations)
                # A second search replaces the first one only when it does better:
                # internal rules over external references, any answer over none.
                if response is None or self._grounding(found) > self._grounding(response):
                    response = found
                grounding = self._grounding(response)
                state.last_answered = grounding > 0
                state.last_internal = grounding == 2 or (grounding == 1 and external_asked)
            state.last_action = rule.action
            entry["ms"] = round((time.time() - step_started) * 1000, 1)
            trace.append(entry)

        if response is None:
            response = refusal(query)
        response.execution_time_ms = round((time.time() - started) * 1000, 2)
        response.agent_trace = trace
        logger.info("Agent: %s", [(item.get("rule"), item.get("result")) for item in trace[1:]])
        return response

