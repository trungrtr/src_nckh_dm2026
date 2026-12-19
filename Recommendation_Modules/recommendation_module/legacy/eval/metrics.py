import numpy as np
from typing import List, Dict, Tuple

class Metrics:
    @staticmethod
    def coverage_at_k(recommended: List[str], target_skills: set, p_c_k: Dict[Tuple[str, str], float], K: int = 5) -> float:
        """
        Tỷ lệ skill đích (của nghề) được phủ bởi Top-K môn gợi ý.
        """
        top_k = recommended[:K]
        covered_skills = set()
        for c in top_k:
            for k in target_skills:
                if p_c_k.get((c, k), 0.0) > 0:
                    covered_skills.add(k)
        
        if not target_skills:
            return 1.0
        return len(covered_skills) / len(target_skills)

    @staticmethod
    def redundancy_in_top_k(recommended: List[str], target_skills: set, p_c_k: Dict[Tuple[str, str], float], K: int = 5) -> float:
        """
        Độ dư thừa: Trung bình số môn học trong top K dạy cùng 1 skill.
        """
        top_k = recommended[:K]
        skill_counts = {k: 0 for k in target_skills}
        
        for c in top_k:
            for k in target_skills:
                if p_c_k.get((c, k), 0.0) > 0:
                    skill_counts[k] += 1
                    
        redundant_skills = [c for c in skill_counts.values() if c > 1]
        if not redundant_skills:
            return 0.0
        return sum(redundant_skills) / len(redundant_skills)

    @staticmethod
    def overlap_at_k(list_a: List[str], list_b: List[str], K: int = 5) -> float:
        """Tỷ lệ trùng lặp giữa 2 danh sách gợi ý ở Top K."""
        set_a = set(list_a[:K])
        set_b = set(list_b[:K])
        if K == 0: return 0.0
        return len(set_a.intersection(set_b)) / K
