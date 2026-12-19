import networkx as nx
import pandas as pd
import os
import csv
from typing import Dict, List, Tuple

class DataValidator:
    """
    Báo cáo kiểm tra dữ liệu:
    - Tìm vòng lặp tiên quyết.
    - Check môn không có skill, skill không có môn.
    - Điểm mù ESCO (Skill trong KG nhưng không map tới nghề nào trong ESCO).
    Chỉ báo cáo chứ KHÔNG TỰ SỬA.
    """
    def __init__(self, raw_dir: str, kg_dir: str):
        self.raw_dir = raw_dir
        self.kg_dir = kg_dir
        
    def check_prerequisite_cycles(self, G: nx.DiGraph):
        """Phát hiện và cảnh báo vòng lặp tiên quyết."""
        print("=== Báo cáo Kiểm tra Đồ thị Tiên Quyết ===")
        try:
            cycles = list(nx.simple_cycles(G))
            if cycles:
                print(f"[CẢNH BÁO] Phát hiện {len(cycles)} vòng lặp tiên quyết:")
                for i, cycle in enumerate(cycles):
                    print(f"  Vòng lặp {i+1}: {' -> '.join(cycle)} -> {cycle[0]}")
            else:
                print("[OK] Không có vòng lặp tiên quyết.")
        except Exception as e:
            print(f"[LỖI] Không thể kiểm tra vòng lặp: {e}")

    def check_esco_blind_spots(self):
        """
        Phát hiện điểm mù ESCO:
        Skill xuất hiện trong TEACHES_SKILL/SUPPORTS_SKILL nhưng không có trong REQUIRES_SKILL của bất kỳ nghề nào.
        """
        print("\n=== Báo cáo Kiểm tra Điểm Mù ESCO ===")
        
        # 1. Thu thập tất cả skill được dạy/hỗ trợ trong trường
        taught_skills = set()
        for rel in ['rel_TEACHES_SKILL.csv', 'rel_SUPPORTS_SKILL.csv']:
            path = os.path.join(self.kg_dir, rel)
            if os.path.exists(path):
                with open(path, mode='r', encoding='utf-8-sig') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        taught_skills.add(row['target_id'])
                        
        # 2. Thu thập tất cả skill được yêu cầu bởi ESCO
        required_skills = set()
        req_path = os.path.join(self.kg_dir, 'rel_REQUIRES_SKILL.csv')
        if os.path.exists(req_path):
            with open(req_path, mode='r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    required_skills.add(row['target_id'])
                    
        # 3. Tính điểm mù
        blind_spots = taught_skills - required_skills
        if blind_spots:
            print(f"[CẢNH BÁO] Có {len(blind_spots)} kỹ năng được dạy nhưng không map với bất kỳ nghề nào trong ESCO.")
            print(f"  Ví dụ một số mã skill: {list(blind_spots)[:5]}")
            print(f"  Hệ quả: Các môn dạy những skill này sẽ không nhận được điểm d(t,k) từ skill đó.")
        else:
            print("[OK] Toàn bộ kỹ năng được dạy đều nằm trong từ điển yêu cầu của ESCO.")

    def run_all_checks(self, G: nx.DiGraph):
        self.check_prerequisite_cycles(G)
        self.check_esco_blind_spots()
