"""Evidence Scorer — tính EvidenceScore cho mỗi candidate.

Với mỗi candidate, tính cosine similarity giữa support_concept
và từng câu trong Description/Objectives/CLO.
Trả về câu có similarity cao nhất làm evidence text + điểm.

Công nghệ: Sentence-Transformers (cùng model embedding ở Bước 3.2).
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)


def _split_into_sentences(text: str) -> list[str]:
    """Tách text thành các câu đơn giản."""
    import re
    # Split by period, newline, or semicolon
    sentences = re.split(r"[.\n;]+", text)
    return [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]


_MODEL_CACHE: dict[str, Any] = {}


def _get_sentence_transformer(model_name: str) -> Any:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise ImportError("sentence-transformers package is required.") from exc

    if model_name not in _MODEL_CACHE:
        _MODEL_CACHE[model_name] = SentenceTransformer(model_name)
    return _MODEL_CACHE[model_name]

def compute_evidence(
    concept_origins: list[str],
    course_context: str,
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
) -> list[tuple[str, float]]:
    sentences = _split_into_sentences(course_context)
    if not sentences or not concept_origins:
        return [("", 0.0)]

    model = _get_sentence_transformer(embedding_model)

    sent_embeddings = model.encode(sentences, convert_to_numpy=True, normalize_embeddings=True)
    concept_embeddings = model.encode(concept_origins, convert_to_numpy=True, normalize_embeddings=True)

    sim_matrix = concept_embeddings @ sent_embeddings.T

    results: list[tuple[str, float]] = []
    for c_idx in range(len(concept_origins)):
        best_sent_idx = int(np.argmax(sim_matrix[c_idx]))
        best_score = float(sim_matrix[c_idx, best_sent_idx])
        results.append((sentences[best_sent_idx], best_score))

    results.sort(key=lambda x: x[1], reverse=True)
    return results


def compute_candidate_evidence(
    concept_origins: list[str],
    course_context: str,
    _model=None,
    _sent_embeddings=None,
    _sentences=None,
    _concept_embeddings: dict[str, np.ndarray] | None = None,
) -> tuple[str, float]:
    sentences = _sentences or _split_into_sentences(course_context)
    if not sentences or not concept_origins:
        return ("", 0.0)

    if _model is not None:
        model = _model
    else:
        model = _get_sentence_transformer(
            "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
        )

    if _sent_embeddings is None:
        sent_embeddings = model.encode(sentences, convert_to_numpy=True, normalize_embeddings=True)
    else:
        sent_embeddings = _sent_embeddings

    if _concept_embeddings is None:
        concept_embeddings = model.encode(
            concept_origins,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
    else:
        concept_embeddings = np.stack(
            [_concept_embeddings[concept] for concept in concept_origins]
        )
    sim_matrix = concept_embeddings @ sent_embeddings.T

    best_concept_idx = int(np.max(sim_matrix, axis=1).argmax())
    best_sent_idx = int(np.argmax(sim_matrix[best_concept_idx]))
    best_score = float(sim_matrix[best_concept_idx, best_sent_idx])

    avg_score = float(np.mean(np.max(sim_matrix, axis=1)))
    return (sentences[best_sent_idx], avg_score)
