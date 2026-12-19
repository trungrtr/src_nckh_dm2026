"""
Pillar 4: Zero-shot Domain Density Gate
"""
import numpy as np
import pandas as pd
import ast
import logging

logger = logging.getLogger(__name__)

from pathlib import Path
BASE_DIR = Path(__file__).resolve().parents[1]
ESCO_EMB_PATH    = str(BASE_DIR / "data" / "02_intermediate" / "embeddings" / "KyNangESCO.csv")
HOCPHAN_EMB_PATH = str(BASE_DIR / "data" / "02_intermediate" / "embeddings" / "HocPhan.csv")

DOMAIN_THRESHOLD = 0.55
TOP_K = 5


class DomainDensityGate:
    """
    Zero-shot domain filtering via Mean@K cosine similarity.

    Replaces all hardcoded keyword blacklists in default_config.yaml:
      ignored_keywords: [...] - REMOVED
      blocked_uris: [...] - RETAINED for ESCO ontology integrity only
      capstone_courses: [...] - REMOVED

    Formula:
      score(course) = mean( top_K cosine_sim(embed(course), embed(skill_i)) )
                      for skill_i in ESCO_skills, sorted descending

      is_it_relevant = score >= threshold
    """

    def __init__(self, threshold: float = DOMAIN_THRESHOLD, top_k: int = TOP_K):
        self.threshold = threshold
        self.top_k = top_k
        self._esco_embs_norm = None
        self._course_embs = {}
        self._course_info = None

    def _load(self):
        if self._esco_embs_norm is not None:
            return
        df_esco = pd.read_csv(ESCO_EMB_PATH)
        embs = np.array([ast.literal_eval(e) for e in df_esco["embedding"]])
        embs_norm = embs / (np.linalg.norm(embs, axis=1, keepdims=True) + 1e-8)
        self._esco_embs_norm = embs_norm

        df_hp = pd.read_csv(HOCPHAN_EMB_PATH)
        self._course_info = df_hp
        for _, row in df_hp.iterrows():
            if pd.notna(row.get("embedding")):
                self._course_embs[row["ma_hoc_phan"]] = np.array(
                    ast.literal_eval(row["embedding"])
                )
        logger.info(
            "DomainDensityGate: loaded %d ESCO skills, %d courses",
            len(embs), len(self._course_embs),
        )

    def score(self, course_code: str) -> float:
        """Compute domain density score for a course."""
        self._load()
        if course_code not in self._course_embs:
            return 0.0
        h = self._course_embs[course_code]
        h_norm = h / (np.linalg.norm(h) + 1e-8)
        sims = self._esco_embs_norm @ h_norm
        top_k_sims = np.sort(sims)[::-1][:self.top_k]
        return float(top_k_sims.mean())

    def is_it_relevant(self, course_code: str):
        """Return (is_relevant: bool, score: float)."""
        s = self.score(course_code)
        return s >= self.threshold, s

    def filter_courses(self, course_codes: list):
        """Split course list into (passed, rejected_with_scores)."""
        self._load()
        passed, rejected = [], []
        for code in course_codes:
            ok, sc = self.is_it_relevant(code)
            if ok:
                passed.append(code)
            else:
                rejected.append((code, round(sc, 4)))
        return passed, rejected

    def score_all(self) -> pd.DataFrame:
        """Score every course in the system."""
        self._load()
        rows = []
        for code, emb in self._course_embs.items():
            h_norm = emb / (np.linalg.norm(emb) + 1e-8)
            sims = self._esco_embs_norm @ h_norm
            top_k_sims = np.sort(sims)[::-1][:self.top_k]
            sc = float(top_k_sims.mean())
            row = self._course_info[self._course_info["ma_hoc_phan"] == code]
            ten_en = row["ten_en"].values[0] if len(row) > 0 else "?"
            rows.append({
                "ma_hoc_phan": code,
                "ten_en": ten_en,
                "domain_score": round(sc, 4),
                "is_it_relevant": sc >= self.threshold,
            })
        return pd.DataFrame(rows).sort_values("domain_score", ascending=False)


_GATE = None


def get_domain_gate() -> DomainDensityGate:
    global _GATE
    if _GATE is None:
        _GATE = DomainDensityGate()
    return _GATE
