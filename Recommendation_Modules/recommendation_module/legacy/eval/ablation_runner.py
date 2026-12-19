import os
import sys
sys.stdout.reconfigure(encoding='utf-8')

import pandas as pd
from typing import List, Dict

from recommendation_module.legacy.data.parser import DataParser
from recommendation_module.legacy.core.baseline_state import compute_baseline_state
from recommendation_module.legacy.core.filters import CourseFilter
from recommendation_module.legacy.supply_demand.skill_supply import SkillSupplyBuilder
from recommendation_module.legacy.supply_demand.skill_demand import SkillDemandBuilder
from recommendation_module.legacy.scoring.gap_scorer import GapScorer
from recommendation_module.legacy.scoring.cosine_scorer import CosineScorer
from recommendation_module.legacy.ranking.ranker import Ranker
from recommendation_module.legacy.eval.protocols import EvaluationProtocols
from recommendation_module.legacy.eval.metrics import Metrics
from recommendation_module.legacy.eval.expert_sheet import ExpertSheetGenerator

def run_ablation_comparison():
    print("=== Khởi tạo Framework Đánh giá Ablation ===")
    kg_dir = r"d:\NCKH_2026\src\final_kg_export_data"
    raw_dir = r"d:\NCKH_2026\src\Recommendation_Modules\embedding_module\data\raw"
    
    # 1. Load Data
    parser = DataParser(raw_dir, kg_dir)
    all_courses = parser.load_hoc_phan()
    elective_groups = parser.load_nhom_hoc_phan()
    G = parser.load_prerequisite_graph()
    
    # 2. Build Supply & Demand (Bật Predicted Edges & IDF)
    supply = SkillSupplyBuilder(kg_dir)
    demand = SkillDemandBuilder(kg_dir)
    p_c_k = supply.build_p_matrix(use_predicted_edges=True)
    d_t_k = demand.build_d_matrix(use_idf=True)
    
    # 3. Khởi tạo các Scorers & Ranker
    gap_scorer = GapScorer(p_c_k, d_t_k)
    cosine_scorer = CosineScorer(emb_dir=None, raw_dir=raw_dir)
    ranker = Ranker(all_courses, elective_groups)
    course_filter = CourseFilter(all_courses, elective_groups, G)
    protocols = EvaluationProtocols(all_courses, G)
    
    # Lấy một danh sách các nghề đích phổ biến để test
    test_occupations = list(set([t for t, k in d_t_k.keys()]))[:2]
    
    # Lưu kết quả so sánh
    results = []
    
    K = 5 # Lấy top-5 để tính metrics
    
    for occ in test_occupations:
        print(f"\n>> Đang đánh giá cho Nghề: {occ}")
        
        # Lấy danh sách kỹ năng đích của nghề để đo coverage
        target_skills = {k for (t, k), d in d_t_k.items() if t == occ and d > 0}
        
        # Sinh viên giả lập: Học đến hết HK 5, tỉ lệ drop môn 10%
        passed_courses = protocols.generate_simulated_student(k_semester=5, drop_rate=0.1)
        
        state_C_M = compute_baseline_state(passed_courses, all_courses)
        state_M = [c for c in state_C_M if c not in passed_courses]
        
        candidates, _ = course_filter.filter_candidates(passed_courses)
        
        # --- Chạy GAP SCORER ---
        gap_raw = gap_scorer.score_candidates(occ, passed_courses, state_M)
        gap_ranked = ranker.rank_candidates(candidates, gap_raw)
        
        # Trích xuất dạng dẹt cho Top K của Gap (từ tất cả các nhóm)
        gap_all_ranked = []
        for grp, items in gap_ranked.items():
            gap_all_ranked.extend(items)
        gap_all_ranked.sort(key=lambda x: (-x['diem_chuan_hoa'], x['ma_hoc_phan']))
        top_gap_ids = [x['ma_hoc_phan'] for x in gap_all_ranked[:K]]
        
        # --- Chạy COSINE SCORER (Baseline) ---
        cosine_raw = cosine_scorer.score_candidates(occ)
        cosine_ranked = ranker.rank_candidates(candidates, cosine_raw)
        
        cosine_all_ranked = []
        for grp, items in cosine_ranked.items():
            cosine_all_ranked.extend(items)
        cosine_all_ranked.sort(key=lambda x: (-x['diem_chuan_hoa'], x['ma_hoc_phan']))
        top_cosine_ids = [x['ma_hoc_phan'] for x in cosine_all_ranked[:K]]
        
        # --- Đo lường METRICS ---
        gap_cov = Metrics.coverage_at_k(top_gap_ids, target_skills, p_c_k, K)
        cos_cov = Metrics.coverage_at_k(top_cosine_ids, target_skills, p_c_k, K)
        
        gap_red = Metrics.redundancy_in_top_k(top_gap_ids, target_skills, p_c_k, K)
        cos_red = Metrics.redundancy_in_top_k(top_cosine_ids, target_skills, p_c_k, K)
        
        overlap = Metrics.overlap_at_k(top_gap_ids, top_cosine_ids, K)
        
        results.append({
            'Occupation': occ[-12:], # Cắt ngắn ID cho dễ nhìn
            'Passed_Count': len(passed_courses),
            'Gap_Cov@5': round(gap_cov, 3),
            'Cos_Cov@5': round(cos_cov, 3),
            'Gap_Redundancy': round(gap_red, 3),
            'Cos_Redundancy': round(cos_red, 3),
            'Overlap@5': round(overlap, 3)
        })
        
        # Xuất Expert Pooling
        course_names = {c: info['ten_hoc_phan'] for c, info in all_courses.items()}
        export_csv = os.path.join(os.path.dirname(__file__), 'expert_pooling_demo.csv')
        ExpertSheetGenerator.generate_sheet(
            student_id="SV_MOCK_01",
            target_career=occ,
            baseline_top_k=top_cosine_ids,
            proposed_top_k=top_gap_ids,
            course_names=course_names,
            output_csv=export_csv
        )

    # In báo cáo bảng
    print("\n=== BÁO CÁO SO SÁNH (Metrics) ===")
    df = pd.DataFrame(results)
    print(df.to_string(index=False))
    
    print("\n[OK] Đã xuất bảng đánh giá Pooling Mù ra file: expert_pooling_demo.csv")

if __name__ == "__main__":
    run_ablation_comparison()
