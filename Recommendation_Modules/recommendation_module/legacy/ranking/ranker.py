from typing import Dict, List, Tuple
import numpy as np

class Ranker:
    """
    Xếp hạng, chuẩn hóa và phân nhóm các ứng viên.
    """
    def __init__(self, all_courses: Dict[str, dict], elective_groups: Dict[str, dict]):
        self.all_courses = all_courses
        self.elective_groups = elective_groups

    def normalize_scores(self, scores: Dict[str, float]) -> Dict[str, float]:
        """Chuẩn hóa điểm số về khoảng 0-100."""
        if not scores:
            return {}
        max_score = max(scores.values())
        if max_score <= 0:
            return {c: 0.0 for c in scores}
        return {c: round((s / max_score) * 100, 2) for c, s in scores.items()}

    def rank_candidates(self, raw_scores: Dict[str, float], locked_courses: Dict[str, str], passed_courses: List[str], ma_ctdt: str = None, exclude_groups: List[str] = None) -> List[dict]:
        """
        Xếp hạng môn học và phân nhóm theo nhóm tự chọn.
        
        Args:
            raw_scores: Điểm số của từng môn từ Scorer.
            locked_courses: Dict lý do khóa môn học.
            passed_courses: Danh sách môn đã học.
            ma_ctdt: Mã CTDT.
            exclude_groups: Các nhóm cần loại bỏ hoàn toàn.
            
        Returns:
            List các nhóm tự chọn, mỗi nhóm chứa metadata và danh sách học phần.
        """
        exclude_groups = exclude_groups or []
        
        # 1. Chuẩn hóa
        norm_scores = self.normalize_scores(raw_scores)
        
        # 2. Phân nhóm
        groups_map = {}
        
        # Duyệt qua TẤT CẢ các môn thay vì chỉ candidates
        for c, info in self.all_courses.items():
            if info.get('loai_hoc_phan') == 'bat_buoc':
                continue
                
            # KHÔNG lấy các môn ngoại trừ (Ngôn ngữ, Thể chất, Lịch sử...)
            EXCLUDED_PREFIXES = ("PE", "LS", "DC", "FL", "SL", "LP")
            if c.startswith(EXCLUDED_PREFIXES):
                continue
                
            groups = info.get('ma_nhom', [])
            if not groups:
                continue
                
            status = "valid"
            reason = ""
            if c in passed_courses:
                status = "passed"
                reason = "Đã hoàn thành."
            elif c in locked_courses:
                status = "locked"
                reason = locked_courses[c]
            
            for group_id in groups:
                if group_id not in self.elective_groups:
                    continue
                    
                # Chỉ lọc các group thuộc ma_ctdt
                if ma_ctdt and self.elective_groups[group_id].get('ma_ctdt') != ma_ctdt:
                    continue
                    
                # Bỏ qua hoàn toàn nếu nhóm này nằm trong cấu hình exclude
                if any(exc_grp in group_id for exc_grp in exclude_groups):
                    continue
                
                if group_id not in groups_map:
                    groups_map[group_id] = []
                    
                # Môn khóa/passed thì điểm = 0
                diem_tho = raw_scores.get(c, 0.0) if status == "valid" else 0.0
                diem_chuan_hoa = norm_scores.get(c, 0.0) if status == "valid" else 0.0
                
                groups_map[group_id].append({
                    'ma_hoc_phan': c,
                    'ten_hoc_phan': info.get('ten_hoc_phan', ''),
                    'so_tin_chi': info.get('so_tin_chi', 0),
                    'diem_tho': diem_tho,
                    'diem_chuan_hoa': diem_chuan_hoa,
                    'status': status,
                    'ly_do': reason
                })
            
        # 4. Xếp hạng trong từng nhóm
        result = []
        for group_id, items in groups_map.items():
            def sort_key(x):
                status_order = {"valid": 0, "locked": 1, "passed": 2}
                return (status_order[x['status']], -x['diem_tho'], x['ma_hoc_phan'])
                
            items.sort(key=sort_key)
            
            # Thêm hạng
            rank = 1
            for item in items:
                if item['status'] == 'valid':
                    item['hang'] = rank
                    rank += 1
                else:
                    item['hang'] = None
                
            # Thông tin nhóm
            group_info = self.elective_groups.get(group_id, {})
            result.append({
                "ma_nhom": group_id,
                "ten_nhom": group_info.get("ten_nhom", "Tự chọn tự do"),
                "tin_chi_yeu_cau": group_info.get("tin_chi_yeu_cau", 0.0),
                "hoc_phan": items
            })
            
        # Sort result by ma_nhom
        result.sort(key=lambda x: x["ma_nhom"])
        return result
