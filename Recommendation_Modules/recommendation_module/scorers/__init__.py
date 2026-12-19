"""Bộ Scorer dùng chung giao diện (Mục 5.6)."""
from .base import Scorer
from .gap import GapScorer
from .embed_cosine import EmbedScorer, EmbeddingVersionError
from .sbert import SBERTScorer

SCORERS = {
    "gap": GapScorer,
    "embed_cosine": EmbedScorer,
    "sbert": SBERTScorer,
}

__all__ = ["Scorer", "GapScorer", "EmbedScorer", "EmbeddingVersionError", "SBERTScorer", "SCORERS"]
