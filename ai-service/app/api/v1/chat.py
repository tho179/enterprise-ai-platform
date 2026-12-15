import logging
from app.singleton import shared
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.agent import RuleBasedAgent
from app.agent.rules import describe
from app.api.v1.search import get_retriever
from app.config import settings
from app.domain_router import detect_domain
from app.guardrails import injection_flags
from app.knowledge_graph.service import _graph_enabled, amendments_pending, get_store
from app.rag_service import RAGService
from app.schemas import AskRequest, AskResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Chat & RAG"])


@shared
def get_rag_service() -> RAGService:
    """
    Cached singleton provider for RAGService reusing the cached VectorRetriever.
    """
    retriever = get_retriever()
    return RAGService(
        retriever=retriever,
        graph_source_type=settings.CHAT_GRAPH_SOURCE_TYPE or None,
    )


@shared
def get_agent() -> RuleBasedAgent:
    rag = get_rag_service()
    return RuleBasedAgent(rag=rag, source_type=rag.graph_source_type)


@router.post("/ask", response_model=AskResponse, status_code=status.HTTP_200_OK)
def ask_document_question(
    payload: AskRequest,
    rag_service: RAGService = Depends(get_rag_service),
) -> AskResponse:
    """
    Submit a natural language question about enterprise documents.
    The rule-based agent chooses the strategy (KB attribute lookup, vector or
    hybrid retrieval, retry, refusal) and records it in agent_trace.
    """
    cleaned_query = payload.query.strip()
    if not cleaned_query:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question query cannot be empty"
        )

    # Flag, do not block: the fenced prompt and the evidence gate keep the
    # answer to the documents; the flags reach the audit log for review.
    input_flags = injection_flags(cleaned_query) + [
        f"history:{flag}"
        for message in payload.history or []
        if message.role == "user"
        for flag in injection_flags(message.content)
    ]
    if input_flags:
        logger.warning("Prompt-injection patterns in the request: %s", input_flags)

    # Read before retrieval: the rules may finish while the answer is written.
    cacheable = not amendments_pending()
    try:
        # Inside the try: building the agent touches Neo4j, and its error text
        # must not reach the client either.
        answerer = get_agent() if settings.AGENT_ENABLED else rag_service
        response = answerer.ask(
            query=cleaned_query,
            top_k=payload.top_k,
            document_id=payload.document_id,
            min_score=payload.min_score,
            history=payload.history,
            allowed_roles=payload.user_roles,
            domains=payload.domains,
            authorities=payload.authorities,
            scope=payload.scope,
        )
    except Exception as exc:
        logger.error(f"Error executing RAG ask workflow: {exc}", exc_info=True)
        # No exception text to the client: it can expose internals (OWASP LLM02).
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate answer",
        )
    response.guardrail_flags = sorted(set(input_flags) | set(response.guardrail_flags))
    response.cacheable = cacheable and response.cacheable
    if payload.domains is None:
        response.detected_domain = detect_domain(cleaned_query)
    return response


@router.get("/scopes", summary="Readable documents per label, for the chat tabs (ADR 0009)")
def scope_counts(roles: Optional[List[str]] = Query(default=None)) -> Dict[str, Any]:
    """Counts by domain and by authority of the current documents the given roles
    may read (no roles: an administrator, every document)."""
    domains: Dict[str, int] = {}
    authorities: Dict[str, int] = {}
    total = 0
    if _graph_enabled():
        from app.knowledge_graph.pipeline import KB

        try:
            rows = get_store().scope_counts(KB, roles or None)
        except Exception:
            logger.warning("Scope counts unavailable", exc_info=True)
            rows = []
        for row in rows:
            count = int(row["documents"])
            domains[row["domain"]] = domains.get(row["domain"], 0) + count
            authorities[row["authority"]] = authorities.get(row["authority"], 0) + count
            total += count
    return {"total": total, "domains": domains, "authorities": authorities}


@router.get("/agent/rules", summary="Rule table of the question-answering agent")
def agent_rules() -> List[Dict[str, Any]]:
    """The AgentRule nodes of the KB (08_rules.cypher)."""
    store = None
    if _graph_enabled():
        try:
            store = get_store()
        except Exception:
            store = None
    return describe(store)
