"""S2 — Sinh ứng viên và lọc nhiễu (Mục 5.5).

    pool    = môn CTĐT − đã đạt − đang học − (môn TUONG_DUONG với môn đã đạt/đang học)
    rel(j)  = Σ_s w_c(s)·a_j(s) / Σ_s w_c(s)
    keep(j) = rel(j) ≥ ε                                       (filter_mode = "rule+kg")
              hoặc  mọi môn không bị lớp quy tắc loại          (filter_mode = "rule_only")

Lớp quy tắc:
  * hard  — chính trị, thể chất, quốc phòng, ngoại ngữ, ... : không bao giờ là môn mục tiêu.
  * soft  — nhóm đại cương được cấu hình: chỉ giữ khi rel(j) ≥ soft_epsilon (prior).
Môn tiên quyết được miễn lọc: tầng rerank kéo chúng vào với vai trò `prerequisite`.
Bộ lọc tính một lần cho mỗi (sinh viên, nghề) và dùng chung mọi Scorer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Set

from .kg_client import KGSnapshot
from .state import StudentState


@dataclass
class CandidateSet:
    pool: Set[str] = field(default_factory=set)
    targets: Set[str] = field(default_factory=set)
    rel: Dict[str, float] = field(default_factory=dict)
    hard_excluded: Set[str] = field(default_factory=set)
    unscored: List[str] = field(default_factory=list)
    excluded: List[dict] = field(default_factory=list)
    retake: Set[str] = field(default_factory=set)

    @property
    def recall_pool_size(self) -> int:
        return len(self.targets)


class CandidateGenerator:
    def __init__(self, snap: KGSnapshot, config: dict, filter_config: dict):
        self.snap = snap
        self.cfg = config
        fc = filter_config or {}
        self.hard_prefixes = tuple(fc.get("hard_excluded_course_prefixes", fc.get("excluded_course_prefixes", [])))
        self.hard_ids = set(fc.get("hard_excluded_course_ids", fc.get("excluded_course_ids", [])))
        self.hard_groups = list(fc.get("hard_excluded_groups", fc.get("excluded_groups", [])))
        self.soft_groups = list(fc.get("soft_excluded_groups", []))
        self.soft_eps = float(fc.get("soft_epsilon", 0.05))
        self.a = snap.course_skill_weights(config["edge_type_weights"])

    # ------------------------------------------------------------------
    def rule_class(self, course: str) -> str:
        """'hard' | 'soft' | '' theo lớp quy tắc."""
        if course in self.hard_ids or course.startswith(self.hard_prefixes):
            return "hard"
        groups = self.snap.course_groups.get(course, [])
        if any(h in g for g in groups for h in self.hard_groups):
            return "hard"
        if any(s in g for g in groups for s in self.soft_groups):
            return "soft"
        return ""

    def relevance(self, course: str, w_c: Dict[str, float]) -> float:
        tot = sum(w_c.values())
        if tot <= 0:
            return 0.0
        a_j = self.a.get(course, {})
        return sum(w * a_j.get(s, 0.0) for s, w in w_c.items()) / tot

    def career_weights(self, career: str) -> Dict[str, float]:
        return self.snap.career_skill_weights(
            career, self.cfg["career_level_weights"],
            use_idf=self.cfg.get("use_idf", False),
            use_skill_type_factor=self.cfg.get("use_skill_type_factor", False))

    # ------------------------------------------------------------------
    def generate(self, state: StudentState, career: str) -> CandidateSet:
        snap = self.snap
        eps = float(self.cfg.get("epsilon", 0.02))
        mode = self.cfg.get("filter_mode", "rule+kg")
        w_c = self.career_weights(career)
        cs = CandidateSet(retake=set(state.failed))

        taken = state.taken
        equiv_taken = set().union(*(snap.equivalent.get(c, set()) for c in taken)) if taken else set()
        program = snap.program_courses.get(state.program_id, set())

        for c in sorted(program):
            if c in state.completed:
                cs.excluded.append({"course_id": c, "reason": "completed"})
                continue
            if c in state.in_progress:
                cs.excluded.append({"course_id": c, "reason": "in_progress"})
                continue
            if c in equiv_taken:
                cs.excluded.append({"course_id": c, "reason": "equivalent"})
                continue
            cs.pool.add(c)

        for c in sorted(cs.pool):
            r = self.relevance(c, w_c)
            cs.rel[c] = round(r, 6)
            rule = self.rule_class(c)
            if rule == "hard":
                cs.hard_excluded.add(c)
                cs.excluded.append({"course_id": c, "reason": "rule"})
                continue
            if not self.a.get(c):
                cs.unscored.append(c)
                cs.excluded.append({"course_id": c, "reason": "no_skill_edges"})
                continue
            if mode == "rule_only":
                if rule == "soft":
                    cs.excluded.append({"course_id": c, "reason": "rule"})
                    continue
                cs.targets.add(c)
                continue
            threshold = self.soft_eps if rule == "soft" else eps
            if r >= threshold:
                cs.targets.add(c)
            else:
                cs.excluded.append({"course_id": c, "reason": "low_relevance"})
        return cs
