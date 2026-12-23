"""One re-ranker per setting, chosen by name."""
from ....shared.config import Settings
from ...domain.ports import Reranker
from .coverage import CoverageReranker


def reranker(settings: Settings) -> Reranker:
    if settings.mode == "offline":
        return CoverageReranker()
    from .cross_encoder import CrossEncoderReranker        # only loaded when used, because it is large
    return CrossEncoderReranker(settings.reranker_model, CoverageReranker())
