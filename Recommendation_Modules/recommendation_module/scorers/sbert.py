"""SBERTScorer — baseline không KG (R1): cosine giữa văn bản học phần và mô tả nghề (Mục 6).

Văn bản học phần = tên + mô tả tóm tắt; văn bản nghề = tên VI + tên EN + mô tả ESCO.
Nếu không nạp được sentence-transformers / model, fallback TF-IDF ký tự (ghi cảnh báo).
"""
from __future__ import annotations

from typing import Dict, Iterable, Optional

import numpy as np

from ..kg_client import KGSnapshot
from ..state import StudentState
from .base import Scorer, cosine_matrix


class SBERTScorer(Scorer):
    name = "sbert"

    def __init__(self, snap: KGSnapshot, config: dict):
        super().__init__(snap, config)
        self.course_ids = sorted(snap.courses)
        self.career_ids = sorted(snap.careers)
        c_txt = [f"{snap.courses[c]['ten']}. {snap.courses[c]['mo_ta']}" for c in self.course_ids]
        j_txt = [f"{v['name_vi']}. {v['name_en']}. {v['description']}"
                 for v in (snap.careers[j] for j in self.career_ids)]
        model_name = (config.get("sbert") or {}).get("model", "paraphrase-multilingual-MiniLM-L12-v2")
        try:
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer(model_name)
            ce = model.encode(c_txt, batch_size=32, show_progress_bar=False)
            je = model.encode(j_txt, batch_size=32, show_progress_bar=False)
            self.backend = f"sbert:{model_name}"
        except Exception as exc:  # pragma: no cover - fallback khi thiếu model
            from sklearn.feature_extraction.text import TfidfVectorizer
            vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit(c_txt + j_txt)
            ce, je = vec.transform(c_txt).toarray(), vec.transform(j_txt).toarray()
            self.backend = "tfidf-fallback"
            self.warnings.append(f"Không nạp được SBERT ({exc}); dùng TF-IDF fallback.")
        self.ce = cosine_matrix(np.asarray(ce, dtype=np.float32), center=False)
        self.je = cosine_matrix(np.asarray(je, dtype=np.float32), center=False)
        self.c_idx = {c: i for i, c in enumerate(self.course_ids)}
        self.j_idx = {j: i for i, j in enumerate(self.career_ids)}

    def score(self, state: StudentState, career: str, courses: Iterable[str]) -> Dict[str, float]:
        zj = self.je[self.j_idx[career]]
        return {c: round(float((self.ce[self.c_idx[c]] @ zj + 1) / 2), 6)
                for c in courses if c in self.c_idx}

    def similarity(self, a: str, b: str) -> Optional[float]:
        ia, ib = self.c_idx.get(a), self.c_idx.get(b)
        if ia is None or ib is None:
            return None
        return float(self.ce[ia] @ self.ce[ib])
