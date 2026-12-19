from typing import Dict, List, Optional
from .models import (
    PlacementEvidence,
    PlacementDecision,
    PairingDecision,
    ConstraintEdge,
    EvidenceType,
    CareerTier,
    StudentProfile,
    HocPhan
)

def classify_career_tier(
    ma: str,
    course: HocPhan,
    career_score: float,
) -> tuple[CareerTier, str]:
    """
    Trả về (tier, explanation_vi) để đưa vào evidence.
    """
    ten = course.ten_hoc_phan
    is_capstone = any(
        kw in ten.lower()
        for kw in ["đồ án", "khóa luận", "thực tập", "tốt nghiệp"]
    )
    is_general = any(
        kw in ten.lower()
        for kw in ["đại cương", "giải tích", "đại số", "vật lý", "triết", "pháp luật"]
    )

    if is_capstone:
        return CareerTier.CAPSTONE, (
            f"'{ten}' là môn tổng hợp cuối chương trình — "
            f"cần hoàn thành các môn chuyên ngành trước."
        )
    if is_general or career_score < 30:
        return CareerTier.FOUNDATION, (
            f"'{ten}' là môn nền tảng (career score: {career_score:.0f}/100) — "
            f"cần học sớm để có cơ sở cho các môn chuyên ngành."
        )
    if career_score >= 65:
        return CareerTier.SPECIALIZED, (
            f"'{ten}' là môn chuyên sâu trực tiếp (career score: {career_score:.0f}/100) — "
            f"nên học sau khi đã có nền tảng vững."
        )
    return CareerTier.INTERMEDIATE, (
        f"'{ten}' là môn trung gian (career score: {career_score:.0f}/100) — "
        f"cầu nối giữa nền tảng và chuyên sâu."
    )

def collect_evidence(
    ma: str,
    assigned_sem: int,
    course: HocPhan,
    all_courses: Dict[str, HocPhan],
    constraint_edges: List[ConstraintEdge],
    score_matrix: Dict[str, float],
    earliest: Dict[str, int],
    student: StudentProfile,
) -> List[PlacementEvidence]:
    evidence = []

    # ── L1: TIEN_QUYET ──────────────────────────────────────────
    for e in constraint_edges:
        if e.target == ma and e.evidence_type == EvidenceType.TIEN_QUYET:
            evidence.append(PlacementEvidence(
                evidence_type=EvidenceType.TIEN_QUYET,
                related_course=e.source,
                related_skill=None,
                strength=1.0,
                explanation_vi=e.explanation_vi,
            ))

    # ── L2: SONG_HANH ───────────────────────────────────────────
    for sh in course.song_hanh:
        ten_sh = all_courses[sh].ten_hoc_phan if sh in all_courses else sh
        evidence.append(PlacementEvidence(
            evidence_type=EvidenceType.SONG_HANH,
            related_course=sh,
            related_skill=None,
            strength=1.0,
            explanation_vi=(
                f"'{course.ten_hoc_phan}' yêu cầu học song hành cùng "
                f"'{ten_sh}' trong cùng một học kỳ."
            ),
        ))

    # ── L3 + L4: HOC_TRUOC + SKILL_DEP ─────────────────────────
    for e in constraint_edges:
        if e.target == ma and e.evidence_type in (
            EvidenceType.HOC_TRUOC, EvidenceType.SKILL_DEP
        ):
            evidence.append(PlacementEvidence(
                evidence_type=e.evidence_type,
                related_course=e.source,
                related_skill=getattr(e, "related_skill", None),
                strength=e.strength,
                explanation_vi=e.explanation_vi,
            ))

    # ── L5: HK_GOI_Y ────────────────────────────────────────────
    suggested = course.hoc_ky_goi_y
    if assigned_sem == suggested:
        explanation = (
            f"Chương trình đào tạo đề xuất học '{course.ten_hoc_phan}' "
            f"ở học kỳ {suggested} — lộ trình này tuân thủ đúng đề xuất."
        )
    elif assigned_sem < suggested:
        explanation = (
            f"'{course.ten_hoc_phan}' được xếp sớm hơn đề xuất CTDT "
            f"(HK{assigned_sem} thay vì HK{suggested}) để tối ưu career path "
            f"theo mục tiêu nghề nghiệp."
        )
    else:
        explanation = (
            f"'{course.ten_hoc_phan}' được dời sang HK{assigned_sem} "
            f"(CTDT gợi ý HK{suggested}) do ràng buộc tín chỉ hoặc tiên quyết."
        )
    evidence.append(PlacementEvidence(
        evidence_type=EvidenceType.HK_GOI_Y,
        related_course=None,
        related_skill=None,
        strength=0.5,
        explanation_vi=explanation,
    ))

    # ── L6: CAREER_PROG ─────────────────────────────────────────
    tier, tier_explanation = classify_career_tier(
        ma, course, score_matrix.get(ma, 0.0)
    )
    evidence.append(PlacementEvidence(
        evidence_type=EvidenceType.CAREER_PROG,
        related_course=None,
        related_skill=None,
        strength=0.6,
        explanation_vi=tier_explanation,
    ))

    return evidence

def find_shared_skills(a: str, b: str, kg_relations: Dict) -> List[str]:
    skills_a = set(kg_relations.get(a, {}).get("teaches_skills", []))
    skills_b = set(kg_relations.get(b, {}).get("teaches_skills", []))
    return list(skills_a & skills_b)

