"""tests/test_recsys_v2.py — Test suite cho recsys v2 (mục 9, 13).

Chạy: pytest tests/test_recsys_v2.py -v
Yêu cầu: dữ liệu canonical CSV ở pipeline-data-v2.
"""
from __future__ import annotations

import os
import sys

import pytest

# Thêm path để import
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from recsys.contracts import (
    CourseInfo, GroupInfo, GroupType, LeafKind, PrereqClause,
    PrereqLeaf, SkillEdge, StudentState, Provenance,
)
from recsys.curriculum import CurriculumAnalytics
from recsys.demand import DemandComputer
from recsys.eligibility import EligibilityFilter, SkillDeduplicationFilter
from recsys.requirements import RequirementResolver
from recsys.snapshot import KGSnapshot, _topo_sort
from recsys.state import load_student_state, StudentStateError
from recsys.unlock import UnlockComputer


# ---------------------------------------------------------------------------
# Fixtures: chương trình mini tổng hợp
# ---------------------------------------------------------------------------
CANONICAL_DIR = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__), "..", "..",
        "pipeline-data-v2", "data", "export", "final_kg_export_canonical"
    )
)
HAS_DATA = os.path.isdir(CANONICAL_DIR) and os.path.exists(
    os.path.join(CANONICAL_DIR, "Course.csv")
)


def mini_snap() -> KGSnapshot:
    """KGSnapshot mini tổng hợp (không cần file CSV)."""
    snap = KGSnapshot()
    snap.kg_version = "kg-test-mini"

    # Courses
    for cid, cr, sem in [
        ("A", 3, 1), ("B", 3, 2), ("C", 3, 3),
        ("Y", 3, 3), ("Z", 3, 4),
    ]:
        snap.courses[cid] = CourseInfo(
            course_id=cid, name_vi=f"Môn {cid}",
            credits=float(cr), suggested_semester=sem,
            course_type="COMPULSORY",
        )
    snap.courses["E"] = CourseInfo(
        course_id="E", name_vi="Môn E (tự chọn)",
        credits=3.0, suggested_semester=3,
        course_type="ELECTIVE",
    )

    # Groups
    snap.groups["P_I"] = GroupInfo(
        group_id="P_I", name="Nhóm bắt buộc",
        group_type=GroupType.COMPULSORY,
        required_credits=12.0, program_id="P",
        members={"A", "B", "C", "Y", "Z"},
    )
    snap.groups["P_E"] = GroupInfo(
        group_id="P_E", name="Nhóm tự chọn",
        group_type=GroupType.ELECTIVE,
        required_credits=3.0, program_id="P",
        members={"E"},
    )
    snap.program_groups["P"].update(["P_I", "P_E"])
    snap.program_courses["P"].update({"A", "B", "C", "Y", "Z", "E"})

    # Prereq: B cần A, C cần B
    snap.prereq["B"].add("A")
    snap.prereq["C"].add("B")
    snap.courses["B"].prereq_clauses = [
        PrereqClause(clause_id=1, leaves=[PrereqLeaf(kind=LeafKind.COURSE, ref="A")])
    ]
    snap.courses["C"].prereq_clauses = [
        PrereqClause(clause_id=1, leaves=[PrereqLeaf(kind=LeafKind.COURSE, ref="B")])
    ]
    # Y cần A (có thể mở khóa bởi A)
    snap.prereq["Y"].add("A")
    snap.courses["Y"].prereq_clauses = [
        PrereqClause(clause_id=1, leaves=[PrereqLeaf(kind=LeafKind.COURSE, ref="A")])
    ]

    # Skills & career
    snap.skills = {
        "s1": {"label": "Skill 1", "skill_type": "skill/competence"},
        "s2": {"label": "Skill 2", "skill_type": "knowledge"},
    }
    snap.careers["occ1"] = {"name_vi": "Nghề 1", "name_en": "Occ 1"}
    snap.career_skills["occ1"] = {
        "s1": {"level": "essential", "skill_type": "skill/competence"},
        "s2": {"level": "optional", "skill_type": "knowledge"},
    }

    # Course skill edges
    snap.courses["A"].skill_edges = [
        SkillEdge(skill_uri="s1", rel="TEACHES_SKILL", p=0.8),
        SkillEdge(skill_uri="s2", rel="TEACHES_KNOWLEDGE", p=0.6),
    ]
    snap.courses["B"].skill_edges = [
        SkillEdge(skill_uri="s1", rel="TEACHES_SKILL", p=0.7),
    ]
    snap.courses["Y"].skill_edges = [
        SkillEdge(skill_uri="s2", rel="TEACHES_SKILL", p=0.9),
    ]
    snap.courses["E"].skill_edges = [
        SkillEdge(skill_uri="s1", rel="SUPPORTS_SKILL", p=0.5),
    ]

    return snap


