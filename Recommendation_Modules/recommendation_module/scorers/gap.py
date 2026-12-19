"""GapScorer — baseline chính (R3), KG không học embedding (Mục 5.6).

    C̃         = đã đạt ∪ đang học (đang học nhân hệ số ρ ∈ [0,1])
    w_c(s)    : essential = 1, optional = 0.5
    a_j(s)    = max_r β_r · conf_r(j, s)
    K_C(s)    = 1 − Π_{j ∈ C̃} (1 − ρ_j · a_j(s))          # noisy-OR
    r_c(s)    = w_c(s) · (1 − K_C(s))                       # nhu cầu còn lại
    gain(j|C) = Σ_s r_c(s) · a_j(s) / Σ_s w_c(s)            # ∈ [0, 1]

Biến thể `gap_variant = "rel_hm"`: trung bình điều hòa giữa gain chuẩn hóa và
GAP-Rel(j,c) = Σ_{s∈S_c} a_j(s) / Σ_s a_j(s) (chặn thiên vị môn dạy nhiều kỹ năng).
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Set

from ..kg_client import KGSnapshot
from ..state import StudentState
from .base import Scorer, UtilityFn


class GapScorer(Scorer):
    name = "gap"
    requires_positive_gain = True

    def __init__(self, snap: KGSnapshot, config: dict):
        super().__init__(snap, config)
        self.a = snap.course_skill_weights(config["edge_type_weights"])
        self.rho = float(config.get("rho_in_progress", 1.0))
        self.variant = config.get("gap_variant", "exact")
        self._w_cache: Dict[str, Dict[str, float]] = {}

    # ------------------------------------------------------------------ core
    def w(self, career: str) -> Dict[str, float]:
        if career not in self._w_cache:
            self._w_cache[career] = self.snap.career_skill_weights(
                career, self.cfg["career_level_weights"],
                use_idf=self.cfg.get("use_idf", False),
                use_skill_type_factor=self.cfg.get("use_skill_type_factor", False))
        return self._w_cache[career]

    def coverage(self, state: StudentState, career: str, extra: Iterable[str] = ()) -> Dict[str, float]:
        """K_C(s) trên tập kỹ năng của nghề, với C̃ ∪ extra (extra tính ρ = 1)."""
        w_c = self.w(career)
        weights = [(c, 1.0) for c in state.completed]
        weights += [(c, self.rho) for c in state.in_progress]
        weights += [(c, 1.0) for c in extra]
        miss = {s: 1.0 for s in w_c}
        for c, rho in weights:
            a_j = self.a.get(c)
            if not a_j:
                continue
            for s in w_c:
                v = a_j.get(s)
                if v:
                    miss[s] *= (1.0 - rho * v)
        return {s: 1.0 - m for s, m in miss.items()}

    def remaining(self, state: StudentState, career: str, extra: Iterable[str] = ()) -> Dict[str, float]:
        w_c = self.w(career)
        K = self.coverage(state, career, extra)
        return {s: w_c[s] * (1.0 - K[s]) for s in w_c}

    def gain(self, course: str, r_c: Dict[str, float], w_total: float) -> float:
        if w_total <= 0:
            return 0.0
        a_j = self.a.get(course, {})
        return sum(r * a_j.get(s, 0.0) for s, r in r_c.items()) / w_total

    def gap_value(self, state: StudentState, career: str, extra: Iterable[str] = ()) -> float:
        """Tỷ lệ nhu cầu nghề chưa được phủ: Σ r_c(s) / Σ w_c(s)."""
        w_total = sum(self.w(career).values())
        if w_total <= 0:
            return 0.0
        return sum(self.remaining(state, career, extra).values()) / w_total

    def gap_rel(self, course: str, career: str) -> float:
        a_j = self.a.get(course, {})
        tot = sum(a_j.values())
        if tot <= 0:
            return 0.0
        w_c = self.w(career)
        return sum(v for s, v in a_j.items() if s in w_c) / tot

    # ------------------------------------------------------------------ API
    def score(self, state: StudentState, career: str, courses: Iterable[str]) -> Dict[str, float]:
        courses = list(courses)
        w_total = sum(self.w(career).values())
        r_c = self.remaining(state, career)
        gains = {c: self.gain(c, r_c, w_total) for c in courses}
        if self.variant == "rel_hm":
            mx = max(gains.values(), default=0.0) or 1.0
            out = {}
            for c, g in gains.items():
                gn, gr = g / mx, self.gap_rel(c, career)
                out[c] = round(2 * gn * gr / (gn + gr), 6) if gn + gr > 0 else 0.0
            return out
        return {c: round(g, 6) for c, g in gains.items()}

    def utility(self, state: StudentState, career: str, base_scores: Dict[str, float]) -> UtilityFn:
        w_total = sum(self.w(career).values())
        cache: Dict[frozenset, Dict[str, float]] = {}

        def g(b: str, chosen: Set[str]) -> float:
            key = frozenset(chosen)
            if key not in cache:
                cache[key] = self.remaining(state, career, chosen)
            return self.gain(b, cache[key], w_total)

        return g

    def evidence(self, state: StudentState, career: str, course: str, extra: Iterable[str] = (),
                 top: int = 5) -> List[dict]:
        """Đóng góp từng kỹ năng: contrib(s) = r_c(s)·a_j(s) / Σ w_c, kèm loại cạnh."""
        w_total = sum(self.w(career).values()) or 1.0
        r_c = self.remaining(state, career, extra)
        a_j = self.a.get(course, {})
        items = []
        for s, r in r_c.items():
            v = a_j.get(s)
            if not v or r <= 0:
                continue
            edges = [e for e in self.snap.course_skills.get(course, []) if e.skill == s]
            best = max(edges, key=lambda e: self.cfg["edge_type_weights"].get(e.rel, 0) * e.confidence)
            items.append({
                "skill": s,
                "skill_label": self.snap.skills.get(s, {}).get("label", ""),
                "contrib": round(r * v / w_total, 6),
                "relation": best.rel,
                "edge": best.provenance,
                "confidence": round(best.confidence, 4),
                "career_level": self.snap.career_skills.get(career, {}).get(s, {}).get("level", ""),
            })
        items.sort(key=lambda x: -x["contrib"])
        return items[:top]
