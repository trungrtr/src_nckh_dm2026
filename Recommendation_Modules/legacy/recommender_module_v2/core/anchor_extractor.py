import copy
from typing import Dict, List
from .models import HocPhan, Tier

def extract_core_anchors(
    courses: Dict[str, HocPhan],
    score_matrix: Dict[str, float],
    core_anchor_count: int = 10,
    min_anchor_score: float = 65.0
) -> List[HocPhan]:
    """
    Phase A: Xác định Core Anchors dựa trên IWSPS (Course → Occupation).
    
    Dual-Scoring Pipeline:
      1. Gán IWSPS score cho TẤT CẢ courses (bao gồm BS, SL, ...)
         → Để Phase B (Embed Scorer) có baseline score cho mọi môn.
      2. Lọc anchor CANDIDATES: chỉ các môn chuyên ngành (SC, IT, ...) 
         mới đủ tư cách làm Core Anchor.
    """
    # ── BƯỚC 1: Gán IWSPS score cho TẤT CẢ courses ──────────────
    # BS (Giải tích, XSTK...) cũng nhận IWSPS score từ score_matrix.
    # Chúng không đủ tư cách làm Anchor, nhưng iwsps_score sẽ được
    # cộng với embed_support_score ở Phase B để tính final_score.
    for ma, course in courses.items():
        score = score_matrix.get(ma, 0.0)
        course.iwsps_score = score
        course.final_score = score
    
    # ── BƯỚC 2: Lọc anchor CANDIDATES ────────────────────────────
    # Chỉ môn chuyên ngành mới có thể trở thành Core Anchor.
    # BS, PE, FL, DC, LP, SL, BM, AA → LOẠI KHỎI danh sách anchor.
    ANCHOR_EXCLUDED_PREFIXES = ("PE", "FL", "SL", "DC", "LP", "BM", "BS", "AA")
    
    candidates = []
    for ma, course in courses.items():
        if ma.startswith(ANCHOR_EXCLUDED_PREFIXES):
            continue
        if course.iwsps_score >= min_anchor_score:
            candidates.append(course)
            
    # 3. Sort theo IWSPS score giảm dần
    candidates.sort(key=lambda c: c.iwsps_score, reverse=True)
    
    # 4. Lấy Top-N môn
    core_anchors = candidates[:core_anchor_count]
    
    # 5. Gán cờ is_core_anchor và tier ANCHOR
    for c in core_anchors:
        c.is_core_anchor = True
        c.tier = Tier.ANCHOR
        
    return core_anchors
