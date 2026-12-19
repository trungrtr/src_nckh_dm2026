"""optimize.py — B5: Term Optimizer (greedy + optional MILP).

Hàm mục tiêu (mục 3.3):
    max  Gain(x) + β·Σ_c U_t(c)·x_c
         - λ_pace·Pace(x) - λ_soft_order·SoftOrder(x) - λ_load·Load(x)

Greedy (fallback & baseline, mục 7.5):
    Mỗi bước thêm môn có giá trị biên lớn nhất thỏa ràng buộc H1,H3,H5,H6,H9,H12.
    Sau khi greedy xong, repair_lower_bounds thêm môn từ nhóm thiếu sàn.

MILP (scipy.optimize.milp / HiGHS, mục 7.4):
    Tuyến tính hóa gain bằng tangent điểm gãy.
    Fallback sang greedy nếu MILP timeout.

Đầu ra: TermPlan gồm danh sách môn chọn + thông tin debug.
"""
from __future__ import annotations

import math
import time
from typing import Dict, List, Optional, Set, Tuple

from .contracts import (
    GroupRequirementState, PlanItem, RequirementState, StudentState,
)
from .demand import DemandComputer
from .snapshot import KGSnapshot

INF = math.inf


# ---------------------------------------------------------------------------
# Kết quả optimizer
# ---------------------------------------------------------------------------
class TermPlan:
    def __init__(self) -> None:
        self.chosen: Set[str] = set()         # mã môn được chọn
        self.method_used: str = "greedy"
        self.total_credits: float = 0.0
        self.gain: float = 0.0
        self.unlock_value: float = 0.0
        self.objective: float = 0.0
        self.solver_timeout: bool = False
        self.infeasible: bool = False
        self.infeasible_reasons: List[str] = []
        self.notes: List[str] = []


