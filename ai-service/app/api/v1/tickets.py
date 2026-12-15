"""IT ticket helpers called by the backend: classification (CN-09) and handling suggestions (CN-10)."""
import logging
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from typing import List, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app import tickets
from app.api.v1.chat import get_rag_service
from app.config import settings
from app.schemas import CitationItem

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tickets", tags=["IT tickets"])

# The KB lookup runs here so the request can give up on it: a slow lookup (cold
# models, a busy free-tier LLM) must not hold the IT queue page. The thread
# finishes in the background; its result is simply not waited for.
_lookup_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ticket-kb")


class TicketText(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: str = Field(default="", max_length=5000)
    category: Optional[str] = None
    user_roles: Optional[List[str]] = None


class ClassifyResponse(BaseModel):
    category: str
    priority: str
    confidence: float
    source: str


class SuggestResponse(BaseModel):
    steps: List[str]
    citations: List[CitationItem]
    # "kb": steps written from cited KB passages; "checklist": the default list for the category.
    source: str


@router.post("/classify", response_model=ClassifyResponse)
def classify_ticket(payload: TicketText) -> ClassifyResponse:
    return ClassifyResponse(**tickets.classify(payload.title, payload.description))


@router.post("/suggest", response_model=SuggestResponse)
def suggest_handling(payload: TicketText) -> SuggestResponse:
    # One retrieval pass (no agent retries): a suggestion is a hint for the IT
    # staff, not an answer that must try every strategy before refusing.
    rag = get_rag_service()

    def ask(query: str):
        future = _lookup_pool.submit(
            rag.ask, query=query, top_k=3, min_score=0.25, history=[], allowed_roles=payload.user_roles
        )
        try:
            return future.result(timeout=settings.TICKET_SUGGEST_BUDGET_S)
        except FutureTimeout:
            logger.warning("Ticket KB lookup exceeded %.0f s; using the checklist", settings.TICKET_SUGGEST_BUDGET_S)
            raise

    return SuggestResponse(**tickets.suggest(payload.title, payload.description, payload.category, ask))


class HelpDraft(BaseModel):
    text: str


class HelpRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=6000)
    tried: str = Field(default="", max_length=2000)


class HelpStep(BaseModel):
    text: str
    risk: str


class HelpResponse(BaseModel):
    available: bool
    # Why there is no answer: "no_provider" (none allowed or configured) or "failed".
    reason: Optional[str] = None
    causes: List[str]
    steps: List[HelpStep]
    model: Optional[str] = None
    # The text as it was sent, for the ticket's log.
    sent: str


@router.post("/external-help/draft", response_model=HelpDraft)
def external_help_draft(payload: TicketText) -> HelpDraft:
    return HelpDraft(text=tickets.help_draft(payload.title, payload.description, payload.category))


@router.post("/external-help", response_model=HelpResponse)
def external_help(payload: HelpRequest) -> HelpResponse:
    return HelpResponse(**tickets.external_help(payload.text, payload.tried))
