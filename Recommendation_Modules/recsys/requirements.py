"""requirements.py — B2: Requirement Resolver.

Tính rem_g, ub_g, lb_g, MUST_τ cho từng nhóm học phần và kỳ τ.

Công thức:
    rem[g]         = max(0, R[g] - E[g] - E_ip[g])
    avail_future[g] = Σ cr[c] cho c ∈ members(g) chưa học và còn mở được sau kỳ τ
    future_cap[g]  = min(avail_future, (T_end - τ) * C_max)
    ub[g]          = rem[g]   nếu ELECTIVE (allow_surplus=false)
                   = INF      nếu COMPULSORY hoặc allow_surplus=true
    lb[g]          = max(0, rem[g] - future_cap[g])

MUST_τ (H8 — luật độ trễ):
    Môn bắt buộc còn lại c được thêm vào MUST nếu:
        slack(c, τ, T_end) ≤ 0   hoặc   suggested_semester[c] ≤ τ
    Khi slack < 0: cảnh báo `graduation_delay_unavoidable`.

Khi lb[g] > min(ub[g], C_max): cảnh báo `group_lb_unreachable`.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Set

from .contracts import (
    GroupRequirementState, RequirementState, StudentState,
)
from .curriculum import CurriculumAnalytics
from .snapshot import KGSnapshot

INF = math.inf


class RequirementResolver:
    """B2: tính trạng thái yêu cầu nhóm và tập MUST."""

    def __init__(
        self,
        snap: KGSnapshot,
        curriculum: CurriculumAnalytics,
        cfg: dict,
    ) -> None:
        self.snap = snap
        self.cur = curriculum
        self.C_min: float = float(cfg.get("C_min", 12))
        self.C_max: float = float(cfg.get("C_max", 22))
        self.T_end: int = int(cfg.get("T_end", 8))
        self.allow_surplus: bool = bool(cfg.get("allow_surplus", False))

    def resolve(self, state: StudentState) -> RequirementState:
        """Tính rem, ub, lb cho từng nhóm và MUST_τ.

        Args:
            state: StudentState đầu vào (B1).

        Returns:
            RequirementState đầy đủ.
        """
        snap = self.snap
        tau = state.current_semester
        done = state.done
        ip = state.in_progress

        req_state = RequirementState()
        warnings = req_state.warnings

        # 1. Tính tín chỉ earned/in_progress cho từng nhóm
        for gid, g in snap.groups.items():
            if g.program_id != state.program_id:
                continue
            earned = sum(
                snap.courses[c].credits
                for c in g.members
                if c in done and c in snap.courses
            )
            ip_credits = sum(
                snap.courses[c].credits
                for c in g.members
                if c in ip and c in snap.courses
            )
            rem = max(0.0, g.required_credits - earned - ip_credits)

            # Tín có thể học ở kỳ sau (condition cần)
            avail_future = sum(
                snap.courses[c].credits
                for c in g.members
                if c in snap.courses
                and c not in done and c not in ip
                and _still_takeable_after(snap.courses[c], tau, self.T_end)
            )
            future_cap = min(avail_future, max(0, self.T_end - tau) * self.C_max)

            # Trần và sàn (H6, H7)
            if g.group_type.value == "ELECTIVE" and not self.allow_surplus:
                ub = rem
            else:
                ub = INF

            lb = max(0.0, rem - future_cap)

            # Kiểm tra khả thi
            eff_ub = min(ub, self.C_max) if ub != INF else self.C_max
            if lb > eff_ub and lb > 0:
                warnings.append(
                    f"[B2-H7] Nhóm {gid}: lb={lb:.1f} > ub_eff={eff_ub:.1f} — "
                    f"không thể thỏa từ kỳ này (group_lb_unreachable)"
                )

            req_state.group_states[gid] = GroupRequirementState(
                group_id=gid,
                required=g.required_credits,
                earned=earned,
                in_progress_credits=ip_credits,
                rem=rem,
                lb=lb,
                ub=ub if ub != INF else -1.0,  # -1 = không giới hạn
            )

        # 2. MUST_τ (H8 — luật độ trễ)
        mandatory_remaining = _mandatory_remaining(snap, state)
        for c in mandatory_remaining:
            # Chỉ quan tâm môn thuộc chương trình này
            if c not in snap.courses:
                continue
            s = self.cur.slack(c, tau, self.T_end, mandatory_remaining)
            sug = snap.courses[c].suggested_semester or INF
            eligible_now = _prereq_satisfied_now(snap, c, state)

            if eligible_now and (s <= 0 or sug <= tau):
                req_state.must_courses.add(c)
            if s < 0:
                warnings.append(
                    f"[B2-H8] Môn {c}: slack={s} < 0 — "
                    f"graduation_delay_unavoidable dù bắt đầu ngay kỳ {tau}"
                )
                req_state.overdue_deferred.add(c)

        return req_state


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _mandatory_remaining(snap: KGSnapshot, state: StudentState) -> Set[str]:
    """Môn COMPULSORY thuộc chương trình, chưa đạt, chưa đang học."""
    prog_courses = snap.program_courses.get(state.program_id, set())
    return {
        cid for cid in prog_courses
        if cid in snap.courses
        and snap.courses[cid].course_type == "COMPULSORY"
        and not getattr(snap.courses[cid], "is_noise", False)
        and cid not in state.done
        and cid not in state.in_progress
    }


def _still_takeable_after(course, tau: int, t_end: int = 8) -> bool:
    """True nếu môn có thể học ở kỳ > τ."""
    return tau < t_end


def _prereq_satisfied_now(snap: KGSnapshot, course_id: str, state: StudentState) -> bool:
    """Kiểm tra tiên quyết ngay kỳ τ."""
    ok, _ = snap.prereq_satisfied(
        course_id, state.done, state.in_progress,
        state.earned_credits, state.gpa, count_ip=True
    )
    return ok
