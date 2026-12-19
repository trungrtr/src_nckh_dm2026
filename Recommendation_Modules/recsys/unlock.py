"""unlock.py — B4b: Giá trị mở khóa U_t(c) (mục 7.3).

U_t(c) = γ · Σ_{y ∈ Top_m Y(c)} gain(y | K+ ∪ {c})

Y(c) = {y : y là hậu duệ trực tiếp của c trong DAG tiên quyết,
            y chưa học, thuộc CTĐT, mở ở kỳ τ+1,
            sau khi thêm c thì Φ_y được thỏa (các lá khác đã thỏa)}

Xấp xỉ có chủ đích: U_t(c) tính độc lập từng môn,
không xét việc chọn cùng lúc nhiều môn mở khóa cho nhau.
"""
from __future__ import annotations

from typing import Dict, Optional, Set

from .contracts import StudentState
from .demand import DemandComputer
from .snapshot import KGSnapshot


class UnlockComputer:
    """B4b: tính U_t(c) cho từng môn trong eligible set."""

    def __init__(
        self,
        snap: KGSnapshot,
        demand: DemandComputer,
        cfg: dict,
    ) -> None:
        self.snap = snap
        self.demand = demand
        self.gamma: float = float(cfg.get("gamma", 0.5))
        self.top_m: int = int(cfg.get("top_m", 3))
        self.beta: float = float(cfg.get("beta", 0.5))

    def compute_all(
        self,
        eligible: Set[str],
        blocked: Set[str],
        state: StudentState,
        career_uri: str,
        w_t: Dict[str, float],
        k_plus: Dict[str, float],
        tau: int,
    ) -> Dict[str, float]:
        """Tính U_t(c) cho toàn bộ tập eligible.

        Args:
            eligible: tập môn eligible sau B3.
            blocked:  tập môn bị chặn (tiên quyết chưa thỏa) — là ứng viên Y(c).
            state:    StudentState.
            career_uri: URI nghề mục tiêu.
            w_t:      trọng số kỹ năng nghề.
            k_plus:   nền dự phóng K+.
            tau:      kỳ hiện tại.

        Returns:
            dict: course_id → U_t(c)
        """
        snap = self.snap
        unlock: Dict[str, float] = {}

        for c in eligible:
            # Hậu duệ trực tiếp trong DAG tiên quyết (k → h: c là k, hậu duệ là h trong succ)
            # snap.prereq: h → {k} (h cần k)
            # Hậu duệ trực tiếp của c = {h : c ∈ snap.prereq[h]}
            direct_successors = _direct_successors(snap, c)

            # Y(c): lọc theo điều kiện
            cands = []
            for y in direct_successors:
                # y chưa học, thuộc CTĐT
                if y in state.done or y in state.in_progress:
                    continue
                if y not in snap.program_courses.get(state.program_id, set()):
                    continue
                # y mở ở kỳ τ+1 (proxy: suggested_semester)
                ci = snap.courses.get(y)
                if ci and ci.suggested_semester:
                    if not _offered(ci.suggested_semester, tau + 1):
                        continue
                # Sau khi thêm c thì Φ_y được thỏa
                # (giả định các tiên quyết khác đã thỏa, chỉ xét phần c thêm vào)
                done_plus_c = state.done | {c}
                ok, _ = snap.prereq_satisfied(y, done_plus_c, state.in_progress,
                                               state.earned_credits, state.gpa)
                if not ok:
                    continue

                # Tính gain(y | K+ ∪ {c})
                k_c = _update_k(k_plus, c, self.demand.a.get(c, {}))
                g_y = self.demand.gain_single(y, w_t, k_c)
                cands.append((g_y, y))

            if not cands:
                unlock[c] = 0.0
                continue

            # Top_m theo gain
            top_gains = sorted(cands, reverse=True)[: self.top_m]
            u = self.gamma * sum(g for g, _ in top_gains)
            unlock[c] = round(u, 6)

        return unlock


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _direct_successors(snap: KGSnapshot, c: str) -> Set[str]:
    """Môn có c trong tập tiên quyết trực tiếp."""
    result: Set[str] = set()
    for h, ks in snap.prereq.items():
        if c in ks:
            result.add(h)
    return result


def _update_k(k_plus: Dict[str, float], c: str, a_c: Dict[str, float]) -> Dict[str, float]:
    """K mới sau khi thêm môn c (noisy-OR một bước, ρ=1)."""
    k_new = dict(k_plus)
    for s, v in a_c.items():
        prev = k_new.get(s, 0.0)
        k_new[s] = 1.0 - (1.0 - prev) * (1.0 - v)
    return k_new


def _offered(suggested_sem: int, tau: int) -> bool:
    if suggested_sem is None:
        return True
    return (suggested_sem % 2) == (tau % 2)
