import os
import networkx as nx
from recommender_module_v3.core.ranking import GapAwareRanker
from recommender_module_v3.core.eligibility import EligibilityFilter
from recommender_module_v3.core.planning import CPSatPlanner

class RecommendationPipelineV3:
    def __init__(self, data_dir: str, rules_dir: str):
        self.ranker = GapAwareRanker(
            p_c_k_path=os.path.join(data_dir, 'p_c_k.json'),
            d_t_k_path=os.path.join(data_dir, 'd_t_k.json')
        )
        self.filter = EligibilityFilter(
            academic_rules_path=os.path.join(rules_dir, 'academic_rules.json')
        )
        self.planner = CPSatPlanner(
            academic_rules_path=os.path.join(rules_dir, 'academic_rules.json'),
            policy_rules_path=os.path.join(rules_dir, 'policy_rules.json')
        )
        
    def recommend(self, 
                  target_occupation: str, 
                  current_courses: set, 
                  course_group_map: dict, 
                  course_credits_map: dict,
                  prerequisite_edges: list,
                  current_sem: int,
                  max_sem: int = 8):
        
        eligible_candidates = self.filter.get_eligible_candidates(
            current_courses=current_courses,
            course_group_map=course_group_map,
            course_credits_map=course_credits_map
        )
        
        # Ở bài toán thực tế, ta có thể kết hợp Knapsack để chọn đúng số lượng tín chỉ
        # Để đơn giản trong v3 pipeline, ta giả sử eligible_candidates là các môn bắt buộc + các môn tự chọn
        # đã được rank và chọn theo greedy submodular (Knapsack) cho đến khi đủ tín chỉ.
        
        # Calculate utilities
        utilities = {}
        for c in eligible_candidates:
            u = self.ranker.get_marginal_utility(target_occupation, current_courses, c)
            utilities[c] = u
            
        # Lọc ra top N môn cần thiết (Giả lập việc chọn đủ tín chỉ, ví dụ: 40 tín)
        # Sẽ cần refine logic Tầng 2 để lock nhóm mutex
        selected_courses = eligible_candidates # Giả định đã chọn
        
        schedule, obj_val = self.planner.solve(
            courses_to_schedule=selected_courses,
            course_credits_map=course_credits_map,
            course_group_map=course_group_map,
            prerequisite_edges=prerequisite_edges,
            marginal_utilities=utilities,
            current_sem=current_sem,
            max_sem=max_sem
        )
            
        return schedule, utilities
