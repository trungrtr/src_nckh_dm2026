import random
import csv
from typing import List, Dict

class ExpertSheetGenerator:
    """
    Tạo bảng pooling mù cho chuyên gia đánh giá (Blind Pooling).
    Gộp top-K từ các thuật toán, xáo trộn và ẩn tên thuật toán.
    """
    @staticmethod
    def generate_sheet(
        student_id: str, 
        target_career: str, 
        baseline_top_k: List[str], 
        proposed_top_k: List[str],
        course_names: Dict[str, str],
        output_csv: str
    ):
        pooled = list(set(baseline_top_k).union(set(proposed_top_k)))
        random.shuffle(pooled)
        
        with open(output_csv, mode='a', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            # Write header if file is empty
            if f.tell() == 0:
                writer.writerow(['student_id', 'target_career', 'course_id', 'course_name', 'expert_score_1_5'])
                
            for c in pooled:
                c_name = course_names.get(c, c)
                writer.writerow([student_id, target_career, c, c_name, ""])
                
        print(f"Generated blind pooling sheet with {len(pooled)} unique courses.")