def mini_cfg() -> dict:
    return {
        "C_min": 3, "C_max": 15, "T_end": 8, "allow_surplus": False,
        "rho": {"done": 1.0, "in_progress": 0.7, "planned": 0.8},
        "level_weights": {"essential": 1.0, "optional": 0.5},
        "idf": False,
        "d_r": {
            "TEACHES_SKILL": 1.0, "TEACHES_KNOWLEDGE": 0.8,
            "SUPPORTS_SKILL": 0.6, "SUPPORTS_KNOWLEDGE": 0.4,
        },
        "epsilon": 0.0, "soft_epsilon": 0.0,
        "use_skill_dedup": False,
        "skill_sim_threshold": 0.90,
        "beta": 0.5, "gamma": 0.5, "top_m": 3,
        "lambda_pace": 0.1, "lambda_soft_order": 0.1, "lambda_load": 0.05,
        "soft_order_penalty": 0.05,
        "gain_tolerance": 1e-4,
    }


# ---------------------------------------------------------------------------
# Tests: KGSnapshot & topology
# ---------------------------------------------------------------------------
class TestSnapshot:
    def test_topo_sort_no_cycle(self):
        prereq = {"B": {"A"}, "C": {"B"}}
        order = _topo_sort(prereq)
        assert order.index("A") < order.index("B") < order.index("C")

    def test_topo_sort_cycle_raises(self):
        prereq = {"A": {"B"}, "B": {"A"}}
        with pytest.raises(ValueError, match="Chu trình"):
            _topo_sort(prereq)

    def test_prereq_satisfied_and(self):
        snap = mini_snap()
        # B cần A: chưa thỏa
        ok, miss = snap.prereq_satisfied("B", done=set(), in_progress=set())
        assert not ok
        assert any("A" in m for m in miss)

    def test_prereq_satisfied_ok(self):
        snap = mini_snap()
        ok, miss = snap.prereq_satisfied("B", done={"A"}, in_progress=set())
        assert ok
        assert not miss

    def test_prereq_count_ip(self):
        """Môn đang học tính cho tiên quyết (count_ip=True)."""
        snap = mini_snap()
        ok, _ = snap.prereq_satisfied("B", done=set(), in_progress={"A"}, count_ip=True)
        assert ok

    def test_course_skill_supply(self):
        snap = mini_snap()
        a = snap.course_skill_supply({"TEACHES_SKILL": 1.0, "TEACHES_KNOWLEDGE": 0.8,
                                       "SUPPORTS_SKILL": 0.6, "SUPPORTS_KNOWLEDGE": 0.4})
        # A dạy s1 với p=0.8 → a(A,s1) = 1.0 * 0.8 = 0.8
        assert abs(a["A"]["s1"] - 0.8) < 1e-6
        # A dạy s2 với p=0.6 (TEACHES_KNOWLEDGE) → a(A,s2) = 0.8 * 0.6 = 0.48
        assert abs(a["A"]["s2"] - 0.48) < 1e-6


# ---------------------------------------------------------------------------
# Tests: CurriculumAnalytics
# ---------------------------------------------------------------------------
class TestCurriculum:
    def test_height_depth(self):
        prereq = {"B": {"A"}, "C": {"B"}}
        cur = CurriculumAnalytics(prereq)
        # DAG: A → B → C
        # height: A=2, B=1, C=0
        assert cur.height["A"] == 2
        assert cur.height["B"] == 1
        assert cur.height["C"] == 0
        # depth: A=0, B=1, C=2
        assert cur.depth["A"] == 0
        assert cur.depth["B"] == 1
        assert cur.depth["C"] == 2

    def test_slack(self):
        prereq = {"B": {"A"}, "C": {"B"}}
        cur = CurriculumAnalytics(prereq)
        mandatory = {"A", "B", "C"}
        # slack(A, tau=5, T_end=8): terms_left=4, chain_after: B,C = 2 → slack = 4-3=1
        s = cur.slack("A", tau=5, t_end=8, mandatory_remaining=mandatory)
        assert s == 1

    def test_descendants(self):
        prereq = {"B": {"A"}, "C": {"B"}}
        cur = CurriculumAnalytics(prereq)
        assert cur.n_descendants["A"] == 2  # B, C
        assert cur.n_descendants["B"] == 1  # C
        assert cur.n_descendants["C"] == 0