# ---------------------------------------------------------------------------
# Greedy optimizer (B5 fallback)
# ---------------------------------------------------------------------------
class GreedyOptimizer:
    """Greedy ràng buộc theo mục 7.5."""

    def __init__(
        self,
        snap: KGSnapshot,
        demand: DemandComputer,
        cfg: dict,
    ) -> None:
        self.snap = snap
        self.demand = demand
        self.C_min: float = float(cfg.get("C_min", 12))
        self.C_max: float = float(cfg.get("C_max", 22))
        self.beta: float = float(cfg.get("beta", 0.5))
        self.lambda_pace: float = float(cfg.get("lambda_pace", 0.1))
        self.lambda_soft_order: float = float(cfg.get("lambda_soft_order", 0.1))
        self.lambda_load: float = float(cfg.get("lambda_load", 0.05))
        self.soft_order_penalty: float = float(cfg.get("soft_order_penalty", 0.05))

    def optimize(
        self,
        eligible: Set[str],
        must: Set[str],
        blocked_courses: Set[str],
        req: RequirementState,
        state: StudentState,
        career_uri: str,
        w_t: Dict[str, float],
        k_plus: Dict[str, float],
        unlock: Dict[str, float],
        fallback_pool: Optional[Set[str]] = None,
    ) -> TermPlan:
        """Chạy greedy ràng buộc.

        Thuật toán:
          1. Thêm MUST trước (H8, H12 pinned).
          2. Lặp: tìm môn có eff_value lớn nhất thỏa ràng buộc H1,H5,H6,H9.
          3. repair_lower_bounds.
          4. Credit Filler nếu thiếu tín.
        """
        plan = TermPlan()
        plan.method_used = "greedy"

        snap = self.snap
        done = state.done
        ip = state.in_progress
        satisfied = done | ip

        # Trạng thái nhóm (mutable trong vòng lặp)
        group_planned: Dict[str, float] = {gid: 0.0 for gid in req.group_states}

        chosen: Set[str] = set()
        k_cur = dict(k_plus)

        # Xử lý pinned trước
        for c in sorted(state.pinned):
            if c in eligible and c not in blocked_courses:
                ok, reason = self._feasible_add(c, chosen, group_planned, req, snap, state)
                if ok:
                    self._add_course(c, chosen, group_planned, k_cur, snap, w_t)
                else:
                    plan.notes.append(f"[H12] pinned {c} không thể thêm: {reason}")

        # Thêm MUST
        for c in sorted(must - chosen):
            if c in eligible:
                ok, reason = self._feasible_add(c, chosen, group_planned, req, snap, state)
                if ok:
                    self._add_course(c, chosen, group_planned, k_cur, snap, w_t)
                elif reason:
                    plan.notes.append(f"[H8] MUST {c} bị chặn: {reason}")

        # Kiểm tra MUST còn thiếu
        for c in must:
            if c in eligible and c not in chosen:
                plan.notes.append(
                    f"[H8] MUST {c} không thêm được — có thể credit limit hoặc group conflict"
                )

        # Greedy loop
        candidate_pool = eligible - chosen - state.banned - blocked_courses
        changed = True
        while changed:
            changed = False
            best: Optional[Tuple[float, str]] = None
            for c in sorted(candidate_pool - chosen):
                ok, _ = self._feasible_add(c, chosen, group_planned, req, snap, state)
                if not ok:
                    continue
                eff = self._eff_value(c, chosen, k_cur, w_t, unlock, snap, satisfied)
                if best is None or eff > best[0]:
                    best = (eff, c)
            if best and best[0] > 0:
                _, c = best
                self._add_course(c, chosen, group_planned, k_cur, snap, w_t)
                candidate_pool.discard(c)
                changed = True

        # repair lower bounds (H7)
        for gid, gs in req.group_states.items():
            lb = gs.lb
            planned = group_planned[gid]
            if planned < lb:
                # Thử thêm môn từ nhóm
                g = snap.groups.get(gid)
                if not g:
                    continue
                for c in sorted(g.members - chosen - done - ip - state.banned):
                    if c not in eligible:
                        continue
                    ok, _ = self._feasible_add(c, chosen, group_planned, req, snap, state)
                    if ok:
                        self._add_course(c, chosen, group_planned, k_cur, snap, w_t)
                    if group_planned[gid] >= lb:
                        break
                if group_planned[gid] < lb:
                    plan.infeasible_reasons.append(
                        f"Nhóm {gid}: không thể đạt lb={lb:.1f} (đã lên kế hoạch {group_planned[gid]:.1f})"
                    )
        # Credit Filler: nếu total_cr < C_min, tiếp tục lấy môn hợp lệ để đạt [C_min, C_max]
        # Thứ tự ưu tiên: môn bắt buộc còn lại > môn có unlock cao > môn kỳ gợi ý gần nhất > gain cao
        cur_cr = sum(snap.courses[c].credits for c in chosen if c in snap.courses)
        if cur_cr < self.C_min:
            pool = set(eligible)
            if fallback_pool:
                pool |= fallback_pool
            remaining_candidates = pool - chosen - state.banned - blocked_courses

            def _filler_priority(c: str) -> tuple:
                ci = snap.courses.get(c)
                is_must = (c in must) or (ci is not None and ci.course_type == "COMPULSORY")
                u_val = unlock.get(c, 0.0)
                s_sem = ci.suggested_semester if ci and ci.suggested_semester else state.current_semester
                sem_dist = abs(s_sem - state.current_semester)
                gain_val = self.demand.gain_single(c, w_t, k_cur)
                return (-int(is_must), -u_val, sem_dist, -gain_val, c)

            ranked_filler = sorted(remaining_candidates, key=_filler_priority)
            for c in ranked_filler:
                if cur_cr >= self.C_min:
                    break
                ok, _ = self._feasible_add(c, chosen, group_planned, req, snap, state)
                if ok:
                    self._add_course(c, chosen, group_planned, k_cur, snap, w_t)
                    ci = snap.courses.get(c)
                    if ci:
                        cur_cr += ci.credits

        # Kiểm tra H5
        total_cr = sum(snap.courses[c].credits for c in chosen if c in snap.courses)
        if total_cr < self.C_min:
            plan.infeasible_reasons.append(
                f"Tổng tín chỉ {total_cr:.1f} < C_min={self.C_min:.1f}"
            )
        if total_cr > self.C_max:
            plan.infeasible_reasons.append(
                f"Tổng tín chỉ {total_cr:.1f} > C_max={self.C_max:.1f}"
            )

        plan.chosen = chosen
        plan.total_credits = total_cr
        plan.gain = self.demand.gain_set(chosen, w_t, k_plus)
        plan.unlock_value = sum(unlock.get(c, 0.0) for c in chosen)
        plan.objective = plan.gain + self.beta * plan.unlock_value
        if plan.infeasible_reasons:
            plan.infeasible = len([r for r in plan.infeasible_reasons
                                   if "không thể đạt" in r]) > 0
        return plan

    # ------------------------------------------------------------------
    def _feasible_add(
        self,
        c: str,
        chosen: Set[str],
        group_planned: Dict[str, float],
        req: RequirementState,
        snap: KGSnapshot,
        state: StudentState,
    ) -> Tuple[bool, str]:
        """Kiểm tra có thể thêm môn c không (H1,H3,H5,H6,H9,H12)."""
        ci = snap.courses.get(c)
        if not ci:
            return False, "not_in_kg"

        # H12: banned
        if c in state.banned:
            return False, "banned"

        # H5: tổng tín
        cur_cr = sum(snap.courses[x].credits for x in chosen if x in snap.courses)
        if cur_cr + ci.credits > self.C_max:
            return False, f"credit_over_max({cur_cr + ci.credits:.1f}>{self.C_max})"

        # H1: tương đương
        if snap.equivalent.get(c, set()) & chosen:
            return False, "equivalent_already_chosen"

        # H6: trần nhóm
        for gid in snap.groups:
            g = snap.groups[gid]
            if c not in g.members:
                continue
            gs = req.group_states.get(gid)
            if not gs:
                continue
            ub = gs.ub
            if ub >= 0 and (group_planned.get(gid, 0.0) + ci.credits) > ub:
                return False, f"group_ub_exceeded({gid})"

        return True, ""

    def _add_course(
        self,
        c: str,
        chosen: Set[str],
        group_planned: Dict[str, float],
        k_cur: Dict[str, float],
        snap: KGSnapshot,
        w_t: Dict[str, float],
    ) -> None:
        chosen.add(c)
        ci = snap.courses.get(c)
        if not ci:
            return
        for gid in snap.groups:
            if c in snap.groups[gid].members:
                group_planned[gid] = group_planned.get(gid, 0.0) + ci.credits
        # Cập nhật k_cur (noisy-OR)
        a_c = self.demand.a.get(c, {})
        for s, v in a_c.items():
            prev = k_cur.get(s, 0.0)
            k_cur[s] = 1.0 - (1.0 - prev) * (1.0 - v)

    def _eff_value(
        self,
        c: str,
        chosen: Set[str],
        k_cur: Dict[str, float],
        w_t: Dict[str, float],
        unlock: Dict[str, float],
        snap: KGSnapshot,
        satisfied: Set[str],
    ) -> float:
        """Giá trị biên của môn c khi đã chọn `chosen`."""
        gain_c = self.demand.gain_single(c, w_t, k_cur)
        u_c = unlock.get(c, 0.0)
        # Phạt LEARN_BEFORE chưa thỏa (S3)
        soft_unmet = snap.learn_before.get(c, set()) - satisfied - chosen
        penalty = self.soft_order_penalty * len(soft_unmet)
        # Phạt tải (S5): thêm điểm âm nếu sát C_max
        ci = snap.courses.get(c)
        cur_cr = sum(snap.courses[x].credits for x in chosen if x in snap.courses)
        load_penalty = 0.0
        if ci and cur_cr + ci.credits >= self.C_max:
            load_penalty = self.lambda_load

        return gain_c + self.beta * u_c - penalty - load_penalty


