"""
Backward Chainer v2.1 — Dual-Scoring Architecture

Pipeline:
  Tầng 1 (GIỮ NGUYÊN): Prerequisite Backward Traversal
    → Duyệt ngược đồ thị tiên quyết từ Core Anchors
    → Tính prereq_boost cho môn nền tảng có explicit prerequisite edge
    
  Tầng 2 (MỚI): Embed Scoring (Course → Anchor Similarity)
    → Thay thế KG traversal cũ bằng GNN embedding cosine similarity
    → Bắt được implicit links qua shared skill nodes
    → BS courses (Giải tích, XSTK...) giờ được score đúng mức
"""

from typing import Dict, List
from .models import HocPhan, Tier

# Tiền tố môn học LUÔN là GENERAL (không bao giờ nhận score)
# BS đã được BỎ KHỎI danh sách này — giờ BS được embed scorer đánh giá
ALWAYS_GENERAL_PREFIXES = ("PE", "FL", "DC", "LP")


def run_backward_chaining(
    courses: Dict[str, HocPhan],
    core_anchors: List[HocPhan],
    kg_relations: Dict = None,
    max_backward_depth: int = 3,
    decay_factor: float = 0.8
) -> None:
    """
    Truy ngược từ Core Anchors qua đồ thị tiên quyết để xây dựng mạng lưới môn bổ trợ.
    Tính prereq_boost và skill_boost.
    """
    # ── Reset boost ──────────────────────────────────────────────
    for c in courses.values():
        if not c.is_core_anchor:
            c.prereq_boost = 0.0
            c.skill_boost = 0.0
            # Chỉ PE/FL/DC/LP mới tự động GENERAL
            if c.ma_hoc_phan.startswith(ALWAYS_GENERAL_PREFIXES):
                c.tier = Tier.GENERAL
            elif c.ma_nhom and ("_I_" in c.ma_nhom or c.ma_nhom.endswith("_I")):
                # Môn trong nhóm đại cương: default GENERAL
                # Nhưng embed scorer có thể upgrade nếu cosine_sim cao
                c.tier = Tier.GENERAL
            else:
                c.tier = Tier.ELECTIVE
            c.boost_path = []
            
    # ── Tầng 1: Prerequisite Backward Traversal (GIỮ NGUYÊN) ────
    for anchor in core_anchors:
        _traverse_prereqs(
            anchor, 
            courses, 
            current_node=anchor, 
            current_depth=1, 
            base_score=anchor.iwsps_score, 
            max_depth=max_backward_depth, 
            decay=decay_factor,
            path=[anchor.ten_hoc_phan]
        )
        
    # ── Tầng 2: Embed Scoring (THAY THẾ KG traversal cũ) ────────
    # Sử dụng GNN embedding cosine similarity thay vì duyệt thủ công
    # qua kg_relations. Bắt được cả implicit links qua shared skill nodes.
    from .embed_scorer import compute_embed_support_scores
    compute_embed_support_scores(courses, core_anchors)

    # ── Tổng hợp Final Score ─────────────────────────────────────
    for c in courses.values():
        if c.is_core_anchor:
            # Core Anchor: IWSPS + boost từ các anchor khác (nếu là nền tảng cho nhau)
            c.final_score = c.iwsps_score + c.prereq_boost + c.skill_boost
            c.tier = Tier.ANCHOR
            
        elif c.ma_hoc_phan.startswith(ALWAYS_GENERAL_PREFIXES):
            # PE/FL/DC/LP: LUÔN là GENERAL, score = 0
            c.final_score = 0.0
            c.tier = Tier.GENERAL
            
        else:
            # Mọi môn khác (bao gồm BS, SC trong nhóm _I_, ...):
            # final_score = IWSPS + prereq_boost + embed_support
            c.final_score = c.iwsps_score + c.prereq_boost + c.skill_boost
            
            # Phân loại tier dựa trên nguồn boost
            if c.prereq_boost > 0:
                c.tier = Tier.PILLAR
            elif c.skill_boost > 0:
                c.tier = Tier.SUPPORTER
            elif c.loai_hoc_phan.upper() == "BAT_BUOC":
                c.tier = Tier.MANDATORY
            elif c.ma_nhom and ("_I_" in c.ma_nhom or c.ma_nhom.endswith("_I")):
                # Trong nhóm đại cương, không có boost nào → GENERAL
                c.tier = Tier.GENERAL
                c.final_score = 0.0
            else:
                c.tier = Tier.ELECTIVE
                
            # Cap final_score tại 100 cho UI
            if c.final_score > 100.0:
                c.final_score = 100.0


def _traverse_prereqs(
    anchor: HocPhan, 
    courses: Dict[str, HocPhan], 
    current_node: HocPhan, 
    current_depth: int, 
    base_score: float, 
    max_depth: int, 
    decay: float,
    path: List[str]
):
    if current_depth > max_depth:
        return
        
    for prereq_ma in current_node.tien_quyet:
        if prereq_ma in courses:
            prereq_course = courses[prereq_ma]
            
            if prereq_course.is_core_anchor or prereq_course.tier == Tier.GENERAL:
                continue
                
            boost = base_score * (decay ** current_depth)
            prereq_course.prereq_boost += boost
            
            new_path = path + [prereq_course.ten_hoc_phan]
            path_str = " → ".join(new_path)
            
            if len(prereq_course.boost_path) < 3: # Chỉ lưu top 3 lý do để tránh quá dài
                prereq_course.boost_path.append(f"[{path_str}] (boost: {round(boost, 1)})")
                
            # Đệ quy sâu hơn
            _traverse_prereqs(
                anchor,
                courses,
                prereq_course,
                current_depth + 1,
                base_score,
                max_depth,
                decay,
                new_path
            )
