import os
import sys
sys.stdout.reconfigure(encoding='utf-8')
from recommendation_module.legacy.data.parser import DataParser
from recommendation_module.legacy.supply_demand.skill_supply import SkillSupplyBuilder
from recommendation_module.legacy.supply_demand.skill_demand import SkillDemandBuilder
from recommendation_module.legacy.core.baseline_state import compute_baseline_state
from recommendation_module.legacy.core.filters import CourseFilter
from recommendation_module.legacy.scoring.gap_scorer import GapScorer
from recommendation_module.legacy.ranking.ranker import Ranker

def test_m2_m3():
    kg_dir = r"d:\NCKH_2026\src\final_kg_export_data"
    raw_dir = r"d:\NCKH_2026\src\Recommendation_Modules\embedding_module\data\raw"
    
    # 1. Parse Data
    parser = DataParser(raw_dir=raw_dir, kg_dir=kg_dir)
    all_courses = parser.load_hoc_phan()
    elective_groups = parser.load_nhom_hoc_phan()
    G = parser.load_prerequisite_graph()
    
    # 2. Build Supply & Demand (M2)
    supply_builder = SkillSupplyBuilder(kg_dir)
    demand_builder = SkillDemandBuilder(kg_dir)
    
    p_c_k = supply_builder.build_p_matrix(use_predicted_edges=True)
    d_t_k = demand_builder.build_d_matrix(use_idf=True)
    print(f"Built p(c,k) size: {len(p_c_k)}, d(t,k) size: {len(d_t_k)}")
    
    # 3. Simulate a student state
    passed_courses = ['IT001', 'IT002'] # Example basic courses
    state_C_M = compute_baseline_state(passed_courses, all_courses)
    print(f"Baseline state |C U M| size: {len(state_C_M)}")
    
    # 4. Filters
    course_filter = CourseFilter(all_courses, elective_groups, G)
    candidates, _ = course_filter.filter_candidates(passed_courses)
    print(f"Valid candidates: {len(candidates)}")
    
    # 5. Gap Scorer (M3)
    scorer = GapScorer(p_c_k, d_t_k)
    # Take a sample occupation ID
    sample_occ = list(set([t for t, k in d_t_k.keys()]))[0]
    print(f"Scoring for occupation: {sample_occ}")
    
    raw_scores = scorer.score_candidates(
        target_career_id=sample_occ,
        state_C=passed_courses,
        state_M=[c for c in state_C_M if c not in passed_courses]
    )
    
    # 6. Ranking (M3)
    ranker = Ranker(all_courses, elective_groups)
    ranked_groups = ranker.rank_candidates(candidates, raw_scores)
    
    print("\nTop courses in groups:")
    for group_id, items in list(ranked_groups.items())[:2]:
        print(f"\nGroup: {group_id}")
        for item in items[:3]:
            print(f" - {item['ma_hoc_phan']}: {item['ten_hoc_phan']} | Score: {item['diem_chuan_hoa']} (Raw: {item['diem_tho']})")

if __name__ == "__main__":
    test_m2_m3()