# ---------------------------------------------------------------------------
# MILP optimizer (tùy chọn)
# ---------------------------------------------------------------------------
class MILPOptimizer:
    """B5 MILP: dùng scipy.optimize.milp (HiGHS).

    Fallback sang greedy nếu import thất bại hoặc timeout.
    """

    def __init__(self, snap: KGSnapshot, demand: DemandComputer, cfg: dict) -> None:
        self.snap = snap
        self.demand = demand
        self.cfg = cfg
        self._greedy = GreedyOptimizer(snap, demand, cfg)
        self.time_limit: float = float(cfg.get("time_limit_s", 10))
        self.mip_gap: float = float(cfg.get("mip_gap", 1e-4))
        self.n_tangent: int = int(cfg.get("tangent_points", 8))

    def optimize(
        self,
        eligible: Set[str],
        must: Set[str],
        blocked_courses: Set[str],
        req: RequirementState,
        state: StudentState,
        career_uri: str,
        w_t: Dict[str, float],
        k_plus: Dict[str, float],
        unlock: Dict[str, float],
        fallback_pool: Optional[Set[str]] = None,
    ) -> TermPlan:
        try:
            return self._milp_solve(
                eligible, must, blocked_courses, req, state, career_uri, w_t, k_plus, unlock
            )
        except Exception as e:
            plan = self._greedy.optimize(
                eligible, must, blocked_courses, req, state, career_uri, w_t, k_plus, unlock, fallback_pool
            )
            plan.method_used = "greedy_fallback"
            plan.notes.append(f"[MILP] Fallback sang greedy: {e}")
            return plan

    def _milp_solve(
        self,
        eligible: Set[str],
        must: Set[str],
        blocked_courses: Set[str],
        req: RequirementState,
        state: StudentState,
        career_uri: str,
        w_t: Dict[str, float],
        k_plus: Dict[str, float],
        unlock: Dict[str, float],
    ) -> TermPlan:
        """Giải MILP tuyến tính hóa gain theo mục 7.4."""
        from scipy.optimize import milp, LinearConstraint, Bounds
        import numpy as np

        eligible_list = sorted(eligible - blocked_courses - state.banned)
        n = len(eligible_list)
        if n == 0:
            plan = TermPlan()
            plan.infeasible = True
            plan.infeasible_reasons = ["Không có môn eligible"]
            return plan

        idx = {c: i for i, c in enumerate(eligible_list)}
        skills = sorted(w_t)
        m_skills = len(skills)
        s_idx = {s: j for j, s in enumerate(skills)}

        # a(c, s) matrix
        A = np.zeros((n, m_skills))
        for i, c in enumerate(eligible_list):
            a_c = self.demand.a.get(c, {})
            for s, v in a_c.items():
                if s in s_idx:
                    A[i, s_idx[s]] = v

        w_arr = np.array([w_t[s] for s in skills])
        k_arr = np.array([k_plus.get(s, 0.0) for s in skills])
        cr_arr = np.array([self.snap.courses[c].credits if c in self.snap.courses else 0.0
                            for c in eligible_list])
        u_arr = np.array([unlock.get(c, 0.0) for c in eligible_list])

        beta = float(self.cfg.get("beta", 0.5))

        # Tuyến tính hóa noisy-OR gain bằng tangent points (mục 7.4)
        # ℓ_s = ln(1 - K+(s)) + Σ_c x_c · ln(1 - a(c,s))
        eps = 1e-9
        ln_miss0 = np.log(np.maximum(1.0 - k_arr, eps))  # (m_skills,)
        ln_a = np.log(np.maximum(1.0 - A, eps))           # (n, m_skills)

        # Breakpoints: chia đều từ ln_miss0 đến ln_miss0 + sum(ln_a)
        # Đơn giản hóa: dùng n_tangent điểm đồng đều
        n_tang = self.n_tangent
        # Variables: x_c (n), r_s (m_skills)
        n_var = n + m_skills
        c_obj = np.zeros(n_var)
        # Maximize gain = Σ_s w_s*(1-K+(s)) - Σ_s r_s + beta*Σ_c U_c*x_c
        # → minimize -(maximize)
        c_obj[n:] = w_arr  # +r_s → tối thiểu hóa (tương đương tối đa hóa gain)
        c_obj[:n] = -beta * u_arr  # -beta*U_c*x_c

        # Ràng buộc tangent: r_s ≥ w_s*exp(ℓ0)*(1 + ℓ_s - ℓ0) tại mỗi ℓ0
        constraint_rows = []
        constraint_lb = []
        constraint_ub = []

        for j, s in enumerate(skills):
            ell_min = ln_miss0[j]
            ell_max = ell_min + float(np.sum(ln_a[:, j]))
            for t in range(n_tang):
                frac = t / max(n_tang - 1, 1)
                ell0 = ell_min + frac * (ell_max - ell_min)
                exp_ell0 = math.exp(min(ell0, 700))
                slope = exp_ell0
                intercept = exp_ell0 * (1.0 - ell0)
                # r_s - slope * Σ_c ln_a[c,s] * x_c ≥ w_s * intercept
                row = np.zeros(n_var)
                row[n + j] = 1.0
                row[:n] = -slope * ln_a[:, j]
                constraint_rows.append(row)
                constraint_lb.append(w_arr[j] * intercept)
                constraint_ub.append(INF)

        # H5: C_min ≤ Σ cr_c * x_c ≤ C_max
        row_h5 = np.zeros(n_var)
        row_h5[:n] = cr_arr
        constraint_rows.append(row_h5)
        constraint_lb.append(float(self.cfg.get("C_min", 12)))
        constraint_ub.append(float(self.cfg.get("C_max", 22)))

        # H8: x_c = 1 for MUST
        for c in must:
            if c in idx:
                row = np.zeros(n_var)
                row[idx[c]] = 1.0
                constraint_rows.append(row)
                constraint_lb.append(1.0)
                constraint_ub.append(1.0)

        # H12 pinned
        for c in state.pinned:
            if c in idx:
                row = np.zeros(n_var)
                row[idx[c]] = 1.0
                constraint_rows.append(row)
                constraint_lb.append(1.0)
                constraint_ub.append(1.0)

        # H6 group upper bound
        for gid, gs in req.group_states.items():
            g = self.snap.groups.get(gid)
            if not g or gs.ub < 0:
                continue
            row = np.zeros(n_var)
            for c in g.members:
                if c in idx:
                    ci = self.snap.courses.get(c)
                    row[idx[c]] = ci.credits if ci else 0.0
            if row[:n].any():
                constraint_rows.append(row)
                constraint_lb.append(0.0)
                constraint_ub.append(gs.ub)

        if not constraint_rows:
            raise ValueError("Không có ràng buộc nào")

        A_con = np.array(constraint_rows)
        lc = LinearConstraint(A_con, constraint_lb, constraint_ub)

        integrality = np.zeros(n_var)
        integrality[:n] = 1  # x_c là binary; r_s là continuous

        bounds = Bounds(lb=np.zeros(n_var), ub=np.ones(n))
        bounds = Bounds(
            lb=np.concatenate([np.zeros(n), np.full(m_skills, -1e9)]),
            ub=np.concatenate([np.ones(n), np.full(m_skills, 1e9)]),
        )

        t0 = time.time()
        res = milp(
            c_obj,
            constraints=lc,
            integrality=integrality,
            bounds=bounds,
            options={"time_limit": self.time_limit, "mip_rel_gap": self.mip_gap},
        )
        elapsed = time.time() - t0

        plan = TermPlan()
        plan.method_used = "milp"
        plan.solver_timeout = elapsed >= self.time_limit * 0.95

        if res.success or (plan.solver_timeout and res.x is not None):
            x_opt = res.x[:n]
            plan.chosen = {eligible_list[i] for i in range(n) if x_opt[i] > 0.5}
            plan.total_credits = float(np.dot(x_opt, cr_arr))
        else:
            # Fallback
            plan.notes.append(f"[MILP] Infeasible: {res.message}")
            greedy_plan = self._greedy.optimize(
                eligible, must, blocked_courses, req, state, career_uri, w_t, k_plus, unlock
            )
            plan.chosen = greedy_plan.chosen
            plan.total_credits = greedy_plan.total_credits
            plan.method_used = "greedy_milp_fallback"

        # Tính gain chính xác (noisy-OR, mục 7.4)
        plan.gain = self.demand.gain_set(plan.chosen, w_t, k_plus)
        plan.unlock_value = sum(unlock.get(c, 0.0) for c in plan.chosen)
        plan.objective = plan.gain + float(self.cfg.get("beta", 0.5)) * plan.unlock_value

        if plan.solver_timeout:
            plan.notes.append(f"[MILP] Timeout sau {elapsed:.1f}s; trả nghiệm tốt nhất hiện có")

        return plan
