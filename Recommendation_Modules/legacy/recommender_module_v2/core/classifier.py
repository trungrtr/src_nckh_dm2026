from typing import Dict, List
from .models import HocPhan, Tier

def classify_courses(courses: List[HocPhan], score_matrix: Dict[str, float], career_threshold: float = 60.0, core_anchor_count: int = 6) -> List[HocPhan]:
    """
    Phân loại Tier và gán is_core_anchor cho các môn học trước khi đưa vào selection.
    """
    for c in courses:
        # Gán điểm IWSPS
        c.iwsps_score = score_matrix.get(c.ma_hoc_phan, 0.0)
        c.career_critical = c.iwsps_score >= career_threshold
        
        # Phân Tier
        if c.career_critical:
            c.tier = Tier.CAREER
        elif not c.tien_quyet and c.hoc_ky_goi_y <= 2:
            c.tier = Tier.FOUNDATION
        elif len(c.tien_quyet) <= 2:
            c.tier = Tier.MID
        else:
            c.tier = Tier.SUPPORT

    # Lấy Top-N môn điểm cao nhất làm Core Anchors
    # Bỏ qua các môn đại cương (PE, FL, QP, etc.)
    def is_general_course(hp: HocPhan) -> bool:
        ma = hp.ma_hoc_phan
        return ma.startswith("PE") or ma.startswith("FL") or ma.startswith("DC") or ma.startswith("LP")
    
    valid_candidates = [c for c in courses if not is_general_course(c)]
    valid_candidates.sort(key=lambda x: x.iwsps_score, reverse=True)
    
    core_anchors = valid_candidates[:core_anchor_count]
    anchor_ma_set = {c.ma_hoc_phan for c in core_anchors}
    
    for c in courses:
        if c.ma_hoc_phan in anchor_ma_set:
            c.is_core_anchor = True
            
    # Đánh dấu các môn là tiên quyết của Core Anchors
    # (Đơn giản hóa: chỉ lấy tiên quyết trực tiếp)
    anchor_prereqs = set()
    for c in core_anchors:
        for p in c.tien_quyet:
            anchor_prereqs.add(p)
            
    for c in courses:
        if c.ma_hoc_phan in anchor_prereqs:
            c.is_anchor_prereq = True
            
    return courses
