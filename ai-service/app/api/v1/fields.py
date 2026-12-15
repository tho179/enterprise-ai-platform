"""Proposals for the upload form, read by a language model from the opening of the file (ADR 0022)."""
import logging
import time
from typing import Any, Dict, Literal

from fastapi import APIRouter, File, Form, UploadFile

from app import document_fields, llm_policy
from app.api.v1.extract import saved_upload
from app.llm_client import resolve_llm

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/suggest-fields", tags=["Upload form"])


@router.post("")
def suggest_fields(
    file: UploadFile = File(...),
    sensitivity: Literal["mat", "noi_bo", "cong_khai"] = Form(...),
) -> Dict[str, Any]:
    """The file is read and forgotten; nothing is stored. `reason` says why there is no
    proposal: no_provider (no model may read this sensitivity), no_text or failed."""
    if llm_policy.restrict(resolve_llm(), sensitivity) is None:
        return document_fields.none("no_provider")  # before OCR, which takes seconds
    started = time.perf_counter()
    with saved_upload(file) as (path, suffix):
        try:
            opening = document_fields.read_opening(path, suffix)
        except Exception as exc:  # a damaged file: the upload itself will say so
            logger.warning("Cannot read the opening of an upload: %s", exc)
            return document_fields.none("no_text")
    result = document_fields.suggest(opening, sensitivity, resolve_llm)
    logger.info("Upload form: %s by %s in %.1f s", sorted(result["fields"]) or result["reason"], result["model"],
                time.perf_counter() - started)
    return result