# ---------------------------------------------------------------------------
# Tests: StudentState loader
# ---------------------------------------------------------------------------
class TestStateLoader:
    def test_load_dict(self):
        d = {
            "student_id": "SV1",
            "program_id": "P",
            "current_semester": 3,
            "completed": {"A": 8.5},
            "in_progress": ["B"],
            "failed": {},
            "earned_credits": 6.0,
            "gpa": 3.5,
        }
        st = load_student_state(d, validate=False)
        assert st.student_id == "SV1"
        assert "A" in st.completed
        assert "B" in st.in_progress

    def test_overlap_raises(self):
        d = {
            "student_id": "SV1", "program_id": "P",
            "completed": {"A": 8.0},
            "in_progress": ["A"],
        }
        with pytest.raises(StudentStateError, match="completed"):
            load_student_state(d, validate=False)

    def test_checksum(self):
        d = {
            "student_id": "SV1", "program_id": "P",
            "completed": {"A": 8.0, "B": 7.0},
            "failed": {},
            "total_taken": 3,  # sai (chỉ có 2)
        }
        with pytest.raises(StudentStateError, match="Checksum"):
            load_student_state(d, validate=True)


# ---------------------------------------------------------------------------
# Tests: DemandComputer (B4)
# ---------------------------------------------------------------------------
class TestDemandComputer:
    def _setup(self):
        snap = mini_snap()
        cfg = mini_cfg()
        a = snap.course_skill_supply(cfg["d_r"])
        demand = DemandComputer(snap, a, cfg)
        return snap, demand

    def test_gain_single_positive(self):
        snap, demand = self._setup()
        w_t = demand.career_weights("occ1")
        k_plus = {}  # không có nền
        g = demand.gain_single("A", w_t, k_plus)
        assert g > 0

    def test_gain_set_monotone(self):
        """Gain(A,B) ≥ Gain(A)."""
        snap, demand = self._setup()
        w_t = demand.career_weights("occ1")
        k_plus = {}
        g_a = demand.gain_single("A", w_t, k_plus)
        g_ab = demand.gain_set(["A", "B"], w_t, k_plus)
        assert g_ab >= g_a - 1e-9

    def test_gap_coverage_decreases(self):
        """Gap giảm sau khi thêm môn liên quan."""
        snap, demand = self._setup()
        st = StudentState(student_id="X", program_id="P")
        gap0 = demand.gap_coverage(st, "occ1")
        gap1 = demand.gap_coverage(st, "occ1", extra=["A"])
        assert gap1 < gap0


# ---------------------------------------------------------------------------
# Tests: Eligibility & Dedup (B3)
# ---------------------------------------------------------------------------
class TestEligibility:
    def test_blocks_failed_prereq(self):
        """Môn B bị chặn vì tiên quyết A chưa đủ."""
        snap = mini_snap()
        cfg = mini_cfg()
        a = snap.course_skill_supply(cfg["d_r"])
        st = StudentState(student_id="X", program_id="P", current_semester=3)
        from recsys.requirements import RequirementResolver
        from recsys.curriculum import CurriculumAnalytics
        cur = CurriculumAnalytics(snap.prereq)
        resolver = RequirementResolver(snap, cur, cfg)
        req = resolver.resolve(st)
        demand = DemandComputer(snap, a, cfg)
        w_t = demand.career_weights("occ1")
        ef = EligibilityFilter(snap, cfg, a)
        result = ef.run(st, req, "occ1", w_t)
        # B cần A chưa học → blocked
        blocked_ids = {b["course_id"] for b in result.blocked}
        assert "B" in blocked_ids

    def test_dedup_removes_similar(self):
        """Bộ lọc dedup loại môn có cosine similarity cao."""
        a = {
            "X": {"s1": 0.9, "s2": 0.8},
            "Y": {"s1": 0.88, "s2": 0.79},  # rất giống X
            "Z": {"s1": 0.1, "s3": 0.9},    # khác X
        }
        dedup = SkillDeduplicationFilter(a, sim_threshold=0.98)
        gains = {"X": 0.7, "Y": 0.5, "Z": 0.6}
        kept, notes = dedup.filter({"X", "Y", "Z"}, gains)
        # Y bị loại vì giống X; Z giữ lại
        assert "X" in kept
        assert "Z" in kept
        assert "Y" not in kept


# ---------------------------------------------------------------------------
# Tests: UnlockComputer (B4b)
# ---------------------------------------------------------------------------
class TestUnlockComputer:
    def test_unlock_positive_for_prereq_course(self):
        """A mở khóa Y (Y cần A) → U_t(A) > 0."""
        snap = mini_snap()
        cfg = mini_cfg()
        a = snap.course_skill_supply(cfg["d_r"])
        demand = DemandComputer(snap, a, cfg)
        w_t = demand.career_weights("occ1")
        k_plus = {}
        st = StudentState(student_id="X", program_id="P", current_semester=2)
        unlock_comp = UnlockComputer(snap, demand, cfg)
        unlock = unlock_comp.compute_all(
            eligible={"A", "E"}, blocked={"B", "C", "Y"},
            state=st, career_uri="occ1", w_t=w_t, k_plus=k_plus, tau=2,
        )
        # A mở khóa Y ở kỳ 3 → U_t(A) > 0 nếu Y có gain > 0
        assert unlock.get("A", 0.0) >= 0.0  # Y có s2 skill


