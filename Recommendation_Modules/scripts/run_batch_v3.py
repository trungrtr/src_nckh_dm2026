import os
import sys
import glob
import json
import pandas as pd
import traceback

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(base_dir)
sys.path.append(os.path.join(base_dir, "recommender_module_v2"))

from recommender_module_v3.pipeline import RecommendationPipelineV3
from recommender_module_v2.data.parser import (
    load_nhom_hoc_phan_csv, 
    load_hoc_phan_csv
)
from utils.md_parser import parse_student_markdown
from utils.filter_utils import filter_out_unnecessary_courses

def load_occupations():
    occ_csv = os.path.join(base_dir, "embedding_module", "data", "raw", "NgheNghiepESCO.csv")
    df = pd.read_csv(occ_csv)
    df = df.head(30)
    occupations = []
    for _, row in df.iterrows():
        occupations.append({
            "uri": str(row['occupation_uri']),
            "name": str(row['job_title_vi']).replace("/", "-").replace("?", "")
        })
    return occupations

def run_batch_tests_v3():
    print("--- 1. INIT V3 PIPELINE ---")
    data_dir = os.path.join(base_dir, "recommender_module_v3", "data", "processed")
    rules_dir = os.path.join(base_dir, "recommender_module_v3", "rules")
    pipeline = RecommendationPipelineV3(data_dir, rules_dir)
    
    print("--- 2. LOADING BASE DATA & FILTERING ---")
    src_dir = os.path.dirname(base_dir)
    compgcn_raw = os.path.join(src_dir, "final_kg_export_data")
    embedding_raw = os.path.join(base_dir, "embedding_module", "data", "raw")
    ma_ctdts = {"HTTT": "7480104", "CNTT": "7480201"}
    
    # Precompute maps for each CTDT
    ctdt_maps = {}
    for ctdt_name, ma_ctdt in ma_ctdts.items():
        ctdt = load_nhom_hoc_phan_csv(os.path.join(compgcn_raw, "NhomHocPhan.csv"), ma_ctdt_filter=ma_ctdt)
        valid_groups = set(ctdt.keys())
        
        all_courses = load_hoc_phan_csv(
            compgcn_filepath=os.path.join(compgcn_raw, "HocPhan.csv"), 
            embedding_filepath=os.path.join(embedding_raw, "HocPhan.csv"), 
            belongs_to_path=os.path.join(compgcn_raw, "rel_BELONGS_TO.csv"),
            tien_quyet_path=os.path.join(compgcn_raw, "rel_TIEN_QUYET.csv"),
            valid_groups=valid_groups
        )
        
        # Filter groups
        all_courses = {k: v for k, v in all_courses.items() if v.ma_nhom in valid_groups}
        all_courses = filter_out_unnecessary_courses(all_courses)
        
        course_group_map = {k: v.ma_nhom for k, v in all_courses.items()}
        course_credits_map = {k: v.so_tin_chi for k, v in all_courses.items()}
        
        # Prerequisite edges
        prerequisite_edges = []
        df_tq = pd.read_csv(os.path.join(compgcn_raw, "rel_TIEN_QUYET.csv"))
        for _, row in df_tq.iterrows():
            c1 = str(row['source_id'])
            c2 = str(row['target_id'])
            if c1 in all_courses and c2 in all_courses:
                prerequisite_edges.append((c1, c2))
                
        ctdt_maps[ctdt_name] = {
            "group_map": course_group_map,
            "credits_map": course_credits_map,
            "prereq_edges": prerequisite_edges,
            "all_courses": all_courses
        }

    occupations = load_occupations()
    
    print("--- 3. RUNNING BATCH TEST ON STUDENT CASES (V3) ---")
    student_cases_dir = os.path.join(src_dir, "markdown_cases")
    md_files = glob.glob(os.path.join(student_cases_dir, "**", "*.md"), recursive=True)
    print(f"Found {len(md_files)} student cases.")
    
    results_dir = os.path.join(base_dir, "outputs") # Ghi đè vào outputs cũ
    
    success_count = 0
    error_count = 0
    
    for md_path in md_files:
        student_base = parse_student_markdown(md_path)
        ctdt_name = os.path.basename(os.path.dirname(md_path))
        print(f"\nProcessing Student: {student_base.ma_sv} | CTDT: {ctdt_name} (Current Sem: {student_base.hoc_ky_hien_tai})")
        
        student_out_dir = os.path.join(results_dir, ctdt_name, student_base.ma_sv)
        os.makedirs(student_out_dir, exist_ok=True)
        
        ctdt_data = ctdt_maps.get(ctdt_name)
        if not ctdt_data:
            print(f"Unknown CTĐT: {ctdt_name}")
            continue
            
        current_courses = set(student_base.hoc_phan_da_hoc)
        
        for occ in occupations:
            occ_name = occ['name']
            occ_uri = occ['uri']
            
            try:
                # TẮT IN RA MÀN HÌNH QUÁ NHIỀU TRONG PIPELINE ĐỂ BATCH CHẠY SẠCH SẼ
                # Tôi sẽ điều chỉnh pipeline in ít đi nếu cần. Hiện tại cứ để.
                schedule, utilities = pipeline.recommend(
                    target_occupation=occ_uri,
                    current_courses=current_courses,
                    course_group_map=ctdt_data["group_map"],
                    course_credits_map=ctdt_data["credits_map"],
                    prerequisite_edges=ctdt_data["prereq_edges"],
                    current_sem=student_base.hoc_ky_hien_tai
                )
                
                if schedule:
                    # Format schedule for JSON output
                    roadmap_dict = {
                        "ma_sv": student_base.ma_sv,
                        "nghe_nghiep": occ_name,
                        "version": "v3_cp_sat",
                        "semesters": {}
                    }
                    
                    capstones = ["IT6205", "IT6206", "SC6260"]
                    
                    for sem_num, courses in schedule.items():
                        if not courses:
                            continue # Skip empty semesters
                        roadmap_dict["semesters"][sem_num] = []
                        for c in courses:
                            course_obj = ctdt_data["all_courses"].get(c)
                            
                            # Xây dựng lý do
                            if c in capstones:
                                reason = "Môn Đồ án/Thực tập bắt buộc xếp vào cuối khóa học (Kỳ 7/8)."
                            elif utilities.get(c, 0) > 0:
                                reason = "Môn học có độ bao phủ kỹ năng cao (Gap-Aware) cho nghề nghiệp mục tiêu."
                            else:
                                reason = "Môn học bắt buộc/chuyên ngành nhằm hoàn thiện cấu trúc CTĐT."
                                
                            roadmap_dict["semesters"][sem_num].append({
                                "ma_hoc_phan": c,
                                "ten": course_obj.ten_hoc_phan if course_obj else "Unknown",
                                "ly_do": reason
                            })
                            
                    safe_occ_name = "".join(x for x in occ_name if x.isalnum() or x in " ._-")
                    out_file = os.path.join(student_out_dir, f"{safe_occ_name}.json")
                    
                    with open(out_file, "w", encoding="utf-8") as f:
                        json.dump(roadmap_dict, f, ensure_ascii=False, indent=2)
                        
                    success_count += 1
                else:
                    error_count += 1
                    print(f"  [!] No roadmap generated for {student_base.ma_sv} - {occ_name}")
                    
            except Exception as e:
                error_count += 1
                print(f"  [ERROR] {student_base.ma_sv} - {occ_name}: {e}")
                # traceback.print_exc()

    print(f"\n--- BATCH TEST V3 COMPLETE ---")
    print(f"Success: {success_count}")
    print(f"Errors: {error_count}")
    print(f"Results saved to: {results_dir}")

if __name__ == "__main__":
    run_batch_tests_v3()
