import json
from typing import List, Dict, Set

class EligibilityFilter:
    def __init__(self, academic_rules_path: str):
        with open(academic_rules_path, 'r', encoding='utf-8') as f:
            self.academic_rules = json.load(f)
            
        self.group_requirements = {}
        for req in self.academic_rules.get('group_requirements', []):
            self.group_requirements[req['group_id']] = req['required_credits']

    def get_eligible_candidates(self, 
                                current_courses: Set[str], 
                                course_group_map: Dict[str, str],
                                course_credits_map: Dict[str, int]) -> List[str]:
        """
        Lọc danh sách các môn Tự chọn hợp lệ chưa học.
        """
        # Tính toán số tín chỉ hiện tại đã học cho từng nhóm
        group_current_credits = {}
        for c in current_courses:
            grp = course_group_map.get(c)
            if grp:
                tc = course_credits_map.get(c, 0)
                group_current_credits[grp] = group_current_credits.get(grp, 0) + tc
                
        # Duyệt qua danh sách toàn bộ môn học, nếu môn chưa học và nhóm chưa đầy thì eligible
        eligible = []
        for c, grp in course_group_map.items():
            if c in current_courses:
                continue
            
            # Kiểm tra nhóm có đầy tín chỉ chưa
            required = self.group_requirements.get(grp, 0)
            current = group_current_credits.get(grp, 0)
            
            if current < required:
                eligible.append(c)
                
        return eligible
