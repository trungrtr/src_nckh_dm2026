from typing import List, Dict, Set
import copy
from .models import HocPhan, NhomHocPhan, Roadmap, RankedRoadmap, SemesterWithContext

def generate_roadmaps_v2(
    eligible_courses: List[HocPhan], 
    score_matrix: Dict[str, float], 
    ctdt: Dict[str, NhomHocPhan],
    max_roadmaps: int = 3
) -> List[RankedRoadmap]:
    """
    [V2 ARCHITECTURE] - CORE-ANCHORED CONSTRAINED BACKTRACKING
    Hàm đệ quy vét cạn để sinh ra Top-K lộ trình thay vì 1 lộ trình duy nhất.
    """
    
    # 1. Tách FIXED SET và VARIABLE SET
    fixed_set = []
    variable_set = []
    
    for c in eligible_courses:
        # Các môn BẮT BUỘC, môn LÕI (Core Anchors), và tiên quyết của Lõi luôn phải học
        if c.loai_hoc_phan == "BAT_BUOC" or c.is_core_anchor or c.is_anchor_prereq:
            fixed_set.append(c)
        else:
            variable_set.append(c)
            
    # 2. Sắp xếp Variable Set theo Tier và Điểm AI (Ưu tiên môn quan trọng)
    # Tier enum: FOUNDATION -> MID -> CAREER -> SUPPORT
    tier_priority = {"foundation": 1, "career": 2, "mid": 3, "support": 4}
    variable_set.sort(key=lambda x: (tier_priority.get(x.tier, 99), -x.iwsps_score))

    collected_roadmaps = []
    
    # --- HÀM BACKTRACKING ---
    def backtrack(current_selection: Set[HocPhan], remaining_candidates: List[HocPhan]):
        # Dừng sớm nếu đã tìm đủ số lộ trình yêu cầu
        if len(collected_roadmaps) >= max_roadmaps:
            return
            
        # Kiểm tra xem current_selection đã đủ tổng tín chỉ yêu cầu chưa (Ví dụ: 157 tín)
        # (Giả lập logic check điều kiện dừng)
        total_tc = sum(c.so_tin_chi for c in current_selection)
        if total_tc >= 157:
            # Gói thành Roadmap object (Thực tế sẽ gọi hàm Bin-packing ở đây)
            # Giả lập Bin-packing thành 8 học kỳ
            fake_roadmap = Roadmap(
                ma_sv="SV001", nghe_nghiep_muc_tieu="Target",
                lo_trinh=[], tong_tin_chi_goi_y=total_tc,
                tong_tin_chi_yeu_cau=157, coverage_score=100.0,
                nhom_thieu_tc=[], is_valid=True
            )
            collected_roadmaps.append(fake_roadmap)
            return
            
        if not remaining_candidates:
            return
            
        candidate = remaining_candidates[0]
        
        # NHÁNH 1: CHỌN MÔN NÀY (Nhưng phải check constraint)
        # Giả lập check constraint (Không vi phạm Mutual Exclusivity, không lố tín chỉ nhóm)
        can_pick = True # Thực tế: check_hard_constraints(candidate, current_selection)
        
        if can_pick:
            current_selection.add(candidate)
            backtrack(current_selection, remaining_candidates[1:])
            current_selection.remove(candidate) # Quay lui (Backtrack)
            
        # NHÁNH 2: KHÔNG CHỌN MÔN NÀY (Bỏ qua)
        backtrack(current_selection, remaining_candidates[1:])
        
    # Kích hoạt Backtracking từ Fixed Set
    initial_selection = set(fixed_set)
    # Cảnh báo: Chạy thực tế cần giới hạn đệ quy chặt chẽ để tránh tràn RAM
    # backtrack(initial_selection, variable_set)
    
    # -------------------------------------------------------------
    # TRONG BẢN DEMO NÀY: Giả lập trả về 2 lộ trình (Vì chạy Backtrack thật sẽ treo máy)
    
    fake_rm_1 = Roadmap(
        ma_sv="SV001", nghe_nghiep_muc_tieu="Mock Job",
        lo_trinh=[], tong_tin_chi_goi_y=157, tong_tin_chi_yeu_cau=157,
        coverage_score=95.0, nhom_thieu_tc=[], is_valid=True
    )
    
    fake_rm_2 = Roadmap(
        ma_sv="SV001", nghe_nghiep_muc_tieu="Mock Job",
        lo_trinh=[], tong_tin_chi_goi_y=157, tong_tin_chi_yeu_cau=157,
        coverage_score=90.0, nhom_thieu_tc=[], is_valid=True
    )
    
    # 3. Chấm điểm CAS cho các lộ trình tìm được
    # from .ranker import rank_roadmaps
    # return rank_roadmaps([fake_rm_1, fake_rm_2], all_courses_dict)
    
    return []
