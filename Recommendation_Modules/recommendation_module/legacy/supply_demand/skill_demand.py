import os
import csv
import numpy as np
from typing import Dict, Tuple

class SkillDemandBuilder:
    def __init__(self, kg_dir: str):
        self.kg_dir = kg_dir

    def build_d_matrix(self, use_idf: bool = True) -> Dict[Tuple[str, str], float]:
        """
        Xây dựng vector d(t,k) - Nhu cầu skill k của nghề t.
        
        Args:
            use_idf: Nếu True, áp dụng IDF (nghề nghiệp) để giảm trọng số các skill quá phổ biến.
        """
        d_t_k = {}
        skill_df = {}
        occupations = set()
        
        req_path = os.path.join(self.kg_dir, 'rel_REQUIRES_SKILL.csv')
        if not os.path.exists(req_path):
            return d_t_k
            
        # Tính DF nếu cần IDF
        if use_idf:
            with open(req_path, mode='r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    t = row['source_id']
                    k = row['target_id']
                    occupations.add(t)
                    skill_df[k] = skill_df.get(k, set())
                    skill_df[k].add(t)
                    
            N = len(occupations)
            skill_idf = {k: np.log((N + 1) / (len(occs) + 1)) + 1 for k, occs in skill_df.items()}
        else:
            skill_idf = {}

        # Tính d(t,k)
        with open(req_path, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                t = row['source_id']
                k = row['target_id']
                rel_type = row.get('relationType', 'essential').lower()
                skill_type = row.get('skillType', 'skill/competence').lower()
                
                rel_f = 1.0 if rel_type == 'essential' else 0.5
                skill_f = 1.0 if skill_type == 'skill/competence' else 0.7
                base_weight = rel_f * skill_f
                
                idf_weight = skill_idf.get(k, 1.0) if use_idf else 1.0
                
                d_t_k[(t, k)] = base_weight * idf_weight
                
        return d_t_k
