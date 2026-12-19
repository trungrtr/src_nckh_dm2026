from typing import Dict, List, Set, Tuple
from .models import StudentProfile, NhomHocPhan, HocPhan

def _add_credits_to_group_and_parents(nhom_id: str, credits: float, ctdt: Dict[str, NhomHocPhan], tc_da_co: Dict[str, float]):
    current_id = nhom_id
    while current_id in ctdt:
        tc_da_co[current_id] += credits
        parent_id = ctdt[current_id].parent_group_id
        if parent_id and parent_id != current_id:
            current_id = parent_id
        else:
            break

def build_candidate_pool(
    student: StudentProfile,
    ctdt: Dict[str, NhomHocPhan],
    all_courses: Dict[str, HocPhan],
) -> Tuple[List[str], Dict[str, str]]:
    """
    T toAn bT danh mc, l?c ra cAc mA'n h?c hp l (eligible).
    Tr v?: (danh sAch eligible ma_hoc_phan, t `in lA? do b< loi)
    """
    completed = set(student.hoc_phan_da_hoc)
    ineligible_reasons = {}
    
    # 1. Tnh ton tn ch C c theo nhm
    tc_da_co = {nhom_id: 0.0 for nhom_id in ctdt.keys()}
    for ma in completed:
        if ma in all_courses:
            nhom_id = all_courses[ma].ma_nhom
            _add_credits_to_group_and_parents(nhom_id, all_courses[ma].so_tin_chi, ctdt, tc_da_co)

    initial_candidates = set()
    for ma, course in all_courses.items():
        # CHECK 1 - Cha hc qua
        if ma in completed:
            ineligible_reasons[ma] = "Đã học"
            continue
            
        nhom_id = course.ma_nhom
        if not nhom_id or nhom_id not in ctdt:
            ineligible_reasons[ma] = "Không thuộc CTĐT"
            continue
            
        # Kiểm tra nhóm tự chọn đã đủ tín chỉ chưa
        is_group_full = False
        current_id = nhom_id
        while current_id in ctdt:
            curr_nhom = ctdt[current_id]
            if tc_da_co[current_id] >= curr_nhom.tin_chi_yeu_cau:
                if curr_nhom.loai_nhom == "TU_CHON":
                    is_group_full = True
                    break
            parent_id = curr_nhom.parent_group_id
            if parent_id and parent_id != current_id:
                current_id = parent_id
            else:
                break
                
        if is_group_full:
            ineligible_reasons[ma] = "Nhóm tự chọn đã đủ tín chỉ"
            continue
            
        initial_candidates.add(ma)

    # Bỏ CHECK 2 & 3 (Prerequisite & Co-requisite) ở đây vì V2 là Multi-Semester Planner
    # Các điều kiện Tiên quyết/Song hành sẽ được DAG và sequencing.py xử lý xếp thứ tự.
    
    return list(initial_candidates), ineligible_reasons
