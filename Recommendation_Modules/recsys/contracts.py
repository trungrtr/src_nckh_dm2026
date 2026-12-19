"""contracts.py — Pydantic contracts (v2 design, Mục 4 & 8.2).

Các kiểu dữ liệu được dùng xuyên suốt pipeline:
  * SkillEdge      : cạnh Course → Skill với provenance và p đã hiệu chỉnh
  * PrereqClause   : một lá trong biểu thức tiên quyết ANF
  * GroupInfo      : nhóm học phần (COMPULSORY / ELECTIVE / FREE)
  * StudentState   : trạng thái sinh viên B1
  * RequirementState : kết quả B2 (rem_g, lb_g, ub_g, MUST)
  * PlanItem / RecommendationOutput : hợp đồng JSON đầu ra (8.2)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Literal, Optional, Set


# ---------------------------------------------------------------------------
# Skill edge
# ---------------------------------------------------------------------------
class Provenance(str, Enum):
    verified = "verified"
    extracted = "extracted"
    predicted = "predicted"


@dataclass
class SkillEdge:
    """Cạnh Course → Skill với xác suất đã hiệu chỉnh (mục 7.1).

    Attributes:
        skill_uri: URI kỹ năng ESCO.
        rel: loại quan hệ (TEACHES_SKILL | TEACHES_KNOWLEDGE | SUPPORTS_SKILL | SUPPORTS_KNOWLEDGE).
        p: xác suất đã hiệu chỉnh ∈ [0, 1] (sau prior-correction và sigmoid).
        provenance: nguồn gốc cạnh.
    """
    skill_uri: str
    rel: str
    p: float = 1.0
    provenance: Provenance = Provenance.extracted


# ---------------------------------------------------------------------------
# Prerequisite expression (ANF: AND of OR groups)
# ---------------------------------------------------------------------------
class LeafKind(str, Enum):
    COURSE = "COURSE"
    CREDITS = "CREDITS"
    GPA = "GPA"


@dataclass
class PrereqLeaf:
    kind: LeafKind
    ref: str = ""   # mã HP nếu kind=COURSE
    value: float = 0.0  # ngưỡng nếu kind=CREDITS/GPA


@dataclass
class PrereqClause:
    """Một nhóm OR: thỏa khi ≥ 1 lá thỏa (mục 4.3)."""
    clause_id: int
    leaves: List[PrereqLeaf] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Course & Group info (snapshot)
# ---------------------------------------------------------------------------
@dataclass
class CourseInfo:
    course_id: str
    name_vi: str = ""
    name_en: str = ""
    credits: float = 0.0
    suggested_semester: Optional[int] = None
    course_type: str = "COMPULSORY"  # COMPULSORY | ELECTIVE
    is_noise: bool = False
    prereq_clauses: List[PrereqClause] = field(default_factory=list)  # ANF expression
    skill_edges: List[SkillEdge] = field(default_factory=list)


class GroupType(str, Enum):
    COMPULSORY = "COMPULSORY"
    ELECTIVE = "ELECTIVE"
    FREE = "FREE"


@dataclass
class GroupInfo:
    group_id: str
    name: str = ""
    group_type: GroupType = GroupType.COMPULSORY
    required_credits: float = 0.0
    parent_group_id: Optional[str] = None
    program_id: str = ""
    members: Set[str] = field(default_factory=set)  # course IDs


# ---------------------------------------------------------------------------
# Student state (B1)
# ---------------------------------------------------------------------------
@dataclass
class StudentState:
    """Trạng thái sinh viên sau B1 parse & checksum (mục 6.3, B1).

    Attributes:
        completed: môn đã đạt (mã → điểm hoặc None).
        in_progress: môn đang học kỳ này.
        failed: môn đã rớt (không tính là có kỹ năng).
        earned_credits: tổng tín chỉ đã tích lũy.
        gpa: GPA hiện tại.
        current_semester: kỳ hiện tại τ.
    """
    student_id: str
    program_id: str
    current_semester: int = 1
    completed: Dict[str, Optional[float]] = field(default_factory=dict)
    in_progress: Set[str] = field(default_factory=set)
    failed: Dict[str, Optional[float]] = field(default_factory=dict)
    earned_credits: float = 0.0
    gpa: float = 0.0
    # Can thiệp cố vấn (H12)
    pinned: Set[str] = field(default_factory=set)
    banned: Set[str] = field(default_factory=set)
    data_warnings: List[str] = field(default_factory=list)
    source_path: str = ""

    @property
    def done(self) -> Set[str]:
        """Môn đã đạt (dùng cho satisfied())."""
        return set(self.completed)

    @property
    def taken(self) -> Set[str]:
        return set(self.completed) | self.in_progress


# ---------------------------------------------------------------------------
# Requirement state (B2)
# ---------------------------------------------------------------------------
@dataclass
class GroupRequirementState:
    group_id: str
    required: float = 0.0
    earned: float = 0.0
    in_progress_credits: float = 0.0
    rem: float = 0.0   # tín cần thêm
    lb: float = 0.0    # sàn kỳ này
    ub: float = 0.0    # trần kỳ này (INF nếu không giới hạn)
    planned: float = 0.0  # tín đã lên kế hoạch (sau optimize)


@dataclass
class RequirementState:
    group_states: Dict[str, GroupRequirementState] = field(default_factory=dict)
    must_courses: Set[str] = field(default_factory=set)   # H8: bắt buộc kỳ này
    overdue_deferred: Set[str] = field(default_factory=set)
    warnings: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Output contracts (8.2)
# ---------------------------------------------------------------------------
@dataclass
class EvidenceItem:
    skill_uri: str
    skill_label: str = ""
    contrib: float = 0.0
    relation: str = ""
    provenance: str = "observed"
    confidence: float = 1.0
    career_level: str = ""  # essential | optional


@dataclass
class PlanItem:
    course_id: str
    credits: float = 0.0
    group_id: str = ""
    role: str = ""  # mandatory_due | mandatory_critical | elective | pinned
    gain: float = 0.0
    unlock: float = 0.0
    slack: Optional[int] = None
    flags: List[str] = field(default_factory=list)
    evidence: List[EvidenceItem] = field(default_factory=list)


@dataclass
class RecommendationOutput:
    student_id: str
    career: str
    term: int
    kg_version: str = ""
    run_id: str = ""
    method: str = "greedy"
    status: Literal["ok", "partial", "infeasible"] = "ok"
    plan: List[PlanItem] = field(default_factory=list)
    credits: Dict[str, float] = field(default_factory=dict)  # total/min/max
    group_status: List[GroupRequirementState] = field(default_factory=list)
    alternatives: List[str] = field(default_factory=list)
    blocked: List[dict] = field(default_factory=list)
    excluded: List[dict] = field(default_factory=list)
    gap: Dict[str, float] = field(default_factory=dict)  # before/after
    warnings: List[str] = field(default_factory=list)
    infeasible_reasons: List[str] = field(default_factory=list)
    advisor_conflicts: List[str] = field(default_factory=list)
