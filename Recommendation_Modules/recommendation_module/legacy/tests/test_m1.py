import os
import sys

# Đảm bảo console xuất được utf-8
sys.stdout.reconfigure(encoding='utf-8')

from recommendation_module.legacy.data.parser import DataParser
from recommendation_module.legacy.data.validation import DataValidator

def run_m1():
    kg_dir = r"d:\NCKH_2026\src\final_kg_export_data"
    raw_dir = r"d:\NCKH_2026\src\Recommendation_Modules\embedding_module\data\raw"
    
    # 1. Parse Data
    parser = DataParser(raw_dir=raw_dir, kg_dir=kg_dir)
    print("Loading courses...")
    courses = parser.load_hoc_phan()
    print(f"Loaded {len(courses)} courses.")
    
    print("Loading prerequisite graph...")
    G = parser.load_prerequisite_graph()
    
    # 2. Validate Data
    validator = DataValidator(raw_dir=raw_dir, kg_dir=kg_dir)
    validator.run_all_checks(G)

if __name__ == "__main__":
    run_m1()
