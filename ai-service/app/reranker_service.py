import logging
import threading
from collections import OrderedDict
from typing import Any, Dict, List, Sequence, Tuple

from sentence_transformers import CrossEncoder

from app.config import settings
from app.embedding_service import with_heading

logger = logging.getLogger(__name__)

# Recent (query, passage) scores. The agent's second pass (hybrid after flat)
# re-scores mostly the same passages; a hit costs nothing instead of ~40 ms.
CACHE_SIZE = 4096
# Answer windows run from 40 to 240 tokens and a batch is padded to its longest:
# small batches score the same and take a third less time on a CPU than 32.
BATCH_SIZE = 8


def rerank_passage(hit: Dict[str, Any]) -> str:
    """What the cross-encoder reads for a hit: its heading, then the start of its text."""
    return with_heading(hit, (hit.get("content") or "")[: settings.RERANK_PASSAGE_CHARS])


class RerankerService:
    """Chấm lại cặp (câu hỏi, đoạn trích) bằng cross-encoder đa ngữ."""

    def __init__(self, model_name: str = settings.RERANKER_MODEL):
        self.model = None
        self._cache: "OrderedDict[Tuple[str, str], float]" = OrderedDict()
        self._cache_lock = threading.Lock()
        try:
            revision = settings.RERANKER_MODEL_REVISION if model_name == settings.RERANKER_MODEL else ""
            self.model = CrossEncoder(model_name, revision=revision or None)
            # Chạy thử để tokenizer/torch khởi tạo xong ngay lúc start, tránh
            # câu hỏi đầu tiên phải chờ cả chục giây.
            self.model.predict([("khởi động", "khởi động")], show_progress_bar=False)
            logger.info("Đã tải reranker: %s", model_name)
        except Exception as exc:  # thiếu mạng/model -> vẫn chạy bằng cosine
            logger.warning("Không tải được reranker (%s), dùng ngưỡng cosine.", exc)

    @property
    def enabled(self) -> bool:
        return self.model is not None

    def _predict(self, pairs: Sequence[Tuple[str, str]]) -> List[float]:
        """Scores for `pairs`; only pairs not seen recently reach the model."""
        with self._cache_lock:
            scores = [self._cache.get(pair) for pair in pairs]
            for pair, score in zip(pairs, scores):
                if score is not None:
                    self._cache.move_to_end(pair)
        missing = list(dict.fromkeys(pair for pair, score in zip(pairs, scores) if score is None))
        if missing:
            computed = dict(zip(missing, (
                float(score)
                for score in self.model.predict(missing, batch_size=BATCH_SIZE, show_progress_bar=False)
            )))
            with self._cache_lock:
                self._cache.update(computed)
                while len(self._cache) > CACHE_SIZE:
                    self._cache.popitem(last=False)
            scores = [computed[pair] if score is None else score for pair, score in zip(pairs, scores)]
        return scores

    def rerank(self, query: str, hits: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not self.enabled or not hits:
            return hits
        pairs = [(query, rerank_passage(hit)) for hit in hits]
        for hit, score in zip(hits, self._predict(pairs)):
            hit["rerank_score"] = round(score, 4)
        return sorted(hits, key=lambda hit: hit["rerank_score"], reverse=True)

    def score_pairs(self, query: str, texts: List[str]) -> List[float]:
        """Chấm từng đoạn ngắn (câu/cụm câu) thay vì cả chunk dài nhiễu OCR."""
        if not self.enabled or not texts:
            return []
        return [round(score, 4) for score in self._predict([(query, text) for text in texts])]
