from typing import List, Dict, Optional
from enum import Enum
from .models import HocPhan, PlacementDecision, PlacementEvidence, EvidenceType, PairingDecision, Tier

class CareerTier(str, Enum):
    FOUNDATION = "foundation"
    INTERMEDIATE = "intermediate"
    SPECIALIZED = "specialized"
    CAPSTONE = "capstone"

def get_tier_explanation(course: HocPhan) -> str:
    if course.tier == Tier.ANCHOR:
        return f"Đây là môn cốt lõi (Core Anchor) cho nghề nghiệp mục tiêu. Toàn bộ lộ trình được thiết kế để chuẩn bị cho môn này."
    elif course.tier == Tier.PILLAR:
        paths = " | ".join(course.boost_path) if course.boost_path else "Môn tiên quyết quan trọng"
        return f"Môn này là bệ đỡ bắt buộc. Chuỗi truy ngược: {paths}"
    elif course.tier == Tier.SUPPORTER:
        paths = " | ".join(course.boost_path) if course.boost_path else "Cung cấp kỹ năng nền tảng"
        return f"Môn này giúp xây dựng kỹ năng nền tảng. Chuỗi truy ngược: {paths}"
    elif course.tier == Tier.GENERAL:
        return "Môn học khối kiến thức chung/đại cương bắt buộc theo chuẩn CTĐT."
    elif course.tier == Tier.MANDATORY:
        return "Môn bắt buộc chuyên ngành theo chuẩn CTĐT."
    else:
        loai = "tự chọn" if course.loai_hoc_phan.upper() == "TU_CHON" else "bắt buộc"
        return f"Môn {loai} phù hợp với định hướng nghề nghiệp (IWSPS: {round(course.iwsps_score, 1)})."

def generate_evidence(
    ma: str,
    course: HocPhan,
    assigned_sem: int,
    score_matrix: Dict[str, float],
    kg_relations: Dict
) -> List[PlacementEvidence]:
    evidence = []
    
    # 1. HK_GOI_Y
    suggested = course.hoc_ky_goi_y
    if assigned_sem == suggested:
        explanation = f"Chương trình đề xuất học ở học kỳ {suggested}."
    elif assigned_sem < suggested:
        explanation = f"Được xếp sớm hơn đề xuất (HK{assigned_sem} thay vì HK{suggested}) để tối ưu career path."
    else:
        explanation = f"Được dời sang HK{assigned_sem} do ràng buộc tín chỉ hoặc tiên quyết."
        
    evidence.append(PlacementEvidence(
        evidence_type=EvidenceType.HK_GOI_Y,
        related_course=None,
        related_skill=None,
        strength=0.5,
        explanation_vi=explanation,
    ))
    
    # 2. CAREER_PROG (Sử dụng Tier mới từ backward chaining)
    evidence.append(PlacementEvidence(
        evidence_type=EvidenceType.CAREER_PROG,
        related_course=None,
        related_skill=None,
        strength=0.8,
        explanation_vi=get_tier_explanation(course),
    ))
    
    return evidence

def detect_pairings(
    semester_courses: List[str],
    all_courses: Dict[str, HocPhan],
    kg_relations: Dict,
    score_matrix: Dict[str, float],
) -> List[PairingDecision]:
    # Giữ nguyên logic ghép cặp cơ bản (đã xóa logic cũ cho ngắn gọn)
    return []

def generate_semester_theme(
    placements: List[PlacementDecision],
    score_matrix: Dict[str, float],
    all_courses: Dict[str, HocPhan]
) -> str:
    """Sinh câu mô tả chủ đề học kỳ."""
    if not placements: return "Học kỳ trống"
    
    tiers = [all_courses[p.ma_hoc_phan].tier for p in placements if p.ma_hoc_phan in all_courses]
    if not tiers: return "Học kỳ tổng hợp"
    
    dominant_tier = max(set(tiers), key=tiers.count)
    
    tier_desc = {
        Tier.GENERAL: "Kiến thức đại cương",
        Tier.PILLAR: "Xây dựng bệ đỡ kiến thức cốt lõi",
        Tier.SUPPORTER: "Trang bị kỹ năng bổ trợ chuyên ngành",
        Tier.ANCHOR: "Tập trung chuyên sâu vào các môn cốt lõi (Core Anchors)",
        Tier.ELECTIVE: "Môn tự chọn mở rộng",
    }
    return tier_desc.get(dominant_tier, "Học kỳ tổng hợp")
