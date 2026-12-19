from typing import Dict, List, Set
from .models import StudentProfile, NhomHocPhan, HocPhan

def _add_credits_to_group_and_parents(nhom_id: str, credits: float, ctdt: Dict[str, NhomHocPhan], tc_da_co: Dict[str, float]):
    """Đệ quy cộng dồn tín chỉ cho nhóm hiện tại và tất cả các nhóm cha của nó."""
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
) -> List[str]:
    """
    Từ toàn bộ danh mục, lọc ra các môn học sinh viên còn phải học (chưa học & thuộc nhóm chưa đủ chỉ).
    Trả về danh sách mã học phần để đưa vào thuật toán Sequencing.
    """
    completed = set(student.hoc_phan_da_hoc)
    candidates = []

    # Tính toán số tín chỉ đã có cho từng nhóm
    tc_da_co = {nhom_id: 0.0 for nhom_id in ctdt.keys()}
    
    for ma in completed:
        if ma in all_courses:
            nhom_id = all_courses[ma].ma_nhom
            _add_credits_to_group_and_parents(nhom_id, all_courses[ma].so_tin_chi, ctdt, tc_da_co)

    for ma, course in all_courses.items():
        # ── FILTER 1: Đã hoàn thành ───────────────────────────────
        if ma in completed:
            continue
            
        nhom_id = course.ma_nhom
        if not nhom_id or nhom_id not in ctdt:
            continue
            
        nhom = ctdt[nhom_id]

        # ── FILTER 2: Giới hạn nhóm học phần ──────────────────────
        # Đối với các nhóm tự chọn, nếu đã đạt hoặc vượt tin_chi_yeu_cau thì không bắt buộc phải lấy thêm.
        # Tuy nhiên, nếu là môn tự chọn, nó có thể thuộc một nhóm con, ta phải kiểm tra xem cả nhóm con và nhóm cha
        # có bị "đầy" tín chỉ không.
        
        is_group_full = False
        current_id = nhom_id
        
        while current_id in ctdt:
            curr_nhom = ctdt[current_id]
            # Nếu nhóm này yêu cầu X tín chỉ mà sinh viên đã tích lũy >= X
            # (Và nhóm này là nhóm tự chọn hoặc nhóm con tự chọn, thì có nghĩa là đủ)
            # Đối với nhóm BAT_BUOC, thường yêu cầu phải học TẤT CẢ các môn trong nhóm, 
            # nhưng dựa theo schema mới: `tin_chi_yeu_cau` định nghĩa giới hạn cho cả tự chọn và bắt buộc.
            if tc_da_co[current_id] >= curr_nhom.tin_chi_yeu_cau:
                # Nếu đã đủ chỉ yêu cầu ở cấp này
                # Đặc biệt với tự chọn, đủ chỉ nghĩa là không cần thêm.
                if curr_nhom.loai_nhom == "TU_CHON":
                    is_group_full = True
                    break
            
            parent_id = curr_nhom.parent_group_id
            if parent_id and parent_id != current_id:
                current_id = parent_id
            else:
                break
                
        if is_group_full:
            continue

        candidates.append(ma)

    return candidates
