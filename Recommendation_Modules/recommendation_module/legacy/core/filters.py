from typing import List, Dict, Tuple
import networkx as nx

class CourseFilter:
    def __init__(self, all_courses: Dict[str, dict], elective_groups: Dict[str, dict], prerequisite_graph: nx.DiGraph, filter_config: dict = None):
        self.all_courses = all_courses
        self.elective_groups = elective_groups
        self.G = prerequisite_graph
        self.filter_config = filter_config or {}
        self.excluded_prefixes = tuple(self.filter_config.get("excluded_course_prefixes", ["PE", "LS", "DC", "FL", "SL", "LP"]))
        self.excluded_course_ids = set(self.filter_config.get("excluded_course_ids", []))
        self.global_excluded_groups = set(self.filter_config.get("excluded_groups", []))

    def filter_candidates(self, passed_courses: List[str], ma_ctdt: str = None, exclude_groups: List[str] = None) -> Tuple[List[str], Dict[str, str]]:
        """
        Lọc danh sách các môn có thể đăng ký (Ứng viên).
        Trọng tâm:
        - Loại môn đã học.
        - Loại môn chưa đủ tiên quyết.
        - Loại nhóm tự chọn đã đủ tín chỉ (tuỳ chọn, tạm bỏ qua hoặc kiểm tra).
        
        Returns:
            candidates: Danh sách mã môn hợp lệ.
            locked_reasons: Dict lưu lý do khoá của các môn không hợp lệ (để giải thích UI).
        """
        exclude_groups = (exclude_groups or []) + list(self.global_excluded_groups)
        passed_set = set(passed_courses)
        candidates = []
        locked_reasons = {}

        # Tính tổng tín chỉ đã học cho mỗi nhóm tự chọn
        group_credits_earned = {}
        for c in passed_set:
            info = self.all_courses.get(c)
            if info and info['ma_nhom']:
                for grp in info['ma_nhom']:
                    group_credits_earned[grp] = group_credits_earned.get(grp, 0) + info['so_tin_chi']

        for c_id, info in self.all_courses.items():
            # 1. Loại bỏ các môn không thuộc phạm vi gợi ý (Thể chất, Quốc phòng, Lịch sử, Ngoại ngữ...)
            if c_id.startswith(self.excluded_prefixes):
                locked_reasons[c_id] = "Môn học ngoại trừ (không tính chuyên môn)."
                continue
                
            if c_id in self.excluded_course_ids:
                locked_reasons[c_id] = "Môn học bị loại trừ theo cấu hình filter."
                continue
                
            # 2. Chỉ chấm điểm đề xuất cho các môn tự chọn
            if info.get('loai_hoc_phan', 'bat_buoc') == 'bat_buoc':
                locked_reasons[c_id] = "Môn học bắt buộc (không xếp hạng tự chọn)."
                continue

            groups = info.get('ma_nhom', [])
            
            # Kiểm tra xem có nằm trong exclude_groups không
            if groups and any(exc_grp in grp for grp in groups for exc_grp in exclude_groups):
                locked_reasons[c_id] = f"Nhóm học phần bị loại trừ khỏi cấu hình."
                continue
                
            # Kiểm tra CTDT
            valid_groups = groups
            if ma_ctdt and groups:
                belongs_to_ctdt = False
                valid_groups = []
                for grp in groups:
                    if grp in self.elective_groups and self.elective_groups[grp].get('ma_ctdt') == ma_ctdt:
                        belongs_to_ctdt = True
                        valid_groups.append(grp)
                if not belongs_to_ctdt:
                    locked_reasons[c_id] = f"Không thuộc CTDT {ma_ctdt}."
                    continue
            
            # 3. Đã học
            if c_id in passed_set:
                locked_reasons[c_id] = "Đã hoàn thành."
                continue
                
            # 4. Đủ tín chỉ nhóm tự chọn
            if valid_groups:
                all_groups_full = True
                reasons = []
                for grp in valid_groups:
                    if grp in self.elective_groups:
                        req_credits = self.elective_groups[grp]['tin_chi_yeu_cau']
                        earned = group_credits_earned.get(grp, 0)
                        if earned < req_credits or req_credits == 0:
                            all_groups_full = False
                            break
                        else:
                            reasons.append(f"{grp} đủ {req_credits} TC")
                    else:
                        all_groups_full = False
                        break
                        
                if all_groups_full and len(valid_groups) > 0:
                    locked_reasons[c_id] = f"Đã đủ tín chỉ: {', '.join(reasons)}"
                    continue

            # 3. Tiên quyết
            # Kiểm tra xem tất cả môn tiên quyết (nếu có) đã nằm trong passed_set chưa
            missing_prereqs = []
            if c_id in self.G:
                # Tiền bối trong đồ thị (in-edges)
                prereqs = list(self.G.predecessors(c_id))
                missing_prereqs = [p for p in prereqs if p not in passed_set]
                
            if missing_prereqs:
                locked_reasons[c_id] = f"Thiếu tiên quyết: {', '.join(missing_prereqs)}."
                continue

            candidates.append(c_id)

        return candidates, locked_reasons
