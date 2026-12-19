"""Giao diện Scorer chung (Mục 5.6).

Mọi phương pháp dùng chung ứng viên (S2) và tầng rerank (S4), chỉ khác Scorer.
`score()` trả điểm phù hợp nghề trong [0, 1]. `utility()` là hàm lợi ích biên dùng ở rerank:
  * mặc định: MMR  g(b) = λ·v_b − (1−λ)·max_{k ∈ C̃ ∪ đã chọn} sim(b, k)
  * GapScorer ghi đè: gain(b | C̃ ∪ đã chọn) (dư thừa đã nằm sẵn trong gap còn lại).
"""
from __future__ import annotations

from typing import Callable, Dict, Iterable, List, Optional, Set

import numpy as np

from ..kg_client import KGSnapshot
from ..state import StudentState

UtilityFn = Callable[[str, Set[str]], float]


class Scorer:
    name: str = "base"
    #: GAP yêu cầu lợi ích biên > 0 mới được làm môn mục tiêu
    requires_positive_gain: bool = False

    def __init__(self, snap: KGSnapshot, config: dict):
        self.snap = snap
        self.cfg = config
        self.warnings: List[str] = []

    # -------------------------------------------------------------- bắt buộc
    def score(self, state: StudentState, career: str, courses: Iterable[str]) -> Dict[str, float]:
        raise NotImplementedError

    # -------------------------------------------------------------- tùy chọn
    def similarity(self, a: str, b: str) -> Optional[float]:
        """Độ tương đồng giữa hai học phần (cho MMR). None nếu không có biểu diễn."""
        return None

    def utility(self, state: StudentState, career: str, base_scores: Dict[str, float]) -> UtilityFn:
        lam = float(self.cfg.get("mmr_lambda", 0.7))
        use_mmr = bool(self.cfg.get("use_mmr", True))
        taken = state.taken

        def g(b: str, chosen: Set[str]) -> float:
            v = base_scores.get(b, 0.0)
            if not use_mmr:
                return v
            sims = [s for k in (taken | chosen) if k != b and (s := self.similarity(b, k)) is not None]
            return lam * v - (1 - lam) * (max(sims) if sims else 0.0)

        return g


def cosine_matrix(x: np.ndarray, center: bool = True, mean: Optional[np.ndarray] = None) -> np.ndarray:
    """Center (giảm anisotropy) rồi L2-normalize từng hàng."""
    if center:
        x = x - (mean if mean is not None else x.mean(axis=0, keepdims=True))
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return x / np.clip(n, 1e-12, None)
