"""
Embed Scorer — Course → Anchor Embedding Similarity (Phase B)

Kiến trúc Dual-Scoring:
  Phase A: Course → Occupation (IWSPS)  → Xác định Core Anchors
  Phase B: Course → Anchor   (Embed)   → Tính mức độ bổ trợ cho các môn còn lại

Tại sao dùng embedding similarity thay vì KG traversal?
  - GNN message passing: hai môn chia sẻ skill node trung gian sẽ có embedding
    gần nhau dù KHÔNG có direct edge. Ví dụ:
      Giải Tích ──TEACHES_SKILL──► KyNangESCO("Mathematical Analysis")
                                              ▲
      ML ──────REQUIRES_SKILL────────────────┘
    → Giải Tích & ML embedding gần nhau → cosine_sim cao
    → Giải Tích nhận support_score cao cho career path AI
  
  - KG traversal (cách cũ) chỉ bắt được explicit edges, bỏ sót implicit links
  - Embedding similarity bắt được TOÀN BỘ graph topology đã encode qua GNN
"""

import numpy as np
from typing import Dict, List
from .models import HocPhan, Tier

# Các tiền tố môn học KHÔNG BAO GIỜ nhận embed scoring
# (thể chất, ngoại ngữ, quốc phòng/quân sự, triết/chính trị)
EMBED_EXCLUDED_PREFIXES = ("PE", "FL", "DC", "LP")


def compute_embed_support_scores(
    all_courses: Dict[str, HocPhan],
    core_anchors: List[HocPhan],
    min_similarity: float = 0.25,
) -> None:
    """
    Tính embed_support_score (skill_boost) cho mọi môn non-core bằng
    cosine similarity giữa embedding của môn đó và embedding của Core Anchors.
    
    Scope áp dụng:
      ✅ BS (Giải tích, ĐSTT, XSTK...) — nền tảng toán/khoa học
      ✅ SC, IT, AA, BM, SL — chuyên ngành & tự chọn  
      ❌ PE (thể chất) — không liên quan career
      ❌ FL (ngoại ngữ) — không liên quan career  
      ❌ DC (quốc phòng) — không liên quan career
      ❌ LP (triết/chính trị) — không liên quan career
    
    Args:
        all_courses: Dict toàn bộ học phần
        core_anchors: Danh sách Core Anchor đã xác định từ Phase A (IWSPS)
        min_similarity: Ngưỡng cosine similarity tối thiểu để nhận score
    """
    # Lọc anchors có embedding hợp lệ
    valid_anchors = []
    anchor_vecs = []
    for a in core_anchors:
        if a.embedding is not None:
            valid_anchors.append(a)
            anchor_vecs.append(np.array(a.embedding, dtype=np.float32))
    
    if not valid_anchors:
        print("  ⚠️ Embed Scorer: Không có anchor nào có embedding. Bỏ qua.")
        return
    
    # Ma trận embedding anchors: (N_anchors, embed_dim)
    anchor_matrix = np.stack(anchor_vecs)
    anchor_norms = np.linalg.norm(anchor_matrix, axis=1, keepdims=True)
    anchor_norms[anchor_norms == 0] = 1.0
    anchor_matrix_normed = anchor_matrix / anchor_norms
    
    scored_count = 0
    
    for ma, course in all_courses.items():
        # Bỏ qua anchors (đã có IWSPS score riêng)
        if course.is_core_anchor:
            continue
        # Bỏ qua PE/FL/DC/LP (thể chất, ngoại ngữ, quân sự, triết)
        if ma.startswith(EMBED_EXCLUDED_PREFIXES):
            continue
        # Bỏ qua môn không có embedding
        if course.embedding is None:
            continue
        
        # Tính cosine similarity với tất cả anchors
        course_vec = np.array(course.embedding, dtype=np.float32)
        course_norm = np.linalg.norm(course_vec)
        if course_norm == 0:
            continue
        course_vec_normed = course_vec / course_norm
        
        # (N_anchors,) — similarity với từng anchor
        similarities = anchor_matrix_normed @ course_vec_normed
        
        # Top-K anchor matches (K=3)
        top_k = min(3, len(similarities))
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        max_sim = float(similarities[top_indices[0]])
        
        if max_sim < min_similarity:
            continue
        
        # Weighted average of top-K similarities
        # Weight = IWSPS score của anchor (anchor quan trọng hơn → ảnh hưởng nhiều hơn)
        weighted_sum = 0.0
        weight_total = 0.0
        for idx in top_indices:
            sim = float(similarities[idx])
            if sim >= min_similarity:
                w = valid_anchors[idx].iwsps_score
                weighted_sum += sim * w
                weight_total += w
        
        if weight_total > 0:
            # Scale to 0-100: embed_score = weighted_avg_similarity * 100
            embed_score = (weighted_sum / weight_total) * 100.0
            course.skill_boost = embed_score
            scored_count += 1
            
            # Ghi lại top-2 matches cho explanation (ly_do)
            for idx in top_indices[:2]:
                sim = float(similarities[idx])
                if sim >= min_similarity and len(course.boost_path) < 3:
                    anchor_name = valid_anchors[idx].ten_hoc_phan
                    course.boost_path.append(
                        f"[Embed: {course.ten_hoc_phan} ↔ {anchor_name}] "
                        f"(cosine_sim: {round(sim, 3)})"
                    )
    
    print(f"  ✅ Embed Scorer: Đã tính support score cho {scored_count} môn "
          f"(threshold={min_similarity})")
