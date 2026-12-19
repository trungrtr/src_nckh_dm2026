import json
import sys
import os

# Thêm path để import
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.models import StudentProfile, NhomHocPhan, HocPhan
from api import recommend, export_roadmap_to_json

def run_test():
    # 1. Tạo Student Profile (Bắt đầu từ HK1)
    student = StudentProfile(
        ma_sv="SV001",
        nghe_nghiep_muc_tieu="Data Engineer",
        hoc_phan_da_hoc=[], # Chưa học môn nào
        tin_chi_da_tich_luy=0,
        hoc_ky_hien_tai=1,
        tc_toi_da_moi_hk=10 # Để 10 TC/kỳ để hệ thống dàn mỏng ra nhiều học kỳ cho dễ xem kết quả
    )

    # 2. Tạo Mock CTĐT
    ctdt = {
        "N1": NhomHocPhan("N1", "Đại cương", 10, 10, True),
        "N2": NhomHocPhan("N2", "Cơ sở ngành", 15, 15, True),
        "N3": NhomHocPhan("N3", "Chuyên ngành (Tự chọn)", 12, 18, True) # Yêu cầu 12 TC, có sẵn 18 TC để hệ thống tự lọc
    }

    # 3. Tạo Mock Môn Học
    all_courses = {
        # N1: 10 TC (Đại cương)
        "MATH101": HocPhan("MATH101", "Giải tích 1", 3, 1, "bat_buoc", "N1", [], []),
        "PROG101": HocPhan("PROG101", "Lập trình cơ bản", 3, 1, "bat_buoc", "N1", [], []),
        "PE101": HocPhan("PE101", "Giáo dục thể chất", 2, 1, "bat_buoc", "N1", [], []),
        "ENG101": HocPhan("ENG101", "Tiếng Anh 1", 2, 1, "bat_buoc", "N1", [], []),
        
        # N2: 15 TC (Cơ sở ngành)
        "PROG102": HocPhan("PROG102", "Lập trình Python", 3, 2, "bat_buoc", "N2", ["PROG101"], []),
        "DB101": HocPhan("DB101", "Cơ sở dữ liệu", 4, 3, "bat_buoc", "N2", ["PROG101"], ["DB101_LAB"]),
        "DB101_LAB": HocPhan("DB101_LAB", "Thực hành CSDL", 1, 3, "bat_buoc", "N2", [], []),
        "DATA201": HocPhan("DATA201", "Phân tích dữ liệu", 3, 4, "bat_buoc", "N2", ["DB101", "PROG102"], []),
        "SYS101": HocPhan("SYS101", "Kiến trúc máy tính", 4, 2, "bat_buoc", "N2", [], []),
        
        # N3: 18 TC (Chuyên ngành - Yêu cầu 12 TC) -> Hệ thống sẽ bỏ 6 TC điểm thấp nhất
        "DE301": HocPhan("DE301", "Kho dữ liệu (Data Warehouse)", 3, 5, "tu_chon", "N3", ["DB101"], []),
        "DE302": HocPhan("DE302", "Hệ thống Big Data", 3, 6, "tu_chon", "N3", ["DATA201", "DE301"], []),
        "CLOUD101": HocPhan("CLOUD101", "Điện toán đám mây", 3, 5, "tu_chon", "N3", ["PROG102"], []),
        "ML101": HocPhan("ML101", "Machine Learning", 3, 6, "tu_chon", "N3", ["DATA201"], []),
        "WEB101": HocPhan("WEB101", "Lập trình Web", 3, 5, "tu_chon", "N3", ["PROG101"], []),
        "MOBILE101": HocPhan("MOBILE101", "Lập trình Di động", 3, 5, "tu_chon", "N3", ["PROG101"], [])
    }

    # 4. Tạo Mock Score Matrix cho "Data Engineer"
    score_matrix = {
        "MATH101": 15.0,
        "PROG101": 50.0, 
        "PE101": 0.0,
        "ENG101": 0.0,
        "PROG102": 75.0, 
        "DB101": 95.0,
        "DB101_LAB": 90.0,
        "DATA201": 85.0,
        "SYS101": 30.0,
        
        # Môn chuyên ngành: Hệ thống sẽ chọn 4 môn điểm cao nhất (12 TC), bỏ 2 môn điểm thấp
        "DE301": 100.0,      # Được chọn
        "DE302": 100.0,      # Được chọn
        "CLOUD101": 90.0,    # Được chọn
        "ML101": 85.0,       # Được chọn
        "WEB101": 20.0,      # BỊ LOẠI
        "MOBILE101": 10.0    # BỊ LOẠI
    }

    # 5. Tạo Mock KG Relations (Mối quan hệ HOC_TRUOC, BO_TRO)
    kg_relations = {
        ("MATH101", "DATA201"): "HOC_TRUOC",  # Toán là nền cho phân tích DL
        ("DB101", "PROG102"): "BO_TRO",       # CSDL bổ trợ cho lập trình Python
    }
    
    # Mock skills logic for Pairings/Dependencies
    kg_relations["DB101"] = {"teaches_skills": ["SQL", "Data Modeling"]}
    kg_relations["DB101_LAB"] = {"teaches_skills": ["SQL", "Querying"]}
    kg_relations["DE301"] = {"teaches_skills": ["Data Modeling", "ETL"]}

    # Chạy API Recommend
    print(f"Đang chạy Phase 3 Recommendation cho sinh viên bắt đầu từ HK{student.hoc_ky_hien_tai}...")
    result = recommend(student, ctdt, all_courses, kg_relations, score_matrix)
    
    # In kết quả
    roadmap = result["roadmap"]
    print(f"\n{'='*60}")
    print(f" LỘ TRÌNH HỌC TẬP - {student.nghe_nghiep_muc_tieu.upper()} ".center(60, '='))
    print(f"{'='*60}")
    print(f"Trạng thái: {'✅ HỢP LỆ' if result['is_valid'] else '❌ KHÔNG HỢP LỆ'}")
    if not result['is_valid']:
        print("Lỗi Validation:", result['errors'])
        
    print(f"Tổng số học kỳ cần học: {result['summary']['tong_hoc_ky_goi_y']}")
    print(f"Tổng số tín chỉ: {result['summary']['tong_tin_chi']}")
    print(f"Điểm độ phù hợp nghề (Career Score) trung bình: {result['summary']['diem_career_trung_binh']}\n")
    
    for plan in roadmap.lo_trinh:
        print(f"┌─ HỌC KỲ {plan.hoc_ky} ({plan.tong_tin_chi} Tín chỉ)")
        print(f"│  Chủ đề: {plan.semester_theme}")
        print(f"│")
        for p in plan.placements:
            print(f"│  ► [{p.career_score:5.1f}] {p.ten_hoc_phan} ({all_courses[p.ma_hoc_phan].so_tin_chi} TC)")
            print(f"│       Lý do: {p.primary_reason()}")
        
        if plan.pairings:
            print("│")
            print("│  [Ghép cặp môn khuyên dùng]")
            for pair in plan.pairings:
                print(f"│       • {all_courses[pair.course_a].ten_hoc_phan} & {all_courses[pair.course_b].ten_hoc_phan}:")
                print(f"│         {pair.explanation_vi}")
        print(f"└{'─'*58}\n")

    # Xuất ra file JSON
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "roadmap_output.json")
    export_roadmap_to_json(result, output_path)

if __name__ == '__main__':
    run_test()
