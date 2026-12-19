import numpy as np
from typing import Dict, List, Tuple
from .base import BaseScorer

class GapScorer(BaseScorer):
    """
    Gap-based Scorer: Đánh giá môn học dựa trên lượng kỹ năng mới 
    môn học đó mang lại (Skill Gap) so với trạng thái nền C ∪ M.
    """
    def __init__(self, p_c_k: Dict[Tuple[str, str], float], d_t_k: Dict[Tuple[str, str], float]):
        self.p_c_k = p_c_k
        self.d_t_k = d_t_k
        
        # Tiền xử lý để vector hoá
        self._build_matrices()

    def _build_matrices(self):
        """Chuyển đổi dictionary thành ma trận numpy để tính toán nhanh."""
        # 1. Trích xuất danh sách duy nhất
        courses = set()
        skills = set()
        occupations = set()
        
        for c, k in self.p_c_k.keys():
            courses.add(c)
            skills.add(k)
        for t, k in self.d_t_k.keys():
            occupations.add(t)
            skills.add(k)
            
        self.course_list = list(courses)
        self.skill_list = list(skills)
        self.occ_list = list(occupations)
        
        self.c_to_idx = {c: i for i, c in enumerate(self.course_list)}
        self.k_to_idx = {k: i for i, k in enumerate(self.skill_list)}
        self.t_to_idx = {t: i for i, t in enumerate(self.occ_list)}
        
        # 2. Khởi tạo ma trận P (Courses x Skills)
        self.P = np.zeros((len(self.course_list), len(self.skill_list)))
        for (c, k), val in self.p_c_k.items():
            self.P[self.c_to_idx[c], self.k_to_idx[k]] = val
            
        # 3. Khởi tạo ma trận D (Occupations x Skills)
        self.D = np.zeros((len(self.occ_list), len(self.skill_list)))
        for (t, k), val in self.d_t_k.items():
            self.D[self.t_to_idx[t], self.k_to_idx[k]] = val

    def score_candidates(
        self, 
        target_career_id: str, 
        state_C: List[str] = None, 
        state_M: List[str] = None,
        **kwargs
    ) -> Dict[str, float]:
        """
        Tính điểm Gap-based bằng vector hóa.
        Delta(c) = sum_k d(t,k) * max(0, p(c,k) - p_base(k))
        """
        state_C = state_C or []
        state_M = state_M or []
        base_courses = set(state_C).union(set(state_M))
        
        if target_career_id not in self.t_to_idx:
            # Nghề nghiệp không có skill demand
            return {c: 0.0 for c in self.course_list}
            
        # 1. Lấy vector d_t
        t_idx = self.t_to_idx[target_career_id]
        d_t = self.D[t_idx, :]  # Shape: (num_skills,)
        
        # 2. Tính trạng thái nền p_base(k) = max_{c in C U M} p(c,k)
        base_indices = [self.c_to_idx[c] for c in base_courses if c in self.c_to_idx]
        if base_indices:
            P_base = self.P[base_indices, :] # Shape: (len(base_indices), num_skills)
            p_base_k = np.max(P_base, axis=0) # Shape: (num_skills,)
        else:
            p_base_k = np.zeros(len(self.skill_list))
            
        # 3. Tính lượng gia tăng: P_gap = max(0, P - p_base_k)
        # P có shape (num_courses, num_skills), p_base_k sẽ tự động broadcast
        P_gap = np.maximum(0, self.P - p_base_k)
        
        # 4. Tính điểm tổng: Delta = P_gap @ d_t
        delta_scores = P_gap @ d_t # Shape: (num_courses,)
        
        # 5. Chuyển kết quả về dictionary
        result = {}
        for idx, c in enumerate(self.course_list):
            result[c] = round(float(delta_scores[idx]), 4)
        return result

    def calculate_alignment_score(self, target_career_id: str, state_C: List[str]) -> float:
        """
        Tính mức độ phù hợp (alignment score) của sinh viên hiện tại đối với nghề mục tiêu.
        Đo lường bao nhiêu phần trăm skill demand của nghề đã được cover bởi các môn đã học (C).
        """
        if target_career_id not in self.t_to_idx or not state_C:
            return 0.0
            
        t_idx = self.t_to_idx[target_career_id]
        d_t = self.D[t_idx, :]
        
        total_demand = np.sum(d_t)
        if total_demand == 0:
            return 0.0
            
        base_indices = [self.c_to_idx[c] for c in state_C if c in self.c_to_idx]
        if not base_indices:
            return 0.0
            
        P_base = self.P[base_indices, :]
        p_base_k = np.max(P_base, axis=0) # Kỹ năng mà SV đã có
        
        # Covered demand = min(demand, p_base_k * demand) -> actually, if d_t > 0, we count how much of it is covered.
        # Hoặc đơn giản là tổng các d_t được thỏa mãn bởi p_base_k.
        covered_demand = np.sum(d_t * p_base_k)
        
        return round(float(covered_demand / total_demand) * 100, 2)
