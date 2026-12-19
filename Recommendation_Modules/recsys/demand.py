"""demand.py — B4: Tính nhu cầu kỹ năng nghề và nền dự phóng K+.

Công thức:
    a(c, s)    = max_r  d_r · p_r(c, s)              (mục 7.1)
    K_u+(s)    = 1 - Π_{c ∈ C_u+} (1 - ρ_c · a(c, s))    (mục 7.2, noisy-OR)
    gain(c|K+) = Σ_s w_t(s) · (1 - K+(s)) · a(c, s)       (mục 7.3)

    C_u+ = done ∪ in_progress ∪ mandatory_remaining  (nền dự phóng)

ρ (rho) theo loại môn:
    done        → rho_done       (mặc định 1.0)
    in_progress → rho_in_progress (mặc định 0.7)
    planned     → rho_planned    (mặc định 0.8, cho mandatory remaining)
"""
from __future__ import annotations

from typing import Dict, Iterable, Set

from .contracts import StudentState, RequirementState
from .snapshot import KGSnapshot


class DemandComputer:
    """B4: tính w_t, a(c,s), K+, gain."""

    def __init__(
        self,
        snap: KGSnapshot,
        a: Dict[str, Dict[str, float]],
        cfg: dict,
    ) -> None:
        """
        Args:
            snap: KGSnapshot đã load.
            a:    supply matrix a(c, s) — từ snap.course_skill_supply().
            cfg:  cấu hình chứa rho, level_weights, use_idf.
        """
        self.snap = snap
        self.a = a
        self.rho_done: float = float(cfg.get("rho", {}).get("done", 1.0))
        self.rho_ip: float = float(cfg.get("rho", {}).get("in_progress", 0.7))
        self.rho_plan: float = float(cfg.get("rho", {}).get("planned", 0.8))
        self.level_weights: Dict[str, float] = cfg.get("level_weights", {
            "essential": 1.0, "optional": 0.5
        })
        self.use_idf: bool = bool(cfg.get("idf", False))

    def career_weights(self, career_uri: str) -> Dict[str, float]:
        """w_t(s): trọng số kỹ năng nghề."""
        return self.snap.career_skill_demand(
            career_uri, self.level_weights, use_idf=self.use_idf
        )

    def projected_base(
        self,
        state: StudentState,
        mandatory_remaining: Set[str],
    ) -> Dict[str, float]:
        """Tính K_u+(s): nền dự phóng noisy-OR (mục 7.2).

        C_u+ = done ∪ in_progress ∪ mandatory_remaining.
        """
        contributions: list[tuple[str, float]] = []
        for c in state.done:
            contributions.append((c, self.rho_done))
        for c in state.in_progress:
            if c not in state.done:
                contributions.append((c, self.rho_ip))
        for c in mandatory_remaining:
            if c not in state.done and c not in state.in_progress:
                contributions.append((c, self.rho_plan))

        # Tính noisy-OR: K+(s) = 1 - Π (1 - ρ_c · a(c,s))
        k_plus: Dict[str, float] = {}
        # Dùng complement product
        miss: Dict[str, float] = {}  # 1 - K+(s)
        for c, rho in contributions:
            a_c = self.a.get(c, {})
            for s, v in a_c.items():
                miss[s] = miss.get(s, 1.0) * (1.0 - rho * v)
        for s, m in miss.items():
            k_plus[s] = 1.0 - m
        return k_plus

    def gain_single(
        self,
        course_id: str,
        w_t: Dict[str, float],
        k_plus: Dict[str, float],
    ) -> float:
        """gain(c | K+) = Σ_s w_t(s) · (1 - K+(s)) · a(c, s).

        (không chuẩn hóa, đơn vị là tổng trọng số kỹ năng)
        """
        a_c = self.a.get(course_id, {})
        return sum(
            w_t.get(s, 0.0) * (1.0 - k_plus.get(s, 0.0)) * v
            for s, v in a_c.items()
        )

    def gain_set(
        self,
        courses: Iterable[str],
        w_t: Dict[str, float],
        k_plus: Dict[str, float],
    ) -> float:
        """Gain của tập S: noisy-OR trên toàn tập (mục 7.3).

        Gain(S) = Σ_s w_t(s) · (K_S(s) - K+(s))
        K_S(s)  = 1 - (1 - K+(s)) · Π_{c∈S} (1 - a(c,s))
        """
        # Tính phần complement còn lại sau khi thêm tất cả courses
        miss = {s: (1.0 - k_plus.get(s, 0.0)) for s in w_t}
        for c in courses:
            a_c = self.a.get(c, {})
            for s in w_t:
                v = a_c.get(s, 0.0)
                miss[s] *= (1.0 - v)
        return sum(w_t[s] * (1.0 - miss[s]) for s in w_t) - sum(
            w_t[s] * k_plus.get(s, 0.0) for s in w_t
        )

    def gap_coverage(
        self,
        state: StudentState,
        career_uri: str,
        extra: Iterable[str] = (),
    ) -> float:
        """Tỷ lệ kỹ năng nghề chưa được phủ: Σ r_c(s) / Σ w_t(s).

        Dùng để báo cáo gap.before / gap.after.
        """
        w_t = self.career_weights(career_uri)
        w_total = sum(w_t.values())
        if w_total <= 0:
            return 0.0
        miss: Dict[str, float] = {s: 1.0 for s in w_t}
        for c, rho in [(c, self.rho_done) for c in state.done] + \
                       [(c, self.rho_ip) for c in state.in_progress] + \
                       [(c, 1.0) for c in extra]:
            a_c = self.a.get(c, {})
            for s in w_t:
                v = a_c.get(s, 0.0)
                miss[s] *= (1.0 - rho * v)
        return sum(w_t[s] * miss[s] for s in w_t) / w_total

    def evidence(
        self,
        course_id: str,
        w_t: Dict[str, float],
        k_plus: Dict[str, float],
        top: int = 5,
    ) -> list:
        """Phân rã đóng góp theo từng kỹ năng (mục 8.1)."""
        a_c = self.a.get(course_id, {})
        items = []
        for s, v in a_c.items():
            w = w_t.get(s, 0.0)
            if w <= 0 or v <= 0:
                continue
            contrib = w * (1.0 - k_plus.get(s, 0.0)) * v
            # Tìm cạnh tốt nhất
            best_edge = None
            best_p = -1.0
            ci = self.snap.courses.get(course_id)
            if ci:
                for e in ci.skill_edges:
                    if e.skill_uri == s and e.p > best_p:
                        best_p = e.p
                        best_edge = e
            items.append({
                "skill_uri": s,
                "skill_label": self.snap.skills.get(s, {}).get("label", ""),
                "contrib": round(contrib, 6),
                "relation": best_edge.rel if best_edge else "",
                "provenance": best_edge.provenance.value if best_edge else "observed",
                "confidence": round(best_p, 4) if best_p >= 0 else 0.0,
                "career_level": self.snap.career_skills.get(
                    course_id, {}
                ).get(s, {}).get("level", ""),
            })
        items.sort(key=lambda x: -x["contrib"])
        return items[:top]
