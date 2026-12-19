import os
import csv
from typing import Dict, Tuple

class SkillSupplyBuilder:
    def __init__(self, kg_dir: str):
        self.kg_dir = kg_dir

    def build_p_matrix(self, use_predicted_edges: bool = False) -> Dict[Tuple[str, str], float]:
        """
        Xây dựng ma trận p(c,k) - xác suất course c cung cấp skill k.
        Trọng số: TEACHES > SUPPORTS.
        
        Args:
            use_predicted_edges: Bật/tắt sử dụng cạnh dự đoán từ GNN.
        """
        p_c_k = {}
        
        # 1. Cạnh gốc TEACHES_SKILL
        teaches_path = os.path.join(self.kg_dir, 'rel_TEACHES_SKILL.csv')
        if os.path.exists(teaches_path):
            with open(teaches_path, mode='r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    c = row['source_id']
                    k = row['target_id']
                    p_c_k[(c, k)] = 1.0  # Chắc chắn 100%

        # 2. Cạnh gốc SUPPORTS_SKILL
        supports_path = os.path.join(self.kg_dir, 'rel_SUPPORTS_SKILL.csv')
        if os.path.exists(supports_path):
            with open(supports_path, mode='r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    c = row['source_id']
                    k = row['target_id']
                    existing = p_c_k.get((c, k), 0.0)
                    p_c_k[(c, k)] = max(existing, 0.6)

        # 3. Cạnh gốc TEACHES_KNOWLEDGE
        teaches_k_path = os.path.join(self.kg_dir, 'rel_TEACHES_KNOWLEDGE.csv')
        if os.path.exists(teaches_k_path):
            with open(teaches_k_path, mode='r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    c = row['source_id']
                    k = row['target_id']
                    existing = p_c_k.get((c, k), 0.0)
                    p_c_k[(c, k)] = max(existing, 0.8)

        # 4. Cạnh gốc SUPPORTS_KNOWLEDGE
        supports_k_path = os.path.join(self.kg_dir, 'rel_SUPPORTS_KNOWLEDGE.csv')
        if os.path.exists(supports_k_path):
            with open(supports_k_path, mode='r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    c = row['source_id']
                    k = row['target_id']
                    existing = p_c_k.get((c, k), 0.0)
                    p_c_k[(c, k)] = max(existing, 0.4)

        # 3. Cạnh dự đoán (nếu bật)
        if use_predicted_edges:
            predicted_path = os.path.join(self.kg_dir, 'rel_PREDICTED_SKILL.csv')
            if os.path.exists(predicted_path):
                with open(predicted_path, mode='r', encoding='utf-8-sig') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        c = row['source_id']
                        k = row['target_id']
                        prob = float(row['probability'])
                        # Giả sử đã hiệu chuẩn xác suất (Platt scaling) ở pipeline sinh GNN.
                        existing = p_c_k.get((c, k), 0.0)
                        p_c_k[(c, k)] = max(existing, prob)
                        
        return p_c_k