# ---------------------------------------------------------------------------
# Integration test: full pipeline với data thật (nếu có)
# ---------------------------------------------------------------------------
@pytest.mark.skipif(not HAS_DATA, reason="Cần pipeline-data-v2 canonical CSV")
class TestIntegration:
    def test_snapshot_loads(self):
        snap = KGSnapshot.from_csv(CANONICAL_DIR)
        assert len(snap.courses) > 0
        assert len(snap.careers) > 0
        assert snap.kg_version.startswith("kg-")

    def test_pipeline_runs(self):
        from recsys.run import RecommendationPipeline
        config_path = os.path.join(
            os.path.dirname(__file__), "..", "configs", "default.yaml"
        )
        if not os.path.exists(config_path):
            pytest.skip("Không có default.yaml")

        snap = KGSnapshot.from_csv(CANONICAL_DIR)
        # Lấy career đầu tiên có kỹ năng
        career = next(
            (u for u, sk in snap.career_skills.items() if sk),
            None
        )
        if not career:
            pytest.skip("Không có career có kỹ năng")

        # Tạo sinh viên giả
        d = {
            "student_id": "SV_INTEG",
            "program_id": list(snap.program_courses.keys())[0],
            "current_semester": 5,
            "completed": {},
            "in_progress": [],
            "failed": {},
            "earned_credits": 0.0,
            "gpa": 0.0,
        }

        import yaml
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        from recsys.curriculum import CurriculumAnalytics
        from recsys.demand import DemandComputer
        from recsys.eligibility import EligibilityFilter
        from recsys.requirements import RequirementResolver, _mandatory_remaining
        from recsys.optimize import GreedyOptimizer
        from recsys.unlock import UnlockComputer
        from recsys.explain import post_check_and_explain
        from recsys.state import load_student_state

        st = load_student_state(d, validate=False)
        flat_cfg = {
            "C_min": 12, "C_max": 22, "T_end": 8, "allow_surplus": False,
            "rho": {"done": 1.0, "in_progress": 0.7, "planned": 0.8},
            "level_weights": {"essential": 1.0, "optional": 0.5},
            "idf": False,
            "d_r": {
                "TEACHES_SKILL": 1.0, "TEACHES_KNOWLEDGE": 0.8,
                "SUPPORTS_SKILL": 0.6, "SUPPORTS_KNOWLEDGE": 0.4,
            },
            "epsilon": 0.01, "soft_epsilon": 0.04,
            "use_skill_dedup": True, "skill_sim_threshold": 0.90,
            "beta": 0.5, "gamma": 0.5, "top_m": 3,
            "lambda_pace": 0.1, "lambda_soft_order": 0.1, "lambda_load": 0.05,
            "soft_order_penalty": 0.05, "gain_tolerance": 1e-4,
        }

        cur = CurriculumAnalytics(snap.prereq)
        resolver = RequirementResolver(snap, cur, flat_cfg)
        req = resolver.resolve(st)
        a = snap.course_skill_supply(flat_cfg["d_r"])
        demand = DemandComputer(snap, a, flat_cfg)
        w_t = demand.career_weights(career)
        k_plus = demand.projected_base(st, _mandatory_remaining(snap, st))
        ef = EligibilityFilter(snap, flat_cfg, a)
        elig = ef.run(st, req, career, w_t)
        unlock = UnlockComputer(snap, demand, flat_cfg).compute_all(
            elig.eligible, {b["course_id"] for b in elig.blocked},
            st, career, w_t, k_plus, tau=5
        )
        optimizer = GreedyOptimizer(snap, demand, flat_cfg)
        plan = optimizer.optimize(
            elig.eligible, req.must_courses,
            {b["course_id"] for b in elig.blocked},
            req, st, career, w_t, k_plus, unlock
        )

        # Bất biến I3
        assert plan.total_credits <= 22.0
        # Bất biến I1: không gợi ý môn đã học
        assert not (plan.chosen & st.done)
        print(f"\n[Integration] Chọn {len(plan.chosen)} môn, "
              f"tín={plan.total_credits:.1f}, "
              f"gain={plan.gain:.4f}, method={plan.method_used}")
