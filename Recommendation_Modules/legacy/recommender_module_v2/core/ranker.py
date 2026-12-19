from typing import List, Dict
from .models import RankedRoadmap, Roadmap, HocPhan, Tier

def rank_roadmaps(
    roadmaps: List[Roadmap],
    core_anchors: List[HocPhan],
    all_courses: Dict[str, HocPhan]
) -> List[RankedRoadmap]:
    
    ranked_results = []
    
    # Tính số lượng Pillar trong eligible set (chỉ đếm tương đối)
    total_pillars = sum(1 for c in all_courses.values() if c.tier == Tier.PILLAR)
    if total_pillars == 0: total_pillars = 1 # Tránh chia 0
    
    for r in roadmaps:
        # Lấy danh sách mã môn trong lộ trình
        chosen_courses = []
        for sem in r.lo_trinh:
            for p in sem.placements:
                chosen_courses.append(p.ma_hoc_phan)
                
        # 1. PillarCoverage
        pillar_count = sum(1 for ma in chosen_courses if ma in all_courses and all_courses[ma].tier == Tier.PILLAR)
        pillar_coverage = pillar_count / total_pillars
        
        # 2. CoreEarliness
        earliness_scores = []
        for anchor in core_anchors:
            anchor_ma = anchor.ma_hoc_phan
            assigned_sem = None
            for sem in r.lo_trinh:
                if any(p.ma_hoc_phan == anchor_ma for p in sem.placements):
                    assigned_sem = sem.hoc_ky
                    break
                    
            if assigned_sem is not None:
                suggested_sem = anchor.hoc_ky_goi_y
                diff = abs(assigned_sem - suggested_sem)
                earliness = 1.0 - (diff / 8.0) # 8 kỳ
                earliness_scores.append(earliness)
                
        core_earliness = sum(earliness_scores) / len(earliness_scores) if earliness_scores else 0.0
        
        # 3. AvgFinalScore
        final_scores = [all_courses[ma].final_score for ma in chosen_courses if ma in all_courses and all_courses[ma].tier != Tier.GENERAL]
        avg_final_score = (sum(final_scores) / len(final_scores) / 100.0) if final_scores else 0.0
        
        # CAS
        w1, w2, w3 = 0.40, 0.35, 0.25
        cas_score = round((w1 * pillar_coverage + w2 * core_earliness + w3 * avg_final_score) * 100, 2)
        
        label = r.strategy_label if r.strategy_label else ("Tối ưu nghề nghiệp" if cas_score >= 60 else "Cân bằng")
        
        ranked_results.append(
            RankedRoadmap(
                roadmap=r,
                rank=0, # Sẽ sort sau
                cas_score=cas_score,
                score_detail={
                    "pillar_coverage": round(pillar_coverage * 100, 2),
                    "core_earliness": round(core_earliness * 100, 2),
                    "avg_final_score": round(avg_final_score * 100, 2)
                },
                label=label
            )
        )
        
    # Sort
    ranked_results.sort(key=lambda x: x.cas_score, reverse=True)
    for idx, rr in enumerate(ranked_results):
        rr.rank = idx + 1
            
    return ranked_results
