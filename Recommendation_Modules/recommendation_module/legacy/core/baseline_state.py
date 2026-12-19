from typing import List, Set, Dict

def compute_baseline_state(passed_courses: List[str], all_courses: Dict[str, dict], elective_groups: Dict[str, dict] = None, ma_ctdt: str = None) -> List[str]:
    """
    Tính trạng thái nền C ∪ M.
    C: Tập hợp các môn học sinh viên đã thi đạt (passed_courses).
    M: Tập hợp các môn học bắt buộc trong CTĐT nhưng sinh viên CHƯA học.
    
    Args:
        passed_courses: Danh sách mã môn sinh viên đã qua.
        all_courses: Dictionary tất cả các môn trong chương trình (từ parser).
        elective_groups: Các nhóm học phần để xác định CTDT của môn.
        ma_ctdt: Mã chương trình đào tạo của sinh viên.
        
    Returns:
        Danh sách các mã môn tạo thành trạng thái nền C ∪ M.
    """
    C = set(passed_courses)
    
    # Môn bắt buộc là những môn có loai_hoc_phan == 'bat_buoc' và thuộc ma_ctdt
    mandatory_courses = set()
    for ma_hp, info in all_courses.items():
        if info.get('loai_hoc_phan') == 'bat_buoc':
            if ma_ctdt and elective_groups:
                groups = info.get('ma_nhom', [])
                # Nếu môn có nhóm, kiểm tra nhóm đó có thuộc CTDT hay không
                if groups:
                    belongs_to_ctdt = False
                    for grp in groups:
                        if grp in elective_groups and elective_groups[grp].get('ma_ctdt') == ma_ctdt:
                            belongs_to_ctdt = True
                            break
                    if not belongs_to_ctdt:
                        continue # Bỏ qua môn bắt buộc của CTDT khác
            mandatory_courses.add(ma_hp)
    
    # M = Các môn bắt buộc nhưng chưa học
    M = mandatory_courses - C
    
    # State = C ∪ M
    state = C.union(M)
    return list(state)
