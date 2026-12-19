import json
from recommendation_module.legacy.data.parser import DataParser
from recommendation_module.legacy.core.baseline_state import compute_baseline_state
from recommendation_module.legacy.core.filters import CourseFilter
from recommendation_module.legacy.supply_demand.skill_supply import SkillSupplyBuilder
from recommendation_module.legacy.supply_demand.skill_demand import SkillDemandBuilder
from recommendation_module.legacy.scoring.gap_scorer import GapScorer
from recommendation_module.legacy.scoring.cosine_scorer import CosineScorer
from recommendation_module.legacy.ranking.ranker import Ranker

class RecommendationAPI:
    def __init__(self, raw_dir: str, kg_dir: str, config: dict = None, filter_config: dict = None):
        self.config = config or {}
        self.filter_config = filter_config or {}
        
        # Load Data
        parser = DataParser(raw_dir, kg_dir)
        self.all_courses = parser.load_hoc_phan()
        self.elective_groups = parser.load_nhom_hoc_phan()
        self.G = parser.load_prerequisite_graph()
        
        # Build Supply/Demand
        supply = SkillSupplyBuilder(kg_dir)
        demand = SkillDemandBuilder(kg_dir)
        
        use_predicted = self.config.get('use_predicted_edges', True)
        use_idf = self.config.get('use_idf', True)
        
        self.p_c_k = supply.build_p_matrix(use_predicted)
        self.d_t_k = demand.build_d_matrix(use_idf)
        
        # Init Scorers
        self.gap_scorer = GapScorer(self.p_c_k, self.d_t_k)
        self.cosine_scorer = CosineScorer(emb_dir=None, raw_dir=raw_dir) # Default paths
        self.ranker = Ranker(self.all_courses, self.elective_groups)
        self.filter = CourseFilter(self.all_courses, self.elective_groups, self.G, self.filter_config)

    def recommend(self, student_id: str, target_career: str, passed_courses: list, method='gap', ma_ctdt: str = None, exclude_groups: list = None):
        """
        API chính để gợi ý môn học.
        """
        # 1. State
        state_C_M = compute_baseline_state(passed_courses, self.all_courses, self.elective_groups, ma_ctdt)
        state_M = [c for c in state_C_M if c not in passed_courses]
        
        # 2. Filter
        candidates, locked = self.filter.filter_candidates(passed_courses, ma_ctdt, exclude_groups)
        
        # 3. Score & Alignment
        alignment_score = 0.0
        if method == 'gap':
            raw_scores = self.gap_scorer.score_candidates(target_career, passed_courses, state_M)
            alignment_score = self.gap_scorer.calculate_alignment_score(target_career, passed_courses)
        else:
            raw_scores = self.cosine_scorer.score_candidates(target_career)
            # Baseline không có hàm alignment chuẩn, tạm trả về 0.0
            alignment_score = 0.0
            
        # 4. Rank
        ranked = self.ranker.rank_candidates(raw_scores, locked, passed_courses, ma_ctdt, exclude_groups)
        
        return {
            "student_id": student_id,
            "target_career": target_career,
            "method": method,
            "career_alignment_score": alignment_score,
            "recommendations": ranked,
            "locked_courses": locked
        }

if __name__ == "__main__":
    # Example usage
    kg_dir = r"d:\NCKH_2026\src\final_kg_export_data"
    raw_dir = r"d:\NCKH_2026\src\Recommendation_Modules\embedding_module\data\raw"
    
    api = RecommendationAPI(raw_dir, kg_dir, {'use_predicted_edges': True})
    res = api.recommend("SV01", "http://data.europa.eu/esco/occupation/custom-930ed6164dd1a158715060b4855134d1", ["IT001", "IT002"], method='gap')
    print("Recommendation run successfully!")
