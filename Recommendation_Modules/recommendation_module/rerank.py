"""S4 — Rerank có ràng buộc: gói tiên quyết + MMR (Mục 5.7).

    Pre(j) = bao đóng bắc cầu TIEN_QUYET chưa đạt (đang học coi là thỏa tạm), độ sâu ≤ max_depth
    lặp đến khi đủ K:
        B_j   = {j} ∪ (Pre(j) − đã chọn)
        eff_j = ( g(j) + β·Σ_{b ∈ B_j∖{j}} g(b) ) / ( 1 + β·|B_j∖{j}| )  −  phạt HOC_TRUOC
        chọn j* = argmax eff_j; thêm B_j* theo thứ tự topo (tiên quyết trước)

* K đếm cả môn tiên quyết; gói không vừa K thì bỏ qua, thử gói kế tiếp.
* TIEN_QUYET cứng; HOC_TRUOC mềm (trừ `hoc_truoc_penalty`); SONG_HANH chỉ gắn `corequisite`;
  TUONG_DUONG: không gợi ý hai môn tương đương.
* Scorer có `requires_positive_gain` (GAP) thì chỉ nhận môn mục tiêu có lợi ích biên > 0.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple

from .candidates import CandidateSet
from .kg_client import KGSnapshot
from .scorers.base import UtilityFn
from .state import StudentState


@dataclass
class RankedItem:
    course_id: str
    bundle: int
    role: str  # target | prerequisite
    unmet_prerequisites: List[str] = field(default_factory=list)
    required_for: List[str] = field(default_factory=list)
    corequisite: List[str] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    utility: float = 0.0


def rerank(snap: KGSnapshot, state: StudentState, cands: CandidateSet, base_scores: Dict[str, float],
           utility: UtilityFn, cfg: dict, requires_positive_gain: bool = False
           ) -> Tuple[List[RankedItem], List[str]]:
    K = int(cfg.get("K", 10))
    beta = float(cfg.get("bundle_beta", 0.5))
    depth = int(cfg.get("max_prereq_depth", 2))
    penalty = float(cfg.get("hoc_truoc_penalty", 0.05))
    use_rule = bool(cfg.get("use_prereq_rule", True))

    satisfied = set(state.completed) | set(state.in_progress)
    closure: Dict[str, Tuple[List[str], bool]] = {}
    for j in cands.targets:
        if use_rule:
            pre, trunc = snap.prereq_closure(j, satisfied, depth)
            closure[j] = ([p for p, _ in pre], trunc)
        else:
            closure[j] = ([], False)

    items: List[RankedItem] = []
    by_id: Dict[str, RankedItem] = {}
    chosen: Set[str] = set()
    notes: List[str] = []
    bundle = 0

    while len(items) < K:
        best = None
        for j in sorted(cands.targets - chosen):
            if snap.equivalent.get(j, set()) & chosen:
                continue
            pre_all, _ = closure[j]
            pre_new = [p for p in pre_all if p not in chosen]
            if len(items) + 1 + len(pre_new) > K:
                continue
            gj = utility(j, chosen)
            if requires_positive_gain and gj <= 1e-9:
                continue
            gp = [utility(p, chosen) for p in pre_new]
            eff = (gj + beta * sum(gp)) / (1 + beta * len(gp))
            soft_unmet = snap.hoc_truoc.get(j, set()) - satisfied - chosen - set(pre_new)
            if soft_unmet:
                eff -= penalty
            key = (eff, base_scores.get(j, 0.0), j)
            if best is None or key[:2] > best[0][:2] or (key[:2] == best[0][:2] and j < best[0][2]):
                best = (key, j, pre_new, gj, gp, soft_unmet)
        if best is None:
            break

        _, j, pre_new, gj, gp, soft_unmet = best
        bundle += 1
        for p, gpv in zip(pre_new, gp):
            it = RankedItem(p, bundle, "prerequisite", utility=round(gpv, 6))
            it.unmet_prerequisites = [q for q in snap.prereq.get(p, set()) if q not in satisfied]
            _add_flags(snap, state, it, p)
            items.append(it)
            by_id[p] = it
            chosen.add(p)
        pre_all, trunc = closure[j]
        it = RankedItem(j, bundle, "target", unmet_prerequisites=list(pre_all), utility=round(gj, 6))
        _add_flags(snap, state, it, j)
        if trunc:
            it.flags.append("prerequisite_chain_truncated")
        if soft_unmet:
            it.flags.append("hoc_truoc_chua_dat:" + ",".join(sorted(soft_unmet)))
        items.append(it)
        by_id[j] = it
        chosen.add(j)
        for p in pre_all:
            if p in by_id and j not in by_id[p].required_for:
                by_id[p].required_for.append(j)

    n_target = sum(1 for i in items if i.role == "target")
    if len(items) < K:
        notes.append(f"Chỉ có {n_target} môn mục tiêu phù hợp (≤ K={K}); không đệm môn không liên quan.")
    return items, notes


def _add_flags(snap: KGSnapshot, state: StudentState, it: RankedItem, c: str) -> None:
    if snap.all_prereq_ancestors(c) & state.in_progress:
        it.flags.append("depends_on_in_progress")
    if c in state.failed:
        it.flags.append("retake")
    it.corequisite = sorted(snap.coreq.get(c, set()))
