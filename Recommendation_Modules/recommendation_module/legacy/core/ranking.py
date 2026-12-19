import json
import numpy as np
from typing import List, Dict, Set, Tuple

class GapAwareRanker:
    def __init__(self, p_c_k_path: str, d_t_k_path: str):
        # Load p(c,k)
        self.p_c_k = {}
        with open(p_c_k_path, 'r', encoding='utf-8') as f:
            for item in json.load(f):
                c = item['course_id']
                k = item['skill_uri']
                p = item['p']
                self.p_c_k.setdefault(c, {})[k] = p
                
        # Load d(t,k)
        self.d_t_k = {}
        with open(d_t_k_path, 'r', encoding='utf-8') as f:
            for item in json.load(f):
                t = item['occupation_id']
                k = item['skill_uri']
                d = item['d']
                self.d_t_k.setdefault(t, {})[k] = d

    def get_marginal_utility(self, target_occupation: str, current_courses: Set[str], candidate_course: str) -> float:
        """
        Tính toán Δ(c | C) - Marginal utility của môn candidate_course
        nếu được thêm vào set môn đã học/đã chọn hiện tại (current_courses).
        """
        if target_occupation not in self.d_t_k:
            return 0.0
            
        occupation_demands = self.d_t_k[target_occupation]
        
        # Lấy danh sách skill k mà candidate môn học hỗ trợ
        candidate_skills = self.p_c_k.get(candidate_course, {})
        if not candidate_skills:
            return 0.0 # Môn này không dạy/hỗ trợ kỹ năng nào cho occupation
            
        delta = 0.0
        for k, d_val in occupation_demands.items():
            if k not in candidate_skills:
                continue # Candidate không đóng góp vào skill này
                
            p_cand = candidate_skills[k]
            
            # Tính (1 - p(c,k)) cho các môn ĐÃ HỌC C
            prod_fail_C = 1.0
            for c_past in current_courses:
                p_past = self.p_c_k.get(c_past, {}).get(k, 0.0)
                prod_fail_C *= (1.0 - p_past)
                
            # Đóng góp tăng thêm
            # Mức coverage khi có C: d * (1 - prod_fail_C)
            # Mức coverage khi có thêm cand: d * (1 - prod_fail_C * (1 - p_cand))
            # Delta = d * prod_fail_C * p_cand
            delta += d_val * prod_fail_C * p_cand
            
        return delta
        
    def rank_candidates(self, target_occupation: str, current_courses: Set[str], candidates: List[str]) -> List[Tuple[str, float]]:
        """
        Rank tập candidate dựa trên Gap-Aware Utility.
        """
        scores = []
        for c in candidates:
            score = self.get_marginal_utility(target_occupation, current_courses, c)
            scores.append((c, score))
            
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores
