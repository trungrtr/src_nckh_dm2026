import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data.parser import (
    load_nhom_hoc_phan_csv, 
    load_hoc_phan_csv,
    load_score_matrix_csv,
    load_kg_relations_csv
)
from core.models import StudentProfile
from api import recommend, export_roadmap_to_json

def run_real_data():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    compgcn_raw = os.path.join(base_dir, "COMPGCN", "raw_data")
    embedding_raw = os.path.join(base_dir, "embedding_module", "data", "raw")
    
    # Paths
    nhom_csv = os.path.join(compgcn_raw, "NhomHocPhan.csv")
    hocphan_compgcn_csv = os.path.join(compgcn_raw, "HocPhan.csv")
    hocphan_emb_csv = os.path.join(embedding_raw, "HocPhan.csv")
    belongs_to_csv = os.path.join(compgcn_raw, "rel_BELONGS_TO.csv")
    
    # Tạm tạo một score matrix mock vì chúng ta chưa có score thực sự từ mô hình cho Career
    # Thường thì sẽ load từ 1 file score_matrix.csv
    # Ở đây tôi tạo một file mock nhỏ nếu nó không tồn tại để test code không bị crash
    score_matrix = {
        "BS6001": 80.0,
        "BS6038": 85.0,
        "SC6223": 90.0,
        "LP6010": 50.0
    }
    
    import random
    
    # 7480104 là Hệ thống thông tin
    ma_ctdt = "7480104"
    
    print(f"Đang load dữ liệu thật từ CSV cho CTĐT {ma_ctdt}...")
    ctdt = load_nhom_hoc_phan_csv(nhom_csv, ma_ctdt_filter=ma_ctdt)
    print(f" Đã load {len(ctdt)} nhóm học phần từ NhomHocPhan.csv")
    
    valid_groups = set(ctdt.keys())
    
    all_courses = load_hoc_phan_csv(
        compgcn_filepath=hocphan_compgcn_csv, 
        embedding_filepath=hocphan_emb_csv, 
        belongs_to_path=belongs_to_csv,
        valid_groups=valid_groups
    )
    
    # Lọc lại all_courses chỉ lấy những môn thuộc CTĐT này để tiết kiệm score matrix
    all_courses = {k: v for k, v in all_courses.items() if v.ma_nhom in valid_groups}
    print(f" Đã load {len(all_courses)} học phần thuộc CTĐT {ma_ctdt} từ HocPhan.csv")

    # Khởi tạo mô hình chấm điểm CareerScorer từ embedding_module
    embedding_scripts_dir = os.path.join(base_dir, "embedding_module", "scripts")
    if embedding_scripts_dir not in sys.path:
        sys.path.append(embedding_scripts_dir)
        
    try:
        from scoring_interface import CareerScorer
        print("Đang khởi tạo mô hình chấm điểm IWSPS (CareerScorer)...")
        scorer = CareerScorer(
            emb_dir=os.path.join(base_dir, "embedding_module", "data", "embeddings"),
            raw_dir=os.path.join(base_dir, "embedding_module", "data", "raw")
        )
        # URI của Data Engineer (Kỹ sư Dữ liệu)
        de_uri = "http://data.europa.eu/esco/occupation/custom-89786d348475e1b38e2ee9b1cb4186e6"
        score_matrix = scorer.get_career_scores(de_uri)
        print(" Đã tính toán xong điểm phù hợp cho nghề Data Engineer!")
    except Exception as e:
        print(f"Lỗi khi chạy CareerScorer: {e}. Fallback về random.")
        import random
        score_matrix = {ma: round(random.uniform(50.0, 95.0), 2) for ma in all_courses.keys()}
            
    kg_relations = {} # Tạm thời rỗng nếu chưa build graph
    
    # Khởi tạo sinh viên
    student = StudentProfile(
        ma_sv="SV001",
        nghe_nghiep_muc_tieu="Data Engineer",
        hoc_phan_da_hoc=[], # Chưa học môn nào
        tin_chi_da_tich_luy=0,
        hoc_ky_hien_tai=1,
        tc_toi_da_moi_hk=22 
    )
    
    # Chạy API Recommend
    print("\nĐang chạy thuật toán Recommend với dữ liệu thật...")
    result = recommend(student, ctdt, all_courses, kg_relations, score_matrix)
    
    print(f"Tổng số tín chỉ gợi ý: {result['summary']['tong_tin_chi']}")
    
    # Xuất ra file JSON
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "roadmap_output_real.json")
    export_roadmap_to_json(result, output_path)
    print(f"\nĐã xuất kết quả ra {output_path}")

if __name__ == '__main__':
    run_real_data()
