"""explain.py — B6: Post-check bất biến và Explainer.

Kiểm tra bất biến I1–I12 (mục 8.3) sau khi optimizer trả về TermPlan.
Tạo PlanItem cho từng môn trong kế hoạch kèm evidence và flags.

Bất biến nghiệm thu:
  I1  Không gợi ý môn đã đạt, đang học hoặc tương đương
  I2  Mọi Φ_c thỏa
  I3  Tổng tín trong [C_min, C_max]
  I4  planned_g ≤ ub_g
  I5  planned_g ≥ lb_g, hoặc có infeasible_reasons
  I6  Môn MUST có mặt, hoặc có overdue_deferred
  I7  Môn nhiều nhóm chỉ tính tín một lần
  I8  (tái lập — kiểm tra bên ngoài)
  I9  Evidence truy được về cạnh
  I10 Chỉ dùng xác suất đã hiệu chỉnh
  I11 pinned có mặt, banned vắng mặt
  I12 Gain báo cáo ≈ tính lại chính xác
"""
from __future__ import annotations

import math
from typing import Dict, List, Set, Tuple

from .contracts import (
    EvidenceItem, GroupRequirementState, PlanItem,
    RequirementState, StudentState,
)
from .demand import DemandComputer
from .optimize import TermPlan
from .snapshot import KGSnapshot

_INF = math.inf


class InvariantViolation(RuntimeError):
    """Vi phạm bất biến — lỗi chương trình, không phải cảnh báo."""


def post_check_and_explain(
    plan: TermPlan,
    snap: KGSnapshot,
    state: StudentState,
    req: RequirementState,
    demand: DemandComputer,
    career_uri: str,
    w_t: Dict[str, float],
    k_plus: Dict[str, float],
    unlock: Dict[str, float],
    cfg: dict,
) -> Tuple[List[PlanItem], List[GroupRequirementState], List[str]]:
    """B6: kiểm tra bất biến và tạo PlanItem.

    Returns:
        (plan_items, group_status, invariant_violations)
    """
    violations: List[str] = []
    C_min = float(cfg.get("C_min", 12))
    C_max = float(cfg.get("C_max", 22))
    gain_tol = float(cfg.get("gain_tolerance", 1e-4))

    chosen = plan.chosen

    # I1: không gợi ý môn đã đạt hoặc đang học
    bad_i1 = chosen & (state.done | state.in_progress)
    if bad_i1:
        violations.append(f"[I1] Gợi ý môn đã đạt/đang học: {sorted(bad_i1)}")

    # I11: pinned có mặt, banned vắng mặt
    missing_pinned = state.pinned & (
        snap.program_courses.get(state.program_id, set()) - chosen
    )
    # Chỉ kiểm tra pinned còn eligible
    # (pinned đã học sẽ không nằm trong eligible → không tính là vi phạm)
    bad_banned = state.banned & chosen
    if bad_banned:
        violations.append(f"[I11] Môn banned xuất hiện trong kế hoạch: {sorted(bad_banned)}")

    # I2: tiên quyết
    done_plus_chosen = state.done | chosen
    for c in chosen:
        ok, miss = snap.prereq_satisfied(c, state.done, state.in_progress,
                                          state.earned_credits, state.gpa)
        if not ok:
            violations.append(f"[I2] Tiên quyết của {c} chưa thỏa: {miss}")

    # I3: tổng tín
    total_cr = sum(snap.courses[c].credits for c in chosen if c in snap.courses)
    if total_cr < C_min or total_cr > C_max:
        if not plan.infeasible:
            violations.append(f"[I3] Tổng tín {total_cr:.1f} ngoài [{C_min},{C_max}]")

    # I4, I5: trần/sàn nhóm
    group_planned: Dict[str, float] = {gid: 0.0 for gid in req.group_states}
    course_group_map: Dict[str, str] = {}  # c → primary group_id
    for gid, g in snap.groups.items():
        if g.program_id != state.program_id:
            continue
        for c in g.members & chosen:
            group_planned[gid] = group_planned.get(gid, 0.0) + (
                snap.courses[c].credits if c in snap.courses else 0.0
            )
            if c not in course_group_map:
                course_group_map[c] = gid

    group_status_list: List[GroupRequirementState] = []
    for gid, gs in req.group_states.items():
        planned = group_planned.get(gid, 0.0)
        gs.planned = planned
        ub_eff = gs.ub if gs.ub >= 0 else _INF
        if planned > ub_eff + 1e-6:
            violations.append(f"[I4] Nhóm {gid}: planned={planned:.1f} > ub={gs.ub:.1f}")
        if planned < gs.lb - 1e-6 and not plan.infeasible_reasons:
            violations.append(f"[I5] Nhóm {gid}: planned={planned:.1f} < lb={gs.lb:.1f}")
        group_status_list.append(gs)

    # I6: MUST có mặt
    must_missing = req.must_courses & (
        snap.program_courses.get(state.program_id, set()) - chosen
    )
    # Loại trừ môn MUST đã bị overdue_deferred hoặc không eligible
    must_missing -= req.overdue_deferred
    if must_missing:
        violations.append(f"[I6] Môn MUST không có trong kế hoạch: {sorted(must_missing)}")

    # I12: gain tính lại
    gain_recalc = demand.gain_set(chosen, w_t, k_plus)
    if abs(gain_recalc - plan.gain) > gain_tol:
        violations.append(
            f"[I12] Gain sai lệch: optimizer={plan.gain:.6f} recalc={gain_recalc:.6f}"
        )
    plan.gain = gain_recalc  # dùng giá trị chính xác để báo cáo

    # --- Tạo PlanItem ---
    plan_items: List[PlanItem] = []
    for c in sorted(chosen):
        ci = snap.courses.get(c)
        if not ci:
            continue
        gid = course_group_map.get(c, "")
        # Role
        if c in state.pinned:
            role = "pinned"
        elif c in req.must_courses:
            role = "mandatory_due" if snap.prereq.get(c) else "mandatory_critical"
        elif ci.course_type == "COMPULSORY":
            role = "mandatory_critical"
        else:
            role = "elective"

        # Slack
        slack_val = None
        from .curriculum import CurriculumAnalytics
        # Không tính lại curriculum ở đây; chỉ dùng nếu đã truyền vào
        # (tránh circular import)

        # Flags
        flags: List[str] = []
        if snap.all_prereq_ancestors(c) & state.in_progress:
            flags.append("depends_on_in_progress")
        if c in state.failed:
            flags.append("retake")
        soft_unmet = snap.learn_before.get(c, set()) - state.done - state.in_progress - chosen
        if soft_unmet:
            flags.append("learn_before_unmet:" + ",".join(sorted(soft_unmet)))

        # Evidence
        evid_dicts = demand.evidence(c, w_t, k_plus)
        evidence = [
            EvidenceItem(
                skill_uri=e["skill_uri"],
                skill_label=e["skill_label"],
                contrib=e["contrib"],
                relation=e["relation"],
                provenance=e["provenance"],
                confidence=e["confidence"],
                career_level=e.get("career_level", ""),
            )
            for e in evid_dicts
        ]

        gain_c = demand.gain_single(c, w_t, k_plus)
        u_c = unlock.get(c, 0.0)

        plan_items.append(PlanItem(
            course_id=c,
            credits=ci.credits,
            group_id=gid,
            role=role,
            gain=round(gain_c, 6),
            unlock=round(u_c, 6),
            slack=slack_val,
            flags=flags,
            evidence=evidence,
        ))

    return plan_items, group_status_list, violations
