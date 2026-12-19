from typing import Dict, List, Tuple
from .models import Roadmap, HocPhan, SemesterWithContext

def validate_roadmap(
    roadmap: Roadmap,
    all_courses: Dict[str, HocPhan],
    ctdt: Dict[str, dict] = None
) -> Tuple[bool, List[str]]:
    """
    Kiểm tra lộ trình sau khi đã generate xong.
    Trả về (is_valid, danh sách lỗi/cảnh báo)
    """
    errors = []
    cumulative_completed = set(roadmap.ma_sv) # Sẽ cộng dồn các môn, nhưng khởi tạo tạm bỏ qua môn đã học trước đó để simplify
    
    # Ở phiên bản đầy đủ, ta cần load lại student profile để lấy `hoc_phan_da_hoc`
    # Tuy nhiên, ta có thể kiểm tra tính hợp lệ tuyến tính của các học kỳ
    completed_so_far = set()
    
    for semester_plan in roadmap.lo_trinh:
        hk = semester_plan.hoc_ky
        this_hk_courses = {p.ma_hoc_phan for p in semester_plan.placements}

        for placement in semester_plan.placements:
            course = all_courses.get(placement.ma_hoc_phan)
            if not course:
                continue

            # ── CHECK 1: Tiên quyết ─────────────────────────
            for prereq in course.tien_quyet:
                # Nếu prereq không có trong số đã học ở các kỳ TRƯỚC
                if prereq not in completed_so_far:
                    # Chú ý: Ở đây ta đang giả định completed_so_far đã bao gồm cả các môn SV đã học từ đầu.
                    # Trong logic đầy đủ ở api.py, cumulative_completed sẽ được init với student.hoc_phan_da_hoc.
                    errors.append(
                        f"HK{hk} | {course.ten_hoc_phan}: "
                        f"Môn tiên quyết '{prereq}' chưa được hoàn thành trước đó."
                    )

            # ── CHECK 2: Song hành ──────────────────────────
            for sh in course.song_hanh:
                if sh not in this_hk_courses and sh not in completed_so_far:
                    errors.append(
                        f"HK{hk} | {course.ten_hoc_phan}: "
                        f"Môn song hành '{sh}' không có trong cùng học kỳ."
                    )

            # ── CHECK 3: Tín chỉ học kỳ không vượt giới hạn ─
            if semester_plan.tong_tin_chi > 22:
                # Cảnh báo mềm
                errors.append(
                    f"CẢNH BÁO HK{hk}: Vượt giới hạn TC ({semester_plan.tong_tin_chi}/22)."
                )

        completed_so_far.update(this_hk_courses)

    # ── CHECK 4: Tổng TC đủ yêu cầu ────────────────────────
    if roadmap.tong_tin_chi_goi_y < roadmap.tong_tin_chi_yeu_cau:
        errors.append(
            f"Tổng số tín chỉ dự kiến ({roadmap.tong_tin_chi_goi_y}) "
            f"ít hơn yêu cầu tốt nghiệp ({roadmap.tong_tin_chi_yeu_cau})."
        )

    # ── CHECK 5: Nhóm học phần bắt buộc đủ TC ──────────────
    if roadmap.nhom_thieu_tc:
        errors.extend(roadmap.nhom_thieu_tc)

    # Nếu chỉ có cảnh báo "CẢNH BÁO", lộ trình vẫn có thể valid.
    is_valid = not any(not err.startswith("CẢNH BÁO") for err in errors)
    return is_valid, errors
