from typing import List, Dict, Any, Optional, Union
import logging
import re
import sys
import unicodedata
from functools import lru_cache
from app.config import settings

logger = logging.getLogger(__name__)


# Every combining mark, removed after NFD decomposition.
_MARKS = re.compile("[" + "".join(chr(c) for c in range(sys.maxunicode + 1) if unicodedata.combining(chr(c))) + "]+")


# One question folds the same words, windows and passages about 27,000 times
# (retriever, answer_policy); uncached that was 70% of the search time.
@lru_cache(maxsize=16384)
def fold_text(text: str) -> str:
    """
    Chuẩn hóa văn bản trước khi nhúng: bỏ dấu tiếng Việt (ổ -> o, đ -> d),
    hạ chữ thường, nén khoảng trắng. OCR tiếng Việt hay mất/nhầm dấu nên
    fold cả truy vấn lẫn tài liệu giúp độ tương đồng ổn định hơn hẳn.
    """
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFD", text)
    stripped = _MARKS.sub("", decomposed)
    stripped = stripped.replace("\u0111", "d").replace("\u0110", "D")
    return re.sub(r"\s+", " ", stripped.casefold()).strip()


def passage_text(content: str, title: Optional[str] = None, section_path: Optional[List[str]] = None,
                 contextual: Optional[bool] = None) -> str:
    """The text a chunk is embedded from, the same for Qdrant and Neo4j
    (EMBED_SECTION_CONTEXT): "<document> › <section path>\\n<text>" or the text."""
    contextual = settings.EMBED_SECTION_CONTEXT if contextual is None else contextual
    if not contextual:
        return content or ""
    # Placeholder paths say nothing about the content.
    path = [part for part in (section_path or [])
            if part and part != "Phần mở đầu" and not re.fullmatch(r"Trang \d+", str(part))]
    head = " › ".join(str(part) for part in [title, *path] if part)
    return f"{head}\n{content or ''}" if head else (content or "")


class EmbeddingService:
    """
    Module M3.1: Embedding Service
    Sử dụng mô hình SentenceTransformer đa ngôn ngữ để mã hóa văn bản thành vector.
    """
    def __init__(self, model_name: str = settings.EMBEDDING_MODEL):
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self.query_prefix = settings.EMBEDDING_QUERY_PREFIX
        self.passage_prefix = settings.EMBEDDING_PASSAGE_PREFIX
        logger.info(f"Đang tải Embedding Model: {self.model_name}")
        revision = settings.EMBEDDING_MODEL_REVISION if model_name == settings.EMBEDDING_MODEL else ""
        self.model = SentenceTransformer(self.model_name, revision=revision or None)
        if hasattr(self.model, "get_embedding_dimension"):
            self.vector_dim = self.model.get_embedding_dimension()
        else:
            self.vector_dim = self.model.get_sentence_embedding_dimension()
        logger.info(f"Đã khởi tạo Embedding Model thành công (Kích thước: {self.vector_dim} chiều)")

    def _prepare(self, text: str, prefix: str) -> str:
        # Giữ dấu: đo trên bộ nhãn (docs/engineering/evaluation/graphrag.md) cho thấy bỏ dấu
        # làm E5 mất phần lớn tín hiệu tiếng Việt. fold_text chỉ dùng khớp từ khóa.
        prepared = fold_text(text) if settings.EMBEDDING_FOLD_TEXT else " ".join(text.split())
        return f"{prefix}{prepared}" if prefix else prepared

    def embed_query(self, query: str) -> List[float]:
        """
        Nhúng 1 câu hỏi từ người dùng thành vector phục vụ tìm kiếm.
        """
        if not query or not query.strip():
            return [0.0] * self.vector_dim

        vector = self.model.encode(
            self._prepare(query, self.query_prefix),
            convert_to_numpy=True,
        )
        return vector.tolist()

    def embed_documents(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """
        Nhúng danh sách văn bản theo batch.
        """
        if not texts:
            return []

        cleaned_texts = [self._prepare(t, self.passage_prefix) for t in texts]
        vectors = self.model.encode(
            cleaned_texts,
            batch_size=batch_size,
            show_progress_bar=False,
            convert_to_numpy=True
        )
        return vectors.tolist()


    def embed_chunks(self, chunks: List[Dict[str, Any]], batch_size: int = 32) -> List[Dict[str, Any]]:
        """
        Nhúng trực tiếp danh sách chunks từ Bước M2 (05_enriched_chunks.json)
        và bổ sung trường 'vector' vào mỗi chunk.
        """
        if not chunks:
            return []

        texts = [
            passage_text(c.get("content", ""), (c.get("metadata") or {}).get("title"),
                              (c.get("metadata") or {}).get("section_path"))
            for c in chunks
        ]
        vectors = self.embed_documents(texts, batch_size=batch_size)

        embedded_chunks = []
        for chunk, vector in zip(chunks, vectors):
            new_chunk = chunk.copy()
            new_chunk["vector"] = vector
            embedded_chunks.append(new_chunk)

        return embedded_chunks


def heading_of(hit: Dict[str, Any]) -> str:
    """"<document> › <section path>" of a hit, or "" when contextual scoring is off."""
    if not settings.RERANK_SECTION_CONTEXT:
        return ""
    meta = hit.get("metadata") or {}
    return passage_text("", meta.get("title"), meta.get("section_path"), True).strip()


def with_heading(hit: Dict[str, Any], text: str) -> str:
    heading = heading_of(hit)
    return f"{heading}\n{text}" if heading else text
