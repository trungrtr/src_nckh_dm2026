import numpy as np
from typing import List, Dict, Set

def skill_gap_coverage_at_k(recommended_courses: List[str], 
                            k: int,
                            target_occupation: str, 
                            current_courses: Set[str], 
                            p_c_k: Dict[str, Dict[str, float]], 
                            d_t_k: Dict[str, Dict[str, float]]) -> float:
    """
    Tính Skill-gap coverage @ K.
    """
    if target_occupation not in d_t_k:
        return 0.0
        
    top_k = recommended_courses[:k]
    all_courses_simulated = current_courses.union(set(top_k))
    
    total_coverage = 0.0
    total_demand = 0.0
    
    occ_demands = d_t_k[target_occupation]
    
    for skill_uri, d_val in occ_demands.items():
        total_demand += d_val
        
        # Calculate failure prob for this skill
        fail_prob = 1.0
        for c in all_courses_simulated:
            p = p_c_k.get(c, {}).get(skill_uri, 0.0)
            fail_prob *= (1.0 - p)
            
        success_prob = 1.0 - fail_prob
        total_coverage += d_val * success_prob
        
    if total_demand == 0:
        return 0.0
        
    return total_coverage / total_demand

def ndcg_at_k(recommended_courses: List[str], expert_labels: Dict[str, float], k: int) -> float:
    """
    Tính nDCG @ K dựa trên nhãn chuyên gia.
    """
    top_k = recommended_courses[:k]
    dcg = 0.0
    for i, c in enumerate(top_k):
        rel = expert_labels.get(c, 0.0)
        dcg += (2**rel - 1) / np.log2(i + 2)
        
    # IDCG
    ideal_scores = sorted(expert_labels.values(), reverse=True)[:k]
    idcg = 0.0
    for i, rel in enumerate(ideal_scores):
        idcg += (2**rel - 1) / np.log2(i + 2)
        
    if idcg == 0:
        return 0.0
    return dcg / idcg

def calculate_violation_rate(schedule: Dict[int, List[str]], 
                             prerequisite_edges: List[tuple],
                             max_credits: int,
                             course_credits_map: Dict[str, int]) -> Dict[str, float]:
    """
    Tính tỷ lệ vi phạm ràng buộc (violation rate).
    """
    violations = {
        'prerequisite_violations': 0,
        'credit_limit_violations': 0
    }
    
    # 1. Prerequisite violations
    course_to_sem = {}
    for sem, courses in schedule.items():
        for c in courses:
            course_to_sem[c] = sem
            
    for c1, c2 in prerequisite_edges:
        if c1 in course_to_sem and c2 in course_to_sem:
            if course_to_sem[c1] >= course_to_sem[c2]:
                violations['prerequisite_violations'] += 1
                
    # 2. Credit limit violations
    for sem, courses in schedule.items():
        total_creds = sum(course_credits_map.get(c, 0) for c in courses)
        if total_creds > max_credits:
            violations['credit_limit_violations'] += 1
            
    return violations
