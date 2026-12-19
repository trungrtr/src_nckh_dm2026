from typing import Dict, Any
from core.models import (
    StudentProfile, NhomHocPhan, HocPhan, 
    Roadmap, SequencingOutput
)
from core.filters import build_candidate_pool
from core.sequencing import build_constraint_dag, assign_semesters
from core.validator import validate_roadmap
from data.scorer import get_score_matrix

def recommend(
    student_profile: StudentProfile,
    ctdt: Dict[str, NhomHocPhan],
    all_courses: Dict[str, HocPhan],
    kg_relations: Dict,
    score_matrix: Dict[str, float]
) -> Dict[str, Any]:
    """
    Entry point chính thức của Module Recommendation.
    Thực hiện theo tiến trình:
    1. Filter ứng viên (Candidate Pool)
    2. Xây dựng đồ thị ràng buộc (Constraint DAG)
    3. Topological Sort & Bin Packing (Sequencing)
    4. Validation
    5. Xuất kết quả GraphRAG Format
    """
    
    # 1. Lọc môn học khả dụng
    candidates = build_candidate_pool(student_profile, ctdt, all_courses)
    
    if not candidates:
        return {
            "roadmap": None,
            "is_valid": True,
            "errors": ["Sinh viên đã hoàn thành tất cả môn học."],
            "summary": {"is_valid": True}
        }
        
    # 2. Xây dựng Đồ thị Ràng buộc (Constraint DAG)
    G, constraint_edges = build_constraint_dag(
        candidates=candidates,
        all_courses=all_courses,
        completed=student_profile.hoc_phan_da_hoc,
        kg_relations=kg_relations,
        score_matrix=score_matrix
    )
    
    # 3. Phân công vào Học kỳ (Sequencing)
    semester_plans = assign_semesters(
        G=G,
        all_courses=all_courses,
        score_matrix=score_matrix,
        student=student_profile,
        constraint_edges=constraint_edges,
        kg_relations=kg_relations,
        ctdt=ctdt,
        tc_per_sem=student_profile.tc_toi_da_moi_hk
    )
    
    # 4. Thống kê và Cảnh báo Nhóm học phần
    completed = set(student_profile.hoc_phan_da_hoc)
    for p in semester_plans:
        completed.update(course.ma_hoc_phan for course in p.placements)
        
    nhom_thieu = []
    tong_tc_yeu_cau = sum(nhom.tin_chi_yeu_cau for nhom in ctdt.values() if nhom.loai_nhom == "BAT_BUOC" and not nhom.parent_group_id)
    tong_tc_goi_y = sum(p.tong_tin_chi for p in semester_plans)
    
    # Tính coverage
    coverage_score = 0.0
    if score_matrix:
        coverage = [s for s in score_matrix.values() if s >= 50.0]
        coverage_score = round(len(coverage) / len(score_matrix) * 100, 2)

    roadmap = Roadmap(
        ma_sv=student_profile.ma_sv,
        nghe_nghiep_muc_tieu=student_profile.nghe_nghiep_muc_tieu,
        lo_trinh=semester_plans,
        tong_tin_chi_goi_y=tong_tc_goi_y,
        tong_tin_chi_yeu_cau=tong_tc_yeu_cau,
        coverage_score=coverage_score,
        nhom_thieu_tc=nhom_thieu,
        is_valid=True
    )
    
    # 5. Kiểm duyệt lộ trình (Validation)
    is_valid, errors = validate_roadmap(roadmap, all_courses, ctdt)
    roadmap.is_valid = is_valid
    
    # 6. Đóng gói Summary
    diem_tb = 0
    if semester_plans:
        career_placements = [pl for p in semester_plans for pl in p.placements if not is_general_course(pl.ma_hoc_phan, pl.ten_hoc_phan)]
        total_placements = len(career_placements)
        total_score = sum(pl.career_score for pl in career_placements)
        diem_tb = round(total_score / total_placements, 2) if total_placements > 0 else 0
        
    summary = {
        "tong_hoc_ky_goi_y": max([p.hoc_ky for p in semester_plans], default=0),
        "tong_tin_chi": tong_tc_goi_y,
        "diem_career_trung_binh": diem_tb,
        "is_valid": is_valid
    }
    
    return {
        "roadmap": roadmap,
        "is_valid": is_valid,
        "errors": errors,
        "summary": summary
    }


def is_general_course(ma_hoc_phan: str, ten_hoc_phan: str) -> bool:
    """Xác định các môn học đại cương không tính điểm chuyên ngành (Quốc phòng, Thể chất, Ngoại ngữ, Triết, Xã hội)"""
    ma_upper = ma_hoc_phan.upper()
    if ma_upper.startswith(("PE", "FL", "SL", "LP", "DC", "QP", "SS")):
        return True
    
    keywords = ["thể chất", "ngoại ngữ", "tiếng", "triết học", "quân sự", "quốc phòng", "mác-lênin", "xã hội", "tư tưởng"]
    name_lower = ten_hoc_phan.lower()
    return any(kw in name_lower for kw in keywords)


def export_roadmap_to_json(result_dict: Dict[str, Any], filepath: str):
    """
    Xuất kết quả lộ trình ra file JSON theo từng kỳ.
    Các môn đại cương sẽ không hiển thị điểm phù hợp.
    """
    import json
    roadmap: Roadmap = result_dict["roadmap"]
    
    export_data = {
        "ma_sv": roadmap.ma_sv,
        "nghe_nghiep_muc_tieu": roadmap.nghe_nghiep_muc_tieu,
        "trang_thai": "HỢP LỆ" if result_dict["is_valid"] else "KHÔNG HỢP LỆ",
        "tong_hoc_ky": result_dict["summary"]["tong_hoc_ky_goi_y"],
        "tong_tin_chi": result_dict["summary"]["tong_tin_chi"],
        "diem_phu_hop_trung_binh": result_dict["summary"]["diem_career_trung_binh"],
        "lo_trinh": []
    }
    
    for plan in roadmap.lo_trinh:
        sem_data = {
            "hoc_ky": plan.hoc_ky,
            "tong_tin_chi_ky_nay": plan.tong_tin_chi,
            "chu_de_hoc_ky": plan.semester_theme,
            "mon_hoc": []
        }
        
        for p in plan.placements:
            if is_general_course(p.ma_hoc_phan, p.ten_hoc_phan):
                sem_data["mon_hoc"].append({
                    "ma_hoc_phan": p.ma_hoc_phan,
                    "ten_hoc_phan": p.ten_hoc_phan,
                    "ly_do": "Môn học khối kiến thức chung/đại cương bắt buộc theo chuẩn CTĐT."
                })
            else:
                sem_data["mon_hoc"].append({
                    "ma_hoc_phan": p.ma_hoc_phan,
                    "ten_hoc_phan": p.ten_hoc_phan,
                    "diem_phu_hop": round(p.career_score, 2),
                    "ly_do": p.primary_reason()
                })
                
        export_data["lo_trinh"].append(sem_data)
        
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, ensure_ascii=False, indent=4)
    print(f"Đã xuất lộ trình học tập ra file: {filepath}")


