"""The original PDF behind a KB1 citation, so the passage can be shown highlighted.

KB1 PDFs (data/documents) were loaded straight into Neo4j, not uploaded through
document-service, so no word boxes were kept for them. document-service asks
here for the file and for the words of the passage's pages (OCR where the page
is a scan), then finds and highlights the passage the same way it does for an
uploaded PDF. Only the passage's own pages are read: OCR of a 40-page scan
takes minutes, of one page a few seconds.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.document_parser import extract_text_from_pdf
from app.knowledge_graph.service import get_store
from app.schemas import ExtractedPage

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/kb-sources", tags=["KB sources"])

# A passage spans one or two pages; never OCR more than this for one citation.
MAX_PAGES = 3


def documents_root() -> Path:
    return (Path.cwd() / "data" / "documents").resolve()


class KbSource(BaseModel):
    chunkId: str
    title: str
    fileName: str
    pageStart: int
    pageEnd: int
    content: str
    pages: List[ExtractedPage]


def _passage(chunk_id: str, roles: Optional[List[str]]) -> tuple[dict, Path]:
    """The passage and its PDF, or 404: unknown, not readable by these roles, or the
    file is gone. One answer for all three, so a role learns nothing it may not read."""
    try:
        row = get_store().kb_source_chunk(chunk_id, roles)
    except Exception as exc:
        logger.warning("KB source lookup failed for %s: %s", chunk_id, exc)
        raise HTTPException(status_code=503, detail="Cơ sở tri thức đang không truy cập được.") from exc
    if not row or not row.get("source_uri"):
        raise HTTPException(status_code=404, detail="Không tìm thấy nguồn của trích dẫn này.")
    root = documents_root()
    path = (Path.cwd() / row["source_uri"]).resolve()
    if not path.is_relative_to(root) or path.suffix.lower() != ".pdf" or not path.is_file():
        logger.warning("KB source of %s is not a PDF under %s: %s", chunk_id, root, row["source_uri"])
        raise HTTPException(status_code=404, detail="Không tìm thấy nguồn của trích dẫn này.")
    return row, path


@router.get("/{chunk_id}", response_model=KbSource)
def kb_source(chunk_id: str, roles: Optional[List[str]] = Query(default=None)) -> KbSource:
    """The passage with the words (and their boxes) of the pages it spans."""
    row, path = _passage(chunk_id, roles)
    start = int(row.get("page_start") or 1)
    end = max(start, int(row.get("page_end") or start))
    wanted = set(range(start, min(end, start + MAX_PAGES - 1) + 1))
    try:
        pages = extract_text_from_pdf(str(path), only_pages=wanted)
    except Exception as exc:
        logger.exception("Reading %s for KB source %s failed", path.name, chunk_id)
        raise HTTPException(status_code=422, detail="Không đọc được tệp gốc của trích dẫn.") from exc
    return KbSource(
        chunkId=row["chunk_id"],
        title=row.get("title") or path.stem,
        fileName=path.name,
        pageStart=start,
        pageEnd=end,
        content=row.get("content") or "",
        pages=[
            ExtractedPage(page=page["page"], text=page["text"], source=page["source"], words=page.get("words", []))
            for page in pages
        ],
    )


@router.get("/{chunk_id}/file")
def kb_source_file(chunk_id: str, roles: Optional[List[str]] = Query(default=None)) -> FileResponse:
    """The original PDF of the passage."""
    _, path = _passage(chunk_id, roles)
    return FileResponse(path, media_type="application/pdf", filename=path.name)
