from enum import Enum, IntEnum
from dataclasses import dataclass, field
from typing import List, Dict, Optional

# ── INPUT STRUCTURES ────────────────────────────────────────

@dataclass
class StudentProfile:
    ma_sv: str
    nghe_nghiep_muc_tieu: str
    hoc_phan_da_hoc: List[str]
    tin_chi_da_tich_luy: int
    hoc_ky_hien_tai: int
    tc_toi_da_moi_hk: int = 22

@dataclass
class NhomHocPhan:
    group_id: str
    ten_nhom_vi: str
    loai_nhom: str
    tin_chi_yeu_cau: float
    parent_group_id: str
    ma_ctdt: str

class Tier(str, Enum):
    ANCHOR    = "anchor"
    PILLAR    = "pillar"
    SUPPORTER = "supporter"
    GENERAL   = "general"
    ELECTIVE  = "elective"
    MANDATORY = "mandatory"

@dataclass
class HocPhan:
    ma_hoc_phan: str
    ten_hoc_phan: str
    so_tin_chi: float
    hoc_ky_goi_y: int
    loai_hoc_phan: str
    ma_nhom: str
    tien_quyet: List[str]
    song_hanh: List[str]
    embedding: Optional[List[float]] = None
    
    # --- Fields mới (v2.0) ---
    co_requisites: List[str] = field(default_factory=list)
    tier: Tier = Tier.ELECTIVE
    is_core_anchor: bool = False
    iwsps_score: float = 0.0
    prereq_boost: float = 0.0
    skill_boost: float = 0.0
    final_score: float = 0.0
    boost_path: List[str] = field(default_factory=list)
    ly_do: str = ""

# ── SEQUENCING & EVIDENCE MODELS ────────────────────────────

class EvidenceType(str, Enum):
    # CỨNG
    TIEN_QUYET     = "TIEN_QUYET"
    SONG_HANH      = "SONG_HANH"
    # MỀM — từ KG
    HOC_TRUOC      = "HOC_TRUOC"
    SKILL_DEP      = "SKILL_DEP"
    BO_TRO         = "BO_TRO"
    # MỀM — từ nghiệp vụ
    HK_GOI_Y       = "HK_GOI_Y"
    CAREER_PROG    = "CAREER_PROG"
    CREDIT_BALANCE = "CREDIT_BALANCE"

class CareerTier(IntEnum):
    FOUNDATION    = 1
    INTERMEDIATE  = 2
    SPECIALIZED   = 3
    CAPSTONE      = 4

@dataclass
class PlacementEvidence:
    evidence_type: EvidenceType
    related_course: Optional[str]
    related_skill:  Optional[str]
    strength: float
    explanation_vi: str

@dataclass
class PlacementDecision:
    ma_hoc_phan:        str
    ten_hoc_phan:       str
    assigned_semester:  int
    career_score:       float
    evidence:           List[PlacementEvidence] = field(default_factory=list)

    def primary_reason(self) -> str:
        if not self.evidence:
            return "Không có thông tin bổ sung."
        return max(self.evidence, key=lambda e: e.strength).explanation_vi

@dataclass
class PairingDecision:
    course_a:       str
    course_b:       str
    relation:       EvidenceType
    strength:       float
    explanation_vi: str

@dataclass
class ConstraintEdge:
    source:         str
    target:         str
    evidence_type:  EvidenceType
    strength:       float
    explanation_vi: str

# ── OUTPUT STRUCTURES (GRAPHRAG FORMAT) ─────────────────────

@dataclass
class SemesterWithContext:
    hoc_ky:          int
    placements:      List[PlacementDecision]
    pairings:        List[PairingDecision]
    semester_theme:  str
    tong_tin_chi:    int

@dataclass
class SequencingOutput:
    semester_plans: List[SemesterWithContext]

# ── LEGACY OUTPUT STRUCTURES ────────────────────────────────
@dataclass
class KnapsackItem:
    ma_hoc_phan: str
    ten_hoc_phan: str
    value: float
    weight: int
    hoc_ky_goi_y: int
    loai_hoc_phan: str
    ma_nhom: str
    tien_quyet: List[str]
    song_hanh: List[str]

@dataclass
class CoursePlan:
    ma_hoc_phan: str
    ten_hoc_phan: str
    so_tin_chi: int
    career_score: float
    ly_do_goi_y: str
    ma_nhom: str

@dataclass
class SemesterPlan:
    hoc_ky: int
    danh_sach_mon: List[CoursePlan]
    tong_tin_chi: int
    diem_trung_binh_career: float
    warnings: List[str]

@dataclass
class Roadmap:
    ma_sv: str
    nghe_nghiep_muc_tieu: str
    lo_trinh: List[SemesterWithContext]  # Updated to use new context
    tong_tin_chi_goi_y: int
    tong_tin_chi_yeu_cau: int
    coverage_score: float
    nhom_thieu_tc: List[str]
    is_valid: bool
    strategy_label: str = ""

@dataclass
class RankedRoadmap:
    roadmap: Roadmap
    rank: int
    cas_score: float
    score_detail: dict
    label: str

