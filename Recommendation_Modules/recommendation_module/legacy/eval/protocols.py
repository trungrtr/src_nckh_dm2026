import random
from typing import List, Dict

class EvaluationProtocols:
    """
    Sinh hồ sơ sinh viên mô phỏng để test.
    """
    def __init__(self, all_courses: Dict[str, dict], prerequisite_graph):
        self.all_courses = all_courses
        self.G = prerequisite_graph
        
    def generate_simulated_student(self, k_semester: int, drop_rate: float = 0.1) -> List[str]:
        """
        Cắt CTĐT ở học kỳ K. Sinh viên giả định học các môn đến HK K.
        Tạo nhiễu: Đánh rớt (drop) một tỷ lệ drop_rate các môn đã học.
        """
        passed = []
        for c, info in self.all_courses.items():
            hk = info.get('hoc_ky_goi_y', 99)
            if hk <= k_semester:
                # Random drop
                if random.random() > drop_rate:
                    passed.append(c)
        return passed
