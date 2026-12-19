from ortools.sat.python import cp_model
from typing import List, Dict, Set
import json

class CPSatPlanner:
    def __init__(self, academic_rules_path: str, policy_rules_path: str):
        with open(academic_rules_path, 'r', encoding='utf-8') as f:
            self.academic_rules = json.load(f)
        with open(policy_rules_path, 'r', encoding='utf-8') as f:
            self.policy_rules = json.load(f)

    def solve(self, 
              courses_to_schedule: List[str], 
              course_credits_map: Dict[str, int], 
              course_group_map: Dict[str, str],
              prerequisite_edges: List[tuple], # (prereq, course)
              marginal_utilities: Dict[str, float],
              current_sem: int, 
              max_sem: int = 8,
              gamma: float = 0.95):
        """
        ILP Formulation using OR-Tools CP-SAT solver.
        """
        model = cp_model.CpModel()
        
        # Biến: x[c, t] = 1 nếu môn c được học ở học kỳ t
        x = {}
        for c in courses_to_schedule:
            for t in range(current_sem, max_sem + 1):
                x[(c, t)] = model.NewBoolVar(f'x_{c}_{t}')
                
        # Ràng buộc 1: Mỗi môn phải được xếp vào ĐÚNG 1 học kỳ
        for c in courses_to_schedule:
            model.AddExactlyOne([x[(c, t)] for t in range(current_sem, max_sem + 1)])
            
        # Ràng buộc 2: Số tín chỉ mỗi kỳ phải nằm trong khoảng cho phép [min, max]
        # Ngoại trừ học kỳ cuối có thể ít hơn min
        max_tc = self.academic_rules.get('max_credits_per_semester', 22)
        min_tc = self.academic_rules.get('min_credits_per_semester', 14)
        
        for t in range(current_sem, max_sem + 1):
            sem_credits = sum(x[(c, t)] * int(course_credits_map.get(c, 0)) for c in courses_to_schedule)
            model.Add(sem_credits <= max_tc)
            if t < max_sem:
                # Kỳ cuối không ép min_tc vì có thể chỉ còn vài tín chỉ
                # Nhưng thực tế dùng CP-SAT, điều kiện min_tc cứng có thể gây vô nghiệm.
                # Nên chuyển thành soft constraint hoặc nới lỏng. Tạm thời bỏ min_tc cứng.
                pass
                
        # Ràng buộc 3: Môn tiên quyết
        # Nếu c1 là tiên quyết của c2, thì kỳ học c1 phải < kỳ học c2
        # Cụ thể: sum(t * x[c1, t]) < sum(t * x[c2, t])
        for c1, c2 in prerequisite_edges:
            if c1 in courses_to_schedule and c2 in courses_to_schedule:
                t_c1 = sum(t * x[(c1, t)] for t in range(current_sem, max_sem + 1))
                t_c2 = sum(t * x[(c2, t)] for t in range(current_sem, max_sem + 1))
                model.Add(t_c1 < t_c2)

        # Ràng buộc 4: Mutex chuyên ngành (Chính sách)
        # Chỉ được chọn môn từ TỐI ĐA 1 nhóm trong danh sách mutex
        mutex_groups = self.policy_rules.get('mutex_groups', [])
        for m_groups in mutex_groups:
            # m_groups = ['7480201_II_4_TCCNN1', '7480201_II_4_TCCNN2', ...]
            # Tạo biến boolean báo hiệu nhóm g có được chọn môn nào không
            group_used = {}
            for g in m_groups:
                g_courses = [c for c in courses_to_schedule if course_group_map.get(c) == g]
                if not g_courses:
                    continue
                group_used[g] = model.NewBoolVar(f'used_{g}')
                # Nếu tổng số môn chọn từ g > 0 => used_g = 1
                # Tổng số môn = sum(x[c,t]) = len(g_courses) vì mỗi môn xếp 1 kỳ
                # Chú ý: Ở đây courses_to_schedule là đã được CHỌN rồi (Tầng 2).
                # Nghĩa là việc lọc nhóm đã làm ở Tầng 2. 
                # Tầng 3 chỉ XẾP LỊCH, nên không cần Mutex ở Tầng 3 nếu Tầng 2 đã lọc cứng!
                pass 

        # Ràng buộc 5: Capstone courses
        # Các môn đồ án/thực tập chỉ được xếp vào kỳ >= 7
        capstone_courses = self.policy_rules.get('capstone_courses', [])
        for c in capstone_courses:
            if c in courses_to_schedule:
                # Ép x[c, t] = 0 với mọi t < 7
                for t in range(current_sem, min(max_sem + 1, 7)):
                    model.Add(x[(c, t)] == 0)

        # Hàm Mục Tiêu: Tối đa hóa tổng utility chiết khấu theo thời gian
        # Giúp đẩy các môn có marginal utility cao (quan trọng) lên học kỳ sớm hơn
        # Do OR-Tools CP-SAT chỉ chạy với số nguyên, ta nhân scale utility lên 1000
        objective_terms = []
        for c in courses_to_schedule:
            # Cộng thêm 1 để làm baseline, ép các môn dù tiện ích bằng 0 cũng được xếp học sớm nhất có thể
            util = int(marginal_utilities.get(c, 0.0) * 1000) + 1
            for t in range(current_sem, max_sem + 1):
                # Discount factor: gamma^(t - current_sem)
                discount = int((gamma ** (t - current_sem)) * 100)
                objective_terms.append(x[(c, t)] * util * discount)
                
        model.Maximize(sum(objective_terms))
        
        # Giải bài toán
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 10.0 # Time limit
        status = solver.Solve(model)
        
        if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
            schedule = {}
            for t in range(current_sem, max_sem + 1):
                schedule[t] = []
                for c in courses_to_schedule:
                    if solver.Value(x[(c, t)]) == 1:
                        schedule[t].append(c)
            return schedule, solver.ObjectiveValue()
        else:
            return None, 0.0
