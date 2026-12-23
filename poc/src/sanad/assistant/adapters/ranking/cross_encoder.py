"""Re-ranking with a cross-encoder. It reads the question and one clause together, in Arabic or English."""
import logging
import math
from threading import Lock

from fastembed.rerank.cross_encoder import TextCrossEncoder

from ...domain.models import Chunk
from ...domain.ports import Reranker


class CrossEncoderReranker(Reranker):
    minimum = 0.15                                  # measured: right clauses score 0.19 or more, unrelated questions about 0

    def __init__(self, model: str, backup: Reranker, limit: int = 10, encoder: TextCrossEncoder | None = None):
        self.name, self.backup, self.limit, self.lock, self.encoder = model, backup, limit, Lock(), encoder

    def score(self, question: str, chunks: list[Chunk], corpus: list[Chunk]) -> list[float]:
        top = chunks[: self.limit]
        try:
            with self.lock:
                self.encoder = self.encoder or TextCrossEncoder(self.name)      # downloads once, on first use
                logits = list(self.encoder.rerank(question, [c.text for c in top]))
        except Exception:                                                       # search must keep working whatever goes wrong here
            logging.getLogger(__name__).exception("the cross-encoder failed, using the simple scorer")
            return self.backup.score(question, chunks, corpus)
        return [1 / (1 + math.exp(-x)) for x in logits] + [0.0] * (len(chunks) - len(top))
