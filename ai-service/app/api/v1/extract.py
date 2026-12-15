import logging
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Tuple

import pymupdf
from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.adaptive_chunker import AdaptiveChunker
from app.document_parser import extract_text_from_pdf
from app.knowledge_graph.extract import pages_to_nodes
from app.office_parser import UnsupportedDocument, parse_document, supported
from app.schemas import ExtractedChunk, ExtractedPage, ExtractResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/extract", tags=["Extract"])

MAX_PDF_BYTES = 25 * 1024 * 1024
READ_BLOCK = 1024 * 1024


def build_extract_chunks(pages: list[dict], nodes: list[dict] | None = None) -> list[ExtractedChunk]:
    chunks = AdaptiveChunker().chunk_nodes(nodes if nodes is not None else pages_to_nodes(pages))
    return [
        ExtractedChunk(
            index=index,
            pageStart=int(chunk.metadata.get("page_start", 1)),
            pageEnd=int(chunk.metadata.get("page_end", 1)),
            headingLevel=len(chunk.metadata.get("section_path") or []),
            sectionPath=list(chunk.metadata.get("section_path") or []),
            content=chunk.content,
        )
        for index, chunk in enumerate(chunks)
    ]


@contextmanager
def saved_upload(file: UploadFile) -> Iterator[Tuple[str, str]]:
    """The uploaded file on disk while it is read: (path, suffix). Removed afterwards."""
    filename = file.filename or "document.pdf"
    suffix = Path(filename).suffix.lower()
    if suffix != ".pdf" and not supported(filename):
        raise HTTPException(
            status_code=400,
            detail="Chỉ hỗ trợ PDF, DOCX, XLSX, Markdown, HTML hoặc TXT.",
        )

    fd, temp_path = tempfile.mkstemp(suffix=suffix)
    try:
        size = 0
        with os.fdopen(fd, "wb") as output:
            while True:
                block = file.file.read(READ_BLOCK)
                if not block:
                    break
                size += len(block)
                if size > MAX_PDF_BYTES:
                    raise HTTPException(status_code=413, detail="Tệp vượt quá 25 MB.")
                output.write(block)
        yield temp_path, suffix
    finally:
        try:
            os.unlink(temp_path)
        except OSError:
            pass


@router.post("", response_model=ExtractResponse)
def extract_pdf(file: UploadFile = File(...)) -> ExtractResponse:
    """Extract a document: PDF pages (OCR where there is no text layer), or the
    sections of a DOCX/XLSX/Markdown/HTML/TXT file (ADR 0006)."""
    with saved_upload(file) as (temp_path, suffix):
        if suffix != ".pdf":
            return _extract_structured(temp_path, suffix)

        try:
            with pymupdf.open(temp_path) as document:
                page_count = document.page_count
        except Exception as exc:
            logger.exception("Cannot open uploaded PDF")
            raise HTTPException(status_code=422, detail=f"Không đọc được PDF: {exc}") from exc

        if page_count < 1:
            raise HTTPException(status_code=422, detail="Tệp PDF không có trang nào.")

        try:
            pages = extract_text_from_pdf(temp_path)
        except Exception as exc:
            logger.exception("PDF text/OCR extraction failed")
            raise HTTPException(status_code=422, detail=f"Không trích xuất được PDF: {exc}") from exc

        if not pages:
            raise HTTPException(
                status_code=422,
                detail="Không trích xuất được văn bản từ PDF, kể cả OCR.",
            )

        native_pages = sum(1 for page in pages if page["source"] == "native")
        ocr_pages = len(pages) - native_pages
        logger.info(
            "Extracted %s/%s pages from PDF (%s native, %s OCR)",
            len(pages),
            page_count,
            native_pages,
            ocr_pages,
        )
        return ExtractResponse(
            pageCount=page_count,
            nativePages=native_pages,
            ocrPages=ocr_pages,
            pages=[
                ExtractedPage(page=page["page"], text=page["text"], source=page["source"], words=page.get("words", []))
                for page in pages
            ],
            chunks=build_extract_chunks(pages),
        )


def _extract_structured(path: str, suffix: str) -> ExtractResponse:
    try:
        pages, nodes = parse_document(path, suffix)
    except UnsupportedDocument as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Structured extraction failed for %s", suffix)
        raise HTTPException(status_code=422, detail="Không đọc được nội dung tệp.") from exc
    logger.info("Extracted %s part(s), %s blocks from %s", len(pages), len(nodes), suffix)
    return ExtractResponse(
        pageCount=len(pages),
        nativePages=len(pages),
        ocrPages=0,
        pages=[ExtractedPage(page=page["page"], text=page["text"], source="native") for page in pages],
        chunks=build_extract_chunks(pages, nodes),
    )