def detect_pair_reason(
    a: str, b: str,
    all_courses: Dict[str, HocPhan],
    kg_relations: Dict,
    score_matrix: Dict[str, float],
) -> Optional[PairingDecision]:
    ten_a = all_courses[a].ten_hoc_phan
    ten_b = all_courses[b].ten_hoc_phan

    # ── Ưu tiên 1: SONG_HANH (cứng) ────────────────────────────
    if b in all_courses[a].song_hanh or a in all_courses[b].song_hanh:
        return PairingDecision(
            course_a=a, course_b=b,
            relation=EvidenceType.SONG_HANH,
            strength=1.0,
            explanation_vi=(
                f"'{ten_a}' và '{ten_b}' bắt buộc học cùng kỳ theo ràng buộc "
                f"song hành của chương trình đào tạo."
            )
        )

    # ── Ưu tiên 2: BO_TRO từ KG ────────────────────────────────
    if kg_relations.get((a, b)) == "BO_TRO" or kg_relations.get((b, a)) == "BO_TRO":
        return PairingDecision(
            course_a=a, course_b=b,
            relation=EvidenceType.BO_TRO,
            strength=0.85,
            explanation_vi=(
                f"'{ten_a}' và '{ten_b}' bổ trợ lẫn nhau — "
                f"học cùng kỳ giúp củng cố và tổng hợp kiến thức hiệu quả hơn."
            )
        )

    # ── Ưu tiên 3: Cùng Skill Cluster ──────────────────────────
    shared_skills = find_shared_skills(a, b, kg_relations)
    if shared_skills:
        skill_names = ", ".join(shared_skills[:2])
        return PairingDecision(
            course_a=a, course_b=b,
            relation=EvidenceType.SKILL_DEP,
            strength=0.70,
            explanation_vi=(
                f"'{ten_a}' và '{ten_b}' cùng phát triển kỹ năng '{skill_names}' — "
                f"học song song giúp thực hành đa chiều trên cùng một kỹ năng."
            )
        )

    # ── Ưu tiên 4: Cùng Career Tier ────────────────────────────
    score_a = score_matrix.get(a, 0.0)
    score_b = score_matrix.get(b, 0.0)
    tier_a, _ = classify_career_tier(a, all_courses[a], score_a)
    tier_b, _ = classify_career_tier(b, all_courses[b], score_b)

    if tier_a == tier_b:
        tier_name = {
            CareerTier.FOUNDATION:   "nền tảng",
            CareerTier.INTERMEDIATE: "trung gian",
            CareerTier.SPECIALIZED:  "chuyên sâu",
            CareerTier.CAPSTONE:     "tốt nghiệp",
        }[tier_a]
        return PairingDecision(
            course_a=a, course_b=b,
            relation=EvidenceType.CAREER_PROG,
            strength=0.50,
            explanation_vi=(
                f"'{ten_a}' và '{ten_b}' đều thuộc nhóm môn {tier_name} "
                f"trong lộ trình hướng tới nghề nghiệp mục tiêu — "
                f"xếp cùng kỳ giúp cân bằng khối lượng học tập."
            )
        )

    # Không có lý do đặc biệt → chỉ là cân bằng tín chỉ
    return PairingDecision(
        course_a=a, course_b=b,
        relation=EvidenceType.CREDIT_BALANCE,
        strength=0.20,
        explanation_vi=(
            f"'{ten_a}' và '{ten_b}' được xếp cùng kỳ để "
            f"cân bằng số lượng tín chỉ trong học kỳ này."
        )
    )

def detect_pairings(
    semester_courses: List[str],
    all_courses: Dict[str, HocPhan],
    kg_relations: Dict,
    score_matrix: Dict[str, float],
) -> List[PairingDecision]:
    pairings: List[PairingDecision] = []
    n = len(semester_courses)

    for i in range(n):
        for j in range(i + 1, n):
            a, b = semester_courses[i], semester_courses[j]
            reason = detect_pair_reason(a, b, all_courses, kg_relations, score_matrix)
            if reason:
                pairings.append(reason)

    return pairings

def generate_semester_theme(
    placements: List[PlacementDecision],
    score_matrix: Dict[str, float],
    all_courses: Dict[str, HocPhan]
) -> str:
    """Sinh câu mô tả chủ đề học kỳ cho GraphRAG."""
    if not placements:
        return "Học kỳ trống"
        
    tiers = [
        classify_career_tier(p.ma_hoc_phan, all_courses[p.ma_hoc_phan], p.career_score)[0]
        for p in placements
    ]
    dominant_tier = max(set(tiers), key=tiers.count)
    avg_score = sum(p.career_score for p in placements) / len(placements)

    tier_desc = {
        CareerTier.FOUNDATION:   "xây dựng nền tảng kiến thức đại cương và lập trình cơ bản",
        CareerTier.INTERMEDIATE: "phát triển kỹ năng chuyên ngành trung gian",
        CareerTier.SPECIALIZED:  f"tập trung chuyên sâu vào các kỹ năng cốt lõi nghề (avg score: {avg_score:.0f}/100)",
        CareerTier.CAPSTONE:     "tổng hợp toàn bộ kiến thức qua đồ án và thực tập thực tế",
    }
    return tier_desc[dominant_tier]
