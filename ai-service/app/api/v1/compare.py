import logging
import time
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, status

from app.knowledge_graph import compare
from app.knowledge_graph.service import _graph_enabled, compare_document
from app.schemas import CompareDocument, CompareRequest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/compare", tags=["Compare"])


def _document(item: CompareDocument, source_type: str) -> compare.Document:
    return compare.Document(
        doc_id=item.documentId, title=item.title, source_type=source_type, allowed_roles=item.allowedRoles,
        chunks=[{"text": chunk.content, "section_path": chunk.sectionPath} for chunk in item.chunks],
    )


@router.post("")
def compare_upload(payload: CompareRequest) -> Dict[str, Any]:
    """Is an uploaded text a copy, a new edition, an amendment or a document of
    its own? Measured against every document of the knowledge base; no LLM. The
    result names documents regardless of who may read them: the caller filters."""
    if not _graph_enabled():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Kho tri thức chưa sẵn sàng để so sánh.")
    started = time.perf_counter()
    try:
        result = compare_document(
            _document(payload, "upload"),
            [_document(item, "pending") for item in payload.pending],
            previous_id=payload.documentId if payload.nextVersion else None,
            target_id=payload.targetId,
        )
    except Exception as exc:
        logger.error("Comparison of %s failed: %s", payload.documentId, exc, exc_info=True)
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Không so sánh được với kho tri thức.") from exc
    logger.info("Compared %s: %s in %.1f s", payload.documentId, result["verdict"], time.perf_counter() - started)
    return result
