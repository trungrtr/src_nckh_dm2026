from typing import Dict, Any, List
from core.models import (
    StudentProfile, NhomHocPhan, HocPhan, 
    Roadmap, RankedRoadmap, Tier
)
from core.filters import build_candidate_pool
from core.sequencing import build_constraint_dag, assign_semesters
from core.validator import validate_roadmap
from core.anchor_extractor import extract_core_anchors
from core.backward_chainer import run_backward_chaining
from core.ranker import rank_roadmaps
import json

def recommend_v2(
    student_profile: StudentProfile,
    ctdt: Dict[str, NhomHocPhan],
    all_courses: Dict[str, HocPhan],
    kg_relations: Dict,
    score_matrix: Dict[str, float]
) -> List[RankedRoadmap]:
    
    # 1. Khởi tạo Core Anchors & Backward Chaining
    core_anchors = extract_core_anchors(all_courses, score_matrix)
    run_backward_chaining(all_courses, core_anchors, kg_relations)
    
    # Lộ trình tốt nhất duy nhất
    roadmaps = []
    
    # 2. Filter Candidate
    candidates, _ = build_candidate_pool(student_profile, ctdt, all_courses)
    if candidates:
        # 3. Sequencing
        G, constraint_edges = build_constraint_dag(
            candidates=candidates,
            all_courses=all_courses,
            completed=student_profile.hoc_phan_da_hoc,
            kg_relations=kg_relations,
            score_matrix=score_matrix
        )
        
        from core.backtracking_sequencer import generate_top_k_roadmaps
        top_results = generate_top_k_roadmaps(
            G_full=G,
            all_courses=all_courses,
            score_matrix=score_matrix,
            student=student_profile,
            constraint_edges=constraint_edges,
            kg_relations=kg_relations,
            ctdt=ctdt,
            tc_per_sem=student_profile.tc_toi_da_moi_hk,
            k=3
        )
        
        def compute_true_tc(group_id):
            children = [c for c in ctdt.values() if c.parent_group_id == group_id]
            if not children:
                return ctdt[group_id].tin_chi_yeu_cau
            sum_children = sum(compute_true_tc(c.group_id) for c in children)
            # Dữ liệu đi từ con ra: nếu tổng con < cha (do cha chưa cập nhật), lấy tổng con.
            # Nếu tổng con > cha (do con là các lựa chọn thay thế như ngoại ngữ), lấy cha.
            return min(ctdt[group_id].tin_chi_yeu_cau, sum_children)
        
        tong_tc_yeu_cau_thuc_te = sum(compute_true_tc(nhom.group_id) for nhom in ctdt.values() if not nhom.parent_group_id)

        for plans, strategy_label in top_results:
            tong_tc = sum(p.tong_tin_chi for p in plans)
            roadmap = Roadmap(
                ma_sv=student_profile.ma_sv,
                nghe_nghiep_muc_tieu=student_profile.nghe_nghiep_muc_tieu,
                lo_trinh=plans,
                tong_tin_chi_goi_y=tong_tc,
                tong_tin_chi_yeu_cau=tong_tc_yeu_cau_thuc_te,
                coverage_score=0.0,
                nhom_thieu_tc=[],
                is_valid=True,
                strategy_label=strategy_label,
            )
            roadmaps.append(roadmap)
                
    # 4. Ranker (Chỉ trả về 1 lộ trình Tốt nhất)
    ranked_roadmaps = rank_roadmaps(roadmaps, core_anchors, all_courses)
    return ranked_roadmaps

def export_ranked_roadmaps_to_json(ranked_roadmaps: List[RankedRoadmap], filepath: str, all_courses: Dict[str, HocPhan] = None):
    export_data = []
    
    for rr in ranked_roadmaps:
        r = rr.roadmap
        roadmap_dict = {
            "ma_sv": r.ma_sv,
            "nghe_nghiep_muc_tieu": r.nghe_nghiep_muc_tieu,
            "lo_trinh": []
        }
        
        for plan in r.lo_trinh:
            sem_data = {
                "hoc_ky": plan.hoc_ky,
                "tong_tin_chi_ky_nay": plan.tong_tin_chi,
                "chu_de_hoc_ky": plan.semester_theme,
                "mon_hoc": []
            }
            for p in plan.placements:
                course_data = {
                    "ma_hoc_phan": p.ma_hoc_phan,
                    "ten_hoc_phan": p.ten_hoc_phan,
                    "ly_do": p.primary_reason()
                }
                if all_courses and p.ma_hoc_phan in all_courses:
                    c = all_courses[p.ma_hoc_phan]
                    course_data["so_tin_chi"] = c.so_tin_chi
                    course_data["tier"] = c.tier.value if hasattr(c.tier, "value") else c.tier
                    course_data["is_core_anchor"] = c.is_core_anchor
                    course_data["iwsps_score"] = round(c.iwsps_score, 2)
                    course_data["final_score"] = round(c.final_score, 2)
                sem_data["mon_hoc"].append(course_data)
            roadmap_dict["lo_trinh"].append(sem_data)
            
        export_data.append({
            "rank": rr.rank,
            "cas_score": rr.cas_score,
            "label": rr.label,
            "score_detail": rr.score_detail,
            "roadmap": roadmap_dict
        })
        
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, ensure_ascii=False, indent=4)
